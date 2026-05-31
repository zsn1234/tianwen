from datetime import datetime, timezone

from solar_system.astrophoto import NGC_TARGETS, ngc_above_horizon


def test_ngc_catalog():
    assert len(NGC_TARGETS) >= 15


def test_ngc_above():
    when = datetime(2026, 7, 15, 14, tzinfo=timezone.utc)
    rows = ngc_above_horizon(when, 35.0, 120.0, min_alt_deg=0.0)
    assert isinstance(rows, list)
