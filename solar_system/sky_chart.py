"""地心 2D 星空图（赤道坐标）与升降时刻近似。"""

from __future__ import annotations

import math
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING

import matplotlib.pyplot as plt
import numpy as np

from .catalog import get_body
from .observe import OBLIQUITY_DEG, build_observation_rows, ecliptic_to_equatorial

if TYPE_CHECKING:
    from .model import SolarSystemModel

# 默认北京
DEFAULT_LAT_DEG = 39.9
DEFAULT_LON_DEG = 116.4

# 观星常用：八大行星 + 月球（不含小行星/卫星/彗星）
SKY_PLANET_IDS = frozenset({
    "mercury", "venus", "earth", "mars", "jupiter", "saturn", "uranus", "neptune", "pluto", "moon",
})


def _julian_day(when: datetime) -> float:
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    else:
        when = when.astimezone(timezone.utc)
    y, m, d = when.year, when.month, when.day
    h = when.hour + when.minute / 60 + when.second / 3600
    if m <= 2:
        y -= 1
        m += 12
    a = int(y / 100)
    b = 2 - a + int(a / 4)
    return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + d + b - 1524.5 + h / 24


def gmst_deg(when: datetime) -> float:
    """格林尼治恒星时（度）。"""
    jd = _julian_day(when)
    t = (jd - 2451545.0) / 36525.0
    gmst = (
        280.46061837
        + 360.98564736629 * (jd - 2451545.0)
        + 0.000387933 * t * t
        - t * t * t / 38710000.0
    )
    return gmst % 360.0


def lst_deg(when: datetime, longitude_deg: float) -> float:
    return (gmst_deg(when) + longitude_deg) % 360.0


def altitude_deg(
    ra_deg: float,
    dec_deg: float,
    when: datetime,
    lat_deg: float,
    lon_deg: float,
) -> float:
    """天体地平高度（度），简化未含折射。"""
    alt, _ = horizontal_coords(ra_deg, dec_deg, when, lat_deg, lon_deg)
    return alt


def azimuth_deg(
    ra_deg: float,
    dec_deg: float,
    when: datetime,
    lat_deg: float,
    lon_deg: float,
) -> float:
    """方位角（度）：北=0，东=90，南=180，西=270。"""
    _, az = horizontal_coords(ra_deg, dec_deg, when, lat_deg, lon_deg)
    return az


def horizontal_coords(
    ra_deg: float,
    dec_deg: float,
    when: datetime,
    lat_deg: float,
    lon_deg: float,
) -> tuple[float, float]:
    """返回 (高度°, 方位°)。"""
    lst = lst_deg(when, lon_deg)
    ha = math.radians((lst - ra_deg + 180.0) % 360.0 - 180.0)
    lat = math.radians(lat_deg)
    dec = math.radians(dec_deg)
    alt = math.asin(
        math.sin(lat) * math.sin(dec)
        + math.cos(lat) * math.cos(dec) * math.cos(ha),
    )
    alt_deg = math.degrees(alt)
    cos_alt = math.cos(alt)
    if cos_alt < 1e-12:
        az = 0.0
    else:
        sin_az = -math.sin(ha) * math.cos(dec) / cos_alt
        cos_az = (math.sin(dec) - math.sin(lat) * math.sin(alt)) / (math.cos(lat) * cos_alt)
        az = math.degrees(math.atan2(sin_az, cos_az)) % 360.0
    return alt_deg, az


def _sun_ra_dec(model: SolarSystemModel) -> tuple[float, float]:
    helio = {
        p.name: (p.x_au, p.y_au, p.z_au)
        for p in model.get_positions()
        if p.name in ("earth", "sun") and p.distance_au == p.distance_au
    }
    if model.frame == "geocentric":
        earth = model.get_body("earth")
        sun_geo = (-earth.x_au, -earth.y_au, -earth.z_au)
        lon, lat = math.degrees(math.atan2(sun_geo[1], sun_geo[0])) % 360, 0.0
        if abs(sun_geo[2]) > 1e-12:
            r = math.sqrt(sum(c * c for c in sun_geo))
            lat = math.degrees(math.asin(sun_geo[2] / r))
        return ecliptic_to_equatorial(lon, lat)
    earth = helio.get("earth", (0, 0, 0))
    sx, sy, sz = -earth[0], -earth[1], -earth[2]
    lon = math.degrees(math.atan2(sy, sx)) % 360.0
    r = math.sqrt(sx * sx + sy * sy + sz * sz)
    lat = math.degrees(math.asin(sz / r)) if r > 0 else 0.0
    return ecliptic_to_equatorial(lon, lat)


