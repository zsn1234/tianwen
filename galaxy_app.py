#!/usr/bin/env python3
"""天问 · 太阳系 3D 交互（Streamlit + Plotly）。天球紫点 → 点击进入行星视图。"""

from __future__ import annotations

from datetime import datetime, time, timezone
from typing import Any
from pathlib import Path

import plotly.io as pio
import streamlit as st
from streamlit_plotly_events import plotly_events

from solar_system.console_utf8 import ensure_utf8_stdio
from solar_system.galaxy_catalog import (
    body_detail_dict,
    get_body,
    get_catalog,
    nearest_bodies,
    proximity_radius_for_body,
    set_catalog_epoch,
    set_scene_origin,
)
from solar_system.galaxy_extended import build_solar_nearby_galaxy_bodies
from solar_system.galaxy_lod import (
    LOD_SOLAR_BEACON_ID,
    is_nearby_galaxy_id,
    is_solar_shell_beacon,
    solar_shell_beacon_body,
)
from solar_system.galaxy_solar_system import (
    build_solar_system_bodies,
    display_kly_per_au,
    set_display_kly_per_au,
    solar_body_by_id,
    solar_epoch_label,
)
from solar_system.galaxy_interactive import (
    SOLAR_SYSTEM_TRACE_NAME,
    apply_figure_interaction_styles,
    apply_scene_camera,
    plot_galaxy_interactive,
    resolve_click_to_body_id,
    scene_camera_apply_key,
)
from solar_system.ephemeris_status import (
    active_solar_engine,
    de421_available,
    engine_display_name,
    solar_position_accuracy_note,
)
from solar_system.nearest_star_systems import (
    build_nearest_systems_figure,
    star_record_catalog_system_id,
    find_star_system,
    load_nearest_star_systems,
    star_record_catalog_system_id,
    resolve_systems_click,
    system_by_uid,
    system_detail_dict,
)
from solar_system.star_system_interior import (
    build_interior_figure,
    get_interior,
    interior_detail_dict,
    resolve_interior,
)
from solar_system.nearby_stars_data import catalog_note, gaia_display_name
from solar_system.nearby_stars_100ly import (
    STARS_100_BEACON_ID,
    build_nearby_stars_figure,
    resolve_stars100_click,
    cache_covers_max_ly,
    catalog_cache_mtime,
    coverage_hint,
    ensure_gaia_cache_100ly,
    load_records_within_ly,
    record_by_uid,
    star_detail_dict,
)

ensure_utf8_stdio()
set_scene_origin("heliocentric")

st.set_page_config(
    page_title="天问 · 太阳系",
    page_icon="☀️",
    layout="wide",
    initial_sidebar_state="expanded",
)

if "entered_solar_system" not in st.session_state:
    st.session_state.entered_solar_system = False
if "entered_galaxy_id" not in st.session_state:
    st.session_state.entered_galaxy_id = None
if "focus_body_id" not in st.session_state:
    st.session_state.focus_body_id = LOD_SOLAR_BEACON_ID
if "solar_camera_select" not in st.session_state:
    st.session_state.solar_camera_select = "天球俯视"
if st.session_state.get("solar_camera_select") == "太阳系俯视":
    st.session_state.solar_camera_select = "三维斜视"
if "entered_stars_100ly" not in st.session_state:
    st.session_state.entered_stars_100ly = False
if "entered_nearest_systems" not in st.session_state:
    st.session_state.entered_nearest_systems = False
if "starsys_interior_system_id" not in st.session_state:
    st.session_state.starsys_interior_system_id = None


_PREF_DEFAULTS: dict[str, object] = {
    "pref_orbits": True,
    "pref_moons": False,
    "pref_rings": True,
    "pref_belts": True,
    "pref_all_bodies": False,
    "pref_nearby_gal": True,
    "pref_animate": False,
    "pref_embed": False,
    "pref_anim_span": 60.0,
    "pref_anim_frames": 24,
    "pref_anim_fps": 8,
    "pref_anim_complete": False,
    "pick_radius_kly": 0.35,
    "pref_stars100_max_ly": 80.0,
    "pref_starsys_max_ly": 25.0,
    "pref_starsys_limit": 40,
}


def _qp_one(qp: object, key: str, default: str = "") -> str:
    if key not in qp:  # type: ignore[operator]
        return default
    raw = qp[key]  # type: ignore[index]
    if isinstance(raw, list):
        return str(raw[0]) if raw else default
    return str(raw)


def _qp_bool(qp: object, key: str, default: bool) -> bool:
    s = _qp_one(qp, key, "").strip().lower()
    if not s:
        return default
    return s in ("1", "true", "yes", "on")


def _ensure_pref_defaults() -> None:
    for key, val in _PREF_DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = val


# Streamlit 保留参数，不可通过 st.query_params 写入
_STREAMLIT_RESERVED_QP = frozenset({"embed", "embed_options"})
_OWNED_QUERY_KEYS = frozenset({
    "v", "f", "g", "maxly", "sysly", "sysn", "sysid", "orb", "moon", "ring", "belt", "all", "near",
    "scale", "pick", "anim", "aembed", "span", "frames", "fps", "complete",
})


def _apply_query_params(desired: dict[str, str]) -> None:
    """更新自有 URL 参数，保留 Streamlit 的 embed 等保留项。"""
    for key in _OWNED_QUERY_KEYS:
        if key.lower() in _STREAMLIT_RESERVED_QP:
            continue
        if key in st.query_params and key not in desired:
            del st.query_params[key]
    for key, value in desired.items():
        if key.lower() in _STREAMLIT_RESERVED_QP:
            continue
        st.query_params[key] = str(value)


def _url_nav_signature(qp: object) -> tuple[tuple[str, str], ...]:
    keys = ("v", "f", "sysid", "g")
    return tuple((k, _qp_one(qp, k, "")) for k in keys)


def _sync_url_nav_sig() -> None:
    st.session_state._url_nav_sig = _url_nav_signature(st.query_params)


def _set_query_nav(view: str, **params: str) -> None:
    """更新地址栏导航参数；须在 st.rerun() 之前调用，避免下一轮被旧 URL 覆盖。"""
    st.query_params["v"] = view
    for key in ("f", "sysid", "g"):
        val = params.get(key, "")
        if val:
            st.query_params[key] = val
        elif key in st.query_params:
            del st.query_params[key]
    _sync_url_nav_sig()


def _consume_plotly_click(widget_key: str, clicked: list | None) -> list | None:
    """plotly_events 会持久返回上次点击；仅在新点击时处理。"""
    if not clicked:
        return None
    import json

    fp = json.dumps(clicked[0], sort_keys=True, default=str)
    state_key = f"_plotly_click_fp_{widget_key}"
    if fp == st.session_state.get(state_key):
        return None
    st.session_state[state_key] = fp
    return clicked


def _apply_nav_from_query(qp: object) -> None:
    """根据地址栏 v/f/sysid 切换视图（每次导航参数变化都会执行）。"""
    view = _qp_one(qp, "v", "")
    if view == "solar":
        st.session_state.entered_solar_system = True
        st.session_state.entered_galaxy_id = None
        st.session_state.entered_stars_100ly = False
        st.session_state.entered_nearest_systems = False
        st.session_state.starsys_interior_system_id = None
        st.session_state.solar_camera_select = "三维斜视"
    elif view == "galaxy":
        st.session_state.entered_solar_system = False
        st.session_state.entered_stars_100ly = False
        st.session_state.entered_nearest_systems = False
        st.session_state.starsys_interior_system_id = None
        gid = _qp_one(qp, "g", "")
        st.session_state.entered_galaxy_id = gid or None
        st.session_state.solar_camera_select = "星系俯视"
    elif view == "shell":
        st.session_state.entered_solar_system = False
        st.session_state.entered_galaxy_id = None
        st.session_state.entered_stars_100ly = False
        st.session_state.entered_nearest_systems = False
        st.session_state.starsys_interior_system_id = None
        st.session_state.solar_camera_select = "天球俯视"
    elif view == "stars100":
        st.session_state.entered_stars_100ly = True
        st.session_state.entered_nearest_systems = False
        st.session_state.entered_solar_system = False
        st.session_state.entered_galaxy_id = None
    elif view == "starsys":
        st.session_state.entered_nearest_systems = True
        st.session_state.entered_stars_100ly = False
        st.session_state.entered_solar_system = False
        st.session_state.entered_galaxy_id = None
        _sid = _qp_one(qp, "sysid", "").strip()
        st.session_state.starsys_interior_system_id = _sid or None
    focus = _qp_one(qp, "f", "").strip()
    if focus:
        st.session_state.focus_body_id = focus
    elif view == "starsys":
        _sid = _qp_one(qp, "sysid", "").strip()
        if _sid:
            st.session_state.focus_body_id = f"sys_{_sid}"
    if view == "starsys":
        st.session_state._starsys_sb_pick = st.session_state.focus_body_id


