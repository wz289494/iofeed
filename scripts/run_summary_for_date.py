# -*- coding: utf-8 -*-
"""
按指定日期手动运行「一键阅读」日度摘要，并写入数据库。

将生成 Twitter / YouTube / arXiv 三个渠道在目标日期的日度总结，
写入各自库的 summary 表（summary_date, summary），前端按日期查询即可展示。

用法（在项目根目录执行）:
  python scripts/run_summary_for_date.py 2026-02-25
  python scripts/run_summary_for_date.py 260225

日期格式:
  - YYYY-MM-DD，如 2026-02-25
  - 或 YYMMDD，如 260225（自动补全为 20XX 年）
"""
import argparse
import sys
from datetime import datetime
from pathlib import Path

# 保证项目根在 path 中，便于导入 summary 等模块
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from summary.summary import run_daily_summaries


def parse_date(s: str) -> str:
    """
    解析命令行日期为 YYYY-MM-DD。
    支持 YYYY-MM-DD 或 YYMMDD（如 260225）。
    """
    s = s.strip()
    if not s:
        raise ValueError("日期不能为空")
    # YYYY-MM-DD
    if len(s) == 10 and s[4] == "-" and s[7] == "-":
        try:
            datetime.strptime(s, "%Y-%m-%d")
            return s
        except ValueError as e:
            raise ValueError(f"无效日期 {s}，应为 YYYY-MM-DD") from e
    # YYMMDD
    if len(s) == 6 and s.isdigit():
        try:
            year = 2000 + int(s[:2])
            month = int(s[2:4])
            day = int(s[4:6])
            d = datetime(year, month, day)
            return d.strftime("%Y-%m-%d")
        except ValueError as e:
            raise ValueError(f"无效日期 {s}，YYMMDD 解析失败") from e
    raise ValueError(f"不支持的日期格式: {s}，请使用 YYYY-MM-DD 或 YYMMDD")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="对指定日期生成 Twitter/YouTube/arXiv 一键阅读摘要并写入数据库"
    )
    parser.add_argument(
        "date",
        type=str,
        help="目标日期：YYYY-MM-DD（如 2026-02-25）或 YYMMDD（如 260225）",
    )
    args = parser.parse_args()
    try:
        date_str = parse_date(args.date)
    except ValueError as e:
        print(f"错误: {e}", file=sys.stderr)
        return 1
    print(f"目标日期: {date_str}，开始生成三渠道日度摘要并写入数据库…")
    ok = run_daily_summaries(target_date=date_str)
    if ok:
        print(f"完成。Twitter / YouTube / arXiv 的 {date_str} 摘要已写入对应 summary 表。")
        return 0
    print("部分渠道生成或写入失败，请查看上方日志。", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
