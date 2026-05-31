"""星空图叠加：银河带、流星雨辐射点、月相、天象连线、信息面板。"""

from __future__ import annotations

import math
from datetime import datetime
from typing import TYPE_CHECKING

import matplotlib.pyplot as plt
import numpy as np

from .sky_chart import horizontal_coords

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from .model import SolarSystemModel

ChartMode = str  # "equatorial" | "altaz"

# 银道面示意折线（J2000 近似，每 20° 银经）
_MW_LON_SAMPLES = tuple(range(0, 361, 20))


def _galactic_to_equatorial(l_deg: float, b_deg: float) -> tuple[float, float]:
    l = math.radians(l_deg)
    b = math.radians(b_deg)
    ra_ngp = math.radians(192.859508)
    dec_ngp = math.radians(27.128336)
    l_asc = math.radians(32.93192)
    sin_dec = (
        math.sin(dec_ngp) * math.sin(b)
        + math.cos(dec_ngp) * math.cos(b) * math.cos(l - l_asc)
    )
    dec = math.degrees(math.asin(max(-1.0, min(1.0, sin_dec))))
    y = math.cos(b) * math.sin(l - l_asc)
    x = math.cos(dec_ngp) * math.sin(b) - math.sin(dec_ngp) * math.cos(b) * math.cos(l - l_asc)
    ra = math.degrees(math.atan2(y, x)) % 360.0
    if ra < 0:
        ra += 360.0
    return ra, dec


def milky_way_polyline() -> list[tuple[float, float]]:
    return [_galactic_to_equatorial(l, 0.0) for l in _MW_LON_SAMPLES]


def _project_polyline(
    pts: list[tuple[float, float]],
    when: datetime,
    lat_deg: float,
    lon_deg: float,
    mode: ChartMode,
) -> tuple[list[float], list[float]]:
    xs, ys = [], []
    for ra, dec in pts:
        if mode == "altaz":
            alt, az = horizontal_coords(ra, dec, when, lat_deg, lon_deg)
            xs.append(az)
            ys.append(alt)
        else:
            xs.append(ra)
            ys.append(dec)
    return xs, ys


def draw_milky_way_band(
    ax: Axes,
    when: datetime,
    lat_deg: float,
    lon_deg: float,
    *,
    mode: ChartMode = "equatorial",
) -> None:
    pts = milky_way_polyline()
    xs, ys = _project_polyline(pts, when, lat_deg, lon_deg, mode)
    ax.plot(xs, ys, color="#443355", linewidth=8, alpha=0.25, solid_capstyle="round", zorder=0)
    ax.plot(xs, ys, color="#665577", linewidth=1.2, alpha=0.35, linestyle="-", zorder=0)
    mid = len(xs) // 2
    if mid < len(xs):
        ax.text(
            xs[mid], ys[mid], "银河", color="#887799", fontsize=7, alpha=0.6, ha="center",
        )


def draw_horizon_altaz(ax: Axes) -> None:
    """地平坐标图：大地与地平线上方区域。"""
    ax.axhspan(-90, 0, color="#1a1510", alpha=0.85, zorder=0)
    ax.axhline(0, color="#AA8866", linewidth=1.2, alpha=0.9, zorder=1)
    for az, label in ((0, "北"), (90, "东"), (180, "南"), (270, "西")):
        ax.axvline(az, color="#333344", linewidth=0.5, alpha=0.4, zorder=0)
        ax.text(az, 2, label, color="#888899", fontsize=8, ha="center", va="bottom")


def draw_meteor_radiants(
    ax: Axes,
    when: datetime,
    lat_deg: float,
    lon_deg: float,
    *,
    mode: ChartMode = "equatorial",
    window_days: int = 21,
) -> None:
    from .season_guide import meteor_showers_near
    for sh in meteor_showers_near(when.date(), window_days=window_days):
        if sh.radiant_ra_deg is None or sh.radiant_dec_deg is None:
            continue
        ra, dec = sh.radiant_ra_deg, sh.radiant_dec_deg
        if mode == "altaz":
            alt, az = horizontal_coords(ra, dec, when, lat_deg, lon_deg)
            if alt < -5:
                continue
            x, y = az, alt
        else:
            x, y = ra, dec
        ax.scatter([x], [y], marker="X", c="#FFAA66", s=80, alpha=0.75, zorder=4)
        ax.annotate(
            sh.name_zh[:4], (x, y), xytext=(5, 5), textcoords="offset points",
            color="#DDAA88", fontsize=6, alpha=0.85,
        )