def _apply_prefs_from_query(qp: object) -> None:
    try:
        st.session_state.pref_stars100_max_ly = float(
            _qp_one(qp, "maxly", str(st.session_state.pref_stars100_max_ly)),
        )
    except ValueError:
        pass
    try:
        st.session_state.pref_starsys_max_ly = float(
            _qp_one(qp, "sysly", str(st.session_state.pref_starsys_max_ly)),
        )
    except ValueError:
        pass
    try:
        st.session_state.pref_starsys_limit = int(
            _qp_one(qp, "sysn", str(st.session_state.pref_starsys_limit)),
        )
    except ValueError:
        pass
    st.session_state.pref_orbits = _qp_bool(qp, "orb", bool(st.session_state.pref_orbits))
    st.session_state.pref_moons = _qp_bool(qp, "moon", bool(st.session_state.pref_moons))
    st.session_state.pref_rings = _qp_bool(qp, "ring", bool(st.session_state.pref_rings))
    st.session_state.pref_belts = _qp_bool(qp, "belt", bool(st.session_state.pref_belts))
    st.session_state.pref_all_bodies = _qp_bool(qp, "all", bool(st.session_state.pref_all_bodies))
    st.session_state.pref_nearby_gal = _qp_bool(qp, "near", bool(st.session_state.pref_nearby_gal))
    st.session_state.pref_animate = _qp_bool(qp, "anim", bool(st.session_state.pref_animate))
    st.session_state.pref_embed = _qp_bool(
        qp, "aembed", bool(st.session_state.pref_embed),
    )
    st.session_state.pref_anim_complete = _qp_bool(
        qp, "complete", bool(st.session_state.pref_anim_complete),
    )
    try:
        st.session_state.pref_anim_span = float(_qp_one(qp, "span", str(st.session_state.pref_anim_span)))
    except ValueError:
        pass
    try:
        st.session_state.pref_anim_frames = int(_qp_one(qp, "frames", str(st.session_state.pref_anim_frames)))
    except ValueError:
        pass
    try:
        st.session_state.pref_anim_fps = int(_qp_one(qp, "fps", str(st.session_state.pref_anim_fps)))
    except ValueError:
        pass
    try:
        st.session_state.pick_radius_kly = float(_qp_one(qp, "pick", str(st.session_state.pick_radius_kly)))
    except ValueError:
        pass
    try:
        st.session_state.last_solar_scale = float(_qp_one(qp, "scale", str(display_kly_per_au())))
        set_display_kly_per_au(float(st.session_state.last_solar_scale))
    except ValueError:
        pass


def _reconcile_starsys_from_url() -> None:
    """地址栏含 sysid 时进入对应系统内部图（须在 sync 删参数之前执行）。"""
    if _qp_one(st.query_params, "v", "") != "starsys":
        return
    url_sid = _qp_one(st.query_params, "sysid", "").strip()
    if not url_sid:
        return
    if url_sid == (st.session_state.get("starsys_interior_system_id") or ""):
        return
    st.session_state.entered_nearest_systems = True
    st.session_state.entered_stars_100ly = False
    st.session_state.entered_solar_system = False
    st.session_state.entered_galaxy_id = None
    st.session_state.starsys_interior_system_id = url_sid
    url_f = _qp_one(st.query_params, "f", "").strip()
    st.session_state.focus_body_id = (
        url_f if url_f.startswith("sys_") else f"sys_{url_sid}"
    )
    st.session_state._starsys_sb_pick = st.session_state.focus_body_id


def _apply_query_to_session() -> None:
    """从地址栏恢复状态；导航类参数在每次变化时重新应用（支持点击后 reload）。"""
    _ensure_pref_defaults()
    qp = st.query_params
    if not qp:
        return
    nav_sig = _url_nav_signature(qp)
    url_sid = _qp_one(qp, "sysid", "").strip() if _qp_one(qp, "v", "") == "starsys" else ""
    sess_sid = str(st.session_state.get("starsys_interior_system_id") or "")
    if nav_sig != st.session_state.get("_url_nav_sig") or (url_sid and url_sid != sess_sid):
        st.session_state._url_nav_sig = nav_sig
        _apply_nav_from_query(qp)
    _reconcile_starsys_from_url()
    if not st.session_state.get("_url_prefs_applied"):
        st.session_state._url_prefs_applied = True
        _apply_prefs_from_query(qp)


def _sync_session_to_url(
    *,
    shell_mode: bool,
    galaxy_mode: bool,
    stars100_mode: bool,
    stars100_max_ly: float,
    galaxy_id: str | None,
    focus_id: str,
    show_orbits: bool,
    show_moons: bool,
    show_planet_rings: bool,
    show_belt_zones: bool,
    show_all_bodies: bool,
    show_nearby_galaxies: bool,
    animate_orbit: bool,
    anim_embed_chart: bool,
    animation_span_days: float,
    animation_frames: int,
    animation_fps: float,
    animation_complete_orbits: bool,
    solar_scale: float,
) -> None:
    starsys_mode = bool(st.session_state.entered_nearest_systems)
    stars100_mode = bool(st.session_state.entered_stars_100ly) and not starsys_mode
    galaxy_mode = bool(st.session_state.entered_galaxy_id) and not stars100_mode and not starsys_mode
    shell_mode = (
        not st.session_state.entered_solar_system
        and not galaxy_mode
        and not stars100_mode
        and not starsys_mode
    )
    if starsys_mode:
        view = "starsys"
    elif stars100_mode:
        view = "stars100"
    elif galaxy_mode:
        view = "galaxy"
    elif st.session_state.entered_solar_system:
        view = "solar"
    else:
        view = "shell"
    desired: dict[str, str] = {
        "v": view,
        "f": focus_id,
        "orb": "1" if show_orbits else "0",
        "moon": "1" if show_moons else "0",
        "ring": "1" if show_planet_rings else "0",
        "belt": "1" if show_belt_zones else "0",
        "all": "1" if show_all_bodies else "0",
        "near": "1" if show_nearby_galaxies else "0",
        "scale": f"{solar_scale:.3f}",
        "pick": f"{st.session_state.pick_radius_kly:.2f}",
    }
    if view == "galaxy" and galaxy_id:
        desired["g"] = galaxy_id
    if stars100_mode:
        desired["maxly"] = f"{stars100_max_ly:.1f}"
    if starsys_mode:
        desired["sysly"] = f"{float(st.session_state.pref_starsys_max_ly):.1f}"
        desired["sysn"] = str(int(st.session_state.pref_starsys_limit))
        _iid = st.session_state.get("starsys_interior_system_id")
        if _iid:
            desired["sysid"] = str(_iid)
    if not shell_mode and not galaxy_mode and not stars100_mode and not starsys_mode:
        desired["anim"] = "1" if animate_orbit else "0"
        desired["aembed"] = "1" if anim_embed_chart else "0"
        desired["span"] = f"{animation_span_days:.2f}"
        desired["frames"] = str(int(animation_frames))
        desired["fps"] = str(int(animation_fps))
        desired["complete"] = "1" if animation_complete_orbits else "0"
    current = {k: _qp_one(st.query_params, k) for k in desired}
    if view == "galaxy" and galaxy_id:
        current["g"] = _qp_one(st.query_params, "g")
    if current == desired:
        return
    _apply_query_params(desired)


