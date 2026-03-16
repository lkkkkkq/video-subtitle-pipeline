# 视频字幕自动化流水线

把视频扔进去，自动转录、翻译、生成双语字幕、烧录进视频，同时输出 Markdown 文稿。全部免费，无需任何 API Key。

---

## 快速开始

### 第一步：部署环境（只需一次）

```bash
chmod +x deploy.sh
./deploy.sh
```

### 第二步：把视频放入 videos 文件夹

```bash
mkdir -p videos
# 把视频文件上传或下载到这里
```

### 第三步：运行

```bash
# 批量处理整个文件夹（推荐）
python batch.py --folder ./videos --target zh --model small

# 单个视频
python main.py --file ./videos/video.mp4 --target zh --model small
```

### 第四步：取走结果

所有输出文件在 `output/` 目录：

```
output/
├── video_subtitled.mp4     # 烧录了双语字幕的视频
├── video.srt               # 字幕文件（可导入任意播放器）
└── video.md                # 双语对照文稿
```

---

## 命令参数说明

### main.py（单个视频）

```bash
python main.py --file 视频路径 --target 目标语言 [其他参数]
python main.py --url  视频URL  --target 目标语言 [其他参数]
```

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--file` | — | 本地视频文件路径（与 --url 二选一） |
| `--url` | — | 视频 URL（与 --file 二选一） |
| `--target` | `zh` | 目标语言代码 |
| `--source` | 自动检测 | 源语言代码 |
| `--model` | `small` | Whisper 模型大小 |
| `--output` | `./output` | 输出目录 |
| `--backend` | `google` | 翻译后端：google 或 helsinki |
| `--no-bilingual` | 关 | 只显示译文，不显示原文 |

### batch.py（批量处理）

```bash
# 自动扫描文件夹
python batch.py --folder ./videos --target zh --model small

# 使用列表文件
python batch.py --list urls.txt --target zh --model small
```

列表文件格式（每行一个，# 开头为注释）：

```
# 本地文件
/home/ubuntu/video_subtitle_pipeline/videos/video1.mp4
/home/ubuntu/video_subtitle_pipeline/videos/video2.mp4

# URL（支持 YouTube 等网站）
https://youtube.com/watch?v=xxxx
```

---

## 工具选择指南

### Whisper 模型大小

| 模型 | 内存占用 | 速度 | 准确度 | 推荐场景 |
|------|---------|------|--------|----------|
| tiny | ~1 GB | 极快 | 一般 | 快速测试 |
| base | ~1 GB | 很快 | 较好 | 英语清晰音频 |
| **small** | ~2 GB | 快 | 好 | **日常推荐** |
| medium | ~5 GB | 中等 | 很好 | 口音重/噪音多 |
| large | ~10 GB | 慢 | 最佳 | 高端服务器 |

### 翻译后端

| 后端 | 需要联网 | 限制 | 质量 | 适合场景 |
|------|---------|------|------|----------|
| `google` | 是 | 有速率限制 | 高 | 日常使用 |
| `helsinki` | 否（首次下载模型） | 无 | 中 | 离线/隐私/高频 |

### 支持的语言代码

`zh`（中文）、`en`（英语）、`ja`（日语）、`ko`（韩语）、`fr`（法语）、`de`（德语）、`es`（西班牙语）、`pt`（葡萄牙语）、`ru`（俄语）、`ar`（阿拉伯语）

---

## 项目结构

```
video_subtitle_pipeline/
├── main.py           # 主入口，串联整个流水线
├── batch.py          # 批量处理（文件夹扫描 / 列表文件）
├── downloader.py     # yt-dlp 封装，下载网络视频
├── transcriber.py    # Whisper 语音转文字
├── translator.py     # 翻译（Google / Helsinki 双后端）
├── subtitle.py       # 生成 SRT、烧录字幕、导出 MD
├── config.py         # 全局配置
├── deploy.sh         # 服务器一键部署脚本
├── requirements.txt  # Python 依赖列表
├── videos/           # 放入待处理视频
└── output/           # 所有输出文件
```

---

## 常见问题

**FFmpeg 中文字幕乱码？**
```bash
sudo apt install fonts-noto-cjk
```

**Whisper 转录很慢？**
服务器有 GPU 时安装 GPU 版 PyTorch，Whisper 自动使用 CUDA，速度提升 5-10 倍：
```bash
pip install torch --index-url https://download.pytorch.org/whl/cu118
```

**Google 翻译被限速报错？**
切换 Helsinki 离线模型：
```bash
python batch.py --folder ./videos --target zh --backend helsinki
```

**视频文件传输太慢？**
在服务器上直接用 FFmpeg 下载 m3u8 流媒体：
```bash
ffmpeg -i "https://cdn.example.com/video.m3u8" -c copy videos/video.mp4
```

**YouTube 下载报 bot 验证错误？**
导出浏览器 cookies 后添加到 downloader.py：
```python
"--cookies", "/home/ubuntu/video_subtitle_pipeline/cookies.txt",
```