"""
JPL 开普勒近似行星位置（离线可用）。
支持 catalog 中全部行星、矮行星；卫星由 satellites 模块叠加。
"""

from __future__ import annotations

import math
from datetime import datetime, timezone

import numpy as np

from .catalog import BodyRecord, all_bodies
from .satellites import moon_offset_au

# Table 1 系数: a0, adot, e0, edot, I0, Idot, L0, Ldot, varpi0, varpidot, Omega0, Omegadot
_ELEMENTS: dict[str, tuple[float, ...]] = {
    "mercury": (
        0.38709927, 0.00000037, 0.20563593, 0.00001906, 7.00497902, -0.00594749,
        252.25032350, 149472.67411175, 77.45779628, 0.16047689, 48.33076593, -0.12534081,
    ),
    "venus": (
        0.72333566, 0.00000390, 0.00677672, -0.00004107, 3.39467605, -0.00078890,
        181.97909950, 58517.81538729, 131.60246718, 0.00268329, 76.67984255, -0.27769418,
    ),
    "earth": (
        1.00000261, 0.00000562, 0.01671123, -0.00004392, -0.00001531, -0.01294668,
        100.46457166, 35999.37244981, 102.93768193, 0.32327364, 0.0, 0.0,
    ),
    "mars": (
        1.52371034, 0.00001847, 0.09339410, 0.00007882, 1.84969142, -0.00813131,
        -4.55343205, 19140.30268499, -23.94362959, 0.44441088, 49.55953891, -0.29257343,
    ),
    "jupiter": (
        5.20288700, -0.00011607, 0.04838624, -0.00013253, 1.30439695, -0.00183714,
        34.39644051, 3034.74612775, 14.72847983, 0.21252668, 100.47390909, 0.20469106,
    ),
    "saturn": (
        9.53667594, -0.00125060, 0.05386179, -0.00050991, 2.48599187, 0.00193609,
        49.95424423, 1222.49362201, 92.59887831, -0.41897216, 113.66242448, -0.28867794,
    ),
    "uranus": (
        19.18916464, -0.00196176, 0.04725744, -0.00004397, 0.77263783, -0.00242939,
        313.23810451, 428.48202785, 170.95427630, 0.40805281, 74.01692503, 0.04240589,
    ),
    "neptune": (
        30.06992276, 0.00026291, 0.00859048, 0.00005105, 1.77004347, 0.00035372,
        -55.12002969, 218.45945325, 44.96476227, -0.32241464, 131.78422574, -0.00508664,
    ),
    "pluto": (
        39.48211675, -0.00031596, 0.24882730, 0.00005170, 17.14001206, 0.00004818,
        238.92903833, 145.20780515, 44.96476227, -0.32241464, 110.30393684, -0.01283432,
    ),
    # 矮行星：率取 0，位置为 J2000 附近近似
    "ceres": (
        2.7675, 0.0, 0.0758, 0.0, 10.59, 0.0,
        95.0, 0.78, 73.0, 0.0, 80.4, 0.0,
    ),
    "eris": (
        67.67, 0.0, 0.437, 0.0, 44.04, 0.0,
        204.0, 0.0, 151.0, 0.0, 36.0, 0.0,
    ),
    "haumea": (
        43.13, 0.0, 0.189, 0.0, 28.21, 0.0,
        122.0, 0.0, 240.0, 0.0, 122.0, 0.0,
    ),
    "makemake": (
        45.79, 0.0, 0.159, 0.0, 28.96, 0.0,
        155.0, 0.0, 298.0, 0.0, 79.0, 0.0,
    ),
    # 小行星 / 半人马（J2000 近似，Ldot 度/世纪）
    "vesta": (
        2.362, 0.0, 0.089, 0.0, 7.14, 0.0,
        151.0, 0.27, 150.0, 0.0, 103.9, 0.0,
    ),
    "pallas": (
        2.773, 0.0, 0.231, 0.0, 34.84, 0.0,
        173.0, 0.22, 310.0, 0.0, 173.0, 0.0,
    ),
    "hygiea": (
        3.139, 0.0, 0.117, 0.0, 3.84, 0.0,
        283.0, 0.19, 312.0, 0.0, 283.0, 0.0,
    ),
    "psyche": (
        2.923, 0.0, 0.134, 0.0, 3.10, 0.0,
        229.0, 0.21, 150.0, 0.0, 150.0, 0.0,
    ),
    "eros": (
        1.458, 0.0, 0.223, 0.0, 10.83, 0.0,
        304.0, 0.56, 178.0, 0.0, 304.0, 0.0,
    ),
    "juno": (
        2.670, 0.0, 0.256, 0.0, 12.98, 0.0,
        248.0, 0.23, 248.0, 0.0, 170.0, 0.0,
    ),
    "hektor": (
        5.148, 0.0, 0.123, 0.0, 18.60, 0.0,
        316.0, 0.10, 175.0, 0.0, 316.0, 0.0,
    ),
    "europa_asteroid": (
        3.095, 0.0, 0.101, 0.0, 7.46, 0.0,
        343.0, 0.19, 128.0, 0.0, 128.0, 0.0,
    ),
    "davida": (
        3.164, 0.0, 0.179, 0.0, 15.94, 0.0,
        270.0, 0.19, 270.0, 0.0, 270.0, 0.0,
    ),
    "interamnia": (
        3.062, 0.0, 0.156, 0.0, 17.28, 0.0,
        280.0, 0.19, 280.0, 0.0, 280.0, 0.0,
    ),
    "bennu": (
        1.126, 0.0, 0.204, 0.0, 6.03, 0.0,
        66.0, 0.95, 4.0, 0.0, 66.0, 0.0,
    ),
    "ryugu": (
        1.190, 0.0, 0.190, 0.0, 5.88, 0.0,
        211.0, 0.90, 211.0, 0.0, 73.0, 0.0,
    ),
    "chiron": (
        13.67, 0.0, 0.383, 0.0, 6.93, 0.0,
        209.0, 0.02, 339.0, 0.0, 209.0, 0.0,
    ),
    "pholus": (
        20.47, 0.0, 0.572, 0.0, 24.69, 0.0,
        119.0, 0.01, 119.0, 0.0, 119.0, 0.0,
    ),
    # 远日矮行星
    "sedna": (
        506.0, 0.0, 0.849, 0.0, 11.93, 0.0,
        144.0, 0.0, 311.0, 0.0, 145.0, 0.0,
    ),
    "quaoar": (
        43.40, 0.0, 0.040, 0.0, 8.00, 0.0,
        55.0, 0.0, 55.0, 0.0, 55.0, 0.0,
    ),
    "orcus": (
        39.17, 0.0, 0.227, 0.0, 20.57, 0.0,
        90.0, 0.0, 90.0, 0.0, 90.0, 0.0,
    ),
    "gonggong": (
        66.84, 0.0, 0.503, 0.0, 30.74, 0.0,
        180.0, 0.0, 180.0, 0.0, 180.0, 0.0,
    ),
    "ixion": (
        39.48, 0.0, 0.242, 0.0, 19.58, 0.0,
        85.0, 0.0, 85.0, 0.0, 85.0, 0.0,
    ),
    "varuna": (
        42.90, 0.0, 0.051, 0.0, 17.17, 0.0,
        265.0, 0.0, 265.0, 0.0, 265.0, 0.0,
    ),
    "salacia": (
        42.18, 0.0, 0.109, 0.0, 23.93, 0.0,
        280.0, 0.0, 280.0, 0.0, 280.0, 0.0,
    ),
    "apophis": (
        0.922, 0.0, 0.191, 0.0, 3.33, 0.0,
        250.0, 0.56, 126.0, 0.0, 250.0, 0.0,
    ),
    "toutatis": (
        2.12, 0.0, 0.634, 0.0, 0.45, 0.0,
        130.0, 0.24, 130.0, 0.0, 130.0, 0.0,
    ),
    "didymos": (
        1.644, 0.0, 0.380, 0.0, 3.41, 0.0,
        45.0, 0.43, 45.0, 0.0, 45.0, 0.0,
    ),
    "itokawa": (
        1.324, 0.0, 0.280, 0.0, 1.62, 0.0,
        280.0, 0.48, 280.0, 0.0, 280.0, 0.0,
    ),
    "ida": (
        2.861, 0.0, 0.138, 0.0, 1.14, 0.0,
        200.0, 0.22, 200.0, 0.0, 200.0, 0.0,
    ),
    "gaspra": (
        2.209, 0.0, 0.174, 0.0, 1.14, 0.0,
        310.0, 0.27, 310.0, 0.0, 310.0, 0.0,
    ),
    "mathilde": (
        2.646, 0.0, 0.266, 0.0, 1.57, 0.0,
        330.0, 0.23, 330.0, 0.0, 330.0, 0.0,
    ),
    "lutetia": (
        2.436, 0.0, 0.164, 0.0, 0.25, 0.0,
        80.0, 0.24, 80.0, 0.0, 80.0, 0.0,
    ),
    "achilles": (
        5.197, 0.0, 0.148, 0.0, 10.32, 0.0,
        316.0, 0.10, 316.0, 0.0, 316.0, 0.0,
    ),
    "patroclus": (
        5.215, 0.0, 0.137, 0.0, 22.04, 0.0,
        330.0, 0.10, 330.0, 0.0, 330.0, 0.0,
    ),
    "halley": (
        17.834, 0.0, 0.967, 0.0, 162.26, 0.0,
        88.0, 0.0, 38.0, 0.0, 58.0, 0.0,
    ),
    "churyumov": (
        3.46, 0.0, 0.641, 0.0, 7.04, 0.0,
        120.0, 0.18, 120.0, 0.0, 36.0, 0.0,
    ),
    "encke": (
        2.21, 0.0, 0.847, 0.0, 11.78, 0.0,
        160.0, 0.30, 160.0, 0.0, 160.0, 0.0,
    ),
    "hale_bopp": (
        186.0, 0.0, 0.995, 0.0, 89.4, 0.0,
        280.0, 0.0, 280.0, 0.0, 280.0, 0.0,
    ),
    "wild2": (
        2.45, 0.0, 0.540, 0.0, 3.24, 0.0,
        40.0, 0.24, 40.0, 0.0, 40.0, 0.0,
    ),
    "borrelly": (
        3.61, 0.0, 0.624, 0.0, 30.32, 0.0,
        75.0, 0.22, 75.0, 0.0, 75.0, 0.0,
    ),
    "arrokoth": (
        44.58, 0.0, 0.042, 0.0, 2.45, 0.0,
        90.0, 0.0, 90.0, 0.0, 90.0, 0.0,
    ),
    "varda": (
        39.48, 0.0, 0.140, 0.0, 21.0, 0.0,
        200.0, 0.0, 200.0, 0.0, 200.0, 0.0,
    ),
}