_apply_query_to_session()


@st.cache_data(show_spinner="构建邻近恒星邻域…")
def _cached_stars100_figure(max_ly: float, cache_mtime: float) -> tuple[object | None, list]:
    records = load_records_within_ly(max_ly=max_ly)
    if not records:
        return None, []
    return build_nearby_stars_figure(records, max_ly=max_ly), records


@st.cache_data(show_spinner="构建最近恒星系统…")
def _cached_starsys_figure(
    max_ly: float,
    limit: int,
    cache_mtime: float,
) -> tuple[object | None, list]:
    systems = load_nearest_star_systems(max_ly=max_ly, limit=limit)
    if not systems:
        return None, []
    return build_nearest_systems_figure(systems, max_ly=max_ly), systems


@st.cache_data(show_spinner="构建恒星系统内部结构…")
def _cached_interior_figure(system_id: str, system_uid: str) -> tuple[object | None, object | None]:
    systems = load_nearest_star_systems(max_ly=40.0, limit=60, named_only=False)
    sys = next(
        (s for s in systems if s.get("system_id") == system_id or s.get("_uid") == system_uid),
        None,
    )
    if not sys:
        return None, None
    interior = resolve_interior(sys)
    return build_interior_figure(interior), interior


@st.cache_data(show_spinner=False)
def _cached_solar_nav(
    solar_epoch_iso: str,
    nav_scope: str,
) -> list[tuple[str, str]]:
    epoch = datetime.fromisoformat(solar_epoch_iso)
    if epoch.tzinfo is None:
        epoch = epoch.replace(tzinfo=timezone.utc)
    layouts = build_solar_system_bodies(epoch, scope=nav_scope)
    return [(lo.body.name_zh, lo.body.id) for lo in layouts]


@st.cache_data(show_spinner="构建太阳系场景…")
def _solar_figure(
    solar_epoch_iso: str,
    show_orbits: bool,
    show_moons: bool,
    show_all_bodies: bool,
    show_nearby_galaxies: bool,
    show_planet_rings: bool,
    show_belt_zones: bool,
    solar_shell_mode: bool,
    galaxy_interior_id: str | None,
    solar_scale: float,
    camera: str,
    focus_id: str,
    animate_solar: bool,
    animation_span_days: float,
    animation_frames: int,
    animation_fps: float,
):
    epoch = datetime.fromisoformat(solar_epoch_iso)
    if epoch.tzinfo is None:
        epoch = epoch.replace(tzinfo=timezone.utc)
    if solar_shell_mode or galaxy_interior_id:
        cam = "solar_system"
    else:
        cam = "solar_system" if camera in ("focus", "solar_system", "local", "overview") else camera
    return plot_galaxy_interactive(
        disk_stars=0,
        halo_stars=0,
        show_disk=False,
        show_halo=False,
        show_arms=False,
        show_landmarks=False,
        show_navigable=False,
        show_ring=False,
        show_solar_system=True,
        show_solar_orbits=show_orbits,
        show_solar_moons=show_moons,
        solar_epoch=epoch,
        include_nearby=False,
        include_exoplanets=False,
        include_local_group=False,
        show_schematic_landmarks=False,
        show_local_neighborhood=False,
        show_all_solar_bodies=show_all_bodies,
        show_nearby_galaxies=show_nearby_galaxies,
        show_planet_rings=show_planet_rings,
        show_belt_zones=show_belt_zones,
        solar_shell_mode=solar_shell_mode,
        galaxy_interior_id=galaxy_interior_id,
        animate_solar=False,
        animation_span_days=animation_span_days,
        animation_frames=animation_frames,
        animation_fps=animation_fps,
        animation_loop=False,
        animation_autoplay=False,
        rotate_galaxy=False,
        solar_display_kly_per_au=solar_scale,
        view_mode="solar",
        scene_origin="heliocentric",
        camera=cam,
        focus_body_id=focus_id,
        proximity_radius_kly=3.0,
        title="",
        show=False,
    )


def _resolve_camera_use(
    cam_label: str, *, has_focus: bool, shell_mode: bool, galaxy_mode: bool,
) -> str:
    if shell_mode or galaxy_mode:
        return "solar_system"
    if cam_label == "飞向选中天体" and has_focus:
        return "focus"
    return "solar_system"


def _shell_nav_pairs(show_nearby_galaxies: bool) -> list[tuple[str, str]]:
    pairs = [("太阳系（中心紫点）", LOD_SOLAR_BEACON_ID)]
    if show_nearby_galaxies:
        pairs.extend((b.name_zh, b.id) for b in build_solar_nearby_galaxy_bodies())
    return pairs


def _enter_stars_100ly() -> None:
    st.session_state.entered_stars_100ly = True
    st.session_state.entered_nearest_systems = False
    st.session_state.entered_solar_system = False
    st.session_state.entered_galaxy_id = None
    st.session_state.starsys_interior_system_id = None
    st.session_state.focus_body_id = STARS_100_BEACON_ID
    st.session_state.pop("_solar_cam_key", None)
    _set_query_nav("stars100", f=STARS_100_BEACON_ID)


def _enter_nearest_systems() -> None:
    st.session_state.entered_nearest_systems = True
    st.session_state.entered_stars_100ly = False
    st.session_state.entered_solar_system = False
    st.session_state.entered_galaxy_id = None
    st.session_state.starsys_interior_system_id = None
    st.session_state.focus_body_id = STARS_100_BEACON_ID
    st.session_state.pop("_solar_cam_key", None)
    _set_query_nav("starsys", f=STARS_100_BEACON_ID)


def _enter_system_interior(system: dict[str, Any]) -> None:
    sid = str(system.get("system_id", ""))
    uid = str(system.get("_uid", ""))
    st.session_state.starsys_interior_system_id = sid
    st.session_state.focus_body_id = uid
    st.session_state._starsys_sb_pick = uid
    st.session_state.entered_nearest_systems = True
    st.session_state.entered_stars_100ly = False
    st.session_state.entered_solar_system = False
    st.session_state.entered_galaxy_id = None
    _set_query_nav("starsys", sysid=sid, f=uid)


def _starsys_pick_navigate(
    uid: str | None,
    *,
    starsys_records: list[dict[str, Any]],
) -> bool:
    """图表点选 → 进入内部结构或太阳系；成功则调用方应 st.rerun()。"""
    if not uid:
        return False
    if uid == STARS_100_BEACON_ID:
        _enter_solar_system()
        return True
    if not uid.startswith("sys_"):
        return False
    _nav_sys = st.session_state.get("_starsys_nav_list") or []
    _sys = (
        system_by_uid(starsys_records, uid)
        or system_by_uid(_nav_sys, uid)
        or next(
            (
                s
                for s in load_nearest_star_systems(max_ly=40.0, limit=80)
                if str(s.get("_uid", "")) == uid
            ),
            None,
        )
    )
    if not _sys:
        return False
    _target_sid = str(_sys.get("system_id", ""))
    if st.session_state.get("starsys_interior_system_id") == _target_sid:
        if st.session_state.get("focus_body_id") != uid:
            st.session_state.focus_body_id = uid
            st.session_state._starsys_sb_pick = uid
            _set_query_nav("starsys", sysid=_target_sid, f=uid)
            return True
        return False
    _enter_system_interior(_sys)
    return True


