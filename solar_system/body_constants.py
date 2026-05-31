"""天体物理常数 — 由 catalog 统一导出。"""

from __future__ import annotations

from .catalog import all_bodies, get_body

AU_KM = 149_597_870.7


def _ring_constants() -> tuple[float, float, float]:
    try:
        from .catalog_csv import load_rings_and_zones
        from .catalog import get_body

        rz = load_rings_and_zones()
        mult = rz["ring_radius_mult"].get("saturn", (1.22, 2.27))
        rec = get_body("saturn")
        tilt = rec.ring_tilt_deg or 26.73
        return float(mult[0]), float(mult[1]), float(tilt)
    except Exception:
        return 1.22, 2.27, 26.73


SATURN_RING_INNER_R, SATURN_RING_OUTER_R, SATURN_RING_TILT_DEG = _ring_constants()

INNER_SYSTEM_BODIES = frozenset({
    "sun", "mercury", "venus", "earth", "moon", "mars",
    "phobos", "deimos",
})

DIAMETER_KM: dict[str, float] = {r.id: r.diameter_km for r in all_bodies()}
SEMI_MAJOR_AU: dict[str, float] = {
    r.id: r.semi_major_au for r in all_bodies() if r.semi_major_au is not None
}
# 兼容旧键名
for r in all_bodies():
    if r.ephemeris_key:
        SEMI_MAJOR_AU[r.ephemeris_key] = r.semi_major_au or SEMI_MAJOR_AU.get(r.id, 0)

ORBIT_REF_ALIASES: dict[str, str] = {
    r.id: r.id for r in all_bodies() if r.body_type in ("planet", "dwarf_planet", "star")
}
ORBIT_REF_ALIASES.update({
    "mars": "mars",
    "jupiter": "jupiter",
    "saturn": "saturn",
    "uranus": "uranus",
    "neptune": "neptune",
    "pluto": "pluto",
    "ceres": "ceres",
})


def orbital_period_days(name: str) -> float:
    key = name
    if name in ORBIT_REF_ALIASES:
        key = ORBIT_REF_ALIASES[name]
    try:
        rec = get_body(key)
        if rec.orbital_period_days is not None:
            return rec.orbital_period_days
    except KeyError:
        pass
    a = SEMI_MAJOR_AU.get(name)
    if a is None:
        return 365.25
    return 365.25 * (a ** 1.5)


def resolve_orbit_ref(ref: str) -> str:
    key = ref.strip().lower()
    if key not in ORBIT_REF_ALIASES:
        known = ", ".join(sorted(ORBIT_REF_ALIASES))
        raise ValueError(f"未知 orbit-ref: {ref}，可选: {known}")
    return ORBIT_REF_ALIASES[key]


def radius_au(name: str) -> float:
    d = DIAMETER_KM.get(name)
    if d is None:
        try:
            d = get_body(name).diameter_km
        except KeyError:
            return 0.0
    return (d / 2.0) / AU_KM
