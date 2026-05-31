"""行星环与区域 CSV 可视化。"""

from __future__ import annotations

from datetime import datetime, timezone

from solar_system.catalog import get_body
from solar_system.jpl_approx import _ELEMENTS
from solar_system.rings_viz import belt_radius_au, load_rings_and_zones, zone_au_range


def test_zone_au_from_csv():
    ab = zone_au_range("asteroid_belt")
    assert ab is not None
    assert ab[0] == 2.1
    assert ab[1] == 3.3
    assert 2.1 < belt_radius_au("asteroid_belt", 2.8) < 3.3


def test_saturn_ring_mult_from_csv():
    from solar_system.body_constants import SATURN_RING_INNER_R, SATURN_RING_OUTER_R

    assert SATURN_RING_INNER_R == 1.11
    assert SATURN_RING_OUTER_R == 2.27


def test_kepler_backfill_for_comet():
    assert "halley" in _ELEMENTS
    assert "wild2" in _ELEMENTS


def test_planet_rings_trace_count():
    from solar_system.galaxy_interactive import plot_galaxy_interactive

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
        show_planet_rings=True,
        show_belt_zones=True,
        show=False,
        solar_epoch=epoch,
    )
    names = [getattr(t, "name", "") for t in fig.data]
    assert any("环" in n for n in names)
    assert any("小行星带" in n for n in names)
