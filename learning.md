# 视频字幕流水线 — 知识点详解

本文档详细介绍项目中涉及的所有工具、库、命令及核心概念。

---

## 目录

1. [Python 基础概念](#1-python-基础概念)
2. [yt-dlp — 视频下载器](#2-yt-dlp)
3. [OpenAI Whisper — 语音转文字](#3-openai-whisper)
4. [deep-translator — 翻译库](#4-deep-translator)
5. [Helsinki-NLP — 本地翻译模型](#5-helsinki-nlp)
6. [FFmpeg — 视频处理](#6-ffmpeg)
7. [SRT 字幕格式](#7-srt-字幕格式)
8. [Python 标准库](#8-python-标准库)
9. [Linux 常用命令](#9-linux-常用命令)
10. [文件传输命令](#10-文件传输命令)
11. [服务器与环境管理](#11-服务器与环境管理)
12. [Cookie — 身份验证机制](#12-cookie)

---

## 1. Python 基础概念

### 虚拟环境（venv）

Python 项目的依赖隔离机制。每个项目有自己独立的包，互不干扰。

```bash
# 创建虚拟环境
python3 -m venv venv

# 激活（Linux/Mac）
source venv/bin/activate

# 激活（Windows PowerShell）
.\venv\Scripts\Activate.ps1

# 退出
deactivate
```

激活后命令行前缀变成 `(venv)`，之后所有 `pip install` 只装在这个项目里。

**为什么不用 Miniconda？** venv 是 Python 自带的，不需要额外安装，功能上完全够用。Conda 更适合需要管理 Python 版本本身，或者需要安装非 Python 包（如 CUDA）的场景。

### argparse — 命令行参数解析

Python 标准库，让脚本接受命令行参数。

```python
import argparse
p = argparse.ArgumentParser()
p.add_argument("--target", default="zh", help="目标语言")
p.add_argument("--model", choices=["small", "medium"])
args = p.parse_args()
print(args.target)  # 使用参数
```

对应命令行：
```bash
python main.py --target zh --model small
```

`add_mutually_exclusive_group()` 表示一组参数只能选一个：
```python
src = p.add_mutually_exclusive_group(required=True)
src.add_argument("--url")
src.add_argument("--file")
# 必须传 --url 或 --file，不能同时传
```

### dataclass — 数据类

用 `@dataclass` 装饰器自动生成 `__init__` 等方法，适合存配置：

```python
from dataclasses import dataclass

@dataclass
class Config:
    model: str = "small"
    target_lang: str = "zh"
    output_dir: str = "./output"

cfg = Config(model="medium")
print(cfg.model)  # medium
```

### pathlib.Path — 文件路径

比字符串拼接路径更安全、跨平台：

```python
from pathlib import Path

p = Path("./output")
p.mkdir(parents=True, exist_ok=True)   # 创建目录
p / "video.srt"                        # 拼接路径：output/video.srt
p.exists()                             # 是否存在
p.suffix                               # 扩展名：".mp4"
p.stem                                 # 不含扩展名的文件名
p.rglob("*.mp4")                       # 递归搜索所有 mp4
```

### subprocess — 调用外部命令

在 Python 里运行系统命令（如 yt-dlp、ffmpeg）：

```python
import subprocess

result = subprocess.run(
    ["ffmpeg", "-i", "input.mp4", "output.mp4"],
    capture_output=True,   # 捕获输出，不打印到屏幕
    text=True              # 返回字符串而非字节
)

print(result.returncode)  # 0 = 成功，非 0 = 失败
print(result.stderr)      # 错误信息
```

---

## 2. yt-dlp

GitHub: https://github.com/yt-dlp/yt-dlp

yt-dlp 是 youtube-dl 的增强分支，支持 1000+ 网站下载视频，包括 YouTube、B 站、Twitter、TikTok 等。

### 安装

```bash
pip install yt-dlp
```

### 常用命令

```bash
# 基本下载
yt-dlp "https://youtube.com/watch?v=xxxx"

# 指定格式：1080p mp4
yt-dlp -f "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]" URL

# 合并输出为 mp4
yt-dlp --merge-output-format mp4 URL

# 只下载音频
yt-dlp -x --audio-format mp3 URL

# 不下载播放列表，只下载当前视频
yt-dlp --no-playlist URL

# 文件名用安全字符（避免特殊字符导致报错）
yt-dlp --restrict-filenames URL

# 携带 cookies（绕过登录验证）
yt-dlp --cookies cookies.txt URL

# 查看可用格式列表
yt-dlp -F URL

# 下载字幕
yt-dlp --write-subs --sub-langs zh-Hans URL
```

### 格式选择语法

```
bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best
```

这是一个优先级链，从左到右依次尝试：
1. 先找 1080p 以内的 mp4 视频 + m4a 音频（分开下载再合并）
2. 找不到就找 mp4 格式的最佳
3. 还找不到就下任意最佳格式

### 在 Python 中调用

项目里用 `subprocess` 调用命令行，而不是用 yt-dlp 的 Python API，原因是更稳定、更容易调试报错信息。

---

## 3. OpenAI Whisper

GitHub: https://github.com/openai/whisper

OpenAI 2022 年开源的语音识别模型，支持 99 种语言，完全在本地运行，不需要联网，不需要 API Key。

### 安装

```bash
pip install openai-whisper
# 同时需要 ffmpeg（用于音频解码）
sudo apt install ffmpeg
```

### 模型大小对比

| 模型 | 参数量 | 内存 | 相对速度 | 英语准确度 | 多语言准确度 |
|------|--------|------|---------|-----------|------------|
| tiny | 39M | ~1GB | 32x | 较好 | 一般 |
| base | 74M | ~1GB | 16x | 好 | 较好 |
| small | 244M | ~2GB | 6x | 很好 | 好 |
| medium | 769M | ~5GB | 2x | 极好 | 很好 |
| large | 1550M | ~10GB | 1x | 最佳 | 最佳 |

速度是相对 large 模型的倍数，small 比 large 快 6 倍。

### Python 使用

```python
import whisper

# 加载模型（首次使用自动下载）
model = whisper.load_model("small")

# 转录（自动检测语言）
result = model.transcribe("video.mp4")

print(result["language"])   # 检测到的语言，如 "en"
print(result["text"])       # 完整文字

# 分段信息
for seg in result["segments"]:
    print(seg["start"])  # 开始时间（秒）
    print(seg["end"])    # 结束时间（秒）
    print(seg["text"])   # 这一段的文字
```

### 指定语言（提高准确度）

```python
result = model.transcribe("video.mp4", language="en")
```

已知语言时明确指定可以跳过语言检测步骤，速度更快，准确度也更高。

### 模型存储位置

首次运行自动下载到：
- Linux/Mac: `~/.cache/whisper/`
- Windows: `C:\Users\用户名\.cache\whisper\`

---

## 4. deep-translator

GitHub: https://github.com/nidhaloff/deep-translator

封装了多个翻译服务的 Python 库，支持 Google、DeepL、微软等，其中 Google 翻译是免费的，不需要 API Key。

### 安装

```bash
pip install deep-translator
```

### 基本使用

```python
from deep_translator import GoogleTranslator

# 创建翻译器
translator = GoogleTranslator(source="en", target="zh-CN")

# 翻译单条文本
result = translator.translate("Hello, world!")
print(result)  # 你好，世界！

# 批量翻译
texts = ["Hello", "How are you", "Good morning"]
results = translator.translate_batch(texts)
```

### 语言代码注意事项

Google 翻译中文需要用 `zh-CN`（简体）或 `zh-TW`（繁体），而不是 `zh`：

```python
GoogleTranslator(source="auto", target="zh-CN")  # 正确
GoogleTranslator(source="auto", target="zh")      # 可能报错
```

### 速率限制

Google 免费翻译有请求频率限制，高频调用会被封 IP。项目中的处理方案：
1. 把多段文字合并成一个请求（用 `\n||||\n` 分隔）
2. 每批次之间 `time.sleep(0.2)` 间隔
3. 遇到失败降级为逐条翻译

---

## 5. Helsinki-NLP

HuggingFace: https://huggingface.co/Helsinki-NLP

芬兰赫尔辛基大学开发的开源机器翻译模型系列（opus-mt），基于 MarianMT 框架，支持 1000+ 语言对，完全离线运行。

### 安装

```bash
pip install transformers sentencepiece
pip install torch --index-url https://download.pytorch.org/whl/cpu  # CPU 版
```

### 模型命名规则

```
Helsinki-NLP/opus-mt-{源语言}-{目标语言}
```

例如：
- `Helsinki-NLP/opus-mt-en-zh`：英文→中文
- `Helsinki-NLP/opus-mt-zh-en`：中文→英文
- `Helsinki-NLP/opus-mt-en-jap`：英文→日文（注意日语是 jap 不是 ja）

### Python 使用

```python
from transformers import MarianMTModel, MarianTokenizer

model_name = "Helsinki-NLP/opus-mt-en-zh"

# 首次运行自动下载模型（约 300MB）
tokenizer = MarianTokenizer.from_pretrained(model_name)
model = MarianMTModel.from_pretrained(model_name)

# 翻译
texts = ["Hello world", "How are you"]
inputs = tokenizer(texts, return_tensors="pt", padding=True, truncation=True)

import torch
with torch.no_grad():
    translated = model.generate(**inputs)

results = tokenizer.batch_decode(translated, skip_special_tokens=True)
print(results)  # ['你好世界', '你好吗']
```

### 与 Google 翻译的对比

| 维度 | Google | Helsinki |
|------|--------|----------|
| 需要联网 | 是 | 否（首次下载后） |
| 翻译质量 | 高 | 中等 |
| 速度 | 依赖网络 | 本地 CPU 较慢，GPU 快 |
| 限制 | 速率限制 | 无限制 |
| 隐私 | 文本发送到 Google | 完全本地 |

---

## 6. FFmpeg

官网: https://ffmpeg.org

音视频处理的瑞士军刀，几乎所有视频编辑操作都能完成：转码、剪辑、合并、加字幕、提取音频等。

### 安装

```bash
# Ubuntu/Debian
sudo apt install ffmpeg

# 验证
ffmpeg -version
```

### 基本概念

**编解码器（codec）**: 视频/音频的压缩算法
- 视频：`libx264`（H.264，最通用）、`libx265`（H.265，更小）
- 音频：`aac`（最通用）、`mp3`

**容器格式（container）**: 文件格式，如 `.mp4`、`.mkv`，决定能装哪些编解码器。

**CRF（恒定质量因子）**: 控制画质和文件大小，数值越小质量越高：
- 0 = 无损，文件超大
- 18 = 视觉无损（推荐）
- 23 = 默认值
- 28 = 偏低质量，文件小

### 常用命令

```bash
# 查看视频信息
ffmpeg -i input.mp4

# 转码为 mp4
ffmpeg -i input.mkv -c:v libx264 -c:a aac output.mp4

# 烧录字幕（硬字幕，永久嵌入）
ffmpeg -i input.mp4 -vf "subtitles=subtitle.srt" output.mp4

# 烧录字幕并自定义样式
ffmpeg -i input.mp4 -vf "subtitles=subtitle.srt:force_style='FontSize=18,PrimaryColour=&H00FFFFFF'" output.mp4

# 下载 m3u8 流媒体
ffmpeg -i "https://example.com/video.m3u8" -c copy output.mp4

# 提取音频
ffmpeg -i input.mp4 -vn -c:a mp3 output.mp3

# 截取片段（从第10秒开始截取60秒）
ffmpeg -i input.mp4 -ss 10 -t 60 -c copy output.mp4

# -y 参数：自动覆盖已存在的输出文件
ffmpeg -y -i input.mp4 output.mp4
```

### subtitles filter 参数详解

```
subtitles='文件路径':force_style='样式参数'
```

常用样式参数：

| 参数 | 说明 | 示例 |
|------|------|------|
| `FontName` | 字体名称 | `FontName=Noto Sans CJK SC` |
| `FontSize` | 字体大小 | `FontSize=18` |
| `PrimaryColour` | 文字颜色（ABGR 格式） | `PrimaryColour=&H00FFFFFF`（白色） |
| `OutlineColour` | 描边颜色 | `OutlineColour=&H00000000`（黑色） |
| `Outline` | 描边宽度 | `Outline=1` |
| `BackColour` | 背景颜色（含透明度） | `BackColour=&H80000000`（半透明黑） |
| `BorderStyle` | 4=背景框，1=描边 | `BorderStyle=4` |

颜色格式 `&HAABBGGRR`：AA 是透明度（00=不透明，FF=全透明），BB/GG/RR 是蓝/绿/红。

---

## 7. SRT 字幕格式

SRT（SubRip Text）是最通用的字幕格式，几乎所有播放器都支持。

### 格式结构

```
序号
开始时间 --> 结束时间
字幕内容（可以多行）
（空行）
```

### 示例

```
1
00:00:01,500 --> 00:00:04,200
Hello, welcome to the channel.
你好，欢迎来到本频道。

2
00:00:05,000 --> 00:00:08,300
Today we talk about AI.
今天我们聊人工智能。
```

### 时间格式

```
HH:MM:SS,mmm
时:分:秒,毫秒
```

注意是逗号不是点，这是 SRT 格式的规定。

### Python 生成 SRT

```python
def seconds_to_srt_time(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

# 输出: "00:01:23,456"
```

---

## 8. Python 标准库

### json — 数据序列化

```python
import json

# Python 对象 → JSON 字符串（写文件）
data = {"name": "Alice", "score": 95}
json_str = json.dumps(data, ensure_ascii=False, indent=2)
# ensure_ascii=False：让中文直接输出，不转义为 \uXXXX
# indent=2：格式化输出，每级缩进2空格

# 写入文件
Path("output.json").write_text(json_str, encoding="utf-8")

# 读取
data = json.loads(Path("output.json").read_text(encoding="utf-8"))
```

### datetime — 时间处理

```python
from datetime import datetime, timedelta

# 当前时间
now = datetime.now().isoformat()  # "2024-01-15T14:30:00.123456"

# 时间差转换（用于字幕时间戳）
td = timedelta(seconds=95.5)
# td.total_seconds() = 95.5
```

### typing — 类型提示

```python
from typing import List, Dict, Tuple

def process(texts: List[str]) -> Tuple[List[Dict], str]:
    ...
```

类型提示不影响运行，只是给开发者和编辑器看的，提高代码可读性。

---

## 9. Linux 常用命令

### 文件操作

```bash
ls -la               # 列出文件（含隐藏文件和权限）
ls -lh               # 人类可读的文件大小（KB/MB/GB）
mkdir -p a/b/c       # 递归创建目录
cp -r src/ dst/      # 递归复制目录
mv old new           # 移动/重命名
rm -rf dir/          # 强制删除目录（谨慎！）
cat file.txt         # 显示文件内容
head -20 file.txt    # 显示前20行
tail -f log.txt      # 实时跟踪文件末尾（看日志用）
```

### 权限管理

```bash
chmod +x script.sh   # 给文件添加可执行权限
chmod 755 script.sh  # 设置权限为 rwxr-xr-x
chown ubuntu:ubuntu file  # 改变文件所有者
```

权限数字含义：
- 7 = rwx（读+写+执行）
- 6 = rw-（读+写）
- 5 = r-x（读+执行）
- 4 = r--（只读）

### 进程管理

```bash
ps aux               # 查看所有进程
ps aux | grep python # 查找 python 进程
kill PID             # 结束进程
kill -9 PID          # 强制结束进程
nohup python main.py &  # 后台运行，关终端不停止
```

### 磁盘和内存

```bash
df -h                # 查看磁盘空间
du -sh videos/       # 查看目录大小
free -h              # 查看内存使用
top                  # 实时资源监控
htop                 # 更友好的资源监控（需安装）
```

### 管道和重定向

```bash
# | 把前一个命令的输出传给下一个
ls -la | grep ".mp4"

# > 重定向输出到文件（覆盖）
python batch.py --folder ./videos > output.log

# >> 追加到文件
echo "done" >> output.log

# 2>&1 把错误输出也重定向到同一个文件
python batch.py --folder ./videos > output.log 2>&1
```

### screen / tmux — 保持会话

SSH 断开后程序会停止，用 screen 或 tmux 让程序在后台持续运行：

```bash
# screen
screen -S subtitle           # 创建名为 subtitle 的会话
python batch.py --folder ./videos --target zh
# Ctrl+A 然后 D 分离会话（程序继续运行）
screen -r subtitle           # 重新连接会话
screen -ls                   # 列出所有会话

# tmux（更现代）
tmux new -s subtitle
# Ctrl+B 然后 D 分离
tmux attach -t subtitle
```

---

## 10. 文件传输命令

### scp — 安全复制

基于 SSH 的文件传输，语法类似 cp：

```bash
# 上传文件到服务器
scp 本地文件 用户名@服务器IP:远程路径
scp video.mp4 ubuntu@43.134.238.120:~/video_subtitle_pipeline/videos/

# 上传整个目录（-r 递归）
scp -r ./videos ubuntu@43.134.238.120:~/video_subtitle_pipeline/

# 下载文件到本地
scp ubuntu@43.134.238.120:~/output/video.srt ./

# Windows PowerShell 同样支持 scp
scp -r "C:\Users\用户名\Desktop\videos" ubuntu@服务器IP:~/video_subtitle_pipeline/
```

### rsync — 增量同步

比 scp 更智能，只传输变化的部分，支持断点续传：

```bash
# 同步目录（-a 保留权限时间戳，-v 显示进度，-z 压缩传输）
rsync -avz --progress ./videos/ ubuntu@服务器IP:~/video_subtitle_pipeline/videos/

# --delete 删除目标中源没有的文件（保持完全同步）
rsync -avz --delete ./videos/ ubuntu@服务器IP:~/video_subtitle_pipeline/videos/
```

注意 `./videos/`（末尾有斜线）和 `./videos`（末尾无斜线）的区别：
- 有斜线：同步 videos 目录的内容
- 无斜线：把整个 videos 目录同步过去

### wget / curl — 下载文件

```bash
# wget 下载文件
wget https://example.com/file.zip
wget -O output.mp4 "https://example.com/video.mp4"  # 指定保存文件名

# curl 下载（-L 跟随重定向，-o 指定文件名）
curl -L -o file.zip https://example.com/file.zip

# 用 FFmpeg 下载 m3u8 流媒体（比 wget 更适合视频流）
ffmpeg -i "https://cdn.example.com/video.m3u8" -c copy output.mp4
```

### m3u8 是什么

M3U8 是 HTTP Live Streaming（HLS）协议的播放列表文件。视频被切成很多小片段（通常 2-10 秒），m3u8 文件记录了这些片段的 URL 列表。

```
#EXTM3U
#EXT-X-VERSION:3
#EXTINF:9.009,
segment000.ts
segment001.ts
segment002.ts
```

FFmpeg 的 `-c copy` 参数表示不重新编码，直接把片段拼接成完整视频，速度非常快。

---

## 11. 服务器与环境管理

### SSH — 远程连接

```bash
# 连接服务器
ssh ubuntu@43.134.238.120

# 指定端口
ssh -p 22 ubuntu@43.134.238.120

# 使用密钥文件
ssh -i ~/.ssh/my_key.pem ubuntu@43.134.238.120
```

### pip — Python 包管理

```bash
pip install 包名              # 安装
pip install 包名==1.2.3      # 安装指定版本
pip install -r requirements.txt  # 批量安装
pip list                     # 列出已安装的包
pip show whisper             # 查看某个包的信息
pip uninstall 包名            # 卸载
pip install --upgrade 包名   # 升级到最新版
```

### apt — 系统包管理（Ubuntu/Debian）

```bash
sudo apt update              # 更新包列表
sudo apt install ffmpeg      # 安装
sudo apt install -y ffmpeg   # 安装（自动确认，不需要手动按 Y）
sudo apt remove ffmpeg       # 卸载
sudo apt list --installed    # 列出已安装
```

### 环境变量

```bash
# 临时设置（只在当前终端有效）
export CUDA_VISIBLE_DEVICES=0

# 查看
echo $PATH
env | grep CUDA

# 永久设置（写入 ~/.bashrc）
echo 'export PATH=$PATH:/usr/local/bin' >> ~/.bashrc
source ~/.bashrc  # 立即生效
```

### 后台运行任务

```bash
# nohup：关闭终端后继续运行
nohup python batch.py --folder ./videos --target zh > logs/batch.log 2>&1 &
# & 表示后台运行
# 最后打印一个 PID，用 kill PID 可以停止

# 查看后台任务
jobs
ps aux | grep batch.py
```

### 日志查看

```bash
# 实时查看日志
tail -f logs/batch.log

# 查看最后100行
tail -100 logs/batch.log

# 搜索关键词
grep "失败" logs/batch.log
grep "完成" logs/batch.log
```

---

## 整体流程总结

```
视频文件
   │
   ▼
yt-dlp（如果是 URL）         # 下载视频
   │
   ▼
Whisper（openai-whisper）    # 语音 → 文字 + 时间戳
   │
   ▼
Translator                   # 原文 → 译文
（Google / Helsinki）
   │
   ▼
SRT 生成（Python 字符串处理） # 组装 SRT 格式字幕文件
   │
   ├──► .srt 文件
   │
   ├──► FFmpeg 烧录 → 带字幕的 .mp4
   │
   └──► Markdown 文稿 → .md
```

每个步骤独立，出错只影响当前步骤，可以单独调试替换。

---

## 12. Cookie

### 什么是 Cookie

Cookie 是网站存储在浏览器里的一小段文本数据，用来记录用户的状态信息。最核心的用途是**登录状态保持**：你登录了 YouTube，服务器会在你的浏览器里写入一个 Cookie，之后每次请求都带上这个 Cookie，服务器就知道"这是已登录的用户"，不需要你每次都输密码。

```
浏览器第一次登录:
  你 → 发送账号密码 → YouTube 服务器
  YouTube 服务器 → 验证成功 → 返回 Cookie（Set-Cookie: session=abc123...）
  浏览器 → 把 Cookie 存起来

之后每次访问:
  你 → 请求页面，自动携带 Cookie（Cookie: session=abc123...）→ YouTube 服务器
  YouTube 服务器 → 验证 Cookie → 返回内容（不需要再登录）
```

### Cookie 的结构

一条 Cookie 包含以下字段：

| 字段 | 说明 | 例子 |
|------|------|------|
| 名称（Name） | Cookie 的键 | `session_token` |
| 值（Value） | Cookie 的内容 | `eyJhbGciOiJIUzI1...` |
| 域（Domain） | 哪些网站能读取 | `.youtube.com` |
| 路径（Path） | 哪些路径有效 | `/` |
| 过期时间（Expires） | 何时失效 | `2024-12-31` |
| HttpOnly | 是否禁止 JS 读取（安全） | true/false |
| Secure | 是否只在 HTTPS 传输 | true/false |

### Netscape Cookie 格式（cookies.txt）

yt-dlp 使用的 cookies.txt 是 Netscape 格式，每行一条 Cookie，字段用 Tab 分隔：

```
# Netscape HTTP Cookie File
# 第一行必须是这个注释

# 格式：域名  子域名标志  路径  安全标志  过期时间戳  名称  值
.youtube.com	TRUE	/	TRUE	1735689600	VISITOR_INFO1_LIVE	fJkX3mN9pQ2
.youtube.com	TRUE	/	TRUE	1735689600	YSC	H8kL2mPxR4w
.google.com	TRUE	/	FALSE	1735689600	SID	g.a000...
```

字段说明：
1. **域名**：以点开头表示包含所有子域名（`.youtube.com` 匹配 `www.youtube.com`、`music.youtube.com` 等）
2. **子域名标志**：TRUE/FALSE，对应域名是否以点开头
3. **路径**：Cookie 生效的 URL 路径，`/` 表示全站
4. **安全标志**：TRUE 表示只在 HTTPS 传输
5. **过期时间**：Unix 时间戳（从 1970-01-01 00:00:00 UTC 至今的秒数），0 表示会话结束时失效
6. **名称**：Cookie 的键名
7. **值**：Cookie 的内容

### YouTube 关键 Cookie

YouTube 验证登录状态主要依赖以下几个 Cookie：

| Cookie 名 | 作用 |
|-----------|------|
| `SID` | Google 账号 Session ID |
| `HSID` | 安全会话 Cookie |
| `SSID` | 安全会话 Cookie |
| `APISID` | API 访问凭证 |
| `SAPISID` | 安全 API 访问凭证 |
| `__Secure-3PAPISID` | 第三方安全 API 凭证 |
| `LOGIN_INFO` | 登录信息 |
| `VISITOR_INFO1_LIVE` | 访客信息 |

缺少这些 Cookie 时，YouTube 会把请求识别为未登录用户或爬虫，返回"Sign in to confirm you're not a bot"错误。

### 如何导出 Cookie

**方法一：浏览器扩展（推荐）**

1. Chrome/Edge 安装扩展 [Get cookies.txt LOCALLY](https://chromewebstore.google.com/detail/get-cookiestxt-locally/cclelndahbckbenkjhflpdbgdldlbecc)
2. 登录 YouTube
3. 停留在 YouTube 页面，点击扩展图标
4. 点击 **Export** → 保存为 `cookies.txt`
5. 用文本编辑器打开确认第一行是 `# Netscape HTTP Cookie File`

**方法二：浏览器开发者工具手动提取**

1. 打开 YouTube，按 F12 → Application → Cookies → `https://www.youtube.com`
2. 找到上面列出的关键 Cookie，逐条复制，按 Netscape 格式手动拼写 cookies.txt

**方法三：yt-dlp 直接读取浏览器 Cookie（无需导出文件）**

```bash
# 从 Chrome 读取
yt-dlp --cookies-from-browser chrome URL

# 从 Firefox 读取
yt-dlp --cookies-from-browser firefox URL

# 从 Edge 读取
yt-dlp --cookies-from-browser edge URL
```

这个方法最方便，但要求 yt-dlp 和浏览器在同一台机器上，所以只适合本地使用，不适合服务器。

### 在 yt-dlp 中使用 Cookie 文件

```bash
# 命令行
yt-dlp --cookies /path/to/cookies.txt URL

# 在 Python 代码中（项目里的做法）
cmd = [
    sys.executable, "-m", "yt_dlp",
    "--cookies", "/home/ubuntu/video_subtitle_pipeline/cookies.txt",
    URL
]
```

### Cookie 的安全注意事项

Cookie 文件相当于你的登录凭证，泄露后别人可以用它登录你的账号，务必注意：

1. **不要上传到 GitHub**：在 `.gitignore` 里加上 `cookies.txt`
2. **设置合适的文件权限**：
   ```bash
   chmod 600 cookies.txt  # 只有自己可读写，其他人无权访问
   ```
3. **Cookie 有有效期**：大多数 Cookie 几周到几个月后过期，过期后需要重新导出
4. **退出登录会使 Cookie 失效**：不要在导出 Cookie 后退出 YouTube 登录

### Cookie 过期的表现

yt-dlp 又报 bot 验证错误，或提示需要登录，就说明 Cookie 已经过期，重新导出一次覆盖旧文件即可：

```bash
# 覆盖旧 cookies.txt
scp cookies.txt ubuntu@服务器IP:~/video_subtitle_pipeline/cookies.txt
```

### 浏览器如何存储 Cookie

不同浏览器的 Cookie 存储位置：

| 浏览器 | 存储路径（Windows） |
|--------|-------------------|
| Chrome | `%LOCALAPPDATA%\Google\Chrome\User Data\Default\Cookies` |
| Edge | `%LOCALAPPDATA%\Microsoft\Edge\User Data\Default\Cookies` |
| Firefox | `%APPDATA%\Mozilla\Firefox\Profiles\xxx.default\cookies.sqlite` |

这些文件是加密的数据库，无法直接读取，所以需要借助扩展来导出成明文的 Netscape 格式。