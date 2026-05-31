"""全天亮星与传统星名（静态，J2000 近似）。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .sky_chart import altitude_deg, lst_deg


@dataclass(frozen=True)
class BrightStar:
    id: str
    name_zh: str
    name_en: str
    ra_deg: float
    dec_deg: float
    magnitude: float
    traditional: str = ""


BRIGHT_STARS: tuple[BrightStar, ...] = (
    BrightStar("sirius", "天狼星", "Sirius", 101.29, -16.72, -1.46, "全天最亮"),
    BrightStar("canopus", "老人星", "Canopus", 95.99, -52.70, -0.72, "南天第二亮"),
    BrightStar("arcturus", "大角星", "Arcturus", 213.92, 19.18, -0.05, "春季大角，牧夫座 α"),
    BrightStar("vega", "织女星", "Vega", 279.23, 38.78, 0.03, "夏季大三角，天琴座 α"),
    BrightStar("capella", "五车二", "Capella", 79.17, 45.99, 0.08, "御夫座 α"),
    BrightStar("rigel", "参宿七", "Rigel", 78.63, -8.20, 0.13, "猎户座蓝超巨星"),
    BrightStar("procyon", "南河三", "Procyon", 114.83, 5.22, 0.34, "小犬座 α"),
    BrightStar("betelgeuse", "参宿四", "Betelgeuse", 88.79, 7.41, 0.42, "猎户座红超巨星"),
    BrightStar("achernar", "水委一", "Achernar", 24.60, -57.24, 0.46, "南天末星"),
    BrightStar("altair", "牛郎星", "Altair", 297.70, 8.87, 0.76, "夏季大三角，河鼓二"),
    BrightStar("aldebaran", "毕宿五", "Aldebaran", 68.98, 16.51, 0.86, "金牛座 α，橙巨星"),
    BrightStar("antares", "心宿二", "Antares", 247.35, -26.43, 0.96, "天蝎座 α，大火"),
    BrightStar("spica", "角宿一", "Spica", 201.30, -11.16, 0.98, "室女座 α"),
    BrightStar("pollux", "北河三", "Pollux", 116.33, 28.03, 1.14, "双子座 β"),
    BrightStar("fomalhaut", "北落师门", "Fomalhaut", 344.41, -29.62, 1.16, "南鱼座 α"),
    BrightStar("deneb", "天津四", "Deneb", 310.36, 45.28, 1.25, "夏季大三角，天鹅座 α"),
    BrightStar("regulus", "轩辕十四", "Regulus", 152.09, 11.97, 1.35, "狮子座 α"),
    BrightStar("castor", "北河二", "Castor", 113.65, 31.89, 1.58, "双子座 α，双星系统"),
    BrightStar("bellatrix", "参宿五", "Bellatrix", 81.28, 6.35, 1.64, "猎户座 γ"),
    BrightStar("alnilam", "参宿二", "Alnilam", 84.05, -1.20, 1.69, "猎户腰带中"),
    BrightStar("alnitak", "参宿一", "Alnitak", 85.19, -1.94, 1.74, "猎户腰带东"),
    BrightStar("mintaka", "参宿三", "Mintaka", 83.00, -0.30, 1.77, "猎户腰带西"),
    BrightStar("polaris", "北极星", "Polaris", 37.95, 89.26, 1.98, "勾陈一，指北"),
    BrightStar("alphard", "星宿一", "Alphard", 141.90, -8.66, 1.99, "长蛇座 α，孤独橙星"),
    BrightStar("mizar", "开阳", "Mizar", 200.98, 54.93, 2.04, "北斗柄，肉眼双星"),
    BrightStar("algol", "大陵五", "Algol", 47.04, 40.96, 2.09, "英仙座食变星"),
    BrightStar("dubhe", "天枢", "Dubhe", 165.93, 61.75, 1.81, "北斗第一星"),
    BrightStar("alioth", "玉衡", "Alioth", 193.51, 55.96, 1.77, "北斗第五星"),
)


def stars_above_horizon(
    when: datetime,
    lat_deg: float,
    lon_deg: float,
    *,
    max_mag: float = 2.5,
    min_alt_deg: float = 5.0,
) -> list[dict]:
    rows: list[dict] = []
    for s in BRIGHT_STARS:
        if s.magnitude > max_mag:
            continue
        alt = altitude_deg(s.ra_deg, s.dec_deg, when, lat_deg, lon_deg)
        if alt < min_alt_deg:
            continue
        rows.append({
            "id": s.id,
            "name_zh": s.name_zh,
            "name_en": s.name_en,
            "magnitude": s.magnitude,
            "altitude_deg": round(alt, 1),
            "ra_deg": s.ra_deg,
            "dec_deg": s.dec_deg,
            "traditional": s.traditional,
        })
    rows.sort(key=lambda r: (r["magnitude"], -r["altitude_deg"]))
    return rows


def print_bright_stars(
    when: datetime,
    lat_deg: float,
    lon_deg: float,
    *,
    location_label: str = "",
) -> list[dict]:
    rows = stars_above_horizon(when, lat_deg, lon_deg)
    loc = location_label or f"{lat_deg:.2f}°N"
    lst = lst_deg(when, lon_deg)
    print("=" * 68)
    print(f"亮星与传统星名 · {loc}  ·  LST≈{lst:.1f}°")
    print("=" * 68)
    print(f"{'中文':<10}{'西名':<14}{'星等':>5}{'高度°':>7}  备注")
    print("-" * 68)
    for r in rows:
        print(
            f"{r['name_zh']:<10}{r['name_en']:<14}{r['magnitude']:5.2f}"
            f"{r['altitude_deg']:7.1f}  {r['traditional'][:24]}"
        )
    print("-" * 68)
    print(f"共 {len(rows)} 颗（星等 ≤2.5 且高度≥5°）")
    print("=" * 68)
    return rows
