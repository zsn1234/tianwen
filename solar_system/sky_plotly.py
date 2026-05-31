"""交互式星空图（Plotly，可选依赖）。"""



from __future__ import annotations



from pathlib import Path

from typing import TYPE_CHECKING



from .catalog import get_body

from .observe import build_observation_rows

from .sky_chart import SKY_PLANET_IDS, add_rise_set, _sun_ra_dec

from .sky_chart_layers import collect_sky_markers, resolve_layer_flags



if TYPE_CHECKING:

    from .model import SolarSystemModel





def plot_sky_plotly(

    model: SolarSystemModel,

    *,

    min_elongation: float = 10.0,

    lat_deg: float = 39.9,

    lon_deg: float = 116.4,

    show_all_layers: bool = False,

    show_bright_stars: bool = False,

    show_nearby_stars: bool = False,

    show_deep_sky: bool = False,

    show_messier: bool | None = None,

    show_ngc: bool = False,

    show_exoplanets: bool = False,

    show_constellations: bool = False,

    gear: str = "binocular",

    exoplanet_max_dist_pc: float = 80.0,

    title: str = "星空图",

    save_path: str | Path | None = None,

    show: bool = True,

) -> object:

    try:

        import plotly.graph_objects as go

    except ImportError as e:

        raise ImportError("需要安装 plotly: pip install plotly") from e



    rows = build_observation_rows(model.get_positions(), min_elongation=min_elongation)

    rows = [r for r in rows if r["id"] in SKY_PLANET_IDS]

    rows = add_rise_set(rows, model.when, lat_deg, lon_deg)



    layer_flags = resolve_layer_flags(

        show_all_layers=show_all_layers,

        show_bright_stars=show_bright_stars,

        show_nearby_stars=show_nearby_stars,

        show_deep_sky=show_deep_sky,

        show_messier=show_messier,

        show_ngc=show_ngc,

        show_exoplanets=show_exoplanets,

        show_constellations=show_constellations,

    )



    sun_ra, sun_dec = _sun_ra_dec(model)

    fig = go.Figure()



    fig.add_trace(go.Scatter(

        x=[sun_ra], y=[sun_dec], mode="markers+text",

        marker=dict(size=14, color="#FDB813", symbol="circle"),

        text=["太阳"], textposition="top center",

        name="太阳",

    ))



    if layer_flags.get("constellations"):

        from .constellations import ASTERISMS, CONSTELLATION_LINES

        for _name, pts in CONSTELLATION_LINES.items():

            fig.add_trace(go.Scatter(

                x=[p[0] for p in pts], y=[p[1] for p in pts],

                mode="lines", line=dict(color="#556677", width=1),

                opacity=0.4, showlegend=False, hoverinfo="skip",

            ))

        for name, pts in ASTERISMS.items():

            fig.add_trace(go.Scatter(

                x=[p[0] for p in pts], y=[p[1] for p in pts],

                mode="lines+text", line=dict(color="#887755", width=1, dash="dot"),

                text=[""] * (len(pts) - 1) + [name],

                textposition="top center",

                opacity=0.5, showlegend=False,

            ))



    markers = collect_sky_markers(

        model, lat_deg, lon_deg, flags=layer_flags, gear=gear,

        exoplanet_max_dist_pc=exoplanet_max_dist_pc,

    )

    by_layer: dict[str, list] = {}

    for m in markers:

        by_layer.setdefault(m.layer, []).append(m)



    layer_names = {

        "bright_star": "亮星",

        "nearby_star": "邻近星",

        "deep_sky": "深空",

        "messier": "梅西耶",

        "ngc": "NGC",

        "exoplanet": "系外行星",

    }

    for layer, items in by_layer.items():

        fig.add_trace(go.Scatter(

            x=[m.ra_deg for m in items],

            y=[m.dec_deg for m in items],

            mode="markers+text",

            marker=dict(

                size=8,

                color=items[0].color,

                symbol="star" if items[0].marker == "*" else "circle",

                opacity=0.9,

            ),

            text=[m.label for m in items],

            textposition="top center",

            name=layer_names.get(layer, layer),

            hovertext=[

                f"{m.label}<br>RA {m.ra_deg:.1f}° Dec {m.dec_deg:.1f}°<br>高度 {m.altitude_deg:.1f}°"

                for m in items

            ],

            hoverinfo="text",

        ))



    for r in rows:

        try:

            color = get_body(r["id"]).color

        except KeyError:

            color = "#CCCCCC"

        hover = (

            f"{r['name_zh']}<br>RA {r['ra_deg']:.1f}° Dec {r['dec_deg']:.1f}°<br>"

            f"高度 {r.get('altitude_deg', 0):.1f}°"

        )

        fig.add_trace(go.Scatter(

            x=[r["ra_deg"]], y=[r["dec_deg"]],

            mode="markers+text",

            marker=dict(

                size=12 if r["body_type"] == "planet" else 8,

                color=color,

                symbol="star" if r["body_type"] == "planet" else "circle",

                opacity=1.0 if r.get("above_horizon") else 0.35,

            ),

            text=[r["name_zh"] + (" ↑" if r.get("above_horizon") else "")],

            textposition="top center",

            name=r["name_zh"],

            hovertext=hover,

            hoverinfo="text",

        ))



    fig.update_layout(

        title=title,

        xaxis=dict(title="赤经 RA (°)", range=[360, 0], gridcolor="#333"),

        yaxis=dict(title="赤纬 Dec (°)", range=[-90, 90], gridcolor="#333"),

        template="plotly_dark",

        paper_bgcolor="#0a0a14",

        plot_bgcolor="#0a0a14",

        height=650,

    )



    if save_path:

        fig.write_html(str(Path(save_path)))

    if show:

        fig.show()

    return fig


