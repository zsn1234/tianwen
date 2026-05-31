from solar_system.galaxy_catalog import (
    get_body,
    get_catalog,
    named_landmarks_only,
    nearest_bodies,
)
from solar_system.galaxy_solar_system import set_display_kly_per_au


def test_catalog_has_sun_and_gc():
    cat = get_catalog()
    assert len(cat) > 100
    assert get_body("sun") is not None
    assert get_body("sgr_a_star") is not None
    assert get_body("sol_jupiter") is not None


def test_scale_change_keeps_light_catalog_cached():
    set_display_kly_per_au(0.12)
    get_catalog(include_nearby=False, include_exoplanets=False, include_solar_in_catalog=False)
    n1 = len(get_catalog(include_nearby=False, include_exoplanets=False, include_solar_in_catalog=False))
    set_display_kly_per_au(0.18)
    n2 = len(get_catalog(include_nearby=False, include_exoplanets=False, include_solar_in_catalog=False))
    assert n1 == n2
    set_display_kly_per_au(0.12)


def test_named_landmarks_lists_planets_without_catalog_merge():
    get_catalog(include_nearby=False, include_exoplanets=False, include_solar_in_catalog=False)
    named = named_landmarks_only(
        include_nearby=False,
        include_exoplanets=False,
        include_solar=True,
        include_solar_in_catalog=False,
        solar_scope="major",
    )
    ids = {b.id for b in named}
    assert "sol_earth" in ids
    assert "sol_jupiter" in ids


def test_solar_view_catalog_omits_solar_merge():
    light = get_catalog(include_nearby=False, include_exoplanets=False, include_solar_in_catalog=False)
    full = get_catalog(include_nearby=False, include_exoplanets=False, include_solar_in_catalog=True)
    assert len(light) < len(full)
    assert get_body("sol_jupiter") is not None


def test_sun_and_sol_sun_are_distinct():
    sun = get_body("sun")
    sol = get_body("sol_sun")
    assert sun is not None and sun.id == "sun"
    assert sol is not None and sol.id == "sol_sun"
    assert sun.realm != "solar_system"
    assert sol.realm == "solar_system"


def test_nearest_bodies_solar_neighborhood():
    get_catalog(include_nearby=True, include_exoplanets=False, include_solar_in_catalog=True)
    near = nearest_bodies(0.0, 0.0, 0.0, radius_kly=2.0, limit=10)
    names = [b.name_zh for b, _ in near]
    assert "太阳" in names


def test_nearest_bodies_respects_light_catalog():
    get_catalog(include_nearby=False, include_exoplanets=False, include_solar_in_catalog=False)
    exo_near = nearest_bodies(
        0.0, 0.0, 0.0, radius_kly=100.0, limit=50, realms=frozenset({"exoplanet"}),
    )
    assert len(exo_near) == 0


def test_nearest_bodies_finds_solar_when_not_in_catalog():
    from datetime import datetime, timezone

    j2000 = datetime(2000, 1, 1, 12, tzinfo=timezone.utc)
    get_catalog(
        j2000,
        include_nearby=False,
        include_exoplanets=False,
        include_solar_in_catalog=False,
    )
    near = nearest_bodies(
        0.0, 0.0, 0.0,
        radius_kly=50.0,
        limit=20,
        realms=frozenset({"solar_system"}),
        when=j2000,
        solar_scope="major",
    )
    ids = {b.id for b, _ in near}
    assert "sol_earth" in ids
    assert "sol_jupiter" in ids
