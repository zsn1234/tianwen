"""银河系视图：邻近恒星、系外行星、本星系群等真实坐标天体。"""

from __future__ import annotations

import math
import re
from typing import Any

from .cosmic import LOCAL_GALAXIES, SOLAR_NEARBY_GALAXIES
from .exoplanets import load_exoplanet_records
from .galaxy_catalog import GalaxyBody
from .milky_way import equatorial_to_galactic, equatorial_to_helio_kly, ly_to_kly
from .nearby_stars_data import gaia_display_name, load_gaia_nearby_records, nearby_stars_for_display

_REALM_CATEGORY = {
    "nearby_star": "nearby_star",
    "exoplanet": "exoplanet",
    "local_galaxy": "local_galaxy",
}

_CATEGORY_ZH = {
    "nearby_star": "邻近恒星",
    "exoplanet": "系外行星",
    "local_galaxy": "本星系群星系",
}


def _body_from_equatorial(
    *,
    uid: str,
    name_zh: str,
    category: str,
    realm: str,
    ra_deg: float,
    dec_deg: float,
    distance_kly: float,
    notes: str,
    messier: int | None = None,
    extra: dict[str, Any] | None = None,
) -> GalaxyBody:
    l_deg, b_deg = equatorial_to_galactic(ra_deg, dec_deg)
    x, y, z = equatorial_to_helio_kly(ra_deg, dec_deg, distance_kly)
    gb = GalaxyBody(
        id=uid,
        name_zh=name_zh,
        category=category,
        l_deg=l_deg,
        b_deg=b_deg,
        d_kly=distance_kly,
        x_kly=x,
        y_kly=y,
        z_kly=z,
        messier=messier,
        notes=notes,
        realm=realm,
    )
    if extra:
        # frozen dataclass - rebuild if needed; use notes only for simplicity
        pass
    return gb


def _nearby_position_key(ra_deg: float, dec_deg: float, dist_ly: float) -> tuple[float, float, float]:
    return (round(ra_deg, 2), round(dec_deg, 2), round(dist_ly, 2))


def build_nearby_star_bodies() -> list[GalaxyBody]:
    """Gaia / 静态表邻近恒星，真实赤经赤纬 + 距离。"""
    bodies: list[GalaxyBody] = []
    seen: set[str] = set()
    seen_pos: set[tuple[float, float, float]] = set()
    rows = load_gaia_nearby_records()
    if rows:
        for r in rows:
            plx = r.get("parallax")
            ra, dec = r.get("ra"), r.get("dec")
            if plx is None or ra is None or dec is None:
                continue
            try:
                dist_ly = 1000.0 / float(plx) * 3.26156
                ra_f, dec_f = float(ra), float(dec)
            except (TypeError, ValueError):
                continue
            if dist_ly <= 0 or dist_ly > 500:
                continue
            sid = r.get("source_id", len(bodies))
            uid = f"near_{sid}"
            if uid in seen:
                continue
            pos_key = _nearby_position_key(ra_f, dec_f, dist_ly)
            if pos_key in seen_pos:
                continue
            seen.add(uid)
            seen_pos.add(pos_key)
            name = gaia_display_name(r)
            d_kly = ly_to_kly(dist_ly)
            bodies.append(_body_from_equatorial(
                uid=uid,
                name_zh=name,
                category="nearby_star",
                realm="nearby_star",
                ra_deg=ra_f,
                dec_deg=dec_f,
                distance_kly=d_kly,
                notes=(
                    f"Gaia DR3 邻近恒星，距离约 {dist_ly:.2f} ly（{d_kly:.5f} kly）。"
                    f"赤经 {ra_f:.3f}° 赤纬 {dec_f:.3f}°。"
                ),
            ))
    for star in nearby_stars_for_display():
        key = star.name_zh
        if any(b.name_zh == key for b in bodies):
            continue
        pos_key = _nearby_position_key(star.ra_deg, star.dec_deg, star.distance_ly)
        if pos_key in seen_pos:
            continue
        uid = "near_" + re.sub(r"\W+", "_", key)
        if uid in seen:
            continue
        seen.add(uid)
        seen_pos.add(pos_key)
        d_kly = ly_to_kly(star.distance_ly)
        bodies.append(_body_from_equatorial(
            uid=uid,
            name_zh=star.name_zh,
            category="nearby_star",
            realm="nearby_star",
            ra_deg=star.ra_deg,
            dec_deg=star.dec_deg,
            distance_kly=d_kly,
            notes=f"邻近恒星，距离约 {star.distance_ly:.2f} ly。",
        ))
    return bodies


