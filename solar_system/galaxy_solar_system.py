"""银河系视图中的太阳系：真实历元日心位置 + 显示比例尺。"""

from __future__ import annotations

import math
from typing import Any
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache

from .catalog import BodyRecord, all_bodies, get_body as get_catalog_body
from .galaxy_catalog import GalaxyBody

# 银河图中 1 AU 对应的 kly（显示夸大比例；相对位置仍与真实日心一致）
DISPLAY_KLY_PER_AU = 0.12
DISPLAY_KLY_PER_AU_MIN = 0.04
DISPLAY_KLY_PER_AU_MAX = 0.40


def set_display_kly_per_au(kly_per_au: float) -> float:
    """设置太阳系在银河图中的显示比例尺（kly/AU）。"""
    global DISPLAY_KLY_PER_AU
    v = max(DISPLAY_KLY_PER_AU_MIN, min(DISPLAY_KLY_PER_AU_MAX, float(kly_per_au)))
    if abs(v - DISPLAY_KLY_PER_AU) > 1e-9:
        DISPLAY_KLY_PER_AU = v
        clear_solar_layout_cache()
        try:
            from .galaxy_catalog import catalog_includes_solar_positions, invalidate_galaxy_catalog
            if catalog_includes_solar_positions():
                invalidate_galaxy_catalog()
        except ImportError:
            pass
    return DISPLAY_KLY_PER_AU


def display_kly_per_au() -> float:
    return DISPLAY_KLY_PER_AU

# 代表性卫星（父天体为行星/矮行星）
_MOON_IDS: tuple[str, ...] = (
    "moon",
    "phobos", "deimos",
    "io", "europa", "ganymede", "callisto",
    "titan", "enceladus",
    "charon",
)

# 小行星带 / 柯伊伯带示意（平均距离 AU）
_ASTEROID_BELT_AU = 2.8
_KUIPER_BELT_AU = 42.0


@dataclass(frozen=True)
class SolarLayout:
    """太阳系在日心坐标中的布局（真实 AU → 显示 kly）。"""

    body: GalaxyBody
    catalog: BodyRecord
    orbit_ring_au: float | None = None
    kepler_key: str | None = None


def _resolve_when(when: datetime | None) -> datetime:
    if when is None:
        return datetime.now(timezone.utc)
    if when.tzinfo is None:
        return when.replace(tzinfo=timezone.utc)
    return when.astimezone(timezone.utc)


def _au_to_kly(x_au: float, y_au: float, z_au: float) -> tuple[float, float, float]:
    s = DISPLAY_KLY_PER_AU
    return x_au * s, y_au * s, z_au * s


def solar_display_ids(*, scope: str = "all") -> tuple[str, ...]:
    """
    太阳系显示列表。
    scope: all | major | major_moons
      - major: 太阳 + 行星/矮行星（无卫星、小行星、彗星）
      - major_moons: major + 主要卫星
    """
    if scope == "all":
        return tuple(r.id for r in all_bodies())
    ids: list[str] = []
    seen: set[str] = set()
    for rec in all_bodies():
        if rec.body_type not in ("planet", "dwarf_planet", "star"):
            continue
        if rec.id in seen:
            continue
        seen.add(rec.id)
        ids.append(rec.id)
    if "sun" in seen:
        ids.remove("sun")
        ids.insert(0, "sun")
    elif "sun" not in ids:
        ids.insert(0, "sun")
    if scope == "major_moons":
        for mid in _MOON_IDS:
            if mid not in ids:
                ids.append(mid)
    return tuple(ids)


def _notes_for_record(
    rec: BodyRecord,
    *,
    distance_au: float,
    x_au: float,
    y_au: float,
    z_au: float,
    epoch_utc: str,
    engine: str,
) -> str:
    parts: list[str] = []
    if rec.description:
        parts.append(rec.description)
    if distance_au == distance_au:
        parts.append(f"历元 {epoch_utc[:19]}Z 日心距 {distance_au:.4f} AU。")
        parts.append(f"日心直角坐标 ({x_au:.4f}, {y_au:.4f}, {z_au:.4f}) AU。")
    if rec.semi_major_au:
        parts.append(f"轨道半长径约 {rec.semi_major_au:.3f} AU。")
    if rec.diameter_km:
        parts.append(f"直径约 {rec.diameter_km:,.0f} km。")
    if rec.parent_id:
        parent = get_catalog_body(rec.parent_id)
        parts.append(f"绕 {parent.name_zh} 运行。")
    parts.append(f"位置引擎: {engine}。")
    return " ".join(parts)


