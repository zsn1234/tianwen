#!/usr/bin/env python3
"""从 NASA Horizons 查询单天体日心位置（需网络）。"""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from solar_system.horizons import fetch_helio_ecliptic_au


def main() -> None:
    p = argparse.ArgumentParser(description="查询 Horizons 日心黄道坐标 (AU)")
    p.add_argument("target", help="Horizons 目标，如 499 (冥王星), 599 (木星)")
    p.add_argument("--date", default=None, help="UTC 时间，默认当前")
    args = p.parse_args()

    when = datetime.now(timezone.utc)
    if args.date:
        when = datetime.strptime(args.date.replace("T", " "), "%Y-%m-%d %H:%M").replace(
            tzinfo=timezone.utc,
        )

    pos = fetch_helio_ecliptic_au(args.target, when)
    if pos is None:
        print("查询失败（网络或 Horizons 响应）", file=sys.stderr)
        sys.exit(1)
    print(f"目标: {args.target}  时刻: {when.isoformat()}")
    print(f"日心黄道 (AU): X={pos[0]:.6f}  Y={pos[1]:.6f}  Z={pos[2]:.6f}")


if __name__ == "__main__":
    main()
