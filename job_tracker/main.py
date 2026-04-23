from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, List

from excel_writer import load_existing_jobs, merge_jobs, write_excel
from parser import parse_from_playwright, parse_from_text_file
from scorer import score_job
from utils import ensure_dir, load_config


def build_arg_parser() -> argparse.ArgumentParser:
    """构建命令行参数。"""
    parser = argparse.ArgumentParser(description="BOSS 岗位半自动筛选 + Excel 追踪表生成器")
    parser.add_argument("--config", default="config.yaml", help="配置文件路径（YAML）")
    parser.add_argument(
        "--mode",
        choices=["file", "playwright"],
        default="file",
        help="输入模式：file=从txt/md/html/json读取；playwright=读取当前手动打开网页",
    )
    parser.add_argument("--input", default="", help="当 mode=file 时，输入文件路径")
    parser.add_argument("--output", default="output/boss_job_tracker.xlsx", help="Excel 输出文件路径")
    parser.add_argument("--headless", action="store_true", help="playwright 模式下是否无头运行（默认否）")
    return parser


def score_and_format(rows: List[Dict[str, str]], cfg: Dict) -> List[Dict[str, str]]:
    """对解析后的岗位逐条评分并补齐输出字段。"""
    enriched = []
    for row in rows:
        result = score_job(row, cfg)
        row["AI相关度评分（0-100）"] = result.ai_score
        row["我的匹配度评分（0-100）"] = result.match_score
        row["匹配等级（高 / 中 / 低）"] = result.match_level
        row["结论（建议投递 / 可备选 / 不建议）"] = result.conclusion
        row["结论原因"] = "；".join(result.reasons)

        for manual_col in ["是否已投", "投递日期", "沟通状态", "面试状态", "备注"]:
            row.setdefault(manual_col, "")

        enriched.append(row)
    return enriched


def run() -> None:
    """程序入口。"""
    args = build_arg_parser().parse_args()

    project_root = Path(__file__).resolve().parent
    config_path = (project_root / args.config).resolve()
    output_path = (project_root / args.output).resolve()

    cfg = load_config(config_path)
    ensure_dir(output_path.parent)

    if args.mode == "file":
        if not args.input:
            raise ValueError("mode=file 时必须传入 --input 文件路径")
        input_path = Path(args.input).resolve()
        rows = parse_from_text_file(input_path)
    else:
        rows = parse_from_playwright(headless=args.headless)

    scored_rows = score_and_format(rows, cfg)

    existing_df = load_existing_jobs(output_path)
    merged_df = merge_jobs(existing_df, scored_rows)
    write_excel(output_path, merged_df)

    print(f"已完成，共写入 {len(merged_df)} 条岗位。")
    print(f"输出文件: {output_path}")


if __name__ == "__main__":
    run()
