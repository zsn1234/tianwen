"""
太阳系 3D 可视化（日心黄道坐标，单位 AU）。
支持：真实比例、土星环、轨道动画。
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Literal

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation
from matplotlib.patches import Patch
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

from .body_constants import (
    DIAMETER_KM,
    INNER_SYSTEM_BODIES,
    ORBIT_REF_ALIASES,
    SATURN_RING_INNER_R,
    SATURN_RING_OUTER_R,
    SATURN_RING_TILT_DEG,
    orbital_period_days,
    radius_au,
    resolve_orbit_ref,
)
from .cosmic import (
    LOCAL_GALAXIES,
    direction_unit,
    format_distance_ly,
    position_ly,
)
from .nearby_stars_data import nearby_stars_for_display
from . import milky_way
from .catalog import all_bodies, get_body
from .view_sets import body_ids_for_view, should_animate_body

if TYPE_CHECKING:
    from .model import BodyPosition, SolarSystemModel

ScaleMode = Literal["symbolic", "true_ratio", "true_au"]
ViewMode = Literal["full", "inner", "belt", "giants", "outer", "kuiper", "stellar", "galaxy"]

def _color(name: str) -> str:
    try:
        return get_body(name).color
    except KeyError:
        return "#CCCCCC"


def _orbit_radius_au(name: str) -> float | None:
    try:
        return get_body(name).semi_major_au
    except KeyError:
        return None


_ANIM_BODIES: list[str] = [r.id for r in all_bodies()]


def _setup_chinese_font() -> None:
    plt.rcParams["font.sans-serif"] = [
        "Microsoft YaHei",
        "SimHei",
        "Noto Sans CJK SC",
        "Arial Unicode MS",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False


def _valid_bodies(positions: list[BodyPosition]) -> list[BodyPosition]:
    return [p for p in positions if p.distance_au == p.distance_au]


def _filter_view(bodies: list[BodyPosition], view: ViewMode) -> list[BodyPosition]:
    allowed = body_ids_for_view(view)
    if allowed is None:
        return bodies
    return [p for p in bodies if p.name in allowed]


def _axis_limit(bodies: list[BodyPosition], view: ViewMode) -> float:
    if view == "inner":
        return 1.65
    if view == "belt":
        return 4.35
    if view == "giants":
        return 32.0
    if view == "outer":
        max_r = max((p.distance_au for p in bodies), default=45.0)
        return max(max_r * 1.08, 5.0)
    if view == "kuiper":
        max_r = max((p.distance_au for p in bodies if p.name != "sedna"), default=70.0)
        return min(max(max_r * 1.12, 45.0), 120.0)
    if view == "stellar":
        return 12.0
    if view == "galaxy":
        return milky_way.galaxy_plot_limit_kly()
    max_r = max((p.distance_au for p in bodies), default=1.0)
    return max(max_r * 1.08, 1.2)


def _draw_cosmic_schematic(ax: Axes3D, limit_au: float) -> None:
    """
    在太阳系轨道外侧按真实方向示意邻近恒星与本星系群星系。
    径向位置为显示用缩放，图例标注真实距离。
    """
    theta = np.linspace(0, 2 * math.pi, 64)
    shell = limit_au * 0.88
    ax.plot(
        shell * np.cos(theta), shell * np.sin(theta), np.zeros_like(theta),
        color="#334466", alpha=0.25, linewidth=0.6, linestyle="--",
    )

    for i, star in enumerate(nearby_stars_for_display()):
        ux, uy, uz = direction_unit(star.ra_deg, star.dec_deg)
        r = limit_au * (0.72 + 0.16 * ((i * 3) % 7) / 7)
        ax.scatter(
            ux * r, uy * r, uz * r,
            c="#E8F0FF", s=22, alpha=0.85, depthshade=True,
            label=f"[恒星] {star.name_zh} ({format_distance_ly(star.distance_ly)})",
        )

    for i, gal in enumerate(LOCAL_GALAXIES):
        if gal.distance_ly <= 0:
            continue
        ux, uy, uz = direction_unit(gal.ra_deg, gal.dec_deg)
        r = limit_au * (0.94 + 0.04 * (i % 3))
        ax.scatter(
            ux * r, uy * r, uz * r,
            c="#C9A0FF", s=55, alpha=0.9, marker="*",
            label=f"[星系] {gal.name_zh} ({format_distance_ly(gal.distance_ly)})",
        )


def _show_stellar_neighborhood(
    model: SolarSystemModel,
    *,
    show: bool = True,
    save_path: str | Path | None = None,
    title: str | None = None,
) -> plt.Figure:
    """邻近恒星 + 星系方向，真光年坐标（太阳在原点）。"""
    _setup_chinese_font()
    limit = 12.0
    fig = plt.figure(figsize=(11, 9), facecolor="#0a0a12")
    ax = fig.add_subplot(111, projection="3d", facecolor="#0a0a12")
    _style_axes(ax, limit, z_aspect=1.0)
    ax.set_xlabel("X (ly)", color="#aaaaaa", labelpad=8)
    ax.set_ylabel("Y (ly)", color="#aaaaaa", labelpad=8)
    ax.set_zlabel("Z (ly)", color="#aaaaaa", labelpad=8)

    ax.scatter([0], [0], [0], c="#FDB813", s=120, label="太阳", edgecolors="#FFE566")

    for star in nearby_stars_for_display():
        x, y, z = position_ly(star.ra_deg, star.dec_deg, star.distance_ly)
        ax.scatter(
            x, y, z, c="#E8F0FF", s=30, alpha=0.9,
            label=f"{star.name_zh} ({format_distance_ly(star.distance_ly)})",
        )

    for gal in LOCAL_GALAXIES:
        if gal.distance_ly <= 0:
            continue
        ux, uy, uz = direction_unit(gal.ra_deg, gal.dec_deg)
        r = limit * 0.92
        ax.scatter(
            ux * r, uy * r, uz * r,
            c="#C9A0FF", s=70, marker="*",
            label=f"{gal.name_zh} ({format_distance_ly(gal.distance_ly)})",
        )

    if title is None:
        title = f"邻近宇宙 · {model.when.strftime('%Y-%m-%d %H:%M UTC')}\n恒星为真实距离(ly)，远星系标在 12ly 壳层示意方向"
    fig.suptitle(title, color="#eeeeee", fontsize=12, y=0.98)
    ax.legend(
        loc="upper left", bbox_to_anchor=(1.02, 1), fontsize=8,
        framealpha=0.85, facecolor="#1a1a24", edgecolor="#444455", labelcolor="#dddddd",
    )
    fig.text(0.5, 0.02, "拖动旋转 · 滚轮缩放 · 本星系群", ha="center", color="#888899", fontsize=9)
    plt.tight_layout(rect=[0, 0.04, 0.88, 0.94])
    if show:
        _attach_scroll_zoom(fig, ax, limit, z_aspect=1.0)
    if save_path:
        fig.savefig(Path(save_path), dpi=150, facecolor=fig.get_facecolor(), bbox_inches="tight")
    if show:
        plt.show()
    elif save_path:
        plt.close(fig)
    return fig


def _draw_galaxy_disk(ax: Axes3D, limit: float) -> None:
    """银盘边界与银心方向示意。"""
    theta = np.linspace(0, 2 * math.pi, 128)
    r = milky_way.DISK_RADIUS_KLY
    ax.plot(r * np.cos(theta), r * np.sin(theta), np.zeros_like(theta), color="#4455AA", alpha=0.35, lw=1.2)
    ax.plot(
        (r + 5) * np.cos(theta), (r + 5) * np.sin(theta), np.zeros_like(theta),
        color="#334466", alpha=0.2, lw=0.8, linestyle="--",
    )
    gc_x, gc_y, gc_z = milky_way.galactic_to_helio_kly(0, 0, milky_way.GC_DISTANCE_KLY)
    ax.plot([0, gc_x], [0, gc_y], [0, gc_z], color="#FFDD44", alpha=0.5, lw=1.0, linestyle=":")


def _show_milky_way(
    model: SolarSystemModel,
    *,
    show: bool = True,
    save_path: str | Path | None = None,
    title: str | None = None,
    disk_stars: int = 12000,
    halo_stars: int = 2500,
) -> plt.Figure:
    """银河系全景：盘恒星场 + 银晕 + 旋臂 + 地标。"""
    _setup_chinese_font()
    limit = milky_way.galaxy_plot_limit_kly()
    fig = plt.figure(figsize=(12, 10), facecolor="#050510")
    ax = fig.add_subplot(111, projection="3d", facecolor="#050510")
    _style_axes(ax, limit, z_aspect=0.25)
    ax.set_xlabel("X (kly)", color="#aaaaaa", labelpad=8)
    ax.set_ylabel("Y (kly)", color="#aaaaaa", labelpad=8)
    ax.set_zlabel("Z (kly)", color="#aaaaaa", labelpad=8)

    _draw_galaxy_disk(ax, limit)

    disk = milky_way.generate_disk_star_field(disk_stars)
    ax.scatter(
        disk[:, 0], disk[:, 1], disk[:, 2],
        c="#AABBDD", s=0.4, alpha=0.12, depthshade=False, label=f"银盘恒星场 (~{disk_stars})",
    )
    halo = milky_way.generate_halo_star_field(halo_stars)
    ax.scatter(
        halo[:, 0], halo[:, 1], halo[:, 2],
        c="#8866AA", s=0.3, alpha=0.08, depthshade=False, label=f"银晕恒星 (~{halo_stars})",
    )

    for arm_name, xyz in milky_way.spiral_arm_polylines():
        ax.plot(xyz[:, 0], xyz[:, 1], xyz[:, 2], color="#3388CC", alpha=0.55, lw=1.5, label=arm_name)

    labeled_cats: set[str] = set()
    for obj in milky_way.all_landmarks():
        style = milky_way._CATEGORY_STYLE[obj.category]
        x, y, z = obj.xyz_kly
        lbl = None
        if obj.category not in labeled_cats:
            cat_names = {
                "center": "银心", "structure": "结构/伴星系", "arm": "旋臂示踪",
                "nebula": "星云/HII", "open_cluster": "疏散星团", "globular": "球状星团",
                "bright_star": "银道亮星", "association": "星协",
            }
            lbl = cat_names.get(obj.category, obj.category)
            labeled_cats.add(obj.category)
        ax.scatter(
            [x], [y], [z], c=style["c"], s=style["s"], marker=style["marker"],
            alpha=style["alpha"], depthshade=True, label=lbl,
        )

    ax.scatter([0], [0], [0], c="#FDB813", s=100, edgecolors="#FFE566", label="太阳", zorder=20)
    gc_x, gc_y, gc_z = milky_way.galactic_to_helio_kly(0, 0, milky_way.GC_DISTANCE_KLY)
    ax.scatter([gc_x], [gc_y], [gc_z], c="#FFEE66", s=150, marker="*", label="银心", zorder=21)

    # 重要地标文字（仅命名地标，避免 200+ 文字）
    for obj in milky_way.LANDMARKS:
        if obj.category in ("arm", "bright_star") and "示踪" not in obj.name_zh and obj.d_kly < 0.01:
            continue
        if obj.category == "arm" and "示踪" in obj.name_zh:
            continue
        if obj.d_kly <= 0:
            continue
        x, y, z = obj.xyz_kly
        if obj.name_zh in ("银心 Sgr A*", "猎户座大星云 M42", "人马座 ω 星团", "武仙座 M13", "大麦哲伦云"):
            ax.text(x, y, z, f" {obj.name_zh}", color="#CCCCCC", fontsize=7, alpha=0.9)

    if title is None:
        title = (
            f"银河系 · {model.when.strftime('%Y-%m-%d %H:%M UTC')}\n"
            f"半径约 {milky_way.DISK_RADIUS_KLY:.0f} kly · "
            f"{disk_stars + halo_stars + len(milky_way.all_landmarks())} 个天体/示踪点"
        )
    fig.suptitle(title, color="#eeeeee", fontsize=12, y=0.98)
    ax.legend(
        loc="upper left", bbox_to_anchor=(1.02, 1), fontsize=7,
        framealpha=0.85, facecolor="#1a1a24", edgecolor="#444455", labelcolor="#dddddd",
    )
    fig.text(
        0.5, 0.02,
        "拖动旋转 · 滚轮缩放 · 蓝线=旋臂示意 · 白点=盘星场 · 紫点=银晕",
        ha="center", color="#888899", fontsize=9,
    )
    plt.tight_layout(rect=[0, 0.04, 0.88, 0.94])
    if show:
        _attach_scroll_zoom(fig, ax, limit, z_aspect=0.25)
    if save_path:
        fig.savefig(Path(save_path), dpi=150, facecolor=fig.get_facecolor(), bbox_inches="tight")
    if show:
        plt.show()
    elif save_path:
        plt.close(fig)
    return fig


def _marker_size(name: str, scale: ScaleMode, *, limit: float, fig: plt.Figure) -> float:
    if scale == "symbolic":
        try:
            d = get_body(name).diameter_km
        except KeyError:
            d = 3000
        if name == "sun":
            return 280
        ref = 139_820
        return max(6.0, 120.0 * (d / ref) ** 2)
    if scale == "true_ratio":
        d = DIAMETER_KM.get(name, 1000)
        ref = DIAMETER_KM["jupiter barycenter"]
        return max(8.0, 120.0 * (d / ref) ** 2)
    r = radius_au(name)
    fig_w = fig.get_figwidth() * fig.dpi
    pts_per_au = fig_w / (2 * limit)
    d_pt = max(2.0 * r * pts_per_au, 3.0)
    return d_pt ** 2


def _marker_pt(name: str, scale: ScaleMode, *, for_animation: bool = False) -> float:
    """plot() 的 markersize（点），动画模式下保证可见。"""
    if for_animation or scale in ("symbolic", "true_ratio"):
        if scale == "symbolic":
            table = {
                "sun": 16, "mercury": 5, "venus": 7, "earth": 7, "moon": 4,
                "mars barycenter": 6, "jupiter barycenter": 14, "saturn barycenter": 12,
                "uranus barycenter": 9, "neptune barycenter": 9,
            }
            return table.get(name, 6)
        d = DIAMETER_KM.get(name, 1000)
        ref = DIAMETER_KM["jupiter barycenter"]
        return max(5.0, 20.0 * (d / ref) ** 0.5)
    # 静态 true_au 球体另绘；动画里仍用可见标记
    d = DIAMETER_KM.get(name, 1000)
    ref = DIAMETER_KM["jupiter barycenter"]
    return max(6.0, 18.0 * (d / ref) ** 0.5)


def _anim_display_scale(scale: ScaleMode) -> ScaleMode:
    """动画中 true_au 改用 true_ratio 标记，否则行星肉眼不可见。"""
    return "true_ratio" if scale == "true_au" else scale


def _create_body_point(
    ax: Axes3D,
    name: str,
    x: float,
    y: float,
    z: float,
    *,
    scale: ScaleMode,
    label: str = "",
    for_animation: bool = False,
):
    """用 plot 标记绘制天体（set_data_3d 更新可靠）。"""
    ms = _marker_pt(name, scale, for_animation=for_animation)
    color = _color(name)
    (pt,) = ax.plot(
        [x], [y], [z],
        linestyle="None",
        marker="o",
        markersize=ms,
        color=color,
        markeredgecolor="white" if name != "sun" else "#FFE566",
        markeredgewidth=0.5 if name != "sun" else 0.8,
        label=label or None,
        zorder=10 if name == "sun" else 6,
    )
    return pt


def _set_point3d(artist, x: float, y: float, z: float) -> None:
    artist.set_data_3d([x], [y], [z])


def _all_ids_for_view(view: ViewMode) -> list[str]:
    allowed = body_ids_for_view(view)
    if allowed is None:
        return list(_ANIM_BODIES)
    return [n for n in _ANIM_BODIES if n in allowed]


def _bodies_for_view(view: ViewMode) -> list[str]:
    if view in ("stellar", "galaxy"):
        return ["sun"]
    return [n for n in _all_ids_for_view(view) if should_animate_body(n, view)]


def _draw_trails_from_traj(
    ax: Axes3D,
    traj: dict[str, np.ndarray],
    view: ViewMode,
    *,
    alpha: float = 0.4,
) -> None:
    """从预计算轨迹绘制完整轨道线。"""
    for n in _bodies_for_view(view):
        if n == "sun":
            continue
        pts = traj.get(n)
        if pts is None:
            continue
        ok = ~np.isnan(pts[:, 0])
        if not np.any(ok):
            continue
        ax.plot(
            pts[ok, 0], pts[ok, 1], pts[ok, 2],
            color=_color(n),
            alpha=alpha,
            linewidth=1.2,
        )


def _sphere_mesh(
    cx: float, cy: float, cz: float, r: float, *, n: int = 18,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    u = np.linspace(0, 2 * math.pi, n)
    v = np.linspace(0, math.pi, n)
    uu, vv = np.meshgrid(u, v)
    x = cx + r * np.cos(uu) * np.sin(vv)
    y = cy + r * np.sin(uu) * np.sin(vv)
    z = cz + r * np.cos(vv)
    return x, y, z


def _draw_sphere_at(ax: Axes3D, name: str, x: float, y: float, z: float, *, n: int = 16):
    r = radius_au(name)
    if r <= 0:
        return None
    color = _color(name)
    xm, ym, zm = _sphere_mesh(x, y, z, r, n=n)
    return ax.plot_surface(
        xm, ym, zm, color=color, shade=True, alpha=0.95, linewidth=0, antialiased=True,
    )


def _draw_body(
    ax: Axes3D,
    p: BodyPosition,
    *,
    scale: ScaleMode,
    limit: float,
    fig: plt.Figure,
    saturn_rings: bool,
) -> list:
    """绘制天体，返回可更新的 artist 列表。"""
    artists: list = []
    color = _color(p.name)

    if scale == "true_au":
        surf = _draw_sphere_at(ax, p.name, p.x_au, p.y_au, p.z_au)
        if surf:
            artists.append(surf)
    else:
        size = _marker_size(p.name, scale, limit=limit, fig=fig)
        sc = ax.scatter(
            [p.x_au], [p.y_au], [p.z_au],
            c=color, s=size,
            edgecolors="white" if p.name != "sun" else "#FFE566",
            linewidths=0.4 if p.name != "sun" else 0.8,
            depthshade=True, label=p.name_zh,
        )
        artists.append(sc)

    if p.name == "saturn" and saturn_rings:
        artists.extend(_draw_saturn_rings(ax, p.x_au, p.y_au, p.z_au))

    if p.name != "sun":
        line, = ax.plot(
            [0, p.x_au], [0, p.y_au], [0, p.z_au],
            color=color, alpha=0.25, linewidth=0.6,
        )
        artists.append(line)
    return artists


def _ring_xyz(
    cx: float, cy: float, cz: float, r_ring: float, *, n: int = 96,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    theta = np.linspace(0, 2 * math.pi, n)
    lx = r_ring * np.cos(theta)
    ly = r_ring * np.sin(theta)
    lz = np.zeros_like(theta)
    tilt = math.radians(SATURN_RING_TILT_DEG)
    cos_t, sin_t = math.cos(tilt), math.sin(tilt)
    ly2 = ly * cos_t - lz * sin_t
    lz2 = ly * sin_t + lz * cos_t
    return cx + lx, cy + ly2, cz + lz2


def _draw_saturn_rings(
    ax: Axes3D, cx: float, cy: float, cz: float,
) -> list:
    rs = radius_au("saturn")
    radii = [rs * SATURN_RING_INNER_R, rs * (SATURN_RING_INNER_R + SATURN_RING_OUTER_R) / 2, rs * SATURN_RING_OUTER_R]
    lines = []
    for r_ring in radii:
        x, y, z = _ring_xyz(cx, cy, cz, r_ring)
        ln, = ax.plot(x, y, z, color="#D4C4A0", alpha=0.65, linewidth=1.0)
        lines.append(ln)
    return lines


def _draw_orbit_rings(ax: Axes3D, bodies: list[BodyPosition], *, alpha: float = 0.12) -> None:
    theta = np.linspace(0, 2 * math.pi, 128)
    seen: set[str] = set()
    for p in bodies:
        if p.name in ("sun", "moon"):
            continue
        a = _orbit_radius_au(p.name)
        if a is None or p.name in seen or p.body_type in ("moon", "asteroid", "comet"):
            continue
        seen.add(p.name)
        ax.plot(
            a * np.cos(theta), a * np.sin(theta), np.zeros_like(theta),
            color=_color(p.name), alpha=alpha, linewidth=0.8,
        )


def _event_figure(event) -> plt.Figure | None:
    """兼容 matplotlib 3.x：部分事件无 .figure，需经 canvas 获取。"""
    direct = getattr(event, "figure", None)
    if direct is not None:
        return direct
    canvas = getattr(event, "canvas", None)
    if canvas is not None:
        return getattr(canvas, "figure", None)
    return None


def _attach_scroll_zoom(
    fig: plt.Figure, ax: Axes3D, initial_limit: float, *, z_aspect: float = 0.35,
) -> None:
    state = {"factor": 1.0}

    def on_scroll(event) -> None:
        # 仅处理滚轮（过滤误传入的 motion 等 MouseEvent）
        step = getattr(event, "step", 0) or 0
        if step == 0:
            return
        evt_fig = _event_figure(event)
        if evt_fig is not fig:
            return
        if event.inaxes is not None and event.inaxes is not ax:
            return
        if step > 0:
            state["factor"] /= 1.12
        else:
            state["factor"] *= 1.12
        state["factor"] = max(0.02, min(10.0, state["factor"]))
        lim = initial_limit * state["factor"]
        zlim = lim * z_aspect
        ax.set_xlim(-lim, lim)
        ax.set_ylim(-lim, lim)
        ax.set_zlim(-zlim, zlim)
        fig.canvas.draw_idle()

    ax._scroll_zoom_cid = fig.canvas.mpl_connect("scroll_event", on_scroll)


def _style_axes(ax: Axes3D, limit: float, z_aspect: float) -> None:
    ax.set_xlim(-limit, limit)
    ax.set_ylim(-limit, limit)
    ax.set_zlim(-limit * z_aspect, limit * z_aspect)
    try:
        ax.set_box_aspect((1, 1, z_aspect))
    except Exception:
        pass
    ax.set_xlabel("X (AU)", color="#aaaaaa", labelpad=8)
    ax.set_ylabel("Y (AU)", color="#aaaaaa", labelpad=8)
    ax.set_zlabel("Z (AU)", color="#aaaaaa", labelpad=8)
    ax.tick_params(colors="#666666")
    ax.xaxis.pane.fill = False
    ax.yaxis.pane.fill = False
    ax.zaxis.pane.fill = False
    ax.grid(True, color="#333344", alpha=0.4)


def _body_label_zh(name: str) -> str:
    try:
        return get_body(name).name_zh
    except KeyError:
        return name


# 动画「一圈」参考：仅八大行星，避免塞德娜/阋神星等拖垮预计算
_ORBIT_CLOCK_BODIES = frozenset({
    "mercury", "venus", "earth", "mars",
    "jupiter", "saturn", "uranus", "neptune",
})


def _slowest_in_view(view: ViewMode) -> tuple[str, float]:
    """当前视图中公转周期最长的天体（不含太阳）。"""
    if view in ("full", "outer", "giants"):
        candidates = list(_ORBIT_CLOCK_BODIES)
    elif view == "inner":
        candidates = [n for n in INNER_SYSTEM_BODIES if n not in ("sun", "moon", "phobos", "deimos")]
    elif view == "belt":
        from .view_sets import belt_body_ids
        candidates = [
            n for n in belt_body_ids()
            if n not in ("sun", "moon", "phobos", "deimos", "mercury", "venus", "earth", "mars")
        ]
    elif view == "kuiper":
        from .view_sets import KUIPER_DWARF_IDS
        candidates = [n for n in KUIPER_DWARF_IDS if n not in ("sedna", "makemake_moon")]
    else:
        candidates = [b for b in _bodies_for_view(view) if b != "sun"]
    if not candidates:
        return "earth", orbital_period_days("earth")
    slowest = max(candidates, key=orbital_period_days)
    return slowest, orbital_period_days(slowest)


def _resolve_simulation_days(
    days: float | None,
    *,
    view: ViewMode,
    orbit_ref: str | None,
    orbits: float,
) -> tuple[float, str]:
    """
    决定模拟时长。默认以当前视图中公转最慢的天体跑完 orbits 圈为准。
    返回 (天数, 说明文字)。
    """
    if days is not None and days > 0:
        return days, f"用户指定 {days:.0f} 天"

    if orbit_ref:
        name = resolve_orbit_ref(orbit_ref)
        period = orbital_period_days(name) * orbits
        label = _body_label_zh(name)
        return period, f"以{label}为参考公转 {orbits:g} 周（{period:.0f} 天）"

    slowest, period_one = _slowest_in_view(view)
    total = period_one * orbits
    label = _body_label_zh(slowest)
    return total, f"以最慢天体「{label}」公转 {orbits:g} 周为准（{total:.0f} 天）"


def _precompute_trajectories(
    model: SolarSystemModel,
    *,
    frames: int,
    days: float,
    anim_names: list[str] | None = None,
    view: str = "full",
    use_cache: bool = True,
) -> tuple[list[datetime], dict[str, np.ndarray]]:
    from .model_cache import get_model
    from .trajectory_cache import load_trajectory, save_trajectory, trajectory_cache_key

    prefer = model.engine == "de421"
    start = model.when
    names = anim_names if anim_names is not None else list(_ANIM_BODIES)

    cache_key: str | None = None
    if use_cache:
        cache_key = trajectory_cache_key(model, view=view, frames=frames, days=days, anim_names=names)
        cached = load_trajectory(cache_key)
        if cached is not None:
            print(f"轨迹缓存命中: {cache_key}.npz")
            return cached

    times: list[datetime] = []
    traj = {n: np.full((frames, 3), np.nan) for n in names}

    for i in range(frames):
        frac = i / max(frames - 1, 1)
        t = start + timedelta(days=days * frac)
        times.append(t)
        sub = get_model(
            t,
            frame=model.frame,
            origin_id=model.origin_id,
            prefer_high_precision=prefer,
        )
        for p in sub.get_positions():
            if p.name not in traj or p.distance_au != p.distance_au:
                continue
            traj[p.name][i] = (p.x_au, p.y_au, p.z_au)

    if use_cache and cache_key:
        path = save_trajectory(cache_key, times, traj)
        print(f"轨迹已缓存: {path.name}")

    return times, traj


def _scale_note(scale: ScaleMode, view: ViewMode) -> str:
    if scale == "true_au":
        return "天体半径按真实 AU 比例（日心黄道）"
    if scale == "true_ratio":
        return "天体大小按真实直径比例（非真实 AU 半径）"
    if view == "inner":
        return "内行星视图 · 符号大小"
    if view == "belt":
        return "小行星带视图 (约 1.8–4.2 AU)"
    if view == "giants":
        return "四巨行星及其卫星"
    if view == "outer":
        return "外太阳系（巨行星 + 柯伊伯带）"
    if view == "kuiper":
        return "柯伊伯带 / 离散盘（塞德娜静态示意）"
    return "符号大小（非真实比例）"


def _draw_trails(
    ax: Axes3D,
    model: SolarSystemModel,
    *,
    days: int = 365,
    step_days: int = 5,
    view: ViewMode = "full",
) -> None:
    from .model_cache import get_model

    start = model.when
    prefer = model.engine == "de421"
    names_seen: set[str] = set()
    for p in _filter_view(_valid_bodies(model.get_positions()), view):
        if p.name in ("sun", "moon") or p.name in names_seen:
            continue
        names_seen.add(p.name)
        xs, ys, zs = [], [], []
        for d in range(0, days + 1, step_days):
            t = start + timedelta(days=d)
            sub = get_model(
                t, frame=model.frame, origin_id=model.origin_id, prefer_high_precision=prefer,
            )
            for bp in sub.get_positions():
                if bp.name == p.name and bp.distance_au == bp.distance_au:
                    xs.append(bp.x_au)
                    ys.append(bp.y_au)
                    zs.append(bp.z_au)
                    break
        if xs:
            ax.plot(xs, ys, zs, color=_color(p.name), alpha=0.35, linewidth=1.0)


def show_solar_system(
    model: SolarSystemModel,
    *,
    animate: bool = False,
    days: float | None = None,
    orbit_ref: str | None = None,
    orbits: float = 1.0,
    frames: int = 360,
    fps: int = 24,
    repeat: bool = True,
    show_orbits: bool = True,
    show_trails: bool = True,
    trail_days: int | None = None,
    scale: ScaleMode = "true_ratio",
    view: ViewMode = "full",
    show_cosmic: bool = True,
    saturn_rings: bool = True,
    title: str | None = None,
    save_path: str | Path | None = None,
    save_animation: str | Path | None = None,
    show: bool = True,
    use_trajectory_cache: bool = True,
) -> tuple[plt.Figure, FuncAnimation | None]:
    """一体视图：彩色轨道轨迹 + 可见行星标记 + 沿轨道动画 + 周边恒星/星系。"""
    if view == "stellar":
        fig = _show_stellar_neighborhood(model, show=show, save_path=save_path, title=title)
        return fig, None
    if view == "galaxy":
        fig = _show_milky_way(model, show=show, save_path=save_path, title=title)
        return fig, None

    _setup_chinese_font()
    bodies = _filter_view(_valid_bodies(model.get_positions()), view)
    limit = _axis_limit(bodies, view)
    z_aspect = 0.35 if view == "full" else 0.55
    name_zh = {p.name: p.name_zh for p in model.get_positions()}

    sim_days, span_note = _resolve_simulation_days(
        days, view=view, orbit_ref=orbit_ref, orbits=orbits,
    )
    if trail_days is None:
        trail_days = int(round(sim_days))

    times: list[datetime] | None = None
    traj: dict[str, np.ndarray] | None = None
    if animate or show_trails:
        n_frames = frames if animate else max(trail_days, 1)
        span = sim_days if animate else float(trail_days)
        anim_names = _bodies_for_view(view)
        print(f"预计算轨迹: {len(anim_names)} 天体 × {n_frames} 帧 / {span:.0f} 天（{span_note}）")
        times, traj = _precompute_trajectories(
            model, frames=n_frames, days=span, anim_names=anim_names,
            view=view, use_cache=use_trajectory_cache,
        )

    fig = plt.figure(figsize=(11, 9), facecolor="#0a0a12")
    ax = fig.add_subplot(111, projection="3d", facecolor="#0a0a12")
    _style_axes(ax, limit, z_aspect)

    if show_orbits:
        _draw_orbit_rings(ax, bodies)
    if show_cosmic and view in ("full", "outer") and getattr(model, "frame", "heliocentric") == "heliocentric":
        _draw_cosmic_schematic(ax, limit)
    if show_trails and traj is not None:
        _draw_trails_from_traj(ax, traj, view)
    elif show_trails:
        _draw_trails(ax, model, days=trail_days, view=view)

    anim_scale = _anim_display_scale(scale) if animate else scale
    points: dict[str, object] = {}
    lines_radial: dict[str, object] = {}
    saturn_ring_lines: list = []

    if animate and traj is not None and times is not None:
        anim_set = set(_bodies_for_view(view))
        for n in anim_set:
            row0 = traj[n][0]
            if row0[0] != row0[0]:
                continue
            points[n] = _create_body_point(
                ax, n, row0[0], row0[1], row0[2],
                scale=anim_scale, label=name_zh.get(n, n), for_animation=True,
            )
            if n != "sun":
                color = _color(n)
                ln, = ax.plot(
                    [0, row0[0]], [0, row0[1]], [0, row0[2]],
                    color=color, alpha=0.25, linewidth=0.6,
                )
                lines_radial[n] = ln
            if n == "saturn" and saturn_rings:
                saturn_ring_lines = _draw_saturn_rings(ax, row0[0], row0[1], row0[2])
        for p in bodies:
            if p.name in points:
                continue
            points[p.name] = _create_body_point(
                ax, p.name, p.x_au, p.y_au, p.z_au,
                scale=anim_scale, label=p.name_zh, for_animation=True,
            )
            if p.name != "sun":
                color = _color(p.name)
                ln, = ax.plot(
                    [0, p.x_au], [0, p.y_au], [0, p.z_au],
                    color=color, alpha=0.2, linewidth=0.5, linestyle=":",
                )
                lines_radial[p.name] = ln
    else:
        for p in bodies:
            if scale == "true_au":
                _draw_body(
                    ax, p, scale=scale, limit=limit, fig=fig, saturn_rings=saturn_rings,
                )
            else:
                points[p.name] = _create_body_point(
                    ax, p.name, p.x_au, p.y_au, p.z_au,
                    scale=scale, label=p.name_zh,
                )
                if p.name == "saturn" and saturn_rings:
                    saturn_ring_lines = _draw_saturn_rings(ax, p.x_au, p.y_au, p.z_au)
                if p.name != "sun":
                    color = _color(p.name)
                    ln, = ax.plot(
                        [0, p.x_au], [0, p.y_au], [0, p.z_au],
                        color=color, alpha=0.25, linewidth=0.6,
                    )
                    lines_radial[p.name] = ln

    note_scale = anim_scale if animate else scale
    mode_txt = "轨道动画 + 轨迹" if animate else "静态"
    if animate and scale == "true_au":
        mode_txt += "（标记为直径比例以便看见行星）"
    if animate:
        mode_txt += f" · {span_note}"
        mode_txt += " · 循环播放" if repeat else " · 播完停止"
    if show_cosmic:
        mode_txt += " · 含邻近恒星/星系"

    frame_note = "地心" if getattr(model, "frame", "heliocentric") == "geocentric" else "日心"
    if title is None:
        title = (
            f"太阳系 3D ({frame_note}) · {model.when.strftime('%Y-%m-%d %H:%M UTC')}\n"
            f"引擎: {model.engine} · {mode_txt} · {_scale_note(note_scale, view)}"
        )
    title_artist = fig.suptitle(title, color="#eeeeee", fontsize=12, y=0.98)

    if scale == "true_au" and not animate:
        handles = [Patch(facecolor=_color(p.name), label=p.name_zh) for p in bodies]
        ax.legend(
            handles=handles, loc="upper left", bbox_to_anchor=(1.02, 1), fontsize=9,
            framealpha=0.85, facecolor="#1a1a24", edgecolor="#444455", labelcolor="#dddddd",
        )
    else:
        ax.legend(
            loc="upper left", bbox_to_anchor=(1.02, 1), fontsize=9,
            framealpha=0.85, facecolor="#1a1a24", edgecolor="#444455", labelcolor="#dddddd",
        )

    foot = "拖动旋转 · 滚轮缩放"
    if animate:
        foot += " · 行星沿轨迹运动" + (" · 循环" if repeat else "")
    if show_cosmic and view in ("full", "outer"):
        foot += " · 恒星/星系见外圈与图例(方向示意)"
    fig.text(0.5, 0.02, foot, ha="center", color="#888899", fontsize=9)
    plt.tight_layout(rect=[0, 0.04, 0.88, 0.94])

    if show:
        _attach_scroll_zoom(fig, ax, limit, z_aspect=z_aspect)

    anim: FuncAnimation | None = None
    if animate and traj is not None and times is not None:

        def update(frame: int) -> None:
            t = times[frame]
            title_artist.set_text(
                f"太阳系 3D · {t.strftime('%Y-%m-%d %H:%M UTC')}\n"
                f"第 {frame + 1}/{frames} 帧 · {model.engine}"
            )
            for n, pt in points.items():
                if n in traj:
                    x, y, z = traj[n][frame]
                else:
                    continue
                if x != x:
                    continue
                _set_point3d(pt, x, y, z)
            for n, ln in lines_radial.items():
                if n not in traj:
                    continue
                x, y, z = traj[n][frame]
                if x != x:
                    continue
                ln.set_data_3d([0, x], [0, y], [0, z])
            if saturn_ring_lines and "saturn" in traj:
                sx, sy, sz = traj["saturn"][frame]
                if sx == sx:
                    rs = radius_au("saturn")
                    for ln, mult in zip(
                        saturn_ring_lines,
                        [SATURN_RING_INNER_R, (SATURN_RING_INNER_R + SATURN_RING_OUTER_R) / 2, SATURN_RING_OUTER_R],
                    ):
                        rx, ry, rz = _ring_xyz(sx, sy, sz, rs * mult)
                        ln.set_data_3d(rx, ry, rz)

        anim = FuncAnimation(
            fig, update, frames=frames, interval=1000 / fps, blit=False, repeat=repeat,
        )

    if save_animation and anim is not None:
        path = Path(save_animation)
        path.parent.mkdir(parents=True, exist_ok=True)
        print(f"导出动画: {path} ...")
        if path.suffix.lower() == ".gif":
            anim.save(str(path), writer="pillow", fps=fps, dpi=100)
        else:
            anim.save(str(path), writer="ffmpeg", fps=fps, dpi=100)
        print("完成")

    if save_path:
        fig.savefig(Path(save_path), dpi=150, facecolor=fig.get_facecolor(), bbox_inches="tight")

    if show:
        plt.show()
    elif save_path or save_animation:
        plt.close(fig)

    return fig, anim


def plot_solar_system(model: SolarSystemModel, **kwargs) -> plt.Figure:
    """仅静态图（兼容旧接口）。"""
    fig, _ = show_solar_system(model, animate=False, **kwargs)
    return fig


def animate_solar_system(
    model: SolarSystemModel,
    *,
    save_path: str | Path | None = None,
    **kwargs,
) -> tuple[plt.Figure, FuncAnimation | None]:
    """仅动画（兼容旧接口）。"""
    return show_solar_system(
        model, animate=True, show_trails=True, save_animation=save_path, **kwargs
    )