_LAYOUT_CACHE: dict[tuple[str, float, str], list[SolarLayout]] = {}
_BODY_BY_ID_CACHE: dict[tuple[str, float, str], dict[str, GalaxyBody]] = {}


def clear_solar_layout_cache() -> None:
    _LAYOUT_CACHE.clear()
    _BODY_BY_ID_CACHE.clear()
    _kepler_orbit_cached.cache_clear()


def build_solar_system_bodies(
    when: datetime | None = None,
    *,
    scope: str = "all",
) -> list[SolarLayout]:
    """按真实历元计算日心位置（JPL / DE421），同历元+比例尺+范围缓存。"""
    when = _resolve_when(when)
    key = (when.isoformat(), round(display_kly_per_au(), 6), scope)
    if key not in _LAYOUT_CACHE:
        _LAYOUT_CACHE[key] = _compute_solar_layouts(when, scope=scope)
        _BODY_BY_ID_CACHE[key] = {lo.body.id: lo.body for lo in _LAYOUT_CACHE[key]}
    return _LAYOUT_CACHE[key]


def solar_body_by_id(
    body_id: str,
    when: datetime | None = None,
    *,
    scope: str = "major_moons",
) -> GalaxyBody | None:
    """按 id 取太阳系天体（复用布局缓存，避免重复遍历）。"""
    if not is_solar_body(body_id):
        return None
    bid = "sol_sun" if body_id == "sun" else body_id
    when = _resolve_when(when)
    key = (when.isoformat(), round(display_kly_per_au(), 6), scope)
    if key not in _BODY_BY_ID_CACHE:
        build_solar_system_bodies(when, scope=scope)
    return _BODY_BY_ID_CACHE.get(key, {}).get(bid)


def _compute_solar_layouts(when: datetime, *, scope: str = "all") -> list[SolarLayout]:
    from .model_cache import get_model

    model = get_model(
        when, frame="heliocentric", origin_id="sun", prefer_high_precision=True,
    )
    pos_by_id = {p.name: p for p in model.get_positions()}
    epoch_utc = when.isoformat()
    engine = model.engine

    out: list[SolarLayout] = []
    for bid in solar_display_ids(scope=scope):
        try:
            rec = get_catalog_body(bid)
        except KeyError:
            continue
        p = pos_by_id.get(bid)
        if p is None:
            continue
        if p.distance_au != p.distance_au:
            continue

        from .milky_way import helio_ecliptic_au_to_galactic

        x_kly, y_kly, z_kly, l_deg, b_deg, d_kly = helio_ecliptic_au_to_galactic(
            p.x_au, p.y_au, p.z_au, kly_per_au=DISPLAY_KLY_PER_AU,
        )
        orbit_au = rec.semi_major_au if rec.kepler_key else rec.moon_orbit_au
        gb = GalaxyBody(
            id=f"sol_{rec.id}",
            name_zh=rec.name_zh,
            category=f"solar_{rec.body_type}",
            l_deg=l_deg,
            b_deg=b_deg,
            d_kly=d_kly,
            x_kly=x_kly,
            y_kly=y_kly,
            z_kly=z_kly,
            messier=None,
            notes=_notes_for_record(
                rec,
                distance_au=p.distance_au,
                x_au=p.x_au,
                y_au=p.y_au,
                z_au=p.z_au,
                epoch_utc=epoch_utc,
                engine=engine,
            ),
            realm="solar_system",
            catalog_id=rec.id,
            semi_major_au=rec.semi_major_au,
            diameter_km=rec.diameter_km,
            color_hex=rec.color,
            parent_id=rec.parent_id,
            distance_au=p.distance_au,
            x_au=p.x_au,
            y_au=p.y_au,
            z_au=p.z_au,
            epoch_utc=epoch_utc,
            engine=engine,
        )
        out.append(SolarLayout(
            body=gb,
            catalog=rec,
            orbit_ring_au=orbit_au,
            kepler_key=rec.kepler_key,
        ))
    return out


