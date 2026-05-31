"""
太阳系周边的邻近恒星与本星系群星系（J2000 方向 + 距离）。
"""

from __future__ import annotations

import math
from dataclasses import dataclass

LY_AU = 63241.077084


@dataclass(frozen=True)
class NearbyStar:
    name_zh: str
    distance_ly: float
    ra_deg: float
    dec_deg: float


@dataclass(frozen=True)
class NearbyGalaxy:
    name_zh: str
    distance_ly: float
    ra_deg: float
    dec_deg: float


# 邻近恒星（约 20 光年内，按距离排序）
NEARBY_STARS: tuple[NearbyStar, ...] = (
    NearbyStar("比邻星", 4.246, 217.42895, -62.67948),
    NearbyStar("半人马座 α", 4.367, 219.90085, -60.83562),
    NearbyStar("巴纳德星", 5.962, 269.45410, 4.66835),
    NearbyStar("沃尔夫 359", 7.856, 164.12090, 7.00340),
    NearbyStar("拉兰德 21185", 6.502, 165.09500, -5.93300),
    NearbyStar("天狼星", 8.709, 101.28715, -16.71612),
    NearbyStar("鲸鱼座 UV", 8.724, 37.83340, 5.85210),
    NearbyStar("罗斯 154", 9.706, 281.37890, -23.83530),
    NearbyStar("罗斯 248", 10.306, 354.53000, 44.96800),
    NearbyStar("波江座 ε", 10.522, 53.23270, -9.65000),
    NearbyStar("拉塞尔 1459", 10.694, 121.90200, 3.90300),
    NearbyStar("天仓五", 11.905, 346.22000, -15.93900),
    NearbyStar("罗斯 128", 11.007, 176.91000, 0.80400),
    NearbyStar("格利泽 581", 20.34, 229.72897, -7.77156),
    NearbyStar("格利泽 412", 11.984, 186.45000, 59.35000),
    NearbyStar("印第安座 ε", 11.867, 330.79400, -56.78500),
)

# 本星系群主要成员（银河全景等）
LOCAL_GALAXIES: tuple[NearbyGalaxy, ...] = (
    NearbyGalaxy("银河系", 0.0, 266.40510, -28.93617),  # 银心方向示意
    NearbyGalaxy("大麦哲伦云", 163_000.0, 80.89417, -69.75611),
    NearbyGalaxy("小麦哲伦云", 200_000.0, 13.18667, -72.82861),
    NearbyGalaxy("仙女座星系 M31", 2_537_000.0, 10.68471, 41.26904),
    NearbyGalaxy("三角座星系 M33", 2_730_000.0, 23.46208, 30.66017),
    NearbyGalaxy("武仙座矮星系", 460_000.0, 258.75972, 36.46389),
)

# 太阳系视图：5 个距日心最近的主要伴星系（不含银河系自身）
SOLAR_NEARBY_GALAXIES: tuple[NearbyGalaxy, ...] = (
    NearbyGalaxy("大麦哲伦云", 163_000.0, 80.89417, -69.75611),
    NearbyGalaxy("小麦哲伦云", 200_000.0, 13.18667, -72.82861),
    NearbyGalaxy("武仙座矮星系", 460_000.0, 258.75972, 36.46389),
    NearbyGalaxy("仙女座星系 M31", 2_537_000.0, 10.68471, 41.26904),
    NearbyGalaxy("三角座星系 M33", 2_730_000.0, 23.46208, 30.66017),
)


def direction_unit(ra_deg: float, dec_deg: float) -> tuple[float, float, float]:
    """单位方向向量（日心赤道坐标系）。"""
    ra = math.radians(ra_deg)
    dec = math.radians(dec_deg)
    x = math.cos(dec) * math.cos(ra)
    y = math.cos(dec) * math.sin(ra)
    z = math.sin(dec)
    return x, y, z


def position_ly(ra_deg: float, dec_deg: float, distance_ly: float) -> tuple[float, float, float]:
    x, y, z = direction_unit(ra_deg, dec_deg)
    return x * distance_ly, y * distance_ly, z * distance_ly


def format_distance_ly(d_ly: float) -> str:
    if d_ly < 1:
        return f"{d_ly * 63241:.0f} AU"
    if d_ly < 1000:
        return f"{d_ly:.2f} ly"
    if d_ly < 1_000_000:
        return f"{d_ly / 1000:.1f} kly"
    return f"{d_ly / 1_000_000:.2f} Mly"
