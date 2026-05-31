"""月相：由地心几何近似计算。"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .model import SolarSystemModel



def _moon_sun_geocentric(model: SolarSystemModel) -> tuple[tuple[float, float, float], tuple[float, float, float]] | None:
    """地心坐标下的月球、太阳位置（AU）。"""
    moon_p = sun_p = None
    for p in model.get_positions():
        if p.name == "moon" and p.distance_au == p.distance_au:
            moon_p = (p.x_au, p.y_au, p.z_au)
        if p.name == "sun" and p.distance_au == p.distance_au:
            sun_p = (p.x_au, p.y_au, p.z_au)
    if moon_p is None:
        return None
    if model.frame == "geocentric":
        if sun_p is None:
            return None
        return moon_p, sun_p
    helio = {p.name: (p.x_au, p.y_au, p.z_au) for p in model.get_positions() if p.distance_au == p.distance_au}
    if "earth" not in helio:
        return None
    earth = helio["earth"]
    moon_h = helio["moon"]
    moon_g = (moon_h[0] - earth[0], moon_h[1] - earth[1], moon_h[2] - earth[2])
    sun_g = (-earth[0], -earth[1], -earth[2])
    return moon_g, sun_g


from .observe import elongation_geocentric


def moon_phase_info(model: SolarSystemModel) -> dict:
    """
    返回月相信息。
    illumination: 0=朔, 1=望
    elongation_deg: 日月距角
    """
    ms = _moon_sun_geocentric(model)
    if ms is None:
        return {"error": "缺少地球、月球或太阳位置"}
    moon_g, sun_g = ms
    elong = elongation_geocentric(moon_g, sun_g)
    illum = (1.0 - math.cos(math.radians(elong))) / 2.0
    age_days = elong / 360.0 * 29.53
    dist = math.sqrt(sum(c * c for c in moon_g))

    names = [
        (22.5, "新月"),
        (67.5, "蛾眉月"),
        (112.5, "上弦月"),
        (157.5, "盈凸月"),
        (202.5, "满月"),
        (247.5, "亏凸月"),
        (292.5, "下弦月"),
        (337.5, "残月"),
    ]
    phase_name = "新月"
    for bound, name in names:
        if elong < bound:
            phase_name = name
            break
    else:
        phase_name = "残月"

    waxing = elong < 180.0
    return {
        "elongation_deg": elong,
        "illumination": illum,
        "illumination_pct": illum * 100.0,
        "phase_name_zh": phase_name,
        "waxing": waxing,
        "age_days": age_days,
        "distance_earth_au": dist,
    }


def plot_moon_phase(
    model: SolarSystemModel,
    *,
    save_path: str | None = None,
    show: bool = True,
) -> None:
    """绘制月相示意图（黄道面投影，亮面朝向太阳）。"""
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, Wedge
    from pathlib import Path

    info = moon_phase_info(model)
    if "error" in info:
        print(info["error"])
        return

    ms = _moon_sun_geocentric(model)
    if ms is None:
        return
    _, sun_g = ms
    sun_angle = math.degrees(math.atan2(sun_g[1], sun_g[0]))

    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    fig, ax = plt.subplots(figsize=(5, 5), facecolor="#0a0a12")
    ax.set_facecolor("#0a0a12")
    ax.set_xlim(-1.15, 1.15)
    ax.set_ylim(-1.15, 1.15)
    ax.set_aspect("equal")
    ax.axis("off")

    ax.add_patch(Circle((0, 0), 1.0, facecolor="#252530", edgecolor="#555566", linewidth=1.2))
    ax.add_patch(Wedge(
        (0, 0), 1.0, sun_angle - 90, sun_angle + 90,
        facecolor="#F0ECD8", edgecolor="none", zorder=3,
    ))
    ax.add_patch(Circle((0, 0), 1.0, facecolor="none", edgecolor="#888899", linewidth=1.2, zorder=4))

    wax = "盈" if info["waxing"] else "亏"
    ax.set_title(
        f"{info['phase_name_zh']} ({wax}) · 照明 {info['illumination_pct']:.0f}%\n"
        f"{model.when.strftime('%Y-%m-%d %H:%M UTC')}",
        color="#EEEEEE",
        fontsize=12,
        pad=12,
    )

    if save_path:
        fig.savefig(Path(save_path), dpi=150, facecolor=fig.get_facecolor(), bbox_inches="tight")
    if show:
        plt.show()
    elif not save_path:
        plt.close(fig)
    return fig


def print_moon_phase(model: SolarSystemModel) -> None:
    info = moon_phase_info(model)
    if "error" in info:
        print(info["error"])
        return
    print("=" * 56)
    print(f"月相 · UTC {model.when.isoformat()}")
    print("=" * 56)
    print(f"  月相名称:   {info['phase_name_zh']} ({'盈' if info['waxing'] else '亏'})")
    print(f"  照明比例:   {info['illumination_pct']:.1f}%")
    print(f"  日月距角:   {info['elongation_deg']:.1f}°")
    print(f"  月龄(近似): {info['age_days']:.1f} 天")
    print(f"  地月距离:   {info['distance_earth_au']:.6f} AU")
    print("=" * 56)