def orbit_ring_polyline(
    au: float,
    *,
    n: int = 72,
    scene_origin: str | None = None,
) -> list[tuple[float, float, float]]:
    """黄道面内以半长径为半径的轨道示意，变换到场景银道 kly。"""
    from .milky_way import (
        DEFAULT_SCENE_ORIGIN,
        ecliptic_kly_path_to_galactic_kly,
        to_scene_kly,
    )

    o = scene_origin or DEFAULT_SCENE_ORIGIN
    theta = [math.radians(i * 360 / n) for i in range(n + 1)]
    r = au * DISPLAY_KLY_PER_AU
    ecl = [(r * math.cos(t), r * math.sin(t), 0.0) for t in theta]
    gal = ecliptic_kly_path_to_galactic_kly(ecl, kly_per_au=DISPLAY_KLY_PER_AU)
    return [
        to_scene_kly(p[0], p[1], p[2], origin=o)  # type: ignore[arg-type]
        for p in gal
        if p is not None
    ]


@lru_cache(maxsize=96)
def _kepler_orbit_cached(
    kepler_key: str,
    epoch_iso: str,
    n: int,
    kly_per_au: float,
) -> tuple[tuple[float, float, float], ...]:
    from .jpl_approx import _ELEMENTS, _helio_ecliptic, _julian_ephemeris_date

    if kepler_key not in _ELEMENTS:
        return ()
    when = datetime.fromisoformat(epoch_iso)
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    T0 = (_julian_ephemeris_date(when) - 2451545.0) / 36525.0
    el = _ELEMENTS[kepler_key]
    a = el[0] + el[1] * T0
    period_century = (365.25 * (a ** 1.5)) / 36525.0
    if period_century <= 0:
        return ()
    pts: list[tuple[float, float, float]] = []
    s = kly_per_au
    for i in range(n + 1):
        T = T0 + period_century * i / n
        x, y, z = _helio_ecliptic(kepler_key, T)
        pts.append((x * s, y * s, z * s))
    return tuple(pts)


def kepler_orbit_polyline(
    kepler_key: str,
    when: datetime | None = None,
    *,
    n: int = 72,
    scene_origin: str | None = None,
) -> list[tuple[float, float, float]]:
    """沿开普勒轨道采样一整圈，场景银道 kly（默认银心为原点）。"""
    from .milky_way import DEFAULT_SCENE_ORIGIN, ecliptic_kly_path_to_galactic_kly, to_scene_kly

    when = _resolve_when(when)
    kpa = round(display_kly_per_au(), 6)
    o = scene_origin or DEFAULT_SCENE_ORIGIN
    rows = _kepler_orbit_cached(kepler_key, when.isoformat(), n, kpa)
    flat: list[tuple[float, float, float] | None] = list(rows)
    gal = ecliptic_kly_path_to_galactic_kly(flat, kly_per_au=kpa)
    return [
        to_scene_kly(p[0], p[1], p[2], origin=o)  # type: ignore[arg-type]
        for p in gal
        if p is not None
    ]


def _belt_au_default(zone_name: str, fallback: float) -> float:
    try:
        from .rings_viz import belt_radius_au

        return belt_radius_au(zone_name, fallback)
    except Exception:
        return fallback


def asteroid_belt_ring(*, scene_origin: str | None = None) -> list[tuple[float, float, float]]:
    au = _belt_au_default("asteroid_belt", _ASTEROID_BELT_AU)
    return orbit_ring_polyline(au, scene_origin=scene_origin)


def kuiper_belt_ring(*, scene_origin: str | None = None) -> list[tuple[float, float, float]]:
    au = _belt_au_default("kuiper_belt", _KUIPER_BELT_AU)
    return orbit_ring_polyline(au, scene_origin=scene_origin)


