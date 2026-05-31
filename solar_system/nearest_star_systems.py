"""距太阳系最近的恒星系统（Gaia 聚类 + 系外行星宿主 + 俗名）。"""

from __future__ import annotations

import json
import re
from typing import Any

from .cosmic import NEARBY_STARS, position_ly
from .nearby_stars_100ly import (
    STARS_100_BEACON_ID,
    SUN_TRACE_NAME,
    _selection_point_as_dict,
    cache_covers_max_ly,
    load_records_within_ly,
)
from .nearby_stars_data import enrich_nearby_star_record, gaia_display_name
from .nearest_systems_seed import merge_top40_systems
from .star_system_interior import get_interior, resolve_interior

DEFAULT_MAX_LY = 25.0
DEFAULT_LIMIT = 40

# 多星系统 / 宿主别名 → 统一系统 id
_CANONICAL: tuple[dict[str, Any], ...] = (
    {
        "id": "proxima_cen",
        "label_zh": "比邻星",
        "aliases": ("比邻星", "Proxima Cen", "Proxima", "alf Cen C", "α Cen C"),
    },
    {
        "id": "alf_cen",
        "label_zh": "半人马座 α",
        "aliases": ("半人马", "南门二", "alf Cen", "α Cen"),
    },
    {
        "id": "sirius",
        "label_zh": "天狼星",
        "aliases": ("天狼", "Sirius", "alf CMa", "α CMa"),
    },
    {
        "id": "eps_eri",
        "label_zh": "波江座 ε",
        "aliases": ("波江座 ε", "eps Eri", "ε Eri"),
    },
    {
        "id": "tau_cet",
        "label_zh": "鲸鱼座 τ",
        "aliases": ("鲸鱼座 τ", "tau Cet"),
    },
    {
        "id": "gj_581",
        "label_zh": "格利泽 581",
        "aliases": ("格利泽 581", "GJ 581"),
    },
    {
        "id": "procyon",
        "label_zh": "南河三",
        "aliases": ("南河三", "Procyon", "alf CMi"),
    },
    {
        "id": "61_cyg",
        "label_zh": "天鹅座 61",
        "aliases": ("天鹅座 61", "61 Cyg"),
    },
    {"id": "barnard_star", "label_zh": "巴纳德星", "aliases": ("巴纳德", "Barnard", "GJ 699")},
    {"id": "luhman_16", "label_zh": "卢曼 16", "aliases": ("卢曼 16", "Luhman 16")},
    {"id": "wolf_359", "label_zh": "沃尔夫 359", "aliases": ("沃尔夫 359", "Wolf 359", "GJ 406")},
    {"id": "lalande_21185", "label_zh": "拉兰德 21185", "aliases": ("拉兰德 21185", "GJ 411", "Lalande 21185")},
    {"id": "luyten_726", "label_zh": "鲁坦 726-8", "aliases": ("鲁坦 726", "鲸鱼座 UV", "鲸鱼座 BL", "GJ 65", "UV Cet")},
    {"id": "ross_154", "label_zh": "罗斯 154", "aliases": ("罗斯 154", "GJ 729")},
    {"id": "ross_248", "label_zh": "罗斯 248", "aliases": ("罗斯 248", "GJ 205")},
    {"id": "lacaille_9352", "label_zh": "拉卡伊 9352", "aliases": ("拉卡伊 9352", "GJ 887", "Lacaille 9352")},
    {"id": "ross_128", "label_zh": "罗斯 128", "aliases": ("罗斯 128", "Ross 128")},
    {"id": "ez_aqr", "label_zh": "宝瓶座 EZ", "aliases": ("宝瓶座 EZ", "EZ Aqr", "GJ 866")},
    {"id": "struve_2398", "label_zh": "斯特鲁维 2398", "aliases": ("斯特鲁维 2398", "GJ 227")},
    {"id": "groombridge_34", "label_zh": "格罗姆布里奇 34", "aliases": ("格罗姆布里奇 34", "GJ 15")},
    {"id": "eps_ind", "label_zh": "印第安座 ε", "aliases": ("印第安座 ε", "eps Ind", "ε Ind")},
    {"id": "dx_cnc", "label_zh": "巨蟹座 DX", "aliases": ("巨蟹座 DX", "DX Cnc", "GJ 1111")},
    {"id": "luyten_star", "label_zh": "鲁坦星", "aliases": ("鲁坦星", "Luyten", "GJ 273")},
    {"id": "teegarden", "label_zh": "蒂加登星", "aliases": ("蒂加登", "Teegarden")},
    {"id": "kapteyn", "label_zh": "卡普坦星", "aliases": ("卡普坦", "Kapteyn")},
    {"id": "lacaille_8760", "label_zh": "拉卡伊 8760", "aliases": ("拉卡伊 8760", "GJ 754")},
    {"id": "kruger_60", "label_zh": "克吕格 60", "aliases": ("克吕格 60", "GJ 206", "Kruger 60")},
    {"id": "gj_876", "label_zh": "格利泽 876", "aliases": ("格利泽 876", "GJ 876")},
    {"id": "gj_832", "label_zh": "格利泽 832", "aliases": ("格利泽 832", "GJ 832")},
    {"id": "gj_649", "label_zh": "格利泽 649", "aliases": ("格利泽 649", "GJ 649")},
    {"id": "gj_687", "label_zh": "格利泽 687", "aliases": ("格利泽 687", "GJ 687")},
    {"id": "gj_674", "label_zh": "格利泽 674", "aliases": ("格利泽 674", "GJ 674")},
    {"id": "yz_cet", "label_zh": "鲸鱼座 YZ", "aliases": ("鲸鱼座 YZ", "YZ Cet", "GJ 54")},
    {"id": "wolf_1061", "label_zh": "沃尔夫 1061", "aliases": ("沃尔夫 1061", "Wolf 1061")},
    {"id": "ad_leo", "label_zh": "狮子座 AD", "aliases": ("狮子座 AD", "AD Leo", "GJ 388")},
    {"id": "gj_436", "label_zh": "格利泽 436", "aliases": ("格利泽 436", "GJ 436")},
    {"id": "hd_219134", "label_zh": "HD 219134", "aliases": ("HD 219134",)},
    {"id": "gliese_412", "label_zh": "格利泽 412", "aliases": ("格利泽 412", "GJ 412")},
    {"id": "gj_1002", "label_zh": "格利泽 1002", "aliases": ("格利泽 1002", "GJ 1002")},
    {"id": "lalande_466", "label_zh": "拉兰德 466", "aliases": ("拉兰德 466",)},
)


