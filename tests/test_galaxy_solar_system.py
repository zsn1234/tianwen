from datetime import datetime, timezone

from solar_system.galaxy_catalog import get_body, get_catalog, body_detail_dict, set_catalog_epoch
from solar_system.galaxy_solar_system import (
    build_solar_system_bodies,
    camera_solar_system,
    camera_solar_system_oblique,
    is_solar_body,
    kepler_orbit_polyline,
    resolve_solar_camera,
    solar_body_by_id,
    solar_display_ids,
    solar_extent_kly,
    solar_scene_axis_ranges,
    solar_system_catalog_ids,
    solar_view_use_cube_axes,
)

J2000 = datetime(2000, 1, 1, 12, 0, tzinfo=timezone.utc)


def test_solar_bodies_in_catalog():
    set_catalog_epoch(J2000)
    cat = get_catalog(J2000)
    solar_ids = set(solar_system_catalog_ids())
    assert "sol_earth" in solar_ids
    assert any(b.id == "sol_earth" for b in cat)
    assert "sol_haumea" in solar_ids


def test_all_planets_in_display():
    ids = solar_display_ids()
    for name in ("mercury", "venus", "earth", "mars", "jupiter", "saturn", "uranus", "neptune"):
        assert name in ids
    for name in ("pluto", "ceres", "eris", "haumea", "makemake"):
        assert name in ids


def test_full_catalog_solar_count():
    layouts = build_solar_system_bodies(J2000)
    assert len(layouts) >= 90


def test_build_solar_real_positions_j2000():
    layouts = build_solar_system_bodies(J2000)
    by_id = {lo.body.catalog_id: lo for lo in layouts}
    earth = by_id["earth"]
    sun = by_id["sun"]
    assert sun.body.x_kly == 0.0 and sun.body.y_kly == 0.0
    assert earth.body.realm == "solar_system"
    assert 0.97 < earth.body.distance_au < 1.03
    assert by_id["jupiter"].body.distance_au > by_id["mars"].body.distance_au
    assert by_id["neptune"].body.distance_au > by_id["uranus"].body.distance_au


def test_kepler_orbit_closed():
    ring = kepler_orbit_polyline("earth", J2000, n=36)
    assert len(ring) == 37
    assert abs(ring[0][0] - ring[-1][0]) < 1e-4


def test_solar_detail_dict():
    set_catalog_epoch(J2000)
    earth = get_body("sol_earth")
    assert earth is not None
    d = body_detail_dict(earth)
    assert d["所属"] == "太阳系"
    assert "日心距" in d
    assert "历元" in d
    assert "位置说明" in d
    assert "引擎" in d["注"]


def test_is_solar_body():
    assert is_solar_body("sol_mars")
    assert is_solar_body("sun")


def test_solar_body_by_id_cached():
    earth = solar_body_by_id("sol_earth", J2000, scope="major")
    assert earth is not None
    assert earth.name_zh == "地球"
    assert earth.realm == "solar_system"


def test_solar_extent_major_scope_smaller_than_all():
    full = build_solar_system_bodies(J2000, scope="all")
    assert solar_extent_kly(full, scope="all") >= solar_extent_kly(full, scope="major")


def test_solar_oblique_camera_not_top_down():
    layouts = build_solar_system_bodies(J2000, scope="major")
    top = camera_solar_system(layouts, scope="major")
    ob = camera_solar_system_oblique(layouts, scope="major")
    assert abs(top["eye"]["x"] - top["center"]["x"]) < 1e-6
    assert abs(top["eye"]["y"] - top["center"]["y"]) < 1e-6
    assert abs(ob["eye"]["x"] - ob["center"]["x"]) > 0.1 or abs(ob["eye"]["y"] - ob["center"]["y"]) > 0.1


def test_solar_scene_cube_axes_equal_z():
    layouts = build_solar_system_bodies(J2000, scope="major")
    flat = solar_scene_axis_ranges(layouts, scope="major", cube=False)
    cube = solar_scene_axis_ranges(layouts, scope="major", cube=True)
    z_flat = flat["z"][1] - flat["z"][0]
    z_cube = cube["z"][1] - cube["z"][0]
    assert z_cube > z_flat * 3
    assert solar_view_use_cube_axes("local")
    assert not solar_view_use_cube_axes("solar_system")
    ob = camera_solar_system_oblique(layouts, scope="major")
    assert resolve_solar_camera("local", layouts, scope="major")["eye"] == ob["eye"]
