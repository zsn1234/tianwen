"""银河系全图层坐标一致性：银道系、地标去重、太阳系换算。"""

from __future__ import annotations

import math
from datetime import datetime, timezone

import pytest

from solar_system.galaxy_catalog import get_body, get_catalog
from solar_system.galaxy_extended import build_nearby_star_bodies
from solar_system.galaxy_solar_system import build_solar_system_bodies, kepler_orbit_polyline
from solar_system.milky_way import (
    helio_ecliptic_au_to_galactic,
    real_landmarks,
)

J2000 = datetime(2000, 1, 1, 12, tzinfo=timezone.utc)


def test_no_duplicate_sgr_in_catalog():
    from solar_system.galaxy_catalog import set_scene_origin

    set_scene_origin("galactic_center")
    cat = get_catalog(J2000)
    sgr = [b for b in cat if "银心" in b.name_zh or b.id == "sgr_a_star"]
    ids = {b.id for b in sgr}
    assert "sgr_a_star" in ids
    assert len(ids) == 1
    gc = get_body("sgr_a_star")
    assert gc is not None
    assert abs(gc.x_kly) < 0.02 and abs(gc.y_kly) < 0.02


def test_landmarks_no_duplicate_messier():
    import re

    messiers = []
    for o in real_landmarks():
        m = re.search(r"M(\d+)", o.name_zh)
        if m:
            messiers.append(int(m.group(1)))
    assert len(messiers) == len(set(messiers))


def test_earth_has_galactic_lon_lat():
    layouts = build_solar_system_bodies(J2000, scope="major")
    earth = next(lo for lo in layouts if lo.body.id == "sol_earth")
    assert abs(earth.body.l_deg) > 0.1 or abs(earth.body.b_deg) > 0.1
    assert 0.97 < earth.body.distance_au < 1.03


def test_sun_at_galactic_origin():
    layouts = build_solar_system_bodies(J2000, scope="major")
    sun = next(lo for lo in layouts if lo.body.id == "sol_sun")
    assert sun.body.x_kly == 0.0 and sun.body.y_kly == 0.0 and sun.body.z_kly == 0.0


def test_helio_ecliptic_to_galactic_roundtrip_direction():
    """黄道 (1,0,0) AU 方向应得到有限银道坐标。"""
    x, y, z, l, b, d = helio_ecliptic_au_to_galactic(1.0, 0.0, 0.0, kly_per_au=0.12)
    assert d == pytest.approx(0.12, rel=1e-6)
    assert 0 <= l < 360
    assert -90 <= b <= 90
    r = math.sqrt(x * x + y * y + z * z)
    assert r == pytest.approx(0.12, rel=1e-6)


def test_kepler_orbit_in_galactic_not_ecliptic_plane():
    ring = kepler_orbit_polyline("earth", J2000, n=24)
    assert len(ring) >= 24
    zs = [p[2] for p in ring]
    assert max(abs(z) for z in zs) > 1e-4


def test_nearby_stars_unique_positions():
    bodies = build_nearby_star_bodies()
    pos = {(round(b.l_deg, 2), round(b.b_deg, 2), round(b.d_kly, 5)) for b in bodies}
    assert len(pos) == len(bodies)


def test_catalog_solar_and_nearby_same_frame():
    cat = get_catalog(J2000, include_nearby=True, include_solar_in_catalog=True)
    earth = next(b for b in cat if b.id == "sol_earth")
    prox = next(b for b in cat if b.realm == "nearby_star")
    assert earth.realm == "solar_system"
    assert prox.realm == "nearby_star"
    # 同一银道直角系：坐标均为有限值（太阳系为显示夸大距离）
    for b in (earth, prox):
        assert math.isfinite(b.x_kly) and math.isfinite(b.y_kly) and math.isfinite(b.z_kly)