def _enter_catalog_system_by_id(
    system_id: str,
    *,
    max_ly: float = 80.0,
) -> bool:
    """进入指定 system_id 的文献内部结构图。"""
    sid = str(system_id).strip()
    if not sid or get_interior(sid) is None:
        return False
    if st.session_state.get("starsys_interior_system_id") == sid:
        return False
    _sys = find_star_system(sid, max_ly=max_ly)
    if not _sys:
        return False
    st.session_state.pop("_plotly_click_fp_stars100_main_click", None)
    st.session_state.pop("_plotly_click_fp_starsys_main_click", None)
    _enter_system_interior(_sys)
    return True


def _enter_catalog_system_from_star(
    rec: dict[str, Any],
    *,
    max_ly: float = 80.0,
) -> bool:
    """80 ly 单星记录 → 进入对应文献内部图（如比邻星）。"""
    sid = star_record_catalog_system_id(rec)
    if not sid:
        return False
    return _enter_catalog_system_by_id(sid, max_ly=max_ly)


def _navigate_stars100_click(
    uid: str | None,
    records: list[dict[str, Any]],
) -> bool:
    if not uid:
        return False
    if uid == STARS_100_BEACON_ID:
        _enter_solar_system()
        return True
    if uid.startswith("sys_"):
        sid = uid[4:]
        if _enter_catalog_system_by_id(sid):
            return True
    _rec = record_by_uid(records, uid)
    if _rec is None and uid.startswith("near_"):
        for r in records:
            if str(r.get("_nav_uid", "")) == uid or str(r.get("_uid", "")) == uid:
                _rec = r
                break
    if _rec:
        sid = star_record_catalog_system_id(_rec)
        if sid and _enter_catalog_system_by_id(sid):
            return True
    if uid != st.session_state.focus_body_id:
        st.session_state.focus_body_id = uid
        return True
    return False


def _exit_system_interior() -> None:
    st.session_state.starsys_interior_system_id = None
    focus = st.session_state.get("focus_body_id", STARS_100_BEACON_ID)
    _set_query_nav("starsys", f=str(focus))


def _enter_solar_system() -> None:
    st.session_state.entered_stars_100ly = False
    st.session_state.entered_nearest_systems = False
    st.session_state.starsys_interior_system_id = None
    st.session_state.entered_solar_system = True
    st.session_state.entered_galaxy_id = None
    st.session_state.focus_body_id = "sol_sun"
    st.session_state.solar_camera_select = "三维斜视"
    st.session_state.pop("_solar_cam_key", None)
    _set_query_nav("solar", f="sol_sun")


def _enter_galaxy(galaxy_id: str) -> None:
    st.session_state.entered_stars_100ly = False
    st.session_state.entered_nearest_systems = False
    st.session_state.entered_solar_system = False
    st.session_state.entered_galaxy_id = galaxy_id
    st.session_state.focus_body_id = galaxy_id
    st.session_state.solar_camera_select = "星系俯视"
    st.session_state.pop("_solar_cam_key", None)


def _exit_to_shell() -> None:
    st.session_state.entered_stars_100ly = False
    st.session_state.entered_nearest_systems = False
    st.session_state.starsys_interior_system_id = None
    st.session_state.entered_solar_system = False
    st.session_state.entered_galaxy_id = None
    st.session_state.focus_body_id = LOD_SOLAR_BEACON_ID
    st.session_state.solar_camera_select = "天球俯视"
    st.session_state.pop("_solar_cam_key", None)


def _collect_orbit_animation(
    fig,
    *,
    epoch: datetime,
    span_days: float,
    n_frames: int,
    fps: float,
    solar_scope: str,
    complete_orbits: bool = False,
) -> tuple[list, int | None, int | None, int]:
    from solar_system.galaxy_animation import collect_solar_restyle_frames

    frames, p_idx, m_idx = collect_solar_restyle_frames(
        fig,
        epoch,
        span_days=span_days,
        n_frames=n_frames,
        solar_scope=solar_scope,
        complete_orbits=complete_orbits,
    )
    dur_ms = max(50, int(1000 / max(1.0, fps)))
    return frames, p_idx, m_idx, dur_ms


def _inject_solar_orbit_animation(
    fig,
    *,
    epoch: datetime,
    span_days: float,
    n_frames: int,
    fps: float,
    solar_scope: str,
    complete_orbits: bool = False,
) -> bool:
    """在 st.plotly_chart 渲染后，用 st.html 在同页驱动公转（避免 components iframe）。"""
    from solar_system.galaxy_animation import solar_restyle_streamlit_html

    frames, p_idx, m_idx, dur_ms = _collect_orbit_animation(
        fig,
        epoch=epoch,
        span_days=span_days,
        n_frames=n_frames,
        fps=fps,
        solar_scope=solar_scope,
        complete_orbits=complete_orbits,
    )
    if not frames or p_idx is None:
        return False
    html = solar_restyle_streamlit_html(
        frames,
        p_idx,
        m_idx,
        dur_ms,
        loop=True,
        planet_trace_name=SOLAR_SYSTEM_TRACE_NAME,
        moon_trace_name="太阳系·卫星",
    )
    st.html(html, unsafe_allow_javascript=True)
    return True


def _render_embedded_orbit_chart(
    fig,
    *,
    epoch: datetime,
    span_days: float,
    n_frames: int,
    fps: float,
    solar_scope: str,
    complete_orbits: bool = False,
) -> bool:
    """整图嵌入 iframe（与导出 HTML 相同机制），兼容性最好。"""
    import streamlit.components.v1 as components

    from solar_system.galaxy_animation import figure_to_solar_player_html

    dur_ms = max(50, int(1000 / max(1.0, fps)))
    body = figure_to_solar_player_html(
        fig,
        start=epoch,
        span_days=span_days,
        n_frames=n_frames,
        frame_duration_ms=dur_ms,
        loop=True,
        solar_scope=solar_scope,
        complete_orbits=complete_orbits,
    )
    components.html(
        f'<!DOCTYPE html><html><head><meta charset="utf-8"/>'
        f'<style>html,body{{margin:0;padding:0;background:#050510;}}</style>'
        f"</head><body>{body}</body></html>",
        height=680,
        scrolling=False,
    )
    return True


def _prepare_figure(
    display_epoch: datetime,
    *,
    show_orbits: bool,
    show_moons: bool,
    show_all_bodies: bool,
    show_nearby_galaxies: bool,
    show_planet_rings: bool,
    show_belt_zones: bool,
    solar_shell_mode: bool,
    galaxy_interior_id: str | None,
    solar_scale: float,
    camera_use: str,
    focus_id: str,
    focus_body,
    nav_scope: str,
    animate_solar: bool,
    animation_span_days: float,
    animation_frames: int,
    animation_fps: float,
):
    set_catalog_epoch(display_epoch)
    fig = _solar_figure(
        display_epoch.isoformat(),
        show_orbits,
        show_moons,
        show_all_bodies,
        show_nearby_galaxies,
        show_planet_rings,
        show_belt_zones,
        solar_shell_mode,
        galaxy_interior_id,
        solar_scale,
        camera_use,
        focus_id,
        animate_solar,
        animation_span_days,
        animation_frames,
        animation_fps,
    )
    proximity_r = proximity_radius_for_body(focus_body, 0.5) if focus_body else 0.5
    apply_figure_interaction_styles(
        fig,
        focus_body=focus_body,
        focus_id=focus_id,
        proximity_radius_kly=proximity_r,
        solar_scope=nav_scope,
    )
    _cam_key = scene_camera_apply_key(
        fig,
        camera=camera_use,
        view_mode="solar",
        focus_body_id=focus_id,
        solar_display_kly_per_au=solar_scale,
        solar_shell_mode=solar_shell_mode,
        galaxy_interior_id=galaxy_interior_id,
    )
    if st.session_state.get("_solar_cam_key") != _cam_key:
        apply_scene_camera(
            fig,
            camera=camera_use,
            view_mode="solar",
            focus_body=focus_body,
            focus_body_id=focus_id,
            solar_layouts=getattr(fig, "_tianwen_solar_layouts", None),
            solar_scope=nav_scope,
            solar_display_kly_per_au=solar_scale,
            solar_epoch=display_epoch,
            scene_origin="heliocentric",
        )
        st.session_state._solar_cam_key = _cam_key
    return fig


