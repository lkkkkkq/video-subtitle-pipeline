#!/usr/bin/env python3
"""
batch.py — 批量处理多个视频（自动扫描文件夹 / 列表文件 / URL）
用法:
    # 自动扫描 videos 文件夹（推荐，把视频丢进去就行）
    python batch.py --folder ./videos --target zh --model small
 
    # 也支持列表文件（每行一个路径或 URL）
    python batch.py --list urls.txt --target zh --model small
"""
import argparse
import json
from pathlib import Path
from datetime import datetime
 
from main import run_pipeline
 
VIDEO_EXTENSIONS = {".mp4", ".mkv", ".avi", ".mov", ".flv", ".webm", ".ts", ".m4v"}
 
 
def scan_folder(folder: str) -> list:
    """扫描文件夹中所有视频文件（含子文件夹），按文件名排序"""
    folder_path = Path(folder)
    if not folder_path.exists():
        raise FileNotFoundError(f"文件夹不存在: {folder}")
    files = sorted([
        str(p) for p in folder_path.rglob("*")
        if p.suffix.lower() in VIDEO_EXTENSIONS
    ])
    return files
 
 
def load_list_file(file_path: str) -> list:
    """读取列表文件，每行一个路径或 URL，# 开头为注释"""
    entries = []
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                entries.append(line)
    return entries
 
 
def is_local_file(entry: str) -> bool:
    return not entry.startswith("http://") and not entry.startswith("https://")
 
 
def main():
    p = argparse.ArgumentParser(description="批量视频字幕处理")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--folder", help="自动扫描该文件夹下所有视频文件")
    src.add_argument("--list", dest="list_file", help="列表文件（每行一个路径或 URL）")
    p.add_argument("--target", default="zh")
    p.add_argument("--model", default="small",
                   choices=["tiny", "base", "small", "medium", "large"])
    p.add_argument("--output", default="./output")
    p.add_argument("--backend", default="google", choices=["google", "helsinki"])
    p.add_argument("--no-bilingual", action="store_true")
    args = p.parse_args()
 
    # 获取待处理列表
    if args.folder:
        entries = scan_folder(args.folder)
        print(f"扫描文件夹: {args.folder}")
        print(f"发现 {len(entries)} 个视频文件:")
        for f in entries:
            print(f"  {Path(f).name}")
    else:
        entries = load_list_file(args.list_file)
 
    if not entries:
        print("没有找到任何视频，退出。")
        return
 
    print(f"\n共 {len(entries)} 个视频待处理\n{'='*50}")
 
    results = []
    failed = []
 
    for idx, entry in enumerate(entries, 1):
        print(f"\n[{idx}/{len(entries)}] {Path(entry).name if is_local_file(entry) else entry}")
        try:
            if is_local_file(entry):
                file_path = Path(entry)
                if not file_path.exists():
                    raise FileNotFoundError(f"文件不存在: {entry}")
                output = run_pipeline(
                    local_file=str(file_path),
                    target_lang=args.target,
                    whisper_model=args.model,
                    output_dir=args.output,
                    translation_backend=args.backend,
                    bilingual=not args.no_bilingual,
                )
            else:
                output = run_pipeline(
                    url=entry,
                    target_lang=args.target,
                    whisper_model=args.model,
                    output_dir=args.output,
                    translation_backend=args.backend,
                    bilingual=not args.no_bilingual,
                )
            results.append({"entry": entry, "status": "success",
                            **{k: str(v) for k, v in output.items()}})
        except Exception as e:
            print(f"  ✗ 失败: {e}")
            failed.append({"entry": entry, "error": str(e)})
 
    # 保存报告
    report = {
        "timestamp": datetime.now().isoformat(),
        "total": len(entries),
        "success": len(results),
        "failed": len(failed),
        "results": results,
        "failures": failed,
    }
    report_path = Path(args.output) / "batch_report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
 
    print(f"\n{'='*50}")
    print(f"完成: {len(results)} 成功, {len(failed)} 失败")
    print(f"报告: {report_path}")
 
 
if __name__ == "__main__":
    main()