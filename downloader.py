"""downloader.py — 使用 yt-dlp 下载视频"""
import subprocess
import sys
from pathlib import Path


def download_video(url: str, output_dir: Path) -> Path:
    """
    下载视频到 output_dir，返回视频文件路径。
    优先下载 1080p 以内的 mp4（兼顾质量和文件大小）。
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    # 输出模板：保留原标题，避免特殊字符
    output_template = str(output_dir / "%(title).80s.%(ext)s")

    cmd = [
        sys.executable, "-m", "yt_dlp",
        "--format", "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "--merge-output-format", "mp4",
        "--output", output_template,
        "--no-playlist",           # 只下载单个视频
        "--no-warnings",
        "--cookies", "/home/ubuntu/video_subtitle_pipeline/cookies.txt",
        "--write-info-json",       # 保存元数据（可选）
        "--restrict-filenames",    # 文件名安全字符
        url,
    ]

    print(f"      运行: yt-dlp {url}")
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print("yt-dlp stderr:", result.stderr[-2000:])
        raise RuntimeError(f"yt-dlp 下载失败（code {result.returncode}）")

    # 找到刚下载的 mp4 文件（最新修改时间）
    mp4_files = sorted(output_dir.glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not mp4_files:
        raise FileNotFoundError(f"下载后在 {output_dir} 未找到 mp4 文件")

    return mp4_files[0]
