"""用户 CSV 目录加载。"""

from __future__ import annotations

from solar_system.catalog import all_bodies, get_body
from solar_system.catalog_csv import (
    catalog_csv_summary,
    csv_catalog_available,
    load_catalog_from_csv,
    load_kepler_elements_csv,
    load_rings_and_zones,
)
from solar_system.jpl_approx import _ELEMENTS


def test_csv_available():
    assert csv_catalog_available()


def test_csv_catalog_counts():
    s = catalog_csv_summary()
    assert s["available"]
    assert s["total"] >= 100
    assert s["by_type"]["moon"] >= 60


def test_csv_moon_parent():
    io = get_body("io")
    assert io.body_type == "moon"
    assert io.parent_id == "jupiter"
    assert io.moon_orbit_au is not None


def test_csv_kepler_merged():
    el = load_kepler_elements_csv()
    assert "mercury" in el
    assert _ELEMENTS["mercury"] == el["mercury"]


def test_rings_zones_load():
    rz = load_rings_and_zones()
    assert len(rz["rings"]) >= 10
    assert len(rz["zones"]) >= 3
    assert "saturn" in rz["ring_radius_mult"]


def test_catalog_uses_csv():
    bodies = all_bodies()
    ids = {b.id for b in bodies}
    assert "europa_52" in ids or "europa_asteroid" in ids
    assert "halley" in ids
