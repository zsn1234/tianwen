"""galaxy_app（太阳系专用）结构测试。"""

from __future__ import annotations

from pathlib import Path


def test_solar_nav_defined_before_use():
    text = Path(__file__).resolve().parents[1].joinpath("galaxy_app.py").read_text(encoding="utf-8")
    def_pos = text.find("def _cached_solar_nav")
    use_pos = text.find("_cached_solar_nav(")
    assert def_pos >= 0 and use_pos >= 0
    assert def_pos < use_pos


def test_solar_only_view_mode():
    text = Path(__file__).resolve().parents[1].joinpath("galaxy_app.py").read_text(encoding="utf-8")
    assert 'view_mode="solar"' in text
    assert 'view_mode="galaxy"' not in text
    assert "show_disk=True" not in text
    assert "animate_solar=False" in text
    assert "st.plotly_chart" in text
    assert "plotly_events" in text
    assert "entered_solar_system" in text
    assert "solar_shell_mode" in text
    assert "LOD_SOLAR_BEACON_ID" in text
    assert "entered_galaxy_id" in text
    assert "_enter_galaxy" in text
    assert "entered_stars_100ly" in text
    assert "_enter_stars_100ly" in text
    assert "stars100_mode" in text
    assert "starsys_mode" in text
    assert "_enter_nearest_systems" in text
    assert "resolve_stars100_click" in text
    assert "_apply_query_params" in text
    assert "_apply_query_to_session" in text
    assert "_url_nav_signature" in text
    assert "aembed" in text
