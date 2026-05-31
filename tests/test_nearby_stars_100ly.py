"""邻近恒星邻域模块测试（默认 80 ly）。"""

from __future__ import annotations

from solar_system.nearby_stars_100ly import (
    STARS_100_BEACON_ID,
    SUN_TRACE_NAME,
    build_nearby_stars_figure,
    load_records_within_ly,
    resolve_stars100_click,
    stars100_click_streamlit_html,
)


def test_load_records_within_ly():
    rows = load_records_within_ly(max_ly=80.0)
    assert isinstance(rows, list)
    if rows:
        assert float(rows[0]["distance_ly"]) <= float(rows[-1]["distance_ly"])
        assert "_uid" in rows[0]


def test_build_figure_has_sun_trace():
    rows = load_records_within_ly(max_ly=80.0)
    if not rows:
        return
    fig = build_nearby_stars_figure(rows, max_ly=80.0)
    names = [getattr(t, "name", "") for t in fig.data]
    assert "太阳" in names
    star_tr = next(t for t in fig.data if getattr(t, "name", "").startswith("恒星"))
    assert len(star_tr.customdata) == len(rows)
    sun_tr = next(t for t in fig.data if getattr(t, "name", "") == SUN_TRACE_NAME)
    assert STARS_100_BEACON_ID in list(sun_tr.customdata)


def test_resolve_stars100_sun_click():
    rows = load_records_within_ly(max_ly=80.0)
    if not rows:
        return
    fig = build_nearby_stars_figure(rows[:8], max_ly=80.0)
    sun_idx = next(i for i, t in enumerate(fig.data) if getattr(t, "name", "") == SUN_TRACE_NAME)
    assert resolve_stars100_click(fig, {"curve_number": sun_idx, "point_number": 0}) == STARS_100_BEACON_ID
    star_idx = next(i for i, t in enumerate(fig.data) if getattr(t, "name", "").startswith("恒星"))
    uid = resolve_stars100_click(fig, {"curve_number": star_idx, "point_number": 0})
    assert uid and (uid.startswith("near_") or uid.startswith("sys_"))
    if rows[0].get("catalog_system_id"):
        assert uid == f"sys_{rows[0]['catalog_system_id']}"


def test_stars100_click_html_has_plotly_handler():
    html = stars100_click_streamlit_html()
    assert "plotly_click" in html
    assert "loc.reload()" in html
    assert STARS_100_BEACON_ID in html
