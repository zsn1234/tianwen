#!/usr/bin/env python3
"""命令行导出太阳系交互 HTML。"""

from __future__ import annotations

import argparse
from pathlib import Path

from solar_system.console_utf8 import ensure_utf8_stdio
from solar_system.galaxy_catalog import set_scene_origin
from solar_system.galaxy_interactive import plot_galaxy_interactive
from solar_system.galaxy_solar_system import animation_span_one_slowest_orbit


def main() -> None:
    ensure_utf8_stdio()
    set_scene_origin("heliocentric")
    p = argparse.ArgumentParser(description="太阳系 3D 交互模型（Plotly HTML）")
    p.add_argument("--save", default="output/solar_system_interactive.html", help="输出 HTML 路径")
    p.add_argument("--open", action="store_true", help="生成后在浏览器打开")
    p.add_argument("--animate", action="store_true", help="导出带历元动画的 HTML（实验性，默认仅静态）")
    p.add_argument("--no-loop", action="store_true", help="播放到末帧后停止，不循环")
    p.add_argument(
        "--anim-days",
        type=float,
        default=None,
        help="动画跨度（天）；默认=八大行星最慢者公转一圈",
    )
    p.add_argument("--anim-frames", type=int, default=36, help="动画帧数")
    p.add_argument("--kly-per-au", type=float, default=0.15, help="显示比例 kly/AU")
    p.add_argument("--no-orbits", action="store_true", help="不绘制轨道")
    p.add_argument("--moons", action="store_true", help="显示主要卫星")
    p.add_argument("--all-bodies", action="store_true", help="含小行星/彗星")
    p.add_argument("--focus", default="sol_earth", help="初始焦点 id，如 sol_mars")
    args = p.parse_args()
    scope = "all" if args.all_bodies else ("major_moons" if args.moons else "major")
    anim_days = args.anim_days
    if args.animate and anim_days is None:
        anim_days, _, slow_zh = animation_span_one_slowest_orbit(scope=scope)
        print(f"动画周期: 最慢行星一圈（{slow_zh}，{anim_days:,.0f} 天）")

    out = Path(args.save)
    out.parent.mkdir(parents=True, exist_ok=True)
    if not args.animate:
        from solar_system.galaxy_interactive import plot_galaxy_interactive as _plot

        fig = _plot(
            disk_stars=0,
            halo_stars=0,
            show_disk=False,
            show_halo=False,
            show_arms=False,
            show_landmarks=False,
            show_navigable=False,
            show_ring=False,
            show_solar_system=True,
            show_solar_orbits=not args.no_orbits,
            show_solar_moons=args.moons,
            solar_epoch=None,
            animate_solar=False,
            rotate_galaxy=False,
            show_schematic_landmarks=False,
            show_local_neighborhood=False,
            show_all_solar_bodies=args.all_bodies,
            solar_display_kly_per_au=args.kly_per_au,
            view_mode="solar",
            scene_origin="heliocentric",
            camera="solar_system",
            focus_body_id=args.focus,
            save_path=out,
            show=args.open,
        )
        print(f"已生成太阳系静态模型: {out.resolve()}")
        return

    plot_galaxy_interactive(
        disk_stars=0,
        halo_stars=0,
        show_disk=False,
        show_halo=False,
        show_arms=False,
        show_landmarks=False,
        show_navigable=False,
        show_ring=False,
        show_solar_system=True,
        show_solar_orbits=not args.no_orbits,
        show_solar_moons=args.moons,
        animate_solar=True,
        rotate_galaxy=False,
        animation_span_days=anim_days or 365.25,
        animation_frames=args.anim_frames,
        animation_loop=not args.no_loop,
        animation_autoplay=True,
        show_schematic_landmarks=False,
        show_local_neighborhood=False,
        show_all_solar_bodies=args.all_bodies,
        solar_display_kly_per_au=args.kly_per_au,
        view_mode="solar",
        scene_origin="heliocentric",
        camera="solar_system",
        focus_body_id=args.focus,
        save_path=out,
        show=args.open,
    )
    print(f"已生成太阳系交互模型: {out.resolve()}")


if __name__ == "__main__":
    main()
