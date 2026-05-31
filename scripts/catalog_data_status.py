#!/usr/bin/env python3
"""打印 CSV 目录与开普勒覆盖情况。"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from solar_system.catalog import all_bodies
from solar_system.catalog_csv import catalog_csv_summary, load_kepler_elements_csv
from solar_system.jpl_approx import _ELEMENTS, _KEPLER_ALIASES


def main() -> None:
    print("=== CSV 目录 ===")
    for k, v in catalog_csv_summary().items():
        print(f"  {k}: {v}")

    csv_keys = set(load_kepler_elements_csv().keys())
    missing: list[str] = []
    approx: list[str] = []
    for rec in all_bodies():
        key = rec.kepler_key
        if not key:
            continue
        resolved = _KEPLER_ALIASES.get(key, key)
        if key in csv_keys or resolved in csv_keys:
            continue
        if key in _ELEMENTS:
            approx.append(key)
        else:
            missing.append(key)

    print("\n=== 开普勒键 ===")
    print(f"  CSV 精确根数: {len(csv_keys)}")
    print(f"  内置/回退近似: {len(approx)}")
    if missing:
        print(f"  仍缺失 ({len(missing)}): {', '.join(sorted(missing)[:20])}")
    else:
        print("  全部 catalog 天体均有可用 kepler_key")


if __name__ == "__main__":
    main()
