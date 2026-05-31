"""著名深空天体（静态星表）与当晚观测推荐。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING

from .sky_chart import altitude_deg, lst_deg

if TYPE_CHECKING:
    from .model import SolarSystemModel


Gear = str  # eye | binocular | telescope

GEAR_ZH: dict[str, str] = {
    "eye": "肉眼",
    "binocular": "双筒镜",
    "telescope": "望远镜",
}

GEAR_RANK: dict[str, int] = {"eye": 0, "binocular": 1, "telescope": 2}


@dataclass(frozen=True)
class DeepSkyTarget:
    id: str
    name_zh: str
    name_en: str
    ra_deg: float
    dec_deg: float
    obj_type: str
    magnitude: float
    min_bortle: int
    best_months: tuple[int, ...]
    description: str
    gear: Gear = "binocular"
    messier: int | None = None


# 精选梅西耶 / 常用目视目标（J2000 近似）
DEEP_SKY_TARGETS: tuple[DeepSkyTarget, ...] = (
    DeepSkyTarget("m31", "仙女座星系", "M31", 10.68, 41.27, "星系", 3.4, 4, (9, 10, 11), "北半球秋季旗舰，肉眼暗雾状", "eye", 31),
    DeepSkyTarget("m45", "昴星团", "M45", 56.75, 24.12, "星团", 1.6, 7, (11, 12, 1, 2, 3), "冬季最易辨认的疏散星团", "eye", 45),
    DeepSkyTarget("m42", "猎户大星云", "M42", 83.82, -5.39, "星云", 4.0, 5, (12, 1, 2), "冬季猎户座「宝剑」中", "binocular", 42),
    DeepSkyTarget("m44", "鬼星团", "M44", 130.08, 19.68, "星团", 3.7, 5, (2, 3, 4), "巨蟹座裸眼可见星团", "eye", 44),
    DeepSkyTarget("m7", "托勒密星团", "M7", 268.46, -34.80, "星团", 3.3, 5, (6, 7, 8), "天蝎座尾部，夏季银河旁"),
    DeepSkyTarget("m6", "蝴蝶星团", "M6", 265.00, -32.25, "星团", 4.2, 5, (6, 7, 8), "M7 附近"),
    DeepSkyTarget("m8", "礁湖星云", "M8", 270.62, -24.38, "星云", 5.8, 4, (6, 7, 8), "双筒镜可见发光星云"),
    DeepSkyTarget("m20", "三叶星云", "M20", 270.90, -23.03, "星云", 6.3, 3, (7, 8), "拍摄经典，目视较难"),
    DeepSkyTarget("m22", "人马座球状星团", "M22", 279.09, -23.90, "球状星团", 5.1, 5, (6, 7, 8), "北半球低纬度夏季壮观"),
    DeepSkyTarget("m13", "武仙座球状星团", "M13", 250.42, 36.46, "球状星团", 5.8, 5, (5, 6, 7, 8), "北半球最亮球状星团之一"),
    DeepSkyTarget("m57", "环状星云", "M57", 283.40, 33.03, "行星状星云", 8.8, 4, (6, 7, 8, 9), "小型烟圈状，需望远镜"),
    DeepSkyTarget("m27", "哑铃星云", "M27", 299.90, 22.72, "行星状星云", 7.4, 4, (7, 8, 9), "夏季天鹅座附近"),
    DeepSkyTarget("m51", "涡状星系", "M51", 202.47, 47.20, "星系", 8.4, 3, (4, 5, 6), "面对面旋涡星系"),
    DeepSkyTarget("m101", "风车星系", "M101", 210.80, 54.35, "星系", 7.9, 3, (4, 5, 6), "大视场拍摄目标"),
    DeepSkyTarget("m81", "波德星系", "M81", 148.89, 69.07, "星系", 6.9, 4, (2, 3, 4), "北天星系对之一"),
    DeepSkyTarget("m82", "雪茄星系", "M82", 148.97, 69.68, "星系", 8.4, 4, (2, 3, 4), "与 M81 同框"),
    DeepSkyTarget("m104", "草帽星系", "M104", 189.99, -11.62, "星系", 8.0, 4, (4, 5), "侧向星系，需黑暗天空"),
    DeepSkyTarget("m97", "猫头鹰星云", "M97", 168.70, 55.02, "行星状星云", 9.9, 3, (1, 2, 3, 4), "小型行星状星云"),
    DeepSkyTarget("m1", "蟹状星云", "M1", 83.63, 22.01, "星云", 8.4, 5, (12, 1), "超新星遗迹，冬季"),
    DeepSkyTarget("mizar", "开阳双星", "Mizar", 200.98, 54.93, "双星", 2.2, 7, (3, 4, 5, 6), "北斗柄部，目视分双"),
    DeepSkyTarget("albireo", "阿尔比雷奥", "Albireo", 292.68, 27.96, "双星", 3.1, 6, (6, 7, 8, 9), "天鹅座 β，橙蓝配色双星"),
    DeepSkyTarget("double_cluster", "英仙双星团", "NGC869/884", 34.75, 57.13, "星团", 4.3, 5, (10, 11, 12), "秋季双筒镜经典"),
    DeepSkyTarget("northamerica", "北美星云", "NGC7000", 314.75, 44.35, "星云", 4.0, 3, (6, 7, 8), "夏季银河旁，窄带摄影"),
    DeepSkyTarget("veil", "面纱星云", "Veil", 312.75, 38.78, "星云", 7.0, 2, (7, 8, 9), "超新星遗迹，需滤镜/OIII"),
    DeepSkyTarget("pleiades_neb", "昴宿增反射", "Maia Neb", 56.70, 24.11, "星云", 5.0, 5, (11, 12, 1), "昴星团周围", "telescope", None),
)

from .deep_sky_extra import EXTRA_DEEP_SKY
from .messier_bulk import MESSIER_BULK

DEEP_SKY_TARGETS = DEEP_SKY_TARGETS + EXTRA_DEEP_SKY + MESSIER_BULK


def messier_catalog() -> list[DeepSkyTarget]:
    return [t for t in DEEP_SKY_TARGETS if t.messier is not None]


def messier_visible_tonight(
    when: datetime,
    lat_deg: float,
    lon_deg: float,
    *,
    gear: str = "telescope",
    min_alt_deg: float = 15.0,
) -> list[dict]:
    rows: list[dict] = []
    for t in messier_catalog():
        if not gear_allows(gear, t.gear):
            continue
        alt = target_altitude(t, when, lat_deg, lon_deg)
        if alt < min_alt_deg:
            continue
        rows.append(_target_dict(t, alt))
    rows.sort(key=lambda r: (r.get("messier") or 0,))
    return rows


def _target_dict(t: DeepSkyTarget, alt: float, **extra) -> dict:
    row = {
        "id": t.id,
        "name_zh": t.name_zh,
        "name_en": t.name_en,
        "obj_type": t.obj_type,
        "magnitude": t.magnitude,
        "min_bortle": t.min_bortle,
        "altitude_deg": round(alt, 1),
        "ra_deg": t.ra_deg,
        "dec_deg": t.dec_deg,
        "description": t.description,
        "gear": t.gear,
        "gear_zh": GEAR_ZH.get(t.gear, t.gear),
        "messier": t.messier,
    }
    row.update(extra)
    return row


def gear_allows(user_gear: str, target_gear: str) -> bool:
    return GEAR_RANK.get(user_gear, 1) >= GEAR_RANK.get(target_gear, 1)


def list_all_targets(*, gear: str | None = None) -> list[dict]:
    rows = []
    for t in DEEP_SKY_TARGETS:
        if gear and not gear_allows(gear, t.gear):
            continue
        rows.append(_target_dict(t, 0.0))
    return sorted(rows, key=lambda r: (r["messier"] is None, r.get("messier") or 999))


def target_altitude(
    target: DeepSkyTarget,
    when: datetime,
    lat_deg: float,
    lon_deg: float,
) -> float:
    return altitude_deg(target.ra_deg, target.dec_deg, when, lat_deg, lon_deg)


def targets_above_horizon(
    when: datetime,
    lat_deg: float,
    lon_deg: float,
    *,
    min_alt_deg: float = 15.0,
) -> list[dict]:
    rows: list[dict] = []
    for t in DEEP_SKY_TARGETS:
        alt = target_altitude(t, when, lat_deg, lon_deg)
        if alt < min_alt_deg:
            continue
        rows.append(_target_dict(t, alt))
    rows.sort(key=lambda r: -r["altitude_deg"])
    return rows


def recommend_targets(
    model: SolarSystemModel,
    lat_deg: float,
    lon_deg: float,
    *,
    bortle: int = 5,
    min_alt_deg: float = 20.0,
    max_count: int = 12,
    moon_illum: float | None = None,
    deep_sky_score: float | None = None,
    gear: str = "telescope",
) -> list[dict]:
    """结合高度、光害、月相、季节筛选推荐深空目标。"""
    from .moon import moon_phase_info

    month = model.when.month
    if moon_illum is None:
        moon = moon_phase_info(model)
        illum = moon.get("illumination", 0.5) if "error" not in moon else 0.5
    else:
        illum = moon_illum
    ds = deep_sky_score
    if ds is None:
        from .stargazing import compute_stargazing_score
        ds = compute_stargazing_score(model, lat_deg, lon_deg, bortle=bortle).deep_sky

    rows: list[dict] = []
    for t in DEEP_SKY_TARGETS:
        if not gear_allows(gear, t.gear):
            continue
        alt = target_altitude(t, model.when, lat_deg, lon_deg)
        if alt < min_alt_deg:
            continue
        if bortle > t.min_bortle:
            continue
        season_ok = month in t.best_months or not t.best_months
        penalty = 0.0
        if t.obj_type in ("星系", "星云") and illum > 0.4:
            penalty += 25
        if t.obj_type == "星云" and illum > 0.2:
            penalty += 10
        if ds < 40 and t.magnitude > 7:
            penalty += 15
        priority = alt - penalty + (10 if season_ok else 0)
        rows.append(_target_dict(
            t, alt,
            priority=round(priority, 1),
            season_match=season_ok,
            suitable=penalty < 20,
        ))
    rows.sort(key=lambda r: (-r["priority"], -r["altitude_deg"]))
    return rows[:max_count]


def print_deep_sky_guide(
    model: SolarSystemModel,
    lat_deg: float,
    lon_deg: float,
    *,
    location_label: str = "",
    bortle: int = 5,
    gear: str = "telescope",
) -> list[dict]:
    loc = location_label or f"{lat_deg:.2f}°N, {lon_deg:.2f}°E"
    rec = recommend_targets(model, lat_deg, lon_deg, bortle=bortle, gear=gear)
    lst = lst_deg(model.when, lon_deg)
    print("=" * 72)
    print(f"深空目标推荐 · {loc}")
    print(f"UTC {model.when.isoformat()}  ·  LST≈{lst:.1f}°  ·  Bortle {bortle}")
    print("=" * 72)
    if not rec:
        print("  当前无满足高度/光害条件的推荐目标，请稍后或改日再试。")
    else:
        print(f"{'目标':<14}{'类型':<8}{'设备':<8}{'高度°':>6}{'星等':>6}{'季节':>4}{'说明'}")
        print("-" * 72)
        for r in rec:
            season = "宜" if r["season_match"] else "可"
            mark = "★" if r["suitable"] else "·"
            print(
                f"{r['name_zh']:<14}{r['obj_type']:<8}{r['gear_zh']:<8}{r['altitude_deg']:>6.1f}"
                f"{r['magnitude']:>6.1f}{season:>4}{mark} {r['description'][:24]}"
            )
    print("-" * 72)
    print("★ 当前条件较适合  ·  暗天空+无月时星系/星云更佳")
    print("=" * 72)
    return rec
