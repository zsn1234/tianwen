"""最近 40 恒星系统种子与文献内部图。"""

from __future__ import annotations

from solar_system.nearest_star_systems import load_nearest_star_systems
from solar_system.nearest_systems_seed import seed_system_entries
from solar_system.star_system_interior import get_interior


def test_seed_has_40_systems():
    seeds = seed_system_entries()
    assert len(seeds) == 40


def test_all_seeds_have_catalog_interior():
    seeds = seed_system_entries()
    missing = [s["system_id"] for s in seeds if get_interior(s["system_id"]) is None]
    assert not missing, f"缺少内部图: {missing}"


def test_load_returns_40_without_gaia():
    rows = load_nearest_star_systems(max_ly=25.0, limit=40, named_only=False)
    assert len(rows) == 40
    catalog = sum(1 for s in rows if get_interior(s["system_id"]))
    assert catalog == 40
