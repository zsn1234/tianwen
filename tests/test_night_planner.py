"""夜间规划与适宜度基础测试。"""

from datetime import date, datetime, timezone

from solar_system.model import SolarSystemModel
from solar_system.night_planner import (
    _pick_best_row,
    best_hour_for_night,
    hourly_scores_for_night,
    local_to_utc,
)
from solar_system.stargazing import compute_stargazing_score, stargazing_advice, week_forecast


def test_local_to_utc_beijing_evening():
    when = local_to_utc(date(2026, 6, 15), 21.0, 8.0)
    assert when.hour == 13
    assert when.minute == 0


def test_hourly_scores_length():
    rows = hourly_scores_for_night(
        date(2026, 1, 15), 39.9, 116.4, tz_hours=8.0, local_hours=[20.0, 21.0, 22.0],
    )
    assert len(rows) == 3


def test_best_hour_in_astro_night():
    got = best_hour_for_night(date(2026, 6, 15), 39.9, 116.4, tz_hours=8.0)
    assert got is not None
    lh, score, when = got
    assert 0 <= lh < 24
    assert score.total >= 0
    assert when.tzinfo is not None


def test_week_forecast_fixed_hour():
    start = datetime(2026, 6, 1, tzinfo=timezone.utc)
    rows = week_forecast(39.9, 116.4, start, nights=2, local_hour=21.0)
    assert len(rows) == 2
    assert rows[0]["date"] == "2026-06-01"


def test_prefer_evening_tiebreak():
    rows = [
        {"local_hour": 5.0, "score": 80.0, "when_utc": "x", "sun_alt_deg": -20.0},
        {"local_hour": 21.0, "score": 80.0, "when_utc": "y", "sun_alt_deg": -20.0},
    ]
    best = _pick_best_row(rows, prefer_evening=True)
    assert best is not None
    assert best["local_hour"] == 21.0


def test_advice_nonempty():
    model = SolarSystemModel(when=datetime(2026, 6, 15, 14, tzinfo=timezone.utc), frame="geocentric")
    s = compute_stargazing_score(model, 39.9, 116.4)
    tips = stargazing_advice(s)
    assert tips and isinstance(tips[0], str)
