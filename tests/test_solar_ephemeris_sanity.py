"""太阳系历元位置合理性：轨道顺序、周年运动、地月距、动画帧变化。"""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

import pytest

from solar_system.ephemeris_status import de421_available, engine_display_name
from solar_system.galaxy_solar_system import build_solar_system_bodies
from solar_system.model_cache import clear_model_cache, get_model

J2000 = datetime(2000, 1, 1, 12, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def _clear_cache():
    clear_model_cache()
    yield
    clear_model_cache()


def _dist(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(3)))


def test_planet_distance_order_major():
    """内行星距日心 < 外行星（同一历元）。"""
    m = get_model(J2000, frame="heliocentric", origin_id="sun", prefer_high_precision=False)
    order = ["mercury", "venus", "earth", "mars", "jupiter", "saturn", "uranus", "neptune"]
    rs = [m.get_body(bid).distance_au for bid in order]
    assert all(rs[i] < rs[i + 1] for i in range(len(rs) - 1))


def test_earth_distance_near_1au():
    m = get_model(J2000, frame="heliocentric", origin_id="sun", prefer_high_precision=False)
    r = m.get_body("earth").distance_au
    assert 0.97 < r < 1.03


def test_earth_orbital_motion_quarter_year():
    """约 1/4 公转后地日连线位移 ~√2 AU 量级。"""
    m0 = get_model(J2000, frame="heliocentric", origin_id="sun", prefer_high_precision=False)
    m1 = get_model(
        J2000 + timedelta(days=91.25),
        frame="heliocentric",
        origin_id="sun",
        prefer_high_precision=False,
    )
    p0 = (m0.get_body("earth").x_au, m0.get_body("earth").y_au, m0.get_body("earth").z_au)
    p1 = (m1.get_body("earth").x_au, m1.get_body("earth").y_au, m1.get_body("earth").z_au)
    chord = _dist(p0, p1)
    assert 1.2 < chord < 1.6


def test_earth_returns_after_one_orbital_period():
    m0 = get_model(J2000, frame="heliocentric", origin_id="sun", prefer_high_precision=False)
    m1 = get_model(
        J2000 + timedelta(days=365.25),
        frame="heliocentric",
        origin_id="sun",
        prefer_high_precision=False,
    )
    p0 = (m0.get_body("earth").x_au, m0.get_body("earth").y_au, m0.get_body("earth").z_au)
    p1 = (m1.get_body("earth").x_au, m1.get_body("earth").y_au, m1.get_body("earth").z_au)
    assert _dist(p0, p1) < 0.01


def test_moon_near_earth_not_sun():
    m = get_model(J2000, frame="heliocentric", origin_id="sun", prefer_high_precision=False)
    earth = m.get_body("earth")
    moon = m.get_body("moon")
    moon_earth = _dist(
        (earth.x_au, earth.y_au, earth.z_au),
        (moon.x_au, moon.y_au, moon.z_au),
    )
    moon_sun = moon.distance_au
    assert 0.0020 < moon_earth < 0.0035
    assert abs(moon_sun - earth.distance_au) < 0.004


def test_jupiter_moves_over_30_days():
    m0 = get_model(J2000, frame="heliocentric", origin_id="sun", prefer_high_precision=False)
    m1 = get_model(
        J2000 + timedelta(days=30),
        frame="heliocentric",
        origin_id="sun",
        prefer_high_precision=False,
    )
    p0 = (m0.get_body("jupiter").x_au, m0.get_body("jupiter").y_au, m0.get_body("jupiter").z_au)
    p1 = (m1.get_body("jupiter").x_au, m1.get_body("jupiter").y_au, m1.get_body("jupiter").z_au)
    assert _dist(p0, p1) > 0.15


def test_animation_frames_change_earth_position():
    from solar_system.galaxy_animation import collect_solar_restyle_frames
    from solar_system.galaxy_interactive import SOLAR_SYSTEM_TRACE_NAME, plot_galaxy_interactive

    fig = plot_galaxy_interactive(
        disk_stars=50,
        halo_stars=20,
        view_mode="solar",
        show_landmarks=False,
        show_solar_system=True,
        show_solar_orbits=False,
        solar_epoch=J2000,
        animate_solar=True,
        rotate_galaxy=False,
        animation_span_days=180.0,
        animation_frames=5,
        show=False,
    )
    frames, p_idx, _ = collect_solar_restyle_frames(
        fig, J2000, span_days=180.0, n_frames=5, solar_scope="major",
    )
    assert len(frames) == 5
    idx = next(i for i, t in enumerate(fig.data) if getattr(t, "name", None) == SOLAR_SYSTEM_TRACE_NAME)
    earth_i = list(fig.data[idx].customdata).index("sol_earth")
    p0 = (
        frames[0]["planets"]["x"][earth_i],
        frames[0]["planets"]["y"][earth_i],
        frames[0]["planets"]["z"][earth_i],
    )
    p2 = (
        frames[2]["planets"]["x"][earth_i],
        frames[2]["planets"]["y"][earth_i],
        frames[2]["planets"]["z"][earth_i],
    )
    assert _dist(p0, p2) > 0.01


def test_engine_display_name():
    assert "DE421" in engine_display_name("de421")
    assert "开普勒" in engine_display_name("jpl_approx")


@pytest.mark.skipif(de421_available(), reason="仅无 DE421 时检查回退")
def test_without_de421_uses_approx():
    eng = get_model(J2000, frame="heliocentric", origin_id="sun", prefer_high_precision=True).engine
    assert eng == "jpl_approx"


def test_build_solar_sun_at_origin():
    layouts = build_solar_system_bodies(J2000, scope="major")
    sun = next(lo for lo in layouts if lo.body.id == "sol_sun")
    assert sun.body.x_kly == 0.0 and sun.body.y_kly == 0.0 and sun.body.z_kly == 0.0
