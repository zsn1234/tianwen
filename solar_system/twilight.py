"""太阳晨昏光：民用 / 航海 / 天文晨光与昏影。"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING

from .horizon import (
    ASTRONOMICAL_TWILIGHT,
    CIVIL_TWILIGHT,
    NAUTICAL_TWILIGHT,
    SUN_RISE_SET,
)
from .rise_set import find_events_track, find_transit_track

if TYPE_CHECKING:
    from .model import SolarSystemModel

# (显示名, 地平高度°, 是否早晨相关用于排序)
TWILIGHT_LEVELS = (
    ("天文晨光始", ASTRONOMICAL_TWILIGHT),
    ("航海晨光始", NAUTICAL_TWILIGHT),
    ("民用晨光始", CIVIL_TWILIGHT),
    ("日出", SUN_RISE_SET),
    ("日落", SUN_RISE_SET),
    ("民用昏影终", CIVIL_TWILIGHT),
    ("航海昏影终", NAUTICAL_TWILIGHT),
    ("天文昏影终", ASTRONOMICAL_TWILIGHT),
)


def _day_noon(when: datetime) -> datetime:
    when = when.astimezone(timezone.utc) if when.tzinfo else when.replace(tzinfo=timezone.utc)
    return when.replace(hour=12, minute=0, second=0, microsecond=0)


_SUN_TRACK_CACHE: dict[tuple[str, bool, int], object] = {}


def build_sun_track(model: SolarSystemModel, *, step_minutes: int = 10) -> object:
    """太阳无观星表行，逐时刻采样赤经赤纬（同日同引擎缓存）。"""
    from .model_cache import get_model
    from .ra_dec_track import RaDecTrack
    from .sky_chart import _sun_ra_dec

    prefer = model.engine == "de421"
    center = model.when.astimezone(timezone.utc) if model.when.tzinfo else model.when.replace(tzinfo=timezone.utc)
    day_key = center.date().isoformat()
    cache_key = (day_key, prefer, step_minutes)
    if cache_key in _SUN_TRACK_CACHE:
        return _SUN_TRACK_CACHE[cache_key]

    t0 = center.replace(hour=12, minute=0, second=0, microsecond=0) - timedelta(hours=18)
    n = int(36 * 60 / step_minutes) + 1
    times, ras, decs = [], [], []
    for i in range(n):
        t = t0 + timedelta(minutes=i * step_minutes)
        sub = get_model(t, frame="geocentric", prefer_high_precision=prefer)
        ra, dec = _sun_ra_dec(sub)
        times.append(t)
        ras.append(ra)
        decs.append(dec)
    track = RaDecTrack(times, ras, decs)
    _SUN_TRACK_CACHE[cache_key] = track
    return track


def twilight_events_for_day(
    model: SolarSystemModel,
    lat_deg: float,
    lon_deg: float,
) -> dict[str, datetime | None]:
    """
    返回当日晨光/昏影/日出/日落时刻（UTC）。
    早晨取向上穿越，傍晚取向下穿越。
    """
    track = build_sun_track(model)
    t0 = _day_noon(model.when)
    window_start = t0 - timedelta(hours=18)
    out: dict[str, datetime | None] = {}

    for label, h_deg in TWILIGHT_LEVELS:
        events = find_events_track(
            track, window_start, 36, lat_deg, lon_deg,
            horizon_deg=h_deg, step_minutes=3,
        )
        rises = [t for t, k in events if k == "rise"]
        sets = [t for t, k in events if k == "set"]
        if "晨" in label or label == "日出":
            # 接近日中前的升起
            candidates = [t for t in rises if t < t0 + timedelta(hours=2)]
            out[label] = min(candidates) if candidates else (min(rises) if rises else None)
        else:
            candidates = [t for t in sets if t > t0 - timedelta(hours=2)]
            out[label] = max(candidates) if candidates else (max(sets) if sets else None)

    transit_t, _ = find_transit_track(track, t0, lat_deg, lon_deg)
    out["太阳中天"] = transit_t
    return out


def sun_schedule(
    model: SolarSystemModel,
    lat_deg: float,
    lon_deg: float,
) -> dict:
    """太阳升/落/中天（与晨昏光共用轨迹）。"""
    track = build_sun_track(model)
    t0 = _day_noon(model.when)
    events = find_events_track(
        track, t0 - timedelta(hours=18), 36, lat_deg, lon_deg,
        horizon_deg=SUN_RISE_SET, step_minutes=3,
    )
    rises = [t for t, k in events if k == "rise"]
    sets = [t for t, k in events if k == "set"]
    rise = min([t for t in rises if t < t0 + timedelta(hours=2)], default=None) or (min(rises) if rises else None)
    sett = max([t for t in sets if t > t0 - timedelta(hours=2)], default=None) or (max(sets) if sets else None)
    transit_t, transit_alt = find_transit_track(track, t0, lat_deg, lon_deg)
    from .rise_set import _alt_track
    now_alt = _alt_track(track, model.when, lat_deg, lon_deg)
    return {
        "id": "sun",
        "name_zh": "太阳",
        "rise_utc": rise,
        "set_utc": sett,
        "transit_utc": transit_t,
        "transit_alt_deg": transit_alt,
        "now_alt_deg": now_alt,
        "precise": True,
        "horizon_deg": SUN_RISE_SET,
    }


def _fmt(t: datetime | None, tz_hours: float) -> str:
    if t is None:
        return "—"
    loc = t + timedelta(hours=tz_hours)
    if abs(tz_hours) < 0.01:
        return t.strftime("%H:%M")
    return f"{t.strftime('%H:%M')} / {loc.strftime('%H:%M')}"


def print_twilight_table(
    model: SolarSystemModel,
    lat_deg: float,
    lon_deg: float,
    *,
    location_label: str = "",
    tz_hours: float = 8.0,
) -> None:
    ev = twilight_events_for_day(model, lat_deg, lon_deg)
    loc = location_label or f"{lat_deg:.2f}°N, {lon_deg:.2f}°E"
    tz_label = f"UTC+{tz_hours:g}" if tz_hours >= 0 else f"UTC{tz_hours:g}"
    print("=" * 60)
    print(f"太阳与晨昏光 · 观测地: {loc}")
    print(f"日期 UTC: {_day_noon(model.when).date()}  ·  时间: UTC / {tz_label}")
    print("=" * 60)
    morning = ["天文晨光始", "航海晨光始", "民用晨光始", "日出", "太阳中天"]
    evening = ["日落", "民用昏影终", "航海昏影终", "天文昏影终"]
    print("  晨光:")
    for k in morning:
        print(f"    {k:<12} {_fmt(ev.get(k), tz_hours)}")
    print("  昏影:")
    for k in evening:
        print(f"    {k:<12} {_fmt(ev.get(k), tz_hours)}")
    print("=" * 60)
