from datetime import datetime, timezone

from solar_system.satellite_passes import iss_passes


def test_iss_passes_returns_list():
    when = datetime(2026, 5, 23, 12, 0, tzinfo=timezone.utc)
    rows = iss_passes(39.9, 116.4, when, days=3, min_alt_deg=10.0)
    assert isinstance(rows, list)
    if rows:
        r = rows[0]
        assert r.get("satellite") == "ISS"
        assert "rise_utc" in r
