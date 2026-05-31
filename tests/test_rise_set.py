"""升落交点与固定赤经赤纬扫描。"""

from datetime import datetime, timedelta, timezone

from solar_system.rise_set import find_events_in_window, _bisect_crossing_alt


def test_bisect_rising_crossing():
    t0 = datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc)
    t1 = t0 + timedelta(hours=2)

    def alt_fn(t: datetime) -> float:
        hours = (t - t0).total_seconds() / 3600.0
        return hours - 1.0  # -1 at t0, +1 at t1

    hit = _bisect_crossing_alt(
        alt_fn(t0), alt_fn(t1), t0, t1, alt_fn, rising=True, horizon_deg=0.0,
    )
    assert hit is not None
    assert abs(alt_fn(hit)) < 0.05


def test_find_events_fixed_star():
    """赤纬=纬度时，恒星应有一次中天附近升高再落下（视地点）。"""
    lat, lon = 40.0, 116.0
    ra, dec = 180.0, lat
    t0 = datetime(2026, 6, 15, 0, 0, tzinfo=timezone.utc)
    events = find_events_in_window(ra, dec, t0, 24.0, lat, lon, horizon_deg=0.0, step_minutes=30)
    kinds = {k for _, k in events}
    assert "rise" in kinds or "set" in kinds
