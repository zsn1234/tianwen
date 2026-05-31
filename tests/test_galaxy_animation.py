import math
from datetime import datetime, timezone

from solar_system.galaxy_animation import (
    _snapshot_figure,
    animation_epochs,
    attach_full_animation,
    collect_solar_restyle_frames,
    rotate_z_kly,
    solar_restyle_loop_js,
)
from solar_system.galaxy_interactive import NAVIGABLE_TRACE_NAME, SOLAR_ORBIT_TRACE_NAME
from solar_system.galaxy_interactive import plot_galaxy_interactive

J2000 = datetime(2000, 1, 1, 12, tzinfo=timezone.utc)


def test_solar_restyle_loop_js():
    js = solar_restyle_loop_js(
        [{"label": "t0", "planets": {"x": [0], "y": [0], "z": [0]}}],
        2,
        None,
        100,
        loop=True,
    )
    assert "Plotly.restyle" in js
    assert "idx = 0" in js
    assert "LOOP = true" in js
    assert "window.parent" in js
    assert "plotlyLib" in js
    assert "traceIndex" in js


def test_restyle_frames_move_planets():
    from solar_system.galaxy_interactive import SOLAR_SYSTEM_TRACE_NAME

    fig = plot_galaxy_interactive(
        disk_stars=0,
        halo_stars=0,
        view_mode="solar",
        show_landmarks=False,
        show_navigable=False,
        show_solar_system=True,
        show_solar_orbits=False,
        solar_epoch=J2000,
        animate_solar=False,
        show=False,
    )
    frames, p_idx, _ = collect_solar_restyle_frames(
        fig, J2000, span_days=365.0, n_frames=8, solar_scope="major",
    )
    assert len(frames) == 8 and p_idx is not None
    idx = next(i for i, t in enumerate(fig.data) if getattr(t, "name", None) == SOLAR_SYSTEM_TRACE_NAME)
    cd = list(fig.data[idx].customdata)
    earth_i = cd.index("sol_earth")
    x0 = frames[0]["planets"]["x"][earth_i]
    x1 = frames[-1]["planets"]["x"][earth_i]
    assert abs(x1 - x0) > 1e-6


def test_complete_orbits_mode_closes_paths():
    from solar_system.galaxy_interactive import SOLAR_SYSTEM_TRACE_NAME

    fig = plot_galaxy_interactive(
        disk_stars=0,
        halo_stars=0,
        view_mode="solar",
        show_landmarks=False,
        show_navigable=False,
        show_solar_system=True,
        show_solar_orbits=False,
        solar_epoch=J2000,
        animate_solar=False,
        show=False,
    )
    frames, p_idx, _ = collect_solar_restyle_frames(
        fig,
        J2000,
        span_days=365.0,
        n_frames=8,
        solar_scope="major",
        complete_orbits=True,
    )
    assert len(frames) == 8 and p_idx is not None
    idx = next(i for i, t in enumerate(fig.data) if getattr(t, "name", None) == SOLAR_SYSTEM_TRACE_NAME)
    cd = list(fig.data[idx].customdata)
    earth_i = cd.index("sol_earth")
    mars_i = cd.index("sol_mars")
    e0 = (frames[0]["planets"]["x"][earth_i], frames[0]["planets"]["y"][earth_i])
    e1 = (frames[-1]["planets"]["x"][earth_i], frames[-1]["planets"]["y"][earth_i])
    m0 = (frames[0]["planets"]["x"][mars_i], frames[0]["planets"]["y"][mars_i])
    m1 = (frames[-1]["planets"]["x"][mars_i], frames[-1]["planets"]["y"][mars_i])
    assert abs(e1[0] - e0[0]) + abs(e1[1] - e0[1]) < 1e-3
    assert abs(m1[0] - m0[0]) + abs(m1[1] - m0[1]) < 1e-3


def test_animation_epochs_count():
    epochs = animation_epochs(J2000, span_days=365.0, n_frames=12)
    assert len(epochs) == 12
    assert epochs[0] == J2000


