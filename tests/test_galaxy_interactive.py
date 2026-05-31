from solar_system.galaxy_interactive import (
    build_galaxy_scene,
    dense_spiral_arms,
    list_camera_presets,
    plot_galaxy_interactive,
)


def test_build_galaxy_scene():
    scene = build_galaxy_scene(disk_stars=100, halo_stars=50)
    assert scene["disk"].shape == (100, 3)
    assert scene["halo"].shape == (50, 3)
    assert len(scene["arms"]) >= 4
    assert scene["landmark_count"] > 50


def test_build_galaxy_scene_cached():
    from solar_system.galaxy_interactive import _SCENE_BUILD_CACHE, build_galaxy_scene

    _SCENE_BUILD_CACHE.clear()
    a = build_galaxy_scene(disk_stars=80, halo_stars=40)
    b = build_galaxy_scene(disk_stars=80, halo_stars=40)
    assert a is b


def test_scene_camera_apply_key_changes_with_focus():
    from solar_system.galaxy_interactive import scene_camera_apply_key

    fig = object()
    a = scene_camera_apply_key(fig, camera="focus", view_mode="galaxy", focus_body_id="sun", solar_display_kly_per_au=0.12)
    b = scene_camera_apply_key(fig, camera="focus", view_mode="galaxy", focus_body_id="sol_earth", solar_display_kly_per_au=0.12)
    c = scene_camera_apply_key(fig, camera="overview", view_mode="galaxy", focus_body_id="sun", solar_display_kly_per_au=0.12)
    d = scene_camera_apply_key(fig, camera="overview", view_mode="galaxy", focus_body_id="sol_earth", solar_display_kly_per_au=0.12)
    assert a != b
    assert a != c
    assert c == d


def test_figure_uirevision_ignores_focus():
    from solar_system.galaxy_interactive import figure_uirevision

    e = figure_uirevision("solar", None, solar_display_kly_per_au=0.12)
    assert "sol_" not in e
    assert "focus" not in e


def test_dense_spiral_arms_points():
    arms = dense_spiral_arms()
    assert arms[0][1].shape[1] == 3
    assert len(arms[0][1]) >= 50


def test_plot_galaxy_figure():
    fig = plot_galaxy_interactive(disk_stars=200, halo_stars=100, show=False)
    assert len(fig.data) >= 5


def test_camera_presets():
    presets = dict(list_camera_presets())
    assert "overview" in presets
    assert "solar_system" in presets


def test_plot_includes_solar_trace():
    from solar_system.galaxy_interactive import SOLAR_SYSTEM_TRACE_NAME

    fig = plot_galaxy_interactive(disk_stars=200, halo_stars=100, show=False)
    names = [getattr(t, "name", None) for t in fig.data]
    assert SOLAR_SYSTEM_TRACE_NAME in names


def test_solar_view_optimizations():
    from solar_system.galaxy_interactive import (
        NAVIGABLE_TRACE_NAME,
        SOLAR_ORBIT_TRACE_NAME,
        SOLAR_SYSTEM_TRACE_NAME,
    )

    fig = plot_galaxy_interactive(
        disk_stars=200,
        halo_stars=100,
        view_mode="solar",
        show_solar_orbits=True,
        show=False,
    )
    names = [getattr(t, "name", None) for t in fig.data]
    assert SOLAR_SYSTEM_TRACE_NAME in names
    assert NAVIGABLE_TRACE_NAME not in names
    assert names.count(SOLAR_ORBIT_TRACE_NAME) == 1
    assert "太阳系·银河位置" not in names


def test_apply_navigable_highlight_changes_marker_size():
    from solar_system.galaxy_interactive import apply_navigable_highlight

    fig = plot_galaxy_interactive(
        disk_stars=200, halo_stars=100, show_navigable=True, show=False,
    )
    idx = fig._tianwen_navigable_trace
    s0 = list(fig.data[idx].marker.size)
    apply_navigable_highlight(fig, focus_id="sgr_a_star", proximity_radius_kly=2.0)
    s1 = list(fig.data[idx].marker.size)
    assert s0 != s1


def test_apply_scene_camera_updates_layout():
    from solar_system.galaxy_interactive import apply_scene_camera

    fig = plot_galaxy_interactive(disk_stars=200, halo_stars=100, show=False)
    apply_scene_camera(fig, camera="overview", view_mode="galaxy")
    eye_over = fig.layout.scene.camera.eye.x
    apply_scene_camera(fig, camera="gc", view_mode="galaxy")
    assert fig.layout.scene.camera.eye.x != eye_over


def test_galaxy_view_merged_orbit_trace():
    from solar_system.galaxy_interactive import SOLAR_ORBIT_TRACE_NAME

    fig = plot_galaxy_interactive(
        disk_stars=200,
        halo_stars=100,
        show_solar_orbits=True,
        show=False,
    )
    names = [getattr(t, "name", None) for t in fig.data]
    assert names.count(SOLAR_ORBIT_TRACE_NAME) == 1