def _slug(text: str) -> str:
    s = re.sub(r"\s+", "_", text.strip())
    s = re.sub(r"[^\w\u4e00-\u9fff-]+", "", s, flags=re.UNICODE)
    return s[:48] or "unknown"


def _canonical_id(rec: dict[str, Any]) -> str:
    host = str(rec.get("_host_key") or "")
    name = str(rec.get("name_zh") or "")
    label = str(rec.get("system_label") or "")
    blob = f"{host} {name} {label}"
    for ent in _CANONICAL:
        if any(a in blob for a in ent["aliases"]):
            return str(ent["id"])
    base = label.replace(" 恒星系统", "").strip() or name
    return f"sys_{_slug(base)}"


def _canonical_label(system_id: str, members: list[dict[str, Any]]) -> str:
    for ent in _CANONICAL:
        if ent["id"] == system_id:
            return str(ent["label_zh"])
    labels = [str(m.get("system_label") or m.get("name_zh") or "") for m in members]
    for lb in labels:
        if lb and not lb.startswith("恒星 G=") and not lb.startswith("Gaia"):
            return lb.replace(" 恒星系统", "").strip()
    return labels[0] if labels else system_id


def _brightest_member(members: list[dict[str, Any]]) -> dict[str, Any]:
    def _g(m: dict[str, Any]) -> float:
        try:
            return float(m.get("phot_g_mean_mag", 99))
        except (TypeError, ValueError):
            return 99.0

    return min(members, key=_g)


