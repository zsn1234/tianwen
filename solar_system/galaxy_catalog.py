"""银河系可导航天体目录：靠近/点击时显示详细信息。"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from datetime import datetime

from .milky_way import (
    DEFAULT_SCENE_ORIGIN,
    GC_DISTANCE_KLY,
    GalacticObject,
    LANDMARKS,
    SceneOrigin,
    galactic_to_helio_kly,
    real_landmarks,
    to_scene_kly,
)

_CATEGORY_ZH = {
    "center": "银心",
    "structure": "结构/伴星系",
    "arm": "旋臂示踪",
    "nebula": "星云/HII区",
    "open_cluster": "疏散星团",
    "globular": "球状星团",
    "bright_star": "恒星",
    "association": "恒星形成区/星协",
}

# 命名地标扩展说明（中文科普）
_LANDMARK_NOTES: dict[str, str] = {
    "太阳": "太阳系中心恒星，G2V 型主序星，银河系猎户臂（本地臂）内。",
    "银心 Sgr A*": "银河系中心超大质量黑洞，人马座 A*，质量约 400 万倍太阳。",
    "猎户座大星云 M42": "最近的恒星形成区之一，肉眼可见的发射星云，距约 1340 ly。",
    "昴星团 M45": "疏散星团，俗称七姐妹星团，年轻蓝星，约 440 ly。",
    "武仙座 M13": "北半球最亮的球状星团之一，约 7.2 kly，数十万颗恒星。",
    "大麦哲伦云": "银河系最大的卫星星系，不规则矮星系，约 16 万 ly。",
    "小麦哲伦云": "银河伴星系，不规则矮星系，约 20 万 ly。",
    "蟹状星云 M1": "超新星 SN 1054 遗迹，中心有脉冲星，约 6500 ly。",
    "礁湖星云 M8": "巨大发射星云，恒星形成活跃，约 5200 ly。",
    "哑铃星云 M27": "行星状星云，太阳未来可能的演化形态之一，约 1360 ly。",
    "环状星云 M57": "典型行星状星云，中心白矮星，约 2300 ly。",
    "人马座 ω 星团": "银河系最亮的球状星团之一，约 17.9 kly。",
}


@dataclass(frozen=True)
class GalaxyBody:
    id: str
    name_zh: str
    category: str
    l_deg: float
    b_deg: float
    d_kly: float
    x_kly: float
    y_kly: float
    z_kly: float
    messier: int | None = None
    notes: str = ""
    realm: str = "galaxy"  # galaxy | solar_system
    catalog_id: str = ""
    semi_major_au: float | None = None
    diameter_km: float | None = None
    color_hex: str = ""
    parent_id: str | None = None
    distance_au: float | None = None
    x_au: float | None = None
    y_au: float | None = None
    z_au: float | None = None
    epoch_utc: str = ""
    engine: str = ""

    @property
    def distance_ly(self) -> float:
        return self.d_kly * 1000.0

    def distance_to(self, x: float, y: float, z: float) -> float:
        return math.sqrt((self.x_kly - x) ** 2 + (self.y_kly - y) ** 2 + (self.z_kly - z) ** 2)


def _parse_messier(name: str) -> int | None:
    m = re.search(r"M(\d+)", name, re.I)
    return int(m.group(1)) if m else None


def _notes_for(obj: GalacticObject) -> str:
    if obj.name_zh in _LANDMARK_NOTES:
        return _LANDMARK_NOTES[obj.name_zh]
    mz = _parse_messier(obj.name_zh)
    if mz:
        return f"梅西耶天体 M{mz}，{_CATEGORY_ZH.get(obj.category, obj.category)}。"
    if obj.category == "globular":
        return "球状星团：古老致密恒星系统，常分布在银晕。"
    if obj.category == "nebula":
        return "星云：气体与尘埃云，可能是恒星形成区或遗迹。"
    if obj.category == "open_cluster":
        return "疏散星团：较年轻的恒星松散聚集。"
    if obj.category == "arm":
        return "旋臂示踪点：标示旋臂结构走向，非单一天体。"
    if obj.category == "structure":
        return "银河系结构成分或伴星系/矮星系。"
    return "银河系目录中的示踪天体或结构标记。"


def _from_object(obj: GalacticObject, uid: str) -> GalaxyBody:
    x, y, z = obj.xyz_kly
    return GalaxyBody(
        id=uid,
        name_zh=obj.name_zh,
        category=obj.category,
        l_deg=obj.l_deg,
        b_deg=obj.b_deg,
        d_kly=obj.d_kly,
        x_kly=x,
        y_kly=y,
        z_kly=z,
        messier=_parse_messier(obj.name_zh),
        notes=_notes_for(obj),
    )


def invalidate_galaxy_catalog() -> None:
    """清空可查询目录缓存（历元、比例尺、图层开关变化时调用）。"""
    global _CATALOG, _CATALOG_EPOCH_KEY, _CATALOG_OPTS_KEY
    _CATALOG = None
    global _NAV_BASE_CACHE
    _NAV_BASE_CACHE = None
    try:
        from .galaxy_extended import invalidate_extended_body_cache
        invalidate_extended_body_cache()
    except ImportError:
        pass


def catalog_includes_solar_positions() -> bool:
    """当前目录缓存是否嵌入了太阳系日心坐标（受显示比例尺影响）。"""
    return bool(_LAST_CATALOG_KWARGS.get("include_solar_in_catalog", True))


_NAV_BASE_CACHE: list[GalaxyBody] | None = None


def build_navigable_catalog() -> list[GalaxyBody]:
    global _NAV_BASE_CACHE
    if _NAV_BASE_CACHE is not None:
        return list(_NAV_BASE_CACHE)

    bodies: list[GalaxyBody] = []
    seen: set[str] = set()

    bodies.append(GalaxyBody(
        id="sun",
        name_zh="太阳",
        category="star",
        l_deg=0.0,
        b_deg=0.0,
        d_kly=0.0,
        x_kly=0.0,
        y_kly=0.0,
        z_kly=0.0,
        notes=_LANDMARK_NOTES["太阳"],
    ))
    seen.add("sun")

    gc_x, gc_y, gc_z = galactic_to_helio_kly(0, 0, GC_DISTANCE_KLY)
    bodies.append(GalaxyBody(
        id="sgr_a_star",
        name_zh="银心 Sgr A*",
        category="center",
        l_deg=0.0,
        b_deg=0.0,
        d_kly=GC_DISTANCE_KLY,
        x_kly=gc_x,
        y_kly=gc_y,
        z_kly=gc_z,
        notes=_LANDMARK_NOTES["银心 Sgr A*"],
    ))
    seen.add("sgr_a_star")

    for i, obj in enumerate(real_landmarks()):
        if obj.name_zh in ("太阳", "银心 Sgr A*"):
            continue
        key = f"{obj.name_zh}|{obj.l_deg:.1f}|{obj.d_kly:.3f}"
        if key in seen:
            continue
        uid = f"lm_{i}"
        bodies.append(_from_object(obj, uid))
        seen.add(key)

    _NAV_BASE_CACHE = bodies
    return list(bodies)


def _merge_solar_system(bodies: list[GalaxyBody], when: datetime | None) -> list[GalaxyBody]:
    from .galaxy_solar_system import build_solar_system_bodies

    merged = list(bodies)
    for layout in build_solar_system_bodies(when):
        merged.append(layout.body)
    return merged


def _merge_extended(
    bodies: list[GalaxyBody],
    *,
    include_nearby: bool,
    include_exoplanets: bool,
    include_local_group: bool,
    include_nearby_galaxies: bool = False,
    exoplanet_max_dist_pc: float,
    exoplanet_limit: int,
) -> list[GalaxyBody]:
    from .galaxy_extended import build_all_extended_bodies

    return bodies + build_all_extended_bodies(
        include_nearby=include_nearby,
        include_exoplanets=include_exoplanets,
        include_local_group=include_local_group,
        include_nearby_galaxies=include_nearby_galaxies,
        exoplanet_max_dist_pc=exoplanet_max_dist_pc,
        exoplanet_limit=exoplanet_limit,
    )


_CATALOG: list[GalaxyBody] | None = None
_CATALOG_EPOCH_KEY: str | None = None
_CATALOG_OPTS_KEY: str | None = None
_SCENE_ORIGIN: SceneOrigin = DEFAULT_SCENE_ORIGIN


def get_scene_origin() -> SceneOrigin:
    return _SCENE_ORIGIN


def set_scene_origin(origin: SceneOrigin) -> None:
    """设置场景原点：galactic_center=银心，heliocentric=太阳（太阳系特写）。"""
    global _SCENE_ORIGIN, _CATALOG
    if _SCENE_ORIGIN != origin:
        _SCENE_ORIGIN = origin
        _CATALOG = None


def shift_galaxy_body(b: GalaxyBody, origin: SceneOrigin | None = None) -> GalaxyBody:
    """将日心直角坐标转为场景坐标（银心或太阳为原点）。"""
    o = origin or _SCENE_ORIGIN
    x, y, z = to_scene_kly(b.x_kly, b.y_kly, b.z_kly, origin=o)
    return GalaxyBody(
        id=b.id,
        name_zh=b.name_zh,
        category=b.category,
        l_deg=b.l_deg,
        b_deg=b.b_deg,
        d_kly=b.d_kly,
        x_kly=x,
        y_kly=y,
        z_kly=z,
        messier=b.messier,
        notes=b.notes,
        realm=b.realm,
        catalog_id=b.catalog_id,
        semi_major_au=b.semi_major_au,
        diameter_km=b.diameter_km,
        color_hex=b.color_hex,
        parent_id=b.parent_id,
        distance_au=b.distance_au,
        x_au=b.x_au,
        y_au=b.y_au,
        z_au=b.z_au,
        epoch_utc=b.epoch_utc,
        engine=b.engine,
    )


def _catalog_for_scene(cat: list[GalaxyBody], origin: SceneOrigin | None = None) -> list[GalaxyBody]:
    o = origin or _SCENE_ORIGIN
    if o == "heliocentric":
        return cat
    return [shift_galaxy_body(b, o) for b in cat]
_LAST_CATALOG_KWARGS: dict = {
    "include_nearby": True,
    "include_exoplanets": True,
    "include_local_group": False,
    "exoplanet_max_dist_pc": 30.0,
    "exoplanet_limit": 200,
}


def _catalog_kwargs(
    *,
    include_nearby: bool,
    include_exoplanets: bool,
    include_local_group: bool,
    include_nearby_galaxies: bool = False,
    exoplanet_max_dist_pc: float,
    exoplanet_limit: int,
) -> dict:
    return {
        "include_nearby": include_nearby,
        "include_exoplanets": include_exoplanets,
        "include_local_group": include_local_group,
        "include_nearby_galaxies": include_nearby_galaxies,
        "exoplanet_max_dist_pc": exoplanet_max_dist_pc,
        "exoplanet_limit": exoplanet_limit,
    }


def _epoch_key(when: datetime | None) -> str:
    from .galaxy_solar_system import _resolve_when
    return _resolve_when(when).isoformat()


def set_catalog_epoch(when: datetime | None = None) -> None:
    """设置太阳系历元；历元变化时清空目录缓存。"""
    global _CATALOG, _CATALOG_EPOCH_KEY
    key = _epoch_key(when)
    if _CATALOG_EPOCH_KEY != key:
        _CATALOG_EPOCH_KEY = key
        _CATALOG = None


def get_catalog(
    when: datetime | None = None,
    *,
    include_nearby: bool = True,
    include_exoplanets: bool = True,
    include_local_group: bool = False,
    include_nearby_galaxies: bool = False,
    include_solar_in_catalog: bool = True,
    exoplanet_max_dist_pc: float = 30.0,
    exoplanet_limit: int = 200,
) -> list[GalaxyBody]:
    global _CATALOG, _CATALOG_EPOCH_KEY, _CATALOG_OPTS_KEY, _LAST_CATALOG_KWARGS
    key = _epoch_key(when)
    from .galaxy_solar_system import display_kly_per_au
    scale_key = f"|{display_kly_per_au():.4f}" if include_solar_in_catalog else ""
    opts_key = (
        f"{include_nearby}|{include_exoplanets}|{include_local_group}|"
        f"{include_nearby_galaxies}|"
        f"{include_solar_in_catalog}|{exoplanet_max_dist_pc}|{exoplanet_limit}{scale_key}"
    )
    if _CATALOG is None or _CATALOG_EPOCH_KEY != key or _CATALOG_OPTS_KEY != opts_key:
        _CATALOG_EPOCH_KEY = key
        _CATALOG_OPTS_KEY = opts_key
        _LAST_CATALOG_KWARGS = _catalog_kwargs(
            include_nearby=include_nearby,
            include_exoplanets=include_exoplanets,
            include_local_group=include_local_group,
            include_nearby_galaxies=include_nearby_galaxies,
            exoplanet_max_dist_pc=exoplanet_max_dist_pc,
            exoplanet_limit=exoplanet_limit,
        )
        _LAST_CATALOG_KWARGS["include_solar_in_catalog"] = include_solar_in_catalog
        base = build_navigable_catalog()
        merged = _merge_solar_system(base, when) if include_solar_in_catalog else base
        _CATALOG = _merge_extended(
            merged,
            include_nearby=include_nearby,
            include_exoplanets=include_exoplanets,
            include_local_group=include_local_group,
            include_nearby_galaxies=include_nearby_galaxies,
            exoplanet_max_dist_pc=exoplanet_max_dist_pc,
            exoplanet_limit=exoplanet_limit,
        )
    return _catalog_for_scene(_CATALOG)


def get_body(body_id: str, when: datetime | None = None) -> GalaxyBody | None:
    kwargs = dict(_LAST_CATALOG_KWARGS) if _LAST_CATALOG_KWARGS else {}
    cat = get_catalog(when, **kwargs) if kwargs else get_catalog(when)
    for b in cat:
        if b.id == body_id:
            return b
    if body_id.startswith("sol_") or body_id in ("sun", "sol_sun"):
        from .galaxy_solar_system import is_solar_body, solar_body_by_id

        if is_solar_body(body_id):
            for scope in ("major_moons", "major", "all"):
                hit = solar_body_by_id(body_id, when, scope=scope)
                if hit is not None:
                    return shift_galaxy_body(hit)
    return None


def _catalog_for_query(when: datetime | None = None) -> list[GalaxyBody]:
    """使用与最近一次 get_catalog 相同的图层/历元参数。"""
    kwargs = dict(_LAST_CATALOG_KWARGS) if _LAST_CATALOG_KWARGS else {}
    return get_catalog(when, **kwargs) if kwargs else get_catalog(when)


def nearest_bodies(
    x_kly: float,
    y_kly: float,
    z_kly: float,
    *,
    radius_kly: float = 2.0,
    limit: int = 20,
    realms: frozenset[str] | None = None,
    when: datetime | None = None,
    solar_scope: str = "major_moons",
) -> list[tuple[GalaxyBody, float]]:
    """返回半径内的天体，按距离排序。"""
    hits: list[tuple[GalaxyBody, float]] = []
    r2 = radius_kly * radius_kly
    seen: set[str] = set()

    def _try_add(b: GalaxyBody) -> None:
        if b.id in seen:
            return
        if realms is not None and b.realm not in realms:
            return
        dx, dy, dz = b.x_kly - x_kly, b.y_kly - y_kly, b.z_kly - z_kly
        d2 = dx * dx + dy * dy + dz * dz
        if d2 <= r2:
            hits.append((b, math.sqrt(d2)))
            seen.add(b.id)

    for b in _catalog_for_query(when):
        _try_add(b)

    want_solar = realms is None or "solar_system" in realms
    if want_solar and not _LAST_CATALOG_KWARGS.get("include_solar_in_catalog", True):
        from .galaxy_solar_system import build_solar_system_bodies

        for lo in build_solar_system_bodies(when, scope=solar_scope):
            _try_add(lo.body)

    hits.sort(key=lambda t: t[1])
    return hits[:limit]


_SOLAR_CATEGORY_ZH = {
    "solar_star": "恒星（太阳系）",
    "solar_planet": "行星",
    "solar_moon": "卫星",
    "solar_dwarf_planet": "矮行星",
    "solar_asteroid": "小行星",
    "solar_comet": "彗星",
}

_EXTENDED_CATEGORY_ZH = {
    "nearby_star": "邻近恒星",
    "exoplanet": "系外行星系统",
    "local_galaxy": "本星系群星系",
}


def body_detail_dict(body: GalaxyBody) -> dict:
    if body.realm == "solar_system":
        out: dict = {
            "id": body.id,
            "名称": body.name_zh,
            "类型": _SOLAR_CATEGORY_ZH.get(body.category, body.category),
            "所属": "太阳系",
            "历元": body.epoch_utc[:19] + "Z" if body.epoch_utc else "—",
            "位置引擎": body.engine or "—",
            "说明": body.notes,
        }
        if body.distance_au is not None and body.distance_au == body.distance_au:
            out["日心距"] = f"{body.distance_au:.4f} AU"
        if body.x_au is not None and body.x_au == body.x_au:
            out["日心坐标 AU"] = f"({body.x_au:.4f}, {body.y_au:.4f}, {body.z_au:.4f})"
        out["显示坐标 kly"] = f"({body.x_kly:.4f}, {body.y_kly:.4f}, {body.z_kly:.4f})"
        if body.semi_major_au is not None:
            out["轨道半长径"] = f"{body.semi_major_au:.4f} AU"
        if body.diameter_km is not None:
            out["直径"] = f"{body.diameter_km:,.0f} km"
        if body.parent_id:
            from .galaxy_solar_system import solar_body_by_id

            parent = (
                solar_body_by_id(f"sol_{body.parent_id}", body.epoch_utc or None)
                or get_body(f"sol_{body.parent_id}")
                or get_body(body.parent_id)
            )
            if parent:
                out["绕转"] = parent.name_zh
        from .ephemeris_status import engine_display_name, solar_position_accuracy_note
        from .galaxy_solar_system import DISPLAY_KLY_PER_AU as _kly_per_au
        eng = body.engine or "jpl_approx"
        out["位置说明"] = solar_position_accuracy_note(engine=eng)
        out["银经 l"] = f"{body.l_deg:.2f}°"
        out["银纬 b"] = f"{body.b_deg:.2f}°"
        out["注"] = (
            f"历元 {body.epoch_utc[:19]}Z；引擎 {engine_display_name(eng)}；"
            f"日心银道显示坐标（历元黄道经 DE421/开普勒换算）；"
            f"图中 {_kly_per_au} kly/AU（非真实银河尺度）。"
        )
        return out
    if body.realm in ("nearby_star", "exoplanet", "local_galaxy"):
        return {
            "id": body.id,
            "名称": body.name_zh,
            "类型": _EXTENDED_CATEGORY_ZH.get(body.category, body.category),
            "银经 l": f"{body.l_deg:.2f}°",
            "银纬 b": f"{body.b_deg:.2f}°",
            "距太阳": f"{body.d_kly:.5f} kly（{body.distance_ly:.1f} ly）",
            "直角坐标 kly": f"({body.x_kly:.5f}, {body.y_kly:.5f}, {body.z_kly:.5f})",
            "说明": body.notes,
            "注": "位置来自真实赤经/赤纬与距离（Gaia、NASA 系外行星档案、本星系群表）。",
        }
    return {
        "id": body.id,
        "名称": body.name_zh,
        "类型": _CATEGORY_ZH.get(body.category, body.category),
        "梅西耶": f"M{body.messier}" if body.messier else "—",
        "银经 l": f"{body.l_deg:.2f}°",
        "银纬 b": f"{body.b_deg:.2f}°",
        "距太阳": f"{body.d_kly:.3f} kly（{body.distance_ly:.0f} ly）",
        "直角坐标 kly": f"({body.x_kly:.2f}, {body.y_kly:.2f}, {body.z_kly:.2f})",
        "说明": body.notes,
    }


def camera_look_at(
    x: float,
    y: float,
    z: float,
    *,
    distance_kly: float | None = None,
    realm: str = "galaxy",
    coords_are_scene: bool = True,
) -> dict:
    """生成飞向该天体的相机参数（默认 x,y,z 已是场景坐标）。"""
    dist = math.sqrt(x * x + y * y + z * z) or 0.001
    if distance_kly is None:
        if realm == "solar_system" or dist < 0.15:
            distance_kly = max(dist * 2.5 + 0.08, 0.12)
        elif dist < 2.0:
            distance_kly = max(0.35, dist * 1.6 + 0.2)
        else:
            distance_kly = max(1.5, min(8.0, dist * 0.35 + 1.2))
    if realm == "solar_system" or dist < 0.15:
        return {
            "eye": {"x": x + distance_kly * 0.12, "y": y + distance_kly * 0.12, "z": z + distance_kly * 0.95},
            "up": {"x": 0, "y": 1, "z": 0},
            "center": {"x": x, "y": y, "z": z},
        }
    scale = distance_kly / dist
    return {
        "eye": {"x": x * scale + 1.2, "y": y * scale - 1.0, "z": z * scale + 0.75},
        "up": {"x": 0, "y": 0, "z": 1},
        "center": {"x": x, "y": y, "z": z},
    }


def proximity_radius_for_body(body: GalaxyBody | None, default_kly: float) -> float:
    """按天体类型建议邻近搜索半径。"""
    if body is None:
        return default_kly
    if body.realm == "solar_system" or body.id in ("sun", "sol_sun"):
        from .galaxy_solar_system import display_kly_per_au
        return max(0.35, 48.0 * display_kly_per_au())
    if body.d_kly < 0.02:
        return max(0.02, min(default_kly, 0.08))
    if body.realm == "local_galaxy":
        return max(default_kly, min(body.d_kly * 0.15, body.d_kly * 0.5))
    if body.d_kly < 1.0:
        return min(default_kly, max(0.15, body.d_kly * 3 + 0.1))
    return default_kly


def named_landmarks_only(
    *,
    include_solar: bool = True,
    include_nearby: bool = True,
    include_exoplanets: bool = True,
    include_local_group: bool = False,
    include_nearby_galaxies: bool = False,
    include_solar_in_catalog: bool | None = None,
    solar_scope: str = "major_moons",
    when: datetime | None = None,
) -> list[GalaxyBody]:
    """下拉菜单：太阳、银心、真实地标、太阳系、邻近星、系外行星、本星系群。"""
    if include_solar_in_catalog is None:
        include_solar_in_catalog = _LAST_CATALOG_KWARGS.get("include_solar_in_catalog", True)
    exo_pc = _LAST_CATALOG_KWARGS.get("exoplanet_max_dist_pc", 30.0)
    exo_lim = _LAST_CATALOG_KWARGS.get("exoplanet_limit", 200)

    landmark_names = {o.name_zh for o in real_landmarks()}
    out: list[GalaxyBody] = []
    for b in get_catalog(
        when,
        include_nearby=include_nearby,
        include_exoplanets=include_exoplanets,
        include_local_group=include_local_group,
        include_nearby_galaxies=include_nearby_galaxies,
        include_solar_in_catalog=include_solar_in_catalog,
        exoplanet_max_dist_pc=exo_pc,
        exoplanet_limit=exo_lim,
    ):
        if b.realm == "solar_system":
            if include_solar and b.id != "sol_sun":
                out.append(b)
            continue
        if b.realm in ("nearby_star", "exoplanet", "local_galaxy"):
            out.append(b)
            continue
        if b.id in ("sun", "sgr_a_star") or b.name_zh in landmark_names:
            out.append(b)
    if include_solar and not include_solar_in_catalog:
        seen = {b.id for b in out}
        from .galaxy_solar_system import build_solar_system_bodies

        for lo in build_solar_system_bodies(when, scope=solar_scope):
            bid = lo.body.id
            if bid != "sol_sun" and bid not in seen:
                out.append(lo.body)
                seen.add(bid)
    out.sort(key=lambda b: (
        0 if b.id in ("sun", "sol_sun") else
        1 if b.id == "sgr_a_star" else
        2 if b.realm == "solar_system" else
        3 if b.realm == "nearby_star" else
        4 if b.realm == "exoplanet" else
        5 if b.realm == "local_galaxy" else 6,
        b.d_kly if b.realm != "solar_system" else (b.semi_major_au or 0),
    ))
    return out
