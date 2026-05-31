"""扩展天体：更多卫星、小行星、柯伊伯带天体。"""

from __future__ import annotations

from .catalog import BodyRecord, _b

AU_KM = 149_597_870.7


def _m(km: float) -> float:
    return km / AU_KM


# 木星卫星
_JUPITER_MOONS = (
    _b("metis", "木卫十六 墨提斯", "Metis", "moon", 43,
       parent_id="jupiter", kepler_key="jupiter",
       moon_orbit_au=_m(128_000), moon_period_days=0.295, color="#AA9988",
       description="木星最内侧卫星"),
    _b("adrastea", "木卫十五 阿德剌斯忒亚", "Adrastea", "moon", 20,
       parent_id="jupiter", kepler_key="jupiter",
       moon_orbit_au=_m(129_000), moon_period_days=0.298, moon_phase_deg=45.0, color="#998877",
       description="木星环物质可能来源"),
    _b("amalthea", "木卫五 阿玛尔忒亚", "Amalthea", "moon", 167,
       parent_id="jupiter", kepler_key="jupiter",
       moon_orbit_au=_m(181_366), moon_period_days=0.498, moon_phase_deg=90.0, color="#CC9966",
       description="红色不规则卫星"),
    _b("thebe", "木卫十四 忒拜", "Thebe", "moon", 116,
       parent_id="jupiter", kepler_key="jupiter",
       moon_orbit_au=_m(221_889), moon_period_days=0.675, moon_phase_deg=135.0, color="#887766",
       description="木星外侧小卫星"),
)

# 土星卫星
_SATURN_MOONS = (
    _b("tethys", "土卫三 忒堤斯", "Tethys", "moon", 1_066,
       parent_id="saturn", kepler_key="saturn",
       moon_orbit_au=_m(294_619), moon_period_days=1.888, moon_phase_deg=30.0, color="#EEEEEE",
       description="巨大撞击槽谷"),
    _b("dione", "土卫四 狄俄涅", "Dione", "moon", 1_123,
       parent_id="saturn", kepler_key="saturn",
       moon_orbit_au=_m(377_396), moon_period_days=2.737, moon_phase_deg=60.0, color="#E0E0E0",
       description="冰质表面，暗侧条纹"),
    _b("rhea", "土卫五 瑞亚", "Rhea", "moon", 1_528,
       parent_id="saturn", kepler_key="saturn",
       moon_orbit_au=_m(527_108), moon_period_days=4.518, moon_phase_deg=90.0, color="#DDDDDD",
       description="土星第二大卫星"),
    _b("hyperion", "土卫七 海柏利昂", "Hyperion", "moon", 270,
       parent_id="saturn", kepler_key="saturn",
       moon_orbit_au=_m(1_481_010), moon_period_days=21.276, moon_phase_deg=150.0, color="#C8B8A0",
       description="混沌自转，海绵状外观"),
    _b("phoebe", "土卫九 福柏", "Phoebe", "moon", 213,
       parent_id="saturn", kepler_key="saturn",
       moon_orbit_au=_m(12_944_300), moon_period_days=-550.4, moon_phase_deg=220.0, color="#887766",
       description="逆行，可能俘获天体"),
)

# 天王星卫星
_URANUS_MOONS = (
    _b("puck", "天卫十五 帕克", "Puck", "moon", 162,
       parent_id="uranus", kepler_key="uranus",
       moon_orbit_au=_m(85_800), moon_period_days=0.762, color="#BBBBBB",
       description="天王星内侧小卫星"),
    _b("miranda", "天卫五 米兰达", "Miranda", "moon", 472,
       parent_id="uranus", kepler_key="uranus",
       moon_orbit_au=_m(129_900), moon_period_days=1.413, moon_phase_deg=40.0, color="#CCCCCC",
       description="太阳系最破碎外观卫星之一"),
    _b("ariel", "天卫一 阿里尔", "Ariel", "moon", 1_158,
       parent_id="uranus", kepler_key="uranus",
       moon_orbit_au=_m(191_020), moon_period_days=2.520, moon_phase_deg=80.0, color="#D8D8D8",
       description="年轻地质活动痕迹"),
    _b("umbriel", "天卫二 乌姆伯里尔", "Umbriel", "moon", 1_169,
       parent_id="uranus", kepler_key="uranus",
       moon_orbit_au=_m(266_300), moon_period_days=4.144, moon_phase_deg=120.0, color="#A0A0A0",
       description="天王星最暗大卫星"),
)

# 海王星卫星
_NEPTUNE_MOONS = (
    _b("proteus", "海卫八 普罗透斯", "Proteus", "moon", 420,
       parent_id="neptune", kepler_key="neptune",
       moon_orbit_au=_m(117_647), moon_period_days=1.122, color="#BBBBCC",
       description="海王星最大内侧卫星"),
    _b("nereid", "海卫二 涅瑞伊得斯", "Nereid", "moon", 340,
       parent_id="neptune", kepler_key="neptune",
       moon_orbit_au=_m(5_513_818), moon_period_days=360.14, moon_phase_deg=200.0, color="#9999AA",
       description="高偏心轨道卫星"),
)

# 冥王星其他卫星
_PLUTO_MOONS = (
    _b("nix", "冥卫二 尼克斯", "Nix", "moon", 49,
       parent_id="pluto", kepler_key="pluto",
       moon_orbit_au=_m(48_694), moon_period_days=24.856, moon_phase_deg=30.0, color="#999999",
       description="冥王星小卫星"),
    _b("hydra", "冥卫三 许德拉", "Hydra", "moon", 40,
       parent_id="pluto", kepler_key="pluto",
       moon_orbit_au=_m(64_738), moon_period_days=38.201, moon_phase_deg=60.0, color="#888888",
       description="冥王星外侧小卫星"),
)

