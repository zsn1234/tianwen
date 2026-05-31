#!/usr/bin/env python3
"""
对比本地开普勒近似与 NASA Horizons 日心位置（需网络）。

  python scripts/compare_horizons.py
  python scripts/compare_horizons.py --date 2026-06-15 --json
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from solar_system.console_utf8 import ensure_utf8_stdio
from solar_system.horizons_compare import compare_planets_to_horizons


def main() -> None:
    ensure_utf8_stdio()
    p = argparse.ArgumentParser(description="开普勒近似 vs Horizons 日心位置")
    p.add_argument("--date", default=None, help="UTC 时刻，默认当前")
    p.add_argument("--tolerance", type=float, default=0.05, help="允许误差 AU（默认 0.05）")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()

    when = datetime.now(timezone.utc)
    if args.date:
        when = datetime.strptime(args.date.replace("T", " "), "%Y-%m-%d %H:%M").replace(
            tzinfo=timezone.utc,
        )

    rows = compare_planets_to_horizons(when, tolerance_au=args.tolerance)
    if args.json:
        print(json.dumps({"when_utc": when.isoformat(), "rows": rows}, ensure_ascii=False, indent=2))
        return

    print(f"时刻 UTC: {when.isoformat()}  引擎: jpl_approx  容差: {args.tolerance} AU")
    print(f"{'天体':<10}{'Δ(AU)':>10}{'结果':>8}")
    print("-" * 32)
    for r in rows:
        if "error" in r:
            print(f"{r['body']:<10}{'—':>10}{'失败':>8}")
        else:
            mark = "通过" if r["ok"] else "偏大"
            print(f"{r['body']:<10}{r['delta_au']:>10.4f}{mark:>8}")
    failed = [r for r in rows if not r.get("ok") and "error" not in r]
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