def solar_system_catalog_ids() -> list[str]:
    return [f"sol_{bid}" for bid in solar_display_ids()]


def is_solar_body(body_id: str) -> bool:
    return body_id.startswith("sol_") or body_id == "sun"


_MAJOR_VIEW_IDS = frozenset({
    "sun", "mercury", "venus", "earth", "mars",
    "jupiter", "saturn", "uranus", "neptune", "pluto",
})


def _layouts_for_viewport(
    layouts: list[SolarLayout] | None,
    scope: str,
) -> list[SolarLayout]:
    if not layouts:
        return []
    if scope == "all":
        return layouts
    out = [
        lo for lo in layouts
        if lo.catalog.id in _MAJOR_VIEW_IDS or lo.body.id == "sol_sun"
    ]
    return out or layouts


def solar_extent_kly(
    layouts: list[SolarLayout] | None = None,
    *,
    scope: str = "all",
) -> float:
    """太阳系在日心夸大坐标中的半径 (kly)；major 视野不含小行星/彗星外轨。"""
    if layouts:
        view = _layouts_for_viewport(layouts, scope)
        return max((lo.body.d_kly for lo in view), default=0.05)
    return 30.0 * DISPLAY_KLY_PER_AU


def camera_solar_system(
    layouts: list[SolarLayout] | None = None,
    *,
    focus_id: str | None = None,
    scope: str = "all",
) -> dict:
    """根据当前太阳系范围自动调整俯视相机；可选聚焦某天体。"""
    max_r = solar_extent_kly(layouts, scope=scope)
    cx, cy, cz = 0.0, 0.0, 0.0
    if focus_id and layouts:
        for lo in layouts:
            if lo.body.id == focus_id:
                cx, cy, cz = lo.body.x_kly, lo.body.y_kly, lo.body.z_kly
                break
    dist = math.sqrt(cx * cx + cy * cy + cz * cz) or 0.0
    # 正俯视黄道面：相机在中心正上方，略抬高以容纳外行星
    z_eye = max(0.35, max_r * 2.8 + dist * 0.15)
    return {
        "eye": {"x": cx, "y": cy, "z": cz + z_eye},
        "up": {"x": 0, "y": 1, "z": 0},
        "center": {"x": cx, "y": cy, "z": cz},
    }


def camera_solar_system_oblique(
    layouts: list[SolarLayout] | None = None,
    *,
    focus_id: str | None = None,
    scope: str = "all",
) -> dict:
    """斜视三维相机：展示黄道倾角与行星高度，可拖动旋转。"""
    max_r = solar_extent_kly(layouts, scope=scope)
    cx, cy, cz = 0.0, 0.0, 0.0
    if focus_id and layouts:
        for lo in layouts:
            if lo.body.id == focus_id:
                cx, cy, cz = lo.body.x_kly, lo.body.y_kly, lo.body.z_kly
                break
    dist = math.sqrt(cx * cx + cy * cy + cz * cz) or 0.0
    span = max(0.4, max_r * 2.4 + dist * 0.25)
    return {
        "eye": {
            "x": cx + span * 0.9,
            "y": cy - span * 0.65,
            "z": cz + span * 0.75,
        },
        "up": {"x": 0, "y": 0, "z": 1},
        "center": {"x": cx, "y": cy, "z": cz},
    }


def resolve_solar_camera(
    camera: str,
    layouts: list[SolarLayout] | None,
    *,
    focus_id: str | None = None,
    scope: str = "all",
) -> dict:
    """太阳系相机：solar_system=黄道俯视；其余（local/focus 等）=斜视三维。"""
    if camera == "solar_system":
        return camera_solar_system(layouts, focus_id=focus_id, scope=scope)
    return camera_solar_system_oblique(layouts, focus_id=focus_id, scope=scope)


def solar_view_use_cube_axes(camera: str) -> bool:
    return camera != "solar_system"


def camera_solar_shell_overview(shell_radius_kly: float) -> dict:
    """天球视图：俯视日心，容纳整圈邻近星系示意点。"""
    r = max(0.42, float(shell_radius_kly))
    z_eye = max(0.55, r * 2.15)
    return {
        "eye": {"x": 0.0, "y": 0.0, "z": z_eye},
        "up": {"x": 0, "y": 1, "z": 0},
        "center": {"x": 0.0, "y": 0.0, "z": 0.0},
    }


