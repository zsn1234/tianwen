"""第三批扩展：更多彗星、柯伊伯/contact 天体。"""

from __future__ import annotations

from .catalog import BodyRecord, _b

_EXTRA_COMETS = (
    _b("encke", "恩克彗星", "2P/Encke", "comet", 4.8,
       kepler_key="encke", semi_major_au=2.21, orbital_period_days=1203.0,
       color="#99CCFF", description="公转周期最短的彗星之一"),
    _b("hale_bopp", "海尔-波普彗星", "C/1995 O1 Hale-Bopp", "comet", 40.0,
       kepler_key="hale_bopp", semi_major_au=186.0, orbital_period_days=87666.0,
       color="#AADDFF", description="1997 年肉眼可见大彗星（轨道近似）"),
    _b("wild2", "维尔德2号", "81P/Wild", "comet", 5.2,
       kepler_key="wild2", semi_major_au=2.45, orbital_period_days=2340.0,
       color="#BBDDFF", description="星尘号采样彗星"),
    _b("borrelly", "博雷利彗星", "19P/Borrelly", "comet", 8.0,
       kepler_key="borrelly", semi_major_au=3.61, orbital_period_days=2510.0,
       color="#AACCFF", description="深空1号飞越目标"),
)

_KUIPER_MORE = (
    _b("arrokoth", "阿罗科斯", "Arrokoth", "dwarf_planet", 36.0,
       kepler_key="arrokoth", semi_major_au=44.58, orbital_period_days=107632.0,
       color="#CCBBAA", description="新视野号飞越的 contact binary"),
    _b("varda", "瓦尔达", "Varda", "dwarf_planet", 900,
       kepler_key="varda", semi_major_au=39.48, orbital_period_days=90560.0,
       color="#BBBBAA", description="柯伊伯带天体，有卫星 Ilmarë"),
)

EXTRA_BODIES_3: tuple[BodyRecord, ...] = _EXTRA_COMETS + _KUIPER_MORE
