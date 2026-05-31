"""邻近恒星邻域（默认 80 ly）：Gaia 日心三维坐标与 Plotly 场景。"""

from __future__ import annotations

import json
import math
from typing import Any

from .catalog_paths import NEARBY_STARS_GAIA, NEARBY_STARS_SAMPLE
from .cosmic import position_ly
from .nearby_stars_data import (
    catalog_note,
    enrich_nearby_star_record,
    gaia_display_name,
    load_gaia_nearby_records,
)
STARS_100_BEACON_ID = "lod_nearby_100ly"
SUN_TRACE_NAME = "太阳"
DEFAULT_MAX_LY = 80.0
DEFAULT_FETCH_LIMIT = 5200


def _selection_point_as_dict(point: Any) -> dict[str, Any]:
    if isinstance(point, dict):
        pt = dict(point)
    else:
        pt = {}
        for key in (
            "x", "y", "z", "customdata", "curve_number",
            "point_number", "point_index", "text",
        ):
            if hasattr(point, key):
                pt[key] = getattr(point, key)
    if "curve_number" not in pt and "curveNumber" in pt:
        pt["curve_number"] = pt["curveNumber"]
    if "point_number" not in pt and "pointNumber" in pt:
        pt["point_number"] = pt["pointNumber"]
    if "point_index" not in pt and "pointIndex" in pt:
        pt["point_index"] = pt["pointIndex"]
    return pt


def resolve_stars100_click(fig: Any, point: Any) -> str | None:
    """将 Plotly 选中点解析为恒星 _uid 或太阳信标 id。"""
    pt = _selection_point_as_dict(point)
    cd = pt.get("customdata")
    if isinstance(cd, (list, tuple)) and cd:
        cd = cd[0]
    if cd is not None and str(cd).strip():
        return str(cd)

    curve = pt.get("curve_number")
    pnum = pt.get("point_number", pt.get("point_index", 0))
    try:
        pnum = int(pnum)
    except (TypeError, ValueError):
        pnum = 0
    if curve is not None:
        try:
            curve = int(curve)
        except (TypeError, ValueError):
            curve = None
    if curve is not None and curve < len(fig.data):
        trace = fig.data[curve]
        name = getattr(trace, "name", None) or ""
        if name == SUN_TRACE_NAME:
            return STARS_100_BEACON_ID
        if name.startswith("恒星"):
            tcd = getattr(trace, "customdata", None)
            if tcd is not None and pnum < len(tcd):
                return str(tcd[pnum])
    return None


