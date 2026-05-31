"""系外行星数据（NASA Exoplanet Archive PS 表本地缓存）。"""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any

from .catalog_paths import EXOPLANETS_FULL, EXOPLANETS_SAMPLE
from .data_catalog import _read_json


def _load_bundle() -> dict[str, Any] | None:
    for path in (EXOPLANETS_FULL, EXOPLANETS_SAMPLE):
        data = _read_json(path)
        if data and data.get("records"):
            return data
    return None


def _parse_float(v: Any) -> float | None:
    if v is None or v == "":
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def load_exoplanet_records() -> list[dict[str, Any]]:
    bundle = _load_bundle()
    if not bundle:
        return []
    rows = bundle.get("records", [])
    out: list[dict[str, Any]] = []
    for r in rows:
        dist = _parse_float(r.get("sy_dist"))
        ra = _parse_float(r.get("ra"))
        dec = _parse_float(r.get("dec"))
        out.append({
            "hostname": r.get("hostname", ""),
            "pl_name": r.get("pl_name", ""),
            "discoverymethod": r.get("discoverymethod", ""),
            "pl_orbper": _parse_float(r.get("pl_orbper")),
            "pl_rade": _parse_float(r.get("pl_rade")),
            "pl_bmasse": _parse_float(r.get("pl_bmasse")),
            "pl_eqt": _parse_float(r.get("pl_eqt")),
            "pl_orbsmax": _parse_float(r.get("pl_orbsmax")),
            "ra_deg": ra,
            "dec_deg": dec,
            "sy_dist_pc": dist,
            "sy_dist_ly": dist * 3.26156 if dist is not None else None,
            "st_teff": _parse_float(r.get("st_teff")),
            "st_mass": _parse_float(r.get("st_mass")),
            "tran_flag": int(_parse_float(r.get("tran_flag")) or 0),
            "sy_pnum": _parse_float(r.get("sy_pnum")),
        })
    return out


def catalog_meta() -> dict[str, Any]:
    bundle = _load_bundle()
    if not bundle:
        return {"loaded": False, "count": 0}
    return {
        "loaded": True,
        "source": bundle.get("source", ""),
        "fetched_utc": bundle.get("fetched_utc", ""),
        "count": len(bundle.get("records", [])),
        "note": bundle.get("note", ""),
    }


def filter_exoplanets(
    records: list[dict[str, Any]] | None = None,
    *,
    max_dist_pc: float | None = 20.0,
    tran_only: bool = False,
    min_radius_earth: float | None = None,
    max_radius_earth: float | None = None,
    temp_min_k: float | None = None,
    temp_max_k: float | None = None,
    limit: int = 30,
) -> list[dict[str, Any]]:
    rows = records if records is not None else load_exoplanet_records()
    out: list[dict[str, Any]] = []
    for r in rows:
        if max_dist_pc is not None:
            d = r.get("sy_dist_pc")
            if d is None or d > max_dist_pc:
                continue
        if tran_only and not r.get("tran_flag"):
            continue
        rad = r.get("pl_rade")
        if min_radius_earth is not None and (rad is None or rad < min_radius_earth):
            continue
        if max_radius_earth is not None and (rad is None or rad > max_radius_earth):
            continue
        teq = r.get("pl_eqt")
        if temp_min_k is not None and (teq is None or teq < temp_min_k):
            continue
        if temp_max_k is not None and (teq is None or teq > temp_max_k):
            continue
        out.append(r)
    out.sort(key=lambda x: (x.get("sy_dist_pc") is None, x.get("sy_dist_pc") or 1e9))
    return out[:limit]


def exoplanets_above_horizon(
    when: datetime,
    lat_deg: float,
    lon_deg: float,
    *,
    max_dist_pc: float = 50.0,
    min_alt_deg: float = 0.0,
) -> list[dict[str, Any]]:
    """按宿主星赤经赤纬估算高度（简化，未含自行）。"""
    from .sky_chart import altitude_deg

    rows = filter_exoplanets(max_dist_pc=max_dist_pc, limit=500)
    visible: list[dict[str, Any]] = []
    for r in rows:
        ra, dec = r.get("ra_deg"), r.get("dec_deg")
        if ra is None or dec is None:
            continue
        alt = altitude_deg(ra, dec, when, lat_deg, lon_deg)
        if alt >= min_alt_deg:
            visible.append({**r, "altitude_deg": round(alt, 1)})
    visible.sort(key=lambda x: -x["altitude_deg"])
    return visible


def print_exoplanet_guide(
    *,
    max_dist_pc: float = 30.0,
    habitable: bool = False,
    tran_only: bool = False,
    limit: int = 25,
) -> list[dict[str, Any]]:
    meta = catalog_meta()
    print("=" * 68)
    print("系外行星 · NASA Exoplanet Archive（本地缓存）")
    if meta["loaded"]:
        print(f"  来源: {meta['source']}")
        print(f"  记录: {meta['count']} 颗行星解  ·  采集 {meta.get('fetched_utc', '')[:19]}")
    else:
        print("  （未找到缓存，请运行: python scripts/fetch_catalog_data.py）")
    print("=" * 68)
    if habitable:
        rows = filter_exoplanets(
            max_dist_pc=max_dist_pc,
            min_radius_earth=0.8,
            max_radius_earth=1.8,
            temp_min_k=180,
            temp_max_k=310,
            tran_only=tran_only,
            limit=limit,
        )
        print(f"  筛选: 距离≤{max_dist_pc} pc，半径 0.8–1.8 R⊕，平衡温度 180–310 K")
    else:
        rows = filter_exoplanets(max_dist_pc=max_dist_pc, tran_only=tran_only, limit=limit)
        print(f"  筛选: 距离≤{max_dist_pc} pc" + ("，凌日法" if tran_only else ""))
    print("-" * 68)
    if not rows:
        print("  无匹配记录。")
    else:
        for r in rows:
            dist = r.get("sy_dist_ly")
            dist_s = f"{dist:.1f} ly" if dist is not None else "—"
            rad = r.get("pl_rade")
            rad_s = f"{rad:.2f} R⊕" if rad is not None else "—"
            teq = r.get("pl_eqt")
            teq_s = f"{teq:.0f} K" if teq is not None else "—"
            meth = r.get("discoverymethod") or "—"
            print(
                f"  {r['pl_name']:<22} 宿主 {r['hostname']:<16} "
                f"距 {dist_s:<10}  R {rad_s:<9}  Teq {teq_s:<7}  {meth}"
            )
    print("=" * 68)
    return rows


def summary_counts() -> dict[str, int]:
    rows = load_exoplanet_records()
    hosts = {r["hostname"] for r in rows if r.get("hostname")}
    tran = sum(1 for r in rows if r.get("tran_flag"))
    near = sum(1 for r in rows if r.get("sy_dist_pc") is not None and r["sy_dist_pc"] < 20)
    return {
        "planets": len(rows),
        "hosts": len(hosts),
        "transiting": tran,
        "within_20pc": near,
    }
