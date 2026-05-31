#!/usr/bin/env python3
"""最近恒星系统 3D 图（CLI）。"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from solar_system.nearest_star_systems import (  # noqa: E402
    build_nearest_systems_figure,
    load_nearest_star_systems,
)
from solar_system.star_system_interior import (  # noqa: E402
    build_interior_figure,
    resolve_interior,
)
from solar_system.nearby_stars_100ly import cache_covers_max_ly, ensure_gaia_cache_100ly  # noqa: E402


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="绘制距太阳最近恒星系统 3D 图")
    parser.add_argument("--max-ly", type=float, default=25.0, help="搜索半径（光年）")
    parser.add_argument("--limit", type=int, default=40, help="显示系统数量上限")
    parser.add_argument(
        "--save",
        default="output/nearest_star_systems.html",
        help="输出 HTML",
    )
    parser.add_argument("--fetch", action="store_true", help="必要时从 Gaia 下载")
    parser.add_argument("--open", action="store_true", help="生成后打开浏览器")
    parser.add_argument(
        "--interior",
        metavar="SYSTEM_ID",
        help="导出指定系统内部结构 HTML（如 alf_cen、sirius）",
    )
    args = parser.parse_args()

    fetch_ly = max(args.max_ly, 80.0)
    if args.fetch or not cache_covers_max_ly(fetch_ly):
        print(f"下载 Gaia ≤{fetch_ly:.0f} ly…")
        ensure_gaia_cache_100ly(max_ly=fetch_ly)

    systems = load_nearest_star_systems(max_ly=args.max_ly, limit=args.limit)
    if not systems:
        print("无系统数据", file=sys.stderr)
        return 1

    if args.interior:
        sid = args.interior
        sys = next((s for s in systems if s.get("system_id") == sid), None)
        if not sys:
            print(f"未找到系统 {sid}", file=sys.stderr)
            return 1
        interior = resolve_interior(sys)
        fig = build_interior_figure(interior)
        out = Path(args.save).with_name(f"interior_{sid}.html")
        out.parent.mkdir(parents=True, exist_ok=True)
        fig.write_html(str(out), include_plotlyjs="cdn")
        print(f"已写入 {out.resolve()} · {interior.label_zh}")
        if args.open:
            import webbrowser
            webbrowser.open(out.resolve().as_uri())
        return 0

    fig = build_nearest_systems_figure(systems, max_ly=args.max_ly)
    out = Path(args.save)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.write_html(str(out), include_plotlyjs="cdn")
    print(f"已写入 {out.resolve()} · {len(systems)} 个系统")
    print(f"最近: {systems[0]['system_label']} ({systems[0]['distance_ly']:.2f} ly)")

    if args.open:
        import webbrowser

        webbrowser.open(out.resolve().as_uri())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
