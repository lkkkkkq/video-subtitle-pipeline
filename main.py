#!/usr/bin/env python3
"""
Video Subtitle Pipeline
-----------------------
自动下载视频 → Whisper 转录 → 翻译 → 生成双语字幕 → 烧录进视频 + 输出 MD 文稿

用法:
    python main.py --url "https://www.youtube.com/watch?v=xxx" --target zh
    python main.py --url "https://example.com/video.mp4" --target zh --model medium
    python main.py --file /path/to/local.mp4 --target en --source zh
"""
import argparse
import sys
from pathlib import Path

from downloader import download_video
from transcriber import transcribe_audio
from translator import translate_segments
from subtitle import build_srt, burn_subtitles, export_markdown
from config import Config


def run_pipeline(
    url: str = None,
    local_file: str = None,
    target_lang: str = "zh",
    source_lang: str = None,
    whisper_model: str = "small",
    output_dir: str = "./output",
    translation_backend: str = "google",
    bilingual: bool = True,
):
    cfg = Config(
        output_dir=Path(output_dir),
        whisper_model=whisper_model,
        target_lang=target_lang,
        source_lang=source_lang,
        translation_backend=translation_backend,
        bilingual=bilingual,
    )
    cfg.output_dir.mkdir(parents=True, exist_ok=True)

    # ── Step 1: 获取视频文件 ──────────────────────────────────
    if local_file:
        video_path = Path(local_file)
        print(f"[1/4] 使用本地文件: {video_path}")
    elif url:
        print(f"[1/4] 下载视频: {url}")
        video_path = download_video(url, cfg.output_dir)
    else:
        raise ValueError("必须提供 --url 或 --file 参数")

    print(f"      ✓ 视频路径: {video_path}")

    # ── Step 2: Whisper 语音转文字 ────────────────────────────
    print(f"\n[2/4] Whisper ({cfg.whisper_model}) 转录中 ...")
    segments, detected_lang = transcribe_audio(video_path, cfg)
    print(f"      ✓ 检测到语言: {detected_lang}，共 {len(segments)} 段")

    # ── Step 3: 翻译 ──────────────────────────────────────────
    if detected_lang == target_lang:
        print(f"\n[3/4] 源语言与目标语言相同 ({target_lang})，跳过翻译")
        translated = [seg["text"] for seg in segments]
    else:
        print(f"\n[3/4] 翻译 {detected_lang} → {target_lang} (后端: {translation_backend}) ...")
        translated = translate_segments(
            [seg["text"] for seg in segments],
            source=detected_lang,
            target=target_lang,
            backend=translation_backend,
        )
        print(f"      ✓ 翻译完成")

    # ── Step 4: 生成字幕文件 ─────────────────────────────────
    print(f"\n[4/4] 生成输出文件 ...")
    stem = video_path.stem
    srt_path = cfg.output_dir / f"{stem}.srt"
    output_video = cfg.output_dir / f"{stem}_subtitled.mp4"
    md_path = cfg.output_dir / f"{stem}.md"

    # 生成 SRT
    build_srt(segments, translated, srt_path, bilingual=cfg.bilingual)
    print(f"      ✓ 字幕文件: {srt_path}")

    # 烧录字幕到视频
    burn_subtitles(video_path, srt_path, output_video)
    print(f"      ✓ 带字幕视频: {output_video}")

    # 导出 Markdown 文稿
    export_markdown(segments, translated, md_path, detected_lang, target_lang)
    print(f"      ✓ Markdown 文稿: {md_path}")

    print("\n🎉 全部完成！")
    print(f"   视频: {output_video}")
    print(f"   字幕: {srt_path}")
    print(f"   文稿: {md_path}")
    return {"video": output_video, "srt": srt_path, "md": md_path}


def parse_args():
    p = argparse.ArgumentParser(description="视频字幕自动化流水线")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--url", help="视频 URL（YouTube / 各大网站）")
    src.add_argument("--file", dest="local_file", help="本地视频路径")
    p.add_argument("--target", default="zh", help="目标语言代码，默认 zh")
    p.add_argument("--source", default=None, help="源语言代码（留空自动检测）")
    p.add_argument("--model", default="small",
                   choices=["tiny", "base", "small", "medium", "large"],
                   help="Whisper 模型大小，默认 small")
    p.add_argument("--output", default="./output", help="输出目录")
    p.add_argument("--backend", default="google",
                   choices=["google", "helsinki"],
                   help="翻译后端：google (联网免费) 或 helsinki (本地离线)")
    p.add_argument("--no-bilingual", action="store_true",
                   help="字幕只显示译文，不显示原文")
    return p.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_pipeline(
        url=args.url,
        local_file=args.local_file,
        target_lang=args.target,
        source_lang=args.source,
        whisper_model=args.model,
        output_dir=args.output,
        translation_backend=args.backend,
        bilingual=not args.no_bilingual,
    )
