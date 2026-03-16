"""
subtitle.py — 字幕生成 & 烧录 & MD 导出
"""
import subprocess
import sys
from datetime import timedelta
from pathlib import Path
from typing import List, Dict


# ─── SRT 生成 ────────────────────────────────────────────────────────────────

def build_srt(
    segments: List[Dict],
    translations: List[str],
    srt_path: Path,
    bilingual: bool = True,
) -> None:
    """
    生成 SRT 字幕文件。
    bilingual=True 时每条字幕显示 原文 + 译文（双语）。
    """
    lines = []
    for i, (seg, trans) in enumerate(zip(segments, translations), start=1):
        start = _fmt_srt_time(seg["start"])
        end = _fmt_srt_time(seg["end"])
        original = seg["text"].strip()
        translated = trans.strip()

        lines.append(str(i))
        lines.append(f"{start} --> {end}")
        if bilingual:
            lines.append(original)
        lines.append(translated)
        lines.append("")  # 空行分隔

    srt_path.write_text("\n".join(lines), encoding="utf-8")


def _fmt_srt_time(seconds: float) -> str:
    """将秒数转为 SRT 时间格式: HH:MM:SS,mmm"""
    td = timedelta(seconds=seconds)
    total_seconds = int(td.total_seconds())
    ms = int((td.total_seconds() - total_seconds) * 1000)
    h = total_seconds // 3600
    m = (total_seconds % 3600) // 60
    s = total_seconds % 60
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


# ─── FFmpeg 字幕烧录 ──────────────────────────────────────────────────────────

def burn_subtitles(
    video_path: Path,
    srt_path: Path,
    output_path: Path,
    fontsize: int = 18,
    font: str = "Noto Sans CJK SC",
    subtitle_bg: bool = True,
) -> None:
    """
    用 FFmpeg 将 SRT 字幕硬编码（烧录）进视频。
    硬编码后字幕永久可见，无需播放器支持。
    """
    # 构建 subtitles filter 参数
    # 注意：srt 路径在 Windows 下需转义反斜杠
    srt_str = str(srt_path).replace("\\", "/").replace(":", "\\:")

    style_parts = [
        f"FontName={font}",
        f"FontSize={fontsize}",
        "PrimaryColour=&H00FFFFFF",    # 白色文字
        "OutlineColour=&H00000000",    # 黑色描边
        "Outline=1",
        "Shadow=1",
    ]
    if subtitle_bg:
        style_parts += [
            "BackColour=&H80000000",   # 半透明黑背景
            "BorderStyle=4",           # 背景框样式
        ]

    style_str = ",".join(style_parts)
    vf = f"subtitles='{srt_str}':force_style='{style_str}'"

    cmd = [
        "ffmpeg", "-y",
        "-i", str(video_path),
        "-vf", vf,
        "-c:v", "libx264",
        "-crf", "18",             # 视觉无损，文件较小
        "-preset", "fast",
        "-c:a", "aac",
        "-b:a", "192k",
        str(output_path),
    ]

    print(f"      运行 FFmpeg 烧录字幕 ...")
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        # 降级尝试：不指定字体（服务器可能未安装中文字体）
        print(f"      ⚠ FFmpeg 报错，尝试不指定字体重试 ...")
        vf_fallback = f"subtitles='{srt_str}':force_style='FontSize={fontsize},PrimaryColour=&H00FFFFFF,Outline=1'"
        cmd[cmd.index(vf)] = vf_fallback
        result2 = subprocess.run(cmd, capture_output=True, text=True)
        if result2.returncode != 0:
            print("FFmpeg stderr:", result2.stderr[-3000:])
            raise RuntimeError("FFmpeg 烧录字幕失败，请检查 FFmpeg 是否已安装")


# ─── Markdown 导出 ────────────────────────────────────────────────────────────

def export_markdown(
    segments: List[Dict],
    translations: List[str],
    md_path: Path,
    source_lang: str,
    target_lang: str,
) -> None:
    """
    导出双语对照 Markdown 文稿，便于阅读、搜索和二次编辑。
    格式:
        ## 00:01:23
        原文文字
        > 译文文字
    """
    lines = [
        "# 视频字幕文稿",
        "",
        f"| 源语言 | 目标语言 |",
        f"|--------|---------|",
        f"| {source_lang} | {target_lang} |",
        "",
        "---",
        "",
    ]

    prev_minute = -1
    for seg, trans in zip(segments, translations):
        original = seg["text"].strip()
        translated = trans.strip()
        start = seg["start"]

        # 每分钟插入一个时间锚点标题
        minute = int(start // 60)
        if minute != prev_minute:
            h = int(start // 3600)
            m = int((start % 3600) // 60)
            s = int(start % 60)
            ts = f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"
            lines.append(f"\n## ⏱ {ts}")
            prev_minute = minute

        lines.append(f"\n{original}")
        lines.append(f"\n> {translated}")

    md_path.write_text("\n".join(lines), encoding="utf-8")
