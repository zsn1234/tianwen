"""银河系交互图：全场景动画（银河结构旋转 + 太阳系历元运动）。"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

import numpy as np

from .galaxy_interactive import NAVIGABLE_TRACE_NAME, SOLAR_ORBIT_TRACE_NAME, SOLAR_SYSTEM_TRACE_NAME
from .body_constants import orbital_period_days
from .galaxy_solar_system import build_solar_system_bodies, solar_body_by_id, solar_epoch_label

# 不随银河结构旋转的图层（日心附近、轨道示意）
_FIXED_TRACE_NAMES = frozenset({
    "太阳系·银河位置",
    SOLAR_ORBIT_TRACE_NAME,
    "太阳系·小行星带",
    "太阳系·柯伊伯带示意",
})

_SOLAR_DYNAMIC_NAMES = frozenset({SOLAR_SYSTEM_TRACE_NAME, "太阳系·卫星"})
_MAX_DEMO_PERIOD_DAYS = 120_000.0


def _resolve_when(when: datetime | None) -> datetime:
    if when is None:
        return datetime.now(timezone.utc)
    if when.tzinfo is None:
        return when.replace(tzinfo=timezone.utc)
    return when.astimezone(timezone.utc)


def animation_epochs(
    start: datetime | None,
    *,
    span_days: float = 365.25,
    n_frames: int = 48,
) -> list[datetime]:
    t0 = _resolve_when(start)
    n = max(2, min(int(n_frames), 120))
    span = max(1.0, float(span_days))
    step = timedelta(days=span / (n - 1))
    return [t0 + step * i for i in range(n)]


def rotate_z_kly(
    x: Any,
    y: Any,
    z: Any,
    angle_rad: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """绕 Z 轴（银道面法向）旋转日心 kly 坐标。"""
    xa = np.asarray(x, dtype=float)
    ya = np.asarray(y, dtype=float)
    za = np.asarray(z, dtype=float)
    c, s = math.cos(angle_rad), math.sin(angle_rad)
    return xa * c - ya * s, xa * s + ya * c, za


@dataclass
class _TraceSnap:
    index: int
    kind: str  # rotate | solar | fixed
    x: np.ndarray
    y: np.ndarray
    z: np.ndarray


def _snapshot_figure(fig: Any) -> list[_TraceSnap]:
    snaps: list[_TraceSnap] = []
    for i, tr in enumerate(fig.data):
        name = getattr(tr, "name", None) or ""
        if name in _SOLAR_DYNAMIC_NAMES:
            kind = "solar"
        elif (
            name in _FIXED_TRACE_NAMES
            or name == NAVIGABLE_TRACE_NAME
            or name == SOLAR_ORBIT_TRACE_NAME
            or (name and name.startswith("太阳系·"))
        ):
            kind = "fixed"
        else:
            kind = "rotate"
        x = tr.x if tr.x is not None else []
        y = tr.y if tr.y is not None else []
        z = tr.z if tr.z is not None else []
        snaps.append(_TraceSnap(i, kind, np.asarray(x, dtype=float), np.asarray(y, dtype=float), np.asarray(z, dtype=float)))
    return snaps


def _clone_scatter3d(trace: Any, x: Any, y: Any, z: Any) -> Any:
    import plotly.graph_objects as go

    def _lst(a: Any) -> list:
        if a is None:
            return []
        if isinstance(a, np.ndarray):
            return a.tolist()
        return list(a)

    return go.Scatter3d(
        x=_lst(x),
        y=_lst(y),
        z=_lst(z),
        mode=trace.mode,
        name=trace.name,
        text=trace.text,
        textposition=getattr(trace, "textposition", None),
        textfont=getattr(trace, "textfont", None),
        marker=trace.marker,
        line=getattr(trace, "line", None),
        hoverinfo=trace.hoverinfo,
        hovertext=getattr(trace, "hovertext", None),
        customdata=getattr(trace, "customdata", None),
        legendgroup=getattr(trace, "legendgroup", None),
        showlegend=getattr(trace, "showlegend", None),
        opacity=getattr(trace, "opacity", None),
    )


def _marker_scatter(
    layouts: list,
    *,
    epoch_lbl: str,
    focus_id: str | None,
) -> tuple[Any, Any | None]:
    import plotly.graph_objects as go

    planets = []
    seen: set[str] = set()
    for lo in layouts:
        if lo.catalog.body_type not in ("planet", "dwarf_planet", "star"):
            continue
        if lo.body.id in seen:
            continue
        seen.add(lo.body.id)
        planets.append(lo)
    moons = [lo for lo in layouts if lo.catalog.body_type == "moon"]

    def _one(items: list, legend: str, base_size: float) -> go.Scatter3d | None:
        if not items:
            return None
        sizes, symbols = [], []
        for lo in items:
            b = lo.body
            if b.id == "sol_sun":
                s = 22.0 * (1.4 if focus_id and b.id == focus_id else 1.0)
                symbols.append("diamond")
            else:
                s = (base_size + 3.0) * (1.4 if focus_id and b.id == focus_id else 1.0)
                symbols.append("circle")
            sizes.append(s)
        bodies = [lo.body for lo in items]
        return go.Scatter3d(
            x=[b.x_kly for b in bodies],
            y=[b.y_kly for b in bodies],
            z=[b.z_kly for b in bodies],
            mode="markers+text",
            name=legend,
            text=[b.name_zh if b.id == "sol_sun" else "" for b in bodies],
            textposition="top center",
            textfont=dict(size=10, color="#FFE566"),
            customdata=[b.id for b in bodies],
            hovertext=[
                f"<b>{b.name_zh}</b>（太阳系 · {epoch_lbl}）<br>"
                + (
                    f"日心距 {b.distance_au:.4f} AU<br>"
                    if b.distance_au is not None and b.distance_au == b.distance_au else ""
                )
                + (f"半长径 ~{b.semi_major_au:.3f} AU<br>" if b.semi_major_au else "")
                + (b.notes[:100] + "…" if len(b.notes) > 100 else b.notes)
                for b in bodies
            ],
            hoverinfo="text",
            marker=dict(
                size=sizes,
                color=[b.color_hex or "#CCC" for b in bodies],
                symbol=symbols,
                line=dict(width=1, color="#444"),
                opacity=1.0,
            ),
        )

    return _one(planets, SOLAR_SYSTEM_TRACE_NAME, 14.0), _one(moons, "太阳系·卫星", 7.0)


def solar_playback_init_js(frame_duration_ms: int, *, loop: bool = True) -> str:
    """Plotly post_script：每轮从第 0 帧完整播放到末帧，再重置后循环（避免第二遍错乱）。"""
    loop_flag = "true" if loop else "false"
    return f"""(function() {{
  var DUR = {int(frame_duration_ms)};
  var LOOP = {loop_flag};
  var GAP = 80;

  function findGd() {{
    var local = document.querySelector('.js-plotly-plot');
    if (local && local.frames && local.frames.length) return local;
    try {{
      if (window.parent && window.parent.document) {{
        var plots = window.parent.document.querySelectorAll('.js-plotly-plot');
        if (plots.length) return plots[plots.length - 1];
      }}
    }} catch (e) {{}}
    return local;
  }}

  function clearTimers(gd) {{
    if (gd._tianwenTimer) {{
      clearTimeout(gd._tianwenTimer);
      gd._tianwenTimer = null;
    }}
  }}

  function after(p, cb, ms) {{
    if (p && typeof p.then === 'function') {{
      p.then(cb).catch(cb);
    }} else {{
      setTimeout(cb, ms);
    }}
  }}

  function resetToFirst(gd, cb) {{
    if (!gd.frames || !gd.frames.length) {{ if (cb) cb(); return; }}
    var p = Plotly.animate(gd, [gd.frames[0].name], {{
      mode: 'immediate',
      frame: {{duration: 0, redraw: false}},
      transition: {{duration: 0}}
    }});
    after(p, cb, 40);
  }}

  function playOnce(gd, cb) {{
    var p = Plotly.animate(gd, null, {{
      frame: {{duration: DUR, redraw: false}},
      fromcurrent: false,
      transition: {{duration: 0}},
      mode: 'immediate'
    }});
    var wait = DUR * Math.max(1, (gd.frames && gd.frames.length) || 1) + 60;
    after(p, cb, wait);
  }}

  function cycle(gd) {{
    if (gd._tianwenStopped) return;
    clearTimers(gd);
    playOnce(gd, function() {{
      if (gd._tianwenStopped) return;
      if (!LOOP) return;
      resetToFirst(gd, function() {{
        if (gd._tianwenStopped) return;
        gd._tianwenTimer = setTimeout(function() {{ cycle(gd); }}, GAP);
      }});
    }});
  }}

  function start() {{
    var gd = findGd();
    if (!gd || !gd.frames || !gd.frames.length) {{
      setTimeout(start, 280);
      return;
    }}
    if (gd._tianwenAutoplayOn) return;
    gd._tianwenAutoplayOn = true;
    gd._tianwenStopped = false;
    clearTimers(gd);
    resetToFirst(gd, function() {{ cycle(gd); }});
  }}

  setTimeout(start, 450);
}})();"""


def solar_playback_init_html(frame_duration_ms: int, *, loop: bool = True) -> str:
    """Streamlit components.html：在父页面查找 Plotly 图并自动播放。"""
    inner = solar_playback_init_js(frame_duration_ms, loop=loop)
    return f"<script>\n{inner}\n</script>"


def _layout_controls(
    fig: Any,
    frames: list,
    *,
    frame_duration_ms: int,
    loop: bool = False,
) -> None:
    import plotly.graph_objects as go

    fig.update_layout(margin=dict(b=100))
    fig.update_layout(
        updatemenus=[
            {
                "type": "buttons",
                "showactive": False,
                "x": 0.05,
                "y": 0.02,
                "xanchor": "left",
                "yanchor": "bottom",
                "bgcolor": "rgba(30,30,40,0.9)",
                "bordercolor": "#555",
                "font": {"color": "#EEE", "size": 11},
                "buttons": [
                    {
                        "label": "▶ 播放" + (" (循环)" if loop else ""),
                        "method": "animate",
                        "args": [
                            None,
                            {
                                "frame": {"duration": frame_duration_ms, "redraw": False},
                                "fromcurrent": False,
                                "transition": {"duration": 0},
                            },
                        ],
                    },
                    {
                        "label": "⏸ 暂停",
                        "method": "animate",
                        "args": [
                            [None],
                            {
                                "frame": {"duration": 0, "redraw": False},
                                "mode": "immediate",
                                "transition": {"duration": 0},
                            },
                        ],
                    },
                    *(
                        [
                            {
                                "label": "🔁 从头",
                                "method": "animate",
                                "args": [
                                    [frames[0].name],
                                    {
                                        "frame": {"duration": frame_duration_ms, "redraw": False},
                                        "mode": "immediate",
                                        "transition": {"duration": 0},
                                    },
                                ],
                            }
                        ]
                        if loop and frames
                        else []
                    ),
                ],
            },
        ],
        sliders=[
            {
                "active": 0,
                "x": 0.12,
                "y": 0.02,
                "len": 0.85,
                "xanchor": "left",
                "yanchor": "bottom",
                "bgcolor": "rgba(30,30,40,0.85)",
                "bordercolor": "#555",
                "font": {"color": "#AAA", "size": 10},
                "pad": {"b": 10, "t": 40},
                "currentvalue": {
                    "prefix": "帧: ",
                    "visible": True,
                    "xanchor": "right",
                    "font": {"color": "#FFE566", "size": 11},
                },
                "steps": [
                    {
                        "args": [
                            [fr.name],
                            {"frame": {"duration": 0, "redraw": False}, "mode": "immediate", "transition": {"duration": 0}},
                        ],
                        "label": (fr.name[:14] + "…") if len(fr.name) > 15 else fr.name,
                        "method": "animate",
                    }
                    for fr in frames
                ],
            },
        ],
    )


def attach_full_animation(
    fig: Any,
    *,
    start: datetime | None = None,
    span_days: float = 365.25,
    n_frames: int = 48,
    frame_duration_ms: int = 120,
    focus_id: str | None = None,
    title_prefix: str = "",
    galaxy_rotation_turns: float = 0.12,
    rotate_galaxy: bool = True,
    animate_solar: bool = True,
    solar_scope: str = "all",
    loop: bool = False,
) -> int:
    """
    全图动画：银盘/银晕/旋臂/地标/邻近星/系外行星等绕 Z 轴示意旋转；
    太阳系行星/卫星按历元真实运动。
    """
    import plotly.graph_objects as go

    snaps = _snapshot_figure(fig)
    if not snaps:
        return 0

    solar_indices = [s.index for s in snaps if s.kind == "solar"]
    if animate_solar and not solar_indices:
        animate_solar = False

    epochs = animation_epochs(start, span_days=span_days, n_frames=n_frames)
    n = len(epochs)
    frames: list[go.Frame] = []
    solar_traces_by_epoch: dict[str, dict[int, Any]] = {}
    if animate_solar:
        for when in epochs:
            key = when.isoformat()
            layouts = build_solar_system_bodies(when, scope=solar_scope)
            epoch_lbl = solar_epoch_label(when)
            p_tr, m_tr = _marker_scatter(layouts, epoch_lbl=epoch_lbl, focus_id=focus_id)
            solar_traces_by_epoch[key] = {}
            for idx in solar_indices:
                name = getattr(fig.data[idx], "name", None)
                if name == SOLAR_SYSTEM_TRACE_NAME and p_tr is not None:
                    solar_traces_by_epoch[key][idx] = p_tr
                elif name == "太阳系·卫星" and m_tr is not None:
                    solar_traces_by_epoch[key][idx] = m_tr

    for fi, when in enumerate(epochs):
        t = fi / max(1, n - 1)
        angle = 2.0 * math.pi * galaxy_rotation_turns * t if rotate_galaxy else 0.0
        epoch_lbl = solar_epoch_label(when)
        rot_deg = math.degrees(angle)

        solar_traces = solar_traces_by_epoch.get(when.isoformat(), {}) if animate_solar else {}

        frame_data: list[Any] = []
        trace_indices: list[int] = []
        for snap in snaps:
            if snap.kind == "fixed":
                continue
            if snap.kind == "rotate" and not rotate_galaxy:
                continue
            tr = fig.data[snap.index]
            if snap.kind == "solar" and animate_solar:
                if snap.index in solar_traces:
                    frame_data.append(solar_traces[snap.index])
                    trace_indices.append(snap.index)
            elif snap.kind == "rotate" and rotate_galaxy:
                rx, ry, rz = rotate_z_kly(snap.x, snap.y, snap.z, angle)
                frame_data.append(_clone_scatter3d(tr, rx, ry, rz))
                trace_indices.append(snap.index)

        parts = []
        if rotate_galaxy and galaxy_rotation_turns > 0:
            parts.append(f"银道旋转 {rot_deg:.0f}°(示意)")
        if animate_solar:
            parts.append(f"历元 {epoch_lbl}")
        subtitle = " · ".join(parts) or epoch_lbl

        frames.append(go.Frame(
            data=frame_data,
            traces=trace_indices,
            name=subtitle,
            layout=go.Layout(
                title=dict(
                    text=f"{title_prefix}{subtitle}".strip(),
                    x=0.5,
                    font=dict(size=14, color="#EEE"),
                ),
            ),
        ))

    fig.frames = frames
    _layout_controls(fig, frames, frame_duration_ms=frame_duration_ms, loop=loop)
    fig._tianwen_frame_duration_ms = frame_duration_ms  # type: ignore[attr-defined]
    fig._tianwen_animation_loop = loop  # type: ignore[attr-defined]
    return len(frames)


def attach_solar_animation(fig: Any, **kwargs: Any) -> int:
    """兼容旧接口：等同于全图动画（默认含银河旋转）。"""
    return attach_full_animation(fig, **kwargs)


def _solar_marker_sizes_for_ids(
    trace_name: str,
    body_ids: list[Any],
    *,
    focus_id: str | None,
) -> list[float]:
    base = 14.0 if trace_name == SOLAR_SYSTEM_TRACE_NAME else 7.0
    sizes: list[float] = []
    for raw in body_ids:
        bid = str(raw)
        if bid == "sol_sun":
            s = 22.0
        else:
            s = (base + 3.0) if trace_name == SOLAR_SYSTEM_TRACE_NAME else base
        if focus_id and bid == focus_id:
            s *= 1.4
        sizes.append(s)
    return sizes


def apply_animation_solar_focus(fig: Any, *, focus_id: str | None = None) -> None:
    """更新动画各帧内太阳系标记大小（切换焦点时不重建动画）。"""
    frames = getattr(fig, "frames", None)
    if not frames:
        return
    for fr in frames:
        data = getattr(fr, "data", None) or []
        for tr in data:
            name = getattr(tr, "name", None)
            if name not in _SOLAR_DYNAMIC_NAMES:
                continue
            cd = getattr(tr, "customdata", None)
            if cd is None:
                continue
            sizes = _solar_marker_sizes_for_ids(name, list(cd), focus_id=focus_id)
            if getattr(tr, "marker", None) is not None:
                tr.marker.size = sizes


def find_solar_trace_indices(fig: Any) -> tuple[int | None, int | None]:
    p_idx, m_idx = None, None
    for i, tr in enumerate(fig.data):
        name = getattr(tr, "name", None)
        if name == SOLAR_SYSTEM_TRACE_NAME:
            p_idx = i
        elif name == "太阳系·卫星":
            m_idx = i
    return p_idx, m_idx


def _unique_body_ids(customdata: Any) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    if customdata is None:
        return out
    for raw in customdata:
        bid = str(raw)
        if bid not in seen:
            seen.add(bid)
            out.append(bid)
    return out


def _xyz_for_ids(
    layouts: list,
    body_ids: list[str],
) -> dict[str, list[float]]:
    by_id = {lo.body.id: lo.body for lo in layouts}
    xs, ys, zs = [], [], []
    for bid in body_ids:
        b = by_id.get(bid)
        if b is None:
            xs.append(0.0)
            ys.append(0.0)
            zs.append(0.0)
        else:
            xs.append(float(b.x_kly))
            ys.append(float(b.y_kly))
            zs.append(float(b.z_kly))
    return {"x": xs, "y": ys, "z": zs}


def collect_solar_restyle_frames(
    fig: Any,
    start: datetime | None,
    *,
    span_days: float = 365.25,
    n_frames: int = 48,
    solar_scope: str = "major",
    complete_orbits: bool = False,
) -> tuple[list[dict[str, Any]], int | None, int | None]:
    """预计算各历元行星/卫星坐标，供 Plotly.restyle 循环（不依赖 frames 动画）。"""
    p_idx, m_idx = find_solar_trace_indices(fig)
    if p_idx is None:
        return [], None, None
    planet_ids = _unique_body_ids(getattr(fig.data[p_idx], "customdata", None))
    moon_ids: list[str] = []
    if m_idx is not None:
        moon_ids = _unique_body_ids(getattr(fig.data[m_idx], "customdata", None))

    if not complete_orbits:
        frames: list[dict[str, Any]] = []
        for when in animation_epochs(start, span_days=span_days, n_frames=n_frames):
            layouts = build_solar_system_bodies(when, scope=solar_scope)
            entry: dict[str, Any] = {
                "label": f"历元 {solar_epoch_label(when)}",
                "planets": _xyz_for_ids(layouts, planet_ids),
            }
            if moon_ids:
                entry["moons"] = _xyz_for_ids(layouts, moon_ids)
            frames.append(entry)
        return frames, p_idx, m_idx

    def _catalog_id(bid: str) -> str:
        return bid[4:] if bid.startswith("sol_") else bid

    t0 = _resolve_when(start)
    n = max(2, min(int(n_frames), 120))
    frames = []
    for i in range(n):
        t = i / max(1, n - 1)
        p_xyz = {"x": [], "y": [], "z": []}
        for bid in planet_ids:
            rec_id = _catalog_id(str(bid))
            period = min(_MAX_DEMO_PERIOD_DAYS, max(1.0, float(orbital_period_days(rec_id))))
            when = t0 + timedelta(days=t * period)
            b = solar_body_by_id(str(bid), when, scope=solar_scope)
            p_xyz["x"].append(float(getattr(b, "x_kly", 0.0) if b is not None else 0.0))
            p_xyz["y"].append(float(getattr(b, "y_kly", 0.0) if b is not None else 0.0))
            p_xyz["z"].append(float(getattr(b, "z_kly", 0.0) if b is not None else 0.0))

        entry: dict[str, Any] = {
            "label": f"教学演示：各自公转 1 圈 · t={t * 100:.0f}%",
            "planets": p_xyz,
        }
        if moon_ids:
            m_xyz = {"x": [], "y": [], "z": []}
            for bid in moon_ids:
                rec_id = _catalog_id(str(bid))
                period = min(_MAX_DEMO_PERIOD_DAYS, max(1.0, float(orbital_period_days(rec_id))))
                when = t0 + timedelta(days=t * period)
                b = solar_body_by_id(str(bid), when, scope=solar_scope)
                m_xyz["x"].append(float(getattr(b, "x_kly", 0.0) if b is not None else 0.0))
                m_xyz["y"].append(float(getattr(b, "y_kly", 0.0) if b is not None else 0.0))
                m_xyz["z"].append(float(getattr(b, "z_kly", 0.0) if b is not None else 0.0))
            entry["moons"] = m_xyz
        frames.append(entry)
    return frames, p_idx, m_idx


def solar_restyle_loop_js(
    frames: list[dict[str, Any]],
    planet_trace_idx: int,
    moon_trace_idx: int | None,
    frame_duration_ms: int,
    *,
    loop: bool = True,
    planet_trace_name: str | None = None,
    moon_trace_name: str | None = None,
) -> str:
    """用 restyle 逐帧改坐标；兼容独立 HTML 与 Streamlit（父页面 / st.html）。"""
    payload = json.dumps(frames, ensure_ascii=False)
    m_idx = moon_trace_idx if moon_trace_idx is not None else -1
    loop_flag = "true" if loop else "false"
    p_name = json.dumps(planet_trace_name or "")
    m_name = json.dumps(moon_trace_name or "")
    return f"""(function() {{
  var FRAMES = {payload};
  var P_IDX = {int(planet_trace_idx)};
  var M_IDX = {int(m_idx)};
  var P_TRACE_NAME = {p_name};
  var M_TRACE_NAME = {m_name};
  var DUR = {int(frame_duration_ms)};
  var LOOP = {loop_flag};
  var idx = 0;
  var timer = null;

  function plotlyLib() {{
    try {{
      if (window.Plotly) return window.Plotly;
      if (window.parent && window.parent.Plotly) return window.parent.Plotly;
    }} catch (e) {{}}
    return null;
  }}

  function pickPlot(nodes) {{
    for (var i = nodes.length - 1; i >= 0; i--) {{
      var g = nodes[i];
      if (g && g.data && g.data.length) return g;
    }}
    return null;
  }}

  function findGd() {{
    var local = document.querySelectorAll('.js-plotly-plot');
    var g = pickPlot(local);
    if (g) return g;
    try {{
      if (window.parent && window.parent.document) {{
        g = pickPlot(window.parent.document.querySelectorAll('.js-plotly-plot'));
        if (g) return g;
      }}
    }} catch (e) {{}}
    return null;
  }}

  function traceIndex(gd, name, fallback) {{
    if (!gd || !gd.data || !name) return fallback;
    for (var i = 0; i < gd.data.length; i++) {{
      if (gd.data[i].name === name) return i;
    }}
    return fallback;
  }}

  function showFrame(i) {{
    var Plotly = plotlyLib();
    var gd = findGd();
    if (!Plotly || !gd || !FRAMES.length) return false;
    var f = FRAMES[i];
    var pIdx = traceIndex(gd, P_TRACE_NAME, P_IDX);
    Plotly.restyle(gd, {{x: [f.planets.x], y: [f.planets.y], z: [f.planets.z]}}, [pIdx]);
    if (M_IDX >= 0 && f.moons) {{
      var mIdx = traceIndex(gd, M_TRACE_NAME, M_IDX);
      Plotly.restyle(gd, {{x: [f.moons.x], y: [f.moons.y], z: [f.moons.z]}}, [mIdx]);
    }}
    if (f.label) {{
      Plotly.relayout(gd, {{"title.text": f.label, "title.x": 0.5}});
    }}
    return true;
  }}

  function scheduleNext(gd) {{
    if (timer) clearTimeout(timer);
    timer = setTimeout(tick, DUR);
    if (gd) gd._tianwenRestyleTimer = timer;
  }}

  function tick() {{
    var gd = findGd();
    if (!gd) {{
      timer = setTimeout(tick, 150);
      return;
    }}
    if (!showFrame(idx)) {{
      timer = setTimeout(tick, 150);
      return;
    }}
    idx += 1;
    if (idx >= FRAMES.length) {{
      if (!LOOP) return;
      idx = 0;
    }}
    scheduleNext(gd);
  }}

  function start() {{
    var gd = findGd();
    if (!gd) {{
      setTimeout(start, 200);
      return;
    }}
    if (gd._tianwenRestyleTimer) {{
      clearTimeout(gd._tianwenRestyleTimer);
      gd._tianwenRestyleTimer = null;
    }}
    gd._tianwenRestylePlayer = true;
    idx = 0;
    if (timer) clearTimeout(timer);
    showFrame(0);
    scheduleNext(gd);
  }}

  if (document.readyState === "loading") {{
    document.addEventListener('DOMContentLoaded', function() {{ setTimeout(start, 400); }});
  }} else {{
    setTimeout(start, 400);
  }}
}})();"""


def solar_restyle_streamlit_html(
    frames: list[dict[str, Any]],
    planet_trace_idx: int,
    moon_trace_idx: int | None,
    frame_duration_ms: int,
    *,
    loop: bool = True,
    planet_trace_name: str | None = None,
    moon_trace_name: str | None = None,
) -> str:
    """供 st.html(unsafe_allow_javascript=True) 注入的完整脚本块。"""
    js = solar_restyle_loop_js(
        frames,
        planet_trace_idx,
        moon_trace_idx,
        frame_duration_ms,
        loop=loop,
        planet_trace_name=planet_trace_name,
        moon_trace_name=moon_trace_name,
    )
    return f"<script>\n{js}\n</script>"


def figure_to_solar_player_html(
    fig: Any,
    *,
    start: datetime | None,
    span_days: float = 365.25,
    n_frames: int = 48,
    frame_duration_ms: int = 120,
    loop: bool = True,
    solar_scope: str = "major",
    complete_orbits: bool = False,
    plotly_config: dict[str, Any] | None = None,
) -> str:
    """将静态太阳系 fig 转为可循环播放的 HTML 片段（restyle 驱动）。"""
    import plotly.io as pio

    frames, p_idx, m_idx = collect_solar_restyle_frames(
        fig,
        start,
        span_days=span_days,
        n_frames=n_frames,
        solar_scope=solar_scope,
        complete_orbits=complete_orbits,
    )
    post = None
    if frames and p_idx is not None:
        from .galaxy_interactive import SOLAR_SYSTEM_TRACE_NAME

        post = solar_restyle_loop_js(
            frames,
            p_idx,
            m_idx,
            frame_duration_ms,
            loop=loop,
            planet_trace_name=SOLAR_SYSTEM_TRACE_NAME,
            moon_trace_name="太阳系·卫星",
        )
    cfg = plotly_config or {"scrollZoom": True, "displayModeBar": True}
    return pio.to_html(
        fig,
        include_plotlyjs="cdn",
        full_html=False,
        config=cfg,
        post_script=post,
    )