# 历史键名 → 内置表（用户 CSV 可能用更长 id）
_KEPLER_ALIASES: dict[str, str] = {
    "churyumov_gerasimenko": "churyumov",
    "europa_52": "europa_asteroid",
}


def _merge_kepler_csv() -> None:
    try:
        from .catalog_csv import load_kepler_elements_csv

        loaded = load_kepler_elements_csv()
        if loaded:
            _ELEMENTS.update(loaded)
    except Exception:
        pass


_merge_kepler_csv()


def _minimal_kepler_elements(semi_major_au: float, period_days: float) -> tuple[float, ...]:
    """圆轨道近似：无 CSV 时用半长径与周期生成占位根数。"""
    if period_days <= 0:
        period_days = 365.25 * (semi_major_au ** 1.5)
    ldot = 360.0 * (36525.0 / period_days)
    return (
        semi_major_au, 0.0,
        0.05, 0.0,
        1.0, 0.0,
        0.0, ldot,
        0.0, 0.0,
        0.0, 0.0,
    )


def _backfill_kepler_from_catalog() -> None:
    from .catalog import all_bodies

    for rec in all_bodies():
        key = rec.kepler_key
        if not key or key in _ELEMENTS:
            continue
        alias = _KEPLER_ALIASES.get(key)
        if alias and alias in _ELEMENTS:
            continue
        if rec.semi_major_au is None or rec.orbital_period_days is None:
            continue
        _ELEMENTS[key] = _minimal_kepler_elements(
            rec.semi_major_au, rec.orbital_period_days,
        )