def _read_gaia_bundle_meta() -> dict[str, Any]:
    import json

    if not NEARBY_STARS_GAIA.is_file():
        return {}
    try:
        data = json.loads(NEARBY_STARS_GAIA.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def cache_covers_max_ly(max_ly: float = DEFAULT_MAX_LY) -> bool:
    """缓存是否为该距离球壳（非旧版 ~20 pc 子集）。"""
    meta = _read_gaia_bundle_meta()
    if not meta.get("records"):
        return False
    try:
        declared = float(meta.get("max_distance_ly", 0))
    except (TypeError, ValueError):
        declared = 0.0
    if declared < max_ly * 0.95 or declared > max_ly * 1.05:
        return False
    farthest = 0.0
    for r in meta.get("records", []):
        d = r.get("distance_ly")
        if d is None and r.get("parallax"):
            try:
                d = 1000.0 / float(r["parallax"]) * 3.26156
            except (TypeError, ValueError):
                continue
        if d is not None:
            farthest = max(farthest, float(d))
    return farthest >= max_ly * 0.92


def ensure_gaia_cache_100ly(
    *,
    max_ly: float = DEFAULT_MAX_LY,
    limit: int = DEFAULT_FETCH_LIMIT,
) -> int:
    """若当前缓存未覆盖 max_ly 壳层，则从 Gaia 拉取并覆盖 nearby_stars_gaia.json。"""
    if cache_covers_max_ly(max_ly):
        meta = _read_gaia_bundle_meta()
        return len(meta.get("records", []))

    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from scripts.fetch_catalog_data import fetch_gaia_within_ly

    return fetch_gaia_within_ly(max_ly=max_ly, limit=limit)


def load_records_within_ly(*, max_ly: float) -> list[dict[str, Any]]:
    from .nearest_star_systems import catalog_system_id_for_star

    if not cache_covers_max_ly(max_ly):
        return []
    rows = load_gaia_nearby_records(allow_sample=False)
    out: list[dict[str, Any]] = []
    for r in rows:
        dist = r.get("distance_ly")
        if dist is None:
            plx = r.get("parallax")
            if not plx:
                continue
            try:
                dist = 1000.0 / float(plx) * 3.26156
            except (TypeError, ValueError):
                continue
        else:
            dist = float(dist)
        if dist <= 0 or dist > max_ly:
            continue
        try:
            ra = float(r["ra"])
            dec = float(r["dec"])
        except (KeyError, TypeError, ValueError):
            continue
        rec = enrich_nearby_star_record(dict(r))
        rec["distance_ly"] = dist
        rec["ra"] = ra
        rec["dec"] = dec
        sid = rec.get("source_id")
        rec["_uid"] = f"near_{sid}" if sid is not None else f"near_{len(out)}"
        cat_sid = catalog_system_id_for_star(rec)
        if cat_sid:
            rec["catalog_system_id"] = cat_sid
            rec["_nav_uid"] = f"sys_{cat_sid}"
        else:
            rec["_nav_uid"] = rec["_uid"]
        out.append(rec)
    out.sort(key=lambda x: float(x["distance_ly"]))
    return out


def catalog_cache_mtime() -> float:
    path = NEARBY_STARS_GAIA if NEARBY_STARS_GAIA.is_file() else NEARBY_STARS_SAMPLE
    if not path.is_file():
        return 0.0
    return path.stat().st_mtime


def coverage_hint(records: list[dict[str, Any]], *, max_ly: float) -> str | None:
    if not cache_covers_max_ly(max_ly):
        return f"正在准备 ≤{max_ly:.0f} ly 星表…"
    if not records:
        return f"无恒星记录（≤{max_ly:.0f} ly）。"
    return None


def _marker_size(gmag: object) -> float:
    try:
        g = float(gmag)
    except (TypeError, ValueError):
        return 4.0
    return max(2.0, min(14.0, 12.0 - g * 0.8))


def build_nearby_stars_figure(records: list[dict[str, Any]], *, max_ly: float) -> Any:
    import plotly.graph_objects as go

    xs, ys, zs, names, dists, sizes, hover, uids = [], [], [], [], [], [], [], []
    for r in records:
        d_ly = float(r["distance_ly"])
        x, y, z = position_ly(float(r["ra"]), float(r["dec"]), d_ly)
        xs.append(x)
        ys.append(y)
        zs.append(z)
        label = str(r.get("system_label") or r.get("name_zh") or gaia_display_name(r))
        names.append(label)
        dists.append(d_ly)
        gmag = r.get("phot_g_mean_mag", "—")
        sizes.append(_marker_size(gmag))
        pl_n = int(r.get("planet_count") or 0)
        pl_line = ""
        if pl_n > 0:
            pl_names = r.get("planet_names") or []
            pl_line = f"<br>系外行星 {pl_n} 颗"
            if pl_names:
                pl_line += "：" + "、".join(pl_names[:4])
                if len(pl_names) > 4:
                    pl_line += "…"
        cat_sid = r.get("catalog_system_id")
        if cat_sid:
            pl_line += "<br>单击进入恒星系统内部结构"
        hover.append(
            f"<b>{label}</b><br>"
            f"距离 {d_ly:.2f} ly<br>"
            f"G={gmag} · RA {float(r['ra']):.2f}° Dec {float(r['dec']):.2f}°"
            f"{pl_line}"
        )
        uids.append(str(r.get("_nav_uid", r.get("_uid", ""))))

    text_labels = [n if records[i].get("_named") else "" for i, n in enumerate(names)]
    fig = go.Figure()
    fig.add_trace(
        go.Scatter3d(
            x=xs,
            y=ys,
            z=zs,
            mode="markers+text" if any(text_labels) else "markers",
            name=f"恒星 ({len(records)})",
            text=text_labels if any(text_labels) else names,
            textposition="top center",
            textfont=dict(size=9, color="#CCCCEE"),
            customdata=uids,
            hovertext=hover,
            hoverinfo="text",
            marker=dict(
                size=sizes,
                color=dists,
                colorscale="Viridis",
                reversescale=True,
                colorbar=dict(title="距离 (ly)"),
                opacity=0.92,
                line=dict(width=0.3, color="#222"),
            ),
        )
    )
    fig.add_trace(
        go.Scatter3d(
            x=[0],
            y=[0],
            z=[0],
            mode="markers+text",
            name=SUN_TRACE_NAME,
            text=["太阳"],
            textposition="top center",
            customdata=[STARS_100_BEACON_ID],
            marker=dict(size=22, color="#FDB813", symbol="diamond"),
            hovertext=["太阳 · 点击进入太阳系三维图"],
            hoverinfo="text",
        )
    )

    theta = [math.radians(i * 360 / 48) for i in range(49)]
    phi = [math.radians(-60 + 120 * j / 12) for j in range(13)]
    shell_x, shell_y, shell_z = [], [], []
    for p in phi:
        for t in theta:
            shell_x.append(max_ly * math.cos(p) * math.cos(t))
            shell_y.append(max_ly * math.cos(p) * math.sin(t))
            shell_z.append(max_ly * math.sin(p))
    fig.add_trace(
        go.Scatter3d(
            x=shell_x,
            y=shell_y,
            z=shell_z,
            mode="lines",
            name=f"{max_ly:.0f} ly 球面示意",
            line=dict(color="rgba(120,140,200,0.25)", width=1),
            hoverinfo="skip",
        )
    )

    lim = max_ly * 1.05
    fig.update_layout(
        clickmode="event",
        title=dict(
            text=f"距太阳 ≤{max_ly:.0f} ly · Gaia 恒星（日心直角，ly）",
            x=0.5,
        ),
        template="plotly_dark",
        paper_bgcolor="#050510",
        scene=dict(
            bgcolor="#050510",
            xaxis=dict(title="X (ly)", range=[-lim, lim]),
            yaxis=dict(title="Y (ly)", range=[-lim, lim]),
            zaxis=dict(title="Z (ly)", range=[-lim, lim]),
            aspectmode="cube",
        ),
        margin=dict(l=0, r=0, t=50, b=0),
        uirevision=f"stars100_{max_ly:.1f}",
    )
    return fig


def stars100_click_streamlit_html(
    *,
    sun_beacon_id: str = STARS_100_BEACON_ID,
    sun_trace_name: str = SUN_TRACE_NAME,
) -> str:
    """在 Streamlit 主页面绑定 plotly_click，点击太阳通过 URL 进入太阳系。"""
    bid = json.dumps(sun_beacon_id)
    sun_name = json.dumps(sun_trace_name)
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"></head><body>
<script>
(function() {{
  var SUN_ID = {bid};
  var SUN_NAME = {sun_name};
  function navLoc() {{
    try {{
      if (window.parent && window.parent.location) return window.parent.location;
    }} catch (e) {{}}
    return window.location;
  }}
  function pickStarsPlot(doc) {{
    if (!doc) return null;
    var plots = doc.querySelectorAll(".js-plotly-plot");
    for (var i = plots.length - 1; i >= 0; i--) {{
      var p = plots[i];
      var rev = (p.layout && p.layout.uirevision) || "";
      if (String(rev).indexOf("stars100_") === 0) return p;
      var t = (p.layout && p.layout.title && p.layout.title.text) || "";
      if (t.indexOf("ly") >= 0 && t.indexOf("Gaia") >= 0) return p;
    }}
    return null;
  }}
  function bind() {{
    var doc = null;
    try {{
      doc = (window.parent && window.parent.document) ? window.parent.document : document;
    }} catch (e) {{
      doc = document;
    }}
    var plot = pickStarsPlot(doc);
    if (!plot || plot.__stars100ClickBound) return !!plot;
    plot.__stars100ClickBound = true;
    plot.on("plotly_click", function(ev) {{
      var pt = ev.points && ev.points[0];
      if (!pt) return;
      var uid = pt.customdata;
      if (Array.isArray(uid)) uid = uid[0];
      var tname = (pt.data && pt.data.name) || "";
      var loc = navLoc();
      var p = new URLSearchParams(loc.search);
      if (tname === SUN_NAME || uid === SUN_ID) {{
        p.set("v", "solar");
        p.set("f", "sol_sun");
        p.delete("sysid");
      }} else if (uid && String(uid).indexOf("sys_") !== 0) {{
        p.set("v", "stars100");
        p.set("f", String(uid));
        p.delete("sysid");
      }} else {{
        return;
      }}
      loc.search = p.toString();
      loc.reload();
    }});
    return true;
  }}
  var tries = 0;
  var timer = setInterval(function() {{
    if (bind() || ++tries > 40) clearInterval(timer);
  }}, 250);
}})();
</script></body></html>"""


def record_by_uid(records: list[dict[str, Any]], uid: str) -> dict[str, Any] | None:
    for r in records:
        if str(r.get("_uid", "")) == uid or str(r.get("_nav_uid", "")) == uid:
            return r
    if uid.startswith("sys_"):
        sid = uid[4:]
        for r in records:
            if str(r.get("catalog_system_id", "")) == sid:
                return r
    return None


def star_detail_dict(rec: dict[str, Any]) -> dict[str, str]:
    d_ly = float(rec["distance_ly"])
    gmag = rec.get("phot_g_mean_mag", "—")
    plx = rec.get("parallax", "—")
    out = {
        "恒星系统": str(rec.get("system_label") or rec.get("name_zh") or gaia_display_name(rec)),
        "恒星": str(rec.get("name_zh", "—")),
        "距离": f"{d_ly:.3f} ly（{d_ly / 3.26156:.3f} pc）",
        "赤经赤纬": f"RA {float(rec['ra']):.4f}° · Dec {float(rec['dec']):.4f}°",
        "G 星等": str(gmag),
        "视差": f"{plx} mas" if plx != "—" else "—",
        "Gaia source_id": str(rec.get("source_id", "—")),
    }
    pl_n = int(rec.get("planet_count") or 0)
    if pl_n > 0:
        out["系外行星"] = f"{pl_n} 颗已收录"
        pl_names = rec.get("planet_names") or []
        if pl_names:
            out["行星举例"] = "、".join(pl_names[:6])
    return out