starsys_mode = bool(st.session_state.entered_nearest_systems)
stars100_mode = bool(st.session_state.entered_stars_100ly) and not starsys_mode
galaxy_mode = (
    bool(st.session_state.entered_galaxy_id)
    and not stars100_mode
    and not starsys_mode
)
shell_mode = (
    not st.session_state.entered_solar_system
    and not galaxy_mode
    and not stars100_mode
    and not starsys_mode
)
_galaxy_interior_id = st.session_state.entered_galaxy_id if galaxy_mode else None

st.title("天问 · 太阳系")
if shell_mode:
    st.caption(
        "天球视图：中心紫点=太阳系，外围紫点=5 个邻近星系。"
        " **点击任一紫点** 进入对应示意视图；侧栏可进入 **最近恒星系统** 或 **80 光年邻域**。"
    )
elif starsys_mode:
    if st.session_state.get("starsys_interior_system_id"):
        st.caption(
            "恒星系统内部 · 日心 AU 尺度 · 实线/虚线为双星轨道示意。"
            " 侧栏「返回系统总览」回到邻域图。"
        )
    else:
        st.caption(
            "最近恒星系统 · 太阳在原点 · **点击菱形系统** 进入内部结构（双星轨道、成员位置）。"
            " 点击太阳进入太阳系。"
        )
elif stars100_mode:
    st.caption(
        "80 光年邻域 · 太阳在原点 · 恒星位置来自 Gaia 视差（日心直角，ly）。"
        " **点击中心太阳** 进入太阳系；**点击比邻星等有内部图的名星** 直接进入恒星系统 AU 尺度三维图。"
    )
elif galaxy_mode:
    _gname = next(
        (b.name_zh for b in build_solar_nearby_galaxy_bodies() if b.id == _galaxy_interior_id),
        "邻近星系",
    )
    st.caption(
        f"星系示意 · {_gname} · 中心为压缩后的星系模型，边缘黄点标示太阳系方向。"
        " 侧栏「返回天球」可切换其他星系。"
    )
else:
    st.caption(
        "行星视图 · 黄道面俯视 · 历元真实位置。"
        " 使用侧栏「返回天球」回到紫点总览。"
        " **浏览器刷新（F5）会保留当前视图**（地址栏参数自动同步，可收藏链接）。"
    )

