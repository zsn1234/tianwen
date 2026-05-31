"""
太阳系天体完整目录：物理参数、星历键、卫星轨道参数。
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Literal

BodyType = Literal["star", "planet", "dwarf_planet", "moon", "asteroid", "comet"]


@dataclass(frozen=True)
class BodyRecord:
    """单颗天体的静态档案。"""

    id: str
    name_zh: str
    name_en: str
    body_type: BodyType
    parent_id: str | None
    diameter_km: float
    ephemeris_key: str | None  # DE421 键名；None 则用开普勒或卫星公式
    kepler_key: str | None
    semi_major_au: float | None
    orbital_period_days: float | None
    mass_kg: float | None
    color: str
    has_rings: bool = False
    ring_tilt_deg: float | None = None
    # 卫星绕父天体圆轨道（可视化用）
    moon_orbit_au: float | None = None
    moon_period_days: float | None = None
    moon_phase_deg: float = 0.0
    description: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _b(
    id: str,
    name_zh: str,
    name_en: str,
    body_type: BodyType,
    diameter_km: float,
    *,
    parent_id: str | None = None,
    ephemeris_key: str | None = None,
    kepler_key: str | None = None,
    semi_major_au: float | None = None,
    orbital_period_days: float | None = None,
    mass_kg: float | None = None,
    color: str = "#CCCCCC",
    has_rings: bool = False,
    ring_tilt_deg: float | None = None,
    moon_orbit_au: float | None = None,
    moon_period_days: float | None = None,
    moon_phase_deg: float = 0.0,
    description: str = "",
) -> BodyRecord:
    return BodyRecord(
        id=id,
        name_zh=name_zh,
        name_en=name_en,
        body_type=body_type,
        parent_id=parent_id,
        diameter_km=diameter_km,
        ephemeris_key=ephemeris_key,
        kepler_key=kepler_key,
        semi_major_au=semi_major_au,
        orbital_period_days=orbital_period_days,
        mass_kg=mass_kg,
        color=color,
        has_rings=has_rings,
        ring_tilt_deg=ring_tilt_deg,
        moon_orbit_au=moon_orbit_au,
        moon_period_days=moon_period_days,
        moon_phase_deg=moon_phase_deg,
        description=description,
    )


# 按日心距离大致排序；卫星列在父天体之后
CATALOG: tuple[BodyRecord, ...] = (
    _b(
        "sun", "太阳", "Sun", "star", 1_392_700,
        ephemeris_key="sun", kepler_key=None,
        mass_kg=1.989e30, color="#FDB813",
        description="G型主序星，太阳系中心",
    ),
    _b(
        "mercury", "水星", "Mercury", "planet", 4_879,
        ephemeris_key="mercury", kepler_key="mercury",
        semi_major_au=0.387, orbital_period_days=88.0,
        mass_kg=3.30e23, color="#B5B5B5",
        description="最靠近太阳的行星，无大气",
    ),
    _b(
        "venus", "金星", "Venus", "planet", 12_104,
        ephemeris_key="venus", kepler_key="venus",
        semi_major_au=0.723, orbital_period_days=225.0,
        mass_kg=4.87e24, color="#E8CDA0",
        description="厚二氧化碳大气，强烈温室效应",
    ),
    _b(
        "earth", "地球", "Earth", "planet", 12_742,
        ephemeris_key="earth", kepler_key="earth",
        semi_major_au=1.0, orbital_period_days=365.25,
        mass_kg=5.97e24, color="#4F8FF7",
        description="已知唯一存在生命的行星",
    ),
    _b(
        "moon", "月球", "Moon", "moon", 3_474,
        parent_id="earth", ephemeris_key="moon", kepler_key=None,
        moon_orbit_au=0.00257, moon_period_days=27.32, moon_phase_deg=218.32,
        mass_kg=7.35e22, color="#C0C0C0",
        description="地球天然卫星",
    ),
    _b(
        "mars", "火星", "Mars", "planet", 6_779,
        ephemeris_key="mars barycenter", kepler_key="mars",
        semi_major_au=1.524, orbital_period_days=687.0,
        mass_kg=6.42e23, color="#E27B58",
        description="红色行星，曾有液态水痕迹",
    ),
    _b(
        "phobos", "火卫一 福波斯", "Phobos", "moon", 22.4,
        parent_id="mars", kepler_key="mars",
        moon_orbit_au=9.376e-6, moon_period_days=0.319, color="#AA9988",
        description="火星内侧卫星，趋近碎裂",
    ),
    _b(
        "deimos", "火卫二 得摩斯", "Deimos", "moon", 12.4,
        parent_id="mars", kepler_key="mars",
        moon_orbit_au=2.346e-5, moon_period_days=1.263, moon_phase_deg=90.0, color="#998877",
        description="火星外侧小卫星",
    ),
    _b(
        "ceres", "谷神星", "Ceres", "dwarf_planet", 939.4,
        kepler_key="ceres", semi_major_au=2.767, orbital_period_days=1683.0,
        mass_kg=9.38e20, color="#B8A898",
        description="小行星带最大天体，矮行星",
    ),
    _b(
        "jupiter", "木星", "Jupiter", "planet", 139_820,
        ephemeris_key="jupiter barycenter", kepler_key="jupiter",
        semi_major_au=5.203, orbital_period_days=4333.0,
        mass_kg=1.90e27, color="#C88B5A",
        description="最大行星，气态巨行星",
    ),
    _b(
        "io", "木卫一 伊奥", "Io", "moon", 3_643,
        parent_id="jupiter", kepler_key="jupiter",
        moon_orbit_au=0.00282, moon_period_days=1.769, color="#F4D03F",
        description="火山活动最活跃的卫星",
    ),
    _b(
        "europa", "木卫二 欧罗巴", "Europa", "moon", 3_122,
        parent_id="jupiter", kepler_key="jupiter",
        moon_orbit_au=0.00449, moon_period_days=3.551, moon_phase_deg=90.0, color="#D5E8F0",
        description="冰壳下可能存在海洋",
    ),
    _b(
        "ganymede", "木卫三 盖尼米得", "Ganymede", "moon", 5_268,
        parent_id="jupiter", kepler_key="jupiter",
        moon_orbit_au=0.00716, moon_period_days=7.155, moon_phase_deg=180.0, color="#C9B8A8",
        description="太阳系最大卫星",
    ),
    _b(
        "callisto", "木卫四 卡利斯托", "Callisto", "moon", 4_821,
        parent_id="jupiter", kepler_key="jupiter",
        moon_orbit_au=0.01259, moon_period_days=16.689, moon_phase_deg=270.0, color="#8B8378",
        description="布满撞击坑的古老卫星",
    ),
    _b(
        "saturn", "土星", "Saturn", "planet", 116_460,
        ephemeris_key="saturn barycenter", kepler_key="saturn",
        semi_major_au=9.537, orbital_period_days=10759.0,
        mass_kg=5.68e26, color="#E8D5A3", has_rings=True, ring_tilt_deg=26.73,
        description="以光环著称的气态巨行星",
    ),
    _b(
        "mimas", "土卫一 弥玛斯", "Mimas", "moon", 396,
        parent_id="saturn", kepler_key="saturn",
        moon_orbit_au=0.00124, moon_period_days=0.942, color="#DDDDDD",
        description='"死星"外形著称',
    ),
    _b(
        "enceladus", "土卫二 恩克拉多斯", "Enceladus", "moon", 504,
        parent_id="saturn", kepler_key="saturn",
        moon_orbit_au=0.00159, moon_period_days=1.370, moon_phase_deg=120.0, color="#FFFFFF",
        description="冰火山喷发，可能宜居",
    ),
    _b(
        "titan", "土卫六 泰坦", "Titan", "moon", 5_151,
        parent_id="saturn", kepler_key="saturn",
        moon_orbit_au=0.00817, moon_period_days=15.945, moon_phase_deg=200.0, color="#D4A574",
        description="拥有浓厚大气层的卫星",
    ),
    _b(
        "iapetus", "土卫八 伊阿珀托斯", "Iapetus", "moon", 1_470,
        parent_id="saturn", kepler_key="saturn",
        moon_orbit_au=0.02378, moon_period_days=79.321, color="#CFC4B0",
        description="明暗半球对比极强",
    ),
    _b(
        "uranus", "天王星", "Uranus", "planet", 50_724,
        ephemeris_key="uranus barycenter", kepler_key="uranus",
        semi_major_au=19.19, orbital_period_days=30687.0,
        mass_kg=8.68e25, color="#7DE8E8", has_rings=True, ring_tilt_deg=97.77,
        description="自转轴近乎躺倒的冰巨行星",
    ),
    _b(
        "titania", "天卫三 泰坦尼亚", "Titania", "moon", 1_578,
        parent_id="uranus", kepler_key="uranus",
        moon_orbit_au=0.00292, moon_period_days=8.706, color="#B0B0B0",
        description="天王星最大卫星",
    ),
    _b(
        "oberon", "天卫四 奥伯龙", "Oberon", "moon", 1_523,
        parent_id="uranus", kepler_key="uranus",
        moon_orbit_au=0.00383, moon_period_days=13.463, moon_phase_deg=180.0, color="#A0A0A0",
        description="天王星外侧大卫星",
    ),
    _b(
        "neptune", "海王星", "Neptune", "planet", 49_244,
        ephemeris_key="neptune barycenter", kepler_key="neptune",
        semi_major_au=30.07, orbital_period_days=60190.0,
        mass_kg=1.02e26, color="#3B5BDB", has_rings=True, ring_tilt_deg=28.32,
        description="最外侧巨行星，强风",
    ),
    _b(
        "triton", "海卫一 特里同", "Triton", "moon", 2_706,
        parent_id="neptune", kepler_key="neptune",
        moon_orbit_au=0.00237, moon_period_days=-5.877, color="#E8E8FF",
        description="逆行轨道，可能俘获自柯伊伯带",
    ),
    _b(
        "pluto", "冥王星", "Pluto", "dwarf_planet", 2_376,
        ephemeris_key="pluto barycenter", kepler_key="pluto",
        semi_major_au=39.48, orbital_period_days=90560.0,
        mass_kg=1.31e22, color="#C9B8A8",
        description="柯伊伯带著名矮行星",
    ),
    _b(
        "charon", "冥卫一 卡戎", "Charon", "moon", 1_212,
        parent_id="pluto", kepler_key="pluto",
        moon_orbit_au=0.000131, moon_period_days=6.387, color="#AAAAAA",
        description="与冥王星组成双矮行星系统",
    ),
    _b(
        "haumea", "妊神星", "Haumea", "dwarf_planet", 1_632,
        kepler_key="haumea", semi_major_au=43.13, orbital_period_days=103410.0,
        color="#DDDDDD", description="椭球形高速自转矮行星",
    ),
    _b(
        "makemake", "鸟神星", "Makemake", "dwarf_planet", 1_430,
        kepler_key="makemake", semi_major_au=45.79, orbital_period_days=112897.0,
        color="#CCCCCC", description="柯伊伯带红色矮行星",
    ),
    _b(
        "eris", "阋神星", "Eris", "dwarf_planet", 2_326,
        kepler_key="eris", semi_major_au=67.67, orbital_period_days=204890.0,
        color="#EEEEEE", description="质量接近冥王星的远日矮行星",
    ),
)

from .catalog_extra import EXTRA_BODIES  # noqa: E402
from .catalog_extra2 import EXTRA_BODIES_2  # noqa: E402
from .catalog_extra3 import EXTRA_BODIES_3  # noqa: E402

_BUILTIN_CATALOG: tuple[BodyRecord, ...] = (
    CATALOG + EXTRA_BODIES + EXTRA_BODIES_2 + EXTRA_BODIES_3
)


def _resolve_catalog() -> tuple[BodyRecord, ...]:
    try:
        from .catalog_csv import csv_catalog_available, load_catalog_from_csv

        if csv_catalog_available():
            return load_catalog_from_csv()
    except Exception:
        pass
    return _BUILTIN_CATALOG


CATALOG: tuple[BodyRecord, ...] = _resolve_catalog()

_BY_ID: dict[str, BodyRecord] = {r.id: r for r in CATALOG}
_BY_EPHEMERIS: dict[str, BodyRecord] = {
    r.ephemeris_key: r for r in CATALOG if r.ephemeris_key
}


def all_bodies() -> tuple[BodyRecord, ...]:
    return CATALOG


def get_body(body_id: str) -> BodyRecord:
    if body_id not in _BY_ID:
        raise KeyError(f"未知天体 id: {body_id}")
    return _BY_ID[body_id]


def ephemeris_bodies() -> list[BodyRecord]:
    """直接有 DE421 星历键的天体（恒星/行星/部分矮行星）。"""
    return [r for r in CATALOG if r.ephemeris_key and r.body_type != "moon"]


def ordered_for_display() -> list[BodyRecord]:
    """按父子关系深度优先排列（卫星紧跟父天体）。"""
    idx = {r.id: i for i, r in enumerate(CATALOG)}
    children: dict[str | None, list[BodyRecord]] = {}
    for r in CATALOG:
        children.setdefault(r.parent_id, []).append(r)
    for lst in children.values():
        lst.sort(key=lambda r: idx[r.id])

    order: list[BodyRecord] = []

    def walk(parent_id: str | None) -> None:
        for r in children.get(parent_id, []):
            order.append(r)
            walk(r.id)

    walk(None)
    return order


def bodies_by_type(body_type: BodyType) -> list[BodyRecord]:
    return [r for r in CATALOG if r.body_type == body_type]


def catalog_summary() -> dict[str, int]:
    from collections import Counter
    c = Counter(r.body_type for r in CATALOG)
    return dict(c)