def build_exoplanet_bodies(
    *,
    max_dist_pc: float = 30.0,
    limit: int = 400,
) -> list[GalaxyBody]:
    """系外行星：NASA PS 表，按宿主恒星去重 + 行星档案。"""
    records = load_exoplanet_records()
    if not records:
        return []
    hosts: dict[str, dict[str, Any]] = {}
    planets_by_host: dict[str, list[dict[str, Any]]] = {}
    for r in records:
        dist_pc = r.get("sy_dist_pc")
        ra, dec = r.get("ra_deg"), r.get("dec_deg")
        if dist_pc is None or ra is None or dec is None:
            continue
        if dist_pc > max_dist_pc:
            continue
        host = (r.get("hostname") or "").strip() or "unknown"
        planets_by_host.setdefault(host, []).append(r)
        if host not in hosts or dist_pc < (hosts[host].get("sy_dist_pc") or 1e9):
            hosts[host] = r

    bodies: list[GalaxyBody] = []
    for host, hr in sorted(hosts.items(), key=lambda t: t[1].get("sy_dist_pc") or 1e9):
        if len(bodies) >= limit:
            break
        dist_pc = hr["sy_dist_pc"]
        dist_ly = dist_pc * 3.26156
        d_kly = ly_to_kly(dist_ly)
        pls = planets_by_host.get(host, [])
        pl_names = ", ".join(p["pl_name"] for p in pls[:6] if p.get("pl_name"))
        if len(pls) > 6:
            pl_names += f" 等{len(pls)}颗"
        uid = "exo_" + re.sub(r"\W+", "_", host)[:48]
        bodies.append(_body_from_equatorial(
            uid=uid,
            name_zh=f"{host}",
            category="exoplanet",
            realm="exoplanet",
            ra_deg=float(hr["ra_deg"]),
            dec_deg=float(hr["dec_deg"]),
            distance_kly=d_kly,
            notes=(
                f"系外行星系统，距太阳约 {dist_ly:.1f} ly（{dist_pc:.1f} pc）。"
                f"行星: {pl_names or '—'}。"
            ),
        ))
    return bodies


def build_solar_nearby_galaxy_bodies() -> list[GalaxyBody]:
    """太阳系视图：5 个最近伴星系（LOD 远景小球）。"""
    bodies: list[GalaxyBody] = []
    for gal in SOLAR_NEARBY_GALAXIES:
        if gal.distance_ly <= 0:
            continue
        d_kly = ly_to_kly(gal.distance_ly)
        uid = "lg_" + re.sub(r"\W+", "_", gal.name_zh)
        bodies.append(
            _body_from_equatorial(
                uid=uid,
                name_zh=gal.name_zh,
                category="local_galaxy",
                realm="local_galaxy",
                ra_deg=gal.ra_deg,
                dec_deg=gal.dec_deg,
                distance_kly=d_kly,
                notes=(
                    f"本星系群成员，距太阳约 {gal.distance_ly:,.0f} ly（{d_kly:.2f} kly）。"
                    " 远景为示意小球，选中并飞向该星系后显示名称与示意球面。"
                ),
            )
        )
    return bodies


def build_local_group_bodies() -> list[GalaxyBody]:
    """本星系群主要成员（真实距离与方向）。"""
    bodies: list[GalaxyBody] = []
    for gal in LOCAL_GALAXIES:
        if gal.distance_ly <= 0:
            continue
        d_kly = ly_to_kly(gal.distance_ly)
        uid = "lg_" + re.sub(r"\W+", "_", gal.name_zh)
        bodies.append(_body_from_equatorial(
            uid=uid,
            name_zh=gal.name_zh,
            category="local_galaxy",
            realm="local_galaxy",
            ra_deg=gal.ra_deg,
            dec_deg=gal.dec_deg,
            distance_kly=d_kly,
            notes=f"本星系群成员，距离约 {gal.distance_ly:,.0f} ly（{d_kly:.1f} kly）。",
        ))
    return bodies


_EXTENDED_CACHE: dict[str, list[GalaxyBody]] = {}


def invalidate_extended_body_cache() -> None:
    _EXTENDED_CACHE.clear()


def build_all_extended_bodies(
    *,
    include_nearby: bool = True,
    include_exoplanets: bool = True,
    include_local_group: bool = False,
    include_nearby_galaxies: bool = False,
    exoplanet_max_dist_pc: float = 30.0,
    exoplanet_limit: int = 200,
) -> list[GalaxyBody]:
    key = (
        f"{include_nearby}|{include_exoplanets}|{include_local_group}|"
        f"{include_nearby_galaxies}|"
        f"{exoplanet_max_dist_pc:.1f}|{exoplanet_limit}"
    )
    if key not in _EXTENDED_CACHE:
        out: list[GalaxyBody] = []
        if include_nearby:
            out.extend(build_nearby_star_bodies())
        if include_exoplanets:
            out.extend(build_exoplanet_bodies(
                max_dist_pc=exoplanet_max_dist_pc,
                limit=exoplanet_limit,
            ))
        if include_local_group:
            out.extend(build_local_group_bodies())
        if include_nearby_galaxies:
            out.extend(build_solar_nearby_galaxy_bodies())
        _EXTENDED_CACHE[key] = out
    return _EXTENDED_CACHE[key]
