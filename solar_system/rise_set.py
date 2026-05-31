"""升、落、中天时刻（固定或逐时赤经赤纬 + 折射地平）。"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING, Literal

from .horizon import REFRACTED_PLANET, SUN_RISE_SET, resolve_horizon
from .observe import build_observation_rows
from .ra_dec_track import RaDecTrack, build_ra_dec_track
from .sky_chart import SKY_PLANET_IDS, altitude_deg

if TYPE_CHECKING:
    from .model import SolarSystemModel

EventKind = Literal["rise", "set", "transit"]


def _to_utc(when: datetime) -> datetime:
    if when.tzinfo is None:
        return when.replace(tzinfo=timezone.utc)
    return when.astimezone(timezone.utc)


def _alt_fixed(
    ra_deg: float,
    dec_deg: float,
    when: datetime,
    lat_deg: float,
    lon_deg: float,
) -> float:
    return altitude_deg(ra_deg, dec_deg, _to_utc(when), lat_deg, lon_deg)


def _alt_track(
    track: RaDecTrack,
    when: datetime,
    lat_deg: float,
    lon_deg: float,
) -> float:
    ra, dec = track.at(when)
    return altitude_deg(ra, dec, _to_utc(when), lat_deg, lon_deg)


def _bisect_crossing_alt(
    alt_lo: float,
    alt_hi: float,
    t_lo: datetime,
    t_hi: datetime,
    alt_fn,
    *,
    rising: bool,
    horizon_deg: float,
    tol_minutes: float = 1.0,
) -> datetime | None:
    a_lo = alt_lo - horizon_deg
    a_hi = alt_hi - horizon_deg
    if rising and not (a_lo < 0 <= a_hi):
        return None
    if not rising and not (a_lo >= 0 > a_hi):
        return None
    for _ in range(40):
        mid = t_lo + (t_hi - t_lo) / 2
        a_mid = alt_fn(mid) - horizon_deg
        if (t_hi - t_lo).total_seconds() < tol_minutes * 60:
            return mid
        if rising:
            if a_mid < 0:
                t_lo, a_lo = mid, a_mid
            else:
                t_hi, a_hi = mid, a_mid
        else:
            if a_mid >= 0:
                t_lo, a_lo = mid, a_mid
            else:
                t_hi, a_hi = mid, a_mid
    return t_lo + (t_hi - t_lo) / 2


def find_events_in_window(
    ra_deg: float,
    dec_deg: float,
    t_start: datetime,
    hours: float,
    lat_deg: float,
    lon_deg: float,
    *,
    horizon_deg: float = 0.0,
    step_minutes: int = 10,
) -> list[tuple[datetime, EventKind]]:
    """固定赤经赤纬窗口内扫描升/落。"""
    t_start = _to_utc(t_start)
    n = int(hours * 60 / step_minutes) + 1
    times = [t_start + timedelta(minutes=i * step_minutes) for i in range(n)]

    def alt_fn(t: datetime) -> float:
        return _alt_fixed(ra_deg, dec_deg, t, lat_deg, lon_deg)

    alts = [alt_fn(t) for t in times]
    return _scan_crossings(times, alts, alt_fn, horizon_deg=horizon_deg)


def find_events_track(
    track: RaDecTrack,
    t_start: datetime,
    hours: float,
    lat_deg: float,
    lon_deg: float,
    *,
    horizon_deg: float = 0.0,
    step_minutes: int = 5,
) -> list[tuple[datetime, EventKind]]:
    """逐时轨迹窗口内扫描升/落。"""
    t_start = _to_utc(t_start)
    n = int(hours * 60 / step_minutes) + 1
    times = [t_start + timedelta(minutes=i * step_minutes) for i in range(n)]

    def alt_fn(t: datetime) -> float:
        return _alt_track(track, t, lat_deg, lon_deg)

    alts = [alt_fn(t) for t in times]
    return _scan_crossings(times, alts, alt_fn, horizon_deg=horizon_deg)


def _scan_crossings(
    times: list[datetime],
    alts: list[float],
    alt_fn,
    *,
    horizon_deg: float,
) -> list[tuple[datetime, EventKind]]:
    events: list[tuple[datetime, EventKind]] = []
    for i in range(1, len(alts)):
        if alts[i - 1] < horizon_deg <= alts[i]:
            tc = _bisect_crossing_alt(
                alts[i - 1], alts[i], times[i - 1], times[i], alt_fn,
                rising=True, horizon_deg=horizon_deg,
            )
            if tc:
                events.append((tc, "rise"))
        elif alts[i - 1] >= horizon_deg > alts[i]:
            tc = _bisect_crossing_alt(
                alts[i - 1], alts[i], times[i - 1], times[i], alt_fn,
                rising=False, horizon_deg=horizon_deg,
            )
            if tc:
                events.append((tc, "set"))
    return events


def find_transit(
    ra_deg: float,
    dec_deg: float,
    day_utc: datetime,
    lat_deg: float,
    lon_deg: float,
    *,
    step_minutes: int = 5,
) -> tuple[datetime, float]:
    day_utc = _to_utc(day_utc)
    t0 = day_utc.replace(hour=0, minute=0, second=0, microsecond=0)
    best_t, best_alt = t0, -90.0
    for m in range(0, 24 * 60, step_minutes):
        t = t0 + timedelta(minutes=m)
        alt = _alt_fixed(ra_deg, dec_deg, t, lat_deg, lon_deg)
        if alt > best_alt:
            best_alt, best_t = alt, t
    return best_t, best_alt


def find_transit_track(
    track: RaDecTrack,
    day_utc: datetime,
    lat_deg: float,
    lon_deg: float,
    *,
    step_minutes: int = 5,
) -> tuple[datetime, float]:
    day_utc = _to_utc(day_utc)
    t0 = day_utc.replace(hour=0, minute=0, second=0, microsecond=0)
    best_t, best_alt = t0, -90.0
    for m in range(0, 24 * 60, step_minutes):
        t = t0 + timedelta(minutes=m)
        alt = _alt_track(track, t, lat_deg, lon_deg)
        if alt > best_alt:
            best_alt, best_t = alt, t
    return best_t, best_alt


def _horizon_for_body(body_id: str, horizon_deg: float, refracted: bool) -> float:
    if body_id == "sun":
        return SUN_RISE_SET
    if refracted:
        return REFRACTED_PLANET
    return horizon_deg if horizon_deg != 0.0 else 0.0


def schedule_for_body(
    model: SolarSystemModel,
    body_id: str,
    ra_deg: float,
    dec_deg: float,
    lat_deg: float,
    lon_deg: float,
    *,
    horizon_deg: float = 0.0,
    track: RaDecTrack | None = None,
) -> dict:
    t0 = _to_utc(model.when).replace(hour=12, minute=0, second=0, microsecond=0)
    h = _horizon_for_body(body_id, horizon_deg, refracted=False)

    if track is not None:
        events = find_events_track(
            track, t0 - timedelta(hours=18), 36, lat_deg, lon_deg,
            horizon_deg=h, step_minutes=5,
        )
        transit_t, transit_alt = find_transit_track(track, t0, lat_deg, lon_deg)
        now_alt = _alt_track(track, model.when, lat_deg, lon_deg)
    else:
        events = find_events_in_window(
            ra_deg, dec_deg, t0 - timedelta(hours=18), 36, lat_deg, lon_deg,
            horizon_deg=h,
        )
        transit_t, transit_alt = find_transit(ra_deg, dec_deg, t0, lat_deg, lon_deg)
        now_alt = _alt_fixed(ra_deg, dec_deg, model.when, lat_deg, lon_deg)

    rise = next((t for t, k in events if k == "rise"), None)
    sett = next((t for t, k in events if k == "set"), None)
    return {
        "id": body_id,
        "rise_utc": rise,
        "set_utc": sett,
        "transit_utc": transit_t,
        "transit_alt_deg": transit_alt,
        "now_alt_deg": now_alt,
        "precise": track is not None,
    }


def build_sky_schedules(
    model: SolarSystemModel,
    lat_deg: float,
    lon_deg: float,
    *,
    horizon_deg: float = 0.0,
    refracted: bool = False,
    precise_moon: bool = True,
    precise_all: bool = False,
    body_ids: frozenset[str] | None = None,
) -> list[dict]:
    ids = body_ids or SKY_PLANET_IDS
    rows = build_observation_rows(model.get_positions(), min_elongation=0.0)
    by_id = {r["id"]: r for r in rows if r["id"] in ids}
    prefer = model.engine == "de421"
    out: list[dict] = []

    # 太阳（逐时轨迹）
    try:
        from .twilight import sun_schedule
        out.append(sun_schedule(model, lat_deg, lon_deg))
    except Exception:
        pass

    for bid in sorted(by_id, key=lambda x: (0 if x == "moon" else 1, x)):
        r = by_id[bid]
        use_track = precise_all or (precise_moon and bid == "moon")
        track = None
        if use_track:
            try:
                step = 30 if bid == "moon" else 60
                track = build_ra_dec_track(
                    bid, model.when, window_hours=36, step_minutes=step,
                    prefer_high_precision=prefer,
                )
            except ValueError:
                track = None

        h = _horizon_for_body(bid, horizon_deg, refracted)
        sch = schedule_for_body(
            model, bid, r["ra_deg"], r["dec_deg"], lat_deg, lon_deg,
            horizon_deg=h, track=track,
        )
        sch["name_zh"] = r["name_zh"]
        sch["horizon_deg"] = h
        out.append(sch)
    return out


def _fmt_time(t: datetime | None, tz_hours: float) -> str:
    if t is None:
        return "—"
    local = t + timedelta(hours=tz_hours)
    if abs(tz_hours) < 0.01:
        return t.strftime("%H:%M")
    return f"{t.strftime('%H:%M')}/{local.strftime('%H:%M')}"


def print_rise_set_schedule(
    model: SolarSystemModel,
    lat_deg: float,
    lon_deg: float,
    *,
    location_label: str = "",
    horizon_deg: float = 0.0,
    refracted: bool = False,
    precise_moon: bool = True,
    precise_all: bool = False,
    tz_hours: float = 8.0,
) -> None:
    h_deg, h_note = resolve_horizon(geometric=not refracted, refracted=refracted, explicit=horizon_deg if horizon_deg != 0 else None)
    if horizon_deg != 0.0 and not refracted:
        h_deg = horizon_deg
        h_note = f"自定义 {horizon_deg:.2f}°"

    schedules = build_sky_schedules(
        model, lat_deg, lon_deg,
        horizon_deg=h_deg if not refracted else 0.0,
        refracted=refracted,
        precise_moon=precise_moon,
        precise_all=precise_all,
    )
    loc = location_label or f"{lat_deg:.2f}°N, {lon_deg:.2f}°E"
    print("=" * 78)
    print(f"升落中天 · UTC · 观测地: {loc}")
    tz_label = f"UTC+{tz_hours:g}" if tz_hours >= 0 else f"UTC{tz_hours:g}"
    mode = []
    if precise_all:
        mode.append("全部逐时轨迹")
    elif precise_moon:
        mode.append("月球逐时轨迹")
    if refracted:
        mode.append("折射地平")
    mode_s = " · ".join(mode) if mode else "固定历元赤经赤纬"
    print(f"历元: {model.when.isoformat()}  ·  {h_note}  ·  {mode_s}")
    print(f"时间栏: UTC / {tz_label}")
    print("=" * 78)
    print(f"{'天体':<8}{'升起':>14}{'中天':>14}{'落下':>14}{'中天°':>8}{'现在°':>7} {'':2}")
    print("-" * 78)
    for s in schedules:
        tag = "~" if s.get("precise") else " "
        print(
            f"{s['name_zh']:<8}"
            f"{_fmt_time(s['rise_utc'], tz_hours):>14}"
            f"{_fmt_time(s['transit_utc'], tz_hours):>14}"
            f"{_fmt_time(s['set_utc'], tz_hours):>14}"
            f"{s['transit_alt_deg']:8.1f}"
            f"{s['now_alt_deg']:7.1f}{tag:>2}"
        )
    print("-" * 78)
    print("~ = 逐时轨迹  ·  含太阳视边缘升落  ·  晨光见 sky.py --twilight")
