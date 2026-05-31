#!/usr/bin/env python3
"""地心观星：星空图、月相、升落时刻、行星高度、iCal 导出。"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone

from solar_system.model_cache import get_model
from solar_system.calendar_export import export_rise_set_ical
from solar_system.horizon import resolve_horizon
from solar_system.locations import list_cities, resolve_location
from solar_system.moon import plot_moon_phase, print_moon_phase
from solar_system.observe import print_sky_table
from solar_system.moon_calendar import plot_moon_calendar
from solar_system.rise_set import build_sky_schedules, print_rise_set_schedule
from solar_system.sky_chart import plot_sky_chart, print_rise_set_table
from solar_system.stargazing import (
    compute_stargazing_score,
    print_stargazing_score,
    print_week_forecast,
    week_forecast,
)
from solar_system.console_utf8 import ensure_utf8_stdio
from solar_system.twilight import print_twilight_table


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
    p = argparse.ArgumentParser(description="观星：星空图 / 月相 / 升落 / iCal")
    p.add_argument("--date", help="UTC 时间")
    p.add_argument("--city", help="城市 id 或中文名")
    p.add_argument("--lat", type=float, default=None)
    p.add_argument("--lon", type=float, default=None)
    p.add_argument("--tz", type=float, default=8.0, help="本地时区偏移（小时）")
    p.add_argument("--list-cities", action="store_true")
    p.add_argument("--min-elongation", type=float, default=10.0)
    p.add_argument("--horizon", type=float, default=None, help="自定义地平高度阈值（度）")
    p.add_argument("--refracted", action="store_true", help="折射修正地平（约 -0.566°）")
    p.add_argument("--precise", action="store_true", help="全部天体逐时赤经赤纬")
    p.add_argument("--no-precise-moon", action="store_true", help="月球也用固定历元（更快）")
    p.add_argument("--table", action="store_true")
    p.add_argument("--moon", action="store_true")
    p.add_argument("--moon-chart", action="store_true")
    p.add_argument("--altitudes", action="store_true")
    p.add_argument("--rise-set", action="store_true")
    p.add_argument("--chart", action="store_true", help="matplotlib 星空图")
    p.add_argument("--all-layers", action="store_true", help="星空图叠加全部图层")
    p.add_argument("--chart-mode", choices=("equatorial", "altaz"), default="equatorial", help="星空图坐标系")
    p.add_argument("--above-horizon", action="store_true", help="星空图仅显示地平线上目标")
    p.add_argument("--plotly", action="store_true", help="Plotly 交互星空图")
    p.add_argument("--twilight", action="store_true", help="太阳晨昏光时刻表")
    p.add_argument("--moon-calendar", action="store_true", help="绘制当月月相月历")
    p.add_argument("--year", type=int, default=None, help="月历年份（默认当前）")
    p.add_argument("--month", type=int, default=None, help="月历月份 1-12")
    p.add_argument("--bortle", type=int, default=5, help="光害波特尔 1–9（默认 5 郊区）")
    p.add_argument("--score", action="store_true", help="观星适宜度评分")
    p.add_argument("--week", action="store_true", help="未来 7 晚适宜度预报")
    p.add_argument("--local-hour", type=float, default=None, help="预报当地观测时刻（小时，默认 21 或 --at-night 最佳）")
    p.add_argument("--at-night", action="store_true", help="自动选取该日夜晚最佳观星时刻")
    p.add_argument("--night-curve", action="store_true", help="打印/绘制夜间适宜度曲线")
    p.add_argument("--json", action="store_true", help="评分/预报结果输出 JSON")
    p.add_argument("--report", metavar="PATH", help="导出观星报告 (.json / .md)")
    p.add_argument("--no-evening-bias", action="store_true", help="最佳时刻不优先傍晚")
    p.add_argument("--deepsky", action="store_true", help="深空目标推荐表")
    p.add_argument("--season", action="store_true", help="当月观星季节指南")
    p.add_argument("--constellations", action="store_true", help="星空图叠加星座连线")
    p.add_argument("--brief", action="store_true", help="今夜观星一览")
    p.add_argument("--chinese", action="store_true", help="中国传统星空指南")
    p.add_argument("--list-dso", action="store_true", help="列出深空目标库")
    p.add_argument(
        "--gear",
        choices=("eye", "binocular", "telescope"),
        default="telescope",
        help="观测设备过滤深空推荐",
    )
    p.add_argument("--stars", action="store_true", help="亮星与传统星名表")
    p.add_argument("--planets", action="store_true", help="行星观测指南")
    p.add_argument("--events", action="store_true", help="天象：行星合、流星雨")
    p.add_argument("--messier", action="store_true", help="当晚可见梅西耶天体列表")
    p.add_argument("--ngc", action="store_true", help="NGC/IC 摄影目标")
    p.add_argument("--eclipses", action="store_true", help="日月食预报日历")
    p.add_argument("--lite", action="store_true", help="精简输出（默认无参数时启用）")
    p.add_argument("--full", action="store_true", help="完整输出（全部模块，旧版默认）")
    p.add_argument("--iss", action="store_true", help="ISS 过境预报（需网络）")
    p.add_argument("--tips", action="store_true", help="观星实用技巧")
    p.add_argument("--export-dir", metavar="PATH", help="一键导出观星资料包到目录")
    p.add_argument("--exoplanets", action="store_true", help="系外行星列表（需 data/catalog 缓存）")
    p.add_argument("--exo-habitable", action="store_true", help="系外行星：宜居带粗略筛选")
    p.add_argument("--nearby-stars", action="store_true", help="邻近恒星（Gaia 缓存或静态表）")
    p.add_argument("--small-bodies", action="store_true", help="矮行星与近地天体档案摘要")
    p.add_argument("--universe", action="store_true", help="宇宙天体数据尺度说明")
    p.add_argument("--data-status", action="store_true", help="外部数据缓存状态")
    p.add_argument("--max-dist-pc", type=float, default=30.0, help="系外行星距离上限（秒差距）")
    p.add_argument("--ical", metavar="PATH", help="导出升落 iCal 日历")
    p.add_argument("--save", metavar="PATH", help="保存图或 HTML")
    p.add_argument("--no-show", action="store_true")
    args = p.parse_args()

    if args.list_dso:
        from solar_system.deep_sky import GEAR_ZH, list_all_targets
        rows = list_all_targets(gear=args.gear if args.gear != "telescope" else None)
        print(f"深空库共 {len(rows)} 个（设备≤{GEAR_ZH.get(args.gear, args.gear)}）")
        print(f"{'id':<18}{'中文':<14}{'梅西耶':>6}{'设备':<8}{'类型':<8}")
        print("-" * 56)
        for r in rows:
            m = r["messier"] if r["messier"] else "—"
            print(f"{r['id']:<18}{r['name_zh']:<14}{str(m):>6}{r['gear_zh']:<8}{r['obj_type']:<8}")
        return

    if args.list_cities:
        print(f"{'id':<14}{'名称':<10}{'纬度':>10}{'经度':>10}")
        print("-" * 48)
        for cid, zh, lat, lon in list_cities():
            print(f"{cid:<14}{zh:<10}{lat:10.4f}{lon:10.4f}")
        return

    when: datetime | None = None
    if args.date:
        try:
            when = _parse_when(args.date)
        except ValueError:
            print("无法解析日期:", args.date, file=sys.stderr)
            sys.exit(1)

    if (args.lat is None) != (args.lon is None):
        print("请同时指定 --lat 与 --lon", file=sys.stderr)
        sys.exit(1)
    try:
        if args.city:
            lat, lon, loc_label = resolve_location(city=args.city)
        elif args.lat is not None:
            lat, lon, loc_label = resolve_location(lat=args.lat, lon=args.lon)
        else:
            lat, lon, loc_label = resolve_location()
    except ValueError as e:
        print(e, file=sys.stderr)
        sys.exit(1)

    local_hour = args.local_hour if args.local_hour is not None else 21.0

    # 自动夜晚时刻
    obs_day = (when or datetime.now(timezone.utc)).date()
    if args.at_night or (args.score and when is None):
        from solar_system.night_planner import best_hour_for_night
        got = best_hour_for_night(
            obs_day, lat, lon, tz_hours=args.tz, bortle=args.bortle,
            prefer_evening=not args.no_evening_bias,
        )
        if got:
            lh, _, when = got
            local_hour = lh
            print(f"夜晚推荐时刻: 当地 {int(lh):02d}:{int((lh % 1) * 60):02d}  UTC {when.isoformat()}")
        elif when is None:
            when = datetime.now(timezone.utc)
    elif when is None:
        when = datetime.now(timezone.utc)

    model = get_model(when, frame="geocentric")
    flags = (
        args.table, args.moon, args.moon_chart, args.altitudes, args.rise_set,
        args.chart, args.plotly, args.save, args.ical, args.twilight, args.moon_calendar,
        args.score, args.week, args.night_curve, args.report,
        args.deepsky, args.season, args.brief, args.chinese,
        args.stars, args.planets, args.events, args.messier,
        args.ngc, args.eclipses, args.iss, args.tips, args.export_dir,
        args.exoplanets, args.exo_habitable, args.nearby_stars, args.small_bodies,
        args.universe, args.data_status,
    )
    has_explicit = any(flags)
    do_lite = args.lite or (not has_explicit and not args.full)
    do_full = args.full

    h_deg, h_note = resolve_horizon(
        refracted=args.refracted,
        explicit=args.horizon,
    )

    print(f"观测地: {loc_label}  ·  {model.when.isoformat()}")
    if do_lite and not has_explicit:
        print("模式: 精简（一览+评分+月相+升落+晨昏光）；完整请加 --full")
    print()

    if args.data_status:
        from solar_system.data_catalog import print_catalog_status
        print_catalog_status()
        print()

    if args.universe:
        from solar_system.data_catalog import print_universe_context
        print_universe_context()
        print()

    if args.exoplanets or args.exo_habitable:
        from solar_system.exoplanets import print_exoplanet_guide
        print_exoplanet_guide(
            max_dist_pc=args.max_dist_pc,
            habitable=args.exo_habitable,
            limit=30,
        )
        print()

    if args.nearby_stars:
        from solar_system.nearby_stars_data import print_nearby_stars_table
        print_nearby_stars_table()
        print()

    if args.small_bodies:
        from solar_system.small_bodies_archive import print_small_bodies_archive
        print_small_bodies_archive()
        print()

    if args.brief or do_lite or do_full:
        from solar_system.tonight_brief import print_tonight_brief
        print_tonight_brief(
            model, lat, lon, location_label=loc_label,
            bortle=args.bortle, gear=args.gear, tz_hours=args.tz,
        )
        print()

    if args.chinese or do_full:
        from solar_system.chinese_sky import print_chinese_sky_guide
        print_chinese_sky_guide(model.when)
        print()

    if args.stars or do_full:
        from solar_system.bright_stars import print_bright_stars
        print_bright_stars(model.when, lat, lon, location_label=loc_label)
        print()

    if args.planets or do_full:
        from solar_system.planetary_guide import print_planetary_guide
        print_planetary_guide(model, lat, lon, location_label=loc_label)
        print()

    if args.events or do_full:
        from solar_system.sky_events import print_sky_events
        print_sky_events(model, lat, lon, location_label=loc_label)
        print()

    if args.ngc:
        from solar_system.astrophoto import print_astrophoto_guide
        print_astrophoto_guide(model.when, lat, lon, location_label=loc_label, bortle=args.bortle, gear=args.gear)
        print()

    if args.eclipses:
        from solar_system.eclipses import print_eclipse_calendar
        print_eclipse_calendar(model.when.year)
        print()

    if args.iss:
        from solar_system.satellite_passes import print_iss_passes
        print_iss_passes(
            lat, lon, model.when, location_label=loc_label,
            tz_hours=args.tz, days=7,
        )
        print()

    if args.tips:
        from solar_system.observing_skills import print_observing_skills
        print_observing_skills()
        from solar_system.observing_skills import skills_for_bortle
        print(f"\n针对 Bortle {args.bortle} 的补充:")
        for t in skills_for_bortle(args.bortle):
            print(f"  · {t}")
        print()

    if args.export_dir:
        from solar_system.export_bundle import export_observing_bundle
        out = export_observing_bundle(
            args.export_dir, model, lat, lon,
            location_label=loc_label, bortle=args.bortle, gear=args.gear,
            tz_hours=args.tz, at_night=args.at_night,
            prefer_evening=not args.no_evening_bias,
        )
        print(f"已导出观星资料包: {out.resolve()}")
        print()

    if args.messier:
        from solar_system.deep_sky import messier_visible_tonight
        rows = messier_visible_tonight(model.when, lat, lon, gear=args.gear)
        print(f"当晚可见梅西耶天体（≥15°，设备≤{args.gear}）: {len(rows)} 个")
        for r in rows[:25]:
            print(f"  M{r['messier']:<3} {r['name_zh']:<12} 高度 {r['altitude_deg']:5.1f}°")
        if len(rows) > 25:
            print(f"  … 另有 {len(rows) - 25} 个")
        print()

    if args.night_curve:
        from solar_system.night_planner import plot_night_curve, print_night_curve
        rows = print_night_curve(
            obs_day, lat, lon, location_label=loc_label, tz_hours=args.tz, bortle=args.bortle,
        )
        if args.json:
            print(json.dumps(rows, ensure_ascii=False, indent=2))
        if args.chart or args.save:
            plot_night_curve(
                obs_day, lat, lon, tz_hours=args.tz, bortle=args.bortle,
                title=f"夜间曲线 · {loc_label}",
                save_path=args.save if args.save else None,
                show=not args.no_show,
            )
        print()

    if args.moon or do_lite or do_full:
        print_moon_phase(model)
        print()

    if args.moon_chart or do_full:
        plot_moon_phase(
            model,
            save_path=args.save if args.moon_chart and args.save and not args.plotly and not args.moon_calendar else None,
            show=not args.no_show,
        )

    score_obj = None
    if args.score or do_lite or do_full:
        score_obj = print_stargazing_score(model, lat, lon, location_label=loc_label, bortle=args.bortle)
        if args.json:
            print(json.dumps(score_obj.to_dict(), ensure_ascii=False, indent=2))
        print()

    if args.week:
        rows = week_forecast(
            lat, lon, model.when, local_hour=local_hour, tz_hours=args.tz,
            bortle=args.bortle, at_best_hour=args.at_night,
            prefer_evening=not args.no_evening_bias,
        )
        print_week_forecast(
            lat, lon, model.when, location_label=loc_label,
            local_hour=local_hour, tz_hours=args.tz, bortle=args.bortle,
            at_best_hour=args.at_night, rows=rows,
        )
        if args.json:
            print(json.dumps(rows, ensure_ascii=False, indent=2))
        print()

    if args.season or do_full:
        from solar_system.season_guide import print_season_guide
        print_season_guide(model.when)
        print()

    if args.deepsky or do_full:
        from solar_system.deep_sky import print_deep_sky_guide
        print_deep_sky_guide(model, lat, lon, location_label=loc_label, bortle=args.bortle, gear=args.gear)
        print()

    if args.twilight or do_lite or do_full:
        print_twilight_table(model, lat, lon, location_label=loc_label, tz_hours=args.tz)
        print()

    y = args.year or model.when.year
    m = args.month or model.when.month
    if args.moon_calendar:
        plot_moon_calendar(
            y, m,
            save_path=args.save if args.save else None,
            show=not args.no_show,
        )

    schedules = None
    if args.rise_set or args.ical or do_lite or do_full:
        if args.rise_set or do_lite or do_full:
            print_rise_set_schedule(
                model, lat, lon, location_label=loc_label,
                horizon_deg=h_deg if args.horizon is not None else 0.0,
                refracted=args.refracted,
                precise_moon=not args.no_precise_moon,
                precise_all=args.precise,
                tz_hours=args.tz,
            )
            print()
        if args.ical:
            schedules = build_sky_schedules(
                model, lat, lon,
                horizon_deg=h_deg if args.horizon is not None else 0.0,
                refracted=args.refracted,
                precise_moon=not args.no_precise_moon,
                precise_all=args.precise,
            )
            path = export_rise_set_ical(
                schedules, location=loc_label, output=args.ical,
                tz_hours=args.tz, horizon_note=h_note,
            )
            print(f"已导出 iCal: {path}")

    if args.table or do_full:
        print_sky_table(model, min_elongation=args.min_elongation)
        print()

    if args.altitudes or do_full:
        print_rise_set_table(model, lat_deg=lat, lon_deg=lon)
        print()

    if args.plotly:
        from solar_system.sky_plotly import plot_sky_plotly
        out = args.save or "output/sky.html"
        plot_sky_plotly(
            model, min_elongation=args.min_elongation,
            lat_deg=lat, lon_deg=lon, title=f"星空图 · {loc_label}",
            show_all_layers=args.all_layers or do_full,
            show_deep_sky=args.deepsky or do_full,
            show_constellations=args.constellations,
            show_bright_stars=args.stars or do_full,
            show_exoplanets=args.exoplanets or args.all_layers,
            gear=args.gear,
            exoplanet_max_dist_pc=args.max_dist_pc,
            save_path=out, show=not args.no_show,
        )
        print(f"Plotly 图: {out}")

    if args.chart or (do_full and not args.plotly):
        plot_sky_chart(
            model,
            min_elongation=args.min_elongation,
            lat_deg=lat, lon_deg=lon,
            show_all_layers=args.all_layers or do_full,
            show_deep_sky=args.deepsky or do_full,
            show_constellations=args.constellations,
            show_bright_stars=args.stars or do_full,
            show_exoplanets=args.exoplanets or args.all_layers or do_full,
            show_info_panel=args.all_layers or do_full,
            chart_mode=args.chart_mode,
            above_horizon_only=args.above_horizon,
            bortle=args.bortle,
            gear=args.gear,
            exoplanet_max_dist_pc=args.max_dist_pc,
            title=f"星空图 · {loc_label}",
            save_path=args.save if (args.chart or do_full) and args.save and not args.plotly else None,
            show=not args.no_show,
        )

    if args.report:
        from solar_system.night_planner import hourly_scores_for_night
        from solar_system.report_export import build_stargazing_report, write_report

        if score_obj is None:
            score_obj = compute_stargazing_score(model, lat, lon, bortle=args.bortle)
        report_week = week_forecast(
            lat, lon, model.when, local_hour=local_hour, tz_hours=args.tz,
            bortle=args.bortle, at_best_hour=args.at_night,
            prefer_evening=not args.no_evening_bias,
        )
        night_rows = hourly_scores_for_night(
            obs_day, lat, lon, tz_hours=args.tz, bortle=args.bortle,
        ) if args.night_curve else []
        from solar_system.deep_sky import recommend_targets

        dso = recommend_targets(
            model, lat, lon, bortle=args.bortle, gear=args.gear,
            moon_illum=None, deep_sky_score=score_obj.deep_sky,
        )
        report = build_stargazing_report(
            location_label=loc_label,
            lat_deg=lat,
            lon_deg=lon,
            when=model.when,
            score=score_obj,
            week_rows=report_week,
            night_curve=night_rows,
            deep_sky=dso,
            bortle=args.bortle,
            tz_hours=args.tz,
        )
        out = write_report(args.report, report)
        print(f"已导出观星报告: {out}")


if __name__ == "__main__":
    main()
