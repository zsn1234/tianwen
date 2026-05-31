from solar_system.eclipses import eclipses_in_year, upcoming_eclipses


def test_eclipses_2026():
    rows = eclipses_in_year(2026)
    assert len(rows) >= 2


def test_upcoming():
    from datetime import date
    u = upcoming_eclipses(date(2025, 1, 1), limit=10)
    assert all("peak_utc" in e.__dict__ or hasattr(e, "peak_utc") for e in u)
