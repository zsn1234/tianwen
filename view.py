#!/usr/bin/env python3
"""太阳系 3D 可视化入口（默认：轨道 + 行星动画 + 周边宇宙）。"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone

from solar_system import SolarSystemModel
from solar_system.model_cache import get_model
from solar_system.body_constants import ORBIT_REF_ALIASES, orbital_period_days, resolve_orbit_ref
from solar_system.console_utf8 import ensure_utf8_stdio
from solar_system.visualize import _body_label_zh, _resolve_simulation_days, _slowest_in_view, show_solar_system


def _parse_when(raw: str) -> datetime:
    text = raw.replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    raise ValueError(raw)


def main() -> None:
    ensure_utf8_stdio()
    parser = argparse.ArgumentParser(
        description="太阳系 3D：轨道动画 + 以最慢行星为周期循环 + 邻近恒星/星系",
    )
    parser.add_argument("--date", help="UTC 日期时间，如 2024-06-21 或 2024-06-21T12:00")
    parser.add_argument("--save", metavar="PATH", help="保存当前画面 PNG")
    parser.add_argument("--show", action="store_true", help="保存时仍弹窗")
    parser.add_argument("--static", action="store_true", help="仅静态图，不播放动画")
    parser.add_argument("--no-orbits", action="store_true", help="不绘制参考轨道圆")
    parser.add_argument("--no-trails", action="store_true", help="不绘制完整轨迹线")
    parser.add_argument("--no-cosmic", action="store_true", help="不显示邻近恒星与星系")
    parser.add_argument("--trail-days", type=int, default=None, help="轨迹天数（默认与模拟时长一致）")
    parser.add_argument(
        "--view",
        choices=("full", "inner", "belt", "giants", "outer", "kuiper", "sky", "stellar", "galaxy"),
        default="full",
        help="full/inner/belt/giants/outer/kuiper/stellar/galaxy",
    )
    parser.add_argument(
        "--frame",
        choices=("heliocentric", "geocentric"),
        default="heliocentric",
        help="坐标系：日心或地心（地球在原点）",
    )
    parser.add_argument(
        "--scale",
        choices=("symbolic", "true_ratio", "true_au"),
        default=None,
        help="symbolic / true_ratio / true_au",
    )
    parser.add_argument("--no-rings", action="store_true", help="不绘制土星环")
    parser.add_argument("--days", type=float, default=None, help="模拟天数（默认=最慢天体公转一圈）")
    parser.add_argument(
        "--orbit-ref",
        choices=tuple(ORBIT_REF_ALIASES.keys()),
        default=None,
        help="手动指定参考行星公转周期",
    )
    parser.add_argument("--orbits", type=float, default=1.0, help="参考行星公转圈数")
    parser.add_argument(
        "--no-repeat",
        action="store_true",
        help="动画不循环（默认循环播放）",
    )
    parser.add_argument("--frames", type=int, default=360, help="动画帧数")
    parser.add_argument("--fps", type=int, default=24, help="动画帧率")
    parser.add_argument("--save-animation", metavar="PATH", help="导出 GIF/MP4")
    parser.add_argument("--city", help="观星城市（sky 视图），如 beijing / 上海")
    parser.add_argument("--lat", type=float, default=None, help="观星用地纬度")
    parser.add_argument("--lon", type=float, default=None, help="观星用地经度")
    parser.add_argument("--min-elongation", type=float, default=10.0, help="星空图最小距日角距")
    parser.add_argument(
        "--observe-mode",
        choices=("score", "week", "twilight", "moon", "night", "all"),
        default=None,
        help="观星模式（不打开 3D）：score/week/twilight/moon/night/all",
    )
    parser.add_argument("--bortle", type=int, default=5, help="光害波特尔 1–9（观星评分）")
    parser.add_argument("--tz", type=float, default=8.0, help="本地时区偏移")
    parser.add_argument("--local-hour", type=float, default=21.0, help="预报当地时刻")
    parser.add_argument("--at-night", action="store_true", help="自动选取夜晚最佳观星时刻")
    parser.add_argument("--json", action="store_true", help="评分/预报输出 JSON")
    parser.add_argument(
        "--no-trajectory-cache",
        action="store_true",
        help="禁用动画轨迹磁盘缓存",
    )
    parser.add_argument(
        "--clear-trajectory-cache",
        action="store_true",
        help="清空 data/cache/trajectories 后退出",
    )
    args = parser.parse_args()

    if args.clear_trajectory_cache:
        from solar_system.trajectory_cache import clear_trajectory_cache
        n = clear_trajectory_cache()
        print(f"已删除 {n} 个轨迹缓存文件")
        return

    when: datetime | None = None
    if args.date:
        try:
            when = _parse_when(args.date)
        except ValueError:
            print("无法解析日期:", args.date, file=sys.stderr)
            sys.exit(1)

    scale = args.scale
    if scale is None:
        scale = "true_au" if args.view == "inner" else "true_ratio"
    show_cosmic = not args.no_cosmic and args.view in ("full", "outer")

    if args.observe_mode:
        from solar_system.locations import resolve_location
        from solar_system.moon import print_moon_phase
        from solar_system.stargazing import print_stargazing_score, print_week_forecast, week_forecast
        from solar_system.twilight import print_twilight_table
        try:
            if args.city:
                lat, lon, loc = resolve_location(city=args.city)
            elif args.lat is not None and args.lon is not None:
                lat, lon, loc = args.lat, args.lon, f"{args.lat}°N {args.lon}°E"
            else:
                lat, lon, loc = resolve_location()
        except ValueError as e:
            print(e, file=sys.stderr)
            sys.exit(1)
        if args.at_night or (args.observe_mode in ("score", "all") and when is None):
            from solar_system.night_planner import best_hour_for_night
            obs_day = (when or datetime.now(timezone.utc)).date()
            got = best_hour_for_night(
                obs_day, lat, lon, tz_hours=args.tz, bortle=args.bortle,
                prefer_evening=True,
            )
            if got:
                lh, _, when = got
                print(f"夜晚推荐: 当地 {int(lh):02d}:{int((lh % 1) * 60):02d}  UTC {when.isoformat()}")
            elif when is None:
                when = datetime.now(timezone.utc)
        model = get_model(when, frame="geocentric")
        print(f"观星模式 · {args.observe_mode} · {loc} · {model.when.isoformat()}\n")
        if args.observe_mode in ("moon", "all"):
            print_moon_phase(model)
            print()
        if args.observe_mode in ("twilight", "all"):
            print_twilight_table(model, lat, lon, location_label=loc, tz_hours=args.tz)
            print()
        if args.observe_mode in ("score", "all"):
            s = print_stargazing_score(model, lat, lon, location_label=loc, bortle=args.bortle)
            if args.json:
                print(json.dumps(s.to_dict(), ensure_ascii=False, indent=2))
            print()
        if args.observe_mode in ("week", "all"):
            rows = week_forecast(
                lat, lon, model.when, local_hour=args.local_hour, tz_hours=args.tz,
                bortle=args.bortle, at_best_hour=args.at_night,
            )
            print_week_forecast(
                lat, lon, model.when, location_label=loc,
                local_hour=args.local_hour, tz_hours=args.tz, bortle=args.bortle,
                at_best_hour=args.at_night, rows=rows,
            )
            if args.json:
                print(json.dumps(rows, ensure_ascii=False, indent=2))
            print()
        if args.observe_mode in ("night", "all"):
            from solar_system.night_planner import print_night_curve
            obs_day = model.when.date()
            rows = print_night_curve(
                obs_day, lat, lon, location_label=loc, tz_hours=args.tz, bortle=args.bortle,
            )
            if args.json:
                print(json.dumps(rows, ensure_ascii=False, indent=2))
        return

    frame = "geocentric" if args.view == "sky" else args.frame
    model = SolarSystemModel(when=when, frame=frame)
    animate = False
    show_window = args.show or (not args.save and not args.save_animation)

    print(f"引擎: {model.engine}  时刻: {model.when.isoformat()}")
    print(f"坐标系: {frame}  视图: {args.view}  比例: {scale}  模式: {'动画+轨道' if animate else '静态'}")

    if args.view == "sky":
        from solar_system.locations import resolve_location
        from solar_system.sky_chart import plot_sky_chart
        try:
            if args.city:
                lat, lon, loc = resolve_location(city=args.city)
            elif args.lat is not None and args.lon is not None:
                lat, lon, loc = args.lat, args.lon, f"{args.lat}°N {args.lon}°E"
            else:
                lat, lon, loc = resolve_location()
        except ValueError as e:
            print(e, file=sys.stderr)
            sys.exit(1)
        plot_sky_chart(
            model,
            min_elongation=args.min_elongation,
            lat_deg=lat,
            lon_deg=lon,
            show_all_layers=True,
            show_constellations=True,
            show_info_panel=True,
            chart_mode="altaz",
            gear="binocular",
            title=f"星空图 · {loc}",
            save_path=args.save,
            show=show_window,
        )
        return

    if args.view not in ("stellar", "galaxy"):
        sim_days, sim_note = _resolve_simulation_days(
            args.days, view=args.view, orbit_ref=args.orbit_ref, orbits=args.orbits,
        )
        if args.days is None and not args.orbit_ref:
            slowest, period = _slowest_in_view(args.view)
            print(f"模拟时长: {sim_days:.0f} 天 — {sim_note}")
            print(f"  （当前视图最慢: {_body_label_zh(slowest)}，约 {period:.0f} 天/圈）")
        else:
            print(f"模拟时长: {sim_days:.0f} 天 — {sim_note}")
        if not args.no_repeat and animate:
            print("动画: 循环播放（以最慢天体一圈为周期）")

    show_solar_system(
        model,
        animate=animate,
        days=args.days,
        orbit_ref=args.orbit_ref,
        orbits=args.orbits,
        repeat=not args.no_repeat,
        frames=args.frames,
        fps=args.fps,
        scale=scale,
        view=args.view,
        show_cosmic=show_cosmic,
        show_orbits=not args.no_orbits,
        show_trails=not args.no_trails,
        trail_days=args.trail_days,
        saturn_rings=not args.no_rings,
        save_path=args.save,
        save_animation=args.save_animation,
        show=show_window,
        use_trajectory_cache=not args.no_trajectory_cache,
    )


if __name__ == "__main__":
    main()
