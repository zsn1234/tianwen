"""
银河系模型：银心、旋臂、星团/星云地标 + 盘恒星场（程序化填充至银河尺度）。
内部计算：日心银道直角 (l,b,d 相对太阳)。
场景显示：默认以银心 Sgr A* 为原点 (galactic_center)，太阳约在 (-GC_DISTANCE, 0, 0) kly。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

import numpy as np

SceneOrigin = Literal["heliocentric", "galactic_center"]
DEFAULT_SCENE_ORIGIN: SceneOrigin = "galactic_center"

# 银河系结构参数（近似）
GC_DISTANCE_KLY = 8.178 * 3.26156  # 8.178 kpc
DISK_SCALE_KLY = 3.5 * 3.26156
DISK_RADIUS_KLY = 50.0
DISK_HEIGHT_KLY = 0.3
HALO_RADIUS_KLY = 55.0

Category = Literal[
    "center", "arm", "nebula", "open_cluster", "globular",
    "bright_star", "association", "structure",
]


@dataclass(frozen=True)
class GalacticObject:
    name_zh: str
    category: Category
    l_deg: float
    b_deg: float
    d_kly: float

    @property
    def xyz_kly(self) -> tuple[float, float, float]:
        return galactic_to_helio_kly(self.l_deg, self.b_deg, self.d_kly)


def galactic_to_helio_kly(l_deg: float, b_deg: float, d_kly: float) -> tuple[float, float, float]:
    """银道坐标 (l, b, 距太阳 kly) -> 日心直角坐标 (kly)。"""
    l = math.radians(l_deg % 360.0)
    b = math.radians(b_deg)
    x = d_kly * math.cos(b) * math.cos(l)
    y = d_kly * math.cos(b) * math.sin(l)
    z = d_kly * math.sin(b)
    return x, y, z


_GC_OFFSET_HELIO: tuple[float, float, float] | None = None


def gc_offset_helio_kly() -> tuple[float, float, float]:
    """银心 Sgr A* 在日心银道直角系中的位置。"""
    global _GC_OFFSET_HELIO
    if _GC_OFFSET_HELIO is None:
        _GC_OFFSET_HELIO = galactic_to_helio_kly(0.0, 0.0, GC_DISTANCE_KLY)
    return _GC_OFFSET_HELIO


def to_scene_kly(
    x_helio: float,
    y_helio: float,
    z_helio: float,
    *,
    origin: SceneOrigin = DEFAULT_SCENE_ORIGIN,
) -> tuple[float, float, float]:
    """日心直角 kly → 场景直角 kly（默认减去银心偏移，使银心位于原点）。"""
    if origin == "heliocentric":
        return x_helio, y_helio, z_helio
    ox, oy, oz = gc_offset_helio_kly()
    return x_helio - ox, y_helio - oy, z_helio - oz


def shift_xyz_array(
    xyz: np.ndarray,
    *,
    origin: SceneOrigin = DEFAULT_SCENE_ORIGIN,
) -> np.ndarray:
    """批量平移场景坐标（N×3）。"""
    if origin == "heliocentric" or xyz.size == 0:
        return xyz
    ox, oy, oz = gc_offset_helio_kly()
    out = np.asarray(xyz, dtype=float).copy()
    out[:, 0] -= ox
    out[:, 1] -= oy
    out[:, 2] -= oz
    return out


def shift_polyline(
    points: list[tuple[float, float, float]],
    *,
    origin: SceneOrigin = DEFAULT_SCENE_ORIGIN,
) -> list[tuple[float, float, float]]:
    return [to_scene_kly(x, y, z, origin=origin) for x, y, z in points]


def equatorial_to_galactic(ra_deg: float, dec_deg: float) -> tuple[float, float]:
    """ICRS 赤道坐标 (RA°, Dec°) → 银道 (l°, b°)，J2000。"""
    ra = math.radians(ra_deg % 360.0)
    dec = math.radians(dec_deg)
    ra_ngp = math.radians(192.85948)
    dec_ngp = math.radians(27.12825)
    l_ncp = math.radians(122.93192)
    sin_b = (
        math.sin(dec) * math.sin(dec_ngp)
        + math.cos(dec) * math.cos(dec_ngp) * math.cos(ra - ra_ngp)
    )
    b = math.degrees(math.asin(max(-1.0, min(1.0, sin_b))))
    y = math.cos(dec) * math.sin(ra - ra_ngp)
    x = (
        math.sin(dec) * math.cos(dec_ngp)
        - math.cos(dec) * math.sin(dec_ngp) * math.cos(ra - ra_ngp)
    )
    l = math.degrees(math.atan2(y, x) + l_ncp) % 360.0
    return l, b


def equatorial_to_helio_kly(ra_deg: float, dec_deg: float, distance_kly: float) -> tuple[float, float, float]:
    """赤道坐标 + 距离 (kly) → 日心直角 kly（与银道地标同一坐标系）。"""
    l, b = equatorial_to_galactic(ra_deg, dec_deg)
    return galactic_to_helio_kly(l, b, distance_kly)


def ly_to_kly(distance_ly: float) -> float:
    return distance_ly / 1000.0


def helio_ecliptic_au_to_galactic(
    x_au: float,
    y_au: float,
    z_au: float,
    *,
    kly_per_au: float = 1.0,
) -> tuple[float, float, float, float, float, float]:
    """
    日心黄道直角 (AU, J2000) → 日心银道直角 (kly) 与银经/银纬/显示距离。
    与邻近星、银河地标使用同一银道坐标系。
    """
    from .observe import ecliptic_lon_lat_deg, ecliptic_to_equatorial

    r_au = math.sqrt(x_au * x_au + y_au * y_au + z_au * z_au)
    if r_au < 1e-20:
        return 0.0, 0.0, 0.0, 0.0, 0.0, 0.0
    lon, lat = ecliptic_lon_lat_deg(x_au, y_au, z_au)
    ra, dec = ecliptic_to_equatorial(lon, lat)
    l_deg, b_deg = equatorial_to_galactic(ra, dec)
    d_kly = r_au * kly_per_au
    xk, yk, zk = galactic_to_helio_kly(l_deg, b_deg, d_kly)
    return xk, yk, zk, l_deg, b_deg, d_kly


def ecliptic_kly_path_to_galactic_kly(
    points: list[tuple[float, float, float] | None],
    *,
    kly_per_au: float,
) -> list[tuple[float, float, float] | None]:
    """将黄道 kly 折线（含 None 分段）变换到银道 kly。"""
    s = kly_per_au if kly_per_au > 1e-12 else 1.0
    out: list[tuple[float, float, float] | None] = []
    for p in points:
        if p is None:
            out.append(None)
            continue
        xk, yk, zk, _, _, _ = helio_ecliptic_au_to_galactic(
            p[0] / s, p[1] / s, p[2] / s, kly_per_au=s,
        )
        out.append((xk, yk, zk))
    return out


def kly_to_ly(kly: float) -> float:
    return kly * 1000.0


# ---------------------------------------------------------------------------
# 地标：银心、臂、星云、星团、亮星（l°, b°, d_kly）
# ---------------------------------------------------------------------------
LANDMARKS: tuple[GalacticObject, ...] = (
    # 银心/太阳由 galaxy_catalog.build_navigable_catalog 单独注入，此处不重复
    GalacticObject("银棒 中心", "structure", 0.5, 0.0, GC_DISTANCE_KLY * 0.5),
    # 本地臂 / 猎户臂附近
    GalacticObject("猎户臂(本地)", "arm", 180.0, 0.0, 8.0),
    GalacticObject("昴星团 M45", "open_cluster", 167.0, -23.5, 0.44),
    GalacticObject("猎户座大星云 M42", "nebula", 209.0, -19.4, 0.41),
    GalacticObject("玫瑰星云 NGC2237", "nebula", 167.0, -2.0, 1.6),
    GalacticObject("蟹状星云 M1", "nebula", 184.6, -5.8, 2.0),
    GalacticObject("鹰状星云 M16", "nebula", 27.0, 1.0, 2.2),
    GalacticObject("礁湖星云 M8", "nebula", 6.0, -5.5, 1.6),
    GalacticObject("三叶星云 M20", "nebula", 6.0, -2.0, 1.7),
    GalacticObject("船底座 η区", "nebula", 287.0, -0.5, 2.3),
    GalacticObject("船底座大星云", "nebula", 287.5, -0.8, 2.4),
    GalacticObject("北美星云", "nebula", 84.0, 1.0, 0.68),
    GalacticObject("鹈鹕星云", "nebula", 90.0, 3.5, 0.55),
    GalacticObject("哑铃星云 M27", "nebula", 57.0, 23.0, 0.41),
    GalacticObject("环状星云 M57", "nebula", 74.0, 41.0, 0.7),
    GalacticObject("螺旋星云 M76", "nebula", 122.0, 41.0, 0.78),
    GalacticObject("ω 星云 M17", "nebula", 7.0, -0.5, 1.7),
    GalacticObject("人马座恒星形成区", "association", 6.0, -3.0, 1.5),
    GalacticObject("盾牌座恒星形成区", "association", 28.0, 2.0, 1.2),
    GalacticObject("英仙座双星团", "open_cluster", 136.0, -1.0, 2.2),
    GalacticObject("昴宿增十二区域", "association", 170.0, -20.0, 0.5),
    GalacticObject("金牛座 T 星协", "association", 173.0, -17.0, 0.14),
    GalacticObject("仙王座 δ 星协", "association", 73.0, 2.0, 0.6),
    GalacticObject("天鹅座 OB2", "association", 80.0, -1.0, 1.5),
    GalacticObject("巨蟹座 M44", "open_cluster", 205.0, 32.0, 0.18),
    GalacticObject("武仙座 M13", "globular", 289.0, 37.0, 7.2),
    GalacticObject("武仙座 M92", "globular", 260.0, 34.0, 8.1),
    GalacticObject("武仙座 M68", "globular", 189.0, 61.0, 10.4),
    GalacticObject("蛇夫座 M10", "globular", 6.0, 16.0, 4.4),
    GalacticObject("蛇夫座 M12", "globular", 21.0, 2.0, 5.2),
    GalacticObject("蛇夫座 M14", "globular", 3.0, 15.0, 9.3),
    GalacticObject("人马座 M22", "globular", 9.0, -8.0, 3.2),
    GalacticObject("人马座 M28", "globular", 7.0, -25.0, 5.8),
    GalacticObject("人马座 M54", "globular", 5.0, -14.0, 17.0),
    GalacticObject("人马座 M69", "globular", 277.0, -31.0, 9.8),
    GalacticObject("人马座 M70", "globular", 280.0, -31.0, 9.8),
    GalacticObject("人马座 ω 星团", "globular", 1.0, -11.0, 5.5),
    GalacticObject("天蝎座 M4", "globular", 16.0, -28.0, 2.2),
    GalacticObject("天蝎座 M80", "globular", 12.0, -11.0, 10.0),
    GalacticObject("盾牌座 M71", "globular", 20.0, -9.0, 4.0),
    GalacticObject("天鹰座 M11", "open_cluster", 19.0, -6.0, 2.1),
    GalacticObject("飞马座 M15", "globular", 42.0, -15.0, 10.4),
    GalacticObject("宝瓶座 M2", "globular", 53.0, -50.0, 11.5),
    GalacticObject("宝瓶座 M72", "globular", 53.0, -47.0, 17.6),
    GalacticObject("宝瓶座 M73", "globular", 47.0, -43.0, 7.4),
    GalacticObject("宝瓶座 M30", "globular", 25.0, -46.0, 8.1),
    GalacticObject("摩羯座 M55", "globular", 11.0, -18.0, 5.4),
    GalacticObject("南冕座 η 星协", "association", 286.0, 1.0, 0.55),
    GalacticObject("船帆座超新星残骸", "nebula", 263.0, -3.0, 0.82),
    GalacticObject("船帆座脉冲星风云", "nebula", 263.5, -3.0, 0.84),
    GalacticObject("大麦哲伦云", "structure", 280.5, -32.9, 48.5),
    GalacticObject("小麦哲伦云", "structure", 302.8, -44.3, 61.0),
    GalacticObject("人马座矮椭圆星系", "structure", 5.0, -14.0, 17.0),
    GalacticObject("大犬座矮星系", "structure", 236.0, 8.0, 8.0),
    GalacticObject("室女座矮星系", "structure", 284.0, 74.0, 28.0),
    GalacticObject("英仙臂 示踪", "arm", 120.0, 0.0, 12.0),
    GalacticObject("英仙臂 示踪", "arm", 135.0, 1.0, 14.0),
    GalacticObject("英仙臂 示踪", "arm", 150.0, 0.5, 16.0),
    GalacticObject("盾牌-半人马臂", "arm", 30.0, -2.0, 10.0),
    GalacticObject("盾牌-半人马臂", "arm", 20.0, -3.0, 8.0),
    GalacticObject("盾牌-半人马臂", "arm", 10.0, -4.0, 6.0),
    GalacticObject("人马臂 内侧", "arm", 350.0, 0.0, 6.0),
    GalacticObject("人马臂 内侧", "arm", 340.0, -1.0, 8.0),
    GalacticObject("人马臂 内侧", "arm", 330.0, -2.0, 10.0),
    GalacticObject("外臂 示踪", "arm", 240.0, 0.0, 22.0),
    GalacticObject("外臂 示踪", "arm", 250.0, 1.0, 28.0),
    GalacticObject("外臂 示踪", "arm", 260.0, 0.0, 35.0),
    GalacticObject("北银冠", "structure", 90.0, 22.0, 0.3),
    GalacticObject("南银冠", "structure", 270.0, -23.0, 0.3),
)

# 补充亮星（分布在各象限）
_BRIGHT_STARS: tuple[GalacticObject, ...] = tuple(
    GalacticObject(f"银道亮星-{i}", "bright_star", float(i * 360 / 48), (i % 5 - 2) * 2.0, 0.5 + (i % 8) * 0.4)
    for i in range(48)
)

# 球状星团采样（覆盖全银河）
_GLOBULAR_SAMPLE: tuple[GalacticObject, ...] = tuple(
    GalacticObject(
        f"球状星团 G{i}",
        "globular",
        float((i * 137.5) % 360),
        float(((i * 23) % 17) - 8),
        5.0 + (i % 25) * 1.2,
    )
    for i in range(120)
)

# 疏散星团 / 星云采样
_NEBULA_SAMPLE: tuple[GalacticObject, ...] = tuple(
    GalacticObject(
        f"恒星形成区 H{i}",
        "nebula",
        float((i * 97) % 360),
        float(((i * 11) % 9) - 4),
        0.8 + (i % 20) * 1.5,
    )
    for i in range(80)
)


def spiral_arm_polylines() -> list[tuple[str, np.ndarray]]:
    """四条旋臂示意折线（日心 kly 坐标）。"""
    arms: list[tuple[str, list[tuple[float, float, float]]]] = [
        ("人马-盾牌臂", [(350, -2, 5), (340, -1, 8), (20, -2, 10), (30, -1, 12), (50, 0, 15)]),
        ("英仙臂", [(120, 0, 10), (135, 1, 14), (150, 0, 18), (165, -1, 22), (180, 0, 26)]),
        ("外臂", [(240, 0, 20), (250, 1, 28), (260, 0, 35), (270, -1, 42), (280, 0, 48)]),
        ("诺玛臂", [(320, -3, 6), (310, -2, 10), (300, -1, 14), (290, 0, 18)]),
        ("本地臂", [(160, -20, 0.5), (180, -10, 0.6), (200, 0, 0.7), (220, 5, 0.8), (240, 0, 1.0)]),
    ]
    out: list[tuple[str, np.ndarray]] = []
    for name, pts in arms:
        xyz = np.array([galactic_to_helio_kly(l, b, d) for l, b, d in pts])
        out.append((name, xyz))
    return out


def generate_disk_star_field(
    n: int = 12000,
    *,
    seed: int = 42,
    r_max_kly: float = DISK_RADIUS_KLY,
) -> np.ndarray:
    """程序化银盘恒星场（指数盘 + 银道面厚度）。"""
    rng = np.random.default_rng(seed)
    l = rng.uniform(0, 360, n)
    b = rng.normal(0, 3.0, n)
    u = rng.uniform(0, 1, n)
    r = -DISK_SCALE_KLY * np.log(1 - u * (1 - math.exp(-r_max_kly / DISK_SCALE_KLY)))
    z_scale = DISK_HEIGHT_KLY * np.exp(-r / (2 * DISK_SCALE_KLY))
    z = rng.normal(0, 1, n) * z_scale
    b_rad = np.radians(b)
    l_rad = np.radians(l)
    d = np.sqrt(r * r + z * z)
    x = d * np.cos(b_rad) * np.cos(l_rad)
    y = d * np.cos(b_rad) * np.sin(l_rad)
    zc = d * np.sin(b_rad)
    return np.column_stack([x, y, zc])


def generate_halo_star_field(n: int = 2500, *, seed: int = 43) -> np.ndarray:
    """银晕恒星（近似球对称）。"""
    rng = np.random.default_rng(seed)
    u = rng.uniform(0, 1, n)
    r = HALO_RADIUS_KLY * (u ** (1 / 3))
    cos_theta = rng.uniform(-1, 1, n)
    phi = rng.uniform(0, 2 * math.pi, n)
    sin_theta = np.sqrt(1 - cos_theta * cos_theta)
    x = r * sin_theta * np.cos(phi)
    y = r * sin_theta * np.sin(phi)
    z = r * cos_theta
    return np.column_stack([x, y, z])


# 暂不显示：河外/独立伴星系（当前只做银河系本体）
EXCLUDED_EXTERNAL_GALAXIES: frozenset[str] = frozenset({
    "大麦哲伦云",
    "小麦哲伦云",
    "人马座矮椭圆星系",
    "大犬座矮星系",
    "室女座矮星系",
})


def _messier_number(name_zh: str) -> int | None:
    import re
    m = re.search(r"M(\d+)", name_zh)
    return int(m.group(1)) if m else None


def real_landmarks(*, milky_way_only: bool = True) -> list[GalacticObject]:
    """具名真实地标（星云、星团等），不含程序化填充点；默认不含河外星系。"""
    seen: set[str] = set()
    seen_messier: set[int] = set()
    out: list[GalacticObject] = []
    for o in LANDMARKS:
        if milky_way_only and o.name_zh in EXCLUDED_EXTERNAL_GALAXIES:
            continue
        if o.name_zh in ("太阳", "银心 Sgr A*"):
            continue
        mz = _messier_number(o.name_zh)
        if mz is not None:
            if mz in seen_messier:
                continue
            seen_messier.add(mz)
        key = f"{o.name_zh}|{o.l_deg:.2f}|{o.d_kly:.4f}"
        if key in seen:
            continue
        if o.d_kly <= 0:
            continue
        seen.add(key)
        out.append(o)
    return out


def schematic_landmarks() -> list[GalacticObject]:
    """程序化示意点（银道亮星采样、星团/星云填充），仅作背景密度。"""
    objs = list(_BRIGHT_STARS) + list(_GLOBULAR_SAMPLE) + list(_NEBULA_SAMPLE)
    return [o for o in objs if o.d_kly > 0]


def all_landmarks(*, include_schematic: bool = True) -> list[GalacticObject]:
    objs = list(real_landmarks())
    if include_schematic:
        objs.extend(schematic_landmarks())
    return objs


def galaxy_plot_limit_kly() -> float:
    return DISK_RADIUS_KLY + 5.0


_CATEGORY_STYLE: dict[Category, dict] = {
    "center": {"c": "#FFDD44", "s": 120, "marker": "o", "alpha": 1.0},
    "structure": {"c": "#AA88FF", "s": 40, "marker": "s", "alpha": 0.85},
    "arm": {"c": "#44AAFF", "s": 18, "marker": ".", "alpha": 0.7},
    "nebula": {"c": "#44FFDD", "s": 28, "marker": "^", "alpha": 0.85},
    "open_cluster": {"c": "#88FF88", "s": 32, "marker": "D", "alpha": 0.9},
    "globular": {"c": "#FFAA66", "s": 22, "marker": "o", "alpha": 0.8},
    "bright_star": {"c": "#FFFFFF", "s": 12, "marker": ".", "alpha": 0.6},
    "association": {"c": "#FF88CC", "s": 35, "marker": "p", "alpha": 0.85},
}
