"""光污染波特尔分级（Bortle 1–9）。"""

from __future__ import annotations

# 深空观测扣分（0–50）
BORTLE_DEEP_SKY_PENALTY: dict[int, float] = {
    1: 0,
    2: 4,
    3: 10,
    4: 18,
    5: 26,
    6: 34,
    7: 42,
    8: 48,
    9: 52,
}

BORTLE_LABELS: dict[int, str] = {
    1: "极暗星空（国家公园级）",
    2: "真正暗空",
    3: "乡村天空",
    4: "乡村至郊区过渡",
    5: "郊区天空",
    6: "明亮郊区",
    7: "郊区/城市边缘",
    8: "城市天空",
    9: "市中心/强光害",
}


def clamp_bortle(bortle: int | float) -> int:
    return max(1, min(9, int(round(bortle))))


def deep_sky_penalty(bortle: int) -> float:
    return BORTLE_DEEP_SKY_PENALTY[clamp_bortle(bortle)]


def bortle_label(bortle: int) -> str:
    return BORTLE_LABELS[clamp_bortle(bortle)]
