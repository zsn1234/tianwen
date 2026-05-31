"""第二批扩展：环卫星、不规则卫星、近地/主带小行星、彗星、冥卫等。"""

from __future__ import annotations

from .catalog import BodyRecord, _b

AU_KM = 149_597_870.7


def _m(km: float) -> float:
    return km / AU_KM


# 土星环区与共轨卫星
_SATURN_RING_MOONS = (
    _b("pan", "土卫十八 潘", "Pan", "moon", 28,
       parent_id="saturn", kepler_key="saturn",
       moon_orbit_au=_m(133_584), moon_period_days=0.575, color="#DDDDDD",
       description="土星光环内缘牧羊卫星"),
    _b("atlas", "土卫二十七 阿特拉斯", "Atlas", "moon", 32,
       parent_id="saturn", kepler_key="saturn",
       moon_orbit_au=_m(137_670), moon_period_days=0.602, moon_phase_deg=20.0, color="#CCCCCC",
       description="A 环外侧牧羊卫星"),
    _b("prometheus", "土卫十六 普罗米修斯", "Prometheus", "moon", 86,
       parent_id="saturn", kepler_key="saturn",
       moon_orbit_au=_m(139_353), moon_period_days=0.613, moon_phase_deg=40.0, color="#BBBBBB",
       description="F 环内侧牧羊卫星"),
    _b("janus", "土卫十 亚衡", "Janus", "moon", 179,
       parent_id="saturn", kepler_key="saturn",
       moon_orbit_au=_m(151_472), moon_period_days=0.695, moon_phase_deg=60.0, color="#AAAAAA",
       description="与土卫十一共轨交换"),
    _b("epimetheus", "土卫十一 厄庇墨透斯", "Epimetheus", "moon", 116,
       parent_id="saturn", kepler_key="saturn",
       moon_orbit_au=_m(151_422), moon_period_days=0.694, moon_phase_deg=80.0, color="#999999",
       description="与土卫十共轨交换"),
)

# 木星不规则卫星（示意轨道）
_JUPITER_IRREGULAR = (
    _b("himalia", "木卫六 希马拉亚", "Himalia", "moon", 140,
       parent_id="jupiter", kepler_key="jupiter",
       moon_orbit_au=_m(11_461_000), moon_period_days=250.56, color="#998877",
       description="木星最大不规则卫星"),
    _b("elara", "木卫七 埃拉拉", "Elara", "moon", 80,
       parent_id="jupiter", kepler_key="jupiter",
       moon_orbit_au=_m(11_741_000), moon_period_days=259.65, moon_phase_deg=90.0, color="#887766",
       description="木星不规则卫星群成员"),
    _b("lysithea", "木卫十 吕西忒亚", "Lysithea", "moon", 40,
       parent_id="jupiter", kepler_key="jupiter",
       moon_orbit_au=_m(11_717_000), moon_period_days=259.22, moon_phase_deg=120.0, color="#776655",
       description="木星不规则卫星"),
    _b("pasiphae", "木卫八 帕西淮", "Pasiphae", "moon", 60,
       parent_id="jupiter", kepler_key="jupiter",
       moon_orbit_au=_m(23_409_000), moon_period_days=-743.65, moon_phase_deg=200.0, color="#665544",
       description="逆行不规则卫星"),
)

