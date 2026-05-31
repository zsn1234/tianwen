from datetime import datetime, timezone

from solar_system.deep_sky import DEEP_SKY_TARGETS, recommend_targets, targets_above_horizon
from solar_system.model_cache import get_model
from solar_system.season_guide import month_guide, meteor_showers_near


def test_deep_sky_catalog_size():
    assert len(DEEP_SKY_TARGETS) >= 90


def test_messier_catalog():
    from solar_system.deep_sky import messier_catalog
    nums = {t.messier for t in messier_catalog()}
    assert 31 in nums and 45 in nums and 110 in nums


def test_gear_filter_eye():
    from solar_system.deep_sky import list_all_targets
    eye_only = list_all_targets(gear="eye")
    assert all(r["gear"] == "eye" for r in eye_only)
    assert len(eye_only) >= 3


def test_targets_above_horizon():
    when = datetime(2026, 1, 15, 14, 0, tzinfo=timezone.utc)
    rows = targets_above_horizon(when, 39.9, 116.4, min_alt_deg=-90.0)
    assert len(rows) >= 10


def test_recommend_targets():
    model = get_model(datetime(2026, 8, 15, 14, tzinfo=timezone.utc), frame="geocentric")
    rec = recommend_targets(model, 39.9, 116.4, bortle=5, deep_sky_score=70.0, moon_illum=0.1)
    assert isinstance(rec, list)


def test_season_guide():
    g = month_guide(8)
    assert g["highlights"]
    assert meteor_showers_near(datetime(2026, 8, 13).date())
