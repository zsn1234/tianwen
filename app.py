#!/usr/bin/env python3
"""天问 · 观星 Web 面板（Streamlit）。"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

import matplotlib.pyplot as plt
import streamlit as st

from solar_system.console_utf8 import ensure_utf8_stdio
from solar_system.locations import CITIES
from solar_system.model_cache import get_model
from solar_system.moon import moon_phase_info, plot_moon_phase
from solar_system.moon_calendar import plot_moon_calendar
from solar_system.night_planner import best_hour_for_night, plot_night_curve
from solar_system.report_export import build_stargazing_report, report_to_markdown
from solar_system.rise_set import build_sky_schedules
from solar_system.sky_chart import plot_sky_chart
from solar_system.deep_sky import recommend_targets
from solar_system.season_guide import meteor_showers_near, month_guide
from solar_system.stargazing import compute_stargazing_score, score_from_dict, week_forecast
from solar_system.twilight import twilight_events_for_day

ensure_utf8_stdio()
st.set_page_config(page_title="天问 · 观星", page_icon="🌙", layout="wide")
st.title("天问 · 太阳系观星面板")


@st.cache_data(show_spinner=False)
def _cached_schedules(when_iso: str, lat: float, lon: float, refracted: bool, precise_all: bool):
    when = datetime.fromisoformat(when_iso)
    model = get_model(when, frame="geocentric")
    return build_sky_schedules(
        model, lat, lon, refracted=refracted,
        precise_moon=True, precise_all=precise_all,
    )


@st.cache_data(show_spinner=False)
def _cached_score(when_iso: str, lat: float, lon: float, bortle: int):
    when = datetime.fromisoformat(when_iso)
    model = get_model(when, frame="geocentric")
    s = compute_stargazing_score(model, lat, lon, bortle=bortle)
    return s.to_dict(), list(s.notes), list(s.visible_planets)


@st.cache_data(show_spinner=False)
def _cached_week(
    when_iso: str, lat: float, lon: float, tz: float, bortle: int,
    at_best: bool, prefer_evening: bool,
):
    when = datetime.fromisoformat(when_iso)
    return week_forecast(
        lat, lon, when, nights=7, local_hour=21.0, tz_hours=tz, bortle=bortle,
        at_best_hour=at_best, prefer_evening=prefer_evening,
    )


with st.sidebar:
    st.header("观测设置")
    city_options = {f"{zh} ({cid})": cid for cid, (_, _, zh) in CITIES.items()}
    city_label = st.selectbox("城市", sorted(city_options.keys()))
    city_id = city_options[city_label]
    lat, lon, loc_zh = CITIES[city_id]
    tz = st.number_input("时区偏移（小时）", value=8.0, step=0.5)
    d = st.date_input("日期", value=date.today())
    t = st.time_input("时刻 (UTC)", value=time(12, 0))
    prefer_evening = st.checkbox("优先傍晚观星", value=True)
    auto_night = st.checkbox("自动选当晚最佳时刻", value=False)
    refracted = st.checkbox("折射地平", value=True)
    precise_all = st.checkbox("全部逐时轨迹（较慢）", value=False)
    bortle = st.slider("光害波特尔 (1–9)", 1, 9, 5, help="9=市中心, 1=极暗星空")
    use_best_night = st.checkbox("各晚自动选最佳时刻", value=False)
    gear = st.selectbox("观测设备", ["eye", "binocular", "telescope"], index=1, format_func=lambda g: {"eye": "肉眼", "binocular": "双筒镜", "telescope": "望远镜"}[g])
    chart_all_layers = st.checkbox("星空图全部图层", value=True, help="亮星+Gaia+深空+NGC+系外行星+银河+流星雨+月相+天象")
    chart_mode = st.radio("星空图坐标", ["altaz", "equatorial"], format_func=lambda x: "地平 (方位-高度)" if x == "altaz" else "赤道 (赤经-赤纬)", horizontal=True)
    chart_above_only = st.checkbox("仅地平线上", value=False)
    chart_const = st.checkbox("星座连线", value=True, disabled=chart_all_layers)

when = datetime.combine(d, t, tzinfo=timezone.utc)
if auto_night:
    got = best_hour_for_night(d, lat, lon, tz_hours=tz, bortle=bortle, prefer_evening=prefer_evening)
    if got:
        lh, _, when = got
        st.sidebar.success(f"推荐: 当地 {int(lh):02d}:{int((lh % 1) * 60):02d}")

when_iso = when.isoformat()
st.sidebar.caption(f"UTC: {when_iso}")

model = get_model(when, frame="geocentric")
tz_delta = timedelta(hours=tz)

tab0, tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8, tab9, tab10, tab11, tab12, tab13, tab14, tab15, tab16, tab17, tab18, tab19 = st.tabs(
    ["今夜", "月相", "升落", "晨昏光", "星空图", "亮星", "深空", "NGC", "行星", "梅西耶", "月历", "适宜度", "指南", "食典", "传统", "精度", "ISS", "技巧", "系外", "数据"],
)

with tab0:
    from solar_system.tonight_brief import build_tonight_brief
    brief = build_tonight_brief(
        model, lat, lon, location_label=loc_zh, bortle=bortle, gear=gear, tz_hours=tz,
    )
    s = brief["score"]
    c1, c2, c3 = st.columns(3)
    c1.metric("综合", f"{s['score']:.0f}", s["grade"])
    c2.metric("深空", f"{s['deep_sky']:.0f}")
    c3.metric("行星", f"{s['planetary']:.0f}")
    if brief.get("visible_planets"):
        st.write("行星:", ", ".join(brief["visible_planets"]))
    if brief.get("close_pairs"):
        st.write("天象:", ", ".join(f"{p['a_zh']}—{p['b_zh']} {p['separation_deg']}°" for p in brief["close_pairs"]))
    if brief.get("deep_sky_top"):
        st.write("深空:", ", ".join(f"{d['name_zh']}({d['gear_zh']})" for d in brief["deep_sky_top"][:4]))
    for tip in brief.get("advice", []):
        st.info(tip)

with tab1:
    info = moon_phase_info(model)
    if "error" in info:
        st.error(info["error"])
    else:
        c1, c2 = st.columns(2)
        with c1:
            st.metric("月相", info["phase_name_zh"])
            st.metric("照明", f"{info['illumination_pct']:.1f}%")
            st.metric("月龄", f"{info['age_days']:.1f} 天")
        with c2:
            st.metric("日月距角", f"{info['elongation_deg']:.1f}°")
            st.metric("地月距", f"{info['distance_earth_au']:.6f} AU")
            st.metric("盈亏", "盈" if info["waxing"] else "亏")
    fig = plot_moon_phase(model, show=False)
    st.pyplot(fig)
    plt.close(fig)

with tab2:
    schedules = _cached_schedules(when_iso, lat, lon, refracted, precise_all)

    def _loc(ts: datetime | None) -> str:
        if ts is None:
            return "—"
        return (ts + tz_delta).strftime("%H:%M")

    st.dataframe(
        [
            {
                "天体": s["name_zh"],
                "升起": _loc(s.get("rise_utc")),
                "中天": _loc(s.get("transit_utc")),
                "落下": _loc(s.get("set_utc")),
                "中天高度°": round(s.get("transit_alt_deg", 0), 1),
                "现在°": round(s.get("now_alt_deg", 0), 1),
            }
            for s in schedules
        ],
        use_container_width=True,
        hide_index=True,
    )

with tab3:
    ev = twilight_events_for_day(model, lat, lon)

    def _show(k: str) -> str:
        v = ev.get(k)
        if v is None:
            return "—"
        return f"{v.strftime('%H:%M')} UTC / {(v + tz_delta).strftime('%H:%M')}"

    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("晨光")
        for k in ["天文晨光始", "航海晨光始", "民用晨光始", "日出", "太阳中天"]:
            st.text(f"{k}: {_show(k)}")
    with col_b:
        st.subheader("昏影")
        for k in ["日落", "民用昏影终", "航海昏影终", "天文昏影终"]:
            st.text(f"{k}: {_show(k)}")

with tab4:
    from solar_system.tonight_brief import build_tonight_brief
    col_chart, col_brief = st.columns([3, 1])
    with col_chart:
        st.caption(f"观测地: {loc_zh} · {'地平坐标' if chart_mode == 'altaz' else '赤道坐标'}")
        fig = plot_sky_chart(
            model, lat_deg=lat, lon_deg=lon, show=False, title=f"星空 · {loc_zh}",
            show_all_layers=chart_all_layers,
            show_constellations=chart_const,
            chart_mode=chart_mode,
            above_horizon_only=chart_above_only,
            show_info_panel=True,
            bortle=bortle,
            gear=gear,
        )
        st.pyplot(fig)
        plt.close(fig)
    with col_brief:
        br = build_tonight_brief(model, lat, lon, location_label=loc_zh, bortle=bortle, gear=gear, tz_hours=tz)
        st.metric("综合", f"{br['score']['score']:.0f}", br["score"]["grade"])
        if br.get("moon"):
            st.caption(f"月相 {br['moon'].get('phase_name_zh', '')}")
        for tip in br.get("advice", [])[:3]:
            st.caption(tip)
        if br.get("close_pairs"):
            st.caption("天象: " + ", ".join(
                f"{p['a_zh']}-{p['b_zh']}" for p in br["close_pairs"][:2]
            ))

with tab5:
    from solar_system.bright_stars import stars_above_horizon
    stars = stars_above_horizon(when, lat, lon)
    st.dataframe(stars, use_container_width=True, hide_index=True)

with tab6:
    sd_tmp, _, _ = _cached_score(when_iso, lat, lon, bortle)
    dso = recommend_targets(
        model, lat, lon, bortle=bortle, gear=gear, deep_sky_score=sd_tmp["deep_sky"],
    )
    st.dataframe(
        [
            {
                "目标": r["name_zh"],
                "类型": r["obj_type"],
                "高度°": r["altitude_deg"],
                "星等": r["magnitude"],
                "季节": "宜" if r["season_match"] else "可",
                "设备": r["gear_zh"],
                "推荐": "★" if r["suitable"] else "·",
                "说明": r["description"],
            }
            for r in dso
        ],
        use_container_width=True,
        hide_index=True,
    )

with tab7:
    from solar_system.planetary_guide import planetary_observation_rows, PLANET_TIPS
    prow = planetary_observation_rows(model, lat, lon)
    st.dataframe(
        [
            {
                "行星": r["name_zh"],
                "高度°": r.get("altitude_deg"),
                "距日°": round(r.get("elongation_deg", 0), 1),
                "要点": PLANET_TIPS.get(r["id"], ""),
            }
            for r in sorted(prow, key=lambda x: -x.get("altitude_deg", -90))
        ],
        use_container_width=True,
        hide_index=True,
    )

with tab8:
    from solar_system.astrophoto import ngc_above_horizon
    ngc = ngc_above_horizon(when, lat, lon, gear=gear)
    st.dataframe(ngc, use_container_width=True, hide_index=True)

with tab9:
    from solar_system.deep_sky import messier_visible_tonight
    mz = messier_visible_tonight(when, lat, lon, gear=gear)
    st.caption(f"可见梅西耶 {len(mz)} 个（高度≥15°）")
    st.dataframe(
        [{"M": r["messier"], "名称": r["name_zh"], "高度°": r["altitude_deg"], "设备": r["gear_zh"]} for r in mz],
        use_container_width=True,
        hide_index=True,
    )

with tab10:
    st.subheader(f"{d.year} 年 {d.month} 月月相月历")
    cal_fig = plot_moon_calendar(d.year, d.month, show=False)
    st.pyplot(cal_fig)
    plt.close(cal_fig)

with tab11:
    sd, notes, planets = _cached_score(when_iso, lat, lon, bortle)
    dso_report = recommend_targets(
        model, lat, lon, bortle=bortle, gear=gear, deep_sky_score=sd["deep_sky"],
    )
    c0, c1, c2 = st.columns(3)
    c0.metric("综合", f"{sd['score']:.0f}", sd["grade"])
    c1.metric("深空", f"{sd['deep_sky']:.0f}", sd["deep_sky_grade"])
    c2.metric("行星", f"{sd['planetary']:.0f}", sd["planetary_grade"])
    st.progress(sd["score"] / 100.0, text="综合适宜度")
    d1, d2, d3, d4 = st.columns(4)
    d1.metric("月光", f"-{sd['moon_penalty']:.0f}")
    d2.metric("晨昏光", f"-{sd['twilight_penalty']:.0f}")
    d3.metric("光害", f"-{sd['light_pollution_penalty']:.0f}")
    d4.metric("行星+", f"+{sd['planet_bonus']:.0f}")
    for n in notes:
        st.caption(n)
    if planets:
        st.caption("可见行星: " + ", ".join(planets))
    st.subheader("未来 7 晚")
    week = _cached_week(when_iso, lat, lon, tz, bortle, use_best_night, prefer_evening)
    st.dataframe(
        [{k: r[k] for k in ("date", "local_time", "score", "deep_sky", "planetary", "grade", "visible_planets")} for r in week],
        use_container_width=True,
        hide_index=True,
    )
    st.subheader(f"夜间曲线 · {d.isoformat()}")
    curve_fig = plot_night_curve(d, lat, lon, tz_hours=tz, bortle=bortle, show=False)
    st.pyplot(curve_fig)
    plt.close(curve_fig)

    rep_score = score_from_dict({**sd, "notes": notes, "visible_planets": planets})
    report = build_stargazing_report(
        location_label=loc_zh, lat_deg=lat, lon_deg=lon, when=when,
        score=rep_score, week_rows=week, deep_sky=dso_report, bortle=bortle, tz_hours=tz,
    )
    st.download_button(
        "下载观星报告 (Markdown)",
        report_to_markdown(report),
        file_name=f"tianwen_{d.isoformat()}.md",
        mime="text/markdown",
    )
    if st.button("打包观星资料包 (ZIP)", key="export_zip"):
        import io
        import zipfile
        import tempfile
        from solar_system.export_bundle import export_observing_bundle

        with tempfile.TemporaryDirectory() as td:
            bundle = Path(td) / "bundle"
            export_observing_bundle(
                bundle, model, lat, lon, location_label=loc_zh,
                bortle=bortle, gear=gear, tz_hours=tz,
                at_night=use_best_night, prefer_evening=prefer_evening,
            )
            zbuf = io.BytesIO()
            with zipfile.ZipFile(zbuf, "w", zipfile.ZIP_DEFLATED) as zf:
                for fp in bundle.rglob("*"):
                    if fp.is_file():
                        zf.write(fp, fp.relative_to(bundle))
            st.download_button(
                "保存 ZIP",
                zbuf.getvalue(),
                file_name=f"tianwen_{d.isoformat()}.zip",
                mime="application/zip",
                key="save_zip",
            )

with tab12:
    g = month_guide(when.month)
    st.subheader(f"{when.month} 月观星指南")
    for h in g["highlights"]:
        st.markdown(f"- {h}")
    showers = meteor_showers_near(when.date())
    if showers:
        st.subheader("近期流星雨")
        for s in showers:
            st.markdown(f"**{s.name_zh}** — 峰值约 {s.peak_month}/{s.peak_day}，ZHR≈{s.zhr}。{s.notes}")

with tab13:
    from solar_system.eclipses import eclipses_in_year, upcoming_eclipses
    st.subheader("日月食预报")
    for e in eclipses_in_year(when.year):
        kind = "日食" if e.kind == "solar" else "月食"
        st.markdown(f"**{e.peak_utc[:10]}** {kind}{e.subtype} — {e.visible_zh} {e.notes}")
    st.caption("近期")
    for e in upcoming_eclipses(when.date(), limit=4):
        kind = "日" if e.kind == "solar" else "月"
        st.markdown(f"{e.peak_utc[:16]} {kind}{e.subtype} {e.visible_zh}")

with tab14:
    from solar_system.chinese_sky import LUNAR_MANSIONS, SEASON_LORE, lore_for_month
    st.subheader(f"{when.month} 月传统星空")
    for line in SEASON_LORE.get(when.month, []):
        st.markdown(f"- {line}")
    for s in lore_for_month(when.month):
        st.markdown(f"**{s.name_zh}** — {s.story}")
    with st.expander("二十八宿节选"):
        st.dataframe(
            [{"宿": m["name"], "拼音": m["pinyin"], "赤经带": m["ra_hint"], "备注": m["note"]} for m in LUNAR_MANSIONS],
            use_container_width=True,
            hide_index=True,
        )

with tab15:
    st.subheader("开普勒近似 vs Horizons")
    st.caption("需联网；对比日心黄道位置 (AU)")
    tol = st.number_input("容差 (AU)", value=0.05, min_value=0.001, step=0.01, key="hz_tol")
    if st.button("运行 Horizons 对比", type="primary"):
        from solar_system.horizons_compare import compare_planets_to_horizons

        with st.spinner("查询 NASA Horizons…"):
            rows = compare_planets_to_horizons(when, tolerance_au=tol)
        st.dataframe(
            [
                {
                    "天体": r.get("body_zh", r["body"]),
                    "id": r["body"],
                    "Δ(AU)": r.get("delta_au", "—"),
                    "结果": "失败" if "error" in r else ("通过" if r.get("ok") else "偏大"),
                }
                for r in rows
            ],
            use_container_width=True,
            hide_index=True,
        )
        bad = [r for r in rows if not r.get("ok") and "error" not in r]
        if bad:
            st.warning(f"{len(bad)} 颗行星误差超过 {tol} AU。")
        elif all(r.get("ok") for r in rows if "error" not in r):
            st.success("全部在容差内。")

with tab16:
    from solar_system.satellite_passes import iss_passes
    st.subheader("国际空间站过境")
    st.caption("需联网更新 TLE（data/cache/iss.tle）；高度阈值 15°")
    passes = iss_passes(lat, lon, when, days=7, min_alt_deg=15.0)

    def _iss_loc(ts: datetime | None) -> str:
        if ts is None:
            return "—"
        return f"{ts.strftime('%m-%d %H:%M')} UTC / {(ts + tz_delta).strftime('%H:%M')}"

    if not passes:
        st.warning("暂无过境数据（请检查网络或稍后重试）。")
    else:
        st.dataframe(
            [
                {
                    "升起": _iss_loc(r.get("rise_utc")),
                    "最高": f"{r.get('max_alt_deg', '?')}° @ {_iss_loc(r.get('max_utc'))}",
                    "落下": _iss_loc(r.get("set_utc")),
                }
                for r in passes[:20]
            ],
            use_container_width=True,
            hide_index=True,
        )

with tab17:
    from solar_system.observing_skills import SKILL_SECTIONS, skills_for_bortle
    st.subheader("观星实用技巧")
    for key, lines in SKILL_SECTIONS.items():
        with st.expander(key, expanded=(key == "入门")):
            for line in lines:
                st.markdown(f"- {line}")
    st.subheader(f"Bortle {bortle} 建议")
    for t in skills_for_bortle(bortle):
        st.info(t)

with tab18:
    from solar_system.exoplanets import catalog_meta, filter_exoplanets, summary_counts
    meta = catalog_meta()
    if not meta["loaded"]:
        st.warning("未找到系外行星缓存。终端运行: python tianwen.py data fetch")
    else:
        sc = summary_counts()
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("行星解", sc["planets"])
        c2.metric("宿主星", sc["hosts"])
        c3.metric("凌日", sc["transiting"])
        c4.metric("<20 pc", sc["within_20pc"])
    max_pc = st.slider("距离上限 (pc)", 5.0, 100.0, 30.0, 5.0)
    hab = st.checkbox("宜居带粗筛 (0.8–1.8 R⊕, 180–310 K)", value=False)
    rows = filter_exoplanets(
        max_dist_pc=max_pc,
        habitable=False,
        limit=40,
    ) if not hab else filter_exoplanets(
        max_dist_pc=max_pc,
        min_radius_earth=0.8,
        max_radius_earth=1.8,
        temp_min_k=180,
        temp_max_k=310,
        limit=40,
    )
    st.dataframe(
        [
            {
                "行星": r["pl_name"],
                "宿主": r["hostname"],
                "距离 ly": round(r["sy_dist_ly"], 2) if r.get("sy_dist_ly") else None,
                "半径 R⊕": r.get("pl_rade"),
                "Teq K": r.get("pl_eqt"),
                "发现": r.get("discoverymethod"),
            }
            for r in rows
        ],
        use_container_width=True,
        hide_index=True,
    )

with tab19:
    from solar_system.data_catalog import catalog_status, load_universe_stats
    from solar_system.small_bodies_archive import load_dwarf_planets, load_neo_summary
    st.subheader("外部数据缓存")
    st.caption("无全宇宙完整档案；以下为 NASA/ESA/JPL 可下载子集")
    st.json(catalog_status())
    u = load_universe_stats()
    if u.get("disclaimer"):
        st.info(u["disclaimer"])
    dw = load_dwarf_planets()
    if dw:
        st.subheader("矮行星 (SBDB)")
        st.dataframe(
            [{"名称": r.get("fullname"), "直径 km": r.get("diameter_km")} for r in dw],
            use_container_width=True,
            hide_index=True,
        )
    neo_n, neo = load_neo_summary()
    if neo:
        st.subheader(f"近地天体摘要 (NHATS 共约 {neo_n})")
        st.dataframe(
            [{"天体": r.get("fullname"), "H": r.get("h")} for r in neo[:15]],
            use_container_width=True,
            hide_index=True,
        )
    st.code("python tianwen.py data fetch", language="bash")

st.caption(f"引擎: {model.engine} · 档案 {len(model.get_catalog())} 颗天体")