# 天王星小卫星
_URANUS_INNER = (
    _b("cordelia", "天卫六 科迪莉亚", "Cordelia", "moon", 40,
       parent_id="uranus", kepler_key="uranus",
       moon_orbit_au=_m(49_752), moon_period_days=0.427, color="#BBBBBB",
       description="天王星 ε 环牧羊卫星"),
    _b("ophelia", "天卫七 奥菲莉亚", "Ophelia", "moon", 43,
       parent_id="uranus", kepler_key="uranus",
       moon_orbit_au=_m(53_794), moon_period_days=0.493, moon_phase_deg=30.0, color="#AAAAAA",
       description="天王星 δ 环牧羊卫星"),
    _b("bianca", "天卫八 比安卡", "Bianca", "moon", 51,
       parent_id="uranus", kepler_key="uranus",
       moon_orbit_au=_m(59_166), moon_period_days=0.618, moon_phase_deg=50.0, color="#999999",
       description="天王星小卫星"),
    _b("cressida", "天卫九 克雷西达", "Cressida", "moon", 80,
       parent_id="uranus", kepler_key="uranus",
       moon_orbit_au=_m(61_780), moon_period_days=0.660, moon_phase_deg=70.0, color="#888888",
       description="可能未来解体的卫星"),
    _b("desdemona", "天卫十 德斯德蒙娜", "Desdemona", "moon", 64,
       parent_id="uranus", kepler_key="uranus",
       moon_orbit_au=_m(62_658), moon_period_days=0.674, moon_phase_deg=90.0, color="#777777",
       description="天王星小卫星"),
    _b("juliet", "天卫十一 朱丽叶", "Juliet", "moon", 94,
       parent_id="uranus", kepler_key="uranus",
       moon_orbit_au=_m(64_360), moon_period_days=0.700, moon_phase_deg=110.0, color="#666666",
       description="天王星小卫星"),
    _b("portia", "天卫十二 波蒂娅", "Portia", "moon", 135,
       parent_id="uranus", kepler_key="uranus",
       moon_orbit_au=_m(66_090), moon_period_days=0.728, moon_phase_deg=130.0, color="#555555",
       description="天王星小卫星"),
    _b("rosalind", "天卫十三 罗莎琳德", "Rosalind", "moon", 72,
       parent_id="uranus", kepler_key="uranus",
       moon_orbit_au=_m(69_940), moon_period_days=0.785, moon_phase_deg=150.0, color="#444444",
       description="天王星小卫星"),
    _b("belinda", "天卫十四 贝琳达", "Belinda", "moon", 128,
       parent_id="uranus", kepler_key="uranus",
       moon_orbit_au=_m(75_258), moon_period_days=0.869, moon_phase_deg=170.0, color="#333333",
       description="天王星小卫星"),
)

# 海王星小卫星
_NEPTUNE_INNER = (
    _b("naiad", "海卫三 奈阿德", "Naiad", "moon", 96,
       parent_id="neptune", kepler_key="neptune",
       moon_orbit_au=_m(48_224), moon_period_days=0.294, color="#AABBCC",
       description="海王星最内侧卫星"),
    _b("thalassa", "海卫四 塔拉萨", "Thalassa", "moon", 82,
       parent_id="neptune", kepler_key="neptune",
       moon_orbit_au=_m(50_074), moon_period_days=0.312, moon_phase_deg=30.0, color="#99AABB",
       description="海王星小卫星"),
    _b("despina", "海卫五 德斯皮娜", "Despina", "moon", 150,
       parent_id="neptune", kepler_key="neptune",
       moon_orbit_au=_m(52_526), moon_period_days=0.335, moon_phase_deg=60.0, color="#8899AA",
       description="海王星小卫星"),
    _b("galatea", "海卫六 伽拉忒亚", "Galatea", "moon", 176,
       parent_id="neptune", kepler_key="neptune",
       moon_orbit_au=_m(61_953), moon_period_days=0.429, moon_phase_deg=90.0, color="#778899",
       description="亚当斯环牧羊卫星"),
    _b("larissa", "海卫七 拉里萨", "Larissa", "moon", 194,
       parent_id="neptune", kepler_key="neptune",
       moon_orbit_au=_m(73_548), moon_period_days=0.555, moon_phase_deg=120.0, color="#667788",
       description="海王星内侧卫星"),
)

# 冥王星小卫星
_PLUTO_EXTRA = (
    _b("styx", "冥卫五 斯堤克斯", "Styx", "moon", 16,
       parent_id="pluto", kepler_key="pluto",
       moon_orbit_au=_m(42_656), moon_period_days=20.16, moon_phase_deg=100.0, color="#777777",
       description="冥王星小卫星"),
    _b("kerberos", "冥卫四 刻耳柏洛斯", "Kerberos", "moon", 12,
       parent_id="pluto", kepler_key="pluto",
       moon_orbit_au=_m(57_783), moon_period_days=32.17, moon_phase_deg=140.0, color="#666666",
       description="冥王星小卫星"),
)