with st.sidebar:
    st.header("天体")
    pick_on_click = st.slider(
        "点击匹配半径 (kly)",
        min_value=0.05,
        max_value=2.0,
        step=0.05,
        key="pick_radius_kly",
    )
    focus_id = st.session_state.focus_body_id

    if shell_mode:
        if st.button("最近恒星系统", type="primary", key="enter_starsys"):
            _enter_nearest_systems()
            st.rerun()
        if st.button("进入 80 光年邻域", key="enter_stars100"):
            _enter_stars_100ly()
            st.rerun()
        if focus_id == LOD_SOLAR_BEACON_ID:
            if st.button("进入太阳系", key="enter_solar"):
                _enter_solar_system()
                st.rerun()
        elif is_nearby_galaxy_id(focus_id):
            if st.button("进入该星系", key="enter_galaxy"):
                _enter_galaxy(focus_id)
                st.rerun()
    elif starsys_mode:
        if st.session_state.get("starsys_interior_system_id"):
            if st.button("返回系统总览", type="primary", key="exit_starsys_interior"):
                _exit_system_interior()
                st.rerun()
        else:
            if st.button("返回天球", type="primary", key="exit_starsys"):
                _exit_to_shell()
                st.rerun()
        if st.button("进入太阳系", key="starsys_to_solar"):
            _enter_solar_system()
            st.rerun()
        if not st.session_state.get("starsys_interior_system_id"):
            if st.button("80 光年全星图", key="starsys_to_100ly"):
                _enter_stars_100ly()
                st.rerun()
    elif stars100_mode:
        if st.button("返回天球", type="primary", key="exit_stars100"):
            _exit_to_shell()
            st.rerun()
        if st.button("最近恒星系统", key="stars100_to_starsys"):
            _enter_nearest_systems()
            st.rerun()
        if st.button("进入太阳系", key="stars100_to_solar"):
            _enter_solar_system()
            st.rerun()
    else:
        if st.button("返回天球", type="primary"):
            _exit_to_shell()
            st.rerun()

    st.divider()
    st.header("显示")
    _in_planet_view = not shell_mode and not galaxy_mode and not stars100_mode and not starsys_mode
    show_orbits = st.checkbox(
        "行星轨道", disabled=not _in_planet_view, key="pref_orbits",
    )
    show_moons = st.checkbox(
        "主要卫星", disabled=not _in_planet_view, key="pref_moons",
    )
    show_planet_rings = st.checkbox(
        "行星环（CSV）", disabled=not _in_planet_view, key="pref_rings",
        help="土星/天王星/海王星/木星等环，来自 rings_and_zones.csv",
    )
    show_belt_zones = st.checkbox(
        "小行星带/柯伊伯带", disabled=not _in_planet_view, key="pref_belts",
    )
    show_all_bodies = st.checkbox(
        "全部小行星/彗星",
        disabled=not _in_planet_view,
        key="pref_all_bodies",
        help="默认仅行星与矮行星；开启后点会很多",
    )
    show_nearby_galaxies = st.checkbox(
        "邻近星系（5 个）",
        key="pref_nearby_gal",
        help="天球外围紫点：大麦哲伦云、M31 等",
    )
    solar_scale = st.slider(
        "显示比例 (kly/AU)",
        0.04, 0.40,
        float(st.session_state.get("last_solar_scale", display_kly_per_au())),
        0.02,
        help="进入行星视图后生效",
        disabled=not _in_planet_view,
        key="last_solar_scale",
    )
    if _in_planet_view:
        set_display_kly_per_au(solar_scale)

    stars100_max_ly = float(st.session_state.pref_stars100_max_ly)
    starsys_max_ly = float(st.session_state.pref_starsys_max_ly)
    starsys_limit = int(st.session_state.pref_starsys_limit)
    if starsys_mode:
        st.subheader("最近恒星系统")
        starsys_max_ly = st.slider(
            "搜索半径 (ly)",
            8.0, 40.0,
            float(st.session_state.pref_starsys_max_ly),
            1.0,
            key="pref_starsys_max_ly",
        )
        starsys_limit = st.slider(
            "显示系统数",
            10, 60,
            int(st.session_state.pref_starsys_limit),
            5,
            key="pref_starsys_limit",
        )
        _fetch_ly = max(starsys_max_ly, 80.0)
        if not cache_covers_max_ly(_fetch_ly):
            if st.button("下载 Gaia 数据", type="primary", key="fetch_starsys_btn"):
                st.session_state._force_fetch_100ly = True
        else:
            st.caption(f"数据覆盖 ≤{_fetch_ly:.0f} ly")
        export_starsys = st.button("导出系统图 HTML")
    else:
        export_starsys = False
    if stars100_mode:
        st.subheader("80 光年邻域")
        stars100_max_ly = st.slider(
            "最大距离 (ly)",
            20.0, 80.0,
            float(st.session_state.pref_stars100_max_ly),
            5.0,
            key="pref_stars100_max_ly",
        )
        if not cache_covers_max_ly(stars100_max_ly):
            if st.button("立即下载 80 ly 数据", type="primary", key="fetch_100ly_btn"):
                st.session_state._force_fetch_100ly = True
        else:
            st.caption(f"已加载 ≤{stars100_max_ly:.0f} ly Gaia 星表")
        if st.button("重新下载 Gaia 数据", key="refetch_100ly_btn"):
            st.session_state._force_fetch_100ly = True
        export_stars100 = st.button("导出邻域 HTML")
    else:
        export_stars100 = False

    st.subheader("历元")
    use_now = st.checkbox("当前 UTC", value=True, disabled=stars100_mode or starsys_mode)
    if st.button("刷新历元", disabled=not use_now or stars100_mode or starsys_mode):
        st.session_state.pop("solar_epoch_cached", None)
    if use_now:
        if "solar_epoch_cached" not in st.session_state:
            st.session_state.solar_epoch_cached = datetime.now(timezone.utc).replace(
                second=0, microsecond=0,
            )
        solar_epoch = st.session_state.solar_epoch_cached
    else:
        d = st.date_input("日期 (UTC)", value=datetime.now(timezone.utc).date())
        t = st.time_input("时间 (UTC)", value=time(12, 0))
        solar_epoch = datetime.combine(d, t, tzinfo=timezone.utc)

    _engine = active_solar_engine(solar_epoch)
    st.caption(f"{solar_epoch_label(solar_epoch)} · {engine_display_name(_engine)}")
    if not de421_available():
        st.caption("未安装 data/de421.bsp · 可运行: python scripts/download_ephemeris.py")

    _nav_scope = "all" if show_all_bodies else ("major_moons" if show_moons else "major")
    if starsys_mode:
        _sys_list = load_nearest_star_systems(
            max_ly=starsys_max_ly, limit=starsys_limit,
        )
        st.session_state._starsys_nav_list = _sys_list
        _nav_pairs = [("太阳（原点）", STARS_100_BEACON_ID)]
        _nav_pairs.extend(
            (
                f"{s['system_label']} · {float(s['distance_ly']):.2f} ly",
                str(s["_uid"]),
            )
            for s in _sys_list
        )
        _cur_focus = st.session_state.focus_body_id
        if _cur_focus not in dict(_nav_pairs).values():
            _extra = system_by_uid(_sys_list, _cur_focus)
            if _extra:
                _nav_pairs.insert(
                    1,
                    (
                        f"{_extra['system_label']} · {float(_extra['distance_ly']):.2f} ly",
                        _cur_focus,
                    ),
                )
            elif str(_cur_focus).startswith("sys_"):
                _nav_pairs.insert(1, (str(_cur_focus), _cur_focus))
    elif stars100_mode:
        _nav_pairs = [("太阳（原点）", STARS_100_BEACON_ID)]
        _nav_pairs.extend(
            (
                str(r.get("system_label") or r.get("name_zh") or gaia_display_name(r)),
                str(r["_uid"]),
            )
            for r in load_records_within_ly(max_ly=stars100_max_ly)[:200]
        )
    elif shell_mode:
        _nav_pairs = _shell_nav_pairs(show_nearby_galaxies)
    elif galaxy_mode:
        _nav_pairs = _shell_nav_pairs(show_nearby_galaxies=True)
    else:
        _nav_pairs = _cached_solar_nav(solar_epoch.isoformat(), _nav_scope)
    name_to_id = dict(_nav_pairs)
    _labels = list(name_to_id.keys())
    _focus_idx = next(
        (i for i, lid in enumerate(_labels) if name_to_id.get(lid) == st.session_state.focus_body_id),
        0,
    )
    if starsys_mode and "_starsys_sb_pick" not in st.session_state:
        st.session_state._starsys_sb_pick = st.session_state.focus_body_id
    pick_label = st.selectbox("选择天体", _labels, index=_focus_idx)
    _picked_id = name_to_id.get(pick_label, st.session_state.focus_body_id)
    if _picked_id in name_to_id.values() or _picked_id == st.session_state.focus_body_id:
        st.session_state.focus_body_id = _picked_id
    if starsys_mode and _picked_id != st.session_state.get("_starsys_sb_pick"):
        st.session_state._starsys_sb_pick = _picked_id
        if _picked_id == STARS_100_BEACON_ID and st.session_state.get("starsys_interior_system_id"):
            _exit_system_interior()
            st.rerun()
        elif _picked_id.startswith("sys_"):
            _sys_pick = system_by_uid(_sys_list, _picked_id)
            if _sys_pick:
                _target_sid = str(_sys_pick.get("system_id", ""))
                if st.session_state.get("starsys_interior_system_id") != _target_sid:
                    _enter_system_interior(_sys_pick)
                    st.rerun()
    if galaxy_mode and is_nearby_galaxy_id(_picked_id):
        st.session_state.entered_galaxy_id = _picked_id
        st.session_state.pop("_solar_cam_key", None)
    elif galaxy_mode and _picked_id == LOD_SOLAR_BEACON_ID:
        st.session_state.entered_galaxy_id = None
        st.session_state.pop("_solar_cam_key", None)
    elif shell_mode:
        st.session_state.entered_galaxy_id = None

    animate_orbit = False
    anim_embed_chart = False
    anim_complete_orbits = False
    animation_span_days = float(st.session_state.pref_anim_span)
    animation_frames = int(st.session_state.pref_anim_frames)
    animation_fps = int(st.session_state.pref_anim_fps)
    if _in_planet_view:
        st.caption("快捷")
        qcols = st.columns(3)
        for i, (label, bid) in enumerate([
            ("太阳", "sol_sun"), ("水星", "sol_mercury"), ("金星", "sol_venus"),
            ("地球", "sol_earth"), ("火星", "sol_mars"), ("木星", "sol_jupiter"),
            ("土星", "sol_saturn"), ("天王星", "sol_uranus"), ("海王星", "sol_neptune"),
        ]):
            if qcols[i % 3].button(label, key=f"q_{bid}"):
                st.session_state.focus_body_id = bid
                st.rerun()

    if starsys_mode or stars100_mode:
        cam_label = "邻域总览"
    elif shell_mode or galaxy_mode:
        cam_options = {"天球俯视": "solar_system", "星系俯视": "solar_system"}
        if shell_mode:
            cam_options["飞向选中天体"] = "focus"
        cam_label = st.selectbox("视角", list(cam_options.keys()), key="solar_camera_select")
    else:
        cam_options = {
            "三维斜视": "local",
            "黄道俯视": "solar_system",
            "飞向选中天体": "focus",
        }
        cam_label = st.selectbox("视角", list(cam_options.keys()), key="solar_camera_select")
    export_static = st.button("导出静态 HTML")

focus_id = st.session_state.focus_body_id
display_epoch = solar_epoch

set_catalog_epoch(display_epoch)
get_catalog(
    display_epoch,
    include_nearby=False,
    include_exoplanets=False,
    include_nearby_galaxies=show_nearby_galaxies,
    include_solar_in_catalog=False,
)

stars100_records: list = []
starsys_records: list = []

if shell_mode and focus_id == LOD_SOLAR_BEACON_ID:
    focus_body = solar_shell_beacon_body()
elif stars100_mode or starsys_mode:
    focus_body = None
elif shell_mode or galaxy_mode:
    focus_body = get_body(focus_id, display_epoch)
else:
    focus_body = solar_body_by_id(focus_id, display_epoch, scope=_nav_scope) or get_body(
        focus_id, display_epoch,
    )

camera_use = _resolve_camera_use(
    cam_label,
    has_focus=focus_body is not None,
    shell_mode=shell_mode,
    galaxy_mode=galaxy_mode,
)

chart_col, info_col = st.columns([2.2, 1])

@st.fragment
def _planet_chart_fragment(
    fig,
    *,
    pick_on_click: float,
    focus_id: str,
) -> object | None:
    """行星视图图表区：静态图 + 点击选体（局部刷新）。"""
    chart_event = st.plotly_chart(
        fig,
        use_container_width=True,
        on_select="rerun",
        key="solar_main",
        config={"scrollZoom": True, "displayModeBar": True},
    )
    if chart_event and getattr(chart_event, "selection", None):
        sel = chart_event.selection
        if getattr(sel, "points", None):
            pt = sel.points[0]
            bid = resolve_click_to_body_id(fig, pt, pick_radius_kly=pick_on_click)
            if bid and bid != focus_id:
                st.session_state.focus_body_id = bid
                st.rerun(scope="fragment")
    return chart_event


