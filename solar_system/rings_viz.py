"""行星环与黄道区域示意（Plotly 3D，数据来自 rings_and_zones.csv）。"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from .body_constants import AU_KM
from .catalog import get_body
from .catalog_csv import load_rings_and_zones

_RING_CACHE: dict[str, Any] | None = None


def _rz_data() -> dict[str, Any]:
    global _RING_CACHE
    if _RING_CACHE is None:
        _RING_CACHE = load_rings_and_zones()
    return _RING_CACHE


def zone_au_range(zone_name: str) -> tuple[float, float] | None:
    for z in _rz_data()["zones"]:
        if z.get("name") == zone_name:
            return float(z["inner_au"]), float(z["outer_au"])
    return None


def belt_radius_au(zone_name: str, default_au: float) -> float:
    r = zone_au_range(zone_name)
    if r is None:
        return default_au
    inner, outer = r
    return (inner + outer) / 2.0


def ring_radius_mult(planet_id: str) -> tuple[float, float] | None:
    return _rz_data()["ring_radius_mult"].get(planet_id)


def _tilted_ring_points_kly(
    cx: float,
    cy: float,
    cz: float,
    radius_kly: float,
    tilt_deg: float,
    *,
    n: int = 64,
) -> tuple[list[float], list[float], list[float]]:
    theta = np.linspace(0, 2 * math.pi, n + 1)
    lx = radius_kly * np.cos(theta)
    ly = radius_kly * np.sin(theta)
    lz = np.zeros_like(theta)
    tilt = math.radians(tilt_deg)
    y = ly * math.cos(tilt) - lz * math.sin(tilt)
    z = ly * math.sin(tilt) + lz * math.cos(tilt)
    return (cx + lx).tolist(), (cy + y).tolist(), (cz + z).tolist()


def add_planet_ring_traces(
    fig: Any,
    layouts: list,
    *,
    kly_per_au: float,
) -> None:
    """在行星历元位置绘制行星环（km 半径来自 CSV）。"""
    import plotly.graph_objects as go

    if kly_per_au <= 0:
        return
    rz = _rz_data()
    by_planet: dict[str, list[dict[str, Any]]] = {}
    for ring in rz["rings"]:
        by_planet.setdefault(ring["planet_id"], []).append(ring)

    pos_by_id: dict[str, tuple[float, float, float]] = {}
    for lo in layouts:
        if lo.catalog.body_type not in ("planet", "dwarf_planet"):
            continue
        pos_by_id[lo.catalog.id] = (lo.body.x_kly, lo.body.y_kly, lo.body.z_kly)

    for planet_id, rings in by_planet.items():
        if planet_id not in pos_by_id:
            continue
        cx, cy, cz = pos_by_id[planet_id]
        try:
            rec = get_body(planet_id)
            tilt = rec.ring_tilt_deg or float(rings[0].get("tilt_deg", 0.0))
            name_zh = rec.name_zh
        except KeyError:
            tilt = float(rings[0].get("tilt_deg", 0.0))
            name_zh = planet_id

        for ring in rings:
            inner_km = ring.get("inner_radius_km")
            outer_km = ring.get("outer_radius_km")
            color = ring.get("color", "#888888")
            radii_km = []
            if inner_km is not None:
                radii_km.append(float(inner_km))
            if outer_km is not None and outer_km != inner_km:
                radii_km.append(float(outer_km))
            if not radii_km:
                continue
            note = ring.get("note", ring.get("ring_name", ""))
            for r_km in radii_km:
                r_kly = (r_km / AU_KM) * kly_per_au
                x, y, z = _tilted_ring_points_kly(cx, cy, cz, r_kly, tilt, n=48)
                fig.add_trace(
                    go.Scatter3d(
                        x=x, y=y, z=z,
                        mode="lines",
                        name=f"太阳系·{name_zh}环",
                        legendgroup="planet_rings",
                        showlegend=False,
                        line=dict(color=color, width=1.2),
                        hovertext=note,
                        hoverinfo="text",
                    )
                )


def add_zone_belt_traces(
    fig: Any,
    *,
    scene_origin: str | None = None,
) -> None:
    """小行星带 / 柯伊伯带示意环（AU 来自 CSV zones）。"""
    import plotly.graph_objects as go

    from .galaxy_solar_system import orbit_ring_polyline

    for zone_name, color, label in (
        ("asteroid_belt", "rgba(180,140,90,0.35)", "小行星带"),
        ("kuiper_belt", "rgba(100,160,220,0.30)", "柯伊伯带"),
    ):
        r = belt_radius_au(zone_name, 2.8 if zone_name == "asteroid_belt" else 42.0)
        ring = orbit_ring_polyline(r, scene_origin=scene_origin)
        if not ring:
            continue
        fig.add_trace(
            go.Scatter3d(
                x=[p[0] for p in ring],
                y=[p[1] for p in ring],
                z=[p[2] for p in ring],
                mode="lines",
                name=f"太阳系·{label}",
                legendgroup="solar_belt",
                line=dict(color=color, width=2, dash="dash"),
                hoverinfo="skip",
            )
        )