def add_rise_set(
    rows: list[dict],
    when: datetime,
    lat_deg: float,
    lon_deg: float,
) -> list[dict]:
    """为每行添加当前高度与是否在地平线上。"""
    out = []
    for r in rows:
        alt = altitude_deg(r["ra_deg"], r["dec_deg"], when, lat_deg, lon_deg)
        r2 = dict(r)
        r2["altitude_deg"] = alt
        r2["above_horizon"] = alt > 0.0
        out.append(r2)
    return out


def _setup_font() -> None:
    plt.rcParams["font.sans-serif"] = [
        "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False


def plot_sky_chart(
    model: SolarSystemModel,
    *,
    min_elongation: float = 10.0,
    lat_deg: float = DEFAULT_LAT_DEG,
    lon_deg: float = DEFAULT_LON_DEG,
    planets_only: bool = True,
    show_horizon: bool = True,
    show_deep_sky: bool = False,
    show_constellations: bool = False,
    show_bright_stars: bool = False,
    show_all_layers: bool = False,
    show_nearby_stars: bool = False,
    show_messier: bool | None = None,
    show_ngc: bool = False,
    show_exoplanets: bool = False,
    show_milky_way: bool = False,
    show_meteors: bool = False,
    show_moon: bool = False,
    show_events: bool = False,
    show_info_panel: bool = False,
    chart_mode: str = "equatorial",
    above_horizon_only: bool = False,
    bortle: int = 5,
    gear: str = "binocular",
    exoplanet_max_dist_pc: float = 80.0,
    title: str | None = None,
    save_path: str | Path | None = None,
    show: bool = True,
) -> plt.Figure:
    """绘制赤道星空图（横轴赤经、纵轴赤纬），可叠加多图层。"""
    _setup_font()
    rows = build_observation_rows(
        model.get_positions(), min_elongation=min_elongation, body_types=None,
    )
    if planets_only:
        rows = [r for r in rows if r["id"] in SKY_PLANET_IDS]
    rows = add_rise_set(rows, model.when, lat_deg, lon_deg)

    mode = chart_mode if chart_mode in ("equatorial", "altaz") else "equatorial"
    fig_h = 7 if mode == "altaz" else 6
    fig, ax = plt.subplots(figsize=(12, fig_h), facecolor="#0a0a14")
    ax.set_facecolor("#0a0a14")

    from .sky_chart_layers import (
        chart_footer_text,
        collect_sky_markers,
        draw_constellations,
        draw_markers,
        layer_legend_handles,
        resolve_layer_flags,
    )
    from .sky_chart_overlays import (
        apply_chart_axes,
        draw_chart_info_panel,
        draw_close_pair_lines,
        draw_horizon_altaz,
        draw_meteor_radiants,
        draw_milky_way_band,
        draw_moon_marker,
    )

    layer_flags = resolve_layer_flags(
        show_all_layers=show_all_layers,
        show_bright_stars=show_bright_stars,
        show_nearby_stars=show_nearby_stars,
        show_deep_sky=show_deep_sky,
        show_messier=show_messier,
        show_ngc=show_ngc,
        show_exoplanets=show_exoplanets,
        show_constellations=show_constellations,
        show_milky_way=show_milky_way or show_all_layers,
        show_meteors=show_meteors or show_all_layers,
        show_moon=show_moon or show_all_layers,
        show_events=show_events or show_all_layers,
    )
    if show_info_panel or show_all_layers:
        show_info_panel = True

    if mode == "altaz":
        draw_horizon_altaz(ax)
    else:
        ax.axhline(0, color="#334455", linewidth=0.6, linestyle="--", alpha=0.5)
        ax.plot([0, 360], [0, 0], color="#665533", linewidth=0.8, alpha=0.4, label="天赤道")

    if layer_flags.get("milky_way"):
        draw_milky_way_band(ax, model.when, lat_deg, lon_deg, mode=mode)
    if layer_flags.get("constellations"):
        draw_constellations(ax, model.when, lat_deg, lon_deg, mode=mode)

    sky_markers = collect_sky_markers(
        model, lat_deg, lon_deg,
        flags=layer_flags,
        gear=gear,
        exoplanet_max_dist_pc=exoplanet_max_dist_pc,
        above_horizon_only=above_horizon_only,
    )
    draw_markers(ax, sky_markers, model.when, lat_deg, lon_deg, mode=mode)

    if layer_flags.get("meteors"):
        draw_meteor_radiants(ax, model.when, lat_deg, lon_deg, mode=mode)
    if layer_flags.get("events"):
        draw_close_pair_lines(ax, model, mode=mode, lat_deg=lat_deg, lon_deg=lon_deg)
    if layer_flags.get("moon"):
        draw_moon_marker(ax, model, lat_deg, lon_deg, mode=mode)

    sun_ra, sun_dec = _sun_ra_dec(model)
    if mode == "altaz":
        sun_alt, sun_az = horizontal_coords(sun_ra, sun_dec, model.when, lat_deg, lon_deg)
        sx, sy = sun_az, sun_alt
    else:
        sx, sy = sun_ra, sun_dec
    ax.scatter([sx], [sy], c="#FDB813", s=180, marker="o", edgecolors="#FFE566", zorder=5, label="太阳")

    planet_rows = rows
    if above_horizon_only:
        planet_rows = [r for r in rows if r.get("above_horizon")]
    for r in planet_rows:
        color = "#CCCCCC"
        try:
            color = get_body(r["id"]).color
        except KeyError:
            pass
        if mode == "altaz":
            alt, az = horizontal_coords(r["ra_deg"], r["dec_deg"], model.when, lat_deg, lon_deg)
            px, py = az, alt
        else:
            px, py = r["ra_deg"], r["dec_deg"]
        marker = "*" if r["body_type"] == "planet" else "o"
        size = 120 if r["body_type"] == "planet" else 50
        alpha = 1.0 if r.get("above_horizon") else 0.35
        ax.scatter(px, py, c=color, s=size, marker=marker, alpha=alpha,
                   edgecolors="white" if r.get("above_horizon") else "none", linewidths=0.5, zorder=5)
        label = r["name_zh"]
        if r.get("above_horizon"):
            label += f" {r.get('altitude_deg', 0):.0f}°" if mode == "altaz" else " ↑"
        ax.annotate(label, (px, py), xytext=(4, 4), textcoords="offset points",
                    color="#DDDDEE", fontsize=8, alpha=0.95)

    apply_chart_axes(ax, mode)
    ax.tick_params(colors="#888899")
    for spine in ax.spines.values():
        spine.set_color("#444455")

    lst = lst_deg(model.when, lon_deg)
    mode_tag = "地平" if mode == "altaz" else "赤道"
    if title is None:
        title = (
            f"星空图 ({mode_tag}) · {model.when.strftime('%Y-%m-%d %H:%M UTC')}\n"
            f"观测地: {lat_deg:.2f}°N {lon_deg:.2f}°E · LST≈{lst:.1f}° · "
            f"距日角距≥{min_elongation:.0f}°"
        )
    ax.set_title(title, color="#EEEEEE", fontsize=11)
    handles = layer_legend_handles(layer_flags)
    if handles:
        ax.legend(handles=handles, loc="upper right", facecolor="#1a1a24",
                  edgecolor="#444455", labelcolor="#CCCCCC", fontsize=6, ncol=2)
    if show_info_panel:
        stats = defaultdict(int)
        for m in sky_markers:
            if m.altitude_deg >= 0:
                stats[m.layer] += 1
        draw_chart_info_panel(ax, model, lat_deg, lon_deg, bortle=bortle, gear=gear, marker_stats=dict(stats))

    vis_n = sum(1 for m in sky_markers if m.altitude_deg >= 0) + sum(1 for r in rows if r.get("above_horizon"))
    fig.text(
        0.5, 0.02,
        chart_footer_text(layer_flags, marker_count=len(sky_markers), chart_mode=mode, visible_count=vis_n),
        ha="center", color="#777788", fontsize=8,
    )
    plt.tight_layout(rect=[0, 0.04, 1, 0.94])

    if save_path:
        fig.savefig(Path(save_path), dpi=150, facecolor=fig.get_facecolor(), bbox_inches="tight")
    if show:
        plt.show()
    else:
        plt.close(fig)
    return fig


def print_rise_set_table(
    model: SolarSystemModel,
    *,
    lat_deg: float = DEFAULT_LAT_DEG,
    lon_deg: float = DEFAULT_LON_DEG,
) -> None:
    """打印行星当前地平高度（升/落需数值求根，此处给瞬时高度）。"""
    rows = build_observation_rows(model.get_positions(), min_elongation=0.0, body_types=None)
    rows = [r for r in rows if r["id"] in SKY_PLANET_IDS]
    rows = add_rise_set(rows, model.when, lat_deg, lon_deg)
    print("=" * 72)
    print(f"行星高度 · UTC {model.when.isoformat()}")
    print(f"观测地: {lat_deg:.2f}°N, {lon_deg:.2f}°E  ·  LST≈{lst_deg(model.when, lon_deg):.1f}°")
    print("=" * 72)
    print(f"{'天体':<12}{'赤经°':>10}{'赤纬°':>10}{'高度°':>10}{'状态':>8}")
    print("-" * 72)
    for r in sorted(rows, key=lambda x: -x.get("altitude_deg", -90)):
        status = "可见" if r.get("above_horizon") else "地平下"
        print(
            f"{r['name_zh']:<12}{r['ra_deg']:10.1f}{r['dec_deg']:10.1f}"
            f"{r['altitude_deg']:10.1f}{status:>8}"
        )
    print("-" * 72)
