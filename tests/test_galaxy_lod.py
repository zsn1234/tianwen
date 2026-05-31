"""邻近星系 LOD 与 5 星系列表。"""

from __future__ import annotations

from solar_system.cosmic import SOLAR_NEARBY_GALAXIES
from solar_system.galaxy_extended import build_solar_nearby_galaxy_bodies
from solar_system.galaxy_lod import (
    LOD_GALAXY_TRACE_NAME,
    LOD_SOLAR_BEACON_ID,
    build_solar_shell_lod_bodies,
    compute_galaxy_lod,
    is_galaxy_detail,
    is_solar_shell_beacon,
    solar_lod_beacon_radius_kly,
    solar_lod_display_xyz,
)
from solar_system.galaxy_solar_system import build_solar_system_bodies
from solar_system.galaxy_interactive import _solar_planet_layouts
from datetime import datetime, timezone

J2000 = datetime(2000, 1, 1, 12, tzinfo=timezone.utc)


def test_solar_nearby_galaxy_count():
    assert len(SOLAR_NEARBY_GALAXIES) == 5
    bodies = build_solar_nearby_galaxy_bodies()
    assert len(bodies) == 5
    assert all(b.realm == "local_galaxy" for b in bodies)


def test_single_sun_in_planet_trace():
    layouts = build_solar_system_bodies(J2000, scope="major")
    planets = _solar_planet_layouts(layouts)
    suns = [lo for lo in planets if lo.body.id == "sol_sun"]
    assert len(suns) == 1


def test_galaxy_lod_beacon_vs_detail():
    bodies = build_solar_nearby_galaxy_bodies()
    b = bodies[0]
    far = compute_galaxy_lod(b, focus_id="sol_earth")
    assert far.mode == "beacon"
    assert not far.show_label
    near = compute_galaxy_lod(b, focus_id=b.id)
    assert near.mode == "detail"
    assert near.show_label
    assert is_galaxy_detail(b, focus_id=b.id)


def test_lod_trace_name_constant():
    assert "LOD" in LOD_GALAXY_TRACE_NAME


def test_shell_includes_solar_beacon():
    bodies = build_solar_shell_lod_bodies(include_galaxies=True)
    assert len(bodies) == 6
    assert is_solar_shell_beacon(bodies[0])
    assert bodies[0].id == LOD_SOLAR_BEACON_ID


def test_shell_mode_hides_solar_traces():
    from datetime import datetime, timezone
    from solar_system.galaxy_interactive import plot_galaxy_interactive

    epoch = datetime(2000, 1, 1, 12, tzinfo=timezone.utc)
    fig_shell = plot_galaxy_interactive(
        disk_stars=0,
        halo_stars=0,
        show_disk=False,
        show_halo=False,
        show_arms=False,
        show_landmarks=False,
        show_navigable=False,
        show_ring=False,
        view_mode="solar",
        show_solar_system=True,
        show_nearby_galaxies=True,
        solar_shell_mode=True,
        show=False,
        solar_epoch=epoch,
    )
    fig_inner = plot_galaxy_interactive(
        disk_stars=0,
        halo_stars=0,
        show_disk=False,
        show_halo=False,
        show_arms=False,
        show_landmarks=False,
        show_navigable=False,
        show_ring=False,
        view_mode="solar",
        show_solar_system=True,
        show_nearby_galaxies=False,
        solar_shell_mode=False,
        show=False,
        solar_epoch=epoch,
    )
    shell_names = {getattr(t, "name", "") for t in fig_shell.data}
    inner_names = {getattr(t, "name", "") for t in fig_inner.data}
    assert "太阳系·特殊标记" not in shell_names
    assert "太阳系·特殊标记" in inner_names
    assert "天球·LOD" in shell_names


def test_galaxy_interior_trace():
    from datetime import datetime, timezone
    from solar_system.galaxy_interactive import plot_galaxy_interactive

    bodies = build_solar_nearby_galaxy_bodies()
    epoch = datetime(2000, 1, 1, 12, tzinfo=timezone.utc)
    fig = plot_galaxy_interactive(
        disk_stars=0,
        halo_stars=0,
        show_disk=False,
        show_halo=False,
        show_arms=False,
        show_landmarks=False,
        show_navigable=False,
        show_ring=False,
        view_mode="solar",
        show_solar_system=True,
        show_nearby_galaxies=False,
        solar_shell_mode=False,
        galaxy_interior_id=bodies[0].id,
        show=False,
        solar_epoch=epoch,
    )
    names = {getattr(t, "name", "") for t in fig.data}
    assert "星系·示意" in names
    assert "太阳系·特殊标记" not in names


def test_solar_shell_places_galaxies_on_sphere():
    import math

    bodies = build_solar_nearby_galaxy_bodies()
    r = solar_lod_beacon_radius_kly(5.6)
    for b in bodies:
        x, y, z = solar_lod_display_xyz(b, beacon_radius_kly=r)
        dist = math.sqrt(x * x + y * y + z * z)
        assert abs(dist - r) < 1e-5
    beacon = compute_galaxy_lod(bodies[0], focus_id="sol_earth", solar_shell_radius_kly=r)
    assert beacon.mode == "beacon"
