"""观星适宜度：深空 / 行星分项 + 光污染。"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING

from .light_pollution import bortle_label, clamp_bortle, deep_sky_penalty
from .moon import moon_phase_info
from .observe import (
    build_observation_rows,
    ecliptic_lon_lat_deg,
    ecliptic_to_equatorial,
    elongation_geocentric,
)
from .twilight import build_sun_track, sun_schedule

if TYPE_CHECKING:
    from .model import SolarSystemModel

PLANET_IDS = frozenset({
    "mercury", "venus", "mars", "jupiter", "saturn", "uranus", "neptune",
})


@dataclass
class StargazingScore:
    total: float
    deep_sky: float
    planetary: float
    grade_zh: str
    deep_sky_grade: str
    planetary_grade: str
    moon_penalty: float
    twilight_penalty: float
    planet_bonus: float
    light_pollution_penalty: float
    bortle: int
    visible_planets: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "score": round(self.total, 1),
            "deep_sky": round(self.deep_sky, 1),
            "planetary": round(self.planetary, 1),
            "grade": self.grade_zh,
            "deep_sky_grade": self.deep_sky_grade,
            "planetary_grade": self.planetary_grade,
            "moon_penalty": round(self.moon_penalty, 1),
            "twilight_penalty": round(self.twilight_penalty, 1),
            "planet_bonus": round(self.planet_bonus, 1),
            "light_pollution_penalty": round(self.light_pollution_penalty, 1),
            "bortle": self.bortle,
            "visible_planets": self.visible_planets,
            "notes": self.notes,
        }


def _grade(score: float) -> str:
    if score >= 85:
        return "极佳"
    if score >= 70:
        return "良好"
    if score >= 50:
        return "一般"
    if score >= 30:
        return "较差"
    return "不宜"


def _sun_altitude(model: SolarSystemModel, lat_deg: float, lon_deg: float) -> float:
    """当前太阳地平高度（度）；单时刻几何，不建逐时轨迹。"""
    try:
        from .sky_chart import _sun_ra_dec, altitude_deg
        ra, dec = _sun_ra_dec(model)
        return altitude_deg(ra, dec, model.when, lat_deg, lon_deg)
    except Exception:
        try:
            sun = sun_schedule(model, lat_deg, lon_deg)
            return float(sun.get("now_alt_deg", -90.0))
        except Exception:
            track = build_sun_track(model)
            from .rise_set import _alt_track
            return _alt_track(track, model.when, lat_deg, lon_deg)


def _twilight_penalty(sun_alt: float, *, for_planetary: bool = False) -> tuple[float, list[str]]:
    notes: list[str] = []
    if sun_alt > 0:
        p = 55.0 if not for_planetary else 60.0
        notes.append("太阳在地平线以上")
        return p, notes
    if sun_alt > -6:
        p = 40.0 if not for_planetary else 25.0
        notes.append("民用晨光/昏影")
        return p, notes
    if sun_alt > -12:
        p = 22.0 if not for_planetary else 12.0
        notes.append("航海昏影")
        return p, notes
    if sun_alt > -18:
        p = 8.0 if not for_planetary else 4.0
        notes.append("天文晨光/昏影")
        return p, notes
    return 0.0, notes


def _visible_planets(
    model: SolarSystemModel,
    lat_deg: float,
    lon_deg: float,
    *,
    min_planet_alt: float,
    min_elongation: float,
) -> list[str]:
    """仅扫描八大行星+冥王星，避免构建全天体表。"""
    from .sky_chart import altitude_deg

    positions = model.get_positions()
    sun_v = next(
        (p.x_au, p.y_au, p.z_au) for p in positions
        if p.name == "sun" and p.distance_au == p.distance_au
    )
    visible: list[str] = []
    when = model.when
    for p in positions:
        if p.name not in PLANET_IDS or p.distance_au != p.distance_au:
            continue
        bv = (p.x_au, p.y_au, p.z_au)
        elong = elongation_geocentric(bv, sun_v)
        if elong != elong or elong < min_elongation:
            continue
        lon, lat = ecliptic_lon_lat_deg(*bv)
        ra, dec = ecliptic_to_equatorial(lon, lat)
        alt = altitude_deg(ra, dec, when, lat_deg, lon_deg)
        if alt >= min_planet_alt:
            visible.append(p.name_zh)
    return visible


def score_from_dict(row: dict) -> StargazingScore:
    """由 hourly_scores / week_forecast 行还原评分对象，避免重复计算。"""
    return StargazingScore(
        total=float(row["score"]),
        deep_sky=float(row["deep_sky"]),
        planetary=float(row["planetary"]),
        grade_zh=str(row["grade"]),
        deep_sky_grade=str(row.get("deep_sky_grade", row.get("grade", ""))),
        planetary_grade=str(row.get("planetary_grade", row.get("grade", ""))),
        moon_penalty=float(row.get("moon_penalty", 0)),
        twilight_penalty=float(row.get("twilight_penalty", 0)),
        planet_bonus=float(row.get("planet_bonus", 0)),
        light_pollution_penalty=float(row.get("light_pollution_penalty", 0)),
        bortle=int(row.get("bortle", 5)),
        visible_planets=list(row.get("visible_planets", [])),
        notes=list(row.get("notes", [])),
    )


def compute_stargazing_score(
    model: SolarSystemModel,
    lat_deg: float,
    lon_deg: float,
    *,
    bortle: int = 5,
    min_planet_alt: float = 15.0,
    min_elongation: float = 15.0,
) -> StargazingScore:
    """综合 + 深空 / 行星分项评分。"""
    bortle = clamp_bortle(bortle)
    notes: list[str] = [f"光害波特尔 {bortle} 级: {bortle_label(bortle)}"]

    moon = moon_phase_info(model)
    illum = moon.get("illumination", 0.5) if "error" not in moon else 0.5
    moon_deep = illum * 55.0
    moon_planet = illum * 25.0
    if illum > 0.85:
        notes.append("接近满月：深空极差，行星尚可")
    elif illum < 0.15:
        notes.append("无月光：深空观测有利")

    sun_alt = _sun_altitude(model, lat_deg, lon_deg)
    tw_deep, n1 = _twilight_penalty(sun_alt, for_planetary=False)
    tw_planet, n2 = _twilight_penalty(sun_alt, for_planetary=True)
    notes.extend(n1 or n2)

    lp_penalty = deep_sky_penalty(bortle)
    visible = _visible_planets(
        model, lat_deg, lon_deg, min_planet_alt=min_planet_alt, min_elongation=min_elongation,
    )
    planet_bonus = min(40.0, len(visible) * 8.0)
    if visible:
        notes.append(f"可见行星: {', '.join(visible)}")

    deep_raw = 88.0 - moon_deep - tw_deep - lp_penalty
    deep_sky = max(0.0, min(100.0, deep_raw))

    planet_raw = 70.0 - moon_planet - tw_planet + planet_bonus
    planetary = max(0.0, min(100.0, planet_raw))

    total = max(0.0, min(100.0, 0.45 * deep_sky + 0.55 * planetary))

    return StargazingScore(
        total=total,
        deep_sky=deep_sky,
        planetary=planetary,
        grade_zh=_grade(total),
        deep_sky_grade=_grade(deep_sky),
        planetary_grade=_grade(planetary),
        moon_penalty=moon_deep,
        twilight_penalty=tw_deep,
        planet_bonus=planet_bonus,
        light_pollution_penalty=lp_penalty,
        bortle=bortle,
        visible_planets=visible,
        notes=notes,
    )


def stargazing_advice(
    score: StargazingScore,
    *,
    model: SolarSystemModel | None = None,
    lat_deg: float | None = None,
    lon_deg: float | None = None,
) -> list[str]:
    """根据分项给出简短观星建议。"""
    tips: list[str] = []
    if score.twilight_penalty >= 25:
        tips.append("当前仍偏亮，请等天文昏影后（太阳高度 ≤ -18°）再观测深空。")
    elif score.twilight_penalty >= 8:
        tips.append("处于航海/民用昏影，行星目视尚可，深空目标宜再晚 1–2 小时。")
    if score.moon_penalty >= 45:
        tips.append("满月附近，深空摄影建议改日或等月亮落下后再拍。")
    elif score.moon_penalty >= 20:
        tips.append("月光明显，拍银河/星云宜避开月面方向或使用窄带滤镜。")
    if score.light_pollution_penalty >= 20:
        tips.append("光害较重，尽量远离城区或选择 Bortle 更低的观测点。")
    if score.planetary >= 70 and score.visible_planets:
        tips.append(f"行星观测条件较好，可优先看：{', '.join(score.visible_planets[:4])}。")
    if score.deep_sky >= 65 and score.moon_penalty < 15:
        tips.append("深空条件不错，适合目视银河、星团与星云。")
        try:
            from .deep_sky import recommend_targets
            if model is not None and lat_deg is not None and lon_deg is not None:
                from .moon import moon_phase_info
                mi = moon_phase_info(model)
                illum = mi.get("illumination", 0.5) if "error" not in mi else 0.5
                rec = recommend_targets(
                    model, lat_deg, lon_deg, bortle=score.bortle, max_count=3,
                    deep_sky_score=score.deep_sky, moon_illum=illum,
                )
            else:
                rec = []
            names = [r["name_zh"] for r in rec if r.get("suitable")][:3]
            if names:
                tips.append(f"推荐深空目标: {', '.join(names)}。")
        except Exception:
            pass
    if score.total < 35:
        tips.append("综合条件较差，建议改日或改用 `--at-night` 查看当晚最佳时段。")
    if not tips:
        tips.append("条件中等，可按个人目标在行星与深空间权衡观测时段。")
    return tips


def print_stargazing_score(
    model: SolarSystemModel,
    lat_deg: float,
    lon_deg: float,
    *,
    location_label: str = "",
    bortle: int = 5,
) -> StargazingScore:
    s = compute_stargazing_score(model, lat_deg, lon_deg, bortle=bortle)
    loc = location_label or f"{lat_deg:.2f}°N, {lon_deg:.2f}°E"
    print("=" * 64)
    print(f"观星适宜度 · {loc}")
    print(f"时刻 UTC: {model.when.isoformat()}")
    print("=" * 64)
    print(f"  综合评分:   {s.total:.0f} / 100  （{s.grade_zh}）")
    print(f"  深空观测:   {s.deep_sky:.0f} / 100  （{s.deep_sky_grade}）")
    print(f"  行星观测:   {s.planetary:.0f} / 100  （{s.planetary_grade}）")
    print(f"  月光(深空): -{s.moon_penalty:.0f}  晨昏光: -{s.twilight_penalty:.0f}")
    print(f"  光害扣分:   -{s.light_pollution_penalty:.0f}  (Bortle {s.bortle})")
    print(f"  行星加分:   +{s.planet_bonus:.0f}")
    for n in s.notes:
        print(f"  · {n}")
    print("  建议:")
    for tip in stargazing_advice(s, model=model, lat_deg=lat_deg, lon_deg=lon_deg):
        print(f"  → {tip}")
    print("=" * 64)
    return s


def week_forecast(
    lat_deg: float,
    lon_deg: float,
    start: datetime,
    *,
    nights: int = 7,
    local_hour: float = 21.0,
    tz_hours: float = 8.0,
    bortle: int = 5,
    at_best_hour: bool = False,
    prefer_evening: bool = True,
) -> list[dict]:
    start = start.astimezone(timezone.utc) if start.tzinfo else start.replace(tzinfo=timezone.utc)
    out: list[dict] = []
    for i in range(nights):
        day = (start + timedelta(days=i)).date()
        when_iso = ""
        local_s = f"{local_hour:02.0f}:00"
        if at_best_hour:
            from .night_planner import best_hour_for_night
            got = best_hour_for_night(
                day, lat_deg, lon_deg, tz_hours=tz_hours, bortle=bortle,
                prefer_evening=prefer_evening,
            )
            if got:
                lh, s, when = got
                when_iso = when.isoformat()
                local_s = f"{int(lh):02d}:{int((lh % 1) * 60):02d}*"
                row = s.to_dict()
                row["notes"] = list(s.notes)
                out.append({"date": day.isoformat(), "when_utc": when_iso, "local_time": local_s, **row})
                continue
        base = datetime(day.year, day.month, day.day, tzinfo=timezone.utc)
        when = base + timedelta(hours=local_hour - tz_hours)
        from .model_cache import get_model
        model = get_model(when, frame="geocentric")
        s = compute_stargazing_score(model, lat_deg, lon_deg, bortle=bortle)
        row = s.to_dict()
        row["notes"] = list(s.notes)
        out.append({
            "date": day.isoformat(),
            "when_utc": when.isoformat(),
            "local_time": local_s,
            **row,
        })
    return out


def print_week_forecast(
    lat_deg: float,
    lon_deg: float,
    start: datetime,
    *,
    location_label: str = "",
    nights: int = 7,
    local_hour: float = 21.0,
    tz_hours: float = 8.0,
    bortle: int = 5,
    at_best_hour: bool = False,
    rows: list[dict] | None = None,
) -> list[dict]:
    if rows is None:
        rows = week_forecast(
            lat_deg, lon_deg, start, nights=nights, local_hour=local_hour,
            tz_hours=tz_hours, bortle=bortle, at_best_hour=at_best_hour,
        )
    loc = location_label or ""
    time_note = "各晚最佳时刻*" if at_best_hour else f"当地 {local_hour:.0f}:00"
    print("=" * 76)
    print(f"未来 {nights} 晚 · {loc} · {time_note} · Bortle {bortle}")
    print("=" * 76)
    print(f"{'日期':<12}{'综合':>5}{'深空':>5}{'行星':>5}{'等级':>6}{'可见行星':<24}")
    print("-" * 76)
    for r in rows:
        planets = ", ".join(r.get("visible_planets", [])[:3])
        print(
            f"{r['date']:<12}{r['score']:>5.0f}{r['deep_sky']:>5.0f}{r['planetary']:>5.0f}"
            f"{r['grade']:>6}{planets:<24}"
        )
    print("-" * 76)
    best = max(rows, key=lambda x: x["score"])
    print(f"综合最佳: {best['date']} ({best['score']:.0f} 分)")
    best_ds = max(rows, key=lambda x: x["deep_sky"])
    print(f"深空最佳: {best_ds['date']} (深空 {best_ds['deep_sky']:.0f} 分)")
    return rows