_backfill_kepler_from_catalog()


def _julian_ephemeris_date(when: datetime) -> float:
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    else:
        when = when.astimezone(timezone.utc)
    y, m, d = when.year, when.month, when.day
    h = when.hour + when.minute / 60 + when.second / 3600 + when.microsecond / 3.6e9
    if m <= 2:
        y -= 1
        m += 12
    a = int(y / 100)
    b = 2 - a + int(a / 4)
    return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + d + b - 1524.5 + h / 24


def _solve_kepler(M_deg: float, e: float, tol: float = 1e-6) -> float:
    e_star = math.degrees(1) * e
    M = M_deg % 360.0
    if M > 180:
        M -= 360
    if M < -180:
        M += 360
    E = M + e_star * math.sin(math.radians(M))
    for _ in range(30):
        delta_m = M - (E - e_star * math.sin(math.radians(E)))
        delta_e = delta_m / (1 - e * math.cos(math.radians(E)))
        E += delta_e
        if abs(delta_e) <= tol:
            break
    return E


def _helio_ecliptic(kepler_key: str, T: float) -> tuple[float, float, float]:
    key = _KEPLER_ALIASES.get(kepler_key, kepler_key)
    el = _ELEMENTS[key]
    a = el[0] + el[1] * T
    e = el[2] + el[3] * T
    I = el[4] + el[5] * T
    L = el[6] + el[7] * T
    varpi = el[8] + el[9] * T
    Omega = el[10] + el[11] * T
    omega = varpi - Omega
    M = L - varpi
    E = _solve_kepler(M, e)
    Er = math.radians(E)
    xp = a * (math.cos(Er) - e)
    yp = a * math.sqrt(1 - e * e) * math.sin(Er)
    Om, w, inc = map(math.radians, (Omega, omega, I))
    co, so = math.cos(Om), math.sin(Om)
    cw, sw = math.cos(w), math.sin(w)
    ci = math.cos(inc)
    x = (cw * co - sw * so * ci) * xp + (-sw * co - cw * so * ci) * yp
    y = (cw * so + sw * co * ci) * xp + (-sw * so + cw * co * ci) * yp
    z = (sw * math.sin(inc)) * xp + (cw * math.sin(inc)) * yp
    return x, y, z


