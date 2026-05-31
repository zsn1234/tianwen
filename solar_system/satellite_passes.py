"""人造卫星过境（ISS 等，需网络更新 TLE）。"""

from __future__ import annotations

import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

_ISS_CATNR = "25544"
_TLE_URL = f"https://celestrak.org/NORAD/elements/gp.php?CATNR={_ISS_CATNR}&FORMAT=TLE"
_CACHE = Path(__file__).resolve().parent.parent / "data" / "cache" / "iss.tle"
_CACHE_MAX_AGE_H = 12


def _fetch_iss_tle(timeout: float = 15.0) -> str | None:
    try:
        req = urllib.request.Request(_TLE_URL, headers={"User-Agent": "tianwen/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            text = resp.read().decode("utf-8", errors="replace")
        if "1 25544U" not in text:
            return None
        _CACHE.parent.mkdir(parents=True, exist_ok=True)
        _CACHE.write_text(text, encoding="utf-8")
        return text
    except Exception:
        return None


def _load_iss_satellite():
    if _CACHE.is_file():
        age_h = (datetime.now(timezone.utc).timestamp() - _CACHE.stat().st_mtime) / 3600
        if age_h >= _CACHE_MAX_AGE_H:
            _fetch_iss_tle()
    else:
        _fetch_iss_tle()
    if not _CACHE.is_file():
        return None
    try:
        from skyfield.api import load
        sats = load.tle_file(str(_CACHE))
        return sats[0] if sats else None
    except Exception:
        return None


def iss_passes(
    lat_deg: float,
    lon_deg: float,
    start: datetime,
    *,
    days: int = 7,
    min_alt_deg: float = 10.0,
) -> list[dict]:
    """国际空间站过境列表（rise / max / set，UTC）。"""
    sat = _load_iss_satellite()
    if sat is None:
        return []
    try:
        from skyfield.api import load, wgs84
        ts = load.timescale()
    except ImportError:
        return []

    if start.tzinfo is None:
        start = start.replace(tzinfo=timezone.utc)
    else:
        start = start.astimezone(timezone.utc)
    end = start + timedelta(days=days)
    t0 = ts.from_datetime(start)
    t1 = ts.from_datetime(end)
    location = wgs84.latlon(lat_deg, lon_deg)

    try:
        times, events = sat.find_events(location, t0, t1, altitude_degrees=min_alt_deg)
    except Exception:
        return []

    out: list[dict] = []
    current: dict = {}
    for ti, ev in zip(times, events):
        t_utc = ti.utc_datetime().replace(tzinfo=timezone.utc)
        if ev == 0:
            if current:
                out.append(current)
            current = {
                "satellite": "ISS",
                "name_zh": "国际空间站",
                "rise_utc": t_utc,
            }
        elif ev == 1 and current:
            current["max_utc"] = t_utc
            try:
                alt, _, _ = (sat - location).at(ti).altaz()
                current["max_alt_deg"] = round(float(alt.degrees), 1)
            except Exception:
                current["max_alt_deg"] = None
        elif ev == 2 and current:
            current["set_utc"] = t_utc
            out.append(current)
            current = {}
    if current:
        out.append(current)
    return out


def print_iss_passes(
    lat_deg: float,
    lon_deg: float,
    start: datetime,
    *,
    location_label: str = "",
    days: int = 7,
    tz_hours: float = 8.0,
    min_alt_deg: float = 15.0,
) -> list[dict]:
    rows = iss_passes(lat_deg, lon_deg, start, days=days, min_alt_deg=min_alt_deg)
    loc = location_label or f"{lat_deg:.2f}°N, {lon_deg:.2f}°E"
    print("=" * 68)
    print(f"ISS 过境预报 · {loc}  ·  未来 {days} 天（高度≥{min_alt_deg:.0f}°）")
    print("=" * 68)
    if not rows:
        print("  无法获取过境（需网络下载 TLE → data/cache/iss.tle）")
    else:

        def _loc(ts: datetime | None) -> str:
            if ts is None:
                return "—"
            loc_t = ts + timedelta(hours=tz_hours)
            return f"{ts.strftime('%m-%d %H:%M')} UTC / {loc_t.strftime('%H:%M')}"

        for i, r in enumerate(rows[:12], 1):
            alt = r.get("max_alt_deg", "?")
            print(
                f"  #{i:<2} 升起 {_loc(r.get('rise_utc'))}  "
                f"最高 {alt}° @ {_loc(r.get('max_utc'))}  "
                f"落下 {_loc(r.get('set_utc'))}"
            )
        if len(rows) > 12:
            print(f"  … 另有 {len(rows) - 12} 次过境")
    print("=" * 68)
    return rows
