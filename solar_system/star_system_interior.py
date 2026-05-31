"""邻近恒星系统内部结构（日心 AU 尺度示意）。"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from .cosmic import position_ly

LY_PER_PC = 3.26156
AU_PER_PC = 206_264.806


@dataclass(frozen=True)
class StarComponent:
    id: str
    name_zh: str
    spectral: str
    mass_solar: float
    x_au: float
    y_au: float
    z_au: float
    color: str = "#FFE566"
    size: float = 12.0
    notes: str = ""


@dataclass(frozen=True)
class BinaryOrbit:
    """相对质心的开普勒椭圆（X-Y 平面）。"""
    name: str
    semi_major_au: float
    eccentricity: float
    period_yr: float
    true_anomaly_deg: float = 0.0
    color: str = "rgba(255,200,120,0.45)"


@dataclass(frozen=True)
class WideCompanion:
    """远距伴星（常需缩放显示）。"""
    component: StarComponent
    true_distance_au: float
    display_axis_au: float | None = None  # None → 自动放在视场边缘


@dataclass(frozen=True)
class SystemInterior:
    system_id: str
    label_zh: str
    summary: str
    components: tuple[StarComponent, ...]
    binaries: tuple[BinaryOrbit, ...] = ()
    wide: tuple[WideCompanion, ...] = ()
    planets: tuple[str, ...] = ()
    view_extent_au: float = 45.0


def _orbit_xy(
    a: float,
    e: float,
    nu_deg: float,
) -> tuple[float, float]:
    nu = math.radians(nu_deg)
    r = a * (1 - e * e) / (1 + e * math.cos(nu))
    return r * math.cos(nu), r * math.sin(nu)


def _ellipse_ring(
    a: float,
    e: float,
    *,
    n: int = 72,
) -> tuple[list[float], list[float], list[float]]:
    xs, ys, zs = [], [], []
    for i in range(n + 1):
        nu = 360.0 * i / n
        x, y = _orbit_xy(a, e, nu)
        xs.append(x)
        ys.append(y)
        zs.append(0.0)
    return xs, ys, zs


# 文献示意参数（教育用，非历元精密星历）
_INTERIORS: dict[str, SystemInterior] = {
    "alf_cen": SystemInterior(
        system_id="alf_cen",
        label_zh="半人马座 α",
        summary="三合星：A/B 双星（周期约 80 年，间距 11–36 AU）+ 比邻星（约 1.3 万 AU）。",
        components=(
            StarComponent(
                "cen_a", "南门二 A", "G2V", 1.10,
                *_orbit_xy(17.57, 0.52, 120.0), 0.0, "#FFF8E8", 16.0,
                "较太阳略亮",
            ),
            StarComponent(
                "cen_b", "南门二 B", "K1V", 0.90,
                *_orbit_xy(17.57, 0.52, 300.0), 0.0, "#FFCC66", 14.0,
                "橙矮星",
            ),
        ),
        binaries=(BinaryOrbit("A–B 轨道", 17.57, 0.52, 79.76, 120.0),),
        wide=(
            WideCompanion(
                StarComponent(
                    "proxima", "比邻星", "M5.5V", 0.12,
                    0.0, 0.0, 0.0, "#FF8866", 11.0,
                    "距 AB 质心约 1.3 万 AU（图中缩至视场边缘）",
                ),
                true_distance_au=13_000.0,
            ),
        ),
        planets=("比邻星 b", "比邻星 c", "比邻星 d"),
        view_extent_au=42.0,
    ),
    "proxima_cen": SystemInterior(
        system_id="proxima_cen",
        label_zh="比邻星",
        summary=(
            "离太阳最近的恒星（M5.5V 红矮星）；"
            "已知行星 d、b、c（半长轴约 0.03–1.5 AU）；"
            "与南门二 A/B 相距约 1.3 万 AU。"
        ),
        components=(
            StarComponent(
                "prox", "比邻星", "M5.5V", 0.12,
                0.0, 0.0, 0.0, "#FF8866", 16.0,
                "距太阳约 4.2 ly",
            ),
            StarComponent(
                "prox_d", "比邻星 d", "候选岩质", 1e-5,
                0.029, 0.0, 0.0, "#88AAFF", 5.0,
                "半长轴约 0.029 AU · 周期约 5 天",
            ),
            StarComponent(
                "prox_b", "比邻星 b", "超级地球", 1e-5,
                0.049, 0.0, 0.0, "#66CC88", 6.0,
                "半长轴约 0.049 AU · 位于宜居带附近",
            ),
            StarComponent(
                "prox_c", "比邻星 c", "超级地球?", 1e-5,
                1.489, 0.0, 0.0, "#AADDFF", 6.0,
                "半长轴约 1.49 AU",
            ),
        ),
        binaries=(
            BinaryOrbit("d 轨道", 0.029, 0.0, 5.1, 0.0, color="rgba(100,150,255,0.35)"),
            BinaryOrbit("b 轨道", 0.049, 0.0, 11.2, 0.0, color="rgba(80,200,120,0.35)"),
            BinaryOrbit("c 轨道", 1.489, 0.0, 1928.0, 0.0, color="rgba(150,180,255,0.35)"),
        ),
        wide=(
            WideCompanion(
                StarComponent(
                    "cen_ab", "南门二 A/B", "G2V+K1V", 2.0,
                    0.0, 0.0, 0.0, "#FFF8E8", 10.0,
                    "三合星内距约 1.3 万 AU（图中缩至视场边缘）",
                ),
                true_distance_au=13_000.0,
            ),
        ),
        planets=("比邻星 d", "比邻星 b", "比邻星 c"),
        view_extent_au=1.75,
    ),
    "sirius": SystemInterior(
        system_id="sirius",
        label_zh="天狼星",
        summary="双星：天狼星 A（A1V）+ 天狼星 B（白矮星），轨道周期约 50 年。",
        components=(
            StarComponent(
                "sir_a", "天狼星 A", "A1V", 2.06,
                *_orbit_xy(11.5, 0.59, 45.0), 0.0, "#E8F4FF", 18.0,
            ),
            StarComponent(
                "sir_b", "天狼星 B", "DA2", 1.02,
                *_orbit_xy(11.5, 0.59, 225.0), 0.0, "#B8B8FF", 10.0,
                "白矮星伴星",
            ),
        ),
        binaries=(BinaryOrbit("A–B 轨道", 11.5, 0.59, 50.1, 45.0),),
        view_extent_au=28.0,
    ),
    "eps_eri": SystemInterior(
        system_id="eps_eri",
        label_zh="波江座 ε",
        summary="单星（K2V）为主；已知多颗系外行星（如 ε Eri b）。",
        components=(
            StarComponent("eps", "波江座 ε", "K2V", 0.82, 0.0, 0.0, 0.0, "#FFCC88", 15.0),
        ),
        planets=("ε Eri b",),
        view_extent_au=8.0,
    ),
    "tau_cet": SystemInterior(
        system_id="tau_cet",
        label_zh="鲸鱼座 τ",
        summary="类太阳单星（G8.5V），无已知近距离伴星。",
        components=(
            StarComponent("tau", "鲸鱼座 τ", "G8.5V", 0.78, 0.0, 0.0, 0.0, "#FFF4DD", 14.0),
        ),
        view_extent_au=8.0,
    ),
    "gj_581": SystemInterior(
        system_id="gj_581",
        label_zh="格利泽 581",
        summary="红矮星单星，著名系外行星系统（多颗超级地球）。",
        components=(
            StarComponent("gj581", "格利泽 581", "M3V", 0.31, 0.0, 0.0, 0.0, "#FF8866", 12.0),
        ),
        planets=("GJ 581 b", "GJ 581 c", "GJ 581 d", "GJ 581 e"),
        view_extent_au=6.0,
    ),
    "procyon": SystemInterior(
        system_id="procyon",
        label_zh="南河三",
        summary="双星：南河三 A（F5IV）+ 白矮星伴星，轨道约 41 年。",
        components=(
            StarComponent(
                "proc_a", "南河三 A", "F5IV", 1.50,
                *_orbit_xy(8.9, 0.41, 60.0), 0.0, "#F0F8FF", 16.0,
            ),
            StarComponent(
                "proc_b", "南河三 B", "DQZ", 0.60,
                *_orbit_xy(8.9, 0.41, 240.0), 0.0, "#C8C8FF", 9.0,
            ),
        ),
        binaries=(BinaryOrbit("A–B 轨道", 8.9, 0.41, 40.8, 60.0),),
        view_extent_au=22.0,
    ),
    "61_cyg": SystemInterior(
        system_id="61_cyg",
        label_zh="天鹅座 61",
        summary="双星：两颗 K 型矮星，轨道周期约 722 年，间距约 84 AU。",
        components=(
            StarComponent(
                "61a", "天鹅座 61 A", "K5V", 0.70,
                *_orbit_xy(42.0, 0.48, 90.0), 0.0, "#FFAA66", 13.0,
            ),
            StarComponent(
                "61b", "天鹅座 61 B", "K7V", 0.63,
                *_orbit_xy(42.0, 0.48, 270.0), 0.0, "#FF9966", 12.0,
            ),
        ),
        binaries=(BinaryOrbit("A–B 轨道", 42.0, 0.48, 722.0, 90.0),),
        view_extent_au=55.0,
    ),
}

from .star_system_interior_extra import EXTRA_INTERIORS  # noqa: E402

_INTERIORS.update(EXTRA_INTERIORS)


def has_interior(system_id: str) -> bool:
    return system_id in _INTERIORS or True  # Gaia 推断始终可用


def get_interior(system_id: str) -> SystemInterior | None:
    return _INTERIORS.get(system_id)


def infer_interior_from_gaia(
    system: dict[str, Any],
) -> SystemInterior:
    """用 Gaia 成员角距推算投影间距（AU），生成示意内部图。"""
    sid = str(system.get("system_id", "unknown"))
    label = str(system.get("system_label", sid))
    members = list(system.get("members") or [])
    if len(members) <= 1:
        m = members[0] if members else system
        return SystemInterior(
            system_id=sid,
            label_zh=label,
            summary="单星系统（Gaia 仅一颗成员）。",
            components=(
                StarComponent(
                    "primary", str(m.get("name_zh", label)), "—", 1.0,
                    0.0, 0.0, 0.0, "#FFE566", 14.0,
                ),
            ),
            planets=tuple(system.get("planet_names") or [])[:6],
            view_extent_au=6.0,
        )

    ref = members[0]
    try:
        ra0 = float(ref["ra"])
        dec0 = float(ref["dec"])
        d_pc = float(ref["distance_ly"]) / LY_PER_PC
    except (KeyError, TypeError, ValueError):
        d_pc = 1.0
        ra0, dec0 = 0.0, 0.0

    comps: list[StarComponent] = []
    max_sep = 0.0
    for i, m in enumerate(members):
        try:
            ra, dec = float(m["ra"]), float(m["dec"])
            d_ly = float(m.get("distance_ly", ref.get("distance_ly", 1.0)))
        except (KeyError, TypeError, ValueError):
            continue
        d_pc_m = d_ly / LY_PER_PC
        sep_deg = _angular_sep_deg(ra0, dec0, ra, dec)
        sep_au = d_pc_m * math.radians(sep_deg) * AU_PER_PC
        max_sep = max(max_sep, sep_au)
        # 投影到本地切平面（东、北）
        dra = math.radians(ra - ra0) * math.cos(math.radians(dec0))
        ddec = math.radians(dec - dec0)
        x_au = d_pc_m * dra * AU_PER_PC
        y_au = d_pc_m * ddec * AU_PER_PC
        comps.append(
            StarComponent(
                f"m{i}",
                str(m.get("name_zh", f"成员 {i + 1}")),
                "—",
                1.0,
                x_au, y_au, 0.0,
                "#FFE566" if i == 0 else "#88CCFF",
                12.0,
                f"投影间距约 {sep_au:.1f} AU",
            ),
        )
    extent = max(8.0, min(120.0, max_sep * 1.35))
    return SystemInterior(
        system_id=sid,
        label_zh=label,
        summary=(
            f"Gaia {len(comps)} 颗成员 · 角距换算投影间距（最大约 {max_sep:.0f} AU）。"
            " 非轨道历元，仅示相对位置。"
        ),
        components=tuple(comps),
        planets=tuple(system.get("planet_names") or [])[:6],
        view_extent_au=extent,
    )


def _angular_sep_deg(ra1: float, dec1: float, ra2: float, dec2: float) -> float:
    r1, d1 = math.radians(ra1), math.radians(dec1)
    r2, d2 = math.radians(ra2), math.radians(dec2)
    cos_d = math.sin(d1) * math.sin(d2) + math.cos(d1) * math.cos(d2) * math.cos(r1 - r2)
    return math.degrees(math.acos(max(-1.0, min(1.0, cos_d))))


def resolve_interior(
    system: dict[str, Any],
) -> SystemInterior:
    sid = str(system.get("system_id", ""))
    catalog = get_interior(sid)
    if catalog is not None:
        pl = tuple(system.get("planet_names") or catalog.planets)
        if pl and pl != catalog.planets:
            return SystemInterior(
                system_id=catalog.system_id,
                label_zh=catalog.label_zh,
                summary=catalog.summary,
                components=catalog.components,
                binaries=catalog.binaries,
                wide=catalog.wide,
                planets=pl,
                view_extent_au=catalog.view_extent_au,
            )
        return catalog
    return infer_interior_from_gaia(system)


def build_interior_figure(
    interior: SystemInterior,
    *,
    show_wide: bool = True,
) -> Any:
    import plotly.graph_objects as go

    fig = go.Figure()
    fig.add_trace(
        go.Scatter3d(
            x=[0], y=[0], z=[0],
            mode="markers+text",
            name="系统质心",
            text=["质心"],
            textposition="bottom center",
            textfont=dict(size=9, color="#888"),
            marker=dict(size=6, color="#666", symbol="cross"),
            hovertext=["双星/多星共同质心（示意）"],
            hoverinfo="text",
        )
    )

    for orb in interior.binaries:
        ox, oy, oz = _ellipse_ring(orb.semi_major_au, orb.eccentricity)
        fig.add_trace(
            go.Scatter3d(
                x=ox, y=oy, z=oz,
                mode="lines",
                name=orb.name,
                line=dict(color=orb.color, width=2, dash="dot"),
                hoverinfo="skip",
            ),
        )

    for c in interior.components:
        fig.add_trace(
            go.Scatter3d(
                x=[c.x_au], y=[c.y_au], z=[c.z_au],
                mode="markers+text",
                name=c.name_zh,
                text=[c.name_zh],
                textposition="top center",
                textfont=dict(size=10, color="#EEE"),
                customdata=[c.id],
                marker=dict(size=c.size, color=c.color, symbol="diamond"),
                hovertext=[
                    f"<b>{c.name_zh}</b><br>"
                    f"{c.spectral} · {c.mass_solar:.2f} 倍太阳质量<br>"
                    f"位置 ({c.x_au:.1f}, {c.y_au:.1f}, {c.z_au:.1f}) AU<br>"
                    f"{c.notes}"
                ],
                hoverinfo="text",
            ),
        )

    if show_wide:
        ext = interior.view_extent_au
        for w in interior.wide:
            disp = w.display_axis_au if w.display_axis_au is not None else ext * 0.92
            ang = math.atan2(w.component.y_au or 0.1, w.component.x_au or 1.0)
            if w.component.x_au == 0 and w.component.y_au == 0:
                ang = math.pi / 2
            wx = disp * math.cos(ang)
            wy = disp * math.sin(ang)
            fig.add_trace(
                go.Scatter3d(
                    x=[0, wx], y=[0, wy], z=[0, 0],
                    mode="lines",
                    name="远距伴星连线",
                    line=dict(color="rgba(150,180,255,0.35)", width=1, dash="dash"),
                    hoverinfo="skip",
                    showlegend=False,
                ),
            )
            fig.add_trace(
                go.Scatter3d(
                    x=[wx], y=[wy], z=[0],
                    mode="markers+text",
                    name=w.component.name_zh,
                    text=[w.component.name_zh],
                    textposition="top center",
                    marker=dict(size=w.component.size, color=w.component.color, symbol="diamond"),
                    hovertext=[
                        f"<b>{w.component.name_zh}</b><br>"
                        f"真实距质心约 {w.true_distance_au:,.0f} AU<br>"
                        f"（图中缩至 {disp:.0f} AU 以便同屏显示）"
                    ],
                    hoverinfo="text",
                ),
            )

    lim = interior.view_extent_au * 1.12
    fig.update_layout(
        clickmode="event",
        title=dict(
            text=f"{interior.label_zh} · 系统内部结构（AU，示意）",
            x=0.5,
        ),
        template="plotly_dark",
        paper_bgcolor="#050510",
        scene=dict(
            bgcolor="#050510",
            xaxis=dict(title="X (AU)", range=[-lim, lim]),
            yaxis=dict(title="Y (AU)", range=[-lim, lim]),
            zaxis=dict(title="Z (AU)", range=[-lim * 0.35, lim * 0.35]),
            aspectmode="cube",
        ),
        margin=dict(l=0, r=0, t=50, b=0),
        uirevision=f"interior_{interior.system_id}",
    )
    return fig


def interior_detail_dict(
    interior: SystemInterior,
    *,
    system: dict[str, Any] | None = None,
) -> dict[str, str]:
    out: dict[str, str] = {
        "系统": interior.label_zh,
        "结构说明": interior.summary,
        "恒星成员": str(len(interior.components)),
    }
    if system:
        d_ly = float(system.get("distance_ly", 0))
        out["距太阳"] = f"{d_ly:.3f} ly"
    for i, c in enumerate(interior.components, 1):
        out[f"成员 {i}"] = (
            f"{c.name_zh} · {c.spectral} · {c.mass_solar:.2f} 倍太阳质量 · "
            f"({c.x_au:.1f}, {c.y_au:.1f}, {c.z_au:.1f}) AU"
        )
    for orb in interior.binaries:
        out[orb.name] = (
            f"a={orb.semi_major_au:.1f} AU · e={orb.eccentricity:.2f} · "
            f"周期 {orb.period_yr:.1f} 年"
        )
    for w in interior.wide:
        out[w.component.name_zh] = f"真实距离质心约 {w.true_distance_au:,.0f} AU（图中缩放）"
    if interior.planets:
        out["系外行星"] = "、".join(interior.planets[:8])
    return out


def export_interior_html(
    system: dict[str, Any],
    path: str,
    *,
    show_wide: bool = True,
) -> str:
    interior = resolve_interior(system)
    fig = build_interior_figure(interior, show_wide=show_wide)
    fig.write_html(path, include_plotlyjs="cdn")
    return path