# 更多小行星
_MORE_ASTEROIDS = (
    _b("apophis", "阿波菲斯", "Apophis", "asteroid", 0.37,
       kepler_key="apophis", semi_major_au=0.922, orbital_period_days=324.0,
       color="#AA8866", description="著名近地小行星，2029 近地飞越"),
    _b("toutatis", "图塔蒂斯", "Toutatis", "asteroid", 2.7,
       kepler_key="toutatis", semi_major_au=2.12, orbital_period_days=1474.0,
       color="#998877", description="近地小行星，雷达观测目标"),
    _b("didymos", "双生星", "Didymos", "asteroid", 0.85,
       kepler_key="didymos", semi_major_au=1.644, orbital_period_days=770.0,
       color="#887766", description="DART 撞击试验目标系统"),
    _b("itokawa", "丝川", "Itokawa", "asteroid", 0.35,
       kepler_key="itokawa", semi_major_au=1.324, orbital_period_days=556.0,
       color="#776655", description="隼鸟号采样返回近地天体"),
    _b("ida", "艾德加", "Ida", "asteroid", 31.0,
       kepler_key="ida", semi_major_au=2.861, orbital_period_days=1767.0,
       color="#908070", description="首颗被探测到有卫星的小行星"),
    _b("gaspra", "加斯普拉", "Gaspra", "asteroid", 12.2,
       kepler_key="gaspra", semi_major_au=2.209, orbital_period_days=1194.0,
       color="#807060", description="伽利略号飞越的小行星"),
    _b("mathilde", "玛蒂尔德", "Mathilde", "asteroid", 52.8,
       kepler_key="mathilde", semi_major_au=2.646, orbital_period_days=1570.0,
       color="#706050", description="NEAR 飞越的 C 型小行星"),
    _b("lutetia", "司曲星", "Lutetia", "asteroid", 121.0,
       kepler_key="lutetia", semi_major_au=2.436, orbital_period_days=1388.0,
       color="#A09080", description="罗塞塔号飞越小行星"),
    _b("achilles", "阿喀琉斯", "Achilles", "asteroid", 130.0,
       kepler_key="achilles", semi_major_au=5.197, orbital_period_days=4320.0,
       color="#B09070", description="木星 L4 拉格朗点小行星"),
    _b("patroclus", "帕特罗clus", "Patroclus", "asteroid", 140.0,
       kepler_key="patroclus", semi_major_au=5.215, orbital_period_days=4340.0,
       color="#A08060", description="木星 L5 特洛伊小行星"),
)

# 彗星（开普勒近似，历元附近）
_COMETS = (
    _b("halley", "哈雷彗星", "Halley", "comet", 11.0,
       kepler_key="halley", semi_major_au=17.834, orbital_period_days=27576.0,
       color="#88CCFF", description="周期约 76 年，人类首颗记录彗星"),
    _b("churyumov", "丘留莫夫-格拉西缅科", "67P/Churyumov-Gerasimenko", "comet", 4.1,
       kepler_key="churyumov", semi_major_au=3.46, orbital_period_days=2040.0,
       color="#AADDEE", description="罗塞塔号伴飞彗星"),
)

# 柯伊伯带补充
_MORE_TNO = (
    _b("salacia", "萨拉西亚", "Salacia", "dwarf_planet", 854,
       kepler_key="salacia", semi_major_au=42.18, orbital_period_days=98640.0,
       color="#BBAAAA", description="柯伊伯带天体，有卫星 Actaea"),
    _b("makemake_moon", "鸟神卫", "MK2", "moon", 175,
       parent_id="makemake", kepler_key="makemake",
       moon_orbit_au=_m(21_000), moon_period_days=12.4, color="#AAAAAA",
       description="鸟神星卫星（示意轨道）"),
)

# 艾德加卫星
_IDA_MOON = (
    _b("dactyl", "达克罗", "Dactyl", "moon", 1.4,
       parent_id="ida", kepler_key="ida",
       moon_orbit_au=_m(90), moon_period_days=0.965, color="#666666",
       description="艾德加小行星伴星"),
)

EXTRA_BODIES_2: tuple[BodyRecord, ...] = (
    _SATURN_RING_MOONS + _JUPITER_IRREGULAR + _URANUS_INNER + _NEPTUNE_INNER
    + _PLUTO_EXTRA + _MORE_ASTEROIDS + _COMETS + _MORE_TNO + _IDA_MOON
)
