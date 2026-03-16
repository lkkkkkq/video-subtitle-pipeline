"""config.py — 全局配置"""
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Config:
    output_dir: Path = Path("./output")
    whisper_model: str = "small"          # tiny / base / small / medium / large
    target_lang: str = "zh"               # 目标语言
    source_lang: str = None               # None = Whisper 自动检测
    translation_backend: str = "google"   # google | helsinki
    bilingual: bool = True                # 是否双语字幕

    # Helsinki-NLP 模型名格式: Helsinki-NLP/opus-mt-{src}-{tgt}
    # 可提前下载缓存到本地，离线使用
    helsinki_model_cache: str = None      # 留空用 HuggingFace 默认缓存目录

    # FFmpeg 参数
    subtitle_fontsize: int = 18
    subtitle_font: str = "Noto Sans CJK SC"  # 中文字体，服务器需安装
    subtitle_color: str = "white"
    subtitle_bg: bool = True              # 字幕背景半透明黑框