def cluster_star_systems(stars: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """将单星记录合并为恒星系统条目。"""
    buckets: dict[str, list[dict[str, Any]]] = {}
    for rec in stars:
        key = _canonical_id(rec)
        buckets.setdefault(key, []).append(rec)

    systems: list[dict[str, Any]] = []
    for sid, members in buckets.items():
        members.sort(key=lambda m: float(m["distance_ly"]))
        rep = _brightest_member(members)
        dist = min(float(m["distance_ly"]) for m in members)
        pl_n = max(int(m.get("planet_count") or 0) for m in members)
        pl_names: list[str] = []
        for m in members:
            for pn in m.get("planet_names") or []:
                if pn not in pl_names:
                    pl_names.append(str(pn))
        star_names = []
        for m in members:
            n = str(m.get("name_zh") or "")
            if n and n not in star_names:
                star_names.append(n)
        label = _canonical_label(sid, members)
        named = any(m.get("_named") for m in members)
        has_catalog_interior = get_interior(sid) is not None
        systems.append({
            "system_id": sid,
            "system_label": label if not label.endswith("恒星系统") else label,
            "has_interior": has_catalog_interior or len(members) > 1,
            "distance_ly": dist,
            "ra": float(rep["ra"]),
            "dec": float(rep["dec"]),
            "phot_g_mean_mag": rep.get("phot_g_mean_mag"),
            "member_count": len(members),
            "star_names": star_names,
            "planet_count": pl_n,
            "planet_names": pl_names[:8],
            "members": members,
            "_named": named,
            "_uid": f"sys_{sid}",
        })
    systems.sort(key=lambda s: float(s["distance_ly"]))
    return systems


def catalog_system_id_for_star(rec: dict[str, Any]) -> str | None:
    """单颗 Gaia 恒星 → 具文献内部图的 system_id（若有）。"""
    sid = _canonical_id(rec)
    if get_interior(sid) is not None:
        return sid
    return None


def find_star_system(
    system_id: str,
    *,
    max_ly: float = DEFAULT_MAX_LY,
) -> dict[str, Any] | None:
    for s in load_nearest_star_systems(
        max_ly=max_ly, limit=80, named_only=False,
    ):
        if str(s.get("system_id", "")) == system_id:
            return s
    from .nearby_systems_seed import seed_system_entries

    return next(
        (s for s in seed_system_entries() if str(s.get("system_id", "")) == system_id),
        None,
    )


def star_record_catalog_system_id(rec: dict[str, Any]) -> str | None:
    """80 ly 单星记录 → 文献内部图 system_id。"""
    sid = rec.get("catalog_system_id")
    if sid and get_interior(str(sid)) is not None:
        return str(sid)
    return catalog_system_id_for_star(rec)


def load_nearest_star_systems(
    *,
    max_ly: float = DEFAULT_MAX_LY,
    limit: int = DEFAULT_LIMIT,
    named_only: bool = True,
) -> list[dict[str, Any]]:
    """最近恒星系统列表（默认仅含具中文名/行星/多星的系统）。"""
    stars = load_records_within_ly(max_ly=max_ly)
    if not stars and not cache_covers_max_ly(max_ly):
        # 无 Gaia 时用静态邻近星表
        stars = []
        for s in NEARBY_STARS:
            if s.distance_ly > max_ly:
                continue
            stars.append(
                enrich_nearby_star_record({
                    "ra": s.ra_deg,
                    "dec": s.dec_deg,
                    "distance_ly": s.distance_ly,
                    "parallax": 1000.0 / (s.distance_ly / 3.26156),
                    "phot_g_mean_mag": None,
                }),
            )
        for i, rec in enumerate(stars):
            rec["_uid"] = f"near_static_{i}"

    systems = cluster_star_systems(stars)
    systems = merge_top40_systems(systems, max_ly=max_ly)
    if named_only:
        preferred = [
            s for s in systems
            if s.get("_named")
            or int(s.get("planet_count") or 0) > 0
            or int(s.get("member_count") or 0) > 1
            or s.get("has_interior")
        ]
        if len(preferred) >= limit:
            systems = preferred
    return systems[: max(1, int(limit))]


def build_nearest_systems_figure(
    systems: list[dict[str, Any]],
    *,
    max_ly: float,
) -> Any:
    import plotly.graph_objects as go

    xs, ys, zs, labels, dists, sizes, hover, uids = [], [], [], [], [], [], [], []
    for s in systems:
        d_ly = float(s["distance_ly"])
        x, y, z = position_ly(float(s["ra"]), float(s["dec"]), d_ly)
        xs.append(x)
        ys.append(y)
        zs.append(z)
        label = str(s["system_label"])
        labels.append(label)
        dists.append(d_ly)
        gmag = s.get("phot_g_mean_mag", "—")
        try:
            g = float(gmag)
            sizes.append(max(6.0, min(18.0, 14.0 - g * 0.6)))
        except (TypeError, ValueError):
            sizes.append(10.0)
        mc = int(s.get("member_count") or 1)
        pl_n = int(s.get("planet_count") or 0)
        stars_line = ""
        if mc > 1:
            stars_line = "<br>成员：" + "、".join(s.get("star_names") or [])[:5]
        pl_line = ""
        if pl_n > 0:
            pl_names = s.get("planet_names") or []
            pl_line = f"<br>系外行星 {pl_n} 颗"
            if pl_names:
                pl_line += "：" + "、".join(pl_names[:4])
        hover.append(
            f"<b>{label}</b> 恒星系统<br>"
            f"距离 {d_ly:.2f} ly · {mc} 颗恒星"
            f"{stars_line}{pl_line}<br>"
            f"G={gmag} · RA {float(s['ra']):.2f}° Dec {float(s['dec']):.2f}°"
        )
        uids.append(str(s["_uid"]))

    fig = go.Figure()
    fig.add_trace(
        go.Scatter3d(
            x=xs,
            y=ys,
            z=zs,
            mode="markers+text",
            name=f"恒星系统 ({len(systems)})",
            text=labels,
            textposition="top center",
            textfont=dict(size=10, color="#E8E8FF"),
            customdata=uids,
            hovertext=hover,
            hoverinfo="text",
            marker=dict(
                size=sizes,
                color=dists,
                colorscale="Plasma",
                reversescale=True,
                colorbar=dict(title="距离 (ly)"),
                opacity=0.95,
                symbol="diamond",
                line=dict(width=0.4, color="#333"),
            ),
        )
    )
    # 多星系统：成员连线示意
    for s in systems:
        if int(s.get("member_count") or 0) < 2:
            continue
        mx, my, mz = [], [], []
        for m in s.get("members") or []:
            d = float(m["distance_ly"])
            px, py, pz = position_ly(float(m["ra"]), float(m["dec"]), d)
            mx.append(px)
            my.append(py)
            mz.append(pz)
        if len(mx) >= 2:
            fig.add_trace(
                go.Scatter3d(
                    x=mx,
                    y=my,
                    z=mz,
                    mode="lines",
                    name=str(s["system_label"]),
                    line=dict(color="rgba(180,200,255,0.35)", width=2),
                    hoverinfo="skip",
                    showlegend=False,
                    customdata=[None] * len(mx),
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
            hovertext=["太阳 · 太阳系"],
            hoverinfo="text",
        )
    )

    lim = max(max_ly * 1.08, 12.0)
    fig.update_layout(
        clickmode="event",
        title=dict(
            text=f"距太阳最近恒星系统（≤{max_ly:.0f} ly）",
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
        uirevision=f"starsys_{max_ly:.1f}",
    )
    return fig


def system_by_uid(systems: list[dict[str, Any]], uid: str) -> dict[str, Any] | None:
    for s in systems:
        if str(s.get("_uid", "")) == uid:
            return s
    return None


def system_detail_dict(rec: dict[str, Any]) -> dict[str, str]:
    d_ly = float(rec["distance_ly"])
    out = {
        "恒星系统": str(rec["system_label"]),
        "距离": f"{d_ly:.3f} ly（{d_ly / 3.26156:.3f} pc）",
        "恒星成员": f"{int(rec.get('member_count') or 1)} 颗",
        "赤经赤纬": f"RA {float(rec['ra']):.4f}° · Dec {float(rec['dec']):.4f}°",
        "G 星等": str(rec.get("phot_g_mean_mag", "—")),
    }
    stars = rec.get("star_names") or []
    if stars:
        out["成员举例"] = "、".join(stars[:8])
    pl_n = int(rec.get("planet_count") or 0)
    if pl_n > 0:
        out["系外行星"] = f"{pl_n} 颗已收录"
        pl_names = rec.get("planet_names") or []
        if pl_names:
            out["行星举例"] = "、".join(pl_names[:6])
    return out


def resolve_systems_click(fig: Any, point: Any) -> str | None:
    """解析点击 → 系统 _uid 或太阳信标。"""
    pt = _selection_point_as_dict(point)
    cd = pt.get("customdata")
    if isinstance(cd, (list, tuple)) and cd:
        cd = cd[0]
    if cd is not None and str(cd).strip():
        return str(cd)
    curve = pt.get("curve_number")
    pnum = pt.get("point_number", pt.get("point_index", 0))
    try:
        curve, pnum = int(curve), int(pnum)
    except (TypeError, ValueError):
        return None
    if curve is not None and curve < len(fig.data):
        trace = fig.data[curve]
        if getattr(trace, "name", "") == SUN_TRACE_NAME:
            return STARS_100_BEACON_ID
        tcd = getattr(trace, "customdata", None)
        if tcd is not None and pnum < len(tcd):
            return str(tcd[pnum])
    return None


def starsys_click_streamlit_html(
    *,
    sun_beacon_id: str = STARS_100_BEACON_ID,
    sun_trace_name: str = SUN_TRACE_NAME,
) -> str:
    """在 Streamlit 主页面绑定 plotly_click：太阳→太阳系，系统→内部结构（经 URL 刷新）。"""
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
  function pickStarsysPlot(doc) {{
    if (!doc) return null;
    var plots = doc.querySelectorAll(".js-plotly-plot");
    for (var i = plots.length - 1; i >= 0; i--) {{
      var p = plots[i];
      var rev = (p.layout && p.layout.uirevision) || "";
      if (String(rev).indexOf("starsys_") === 0) return p;
      var t = (p.layout && p.layout.title && p.layout.title.text) || "";
      if (t.indexOf("最近恒星系统") >= 0) return p;
    }}
    return null;
  }}
  function resolveUid(pt, plot) {{
    var uid = pt.customdata;
    if (Array.isArray(uid)) uid = uid[0];
    if (!uid && plot && plot.data && pt.curveNumber != null) {{
      var tr = plot.data[pt.curveNumber];
      var cd = tr && tr.customdata;
      var n = pt.pointNumber != null ? pt.pointNumber : pt.pointIndex;
      if (cd && n != null && n < cd.length) uid = cd[n];
      if (Array.isArray(uid)) uid = uid[0];
    }}
    return uid ? String(uid) : "";
  }}
  function bind() {{
    var doc = null;
    try {{
      doc = (window.parent && window.parent.document) ? window.parent.document : document;
    }} catch (e) {{
      doc = document;
    }}
    var plot = pickStarsysPlot(doc);
    if (!plot || plot.__starsysClickBound) return !!plot;
    plot.__starsysClickBound = true;
    plot.on("plotly_click", function(ev) {{
      var pt = ev.points && ev.points[0];
      if (!pt) return;
      var uid = resolveUid(pt, plot);
      var tname = (pt.data && pt.data.name) || "";
      if (!uid && tname !== SUN_NAME) return;
      var loc = navLoc();
      var p = new URLSearchParams(loc.search);
      if (tname === SUN_NAME || uid === SUN_ID) {{
        p.set("v", "solar");
        p.set("f", "sol_sun");
        p.delete("sysid");
      }} else if (uid.indexOf("sys_") === 0) {{
        p.set("v", "starsys");
        p.set("f", uid);
        p.set("sysid", uid.replace(/^sys_/, ""));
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