def test_rotate_z_changes_xy():
    x, y, z = rotate_z_kly([1.0, 0.0], [0.0, 0.0], [0.0, 1.0], math.pi / 2)
    assert abs(float(x[0])) < 1e-6
    assert abs(float(y[0]) - 1.0) < 1e-6


def test_figure_has_frames_when_animate():
    fig = plot_galaxy_interactive(
        disk_stars=100,
        halo_stars=50,
        show_disk=True,
        show_halo=False,
        show_arms=False,
        show_navigable=True,
        show_ring=False,
        show_solar_system=True,
        show_solar_orbits=False,
        solar_epoch=J2000,
        animate_solar=True,
        animation_span_days=30.0,
        animation_frames=6,
        animation_fps=10.0,
        galaxy_rotation_turns=0.25,
        show=False,
    )
    assert len(fig.frames) == 6
    d0 = fig.frames[0].data[0].x[0]
    d1 = fig.frames[-1].data[0].x[0]
    assert d0 != d1


def test_animation_fixed_traces_not_rotated():
    fig = plot_galaxy_interactive(
        disk_stars=100,
        halo_stars=50,
        show_disk=True,
        show_halo=False,
        show_arms=False,
        show_navigable=True,
        show_ring=False,
        show_solar_system=True,
        show_solar_orbits=True,
        solar_epoch=J2000,
        animate_solar=True,
        animation_span_days=30.0,
        animation_frames=4,
        show=False,
    )
    snaps = _snapshot_figure(fig)
    nav = next(s for s in snaps if fig.data[s.index].name == NAVIGABLE_TRACE_NAME)
    orbit = next(s for s in snaps if fig.data[s.index].name == SOLAR_ORBIT_TRACE_NAME)
    assert nav.kind == "fixed"
    assert orbit.kind == "fixed"
    # 帧数据只含旋转层（银盘），不含可点击目录
    frame_trace_names = {fig.data[i].name for i in fig.frames[-1].traces}
    assert NAVIGABLE_TRACE_NAME not in frame_trace_names
    assert SOLAR_ORBIT_TRACE_NAME not in frame_trace_names


def test_solar_view_animation_uses_restyle_player():
    fig = plot_galaxy_interactive(
        disk_stars=100,
        halo_stars=50,
        view_mode="solar",
        show_landmarks=False,
        show_solar_system=True,
        show_solar_orbits=False,
        show_solar_moons=False,
        solar_epoch=J2000,
        animate_solar=True,
        rotate_galaxy=False,
        animation_span_days=30.0,
        animation_frames=4,
        show=False,
    )
    assert len(fig.frames) == 0
    assert getattr(fig, "_tianwen_restyle_player", False)
    frames, p_idx, _ = collect_solar_restyle_frames(
        fig, J2000, span_days=30.0, n_frames=4, solar_scope="major",
    )
    assert len(frames) == 4 and p_idx is not None


def test_apply_solar_focus_on_static_trace():
    from solar_system.galaxy_interactive import SOLAR_SYSTEM_TRACE_NAME

    fig = plot_galaxy_interactive(
        disk_stars=80,
        halo_stars=40,
        view_mode="solar",
        show_landmarks=False,
        show_solar_system=True,
        show_solar_orbits=False,
        solar_epoch=J2000,
        animate_solar=False,
        show=False,
    )
    from solar_system.galaxy_interactive import apply_solar_focus_highlight

    solar_idx = next(
        i for i, tr in enumerate(fig.data) if getattr(tr, "name", None) == SOLAR_SYSTEM_TRACE_NAME
    )
    sizes_before = list(fig.data[solar_idx].marker.size)
    apply_solar_focus_highlight(fig, focus_id="sol_earth", solar_scope="major")
    sizes_after = list(fig.data[solar_idx].marker.size)
    earth_i = list(fig.data[solar_idx].customdata).index("sol_earth")
    assert sizes_after[earth_i] > sizes_before[earth_i]