with chart_col:
    chart_event = None
    fig = None
    if starsys_mode:
        _interior_id = st.session_state.get("starsys_interior_system_id")
        if _interior_id:
            _all = load_nearest_star_systems(
                max_ly=max(starsys_max_ly, 25.0), limit=60,
            )
            _sys = next((s for s in _all if s.get("system_id") == _interior_id), None)
            if _sys is None and starsys_records:
                _sys = system_by_uid(starsys_records, focus_id)
            if _sys:
                fig, _interior = _cached_interior_figure(
                    _interior_id, str(_sys.get("_uid", "")),
                )
                if fig is None:
                    st.error("无法构建该系统内部结构")
                else:
                    chart_event = st.plotly_chart(
                        fig,
                        use_container_width=True,
                        key="starsys_interior_main",
                        config={"scrollZoom": True, "displayModeBar": True},
                    )
                    st.caption(_interior.summary if _interior else "")
            else:
                st.warning("未找到该系统，已返回总览。")
                _exit_system_interior()
                st.rerun()
        else:
            _fetch_ly = max(starsys_max_ly, 80.0)
            _need_fetch = (
                not cache_covers_max_ly(_fetch_ly)
                or st.session_state.pop("_force_fetch_100ly", False)
            )
            if _need_fetch and not st.session_state.get("_stars100_fetch_running"):
                st.session_state._stars100_fetch_running = True
                with st.spinner(f"正在从 Gaia 下载 ≤{_fetch_ly:.0f} ly 数据…"):
                    try:
                        _n = ensure_gaia_cache_100ly(max_ly=_fetch_ly)
                        _cached_starsys_figure.clear()
                        _cached_stars100_figure.clear()
                        _cached_interior_figure.clear()
                        st.session_state._stars100_fetch_ok = _n
                    except Exception as _ex:
                        st.session_state._stars100_fetch_err = str(_ex)
                    finally:
                        st.session_state._stars100_fetch_running = False
                st.rerun()
            if st.session_state.get("_stars100_fetch_ok"):
                st.success(f"已更新 {st.session_state.pop('_stars100_fetch_ok')} 条 Gaia 记录")
            if st.session_state.get("_stars100_fetch_err"):
                st.error(f"下载失败：{st.session_state.pop('_stars100_fetch_err')}")
            fig, starsys_records = _cached_starsys_figure(
                starsys_max_ly, starsys_limit, catalog_cache_mtime(),
            )
            if fig is None:
                st.error("无恒星系统数据（请先下载 Gaia 或扩大搜索半径）")
            else:
                _clicked = plotly_events(
                    fig,
                    click_event=True,
                    select_event=False,
                    hover_event=False,
                    override_width="100%",
                    override_height=620,
                    key="starsys_main_click",
                )
                if starsys_records:
                    st.caption(
                        f"共 {len(starsys_records)} 个系统 · "
                        f"最近 {float(starsys_records[0]['distance_ly']):.2f} ly · "
                        f"单击菱形系统点进入内部三维图（AU 尺度）"
                    )
                _fresh = _consume_plotly_click("starsys_main_click", _clicked)
                if _fresh and fig is not None:
                    _uid = resolve_systems_click(fig, _fresh[0])
                    if _starsys_pick_navigate(
                        _uid, starsys_records=starsys_records,
                    ):
                        st.rerun()
    elif stars100_mode:
        _need_fetch = (
            not cache_covers_max_ly(stars100_max_ly)
            or st.session_state.pop("_force_fetch_100ly", False)
        )
        if _need_fetch and not st.session_state.get("_stars100_fetch_running"):
            st.session_state._stars100_fetch_running = True
            with st.spinner(
                f"正在从 Gaia 下载 ≤{stars100_max_ly:.0f} ly 恒星数据（约 1–3 分钟）…",
            ):
                try:
                    _n = ensure_gaia_cache_100ly(max_ly=stars100_max_ly)
                    _cached_stars100_figure.clear()
                    st.session_state._stars100_fetch_ok = _n
                except Exception as _ex:
                    st.session_state._stars100_fetch_err = str(_ex)
                finally:
                    st.session_state._stars100_fetch_running = False
            st.rerun()
        if st.session_state.get("_stars100_fetch_ok"):
            st.success(f"已更新 {st.session_state.pop('_stars100_fetch_ok')} 颗恒星（≤{stars100_max_ly:.0f} ly）")
        if st.session_state.get("_stars100_fetch_err"):
            st.error(f"下载失败：{st.session_state.pop('_stars100_fetch_err')}")
        fig, stars100_records = _cached_stars100_figure(
            stars100_max_ly, catalog_cache_mtime(),
        )
        cov = coverage_hint(stars100_records, max_ly=stars100_max_ly)
        if fig is None:
            st.error(cov or "无恒星数据")
        else:
            _clicked100 = plotly_events(
                fig,
                click_event=True,
                select_event=False,
                hover_event=False,
                override_width="100%",
                override_height=620,
                key="stars100_main_click",
            )
            _fresh100 = _consume_plotly_click("stars100_main_click", _clicked100)
            if _fresh100 and fig is not None:
                _uid100 = resolve_stars100_click(fig, _fresh100[0])
                if _navigate_stars100_click(_uid100, stars100_records):
                    st.rerun()
            if cov:
                st.warning(cov)
            note = catalog_note()
            if note:
                st.caption(note)
            st.caption(
                f"共 {len(stars100_records)} 颗星 · "
                f"最远 {float(stars100_records[-1]['distance_ly']):.2f} ly · "
                "点击太阳进入太阳系 · 点击比邻星等名星进入恒星系统内部三维图"
            )
    else:
        fig = _prepare_figure(
            display_epoch,
            show_orbits=show_orbits,
            show_moons=show_moons,
            show_all_bodies=show_all_bodies,
            show_nearby_galaxies=show_nearby_galaxies,
            show_planet_rings=show_planet_rings,
            show_belt_zones=show_belt_zones,
            solar_shell_mode=shell_mode,
            galaxy_interior_id=_galaxy_interior_id,
            solar_scale=solar_scale,
            camera_use=camera_use,
            focus_id=focus_id,
            focus_body=focus_body,
            nav_scope=_nav_scope,
            animate_solar=False,
            animation_span_days=animation_span_days,
            animation_frames=animation_frames,
            animation_fps=animation_fps,
        )
    if not stars100_mode and not starsys_mode:
        if _in_planet_view and not shell_mode and not galaxy_mode:
            chart_event = _planet_chart_fragment(
                fig,
                pick_on_click=pick_on_click,
                focus_id=focus_id,
            )
        else:
            chart_event = st.plotly_chart(
                fig,
                use_container_width=True,
                on_select="rerun",
                key="solar_main",
                config={"scrollZoom": True, "displayModeBar": True},
            )
    if starsys_mode or stars100_mode:
        pass
    elif shell_mode:
        st.caption(
            f"视角：{cam_label} · 历元 {solar_epoch_label(display_epoch)} · 点击紫点进入太阳系或邻近星系"
        )
    elif galaxy_mode:
        st.caption(
            f"视角：{cam_label} · 历元 {solar_epoch_label(display_epoch)} · 示意尺度，非真实大小"
        )
    else:
        st.caption(
            f"视角：{cam_label} · 历元 {solar_epoch_label(display_epoch)}"
            " · 静态三维图 · 拖动旋转 · 点击行星或侧栏切换天体"
        )

