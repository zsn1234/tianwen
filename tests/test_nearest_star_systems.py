"""最近恒星系统模块测试。"""

from __future__ import annotations

from solar_system.nearest_star_systems import (
    STARS_100_BEACON_ID,
    _canonical_id,
    build_nearest_systems_figure,
    catalog_system_id_for_star,
    cluster_star_systems,
    find_star_system,
    load_nearest_star_systems,
    resolve_systems_click,
    starsys_click_streamlit_html,
)
from solar_system.nearby_stars_data import enrich_nearby_star_record


def test_canonical_id_splits_proxima_from_alf_cen():
    prox = {"name_zh": "比邻星", "system_label": "比邻星", "_host_key": "Proxima Cen"}
    alf_a = {"name_zh": "南门二 A", "system_label": "半人马座 α", "_host_key": "alf Cen"}
    assert _canonical_id(prox) == "proxima_cen"
    assert _canonical_id(alf_a) == "alf_cen"


def test_cluster_and_figure():
    stars = [
        {
            "ra": 217.0,
            "dec": -62.0,
            "distance_ly": 4.3,
            "name_zh": "比邻星",
            "system_label": "比邻星",
            "_host_key": "Proxima Cen",
            "_named": True,
            "planet_count": 1,
            "phot_g_mean_mag": 11.0,
        },
        {
            "ra": 219.0,
            "dec": -60.0,
            "distance_ly": 4.4,
            "name_zh": "南门二 A",
            "system_label": "半人马座 α",
            "_host_key": "alf Cen",
            "_named": True,
            "planet_count": 0,
            "phot_g_mean_mag": 10.0,
        },
    ]
    systems = cluster_star_systems(stars)
    assert len(systems) == 2
    ids = {s["system_id"] for s in systems}
    assert "proxima_cen" in ids
    assert "alf_cen" in ids
    fig = build_nearest_systems_figure(systems, max_ly=25.0)
    assert any(getattr(t, "name", "").startswith("恒星系统") for t in fig.data)


def test_resolve_systems_click_camel_case():
    stars = [
        {
            "ra": 217.0,
            "dec": -62.0,
            "distance_ly": 4.3,
            "name_zh": "比邻星",
            "system_label": "比邻星",
            "_host_key": "Proxima Cen",
            "_named": True,
            "planet_count": 1,
            "phot_g_mean_mag": 11.0,
        },
    ]
    systems = cluster_star_systems(stars)
    fig = build_nearest_systems_figure(systems, max_ly=25.0)
    uid = resolve_systems_click(
        fig, {"curveNumber": 0, "pointNumber": 0, "pointIndex": 0},
    )
    assert uid and uid.startswith("sys_")


def test_catalog_system_id_for_proxima_gaia():
    rec = enrich_nearby_star_record({
        "source_id": 5853498713190525696,
        "ra": 217.3923,
        "dec": -62.6761,
        "parallax": 768.0665391873573,
        "phot_g_mean_mag": 8.984749,
    })
    assert rec["name_zh"] == "比邻星"
    assert catalog_system_id_for_star(rec) == "proxima_cen"
    sys = find_star_system("proxima_cen", max_ly=80.0)
    assert sys is not None
    assert sys["system_id"] == "proxima_cen"
    assert sys["_uid"] == "sys_proxima_cen"


def test_load_from_cache_if_present():
    rows = load_nearest_star_systems(max_ly=25.0, limit=5)
    assert isinstance(rows, list)


def test_starsys_click_html_has_plotly_handler():
    html = starsys_click_streamlit_html()
    assert "plotly_click" in html
    assert "最近恒星系统" in html
    assert STARS_100_BEACON_ID in html
    assert "sysid" in html
    assert "starsys_" in html
    assert "resolveUid" in html