def _helio_for_record(record: BodyRecord, when: datetime, T: float, cache: dict[str, np.ndarray]) -> np.ndarray:
    if record.body_type == "star":
        return np.zeros(3)
    if record.body_type == "moon":
        parent_id = record.parent_id
        if not parent_id:
            return np.zeros(3)
        parent = _helio_for_id(parent_id, when, T, cache)
        off = moon_offset_au(record, when)
        return parent + np.array(off)
    if record.kepler_key and record.kepler_key in _ELEMENTS:
        pos = np.array(_helio_ecliptic(record.kepler_key, T))
        cache[record.id] = pos
        return pos
    if record.parent_id:
        parent = _helio_for_id(record.parent_id, when, T, cache)
        off = moon_offset_au(record, when)
        return parent + np.array(off)
    return np.array([float("nan"), float("nan"), float("nan")])


def _helio_for_id(body_id: str, when: datetime, T: float, cache: dict[str, np.ndarray]) -> np.ndarray:
    if body_id in cache:
        return cache[body_id]
    from .catalog import get_body
    return _helio_for_record(get_body(body_id), when, T, cache)


def compute_positions(when: datetime) -> list[dict]:
    """计算 catalog 中全部天体的日心位置。"""
    jd = _julian_ephemeris_date(when)
    T = (jd - 2451545.0) / 36525.0
    cache: dict[str, np.ndarray] = {}
    out: list[dict] = []
    for record in all_bodies():
        pos = _helio_for_record(record, when, T, cache)
        x, y, z = map(float, pos)
        dist = float(np.linalg.norm(pos)) if x == x else float("nan")
        out.append({
            "name": record.id,
            "name_zh": record.name_zh,
            "name_en": record.name_en,
            "body_type": record.body_type,
            "parent_id": record.parent_id,
            "x_au": x,
            "y_au": y,
            "z_au": z,
            "distance_au": dist,
            "diameter_km": record.diameter_km,
            "orbital_period_days": record.orbital_period_days,
            "color": record.color,
            "has_rings": record.has_rings,
            "description": record.description,
        })
    return out