with info_col:
    if starsys_mode:
        _interior_id = st.session_state.get("starsys_interior_system_id")
        if _interior_id:
            st.subheader("内部结构")
            _sys = system_by_uid(starsys_records, focus_id)
            if _sys is None:
                _all = load_nearest_star_systems(max_ly=40.0, limit=60)
                _sys = next((s for s in _all if s.get("system_id") == _interior_id), None)
            if _sys:
                _interior = resolve_interior(_sys)
                detail = interior_detail_dict(_interior, system=_sys)
                st.markdown(f"### {detail['系统']}")
                for k, v in detail.items():
                    if k == "系统":
                        continue
                    st.markdown(f"**{k}**")
                    st.write(v)
            else:
                st.info("系统数据加载中…")
        else:
            st.subheader("系统详情")
            if focus_id == STARS_100_BEACON_ID:
                st.markdown("### 太阳")
                st.write("太阳系原点。点击下方进入行星三维图。")
                if st.button("进入太阳系", type="primary", key="starsys_info_enter_solar"):
                    _enter_solar_system()
                    st.rerun()
            else:
                _nav_sys = st.session_state.get("_starsys_nav_list") or []
                _sys = system_by_uid(starsys_records, focus_id) or system_by_uid(_nav_sys, focus_id)
                if _sys:
                    detail = system_detail_dict(_sys)
                    st.markdown(f"### {detail['恒星系统']}")
                    for k, v in detail.items():
                        if k == "恒星系统":
                            continue
                        st.markdown(f"**{k}**")
                        st.write(v)
                    if st.button(
                        "查看系统内部结构",
                        type="primary",
                        key="starsys_enter_interior",
                    ):
                        _enter_system_interior(_sys)
                        st.rerun()
                else:
                    st.info("点击图中的系统点，或从左侧列表选择。")
            with st.expander("数据说明"):
                st.write(
                    "由 Gaia 邻近星表按系统聚合。"
                    " 具文献参数的系统（如半人马座 α、天狼星）显示轨道示意；"
                    " 其余多星系统用 Gaia 角距推算投影间距。"
                )
    elif stars100_mode:
        st.subheader("详情")
        if focus_id == STARS_100_BEACON_ID:
            st.markdown("### 太阳")
            st.write("日心原点 (0, 0, 0) ly。点击图中太阳或下方按钮进入太阳系。")
            if st.button("进入太阳系", type="primary", key="stars100_info_enter_solar"):
                _enter_solar_system()
                st.rerun()
        else:
            _rec = record_by_uid(stars100_records, focus_id)
            if _rec:
                detail = star_detail_dict(_rec)
                st.markdown(f"### {detail.get('恒星系统', detail.get('恒星', '—'))}")
                for k, v in detail.items():
                    if k == "恒星系统":
                        continue
                    st.markdown(f"**{k}**")
                    st.write(v)
                if star_record_catalog_system_id(_rec):
                    if st.button(
                        "进入恒星系统内部结构",
                        type="primary",
                        key="stars100_enter_interior",
                    ):
                        if _enter_catalog_system_from_star(_rec):
                            st.rerun()
            else:
                st.info("点击图中的星点，或从左侧列表选择。")
        with st.expander("数据说明"):
            st.write(
                "位置由 Gaia 赤经、赤纬与视差换算为日心直角坐标 (ly)。"
                " 首次进入本页会自动下载 ≤80 ly 星表；也可侧栏「重新下载」。"
            )
            _cn = catalog_note()
            if _cn:
                st.caption(_cn)
    else:
        _info_body = focus_body
        if galaxy_mode or (not shell_mode):
            _info_body = (
                solar_body_by_id(focus_id, display_epoch, scope=_nav_scope)
                or get_body(focus_id, display_epoch)
                or focus_body
            )
        _info_engine = active_solar_engine(display_epoch)

        st.subheader("详情")
        if _info_body:
            if shell_mode and is_solar_shell_beacon(_info_body):
                st.markdown("### 太阳系")
                st.write("天球中心紫点表示日心与我们所在的恒星系。")
                st.write(_info_body.notes)
                if st.button("进入行星视图", type="primary", key="info_enter_solar"):
                    _enter_solar_system()
                    st.rerun()
            elif shell_mode and _info_body and is_nearby_galaxy_id(_info_body.id):
                st.markdown(f"### {_info_body.name_zh}")
                st.write(_info_body.notes)
                if st.button("进入星系示意", type="primary", key="info_enter_galaxy"):
                    _enter_galaxy(_info_body.id)
                    st.rerun()
            else:
                detail = body_detail_dict(_info_body)
                st.markdown(f"### {detail['名称']}")
                for k, v in detail.items():
                    if k == "名称":
                        continue
                    st.markdown(f"**{k}**")
                    st.write(v)
        else:
            st.info("点击图中紫点，或使用左侧列表。")

        if _info_body and not shell_mode:
            near_r = proximity_radius_for_body(_info_body, 0.5)
            st.subheader(f"邻近（≤{near_r:.3f} kly）")
            _near_realms = (
                frozenset({"solar_system", "local_galaxy"})
                if _info_body.realm == "local_galaxy"
                else frozenset({"solar_system"})
            )
            neighbors = nearest_bodies(
                _info_body.x_kly, _info_body.y_kly, _info_body.z_kly,
                radius_kly=near_r,
                limit=12,
                realms=_near_realms,
                when=display_epoch,
                solar_scope=_nav_scope,
            )
            for body, dist in neighbors:
                if body.id == _info_body.id:
                    continue
                if st.button(f"{body.name_zh} ({dist:.3f} kly)", key=f"near_{body.id}"):
                    st.session_state.focus_body_id = body.id
                    st.rerun()

        with st.expander("位置说明"):
            st.write(solar_position_accuracy_note(engine=_info_engine, when=display_epoch))

if chart_event and getattr(chart_event, "selection", None) and (shell_mode or galaxy_mode):
    sel = chart_event.selection
    if getattr(sel, "points", None):
        pt = sel.points[0]
        bid = resolve_click_to_body_id(fig, pt, pick_radius_kly=pick_on_click)
        if bid:
            if shell_mode and bid == LOD_SOLAR_BEACON_ID:
                _enter_solar_system()
                st.rerun()
            elif shell_mode and is_nearby_galaxy_id(bid):
                _enter_galaxy(bid)
                st.rerun()
            elif bid != st.session_state.focus_body_id:
                st.session_state.focus_body_id = bid
                st.rerun()

_sync_session_to_url(
    shell_mode=shell_mode,
    galaxy_mode=galaxy_mode,
    stars100_mode=stars100_mode,
    stars100_max_ly=stars100_max_ly,
    galaxy_id=_galaxy_interior_id,
    focus_id=focus_id,
    show_orbits=show_orbits,
    show_moons=show_moons,
    show_planet_rings=show_planet_rings,
    show_belt_zones=show_belt_zones,
    show_all_bodies=show_all_bodies,
    show_nearby_galaxies=show_nearby_galaxies,
    animate_orbit=animate_orbit,
    anim_embed_chart=anim_embed_chart,
    animation_span_days=animation_span_days,
    animation_frames=animation_frames,
    animation_fps=animation_fps,
    animation_complete_orbits=anim_complete_orbits,
    solar_scale=solar_scale,
)

if export_stars100 and fig is not None:
    out = Path("output") / "nearby_stars_80ly.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    pio.write_html(fig, str(out), include_plotlyjs="cdn", auto_open=False)
    st.success(f"已保存：{out.resolve()}")

if export_starsys and fig is not None:
    out = Path("output") / "nearest_star_systems.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    pio.write_html(fig, str(out), include_plotlyjs="cdn", auto_open=False)
    st.success(f"已保存：{out.resolve()}")

if export_static and fig is not None:
    out = Path("output") / "solar_system_interactive.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    pio.write_html(
        fig,
        str(out),
        include_plotlyjs="cdn",
        auto_open=False,
        config={"scrollZoom": True, "displayModeBar": True},
    )
    st.success(f"已保存静态 HTML：{out.resolve()}")
