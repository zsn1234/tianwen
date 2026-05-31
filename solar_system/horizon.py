"""观测地平高度阈值（几何 / 折射 / 晨昏光）。"""

from __future__ import annotations

# 几何地平
GEOMETRIC = 0.0

# 行星、恒星常用：大气折射近似（中心在地平线下约 34 角分）
REFRACTED_PLANET = -0.566

# 太阳视边缘升起（含折射与太阳半径）
SUN_RISE_SET = -0.833

CIVIL_TWILIGHT = -6.0
NAUTICAL_TWILIGHT = -12.0
ASTRONOMICAL_TWILIGHT = -18.0


def resolve_horizon(
    *,
    geometric: bool = False,
    refracted: bool = False,
    sun: bool = False,
    explicit: float | None = None,
) -> tuple[float, str]:
    """返回 (horizon_deg, 说明)。"""
    if explicit is not None:
        return explicit, f"自定义 {explicit:.2f}°"
    if sun:
        return SUN_RISE_SET, "太阳视边缘（含折射）"
    if refracted:
        return REFRACTED_PLANET, "折射修正（行星/月球）"
    return GEOMETRIC, "几何地平"
