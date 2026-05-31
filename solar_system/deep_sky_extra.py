"""扩展深空目录（梅西耶补充与设备分级）。"""

from __future__ import annotations

from .deep_sky import DeepSkyTarget

# gear: eye=肉眼  binocular=双筒  telescope=小望远镜及以上
EXTRA_DEEP_SKY: tuple[DeepSkyTarget, ...] = (
    DeepSkyTarget("m3", "梅西耶 M3", "M3", 210.80, 28.38, "球状星团", 6.2, 5, (4, 5, 6), "武仙座球状星团，望远镜清晰", "telescope", 3),
    DeepSkyTarget("m5", "梅西耶 M5", "M5", 229.64, 2.08, "球状星团", 5.7, 5, (5, 6, 7), "巨蛇座，夏季低空", "telescope", 5),
    DeepSkyTarget("m11", "野鸭星团", "M11", 282.75, -6.27, "星团", 5.8, 5, (7, 8, 9), "盾牌座，银河星场中", "binocular", 11),
    DeepSkyTarget("m17", "天鹅星云", "M17", 275.20, -16.17, "星云", 6.0, 4, (7, 8), "Ω 形，双筒可见", "binocular", 17),
    DeepSkyTarget("m33", "三角座星系", "M33", 23.46, 30.66, "星系", 5.7, 4, (9, 10, 11), "本星系群，需极暗天空", "binocular", 33),
    DeepSkyTarget("m35", "梅西耶 M35", "M35", 92.47, 24.12, "星团", 5.1, 6, (12, 1, 2), "双子座，双筒易见", "binocular", 35),
    DeepSkyTarget("m36", "梅西耶 M36", "M36", 75.48, 34.13, "星团", 6.0, 5, (12, 1), "御夫座 LE 星团", "telescope", 36),
    DeepSkyTarget("m37", "梅西耶 M37", "M37", 88.75, 32.54, "星团", 5.6, 5, (12, 1), "御夫座最亮疏散星团", "binocular", 37),
    DeepSkyTarget("m46", "梅西耶 M46", "M46", 116.15, -14.82, "星团", 6.0, 5, (1, 2, 3), "船尾座，旁有行星状星云", "telescope", 46),
    DeepSkyTarget("m47", "梅西耶 M47", "M47", 117.05, -14.52, "星团", 4.4, 6, (1, 2), "船尾座，裸眼可感", "eye", 47),
    DeepSkyTarget("m64", "黑眼星系", "M64", 194.90, 21.68, "星系", 8.5, 4, (3, 4, 5), "后发座，暗带结构", "telescope", 64),
    DeepSkyTarget("m65", "狮子座三联", "M65", 169.73, 13.09, "星系", 9.3, 4, (3, 4), "与 M66/NGC3628 同框", "telescope", 65),
    DeepSkyTarget("m66", "梅西耶 M66", "M66", 170.06, 12.99, "星系", 8.9, 4, (3, 4), "狮子座旋涡", "telescope", 66),
    DeepSkyTarget("m92", "梅西耶 M92", "M92", 259.28, 43.14, "球状星团", 6.4, 5, (6, 7, 8), "武仙座，略逊于 M13", "telescope", 92),
    DeepSkyTarget("m94", "梅西耶 M94", "M94", 192.63, 41.72, "星系", 8.2, 4, (3, 4, 5), "猎犬座", "telescope", 94),
    DeepSkyTarget("m96", "梅西耶 M96", "M96", 163.08, 11.70, "星系", 9.2, 4, (3, 4), "狮子座星系群", "telescope", 96),
    DeepSkyTarget("m102", "梅西耶 M102", "M102", 226.62, 55.76, "星系", 9.9, 4, (5, 6), "可能与 NGC5866 同源", "telescope", 102),
    DeepSkyTarget("milky_way_core", "银河中心", "Sgr A*", 266.40, -29.00, "银河", 999.0, 5, (6, 7, 8), "低纬度夏季银河最亮段", "eye", None),
    DeepSkyTarget("coathanger", "衣架星群", "Cr399", 308.20, 39.71, "星群", 3.6, 6, (7, 8), "狐狸座，双筒趣味目标", "binocular", None),
    DeepSkyTarget("rho_oph", "蛇夫 ρ 复合体", "ρ Oph", 246.80, -24.38, "星云", 5.0, 3, (6, 7), "多彩反射星云，摄影名场", "telescope", None),
)
