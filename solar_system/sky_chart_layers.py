"""星空图图层：行星、亮星、深空、NGC、Gaia 邻近星、系外行星宿主等。"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, replace
from datetime import datetime
from typing import TYPE_CHECKING

from .sky_chart import altitude_deg

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from .model import SolarSystemModel


@dataclass(frozen=True)
class ChartMarker:
    layer: str
    ra_deg: float
    dec_deg: float
    altitude_deg: float
    label: str
    color: str
    marker: str = "o"
    size: float = 30.0
    alpha: float = 0.85
    zorder: int = 2
    edgecolors: str | None = None
    linewidths: float = 0.5
    annotate: bool = True
    fontsize: int = 6


LAYER_STYLES: dict[str, dict] = {
    "bright_star": {"marker": "*", "color": "#FFEECC", "size": 55, "zorder": 2},
    "nearby_star": {"marker": ".", "color": "#99BBEE", "size": 35, "zorder": 2},
    "deep_sky": {"marker": "o", "color": "#88AACC", "size": 26, "zorder": 3},
    "messier": {"marker": "o", "color": "#AADDFF", "size": 30, "zorder": 3},
    "ngc": {"marker": "s", "color": "#DD99BB", "size": 22, "zorder": 3},
    "exoplanet": {"marker": "D", "color": "#66FFAA", "size": 32, "zorder": 4},
}


def resolve_layer_flags(
    *,
    show_all_layers: bool = False,
    show_bright_stars: bool = False,
    show_nearby_stars: bool = False,
    show_deep_sky: bool = False,
    show_messier: bool | None = None,
    show_ngc: bool = False,
    show_exoplanets: bool = False,
    show_constellations: bool = False,
    show_milky_way: bool = False,
    show_meteors: bool = False,
    show_moon: bool = False,
    show_events: bool = False,
) -> dict[str, bool]:
    if show_all_layers:
        return {
            "bright_stars": True,
            "nearby_stars": True,
            "deep_sky": True,
            "messier": True,
            "ngc": True,
            "exoplanets": True,
            "constellations": True,
            "milky_way": True,
            "meteors": True,
            "moon": True,
            "events": True,
        }
    if show_messier is None:
        return {
            "bright_stars": show_bright_stars,
            "nearby_stars": show_nearby_stars,
            "deep_sky": show_deep_sky,
            "messier": False,
            "ngc": show_ngc,
            "exoplanets": show_exoplanets,
            "constellations": show_constellations,
            "milky_way": show_milky_way,
            "meteors": show_meteors,
            "moon": show_moon,
            "events": show_events,
        }
    return {
        "bright_stars": show_bright_stars,
        "nearby_stars": show_nearby_stars,
        "deep_sky": show_deep_sky,
        "messier": show_messier,
        "ngc": show_ngc,
        "exoplanets": show_exoplanets,
        "constellations": show_constellations,
        "milky_way": show_milky_way,
        "meteors": show_meteors,
        "moon": show_moon,
        "events": show_events,
    }


def prioritize_labels(
    markers: list[ChartMarker],
    max_per_layer: int,
    min_alt_deg: float,
) -> list[ChartMarker]:
    by_layer: dict[str, list[ChartMarker]] = defaultdict(list)
    for m in markers:
        by_layer[m.layer].append(m)
    out: list[ChartMarker] = []
    for _layer, items in by_layer.items():
        items.sort(key=lambda m: (-m.altitude_deg, m.label))
        for i, m in enumerate(items):
            ann = m.annotate and m.altitude_deg >= min_alt_deg and i < max_per_layer
            out.append(replace(m, annotate=ann))
    return out


def collect_sky_markers(
    model: SolarSystemModel,
    lat_deg: float,
    lon_deg: float,
    *,
    flags: dict[str, bool] | None = None,
    show_all_layers: bool = False,
    show_bright_stars: bool = False,
    show_nearby_stars: bool = False,
    show_deep_sky: bool = False,
    show_messier: bool | None = None,
    show_ngc: bool = False,
    show_exoplanets: bool = False,
    bright_max_mag: float = 2.5,
    nearby_max_g_mag: float = 9.0,
    dso_min_alt_deg: float = 8.0,
    messier_min_alt_deg: float = 8.0,
    ngc_min_alt_deg: float = 12.0,
    exoplanet_max_dist_pc: float = 80.0,
    exoplanet_min_alt_deg: float = 0.0,
    gear: str = "telescope",
    max_labels_per_layer: int = 50,
    above_horizon_only: bool = False,
    min_alt_label_deg: float = 5.0,
) -> list[ChartMarker]:
    if flags is None:
        flags = resolve_layer_flags(
            show_all_layers=show_all_layers,
            show_bright_stars=show_bright_stars,
            show_nearby_stars=show_nearby_stars,
            show_deep_sky=show_deep_sky,
            show_messier=show_messier,
            show_ngc=show_ngc,
            show_exoplanets=show_exoplanets,
        )
    when = model.when
    markers: list[ChartMarker] = []

    def _add(layer: str, ra: float, dec: float, label: str, *, annotate: bool = True) -> None:
        alt = altitude_deg(ra, dec, when, lat_deg, lon_deg)
        if above_horizon_only and alt < 0:
            return
        style = LAYER_STYLES.get(layer, LAYER_STYLES["deep_sky"])
        markers.append(ChartMarker(
            layer=layer,
            ra_deg=ra,
            dec_deg=dec,
            altitude_deg=alt,
            label=label,
            color=style["color"],
            marker=style["marker"],
            size=style["size"],
            zorder=style["zorder"],
            alpha=0.95 if alt >= 0 else 0.35,
            edgecolors=style.get("edgecolors", "#667788"),
            annotate=annotate,
        ))

    if flags.get("bright_stars"):
        from .bright_stars import stars_above_horizon
        for s in stars_above_horizon(when, lat_deg, lon_deg, max_mag=bright_max_mag, min_alt_deg=-5.0):
            _add("bright_star", s["ra_deg"], s["dec_deg"], s["name_zh"])

    if flags.get("nearby_stars"):
        from .nearby_stars_data import gaia_display_name, load_gaia_nearby_records
        for r in load_gaia_nearby_records():
            gmag = r.get("phot_g_mean_mag")
            try:
                if gmag is not None and float(gmag) > nearby_max_g_mag:
                    continue
            except (TypeError, ValueError):
                pass
            try:
                ra, dec = float(r["ra"]), float(r["dec"])
            except (KeyError, TypeError, ValueError):
                continue
            name = gaia_display_name(r)
            _add("nearby_star", ra, dec, name, annotate=not name.startswith("Gaia"))

    if flags.get("deep_sky") or flags.get("messier"):
        from .deep_sky import DEEP_SKY_TARGETS, gear_allows, target_altitude
        for t in DEEP_SKY_TARGETS:
            is_m = t.messier is not None
            if flags.get("messier") and flags.get("deep_sky"):
                pass
            elif flags.get("messier"):
                if not is_m:
                    continue
            elif flags.get("deep_sky"):
                pass
            else:
                continue
            if not gear_allows(gear, t.gear):
                continue
            alt = target_altitude(t, when, lat_deg, lon_deg)
            min_alt = messier_min_alt_deg if is_m else dso_min_alt_deg
            if alt < min_alt:
                continue
            layer = "messier" if is_m else "deep_sky"
            short = f"M{t.messier}" if is_m else t.name_zh[:6]
            _add(layer, t.ra_deg, t.dec_deg, short if is_m else t.name_zh)

    if flags.get("ngc"):
        from .astrophoto import NGC_TARGETS, gear_allows
        for t in NGC_TARGETS:
            if not gear_allows(gear, t.gear):
                continue
            if altitude_deg(t.ra_deg, t.dec_deg, when, lat_deg, lon_deg) < ngc_min_alt_deg:
                continue
            _add("ngc", t.ra_deg, t.dec_deg, f"NGC{t.ngc}")

    if flags.get("exoplanets"):
        from .exoplanets import exoplanets_above_horizon
        for r in exoplanets_above_horizon(
            when, lat_deg, lon_deg,
            max_dist_pc=exoplanet_max_dist_pc,
            min_alt_deg=exoplanet_min_alt_deg,
        ):
            _add("exoplanet", r["ra_deg"], r["dec_deg"], r.get("pl_name", "")[:18])

    return prioritize_labels(markers, max_labels_per_layer, min_alt_label_deg)


def draw_constellations(
    ax: Axes,
    when: datetime,
    lat_deg: float,
    lon_deg: float,
    *,
    mode: str = "equatorial",
) -> None:
    from .constellations import ASTERISMS, CONSTELLATION_LABELS, CONSTELLATION_LINES
    from .sky_chart import horizontal_coords

    def _xy(ra: float, dec: float) -> tuple[float, float]:
        if mode == "altaz":
            alt, az = horizontal_coords(ra, dec, when, lat_deg, lon_deg)
            return az, alt
        return ra, dec

    for _name, pts in CONSTELLATION_LINES.items():
        if not pts:
            continue
        xs, ys = zip(*[_xy(p[0], p[1]) for p in pts])
        ax.plot(xs, ys, color="#556677", linewidth=0.7, alpha=0.45, zorder=1)
    for name, pts in ASTERISMS.items():
        if not pts:
            continue
        xs, ys = zip(*[_xy(p[0], p[1]) for p in pts])
        ax.plot(xs, ys, color="#887755", linewidth=1.0, alpha=0.55, linestyle=":", zorder=1)
        tx, ty = _xy(pts[1][0], pts[1][1])
        ax.text(tx, ty, name, color="#AA9966", fontsize=7, alpha=0.8)
    for name, (ra, dec) in CONSTELLATION_LABELS.items():
        tx, ty = _xy(ra, dec)
        ax.text(tx, ty, name, color="#667788", fontsize=7, alpha=0.7, ha="center")


def draw_markers(
    ax: Axes,
    markers: list[ChartMarker],
    when: datetime,
    lat_deg: float,
    lon_deg: float,
    *,
    mode: str = "equatorial",
) -> None:
    from .sky_chart import horizontal_coords

    def _xy(m: ChartMarker) -> tuple[float, float]:
        if mode == "altaz":
            alt, az = horizontal_coords(m.ra_deg, m.dec_deg, when, lat_deg, lon_deg)
            return az, alt
        return m.ra_deg, m.dec_deg

    by_layer: dict[str, list[ChartMarker]] = defaultdict(list)
    for m in markers:
        by_layer[m.layer].append(m)
    for group in by_layer.values():
        xs, ys = zip(*[_xy(m) for m in group])
        ax.scatter(
            xs, ys,
            c=[m.color for m in group],
            s=[m.size for m in group],
            marker=group[0].marker,
            alpha=[m.alpha for m in group],
            edgecolors="#667788",
            linewidths=0.4,
            zorder=group[0].zorder,
        )
    for m in markers:
        if not m.annotate:
            continue
        x, y = _xy(m)
        suffix = f" {m.altitude_deg:.0f}°" if mode == "altaz" else (" ↑" if m.altitude_deg >= 0 else "")
        ax.annotate(
            m.label + suffix, (x, y),
            xytext=(3, -7 if m.layer == "ngc" else 3),
            textcoords="offset points",
            color="#CCBBAA" if m.layer == "bright_star" else "#99AABB",
            fontsize=m.fontsize,
            alpha=0.9,
        )


def layer_legend_handles(flags: dict[str, bool] | None = None) -> list:
    from matplotlib.lines import Line2D
    key_map = {
        "bright_stars": ("亮星", "bright_star"),
        "nearby_stars": ("邻近星 Gaia", "nearby_star"),
        "deep_sky": ("深空", "deep_sky"),
        "messier": ("梅西耶", "messier"),
        "ngc": ("NGC 摄影", "ngc"),
        "exoplanets": ("系外行星宿主", "exoplanet"),
        "milky_way": ("银河带", "deep_sky"),
        "meteors": ("流星雨辐射点", "bright_star"),
        "moon": ("月球", "bright_star"),
        "events": ("行星合", "bright_star"),
    }
    handles = []
    for flag_key, (label, style_key) in key_map.items():
        if flags is not None and not flags.get(flag_key):
            continue
        s = LAYER_STYLES.get(style_key, LAYER_STYLES["deep_sky"])
        handles.append(Line2D(
            [0], [0], marker=s["marker"], color="w", markerfacecolor=s["color"],
            markersize=7, linestyle="None", label=label,
        ))
    return handles


def chart_footer_text(
    flags: dict[str, bool],
    *,
    marker_count: int,
    chart_mode: str = "equatorial",
    visible_count: int | None = None,
) -> str:
    mode_zh = "地平坐标" if chart_mode == "altaz" else "赤道坐标"
    parts = [mode_zh, "↑/高度=可见"]
    if visible_count is not None:
        parts.append(f"地平上 {visible_count} 个")
    enabled = [k for k, v in flags.items() if v and k != "constellations"]
    if enabled:
        parts.append("图层: " + ",".join(enabled[:6]))
    parts.append(f"标注 {marker_count}")
    return " · ".join(parts)
