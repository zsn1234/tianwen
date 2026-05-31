"""
从用户维护的 CSV 加载太阳系目录（bodies.csv + moons.csv）。

查找顺序：data/catalog/ → 项目根目录。
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Literal

from .catalog import BodyRecord, BodyType
from .catalog_paths import (
    BODIES_CSV,
    CSV_CATALOG_DIR,
    KEPLER_ELEMENTS_CSV,
    MOONS_CSV,
    RINGS_AND_ZONES_CSV,
)

BodyTypeStr = Literal["star", "planet", "dwarf_planet", "moon", "asteroid", "comet"]


def _parse_bool(s: str) -> bool:
    return str(s).strip().lower() in ("true", "1", "yes", "y")


def _opt_float(s: str) -> float | None:
    s = (s or "").strip()
    if not s:
        return None
    return float(s)


def _opt_str(s: str) -> str | None:
    s = (s or "").strip()
    return s or None


def _row_body(row: dict[str, str], *, body_type: BodyTypeStr) -> BodyRecord:
    parent = _opt_str(row.get("parent_id", ""))
    return BodyRecord(
        id=row["id"].strip(),
        name_zh=row["name_zh"].strip(),
        name_en=row["name_en"].strip(),
        body_type=body_type,
        parent_id=parent,
        diameter_km=float(row["diameter_km"]),
        ephemeris_key=_opt_str(row.get("ephemeris_key", "")),
        kepler_key=_opt_str(row.get("kepler_key", "")),
        semi_major_au=_opt_float(row.get("semi_major_au", "")),
        orbital_period_days=_opt_float(row.get("orbital_period_days", "")),
        mass_kg=_opt_float(row.get("mass_kg", "")),
        color=(row.get("color") or "#CCCCCC").strip(),
        has_rings=_parse_bool(row.get("has_rings", "false")),
        ring_tilt_deg=_opt_float(row.get("ring_tilt_deg", "")),
        moon_orbit_au=_opt_float(row.get("moon_orbit_au", "")),
        moon_period_days=_opt_float(row.get("moon_period_days", "")),
        moon_phase_deg=float(row.get("moon_phase_deg") or 0),
        description=(row.get("description") or "").strip(),
    )


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def csv_catalog_available() -> bool:
    return BODIES_CSV.is_file() and MOONS_CSV.is_file()


def load_bodies_csv(path: Path | None = None) -> list[BodyRecord]:
    p = path or BODIES_CSV
    out: list[BodyRecord] = []
    for row in _read_csv(p):
        bt = row["body_type"].strip()  # type: ignore[arg-type]
        if bt == "moon":
            continue
        out.append(_row_body(row, body_type=bt))  # type: ignore[arg-type]
    return out


def load_moons_csv(path: Path | None = None) -> list[BodyRecord]:
    p = path or MOONS_CSV
    out: list[BodyRecord] = []
    for row in _read_csv(p):
        out.append(
            BodyRecord(
                id=row["id"].strip(),
                name_zh=row["name_zh"].strip(),
                name_en=row["name_en"].strip(),
                body_type="moon",
                parent_id=row["parent_id"].strip(),
                diameter_km=float(row["diameter_km"]),
                ephemeris_key=None,
                kepler_key=row["parent_id"].strip(),
                semi_major_au=None,
                orbital_period_days=None,
                mass_kg=None,
                color=(row.get("color") or "#CCCCCC").strip(),
                has_rings=False,
                ring_tilt_deg=None,
                moon_orbit_au=float(row["moon_orbit_au"]),
                moon_period_days=float(row["moon_period_days"]),
                moon_phase_deg=float(row.get("moon_phase_deg") or 0),
                description=(row.get("description") or "").strip(),
            )
        )
    return out


def load_catalog_from_csv() -> tuple[BodyRecord, ...]:
    """合并 bodies + moons，按 bodies 顺序后接卫星。"""
    primaries = load_bodies_csv()
    moons = load_moons_csv()
    by_parent: dict[str, list[BodyRecord]] = {}
    for m in moons:
        by_parent.setdefault(m.parent_id or "", []).append(m)

    order: list[BodyRecord] = []
    for b in primaries:
        order.append(b)
        order.extend(by_parent.pop(b.id, []))
    for leftover in by_parent.values():
        order.extend(leftover)
    return tuple(order)


def load_kepler_elements_csv(path: Path | None = None) -> dict[str, tuple[float, ...]]:
    """读取 kepler_elements.csv → jpl_approx 用的 12 元组。"""
    p = path or KEPLER_ELEMENTS_CSV
    if not p.is_file():
        return {}
    out: dict[str, tuple[float, ...]] = {}
    for row in _read_csv(p):
        key = row["kepler_key"].strip()
        out[key] = tuple(float(row[k]) for k in (
            "a0", "adot", "e0", "edot", "I0", "Idot",
            "L0", "Ldot", "varpi0", "varpidot", "Omega0", "Omegadot",
        ))
    return out


def _parse_rings_zones_line(parts: list[str]) -> dict[str, Any] | None:
    if not parts or parts[0].startswith("#"):
        return None
    kind = parts[0].strip()
    if kind == "zone" and len(parts) >= 5:
        return {
            "kind": "zone",
            "name": parts[1],
            "inner_au": float(parts[2]),
            "outer_au": float(parts[3]),
            "color": parts[4],
            "description": parts[5] if len(parts) > 5 else "",
        }
    def _is_num(s: str) -> bool:
        try:
            float(s)
            return True
        except ValueError:
            return False

    if kind in ("jupiter", "saturn", "uranus", "neptune", "haumea") and len(parts) >= 3:
        if len(parts) == 3 and _is_num(parts[1]) and _is_num(parts[2]):
            return {
                "kind": "ring_radius_mult",
                "planet_id": kind,
                "inner_r": float(parts[1]),
                "outer_r": float(parts[2]),
            }
        if len(parts) >= 6:
            return {
                "kind": "ring",
                "planet_id": kind,
                "ring_name": parts[1],
                "inner_radius_km": float(parts[2]) if parts[2] else None,
                "outer_radius_km": float(parts[3]) if parts[3] else None,
                "tilt_deg": float(parts[4]),
                "color": parts[5],
                "note": parts[6] if len(parts) > 6 else "",
            }
    return None


def load_rings_and_zones(path: Path | None = None) -> dict[str, Any]:
    p = path or RINGS_AND_ZONES_CSV
    rings: list[dict[str, Any]] = []
    zones: list[dict[str, Any]] = []
    ring_radius_mult: dict[str, tuple[float, float]] = {}
    if not p.is_file():
        return {"rings": rings, "zones": zones, "ring_radius_mult": ring_radius_mult}
    for raw in p.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = [x.strip() for x in line.split(",")]
        rec = _parse_rings_zones_line(parts)
        if rec is None:
            continue
        if rec["kind"] == "ring":
            rings.append(rec)
        elif rec["kind"] == "zone":
            zones.append(rec)
        elif rec["kind"] == "ring_radius_mult":
            ring_radius_mult[rec["planet_id"]] = (rec["inner_r"], rec["outer_r"])
    return {
        "rings": rings,
        "zones": zones,
        "ring_radius_mult": ring_radius_mult,
    }


def catalog_csv_summary() -> dict[str, Any]:
    if not csv_catalog_available():
        return {"available": False, "dir": str(CSV_CATALOG_DIR)}
    bodies = load_catalog_from_csv()
    from collections import Counter
    c = Counter(b.body_type for b in bodies)
    kepler_n = len(load_kepler_elements_csv())
    rz = load_rings_and_zones()
    return {
        "available": True,
        "dir": str(CSV_CATALOG_DIR),
        "bodies_csv": str(BODIES_CSV),
        "total": len(bodies),
        "by_type": dict(c),
        "kepler_rows": kepler_n,
        "planet_rings": len(rz["rings"]),
        "zones": len(rz["zones"]),
    }
