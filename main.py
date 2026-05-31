#!/usr/bin/env python3
"""运行太阳系模型，打印各天体位置与完整档案。"""

from __future__ import annotations

import json
import sys

from solar_system import SolarSystemModel
from solar_system.console_utf8 import ensure_utf8_stdio


def _fmt_mass(m: float | None) -> str:
    if m is None:
        return "—"
    if m >= 1e24:
        return f"{m / 1e24:.3f}×10²⁴ kg"
    if m >= 1e20:
        return f"{m / 1e20:.2f}×10²⁰ kg"
    return f"{m:.2e} kg"


def main() -> None:
    ensure_utf8_stdio()
    argv = sys.argv[1:]
    if "--moon" in argv:
        from solar_system.moon import print_moon_phase
        model = SolarSystemModel()
        print_moon_phase(model)
        return

    if "--observe" in argv:
        from solar_system.observe import print_sky_table
        min_elong = 0.0
        for i, a in enumerate(argv):
            if a == "--min-elongation" and i + 1 < len(argv):
                min_elong = float(argv[i + 1])
        model = SolarSystemModel()
        print_sky_table(model, min_elongation=min_elong)
        return

    if "--list" in argv or "-l" in argv:
        from solar_system.catalog import catalog_summary, ordered_for_display
        print(f"天体总数: {len(ordered_for_display())}")
        for k, v in sorted(catalog_summary().items()):
            print(f"  {k}: {v}")
        print()
        for r in ordered_for_display():
            parent = f" ← {r.parent_id}" if r.parent_id else ""
            print(f"  {r.id:<18} {r.name_zh:<16} [{r.body_type}]{parent}")
        return

    detail = "--detail" in argv or "-d" in argv
    filter_type = None
    filter_parent = None
    for i, a in enumerate(argv):
        if a == "--type" and i + 1 < len(argv):
            filter_type = argv[i + 1]
        if a == "--parent" and i + 1 < len(argv):
            filter_parent = argv[i + 1]

    frame = "heliocentric"
    for i, a in enumerate(argv):
        if a == "--frame" and i + 1 < len(argv):
            frame = argv[i + 1]
    if frame not in ("heliocentric", "geocentric"):
        frame = "heliocentric"

    model = SolarSystemModel(frame=frame)
    data = model.as_dict()

    print("=" * 72)
    print(f"太阳系完整模型（{data['reference']}，单位 AU）")
    print(f"时刻 (UTC): {data['epoch_utc']}")
    print(f"计算引擎: {data['engine']} — {data['engine_note']}")
    print(f"天体数量: {data['body_count']}")
    if detail:
        from solar_system.catalog import catalog_summary
        parts = ", ".join(f"{k}={v}" for k, v in sorted(catalog_summary().items()))
        print(f"档案分类: {parts}")
    if data["engine"] == "jpl_approx":
        print("提示: 将 de421.bsp 放入 data/ 可启用高精度星历 (见 README)")
    print("=" * 72)

    if detail:
        print(
            f"{'名称':<14} {'类型':<10} {'父天体':<8} {'X':>10} {'Y':>10} {'Z':>10} "
            f"{'距太阳':>10} {'直径km':>9} {'公转天':>10}"
        )
        print("-" * 72)
        for body in data["bodies"]:
            if filter_type and body.get("body_type") != filter_type:
                continue
            if filter_parent and body.get("parent_id") != filter_parent:
                continue
            if body["distance_au"] != body["distance_au"]:
                coord = "—" * 3
                dist_s = "—"
            else:
                coord = f"{body['x_au']:10.4f}{body['y_au']:10.4f}{body['z_au']:10.4f}"
                dist_s = f"{body['distance_au']:10.4f}"
            parent = body.get("parent_id") or "—"
            period = body.get("orbital_period_days")
            period_s = f"{period:10.1f}" if period else "—" * 10
            print(
                f"{body['name_zh']:<14}{body.get('body_type', ''):<10}{parent:<8}"
                f"{coord}{dist_s}{body['diameter_km']:9.0f}{period_s}"
            )
            desc = body.get("description", "")
            if desc:
                print(f"    {desc}")
    else:
        print(f"{'天体':<14} {'X (AU)':>12} {'Y (AU)':>12} {'Z (AU)':>12} {'距太阳 (AU)':>12}")
        print("-" * 72)
        for body in data["bodies"]:
            if filter_type and body.get("body_type") != filter_type:
                continue
            if filter_parent and body.get("parent_id") != filter_parent:
                continue
            if body["distance_au"] != body["distance_au"]:
                print(f"{body['name_zh']:<14}{'—':>12}{'—':>12}{'—':>12}{'—':>12}")
            else:
                print(
                    f"{body['name_zh']:<14}"
                    f"{body['x_au']:12.6f}{body['y_au']:12.6f}{body['z_au']:12.6f}"
                    f"{body['distance_au']:12.6f}"
                )

    if "--json" in sys.argv:
        print()
        print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
