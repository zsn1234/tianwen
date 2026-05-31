"""太阳系显示列表与单太阳。"""

from __future__ import annotations

from datetime import datetime, timezone

from solar_system.galaxy_solar_system import (
    animation_span_one_slowest_orbit,
    build_solar_system_bodies,
    solar_display_ids,
)

J2000 = datetime(2000, 1, 1, 12, tzinfo=timezone.utc)


def test_solar_display_ids_no_duplicate_sun():
    assert solar_display_ids(scope="major").count("sun") == 1
    assert solar_display_ids(scope="major_moons").count("sun") == 1


def test_build_layouts_single_sun():
    layouts = build_solar_system_bodies(J2000, scope="major")
    suns = [lo for lo in layouts if lo.body.id == "sol_sun"]
    assert len(suns) == 1


def test_animation_span_uses_neptune():
    days, bid, name = animation_span_one_slowest_orbit(scope="major")
    assert bid == "neptune"
    assert "海王星" in name
    assert days > 50_000
