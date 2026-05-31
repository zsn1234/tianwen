"""NGC 摄影目标（窄带/广域常用）。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .deep_sky import GEAR_ZH, gear_allows
from .sky_chart import altitude_deg, lst_deg


@dataclass(frozen=True)
class NgcTarget:
    id: str
    ngc: int
    name_zh: str
    name_en: str
    ra_deg: float
    dec_deg: float
    obj_type: str
    filters: str
    min_bortle: int
    best_months: tuple[int, ...]
    description: str
    gear: str = "telescope"


NGC_TARGETS: tuple[NgcTarget, ...] = (
    NgcTarget("ngc7000", 7000, "北美星云", "North America", 314.75, 44.35, "发射", "Ha/OIII", 3, (6, 7, 8), "夏季银河旁，Ha 滤镜经典"),
    NgcTarget("ngc6888", 6888, "新月星云", "Crescent", 303.40, 38.35, "发射", "Ha", 3, (6, 7, 8), "天鹅座，眉月形"),
    NgcTarget("ngc6960", 6960, "面纱西", "Veil W", 312.75, 38.78, "发射", "OIII", 2, (7, 8, 9), "面纱星云西段"),
    NgcTarget("ngc6992", 6992, "面纱东", "Veil E", 314.90, 38.40, "发射", "OIII", 2, (7, 8, 9), "面纱东段，拼接大视场"),
    NgcTarget("ngc2244", 2244, "玫瑰星云中心", "Rosette core", 97.97, 4.95, "发射", "Ha", 4, (12, 1, 2), "麒麟座玫瑰星云"),
    NgcTarget("ngc2237", 2237, "玫瑰星云", "Rosette", 97.99, 4.96, "发射", "Ha/OIII", 4, (12, 1, 2), "大视场玫瑰"),
    NgcTarget("ngc1499", 1499, "加州星云", "California", 60.45, 36.40, "发射", "Ha", 3, (10, 11, 12), "英仙座，细长"),
    NgcTarget("ngc281", 281, "包屑星云", "Pacman", 13.33, 56.62, "发射", "Ha/SII", 4, (10, 11, 12), "仙后座"),
    NgcTarget("ngc7822", 7822, "宇宙大俱乐部", "Cave", 354.20, 61.17, "发射", "Ha", 3, (9, 10, 11), "仙后座边缘"),
    NgcTarget("ngc1333", 1333, "英仙座反射", "Perseus", 52.28, 31.32, "反射", "宽带", 4, (11, 12, 1), "冬季暗尘反射"),
    NgcTarget("ngc891", 891, "NGC 891", "Silver Sliver", 35.70, 42.35, "星系", "宽带", 4, (9, 10, 11), "侧向星系细片"),
    NgcTarget("ngc2403", 2403, "NGC 2403", "Camelopardalis", 114.21, 65.60, "星系", "宽带", 4, (11, 12, 1), "北极星系"),
    NgcTarget("ngc4565", 4565, "纺锤星系", "Needle", 189.14, 25.99, "星系", "宽带", 4, (3, 4, 5), "后发座细针星系"),
    NgcTarget("ngc3628", 3628, "汉堡星系", "Leo Triplet", 170.06, 13.59, "星系", "宽带", 4, (3, 4), "狮子座三联"),
    NgcTarget("ngc6885", 6885, "NGC 6885", "Vul OB1", 303.95, 26.30, "发射", "Ha", 5, (7, 8), "狐狸座"),
    NgcTarget("ic1396", 1396, "象鼻星云", "Elephant Trunk", 324.18, 57.49, "发射", "Ha", 3, (6, 7, 8), "仙王座 IC1396"),
    NgcTarget("ic1805", 1805, "心脏星云", "Heart", 38.20, 61.45, "发射", "Ha", 3, (10, 11, 12), "仙后座"),
    NgcTarget("ic1848", 1848, "灵魂星云", "Soul", 43.15, 60.45, "发射", "Ha", 3, (10, 11, 12), "与心脏并拍"),
    NgcTarget("ic5146", 5146, "茧星云", "Cocoon", 327.97, 47.27, "反射", "宽带", 4, (7, 8, 9), "天鹅座暗尘"),
    NgcTarget("sh2_155", 155, "洞穴星云", "Cave Nebula", 22.85, 62.55, "发射", "Ha", 3, (10, 11), "仙后座 HII"),
)


def ngc_above_horizon(
    when: datetime,
    lat_deg: float,
    lon_deg: float,
    *,
    min_alt_deg: float = 20.0,
    gear: str = "telescope",
) -> list[dict]:
    rows: list[dict] = []
    for t in NGC_TARGETS:
        if not gear_allows(gear, t.gear):
            continue
        alt = altitude_deg(t.ra_deg, t.dec_deg, when, lat_deg, lon_deg)
        if alt < min_alt_deg:
            continue
        rows.append({
            "ngc": t.ngc,
            "id": t.id,
            "name_zh": t.name_zh,
            "obj_type": t.obj_type,
            "filters": t.filters,
            "altitude_deg": round(alt, 1),
            "gear_zh": GEAR_ZH.get(t.gear, t.gear),
            "description": t.description,
        })
    rows.sort(key=lambda r: -r["altitude_deg"])
    return rows


def print_astrophoto_guide(
    when: datetime,
    lat_deg: float,
    lon_deg: float,
    *,
    location_label: str = "",
    bortle: int = 4,
    gear: str = "telescope",
) -> list[dict]:
    rows = [
        r for r in ngc_above_horizon(when, lat_deg, lon_deg, gear=gear)
        if bortle <= 6
    ]
    loc = location_label or ""
    lst = lst_deg(when, lon_deg)
    print("=" * 72)
    print(f"NGC/IC 摄影目标 · {loc}  ·  LST≈{lst:.1f}°")
    print("=" * 72)
    print(f"{'NGC/IC':<10}{'名称':<14}{'滤镜':<10}{'高度°':>6}  说明")
    print("-" * 72)
    for r in rows[:15]:
        print(
            f"NGC{r['ngc']:<6}{r['name_zh']:<14}{r['filters']:<10}"
            f"{r['altitude_deg']:6.1f}  {r['description'][:28]}"
        )
    print("-" * 72)
    print(f"显示 {min(len(rows), 15)}/{len(rows)} 个（建议 Bortle≤4–5）")
    print("=" * 72)
    return rows
