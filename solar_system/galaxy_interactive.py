"""银河系交互 3D 场景（Plotly）：可旋转、缩放、平移，图层开关。"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np

from . import milky_way
from .galaxy_catalog import (
    GalaxyBody,
    camera_look_at,
    get_body,
    get_catalog,
    nearest_bodies,
)
from .milky_way import (
    DEFAULT_SCENE_ORIGIN,
    DISK_RADIUS_KLY,
    GC_DISTANCE_KLY,
    GalacticObject,
    SceneOrigin,
    all_landmarks,
    schematic_landmarks,
    galactic_to_helio_kly,
    gc_offset_helio_kly,
    generate_disk_star_field,
    generate_halo_star_field,
    shift_xyz_array,
    spiral_arm_polylines,
    to_scene_kly,
)

NAVIGABLE_TRACE_NAME = "天体·点击查询"
SOLAR_SYSTEM_TRACE_NAME = "太阳系·特殊标记"
SOLAR_ORBIT_TRACE_NAME = "太阳系·轨道示意"
# 银河全景下邻近星/系外行星距日心仅 ~0.01–0.1 kly，与银盘(50 kly)同图会叠成中心绿团
_LOCAL_VOLUME_MAX_KLY = 0.18

_REALM_MARKER_COLOR: dict[str, str] = {
    "galaxy": "",
    "nearby_star": "#66CCFF",
    "exoplanet": "#66FFAA",
    "local_galaxy": "#BB88FF",
}

_CATEGORY_ZH: dict[str, str] = {
    "center": "银心",
    "structure": "结构/伴星系",
    "arm": "旋臂",
    "nebula": "星云",
    "open_cluster": "疏散星团",
    "globular": "球状星团",
    "bright_star": "恒星",
    "association": "星协",
}

_CAMERA_PRESETS: dict[str, dict[str, Any]] = {
    "overview": {
        "label": "银河全景",
        "eye": {"x": 75, "y": -55, "z": 42},
        "up": {"x": 0, "y": 0, "z": 1},
        "center": {"x": 0, "y": 0, "z": 0},
    },
    "top": {
        "label": "俯视银道面",
        "eye": {"x": 0.1, "y": 0.1, "z": 95},
        "up": {"x": 0, "y": 1, "z": 0},
        "center": {"x": 0, "y": 0, "z": 0},
    },
    "gc": {
        "label": "银心近景",
        "eye": {"x": -12, "y": -8, "z": 4},
        "up": {"x": 0, "y": 0, "z": 1},
        "center": {"x": 0, "y": 0, "z": 0},
    },
    "local": {
        "label": "太阳邻域",
        "eye": {"x": 1.2, "y": -1.2, "z": 0.9},
        "up": {"x": 0, "y": 0, "z": 1},
        "center": {"x": 0, "y": 0, "z": 0},
    },
    "solar_system": {
        "label": "太阳系俯视",
        "eye": {"x": 0.0, "y": 0.0, "z": 4.5},
        "up": {"x": 0, "y": 1, "z": 0},
        "center": {"x": 0, "y": 0, "z": 0},
    },
    "arm_perseus": {
        "label": "英仙臂方向",
        "eye": {"x": -35, "y": 25, "z": 12},
        "up": {"x": 0, "y": 0, "z": 1},
        "center": {"x": 18, "y": 12, "z": 0},
    },
}


def resolve_camera_preset(
    key: str,
    *,
    origin: SceneOrigin = DEFAULT_SCENE_ORIGIN,
) -> dict[str, Any]:
    """按场景原点解析相机预设（heliocentric=以太阳为中心）。"""
    base = dict(_CAMERA_PRESETS.get(key, _CAMERA_PRESETS["overview"]))
    if origin == "heliocentric":
        if key == "gc":
            base["center"] = {
                "x": GC_DISTANCE_KLY * 0.85,
                "y": 0.0,
                "z": 0.0,
            }
        return base
    ox, oy, oz = gc_offset_helio_kly()
    if key in ("overview", "top", "gc"):
        base["center"] = {"x": 0.0, "y": 0.0, "z": 0.0}
    elif key == "local":
        base["center"] = {"x": -ox, "y": -oy, "z": -oz}
    elif key == "arm_perseus":
        c = base["center"]
        base["center"] = {"x": c["x"] - ox, "y": c["y"] - oy, "z": c["z"] - oz}
    return base


def logarithmic_spiral_arm(
    l_start_deg: float,
    *,
    pitch_deg: float = 12.0,
    r_min_kly: float = 2.0,
    r_max_kly: float = 48.0,
    n_points: int = 120,
    b_deg: float = 0.0,
) -> np.ndarray:
    """对数旋臂曲线点列 (x,y,z) kly。"""
    b = math.radians(pitch_deg)
    r0 = r_min_kly
    theta_max = math.log(r_max_kly / r0) / b if b > 1e-6 else 4 * math.pi
    thetas = np.linspace(0, theta_max, n_points)
    rs = r0 * np.exp(b * thetas)
    ls = (l_start_deg + np.degrees(thetas) * 14.0) % 360.0
    pts = []
    for l, r in zip(ls, rs):
        pts.append(galactic_to_helio_kly(float(l), b_deg, float(r)))
    return np.array(pts)


def dense_spiral_arms() -> list[tuple[str, np.ndarray]]:
    """增强旋臂：对数螺旋 + 原有折线。"""
    arms = [
        ("人马-盾牌臂", logarithmic_spiral_arm(350.0, pitch_deg=11.0, b_deg=-2.0)),
        ("英仙臂", logarithmic_spiral_arm(120.0, pitch_deg=10.5, b_deg=0.5)),
        ("外臂", logarithmic_spiral_arm(240.0, pitch_deg=9.5, b_deg=0.0)),
        ("诺玛臂", logarithmic_spiral_arm(320.0, pitch_deg=11.5, b_deg=-3.0)),
        ("本地臂", logarithmic_spiral_arm(180.0, pitch_deg=14.0, r_max_kly=12.0, b_deg=-15.0)),
    ]
    for name, xyz in spiral_arm_polylines():
        arms.append((name + "·示意", xyz))
    return arms


def disk_ring_polyline(r_kly: float = DISK_RADIUS_KLY, n: int = 180) -> np.ndarray:
    theta = np.linspace(0, 2 * math.pi, n)
    x = r_kly * np.cos(theta)
    y = r_kly * np.sin(theta)
    z = np.zeros_like(theta)
    return np.column_stack([x, y, z])


def _marker_sizes_for_bodies(
    bodies: list[GalaxyBody],
    *,
    focus_id: str | None = None,
    focus_body: GalaxyBody | None = None,
    proximity_radius_kly: float = 2.0,
) -> list[float]:
    focus = focus_body or (get_body(focus_id) if focus_id else None)
    sizes: list[float] = []
    for b in bodies:
        s = 4.0
        if b.realm in ("nearby_star", "exoplanet") and b.d_kly < _LOCAL_VOLUME_MAX_KLY:
            s = 3.0
        if focus and b.id == focus.id:
            s = 16.0
        elif focus and proximity_radius_kly > 0:
            if b.distance_to(focus.x_kly, focus.y_kly, focus.z_kly) <= proximity_radius_kly:
                s = 10.0
        elif b.id in ("sun", "sgr_a_star"):
            s = 10.0 if b.id == "sun" else 8.0
        sizes.append(s)
    return sizes


_MAJOR_ORBIT_KEYS = frozenset({
    "mercury", "venus", "earth", "mars", "jupiter", "saturn",
    "uranus", "neptune", "pluto", "ceres",
})


def _solar_planet_layouts(layouts: list) -> list:
    """行星/矮行星/太阳图层（去重，避免太阳出现两次）。"""
    out: list = []
    seen: set[str] = set()
    for lo in layouts:
        if lo.catalog.body_type not in ("planet", "dwarf_planet", "star"):
            continue
        if lo.body.id in seen:
            continue
        seen.add(lo.body.id)
        out.append(lo)
    out.sort(key=lambda lo: (0 if lo.body.id == "sol_sun" else 1, lo.body.id))
    return out


def _add_solar_system_traces(
    fig: Any,
    *,
    layouts: list | None = None,
    focus_id: str | None = None,
    show_orbits: bool = True,
    show_moons: bool = True,
    show_planet_rings: bool = True,
    show_belt_zones: bool = True,
    show_galaxy_hint: bool = True,
    orbits_mode: str = "all",
    when: Any = None,
    scene_origin: SceneOrigin = DEFAULT_SCENE_ORIGIN,
) -> list:
    """太阳系专用图层：金标太阳、彩色行星、轨道环、可点击。"""
    import plotly.graph_objects as go

    from .galaxy_solar_system import (
        DISPLAY_KLY_PER_AU,
        asteroid_belt_ring,
        build_solar_system_bodies,
        kepler_orbit_polyline,
        kuiper_belt_ring,
        orbit_ring_polyline,
        solar_epoch_label,
        solar_extent_kly,
    )

    if layouts is None:
        layouts = build_solar_system_bodies(when)
    epoch_lbl = solar_epoch_label(when)
    planets = _solar_planet_layouts(layouts)
    moons = [lo for lo in layouts if lo.catalog.body_type == "moon"]

    if show_orbits:
        drawn_keys: set[str] = set()
        ox, oy, oz = [], [], []
        for lo in layouts:
            if not lo.kepler_key or lo.kepler_key in drawn_keys:
                continue
            if orbits_mode == "major" and lo.kepler_key not in _MAJOR_ORBIT_KEYS:
                continue
            drawn_keys.add(lo.kepler_key)
            n_orbit = 48 if orbits_mode == "major" else 72
            ring = kepler_orbit_polyline(lo.kepler_key, when, n=n_orbit, scene_origin=scene_origin)
            if not ring:
                continue
            ox.extend([p[0] for p in ring] + [None])
            oy.extend([p[1] for p in ring] + [None])
            oz.extend([p[2] for p in ring] + [None])
        if ox:
            fig.add_trace(go.Scatter3d(
                x=ox, y=oy, z=oz,
                mode="lines",
                name=SOLAR_ORBIT_TRACE_NAME,
                legendgroup="solar_orbit",
                showlegend=False,
                line=dict(color="rgba(255,200,80,0.35)", width=1.5, dash="dot"),
                hoverinfo="skip",
            ))
        if show_belt_zones:
            try:
                from .rings_viz import add_zone_belt_traces

                add_zone_belt_traces(fig, scene_origin=scene_origin)
            except ImportError:
                for ring_fn, color, label in (
                    (lambda: asteroid_belt_ring(scene_origin=scene_origin), "rgba(180,140,90,0.35)", "小行星带"),
                    (lambda: kuiper_belt_ring(scene_origin=scene_origin), "rgba(100,160,220,0.3)", "柯伊伯带示意"),
                ):
                    ring = ring_fn()
                    fig.add_trace(go.Scatter3d(
                        x=[p[0] for p in ring],
                        y=[p[1] for p in ring],
                        z=[p[2] for p in ring],
                        mode="lines",
                        name=f"太阳系·{label}",
                        legendgroup="solar_belt",
                        line=dict(color=color, width=2, dash="dash"),
                        hoverinfo="skip",
                    ))

    def _scene_xyz(b: GalaxyBody) -> tuple[float, float, float]:
        return to_scene_kly(b.x_kly, b.y_kly, b.z_kly, origin=scene_origin)

    def _solar_trace(items: list, *, sizes: list[float], symbols: list[str], legend: str) -> None:
        if not items:
            return
        bodies = [lo.body for lo in items]
        fig.add_trace(go.Scatter3d(
            x=[_scene_xyz(b)[0] for b in bodies],
            y=[_scene_xyz(b)[1] for b in bodies],
            z=[_scene_xyz(b)[2] for b in bodies],
            mode="markers+text",
            name=legend,
            text=[b.name_zh if b.id == "sol_sun" else "" for b in bodies],
            textposition="top center",
            textfont=dict(size=10, color="#FFE566"),
            customdata=[b.id for b in bodies],
            hovertext=[
                f"<b>{b.name_zh}</b>（太阳系 · {epoch_lbl}）<br>"
                + (
                    f"日心距 {b.distance_au:.4f} AU<br>"
                    if b.distance_au is not None and b.distance_au == b.distance_au else ""
                )
                + (f"半长径 ~{b.semi_major_au:.3f} AU<br>" if b.semi_major_au else "")
                + (b.notes[:120] + "…" if len(b.notes) > 120 else b.notes)
                for b in bodies
            ],
            hoverinfo="text",
            marker=dict(
                size=sizes,
                color=[b.color_hex or "#CCC" for b in bodies],
                symbol=symbols,
                line=dict(width=1, color="#444"),
                opacity=1.0,
            ),
        ))

    view_ext = max(solar_extent_kly(layouts, scope=orbits_mode if orbits_mode in ("major", "all") else "major"), 0.02)
    p_sizes, p_syms = [], []
    for lo in planets:
        b = lo.body
        if b.id == "sol_sun":
            s = 22.0
        else:
            # 内行星在日心附近，略放大 marker 便于点击
            rel = b.d_kly / view_ext if view_ext > 0 else 1.0
            s = max(13.0, min(20.0, 14.0 + 8.0 * (1.0 - min(1.0, rel))))
        if focus_id and b.id == focus_id:
            s *= 1.4
        p_sizes.append(s)
        p_syms.append("diamond" if b.id == "sol_sun" else "circle")
    _solar_trace(planets, sizes=p_sizes, symbols=p_syms, legend=SOLAR_SYSTEM_TRACE_NAME)

    if show_planet_rings and planets:
        try:
            from .galaxy_solar_system import display_kly_per_au
            from .rings_viz import add_planet_ring_traces

            add_planet_ring_traces(
                fig, layouts, kly_per_au=display_kly_per_au(),
            )
        except ImportError:
            pass

    if show_moons and moons:
        m_sizes = [10.0 if (focus_id and lo.body.id == focus_id) else 7.0 for lo in moons]
        _solar_trace(moons, sizes=m_sizes, symbols=["circle"] * len(moons), legend="太阳系·卫星")

    if show_galaxy_hint:
        from .galaxy_solar_system import display_kly_per_au
        from .milky_way import ecliptic_kly_path_to_galactic_kly

        kpa = display_kly_per_au()
        hint_r = max(0.02, kpa * 0.35)
        theta = np.linspace(0, 2 * math.pi, 48)
        ecl_ring = [(hint_r * math.cos(t), hint_r * math.sin(t), 0.0) for t in theta]
        gal_ring = ecliptic_kly_path_to_galactic_kly(ecl_ring, kly_per_au=kpa)
        fig.add_trace(go.Scatter3d(
            x=[p[0] for p in gal_ring if p],
            y=[p[1] for p in gal_ring if p],
            z=[p[2] for p in gal_ring if p],
            mode="lines",
            name="太阳系·银河位置",
            line=dict(color="rgba(253,184,19,0.85)", width=4),
            hovertext=[
                f"太阳系在日心原点 · 历元 {epoch_lbl} · "
                f"行星历元位置已换算到银道坐标（比例 {DISPLAY_KLY_PER_AU} kly/AU）"
            ],
            hoverinfo="text",
        ))
    return layouts


def _add_navigable_trace(
    fig: Any,
    *,
    focus_id: str | None = None,
    proximity_radius_kly: float = 2.0,
    omit_sun: bool = False,
    when: Any = None,
    show_local_neighborhood: bool = True,
) -> int:
    """可点击天体图层；返回 trace 索引。"""
    import plotly.graph_objects as go

    from .galaxy_catalog import _catalog_for_query

    catalog = [b for b in _catalog_for_query(when) if b.realm != "solar_system"]
    if not show_local_neighborhood:
        catalog = [
            b for b in catalog
            if b.realm not in ("nearby_star", "exoplanet")
            or b.d_kly >= _LOCAL_VOLUME_MAX_KLY
        ]
    if omit_sun:
        catalog = [b for b in catalog if b.id != "sun"]
    xs = [b.x_kly for b in catalog]
    ys = [b.y_kly for b in catalog]
    zs = [b.z_kly for b in catalog]
    ids = [b.id for b in catalog]
    def _dist_str(d: float) -> str:
        return f"{d:.5f}" if d < 0.01 else f"{d:.3f}"

    hover = [
        f"<b>{b.name_zh}</b><br>类型: {b.category}<br>"
        f"距太阳 {_dist_str(b.d_kly)} kly<br>{b.notes[:80]}…"
        if len(b.notes) > 80 else f"<b>{b.name_zh}</b><br>类型: {b.category}<br>距太阳 {_dist_str(b.d_kly)} kly<br>{b.notes}"
        for b in catalog
    ]
    colors = []
    for b in catalog:
        if focus_id and b.id == focus_id:
            colors.append("#FFFFFF")
        elif b.id == "sun":
            colors.append("#FDB813")
        elif b.realm in _REALM_MARKER_COLOR and _REALM_MARKER_COLOR[b.realm]:
            colors.append(_REALM_MARKER_COLOR[b.realm])
        else:
            cat_key = b.category if b.category in milky_way._CATEGORY_STYLE else "bright_star"
            style = milky_way._CATEGORY_STYLE.get(cat_key, milky_way._CATEGORY_STYLE["bright_star"])
            colors.append(style["c"])
    sizes = _marker_sizes_for_bodies(
        catalog, focus_id=focus_id, proximity_radius_kly=proximity_radius_kly,
    )
    fig.add_trace(go.Scatter3d(
        x=xs, y=ys, z=zs,
        mode="markers",
        name=NAVIGABLE_TRACE_NAME,
        customdata=ids,
        text=hover,
        hoverinfo="text",
        marker=dict(size=sizes, color=colors, symbol="circle", opacity=0.95, line=dict(width=0.5, color="#333")),
    ))
    fig._tianwen_nav_bodies = catalog  # type: ignore[attr-defined]
    return len(fig.data) - 1


def _navigable_marker_colors(
    catalog: list[GalaxyBody],
    *,
    focus_id: str | None = None,
    focus_body: GalaxyBody | None = None,
) -> list[str]:
    fid = focus_body.id if focus_body else focus_id
    colors: list[str] = []
    for b in catalog:
        if fid and b.id == fid:
            colors.append("#FFFFFF")
        elif b.id == "sun":
            colors.append("#FDB813")
        elif b.realm in _REALM_MARKER_COLOR and _REALM_MARKER_COLOR[b.realm]:
            colors.append(_REALM_MARKER_COLOR[b.realm])
        else:
            cat_key = b.category if b.category in milky_way._CATEGORY_STYLE else "bright_star"
            style = milky_way._CATEGORY_STYLE.get(cat_key, milky_way._CATEGORY_STYLE["bright_star"])
            colors.append(style["c"])
    return colors


def apply_navigable_highlight(
    fig: Any,
    *,
    focus_body: GalaxyBody | None = None,
    focus_id: str | None = None,
    proximity_radius_kly: float = 2.0,
) -> None:
    """更新可点击图层高亮（焦点/邻近），不重建场景。"""
    catalog = getattr(fig, "_tianwen_nav_bodies", None)
    nav_idx = getattr(fig, "_tianwen_navigable_trace", None)
    if not catalog or nav_idx is None or nav_idx >= len(fig.data):
        return
    fid = focus_id or (focus_body.id if focus_body else None)
    sizes = _marker_sizes_for_bodies(
        catalog, focus_id=fid, focus_body=focus_body, proximity_radius_kly=proximity_radius_kly,
    )
    colors = _navigable_marker_colors(catalog, focus_id=fid, focus_body=focus_body)
    fig.update_traces(
        marker=dict(size=sizes, color=colors),
        selector=dict(name=NAVIGABLE_TRACE_NAME),
    )


def apply_solar_focus_highlight(
    fig: Any,
    *,
    focus_id: str | None = None,
    solar_layouts: list | None = None,
    solar_scope: str = "major_moons",
) -> None:
    """放大当前选中的太阳系天体标记，不重建场景。"""
    from .galaxy_solar_system import solar_extent_kly

    layouts = solar_layouts or getattr(fig, "_tianwen_solar_layouts", None)
    if not layouts:
        return
    view_ext = max(
        solar_extent_kly(layouts, scope="major" if solar_scope in ("major", "major_moons") else solar_scope),
        0.02,
    )

    def _sizes_for_trace(items: list, base: float) -> list[float]:
        out: list[float] = []
        for lo in items:
            b = lo.body
            if b.id == "sol_sun":
                s = 22.0
            else:
                rel = b.d_kly / view_ext if view_ext > 0 else 1.0
                s = max(13.0, min(20.0, base + 8.0 * (1.0 - min(1.0, rel))))
            if focus_id and b.id == focus_id:
                s *= 1.4
            out.append(s)
        return out

    planets = _solar_planet_layouts(layouts)
    moons = [lo for lo in layouts if lo.catalog.body_type == "moon"]
    fig.update_traces(
        marker=dict(size=_sizes_for_trace(planets, 14.0)),
        selector=dict(name=SOLAR_SYSTEM_TRACE_NAME),
    )
    if moons:
        fig.update_traces(
            marker=dict(size=_sizes_for_trace(moons, 7.0)),
            selector=dict(name="太阳系·卫星"),
        )


def resolve_click_to_body_id(
    fig: Any,
    point: dict,
    *,
    pick_radius_kly: float = 3.0,
) -> str | None:
    """将 Plotly 点击事件解析为 catalog 中的 body id。"""
    cd_direct = point.get("customdata")
    if cd_direct is not None:
        if isinstance(cd_direct, (list, tuple)) and cd_direct:
            return str(cd_direct[0])
        if str(cd_direct).strip():
            return str(cd_direct)

    curve = point.get("curve_number")
    pnum = point.get("point_number", point.get("point_index", 0))
    if curve is not None and curve < len(fig.data):
        trace = fig.data[curve]
        name = getattr(trace, "name", None)
        from .galaxy_lod import LOD_GALAXY_TRACE_NAME

        if name in (
            NAVIGABLE_TRACE_NAME,
            SOLAR_SYSTEM_TRACE_NAME,
            "太阳系·卫星",
            LOD_GALAXY_TRACE_NAME,
        ):
            cd = trace.customdata
            if cd is not None and pnum < len(cd):
                return str(cd[pnum])
    for key in ("x", "y", "z"):
        if key not in point:
            return None
    try:
        x, y, z = float(point["x"]), float(point["y"]), float(point["z"])
    except (TypeError, ValueError):
        return None
    from .galaxy_solar_system import display_kly_per_au

    tname = ""
    if curve is not None and curve < len(fig.data):
        tname = getattr(fig.data[curve], "name", None) or ""
        if (
            tname.startswith("银盘")
            or tname.startswith("银晕")
            or "边界" in tname
            or tname == SOLAR_ORBIT_TRACE_NAME
            or (tname and "示意" in tname and "臂" not in tname)
        ):
            return None
    eff_radius = pick_radius_kly
    if tname in (SOLAR_SYSTEM_TRACE_NAME, "太阳系·卫星"):
        eff_radius = max(0.12, 36.0 * display_kly_per_au())
    realms = frozenset({"solar_system"}) if eff_radius < 1.0 else None
    near = nearest_bodies(x, y, z, radius_kly=eff_radius, limit=5, realms=realms)
    if not near:
        return None
    if tname in (SOLAR_SYSTEM_TRACE_NAME, "太阳系·卫星"):
        solar_hits = [t for t in near if t[0].realm == "solar_system"]
        if solar_hits:
            return solar_hits[0][0].id
    return near[0][0].id


_SCENE_BUILD_CACHE: dict[tuple, dict[str, Any]] = {}


def figure_uirevision(
    view_mode: str,
    solar_epoch: Any,
    *,
    solar_display_kly_per_au: float = 0.12,
    animated: bool = False,
    scene_origin: str = DEFAULT_SCENE_ORIGIN,
) -> str:
    """稳定 uirevision：不含焦点/相机，避免切换天体时重置用户手动旋转缩放。"""
    from .galaxy_catalog import _epoch_key

    anim = 1 if animated else 0
    return (
        f"galaxy_{view_mode}_{scene_origin}_{solar_display_kly_per_au:.3f}"
        f"_{_epoch_key(solar_epoch)}_a{anim}"
    )


def build_galaxy_scene(
    *,
    disk_stars: int = 8000,
    halo_stars: int = 2000,
    include_arms: bool = True,
    include_disk_ring: bool = True,
    landmark_categories: set[str] | None = None,
    show_schematic_landmarks: bool = False,
    seed_disk: int = 42,
    seed_halo: int = 43,
    scene_origin: SceneOrigin = DEFAULT_SCENE_ORIGIN,
) -> dict[str, Any]:
    """构建场景数据（供 Plotly / 其他渲染器使用）。"""
    key = (
        disk_stars, halo_stars, include_arms, include_disk_ring,
        show_schematic_landmarks, seed_disk, seed_halo,
        tuple(sorted(landmark_categories)) if landmark_categories else None,
        scene_origin,
    )
    if key in _SCENE_BUILD_CACHE:
        return _SCENE_BUILD_CACHE[key]

    disk = shift_xyz_array(generate_disk_star_field(disk_stars, seed=seed_disk), origin=scene_origin)
    halo = shift_xyz_array(generate_halo_star_field(halo_stars, seed=seed_halo), origin=scene_origin)
    arms = []
    if include_arms:
        for name, xyz in dense_spiral_arms():
            arms.append((name, shift_xyz_array(xyz, origin=scene_origin)))
    landmarks = all_landmarks(include_schematic=show_schematic_landmarks)
    if landmark_categories:
        landmarks = [o for o in landmarks if o.category in landmark_categories]

    by_cat: dict[str, list[GalacticObject]] = {}
    for obj in landmarks:
        by_cat.setdefault(obj.category, []).append(obj)

    ring_raw = disk_ring_polyline() if include_disk_ring else None
    ring = shift_xyz_array(ring_raw, origin=scene_origin) if ring_raw is not None else None
    gc_h = galactic_to_helio_kly(0, 0, GC_DISTANCE_KLY)
    scene = {
        "disk": disk,
        "halo": halo,
        "arms": arms,
        "disk_ring": ring,
        "by_category": by_cat,
        "landmark_count": len(landmarks),
        "gc_xyz": to_scene_kly(*gc_h, origin=scene_origin),
        "sun_xyz": to_scene_kly(0.0, 0.0, 0.0, origin=scene_origin),
        "radius_kly": DISK_RADIUS_KLY,
        "scene_origin": scene_origin,
    }
    _SCENE_BUILD_CACHE[key] = scene
    return scene


def plot_galaxy_interactive(
    *,
    disk_stars: int = 8000,
    halo_stars: int = 2000,
    show_disk: bool = True,
    show_halo: bool = True,
    show_arms: bool = True,
    show_landmarks: bool = True,
    show_ring: bool = True,
    show_navigable: bool = True,
    show_solar_system: bool = True,
    show_solar_orbits: bool = True,
    show_planet_rings: bool = True,
    show_belt_zones: bool = True,
    solar_epoch: Any = None,
    include_nearby: bool = True,
    include_exoplanets: bool = True,
    include_local_group: bool = False,
    exoplanet_max_dist_pc: float = 30.0,
    exoplanet_limit: int = 200,
    show_solar_moons: bool | None = None,
    show_schematic_landmarks: bool = False,
    show_local_neighborhood: bool = True,
    show_nearby_galaxies: bool = False,
    solar_shell_mode: bool = False,
    galaxy_interior_id: str | None = None,
    show_all_solar_bodies: bool = False,
    animate_solar: bool = False,  # 应用内统一静态图
    animate: bool | None = None,
    animation_span_days: float = 365.25,
    animation_frames: int = 48,
    animation_fps: float = 8.0,
    animation_loop: bool = False,
    animation_autoplay: bool = False,
    galaxy_rotation_turns: float = 0.12,
    rotate_galaxy: bool = True,
    solar_display_kly_per_au: float | None = None,
    view_mode: str = "galaxy",
    scene_origin: SceneOrigin | None = None,
    camera: str = "overview",
    focus_body_id: str | None = None,
    proximity_radius_kly: float = 2.0,
    title: str = "天问 · 银河系交互模型",
    save_path: str | Path | None = None,
    show: bool = False,
    height: int = 720,
) -> Any:
    """Plotly 3D 银河系：鼠标拖动旋转、滚轮缩放、图例切换图层。"""
    try:
        import plotly.graph_objects as go
    except ImportError as e:
        raise ImportError("需要 plotly: pip install plotly") from e

    from .galaxy_catalog import _epoch_key, set_catalog_epoch
    from .galaxy_solar_system import (
        apply_solar_scene_axes,
        build_solar_system_bodies,
        resolve_solar_camera,
        set_display_kly_per_au,
        solar_extent_kly,
        solar_scene_axis_ranges,
        solar_view_use_cube_axes,
    )

    if solar_display_kly_per_au is not None:
        set_display_kly_per_au(solar_display_kly_per_au)

    solar_view = view_mode == "solar"
    origin: SceneOrigin = scene_origin or ("heliocentric" if solar_view else DEFAULT_SCENE_ORIGIN)
    from .galaxy_catalog import set_scene_origin

    set_scene_origin(origin)
    if solar_view:
        show_disk = False
        show_halo = False
        show_arms = False
        show_ring = False
        show_landmarks = False
        include_nearby = False
        include_exoplanets = False
        if camera == "overview":
            camera = "solar_system"
    if show_solar_moons is None:
        show_solar_moons = not solar_view
    if solar_view:
        solar_scope = "major_moons" if show_solar_moons else "major"
    elif show_all_solar_bodies:
        solar_scope = "all" if show_solar_moons else "major_moons"
    else:
        solar_scope = "major_moons" if show_solar_moons else "major"

    do_animate = animate if animate is not None else animate_solar
    if do_animate:
        disk_stars = min(disk_stars, 2000)
        halo_stars = min(halo_stars, 800)
        animation_frames = min(animation_frames, 60)
    orbits_mode = "major" if solar_view or not show_all_solar_bodies else "all"

    set_catalog_epoch(solar_epoch)
    get_catalog(
        solar_epoch,
        include_nearby=include_nearby,
        include_exoplanets=include_exoplanets,
        include_local_group=include_local_group,
        include_nearby_galaxies=show_nearby_galaxies and solar_view,
        include_solar_in_catalog=not solar_view,
        exoplanet_max_dist_pc=exoplanet_max_dist_pc,
        exoplanet_limit=exoplanet_limit,
    )

    scene = build_galaxy_scene(
        disk_stars=disk_stars if show_disk else 0,
        halo_stars=halo_stars if show_halo else 0,
        include_arms=show_arms,
        include_disk_ring=show_ring,
        show_schematic_landmarks=show_schematic_landmarks,
        scene_origin=origin,
    )
    fig = go.Figure()

    if show_disk and len(scene["disk"]):
        d = scene["disk"]
        fig.add_trace(go.Scatter3d(
            x=d[:, 0], y=d[:, 1], z=d[:, 2],
            mode="markers",
            name=f"银盘恒星场 (~{len(d)})",
            marker=dict(size=1.2, color="rgba(170,190,220,0.15)", symbol="circle"),
            hoverinfo="skip",
        ))

    if show_halo and len(scene["halo"]):
        h = scene["halo"]
        fig.add_trace(go.Scatter3d(
            x=h[:, 0], y=h[:, 1], z=h[:, 2],
            mode="markers",
            name=f"银晕 (~{len(h)})",
            marker=dict(size=1.0, color="rgba(140,100,180,0.12)", symbol="circle"),
            hoverinfo="skip",
        ))

    if show_ring and scene["disk_ring"] is not None:
        ring = scene["disk_ring"]
        fig.add_trace(go.Scatter3d(
            x=ring[:, 0], y=ring[:, 1], z=ring[:, 2],
            mode="lines",
            name=f"银盘边界 {DISK_RADIUS_KLY:.0f} kly",
            line=dict(color="rgba(80,100,180,0.5)", width=3),
            hoverinfo="skip",
        ))

    if show_arms:
        for arm_name, xyz in scene["arms"]:
            fig.add_trace(go.Scatter3d(
                x=xyz[:, 0], y=xyz[:, 1], z=xyz[:, 2],
                mode="lines",
                name=arm_name,
                line=dict(color="rgba(60,140,255,0.75)", width=4),
                hoverinfo="skip",
            ))

    _view_scope = "major" if solar_scope in ("major", "major_moons") else solar_scope
    _galaxy_interior = bool(solar_view and galaxy_interior_id)
    _draw_solar_traces = (
        show_solar_system
        and not (solar_view and solar_shell_mode)
        and not _galaxy_interior
    )

    solar_layouts: list = []
    if solar_view or show_solar_system:
        solar_layouts = build_solar_system_bodies(solar_epoch, scope=solar_scope)
    if _galaxy_interior:
        from .galaxy_extended import build_solar_nearby_galaxy_bodies
        from .galaxy_lod import add_galaxy_interior_traces

        _gi_body = None
        for _gb in build_solar_nearby_galaxy_bodies():
            if _gb.id == galaxy_interior_id:
                _gi_body = _gb
                break
        if _gi_body is not None:
            add_galaxy_interior_traces(fig, _gi_body)
    elif _draw_solar_traces and solar_layouts:
        _add_solar_system_traces(
            fig,
            layouts=solar_layouts,
            focus_id=focus_body_id,
            show_orbits=show_solar_orbits,
            show_moons=show_solar_moons,
            show_planet_rings=show_planet_rings,
            show_belt_zones=show_belt_zones,
            show_galaxy_hint=not solar_view,
            orbits_mode=orbits_mode,
            when=solar_epoch,
            scene_origin=origin,
        )

    _lod_shell_r: float | None = None
    if solar_view and not _galaxy_interior and (solar_shell_mode or show_nearby_galaxies):
        from .galaxy_lod import (
            LOD_SOLAR_BEACON_ID,
            add_lod_galaxy_traces,
            build_solar_shell_lod_bodies,
            solar_lod_beacon_radius_kly,
            solar_shell_beacon_body,
        )

        _lod_shell_r = solar_lod_beacon_radius_kly(
            solar_extent_kly(solar_layouts, scope=_view_scope) if solar_layouts else 0.5,
        )
        if solar_shell_mode:
            _lod_bodies = build_solar_shell_lod_bodies(include_galaxies=show_nearby_galaxies)
        else:
            from .galaxy_extended import build_solar_nearby_galaxy_bodies
            _lod_bodies = build_solar_nearby_galaxy_bodies()
        _lg_focus = None
        if focus_body_id:
            for _lb in _lod_bodies:
                if _lb.id == focus_body_id:
                    _lg_focus = _lb
                    break
        if focus_body_id == LOD_SOLAR_BEACON_ID and _lg_focus is None:
            _lg_focus = solar_shell_beacon_body()
        add_lod_galaxy_traces(
            fig,
            _lod_bodies,
            focus_id=focus_body_id,
            focus_body=_lg_focus,
            solar_shell_radius_kly=_lod_shell_r,
        )

    navigable_idx: int | None = None
    if show_navigable and not solar_view:
        navigable_idx = _add_navigable_trace(
            fig,
            focus_id=focus_body_id,
            proximity_radius_kly=proximity_radius_kly,
            omit_sun=show_solar_system,
            when=solar_epoch,
            show_local_neighborhood=show_local_neighborhood,
        )
    elif show_landmarks:
        for cat, objs in scene["by_category"].items():
            if not objs:
                continue
            style = milky_way._CATEGORY_STYLE.get(cat, milky_way._CATEGORY_STYLE["bright_star"])
            xs, ys, zs, texts = [], [], [], []
            for o in objs:
                hx, hy, hz = o.xyz_kly
                x, y, z = to_scene_kly(hx, hy, hz, origin=origin)
                xs.append(x)
                ys.append(y)
                zs.append(z)
                texts.append(
                    f"<b>{o.name_zh}</b><br>"
                    f"类型: {_CATEGORY_ZH.get(cat, cat)}<br>"
                    f"银经 l={o.l_deg:.1f}° 银纬 b={o.b_deg:.1f}°<br>"
                    f"距太阳 {o.d_kly:.2f} kly ({o.d_kly * 1000:.0f} ly)"
                )
            fig.add_trace(go.Scatter3d(
                x=xs, y=ys, z=zs,
                mode="markers",
                name=_CATEGORY_ZH.get(cat, cat),
                text=texts,
                hoverinfo="text",
                marker=dict(
                    size=max(3, style["s"] / 8),
                    color=style["c"],
                    symbol="diamond" if cat == "center" else "circle",
                    opacity=style["alpha"],
                ),
            ))

    if show_landmarks and show_navigable:
        pass
    elif not show_navigable and not solar_view:
        gc = scene["gc_xyz"]
        sun = scene["sun_xyz"]
        fig.add_trace(go.Scatter3d(
            x=[gc[0]], y=[gc[1]], z=[gc[2]],
            mode="markers+text",
            name="银心 Sgr A*",
            text=["银心"],
            textposition="top center",
            marker=dict(size=12, color="#FFEE66", symbol="diamond"),
            hovertext=[f"银心 Sgr A* · 场景原点 · 距太阳约 {GC_DISTANCE_KLY:.1f} kly"],
            hoverinfo="text",
        ))
        fig.add_trace(go.Scatter3d(
            x=[sun[0]], y=[sun[1]], z=[sun[2]],
            mode="markers+text",
            name="太阳",
            text=["太阳"],
            textposition="bottom center",
            marker=dict(size=12, color="#FDB813", symbol="circle", line=dict(color="#FFE566", width=2)),
            hovertext=[f"太阳 · 场景坐标 ({sun[0]:.1f}, {sun[1]:.1f}, {sun[2]:.1f}) kly"],
            hoverinfo="text",
        ))

    solar_axis: dict[str, list[float]] | None = None
    _focus = get_body(focus_body_id) if focus_body_id else None
    use_solar_view = solar_view or (
        camera in ("local", "solar_system")
        or (
            camera == "focus"
            and _focus is not None
            and (
                _focus.id in ("sun", "sol_sun")
                or _focus.realm == "solar_system"
                or _focus.realm == "local_galaxy"
            )
        )
    )
    solar_focus = focus_body_id if (
        focus_body_id and focus_body_id.startswith("sol_")
    ) else None
    from .galaxy_lod import (
        LOD_SOLAR_BEACON_ID,
        camera_galaxy_interior,
        galaxy_interior_axis_ranges,
        galaxy_interior_radius_kly,
        solar_lod_display_xyz,
    )
    from .galaxy_extended import build_solar_nearby_galaxy_bodies
    from .galaxy_solar_system import (
        camera_solar_shell_overview,
        solar_shell_axis_ranges,
    )

    _gi_body_cam = None
    if _galaxy_interior and galaxy_interior_id:
        for _gb in build_solar_nearby_galaxy_bodies():
            if _gb.id == galaxy_interior_id:
                _gi_body_cam = _gb
                break

    _galaxy_focus_xyz: tuple[float, float, float] | None = None
    if (
        use_solar_view
        and solar_layouts
        and _lod_shell_r
        and focus_body_id
        and focus_body_id.startswith("lg_")
    ):
        _gf = _focus or get_body(focus_body_id)
        if _gf is not None:
            _galaxy_focus_xyz = solar_lod_display_xyz(_gf, beacon_radius_kly=_lod_shell_r)
    if use_solar_view and solar_layouts:
        view_scope = _view_scope
        _shell = _lod_shell_r or 0.0
        if _galaxy_interior and _gi_body_cam is not None:
            _gr = galaxy_interior_radius_kly(_gi_body_cam)
            cam = camera_galaxy_interior(_gr)
            solar_axis = galaxy_interior_axis_ranges(_gr)
        elif solar_shell_mode and _shell > 0:
            cam = camera_solar_shell_overview(_shell)
            solar_axis = solar_shell_axis_ranges(_shell)
        elif camera == "focus" and focus_body_id == LOD_SOLAR_BEACON_ID:
            cam = camera_look_at(0.0, 0.0, 0.0, realm="solar_system")
            solar_axis = solar_shell_axis_ranges(_shell) if _shell > 0 else solar_scene_axis_ranges(
                solar_layouts, scope=view_scope,
            )
        elif camera == "focus" and _galaxy_focus_xyz is not None:
            gx, gy, gz = _galaxy_focus_xyz
            cam = camera_look_at(gx, gy, gz, realm="local_galaxy")
            solar_axis = solar_scene_axis_ranges(
                solar_layouts,
                galaxy_shell_radius_kly=_shell,
                focus_xyz=_galaxy_focus_xyz,
                scope=view_scope,
            )
        else:
            _cube = solar_view_use_cube_axes(camera)
            cam = resolve_solar_camera(
                camera, solar_layouts, focus_id=solar_focus, scope=view_scope,
            )
            solar_axis = solar_scene_axis_ranges(
                solar_layouts,
                focus_id=solar_focus,
                scope=view_scope,
                galaxy_shell_radius_kly=_shell,
                cube=_cube,
            )
    elif camera == "focus" and focus_body_id:
        body = get_body(focus_body_id)
        if body:
            cam = camera_look_at(body.x_kly, body.y_kly, body.z_kly, realm=body.realm)
        else:
            cam = resolve_camera_preset("overview", origin=origin)
    else:
        cam = resolve_camera_preset(camera, origin=origin)

    _axis_t = "场景 X (kly)" if origin == "galactic_center" else "X (kly)"
    scene_kw: dict[str, Any] = dict(
        bgcolor="#050510",
        xaxis=dict(title=_axis_t, gridcolor="#222", showbackground=False),
        yaxis=dict(title="Y (kly)", gridcolor="#222", showbackground=False),
        zaxis=dict(title="Z (kly)", gridcolor="#222", showbackground=False),
        aspectmode="data",
        camera=dict(eye=cam["eye"], up=cam.get("up", dict(x=0, y=0, z=1)), center=cam["center"]),
    )
    _cube_axes = bool(solar_axis and solar_view and solar_view_use_cube_axes(camera))
    apply_solar_scene_axes(scene_kw, solar_axis, cube=_cube_axes)

    _title_suffix = " · 银心为原点" if origin == "galactic_center" and not solar_view else ""
    fig.update_layout(
        title=dict(text=(title + _title_suffix) if title else _title_suffix.strip(" · "),
                   x=0.5, font=dict(size=16, color="#EEE")),
        template="plotly_dark",
        paper_bgcolor="#050510",
        height=height,
        margin=dict(l=0, r=0, t=50, b=0),
        clickmode="event" if solar_view else "select",
        scene=scene_kw,
        legend=dict(
            bgcolor="rgba(20,20,30,0.85)",
            bordercolor="#444",
            font=dict(size=10),
            y=0.98,
            x=0.01,
        ),
        uirevision=figure_uirevision(
            view_mode,
            solar_epoch,
            solar_display_kly_per_au=solar_display_kly_per_au or 0.12,
            animated=do_animate,
            scene_origin=origin,
        ),
    )

    _catalog = get_catalog(
        solar_epoch,
        include_nearby=include_nearby,
        include_exoplanets=include_exoplanets,
        include_local_group=include_local_group,
        include_nearby_galaxies=show_nearby_galaxies and solar_view,
        include_solar_in_catalog=not solar_view,
        exoplanet_max_dist_pc=exoplanet_max_dist_pc,
        exoplanet_limit=exoplanet_limit,
    )
    cat_n = len(_catalog)
    solar_n = len(solar_layouts) if solar_layouts else 0
    if solar_view:
        hint_lead = (
            f"太阳系三维 · 历元 {solar_n} 个天体 · 拖动旋转/滚轮缩放 · "
            "点击行星查看详情"
        )
    else:
        hint_lead = (
            "拖动旋转 · 滚轮缩放 · 点击光点查看详情 · "
            "金=太阳系 · 青=邻近星 · 绿=系外行星 · 白/彩=银河地标"
        )
    hint = (
        f"{hint_lead}<br>"
        f"盘半径 ~{DISK_RADIUS_KLY:.0f} kly · 目录可查询 {cat_n} 个真实坐标天体"
    )
    n_fr = 0
    if do_animate:
        _frame_ms = max(50, int(1000 / max(1.0, animation_fps)))
        _anim_loop = animation_loop or (solar_view and do_animate)
        if solar_view and show_solar_system:
            from .galaxy_animation import collect_solar_restyle_frames

            _frames, _, _ = collect_solar_restyle_frames(
                fig,
                solar_epoch,
                span_days=animation_span_days,
                n_frames=animation_frames,
                solar_scope=solar_scope,
            )
            n_fr = len(_frames)
            fig._tianwen_restyle_player = True  # type: ignore[attr-defined]
            fig._tianwen_frame_duration_ms = _frame_ms  # type: ignore[attr-defined]
            fig._tianwen_animation_loop = _anim_loop  # type: ignore[attr-defined]
            fig._tianwen_animation_autoplay = animation_autoplay  # type: ignore[attr-defined]
        else:
            from .galaxy_animation import attach_full_animation

            n_fr = attach_full_animation(
                fig,
                start=solar_epoch,
                span_days=animation_span_days,
                n_frames=animation_frames,
                frame_duration_ms=_frame_ms,
                focus_id=focus_body_id,
                title_prefix=title + " · " if title else "",
                galaxy_rotation_turns=galaxy_rotation_turns,
                rotate_galaxy=rotate_galaxy,
                animate_solar=show_solar_system,
                solar_scope=solar_scope,
                loop=_anim_loop,
            )
            fig._tianwen_animation_autoplay = animation_autoplay  # type: ignore[attr-defined]
        if n_fr > 0:
            hint += (
                f" · 动画 {n_fr} 帧（{animation_span_days:.0f} 天"
                + (" · 银道示意旋转" if rotate_galaxy and not solar_view else "")
                + (" · 太阳系历元运动" if show_solar_system else "")
                + "）"
            )
    fig.add_annotation(
        text=hint,
        xref="paper", yref="paper", x=0.5, y=0.01,
        showarrow=False, font=dict(size=10, color="#888"),
    )

    if save_path:
        out = Path(save_path)
        if do_animate and getattr(fig, "_tianwen_restyle_player", False):
            from .galaxy_animation import figure_to_solar_player_html

            _dur = int(getattr(fig, "_tianwen_frame_duration_ms", 120) or 120)
            _loop = bool(getattr(fig, "_tianwen_animation_loop", True))
            html = figure_to_solar_player_html(
                fig,
                start=solar_epoch,
                span_days=animation_span_days,
                n_frames=animation_frames,
                frame_duration_ms=_dur,
                loop=_loop,
                solar_scope=solar_scope,
            )
            out.write_text(
                f"<!DOCTYPE html><html><head><meta charset=\"utf-8\"/>"
                f"<title>天问 · 太阳系</title></head><body>{html}</body></html>",
                encoding="utf-8",
            )
            if show:
                import webbrowser
                webbrowser.open(out.resolve().as_uri())
        else:
            _post = None
            if do_animate and getattr(fig, "frames", None) and getattr(
                fig, "_tianwen_animation_autoplay", False,
            ):
                from .galaxy_animation import solar_playback_init_js

                _dur = int(getattr(fig, "_tianwen_frame_duration_ms", 120) or 120)
                _loop = bool(getattr(fig, "_tianwen_animation_loop", False))
                _post = solar_playback_init_js(_dur, loop=_loop)
            fig.write_html(
                str(out),
                include_plotlyjs="cdn",
                auto_open=show,
                config={"scrollZoom": True, "displayModeBar": True},
                post_script=_post,
            )
    elif show:
        fig.show()
    fig._tianwen_navigable_trace = navigable_idx  # type: ignore[attr-defined]
    fig._tianwen_solar_layouts = solar_layouts  # type: ignore[attr-defined]
    fig._tianwen_solar_scope = solar_scope  # type: ignore[attr-defined]
    fig._tianwen_solar_view = solar_view  # type: ignore[attr-defined]
    fig._tianwen_lod_shell_kly = _lod_shell_r  # type: ignore[attr-defined]
    fig._tianwen_solar_shell_mode = solar_shell_mode  # type: ignore[attr-defined]
    fig._tianwen_galaxy_interior_id = galaxy_interior_id  # type: ignore[attr-defined]
    return fig


def apply_figure_interaction_styles(
    fig: Any,
    *,
    focus_body: GalaxyBody | None = None,
    focus_id: str | None = None,
    proximity_radius_kly: float = 2.0,
    solar_scope: str = "major_moons",
) -> None:
    """切换焦点/邻近半径时仅更新标记样式（不重建 trace）。"""
    fid = focus_id or (focus_body.id if focus_body else None)
    apply_navigable_highlight(
        fig,
        focus_body=focus_body,
        focus_id=fid,
        proximity_radius_kly=proximity_radius_kly,
    )
    solar_fid = fid if fid and str(fid).startswith("sol_") else None
    apply_solar_focus_highlight(
        fig, focus_id=solar_fid, solar_scope=solar_scope,
    )
    try:
        from .galaxy_animation import apply_animation_solar_focus

        apply_animation_solar_focus(fig, focus_id=solar_fid)
    except ImportError:
        pass
    try:
        from .galaxy_lod import apply_lod_galaxy_styles

        obs = None
        if focus_body is not None:
            obs = (focus_body.x_kly, focus_body.y_kly, focus_body.z_kly)
        apply_lod_galaxy_styles(
            fig,
            focus_body=focus_body,
            focus_id=fid,
            observer_xyz=obs,
        )
    except ImportError:
        pass


def scene_camera_apply_key(
    fig: Any,
    *,
    camera: str,
    view_mode: str,
    focus_body_id: str | None,
    solar_display_kly_per_au: float,
    solar_shell_mode: bool = False,
    galaxy_interior_id: str | None = None,
) -> tuple:
    """用于判断是否需要重新套用预设相机（避免每次 rerun 覆盖用户手动旋转）。"""
    focus_part = (focus_body_id or "") if camera == "focus" else ""
    return (
        id(fig),
        view_mode,
        camera,
        focus_part,
        round(float(solar_display_kly_per_au), 4),
        bool(solar_shell_mode),
        galaxy_interior_id or "",
    )


def apply_scene_camera(
    fig: Any,
    *,
    camera: str,
    view_mode: str = "galaxy",
    focus_body: GalaxyBody | None = None,
    focus_body_id: str | None = None,
    solar_layouts: list | None = None,
    solar_scope: str = "major_moons",
    solar_display_kly_per_au: float | None = None,
    solar_epoch: Any = None,
    scene_origin: SceneOrigin | None = None,
) -> None:
    """仅更新场景相机/坐标轴（不重建 trace），供 Streamlit 切换焦点时加速。"""
    from .galaxy_catalog import camera_look_at, get_scene_origin
    from .galaxy_solar_system import (
        apply_solar_scene_axes,
        resolve_solar_camera,
        solar_scene_axis_ranges,
        solar_view_use_cube_axes,
    )

    fid = focus_body_id or (focus_body.id if focus_body else None)
    solar_view = view_mode == "solar"
    origin = scene_origin or get_scene_origin()
    use_solar_view = solar_view or (
        camera in ("local", "solar_system")
        or (
            camera == "focus"
            and focus_body is not None
            and (
                focus_body.id in ("sun", "sol_sun")
                or focus_body.realm == "solar_system"
                or focus_body.realm == "local_galaxy"
            )
        )
    )
    solar_focus = fid if fid and fid.startswith("sol_") else None
    solar_axis: dict[str, list[float]] | None = None
    shell_r = getattr(fig, "_tianwen_lod_shell_kly", None) or 0.0
    shell_mode = bool(getattr(fig, "_tianwen_solar_shell_mode", False))
    gi_id = getattr(fig, "_tianwen_galaxy_interior_id", None)
    from .galaxy_lod import (
        LOD_SOLAR_BEACON_ID,
        camera_galaxy_interior,
        galaxy_interior_axis_ranges,
        galaxy_interior_radius_kly,
        solar_lod_display_xyz,
    )
    from .galaxy_extended import build_solar_nearby_galaxy_bodies
    from .galaxy_solar_system import (
        camera_solar_shell_overview,
        solar_shell_axis_ranges,
    )

    _gi_body_cam = None
    if gi_id:
        for _gb in build_solar_nearby_galaxy_bodies():
            if _gb.id == gi_id:
                _gi_body_cam = _gb
                break

    galaxy_focus_xyz: tuple[float, float, float] | None = None
    if shell_r and fid and fid.startswith("lg_"):
        _gb = focus_body or get_body(fid, solar_epoch)
        if _gb is not None:
            galaxy_focus_xyz = solar_lod_display_xyz(_gb, beacon_radius_kly=shell_r)

    if use_solar_view and solar_layouts:
        view_scope = "major" if solar_scope in ("major", "major_moons") else solar_scope
        _shell = float(shell_r) if shell_r else 0.0
        if gi_id and _gi_body_cam is not None:
            _gr = galaxy_interior_radius_kly(_gi_body_cam)
            cam = camera_galaxy_interior(_gr)
            solar_axis = galaxy_interior_axis_ranges(_gr)
        elif shell_mode and _shell > 0:
            cam = camera_solar_shell_overview(_shell)
            solar_axis = solar_shell_axis_ranges(_shell)
        elif camera == "focus" and fid == LOD_SOLAR_BEACON_ID:
            cam = camera_look_at(0.0, 0.0, 0.0, realm="solar_system")
            solar_axis = solar_shell_axis_ranges(_shell) if _shell > 0 else solar_scene_axis_ranges(
                solar_layouts, scope=view_scope,
            )
        elif camera == "focus" and galaxy_focus_xyz is not None:
            gx, gy, gz = galaxy_focus_xyz
            cam = camera_look_at(gx, gy, gz, realm="local_galaxy")
            solar_axis = solar_scene_axis_ranges(
                solar_layouts,
                galaxy_shell_radius_kly=_shell,
                focus_xyz=galaxy_focus_xyz,
                scope=view_scope,
            )
        else:
            _cube = solar_view_use_cube_axes(camera)
            cam = resolve_solar_camera(
                camera, solar_layouts, focus_id=solar_focus, scope=view_scope,
            )
            solar_axis = solar_scene_axis_ranges(
                solar_layouts,
                focus_id=solar_focus,
                scope=view_scope,
                galaxy_shell_radius_kly=_shell,
                cube=_cube,
            )
    elif camera == "focus" and focus_body is not None:
        cam = camera_look_at(
            focus_body.x_kly, focus_body.y_kly, focus_body.z_kly, realm=focus_body.realm,
        )
    elif camera == "focus" and fid:
        body = get_body(fid, solar_epoch)
        if body:
            cam = camera_look_at(body.x_kly, body.y_kly, body.z_kly, realm=body.realm)
        else:
            cam = resolve_camera_preset("overview", origin=origin)
    else:
        cam = resolve_camera_preset(camera, origin=origin)

    scene_kw: dict[str, Any] = dict(
        bgcolor="#050510",
        xaxis=dict(title="X (kly)", gridcolor="#222", showbackground=False),
        yaxis=dict(title="Y (kly)", gridcolor="#222", showbackground=False),
        zaxis=dict(title="Z (kly)", gridcolor="#222", showbackground=False),
        aspectmode="data",
        camera=dict(eye=cam["eye"], up=cam.get("up", dict(x=0, y=0, z=1)), center=cam["center"]),
    )
    _cube_axes = bool(solar_axis and solar_view and solar_view_use_cube_axes(camera))
    apply_solar_scene_axes(scene_kw, solar_axis, cube=_cube_axes)

    fig.update_layout(scene=scene_kw)


def list_camera_presets() -> list[tuple[str, str]]:
    return [(k, v["label"]) for k, v in _CAMERA_PRESETS.items()]
