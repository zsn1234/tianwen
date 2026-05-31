from datetime import datetime, timezone

from solar_system.galaxy_catalog import get_catalog, set_catalog_epoch
from solar_system.galaxy_extended import build_exoplanet_bodies, build_nearby_star_bodies
from solar_system.milky_way import equatorial_to_galactic, real_landmarks, schematic_landmarks


def test_no_schematic_in_navigable_catalog():
    set_catalog_epoch(datetime(2000, 1, 1, 12, tzinfo=timezone.utc))
    cat = get_catalog(
        datetime(2000, 1, 1, 12, tzinfo=timezone.utc),
        include_nearby=False,
        include_exoplanets=False,
        include_local_group=False,
    )
    names = [b.name_zh for b in cat]
    assert not any(n.startswith("球状星团 G") for n in names)
    assert not any(n.startswith("银道亮星-") for n in names)


def test_real_landmarks_smaller_than_schematic():
    assert len(real_landmarks()) < len(schematic_landmarks())


def test_nearby_proxima_order_of_magnitude():
    bodies = build_nearby_star_bodies()
    prox = [b for b in bodies if "比邻" in b.name_zh]
    if prox:
        assert prox[0].d_kly < 0.01
        assert prox[0].distance_ly < 6.0


def test_equatorial_galactic_pole():
    l, b = equatorial_to_galactic(192.85948, 27.12825)
    assert abs(b - 90.0) < 0.1
    assert 120.0 < l < 125.0


def test_exoplanet_within_limit():
    bodies = build_exoplanet_bodies(max_dist_pc=20.0, limit=50)
    assert len(bodies) <= 50


def test_milky_way_only_excludes_external_galaxies():
    from solar_system.milky_way import real_landmarks

    names = {o.name_zh for o in real_landmarks(milky_way_only=True)}
    assert "大麦哲伦云" not in names
    assert "小麦哲伦云" not in names
    assert "昴星团 M45" in names


def test_catalog_updates_when_display_scale_changes():
    from solar_system.galaxy_catalog import get_catalog, invalidate_galaxy_catalog, set_catalog_epoch
    from solar_system.galaxy_solar_system import set_display_kly_per_au

    j2000 = datetime(2000, 1, 1, 12, tzinfo=timezone.utc)
    set_catalog_epoch(j2000)
    invalidate_galaxy_catalog()
    set_display_kly_per_au(0.10)
    e1 = next(b for b in get_catalog(j2000, include_nearby=False, include_exoplanets=False) if b.id == "sol_earth")
    set_display_kly_per_au(0.28)
    e2 = next(b for b in get_catalog(j2000, include_nearby=False, include_exoplanets=False) if b.id == "sol_earth")
    # 场景 x 含银心偏移，比例尺主要反映在日心显示距离 d_kly
    assert e2.d_kly > e1.d_kly * 1.4


def test_catalog_no_local_group_by_default():
    from solar_system.galaxy_catalog import get_catalog

    cat = get_catalog(include_local_group=False)
    assert not any(b.realm == "local_galaxy" for b in cat)
    assert not any("仙女座" in b.name_zh for b in cat)
