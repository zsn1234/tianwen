from datetime import datetime, timezone

from solar_system.sky_chart import altitude_deg, azimuth_deg, horizontal_coords


def test_horizontal_coords_polaris_north():
    when = datetime(2026, 6, 15, 0, 0, tzinfo=timezone.utc)
    # 北极星近似 RA~37 Dec~89，北京应近天顶
    alt, az = horizontal_coords(37.95, 89.26, when, 39.9, 116.4)
    assert alt > 40


def test_alt_azimuth_in_range():
    when = datetime(2026, 8, 15, 14, 0, tzinfo=timezone.utc)
    alt = altitude_deg(180.0, 30.0, when, 39.9, 116.4)
    az = azimuth_deg(180.0, 30.0, when, 39.9, 116.4)
    assert -90 <= alt <= 90
    assert 0 <= az < 360
