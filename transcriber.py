"""transcriber.py — 使用 OpenAI Whisper 本地转录"""
from pathlib import Path
from typing import List, Dict, Tuple
from config import Config


def transcribe_audio(video_path: Path, cfg: Config) -> Tuple[List[Dict], str]:
    """
    用 Whisper 转录视频音频。
    返回: (segments, detected_language)
    segments 格式: [{"start": float, "end": float, "text": str}, ...]
    """
    try:
        import whisper
    except ImportError:
        raise ImportError("请安装 whisper: pip install openai-whisper")

    print(f"      加载 Whisper 模型: {cfg.whisper_model}  (首次使用会自动下载)")
    model = whisper.load_model(cfg.whisper_model)

    # 若指定源语言则传入，否则自动检测
    options = {
        "verbose": False,
        "word_timestamps": False,
    }
    if cfg.source_lang:
        options["language"] = cfg.source_lang

    print(f"      转录中: {video_path.name}")
    result = model.transcribe(str(video_path), **options)

    detected_lang = result.get("language", "unknown")
    segments = [
        {
            "start": seg["start"],
            "end": seg["end"],
            "text": seg["text"].strip(),
        }
        for seg in result["segments"]
        if seg["text"].strip()
    ]
    return segments, detected_lang
