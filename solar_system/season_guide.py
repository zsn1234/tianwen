"""当季观星指南：月份要点、流星雨、行星季相。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime


@dataclass(frozen=True)
class MeteorShower:
    name_zh: str
    peak_month: int
    peak_day: int
    zhr: int
    radiant_zh: str
    notes: str
    radiant_ra_deg: float | None = None
    radiant_dec_deg: float | None = None


METEOR_SHOWERS: tuple[MeteorShower, ...] = (
    MeteorShower("象限仪座流星雨", 1, 4, 120, "北斗附近", "新年前后，月光影响大时需避月", 230.0, 49.0),
    MeteorShower("英仙座流星雨", 8, 13, 100, "英仙座", "夏季经典，后半夜观测", 48.0, 58.0),
    MeteorShower("双子座流星雨", 12, 14, 150, "双子座", "全年最稳定流星雨之一", 112.0, 33.0),
    MeteorShower("猎户座流星雨", 10, 22, 25, "猎户座", "哈雷彗星尘埃，速度较快", 95.0, 16.0),
    MeteorShower("狮子座流星雨", 11, 18, 15, "狮子座", "爆发年不定，一般较稀疏", 154.0, 22.0),
    MeteorShower("宝瓶座η流星雨", 5, 6, 50, "宝瓶座", "南半球更佳，北半球低空", 338.0, -1.0),
)

MONTHLY_HIGHLIGHTS: dict[int, list[str]] = {
    1: ["猎户座全盛（M42/M45）", "双子座亮星区", "象限仪流星雨（月初）"],
    2: ["冬季银河较弱，行星观测佳", "昴星团 M45 整夜可见（中纬度）"],
    3: ["春季星系季开始（后发座/室女座）", "狮子座轩辕十四"],
    4: ["室女座星系团方向（需暗空）", "牧夫座大角星升起"],
    5: ["夏季银河升起前奏", "天蝎座/人马座凌晨可见"],
    6: ["银河核心渐升", "M13/M57 观测季", "宝瓶座η流星雨"],
    7: ["夏季银河最佳季", "M8/M20/M22 低纬度壮观", "英仙座流星雨（下旬预热）"],
    8: ["银河拱桥季", "英仙座流星雨（13 日前后）", "天鹅座星云带"],
    9: ["秋季过渡", "M31 仙女座星系升起", "牛郎织女星高悬"],
    10: ["仙女座 M31/M33 季", "猎户座流星雨", "飞马座大四方"],
    11: ["仙女座星系整夜", "狮子座流星雨", "昴星团再次醒目"],
    12: ["冬季星空回归", "猎户座 M42", "双子座流星雨（中旬）"],
}


def meteor_showers_near(day: date, *, window_days: int = 14) -> list[MeteorShower]:
    out: list[MeteorShower] = []
    for sh in METEOR_SHOWERS:
        peak = date(day.year, sh.peak_month, min(sh.peak_day, 28))
        if abs((day - peak).days) <= window_days:
            out.append(sh)
    return out


def month_guide(month: int) -> dict:
    month = max(1, min(12, month))
    return {
        "month": month,
        "highlights": MONTHLY_HIGHLIGHTS.get(month, []),
        "meteor_showers": [s for s in METEOR_SHOWERS if s.peak_month == month],
    }


def print_season_guide(when: datetime, *, lat_hint: str = "中纬度北半球") -> None:
    m = when.month
    g = month_guide(m)
    print("=" * 60)
    print(f"{m} 月观星指南 · {lat_hint}")
    print("=" * 60)
    print("  本月看点:")
    for h in g["highlights"]:
        print(f"    · {h}")
    showers = meteor_showers_near(when.date())
    if showers:
        print("  近期流星雨:")
        for s in showers:
            print(f"    · {s.name_zh}（峰值约 {s.peak_month}/{s.peak_day}，ZHR≈{s.zhr}）— {s.notes}")
    elif g["meteor_showers"]:
        print("  本月流星雨:")
        for s in g["meteor_showers"]:
            print(f"    · {s.name_zh}（峰值约 {s.peak_day} 日）")
    print("=" * 60)