def solar_shell_axis_ranges(shell_radius_kly: float) -> dict[str, list[float]]:
    max_r = max(float(shell_radius_kly), 0.42) * 1.06
    z_half = max(0.02, max_r * 0.10)
    return {
        "x": [-max_r, max_r],
        "y": [-max_r, max_r],
        "z": [-z_half, z_half],
    }


def solar_scene_axis_ranges(
    layouts: list[SolarLayout] | None = None,
    *,
    focus_id: str | None = None,
    scope: str = "all",
    galaxy_shell_radius_kly: float = 0.0,
    focus_xyz: tuple[float, float, float] | None = None,
    cube: bool = False,
) -> dict[str, list[float]]:
    """太阳系视角下的坐标轴范围，避免银河尺度把局部压成一点。"""
    max_r = solar_extent_kly(layouts, scope=scope) * 1.08
    if galaxy_shell_radius_kly > 0:
        max_r = max(max_r, galaxy_shell_radius_kly * 1.05)
    cx, cy, cz = 0.0, 0.0, 0.0
    if focus_xyz is not None:
        cx, cy, cz = focus_xyz
        max_r = max(max_r, galaxy_shell_radius_kly * 0.55, 0.35)
    elif focus_id and layouts:
        for lo in layouts:
            if lo.body.id == focus_id:
                cx, cy, cz = lo.body.x_kly, lo.body.y_kly, lo.body.z_kly
                max_r = max(max_r, lo.body.d_kly * 2.5 + max_r * 0.15)
                break
    z_half = max_r if cube else max(0.02, max_r * 0.10)
    return {
        "x": [cx - max_r, cx + max_r],
        "y": [cy - max_r, cy + max_r],
        "z": [cz - z_half, cz + z_half],
    }


def apply_solar_scene_axes(
    scene_kw: dict[str, Any],
    solar_axis: dict[str, list[float]] | None,
    *,
    cube: bool,
) -> None:
    """写入太阳系场景坐标轴与纵横比（cube=真三维，否则黄道俯视扁平）。"""
    if not solar_axis:
        scene_kw["aspectmode"] = "data"
        return
    scene_kw["xaxis"] = dict(
        title="X (kly)", gridcolor="#222", showbackground=False, range=solar_axis["x"],
    )
    scene_kw["yaxis"] = dict(
        title="Y (kly)", gridcolor="#222", showbackground=False, range=solar_axis["y"],
    )
    scene_kw["zaxis"] = dict(
        title="Z (kly)", gridcolor="#222", showbackground=False, range=solar_axis["z"],
    )
    if cube:
        scene_kw["aspectmode"] = "cube"
    else:
        scene_kw["aspectmode"] = "manual"
        scene_kw["aspectratio"] = dict(x=1, y=1, z=0.12)


def solar_epoch_label(when: datetime | None = None) -> str:
    return _resolve_when(when).strftime("%Y-%m-%d %H:%M UTC")


# 动画「一圈」：仅八大行星（与 view.py / README 一致，不被小行星/矮行星拉长）
_ORBIT_CLOCK_PLANETS = frozenset({
    "mercury", "venus", "earth", "mars",
    "jupiter", "saturn", "uranus", "neptune",
})


def animation_span_one_slowest_orbit(*, scope: str = "major") -> tuple[float, str, str]:
    """
    返回 (模拟天数, 最慢行星 catalog id, 中文名)。
    循环播放时跑满该天数 = 最慢者公转 1 圈。
    """
    from .body_constants import orbital_period_days
    from .catalog import get_body as _get_body

    # 周期一律按八大行星中最慢者（海王星），小行星/矮行星不参与拉长动画
    candidates = list(_ORBIT_CLOCK_PLANETS)
    slowest = max(candidates, key=orbital_period_days)
    period = orbital_period_days(slowest)
    return period, slowest, _get_body(slowest).name_zh
