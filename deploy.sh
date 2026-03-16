#!/bin/bash
# deploy.sh — 服务器一键部署脚本 (Ubuntu/Debian)
# 用法: chmod +x deploy.sh && ./deploy.sh

set -e  # 遇错退出

echo "====================================="
echo "  视频字幕流水线 — 服务器部署脚本"
echo "====================================="

# ── 1. 系统依赖 ───────────────────────────────────────────────────────────────
echo -e "\n[1/5] 安装系统依赖..."
sudo apt-get update -q
sudo apt-get install -y \
    ffmpeg \
    python3.11 \
    python3.11-venv \
    python3-pip \
    git \
    fonts-noto-cjk \          # 中文字体（字幕显示用）
    libsndfile1               # Whisper 音频解码依赖

echo "      ✓ FFmpeg: $(ffmpeg -version 2>&1 | head -1)"
echo "      ✓ Python: $(python3.11 --version)"

# ── 2. Python 虚拟环境 ────────────────────────────────────────────────────────
echo -e "\n[2/5] 创建 Python 虚拟环境..."
python3.11 -m venv venv
source venv/bin/activate

pip install --upgrade pip -q

# ── 3. 安装 Python 依赖 ───────────────────────────────────────────────────────
echo -e "\n[3/5] 安装 Python 包..."

# 核心包
pip install -q \
    yt-dlp \
    openai-whisper \
    deep-translator

# 如需 Helsinki 离线翻译，取消注释以下行：
# pip install -q transformers sentencepiece
# pip install -q torch --index-url https://download.pytorch.org/whl/cpu  # CPU 版 PyTorch

echo "      ✓ 所有 Python 包安装完成"

# ── 4. 验证安装 ───────────────────────────────────────────────────────────────
echo -e "\n[4/5] 验证安装..."
python3 -c "import whisper; print('      ✓ whisper OK')"
python3 -c "import yt_dlp; print('      ✓ yt_dlp OK')"
python3 -c "from deep_translator import GoogleTranslator; print('      ✓ deep_translator OK')"
ffmpeg -version > /dev/null 2>&1 && echo "      ✓ FFmpeg OK"

# ── 5. 创建输出目录 ───────────────────────────────────────────────────────────
echo -e "\n[5/5] 初始化目录..."
mkdir -p output logs

# ── 生成便捷运行脚本 ──────────────────────────────────────────────────────────
cat > run.sh << 'EOF'
#!/bin/bash
source venv/bin/activate
python main.py "$@"
EOF
chmod +x run.sh

cat > run_batch.sh << 'EOF'
#!/bin/bash
source venv/bin/activate
python batch.py "$@"
EOF
chmod +x run_batch.sh

echo ""
echo "====================================="
echo "  部署完成！"
echo "====================================="
echo ""
echo "使用示例:"
echo "  # 单个视频（YouTube，翻译成中文）"
echo "  ./run.sh --url 'https://youtube.com/watch?v=xxx' --target zh"
echo ""
echo "  # 使用更大的 Whisper 模型（精度更高）"
echo "  ./run.sh --url 'https://youtube.com/watch?v=xxx' --target zh --model medium"
echo ""
echo "  # 本地视频文件"
echo "  ./run.sh --file video.mp4 --target en"
echo ""
echo "  # 批量处理（urls.txt 每行一个 URL）"
echo "  ./run_batch.sh urls.txt --target zh"
echo ""
echo "  # 使用离线 Helsinki 翻译（不需要联网）"
echo "  ./run.sh --url '...' --target zh --backend helsinki"
