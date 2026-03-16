"""
translator.py — 翻译模块
支持两个后端：
  - google   : deep-translator 调用 Google 免费翻译（联网，有速率限制）
  - helsinki : HuggingFace Helsinki-NLP/opus-mt 本地模型（完全离线，无限制）
"""
import time
from typing import List


# ─── 公共入口 ────────────────────────────────────────────────────────────────

def translate_segments(
    texts: List[str],
    source: str,
    target: str,
    backend: str = "google",
) -> List[str]:
    """
    批量翻译文本列表。
    source/target 使用 ISO 639-1 代码（zh, en, ja, ko, fr, de, es ...）
    """
    if backend == "helsinki":
        return _translate_helsinki(texts, source, target)
    else:
        return _translate_google(texts, source, target)


# ─── Google 后端 (deep-translator) ──────────────────────────────────────────

def _translate_google(texts: List[str], source: str, target: str) -> List[str]:
    try:
        from deep_translator import GoogleTranslator
    except ImportError:
        raise ImportError("请安装 deep-translator: pip install deep-translator")

    # Google 翻译语言代码映射（部分差异）
    lang_map = {"zh": "zh-CN", "zh-TW": "zh-TW"}
    src = lang_map.get(source, source)
    tgt = lang_map.get(target, target)

    translator = GoogleTranslator(source=src, target=tgt)
    results = []

    # 分批翻译（避免单次请求过长）
    BATCH_CHARS = 4000
    batch, batch_indices = [], []
    batch_char_count = 0

    def flush_batch():
        if not batch:
            return
        combined = "\n||||\n".join(batch)  # 用特殊分隔符合并
        try:
            translated = translator.translate(combined)
            parts = translated.split("\n||||\n")
            # 处理分隔符被翻译或消失的情况
            if len(parts) == len(batch):
                results.extend(parts)
            else:
                # 降级：逐条翻译
                for text in batch:
                    time.sleep(0.3)
                    results.append(translator.translate(text))
        except Exception as e:
            print(f"      ⚠ 批量翻译失败，逐条重试: {e}")
            for text in batch:
                time.sleep(0.5)
                try:
                    results.append(translator.translate(text))
                except Exception:
                    results.append(text)  # 翻译失败保留原文
        batch.clear()
        batch_indices.clear()

    for i, text in enumerate(texts):
        if batch_char_count + len(text) > BATCH_CHARS and batch:
            flush_batch()
            batch_char_count = 0
            time.sleep(0.2)  # 避免触发速率限制
        batch.append(text)
        batch_indices.append(i)
        batch_char_count += len(text)

        # 进度显示
        if (i + 1) % 20 == 0:
            print(f"      翻译进度: {i+1}/{len(texts)}")

    flush_batch()
    return results


# ─── Helsinki-NLP 本地模型后端 ──────────────────────────────────────────────

def _translate_helsinki(texts: List[str], source: str, target: str) -> List[str]:
    try:
        from transformers import MarianMTModel, MarianTokenizer
    except ImportError:
        raise ImportError("请安装 transformers: pip install transformers sentencepiece")

    # Helsinki 模型名格式: Helsinki-NLP/opus-mt-{src}-{tgt}
    # 常用组合: en-zh, zh-en, en-ja, ja-en, en-ko, en-fr, en-de ...
    # 注意：中文模型用 zh，不是 zh-CN
    src_code = _normalize_helsinki_lang(source)
    tgt_code = _normalize_helsinki_lang(target)
    model_name = f"Helsinki-NLP/opus-mt-{src_code}-{tgt_code}"

    print(f"      加载 Helsinki 模型: {model_name}  (首次使用会下载 ~300MB)")
    try:
        tokenizer = MarianTokenizer.from_pretrained(model_name)
        model = MarianMTModel.from_pretrained(model_name)
    except Exception as e:
        raise RuntimeError(
            f"无法加载模型 {model_name}\n"
            f"请确认该语言对有对应模型: https://huggingface.co/Helsinki-NLP\n"
            f"原始错误: {e}"
        )

    results = []
    BATCH_SIZE = 8  # Helsinki 模型每批处理条数

    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i : i + BATCH_SIZE]
        inputs = tokenizer(batch, return_tensors="pt", padding=True,
                           truncation=True, max_length=512)
        import torch
        with torch.no_grad():
            translated_tokens = model.generate(**inputs)
        decoded = tokenizer.batch_decode(translated_tokens, skip_special_tokens=True)
        results.extend(decoded)

        if (i // BATCH_SIZE + 1) % 5 == 0:
            print(f"      翻译进度: {min(i+BATCH_SIZE, len(texts))}/{len(texts)}")

    return results


def _normalize_helsinki_lang(lang: str) -> str:
    """将语言代码标准化为 Helsinki 模型使用的格式"""
    mapping = {
        "zh-CN": "zh",
        "zh-TW": "zh",
        "zh": "zh",
        "jp": "jap",  # Helsinki 日语用 jap
    }
    return mapping.get(lang, lang)
