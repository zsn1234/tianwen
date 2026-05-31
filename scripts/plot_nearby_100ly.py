#!/usr/bin/env python3
"""邻近恒星邻域地心三维星图（CLI，默认 80 ly）。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from solar_system.nearby_stars_100ly import (  # noqa: E402
    build_nearby_stars_figure,
    cache_covers_max_ly,
    catalog_note,
    coverage_hint,
    ensure_gaia_cache_100ly,
    load_records_within_ly,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="绘制邻近恒星 3D 图（Plotly HTML，默认 80 ly）")
    parser.add_argument("--max-ly", type=float, default=80.0, help="最大距离（光年）")
    parser.add_argument(
        "--save",
        default="output/nearby_stars_80ly.html",
        help="输出 HTML 路径",
    )
    parser.add_argument("--open", action="store_true", help="生成后在浏览器打开")
    parser.add_argument(
        "--fetch",
        action="store_true",
        help="若本地缓存未覆盖 max-ly，先从 Gaia 下载",
    )
    args = parser.parse_args()

    if args.fetch or not cache_covers_max_ly(args.max_ly):
        print(f"下载 Gaia ≤{args.max_ly:.0f} ly 数据…")
        ensure_gaia_cache_100ly(max_ly=args.max_ly)
    records = load_records_within_ly(max_ly=args.max_ly)
    hint = coverage_hint(records, max_ly=args.max_ly)
    if not records:
        print(hint or "无记录", file=sys.stderr)
        return 1

    fig = build_nearby_stars_figure(records, max_ly=args.max_ly)
    out = Path(args.save)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.write_html(str(out), include_plotlyjs="cdn")
    print(f"已写入 {out.resolve()} · {len(records)} 颗星")
    note = catalog_note()
    if note:
        print(f"数据说明: {note}")
    print(f"最远收录: {float(records[-1]['distance_ly']):.2f} ly")
    if hint:
        print(f"提示: {hint}")

    if args.open:
        import webbrowser

        webbrowser.open(out.resolve().as_uri())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
