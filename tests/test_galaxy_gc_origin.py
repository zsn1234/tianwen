"""银心为场景原点的坐标变换。"""

from __future__ import annotations

import math
from datetime import datetime, timezone

import pytest

from solar_system.galaxy_catalog import get_body, set_scene_origin
from solar_system.galaxy_solar_system import build_solar_system_bodies
from solar_system.milky_way import GC_DISTANCE_KLY, gc_offset_helio_kly, to_scene_kly

J2000 = datetime(2000, 1, 1, 12, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def _gc_origin():
    set_scene_origin("galactic_center")
    yield
    set_scene_origin("galactic_center")


def test_gc_at_scene_origin():
    gc = get_body("sgr_a_star")
    assert gc is not None
    assert abs(gc.x_kly) < 0.01 and abs(gc.y_kly) < 0.01 and abs(gc.z_kly) < 0.01


def test_sun_offset_from_gc_in_galaxy_frame():
    sun = get_body("sun")
    assert sun is not None
    ox, oy, oz = gc_offset_helio_kly()
    assert abs(sun.x_kly + ox) < 0.05
    assert abs(sun.y_kly + oy) < 0.05
    assert abs(sun.z_kly + oz) < 0.05
    assert math.sqrt(sun.x_kly ** 2 + sun.y_kly ** 2 + sun.z_kly ** 2) == pytest.approx(
        GC_DISTANCE_KLY, rel=0.02,
    )


def test_solar_view_sun_at_origin():
    set_scene_origin("heliocentric")
    layouts = build_solar_system_bodies(J2000, scope="major")
    sun = next(lo for lo in layouts if lo.body.id == "sol_sun")
    assert sun.body.x_kly == 0.0 and sun.body.y_kly == 0.0


def test_to_scene_gc_at_origin():
    ox, oy, oz = gc_offset_helio_kly()
    x, y, z = to_scene_kly(ox, oy, oz, origin="galactic_center")
    assert abs(x) < 1e-9 and abs(y) < 1e-9 and abs(z) < 1e-9