# 小行星带主要天体 (body_type=asteroid)
_ASTEROIDS = (
    _b("vesta", "灶神星", "Vesta", "asteroid", 525.4,
       kepler_key="vesta", semi_major_au=2.362, orbital_period_days=1325.0,
       color="#C9A070", description="第二大小行星，铁镍核心"),
    _b("pallas", "智神星", "Pallas", "asteroid", 512.0,
       kepler_key="pallas", semi_major_au=2.773, orbital_period_days=1686.0,
       color="#A89888", description="高倾角小行星"),
    _b("hygiea", "健神星", "Hygiea", "asteroid", 434.0,
       kepler_key="hygiea", semi_major_au=3.139, orbital_period_days=2029.0,
       color="#908878", description="可能为近球形小行星"),
    _b("psyche", "灵神星", "Psyche", "asteroid", 226.0,
       kepler_key="psyche", semi_major_au=2.923, orbital_period_days=1824.0,
       color="#B08060", description="金属小行星，NASA 探测器目标"),
    _b("eros", "爱神星", "Eros", "asteroid", 16.8,
       kepler_key="eros", semi_major_au=1.458, orbital_period_days=643.0,
       color="#A09080", description="近地小行星，NEAR 探测器登陆"),
    _b("juno", "婚神星", "Juno", "asteroid", 320.0,
       kepler_key="juno", semi_major_au=2.670, orbital_period_days=1594.0,
       color="#B8A090", description="第三大小行星"),
    _b("hektor", "赫克托", "Hektor", "asteroid", 370.0,
       kepler_key="hektor", semi_major_au=5.148, orbital_period_days=4380.0,
       color="#A08070", description="特洛伊型小行星"),
    _b("europa_asteroid", "欧罗巴星", "Europa (asteroid)", "asteroid", 352.0,
       kepler_key="europa_asteroid", semi_major_au=3.095, orbital_period_days=1982.0,
       color="#989080", description="小行星带大型 C 型天体（非木卫二）"),
    _b("davida", "戴维达星", "Davida", "asteroid", 326.0,
       kepler_key="davida", semi_major_au=3.164, orbital_period_days=2014.0,
       color="#908878", description="小行星带大型天体"),
    _b("interamnia", "司天星", "Interamnia", "asteroid", 350.0,
       kepler_key="interamnia", semi_major_au=3.062, orbital_period_days=1950.0,
       color="#888070", description="小行星带大型 S 型天体"),
    _b("bennu", "贝努", "Bennu", "asteroid", 0.49,
       kepler_key="bennu", semi_major_au=1.126, orbital_period_days=436.0,
       color="#887860", description="近地小行星，OSIRIS-REx 采样返回"),
    _b("ryugu", "龙宫", "Ryugu", "asteroid", 0.87,
       kepler_key="ryugu", semi_major_au=1.190, orbital_period_days=474.0,
       color="#807858", description="近地小行星，隼鸟2号采样"),
)

# 柯伊伯带 / 离散盘 / 特洛伊
_TRANSNEPTUNIAN = (
    _b("sedna", "塞德娜", "Sedna", "dwarf_planet", 995,
       kepler_key="sedna", semi_major_au=506.0, orbital_period_days=415360.0,
       color="#CCBBBB", description="极端远日轨道天体"),
    _b("quaoar", "夸欧尔", "Quaoar", "dwarf_planet", 1_110,
       kepler_key="quaoar", semi_major_au=43.40, orbital_period_days=104766.0,
       color="#BBAAAA", description="柯伊伯带大天体，曾有环"),
    _b("orcus", "亡神星", "Orcus", "dwarf_planet", 910,
       kepler_key="orcus", semi_major_au=39.17, orbital_period_days=89720.0,
       color="#AA9999", description="冥王星共轨对手星"),
    _b("gonggong", "共工星", "Gonggong", "dwarf_planet", 1_230,
       kepler_key="gonggong", semi_major_au=66.84, orbital_period_days=201420.0,
       color="#BBBBCC", description="红色柯伊伯带天体"),
    _b("ixion", "伊克西翁", "Ixion", "dwarf_planet", 710,
       kepler_key="ixion", semi_major_au=39.48, orbital_period_days=90560.0,
       color="#9999AA", description="柯伊伯带天体"),
    _b("varuna", "伐楼拿", "Varuna", "dwarf_planet", 668,
       kepler_key="varuna", semi_major_au=42.90, orbital_period_days=100920.0,
       color="#AAAABB", description="椭球形柯伊伯带天体"),
    _b("chiron", "凯龙星", "Chiron", "asteroid", 218,
       kepler_key="chiron", semi_major_au=13.67, orbital_period_days=18509.0,
       color="#BB9988", description="著名半人马族天体"),
    _b("pholus", "福鲁斯", "Pholus", "asteroid", 190,
       kepler_key="pholus", semi_major_au=20.47, orbital_period_days=32232.0,
       color="#AA8877", description="半人马族，表面有红色沉积"),
)

EXTRA_BODIES: tuple[BodyRecord, ...] = (
    _JUPITER_MOONS + _SATURN_MOONS + _URANUS_MOONS + _NEPTUNE_MOONS
    + _PLUTO_MOONS + _ASTEROIDS + _TRANSNEPTUNIAN
)
