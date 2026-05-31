"""
远近分级显示（LOD）：远处为示意小球，靠近/选中时展示全貌。

适用于本星系群星系及日后其他星系场景。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

from .galaxy_catalog import GalaxyBody

LOD_GALAXY_TRACE_NAME = "天球·LOD"
LOD_GALAXY_MESH_PREFIX = "天球·球体·"
LOD_SOLAR_BEACON_ID = "lod_solar_system"
GALAXY_INTERIOR_TRACE = "星系·示意"
GALAXY_INTERIOR_SUN_HINT = "太阳系方向"

# 远景：统一紫色光点
LOD_BEACON_COLOR = "#BB88FF"
LOD_BEACON_SIZE = 7.0
LOD_BEACON_OPACITY = 0.82

# 近景：放大 + 标签 + 示意球体半径 (kly)
LOD_DETAIL_MARKER_SIZE = 16.0
LOD_DETAIL_OPACITY = 1.0
LOD_SPHERE_RADIUS_KLY = 0.42
LOD_SPHERE_MESH_N = 14

# 太阳系视窗：真实距离在 10²–10³ kly，与行星尺度不共存；沿真实方向压到「天球」上
LOD_SOLAR_SHELL_MIN_KLY = 0.42
LOD_SOLAR_SHELL_FACTOR = 0.88


@dataclass(frozen=True)
class GalaxyLodDisplay:
    mode: str  # beacon | detail
    marker_size: float
    opacity: float
    show_label: bool
    hover_text: str
    sphere_radius_kly: float


def galaxy_direction_unit(body: GalaxyBody) -> tuple[float, float, float]:
    d = math.sqrt(body.x_kly ** 2 + body.y_kly ** 2 + body.z_kly ** 2)
    if d < 1e-12:
        return 0.0, 0.0, 1.0
    return body.x_kly / d, body.y_kly / d, body.z_kly / d


def solar_lod_beacon_radius_kly(solar_extent_kly: float) -> float:
    """邻近星系在太阳系视图中的示意半径（kly）。"""
    ext = max(float(solar_extent_kly), 0.05)
    return max(LOD_SOLAR_SHELL_MIN_KLY, ext * LOD_SOLAR_SHELL_FACTOR)


def solar_lod_display_xyz(
    body: GalaxyBody,
    *,
    beacon_radius_kly: float,
) -> tuple[float, float, float]:
    ux, uy, uz = galaxy_direction_unit(body)
    r = float(beacon_radius_kly)
    return ux * r, uy * r, uz * r


def is_solar_shell_beacon(body: GalaxyBody | None = None, *, body_id: str | None = None) -> bool:
    bid = body_id or (body.id if body else None)
    return bid == LOD_SOLAR_BEACON_ID


def is_nearby_galaxy_id(body_id: str | None) -> bool:
    return bool(body_id and body_id.startswith("lg_"))


def solar_shell_beacon_body() -> GalaxyBody:
    """天球视图中心：太阳系示意紫点（日心）。"""
    return GalaxyBody(
        id=LOD_SOLAR_BEACON_ID,
        name_zh="太阳系",
        category="solar_beacon",
        realm="solar_shell",
        l_deg=0.0,
        b_deg=0.0,
        d_kly=0.0,
        x_kly=0.0,
        y_kly=0.0,
        z_kly=0.0,
        notes="日心原点 · 点击此紫点进入行星与轨道视图。",
    )


def build_solar_shell_lod_bodies(*, include_galaxies: bool = True) -> list[GalaxyBody]:
    """天球模式：太阳系紫点 + 可选邻近星系紫点。"""
    from .galaxy_extended import build_solar_nearby_galaxy_bodies

    out = [solar_shell_beacon_body()]
    if include_galaxies:
        out.extend(build_solar_nearby_galaxy_bodies())
    return out


def _lod_positions(
    bodies: list[GalaxyBody],
    *,
    solar_shell_radius_kly: float | None,
) -> list[tuple[float, float, float]]:
    if solar_shell_radius_kly is None:
        return [(b.x_kly, b.y_kly, b.z_kly) for b in bodies]
    r = solar_shell_radius_kly
    out: list[tuple[float, float, float]] = []
    for b in bodies:
        if is_solar_shell_beacon(b):
            out.append((0.0, 0.0, 0.0))
        else:
            out.append(solar_lod_display_xyz(b, beacon_radius_kly=r))
    return out


def reveal_radius_kly(body: GalaxyBody) -> float:
    """判定「靠近」的距离尺度（日心 kly）。"""
    if body.d_kly < 1.0:
        return 0.25
    return max(2.0, min(body.d_kly * 0.12, body.d_kly * 0.35))


def is_galaxy_detail(
    body: GalaxyBody,
    *,
    focus_id: str | None = None,
    focus_body: GalaxyBody | None = None,
    observer_xyz: tuple[float, float, float] | None = None,
    solar_shell_radius_kly: float | None = None,
) -> bool:
    fid = focus_body.id if focus_body else focus_id
    if fid and body.id == fid:
        return True
    if solar_shell_radius_kly is not None:
        return False
    if observer_xyz is not None:
        ox, oy, oz = observer_xyz
        if body.distance_to(ox, oy, oz) <= reveal_radius_kly(body):
            return True
    return False


def compute_galaxy_lod(
    body: GalaxyBody,
    *,
    focus_id: str | None = None,
    focus_body: GalaxyBody | None = None,
    observer_xyz: tuple[float, float, float] | None = None,
    solar_shell_radius_kly: float | None = None,
) -> GalaxyLodDisplay:
    detail = is_galaxy_detail(
        body,
        focus_id=focus_id,
        focus_body=focus_body,
        observer_xyz=observer_xyz,
        solar_shell_radius_kly=solar_shell_radius_kly,
    )
    dist_ly = body.d_kly * 1000.0
    shell_note = (
        "<br><i>天球视图：方向真实，距离已压缩；点击紫点进入。</i>"
        if solar_shell_radius_kly is not None
        else ""
    )
    if is_solar_shell_beacon(body):
        if detail:
            hover = (
                f"<b>{body.name_zh}</b><br>"
                f"日心 · 历元行星位置<br>"
                f"{body.notes}{shell_note}"
            )
        else:
            hover = (
                f"<b>{body.name_zh}</b>（示意）<br>"
                f"中心紫点 = 我们所在的恒星系<br>"
                f"点击紫点进入行星视图{shell_note}"
            )
        return GalaxyLodDisplay(
            mode="detail" if detail else "beacon",
            marker_size=LOD_DETAIL_MARKER_SIZE if detail else LOD_BEACON_SIZE + 2.0,
            opacity=LOD_DETAIL_OPACITY if detail else LOD_BEACON_OPACITY,
            show_label=detail,
            hover_text=hover,
            sphere_radius_kly=LOD_SPHERE_RADIUS_KLY * 0.55 if detail else 0.0,
        )
    if detail:
        hover = (
            f"<b>{body.name_zh}</b><br>"
            f"本星系群成员 · 距太阳 {dist_ly:,.0f} ly（{body.d_kly:.2f} kly）<br>"
            f"银经 l={body.l_deg:.1f}° 银纬 b={body.b_deg:.1f}°<br>"
            f"{body.notes}{shell_note}"
        )
        return GalaxyLodDisplay(
            mode="detail",
            marker_size=LOD_DETAIL_MARKER_SIZE,
            opacity=LOD_DETAIL_OPACITY,
            show_label=True,
            hover_text=hover,
            sphere_radius_kly=LOD_SPHERE_RADIUS_KLY,
        )
    enter_hint = "点击紫点进入星系示意视图" if solar_shell_radius_kly is not None else "选中并「飞向选中天体」显示详情"
    short = (
        f"<b>{body.name_zh}</b>（远景示意）<br>"
        f"距太阳 {dist_ly:,.0f} ly · {enter_hint}"
        f"{shell_note}"
    )
    return GalaxyLodDisplay(
        mode="beacon",
        marker_size=LOD_BEACON_SIZE,
        opacity=LOD_BEACON_OPACITY,
        show_label=False,
        hover_text=short,
        sphere_radius_kly=0.0,
    )


def _lod_marker_colors(displays: list[GalaxyLodDisplay]) -> list[str]:
    """Plotly scatter3d 的 marker.opacity 只能是标量，用 rgba 区分远近。"""
    return [f"rgba(187, 136, 255, {d.opacity:.3f})" for d in displays]


def sphere_mesh3d_arrays(
    cx: float,
    cy: float,
    cz: float,
    r: float,
    *,
    n: int = LOD_SPHERE_MESH_N,
) -> dict[str, Any]:
    """Plotly Mesh3d 用球面三角网格。"""
    u = np.linspace(0, 2 * math.pi, n)
    v = np.linspace(0, math.pi, n)
    uu, vv = np.meshgrid(u, v)
    x = (cx + r * np.cos(uu) * np.sin(vv)).flatten()
    y = (cy + r * np.sin(uu) * np.sin(vv)).flatten()
    z = (cz + r * np.cos(vv)).flatten()
    ni, nj = n, n
    i, j, k = [], [], []
    for a in range(ni - 1):
        for b in range(nj - 1):
            p0 = a * nj + b
            p1 = p0 + 1
            p2 = p0 + nj
            p3 = p2 + 1
            i.extend([p0, p0])
            j.extend([p1, p2])
            k.extend([p2, p3])
    return {"x": x, "y": y, "z": z, "i": i, "j": j, "k": k}


def galaxy_interior_radius_kly(body: GalaxyBody) -> float:
    """星系内部示意视图的显示半径（与真实 kly 无关）。"""
    name = body.name_zh
    if "M31" in name or "M33" in name or "仙女" in name or "三角" in name:
        return 0.95
    if "矮" in name or "武仙" in name:
        return 0.38
    return 0.58


def galaxy_interior_flatten_z(body: GalaxyBody) -> float:
    """盘星系压扁比例；不规则星系接近球体。"""
    name = body.name_zh
    if "云" in name or "矮" in name:
        return 0.72
    return 0.22


def camera_galaxy_interior(radius_kly: float) -> dict:
    r = max(0.25, float(radius_kly))
    z_eye = max(0.45, r * 2.4)
    return {
        "eye": {"x": r * 0.35, "y": -r * 0.25, "z": z_eye},
        "up": {"x": 0, "y": 1, "z": 0},
        "center": {"x": 0.0, "y": 0.0, "z": 0.0},
    }


def galaxy_interior_axis_ranges(radius_kly: float) -> dict[str, list[float]]:
    r = max(0.25, float(radius_kly)) * 1.15
    z_half = max(0.08, r * 0.35)
    return {
        "x": [-r, r],
        "y": [-r, r],
        "z": [-z_half, z_half],
    }


def add_galaxy_interior_traces(fig: Any, body: GalaxyBody) -> None:
    """进入某邻近星系后的示意场景（中心为星系，边缘标示太阳系方向）。"""
    import plotly.graph_objects as go

    r = galaxy_interior_radius_kly(body)
    flat_z = galaxy_interior_flatten_z(body)
    mesh = sphere_mesh3d_arrays(0.0, 0.0, 0.0, r, n=18)
    mesh["z"] = [z * flat_z for z in mesh["z"]]
    dist_ly = body.d_kly * 1000.0
    fig.add_trace(
        go.Mesh3d(
            **mesh,
            name=GALAXY_INTERIOR_TRACE,
            color=LOD_BEACON_COLOR,
            opacity=0.42,
            flatshading=True,
            hovertext=[
                f"<b>{body.name_zh}</b><br>"
                f"示意视图（非真实尺度）<br>"
                f"距太阳 {dist_ly:,.0f} ly · l={body.l_deg:.1f}° b={body.b_deg:.1f}°"
            ],
            hoverinfo="text",
            showscale=False,
        )
    )
    theta = np.linspace(0, 2 * math.pi, 64)
    ring_r = r * 0.88
    fig.add_trace(
        go.Scatter3d(
            x=(ring_r * np.cos(theta)).tolist(),
            y=(ring_r * np.sin(theta)).tolist(),
            z=[0.0] * len(theta),
            mode="lines",
            name=f"{GALAXY_INTERIOR_TRACE}·银盘",
            line=dict(color="rgba(187,136,255,0.55)", width=3),
            hoverinfo="skip",
        )
    )
    n_stars = 120
    rng = np.random.default_rng(abs(hash(body.id)) % (2**32))
    u = rng.uniform(0, 1, n_stars)
    v = rng.uniform(0, 1, n_stars)
    rad = r * 0.15 + r * 0.7 * np.sqrt(u)
    ang = 2 * math.pi * v
    sx = rad * np.cos(ang)
    sy = rad * np.sin(ang)
    sz = rng.normal(0, r * 0.04 * flat_z, n_stars)
    fig.add_trace(
        go.Scatter3d(
            x=sx.tolist(),
            y=sy.tolist(),
            z=sz.tolist(),
            mode="markers",
            name=f"{GALAXY_INTERIOR_TRACE}·恒星场",
            marker=dict(size=1.8, color="rgba(200,180,255,0.35)", symbol="circle"),
            hoverinfo="skip",
        )
    )
    ux, uy, uz = galaxy_direction_unit(body)
    sun_r = r * 1.12
    fig.add_trace(
        go.Scatter3d(
            x=[-ux * sun_r],
            y=[-uy * sun_r],
            z=[-uz * sun_r * flat_z],
            mode="markers+text",
            name=GALAXY_INTERIOR_SUN_HINT,
            text=["太阳系"],
            textposition="bottom center",
            textfont=dict(size=10, color="#FFE566"),
            marker=dict(size=10, color="#FDB813", symbol="diamond"),
            hovertext=[
                f"太阳系方向（距本星系 {dist_ly:,.0f} ly）<br>"
                "返回天球可切换其他星系"
            ],
            hoverinfo="text",
        )
    )
    fig.add_trace(
        go.Scatter3d(
            x=[0.0],
            y=[0.0],
            z=[0.0],
            mode="markers+text",
            name=body.name_zh,
            text=[body.name_zh],
            textposition="top center",
            textfont=dict(size=13, color="#E8D4FF"),
            marker=dict(size=4, color=LOD_BEACON_COLOR, opacity=0.0),
            hovertext=[body.notes],
            hoverinfo="text",
        )
    )
    fig._tianwen_galaxy_interior_id = body.id  # type: ignore[attr-defined]
    fig._tianwen_galaxy_interior_r_kly = r  # type: ignore[attr-defined]


def add_lod_galaxy_traces(
    fig: Any,
    bodies: list[GalaxyBody],
    *,
    focus_id: str | None = None,
    focus_body: GalaxyBody | None = None,
    observer_xyz: tuple[float, float, float] | None = None,
    solar_shell_radius_kly: float | None = None,
) -> int | None:
    """添加邻近星系 LOD 图层；返回 marker trace 索引。"""
    import plotly.graph_objects as go

    if not bodies:
        return None
    displays = [
        compute_galaxy_lod(
            b,
            focus_id=focus_id,
            focus_body=focus_body,
            observer_xyz=observer_xyz,
            solar_shell_radius_kly=solar_shell_radius_kly,
        )
        for b in bodies
    ]
    positions = _lod_positions(bodies, solar_shell_radius_kly=solar_shell_radius_kly)
    xs = [p[0] for p in positions]
    ys = [p[1] for p in positions]
    zs = [p[2] for p in positions]
    ids = [b.id for b in bodies]
    sizes = [d.marker_size for d in displays]
    colors = _lod_marker_colors(displays)
    texts = [b.name_zh if d.show_label else "" for b, d in zip(bodies, displays)]
    hovers = [d.hover_text for d in displays]
    fig.add_trace(
        go.Scatter3d(
            x=xs,
            y=ys,
            z=zs,
            mode="markers+text",
            name=LOD_GALAXY_TRACE_NAME,
            text=texts,
            textposition="top center",
            textfont=dict(size=11, color="#E8D4FF"),
            customdata=ids,
            hovertext=hovers,
            hoverinfo="text",
            marker=dict(
                size=sizes,
                color=colors,
                symbol="circle",
                opacity=1.0,
                line=dict(width=0.5, color="#553377"),
            ),
        )
    )
    idx = len(fig.data) - 1
    _sync_lod_sphere_meshes(
        fig,
        bodies,
        displays,
        focus_id=focus_id,
        focus_body=focus_body,
        solar_shell_radius_kly=solar_shell_radius_kly,
    )
    fig._tianwen_lod_galaxies = bodies  # type: ignore[attr-defined]
    fig._tianwen_lod_galaxy_trace = idx  # type: ignore[attr-defined]
    fig._tianwen_lod_solar_shell_kly = solar_shell_radius_kly  # type: ignore[attr-defined]
    return idx


def _remove_lod_mesh_traces(fig: Any) -> None:
    import plotly.graph_objects as go

    keep = [
        tr
        for tr in fig.data
        if not (getattr(tr, "name", None) or "").startswith(LOD_GALAXY_MESH_PREFIX)
    ]
    if len(keep) != len(fig.data):
        fig.data = tuple(keep)


def _sync_lod_sphere_meshes(
    fig: Any,
    bodies: list[GalaxyBody],
    displays: list[GalaxyLodDisplay],
    *,
    focus_id: str | None = None,
    focus_body: GalaxyBody | None = None,
    solar_shell_radius_kly: float | None = None,
) -> None:
    import plotly.graph_objects as go

    _remove_lod_mesh_traces(fig)
    fid = focus_body.id if focus_body else focus_id
    positions = _lod_positions(bodies, solar_shell_radius_kly=solar_shell_radius_kly)
    for body, disp, (cx, cy, cz) in zip(bodies, displays, positions):
        if disp.mode != "detail" or body.id != fid:
            continue
        mesh_r = disp.sphere_radius_kly
        if solar_shell_radius_kly is not None:
            mesh_r = min(mesh_r, solar_shell_radius_kly * 0.22)
        mesh = sphere_mesh3d_arrays(cx, cy, cz, mesh_r)
        fig.add_trace(
            go.Mesh3d(
                **mesh,
                name=f"{LOD_GALAXY_MESH_PREFIX}{body.id}",
                color=LOD_BEACON_COLOR,
                opacity=0.35,
                flatshading=True,
                hoverinfo="skip",
                showscale=False,
            )
        )


def apply_lod_galaxy_styles(
    fig: Any,
    *,
    focus_body: GalaxyBody | None = None,
    focus_id: str | None = None,
    observer_xyz: tuple[float, float, float] | None = None,
) -> None:
    """更新 LOD 标记与示意球（切换焦点时不重建整图）。"""
    bodies = getattr(fig, "_tianwen_lod_galaxies", None)
    trace_idx = getattr(fig, "_tianwen_lod_galaxy_trace", None)
    shell_r = getattr(fig, "_tianwen_lod_solar_shell_kly", None)
    if not bodies or trace_idx is None or trace_idx >= len(fig.data):
        return
    displays = [
        compute_galaxy_lod(
            b,
            focus_id=focus_id,
            focus_body=focus_body,
            observer_xyz=observer_xyz,
            solar_shell_radius_kly=shell_r,
        )
        for b in bodies
    ]
    positions = _lod_positions(bodies, solar_shell_radius_kly=shell_r)
    sizes = [d.marker_size for d in displays]
    colors = _lod_marker_colors(displays)
    texts = [b.name_zh if d.show_label else "" for b, d in zip(bodies, displays)]
    hovers = [d.hover_text for d in displays]
    fig.data[trace_idx].x = [p[0] for p in positions]
    fig.data[trace_idx].y = [p[1] for p in positions]
    fig.data[trace_idx].z = [p[2] for p in positions]
    fig.data[trace_idx].marker.size = sizes
    fig.data[trace_idx].marker.color = colors
    fig.data[trace_idx].marker.opacity = 1.0
    fig.data[trace_idx].text = texts
    fig.data[trace_idx].hovertext = hovers
    _sync_lod_sphere_meshes(
        fig,
        bodies,
        displays,
        focus_id=focus_id,
        focus_body=focus_body,
        solar_shell_radius_kly=shell_r,
    )