def draw_moon_marker(
    ax: Axes,
    model: SolarSystemModel,
    lat_deg: float,
    lon_deg: float,
    *,
    mode: ChartMode = "equatorial",
) -> None:
    from .moon import moon_phase_info
    from .observe import build_observation_rows
    rows = build_observation_rows(model.get_positions(), min_elongation=0.0)
    moon_row = next((r for r in rows if r["id"] == "moon"), None)
    if moon_row is None:
        return
    ra, dec = moon_row["ra_deg"], moon_row["dec_deg"]
    if mode == "altaz":
        alt, az = horizontal_coords(ra, dec, when := model.when, lat_deg, lon_deg)
        x, y = az, alt
    else:
        x, y = ra, dec
    info = moon_phase_info(model)
    phase = info.get("phase_name_zh", "月") if "error" not in info else "月"
    illum = info.get("illumination_pct")
    label = f"{phase}"
    if illum is not None:
        label += f" {illum:.0f}%"
    ax.scatter([x], [y], marker="D", c="#DDDDFF", s=100, edgecolors="#AAAACC", zorder=6)
    ax.annotate(label, (x, y), xytext=(6, -10), textcoords="offset points", color="#CCCCFF", fontsize=7)


def draw_close_pair_lines(
    ax: Axes,
    model: SolarSystemModel,
    *,
    mode: ChartMode = "equatorial",
    lat_deg: float = 39.9,
    lon_deg: float = 116.4,
    max_sep_deg: float = 4.0,
) -> None:
    from .sky_chart import SKY_PLANET_IDS
    from .sky_events import find_close_pairs
    from .observe import build_observation_rows

    pairs = find_close_pairs(model, max_sep_deg=max_sep_deg)
    if not pairs:
        return
    rows = {r["id"]: r for r in build_observation_rows(model.get_positions(), min_elongation=0.0)}
    when = model.when
    for p in pairs[:6]:
        a, b = p["a"], p["b"]
        if a not in rows or b not in rows:
            continue
        ra1, dec1 = rows[a]["ra_deg"], rows[a]["dec_deg"]
        ra2, dec2 = rows[b]["ra_deg"], rows[b]["dec_deg"]
        if mode == "altaz":
            alt1, az1 = horizontal_coords(ra1, dec1, when, lat_deg, lon_deg)
            alt2, az2 = horizontal_coords(ra2, dec2, when, lat_deg, lon_deg)
            x1, y1, x2, y2 = az1, alt1, az2, alt2
        else:
            x1, y1, x2, y2 = ra1, dec1, ra2, dec2
        ax.plot([x1, x2], [y1, y2], color="#FFCC66", linewidth=0.8, alpha=0.6, linestyle="--", zorder=5)
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        ax.text(mx, my, f"{p['separation_deg']}°", color="#FFDD88", fontsize=6, alpha=0.8)


def draw_chart_info_panel(
    ax: Axes,
    model: SolarSystemModel,
    lat_deg: float,
    lon_deg: float,
    *,
    bortle: int = 5,
    gear: str = "binocular",
    marker_stats: dict[str, int] | None = None,
) -> None:
    from .moon import moon_phase_info
    from .stargazing import compute_stargazing_score
    from .season_guide import meteor_showers_near

    score = compute_stargazing_score(model, lat_deg, lon_deg, bortle=bortle)
    moon = moon_phase_info(model)
    lines = [
        f"综合 {score.total:.0f} ({score.grade_zh})  深空 {score.deep_sky:.0f}  行星 {score.planetary:.0f}",
    ]
    if "error" not in moon:
        lines.append(f"月相 {moon.get('phase_name_zh', '')}  照明 {moon.get('illumination_pct', 0):.0f}%")
    if score.visible_planets:
        lines.append("行星: " + ", ".join(score.visible_planets[:5]))
    showers = meteor_showers_near(model.when.date(), window_days=10)
    if showers:
        lines.append("流星雨: " + showers[0].name_zh)
    if marker_stats:
        vis = sum(1 for _ in marker_stats.values())
        lines.append("图层标注: " + ", ".join(f"{k}:{v}" for k, v in sorted(marker_stats.items()) if v))
    text = "\n".join(lines[:5])
    ax.text(
        0.02, 0.98, text, transform=ax.transAxes, va="top", ha="left",
        fontsize=7, color="#BBBBCC",
        bbox=dict(boxstyle="round,pad=0.4", facecolor="#12121c", edgecolor="#444455", alpha=0.92),
    )


def apply_chart_axes(ax: Axes, mode: ChartMode) -> None:
    if mode == "altaz":
        ax.set_xlim(360, 0)
        ax.set_ylim(-5, 90)
        ax.set_xlabel("方位角 Az (°，北0 东90)", color="#AAAAAA")
        ax.set_ylabel("高度 Alt (°)", color="#AAAAAA")
    else:
        ax.set_xlim(360, 0)
        ax.set_ylim(-90, 90)
        ax.set_xlabel("赤经 RA (°)", color="#AAAAAA")
        ax.set_ylabel("赤纬 Dec (°)", color="#AAAAAA")


