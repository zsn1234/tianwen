"""从地球观测：距地距离、距日角距（elongation）、黄道经纬度。"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .model import BodyPosition, SolarSystemModel

OBLIQUITY_DEG = 23.4392911


def _helio_vectors(positions: list[BodyPosition]) -> dict[str, tuple[float, float, float]]:
    return {p.name: (p.x_au, p.y_au, p.z_au) for p in positions if p.distance_au == p.distance_au}


def ecliptic_lon_lat_deg(x: float, y: float, z: float) -> tuple[float, float]:
    lon = math.degrees(math.atan2(y, x)) % 360.0
    r = math.sqrt(x * x + y * y + z * z)
    lat = math.degrees(math.asin(z / r)) if r > 0 else 0.0
    return lon, lat


def ecliptic_to_equatorial(lon_deg: float, lat_deg: float) -> tuple[float, float]:
    lon, lat, eps = map(math.radians, (lon_deg, lat_deg, OBLIQUITY_DEG))
    sin_dec = math.sin(lat) * math.cos(eps) + math.cos(lat) * math.sin(eps) * math.sin(lon)
    dec = math.degrees(math.asin(max(-1.0, min(1.0, sin_dec))))
    y = math.sin(lon) * math.cos(eps) - math.tan(lat) * math.sin(eps)
    x = math.cos(lon)
    ra = math.degrees(math.atan2(y, x)) % 360.0
    return ra, dec


def elongation_deg(
    body_helio: tuple[float, float, float],
    earth_helio: tuple[float, float, float],
) -> float:
    """从地球看某天体与太阳的角距（度）。"""
    bx = body_helio[0] - earth_helio[0]
    by = body_helio[1] - earth_helio[1]
    bz = body_helio[2] - earth_helio[2]
    sx, sy, sz = -earth_helio[0], -earth_helio[1], -earth_helio[2]
    bn = math.sqrt(bx * bx + by * by + bz * bz)
    sn = math.sqrt(sx * sx + sy * sy + sz * sz)
    if bn < 1e-12 or sn < 1e-12:
        return float("nan")
    c = (bx * sx + by * sy + bz * sz) / (bn * sn)
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


def geocentric_au(
    body_helio: tuple[float, float, float],
    earth_helio: tuple[float, float, float],
) -> float:
    dx = body_helio[0] - earth_helio[0]
    dy = body_helio[1] - earth_helio[1]
    dz = body_helio[2] - earth_helio[2]
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def elongation_geocentric(
    body: tuple[float, float, float],
    sun: tuple[float, float, float],
) -> float:
    """地心坐标下，天体与太阳的角距（度）。"""
    bn = math.sqrt(sum(c * c for c in body))
    sn = math.sqrt(sum(c * c for c in sun))
    if bn < 1e-15 or sn < 1e-15:
        return float("nan")
    c = sum(body[i] * sun[i] for i in range(3)) / (bn * sn)
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


def _is_geocentric_frame(positions: list[BodyPosition]) -> bool:
    for p in positions:
        if p.name == "earth" and p.distance_au == p.distance_au:
            return p.distance_au < 1e-9
    return False


def build_observation_rows(
    positions: list[BodyPosition],
    *,
    min_elongation: float = 0.0,
    body_types: frozenset[str] | None = None,
) -> list[dict]:
    """生成观星表行（日心或地心坐标均可）。"""
    rows: list[dict] = []
    if _is_geocentric_frame(positions):
        sun_p = next((p for p in positions if p.name == "sun"), None)
        if sun_p is None or sun_p.distance_au != sun_p.distance_au:
            return []
        sun_v = (sun_p.x_au, sun_p.y_au, sun_p.z_au)
        for p in positions:
            if p.name in ("earth", "sun"):
                continue
            if body_types and p.body_type not in body_types:
                continue
            if p.distance_au != p.distance_au:
                continue
            bv = (p.x_au, p.y_au, p.z_au)
            geo = p.distance_au
            elong = elongation_geocentric(bv, sun_v)
            if elong == elong and elong < min_elongation:
                continue
            lon, lat = ecliptic_lon_lat_deg(*bv)
            ra, dec = ecliptic_to_equatorial(lon, lat)
            rows.append({
                "id": p.name,
                "name_zh": p.name_zh,
                "body_type": p.body_type,
                "distance_earth_au": geo,
                "elongation_deg": elong,
                "ecliptic_lon_deg": lon,
                "ecliptic_lat_deg": lat,
                "ra_deg": ra,
                "dec_deg": dec,
                "visible": elong >= 0 if elong == elong else False,
            })
        rows.sort(key=lambda r: (-(r["elongation_deg"] if r["elongation_deg"] == r["elongation_deg"] else -1), r["distance_earth_au"]))
        return rows

    helio = _helio_vectors(positions)
    if "earth" not in helio:
        return []
    earth = helio["earth"]
    for p in positions:
        if p.name in ("earth", "sun"):
            continue
        if body_types and p.body_type not in body_types:
            continue
        if p.name not in helio:
            continue
        h = helio[p.name]
        geo = geocentric_au(h, earth)
        elong = elongation_deg(h, earth)
        if elong != elong and min_elongation > 0:
            continue
        if elong == elong and elong < min_elongation:
            continue
        lon, lat = ecliptic_lon_lat_deg(h[0] - earth[0], h[1] - earth[1], h[2] - earth[2])
        ra, dec = ecliptic_to_equatorial(lon, lat)
        rows.append({
            "id": p.name,
            "name_zh": p.name_zh,
            "body_type": p.body_type,
            "distance_earth_au": geo,
            "elongation_deg": elong,
            "ecliptic_lon_deg": lon,
            "ecliptic_lat_deg": lat,
            "ra_deg": ra,
            "dec_deg": dec,
            "visible": elong >= 0 if elong == elong else False,
        })
    rows.sort(key=lambda r: (-(r["elongation_deg"] if r["elongation_deg"] == r["elongation_deg"] else -1), r["distance_earth_au"]))
    return rows


def print_sky_table(
    model: SolarSystemModel,
    *,
    min_elongation: float = 15.0,
    body_types: frozenset[str] | None = None,
) -> None:
    """打印观星摘要表（默认仅列出 elongation ≥ 15° 的天体）。"""
    rows = build_observation_rows(
        model.get_positions(), min_elongation=min_elongation, body_types=body_types,
    )
    print("=" * 88)
    print(f"地心观星表 · UTC {model.when.isoformat()}")
    print(f"引擎: {model.engine}  ·  仅显示距日角距 ≥ {min_elongation:.0f}°（近似，黄道坐标）")
    print("=" * 88)
    print(f"{'天体':<14}{'类型':<10}{'距地AU':>10}{'距日角距°':>10}{'黄经°':>10}{'黄纬°':>8}{'赤经°':>10}{'赤纬°':>8}")
    print("-" * 88)
    for r in rows:
        elong = r["elongation_deg"]
        elong_s = f"{elong:10.1f}" if elong == elong else f"{'—':>10}"
        print(
            f"{r['name_zh']:<14}{r['body_type']:<10}"
            f"{r['distance_earth_au']:10.4f}{elong_s}"
            f"{r['ecliptic_lon_deg']:10.1f}{r['ecliptic_lat_deg']:8.1f}"
            f"{r['ra_deg']:10.1f}{r['dec_deg']:8.1f}"
        )
    print("-" * 88)
    print(f"共 {len(rows)} 项（行星默认 elongation≥15° 为较易观测）")
