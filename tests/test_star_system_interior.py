"""恒星系统内部结构测试。"""

from __future__ import annotations

from solar_system.nearest_star_systems import load_nearest_star_systems
from solar_system.star_system_interior import (
    build_interior_figure,
    get_interior,
    infer_interior_from_gaia,
    resolve_interior,
)


def test_catalog_alf_cen_has_binary_and_wide():
    interior = get_interior("alf_cen")
    assert interior is not None
    assert len(interior.components) == 2
    assert len(interior.binaries) == 1
    assert len(interior.wide) == 1
    assert "比邻星" in interior.planets[0]


def test_catalog_proxima_has_planets_and_wide():
    interior = get_interior("proxima_cen")
    assert interior is not None
    assert interior.label_zh == "比邻星"
    assert len(interior.components) == 4
    assert len(interior.binaries) == 3
    assert len(interior.wide) == 1
    fig = build_interior_figure(interior)
    names = [getattr(t, "name", "") for t in fig.data]
    assert any("比邻星 b" in n for n in names)


def test_build_interior_figure():
    interior = get_interior("sirius")
    assert interior is not None
    fig = build_interior_figure(interior)
    names = [getattr(t, "name", "") for t in fig.data]
    assert any("天狼星" in n for n in names)


def test_resolve_from_gaia_multi_member():
    systems = load_nearest_star_systems(max_ly=25.0, limit=20)
    multi = next((s for s in systems if int(s.get("member_count", 0)) > 1), None)
    if not multi:
        return
    interior = resolve_interior(multi)
    assert len(interior.components) >= 2


def test_infer_single():
    interior = infer_interior_from_gaia({
        "system_id": "x",
        "system_label": "测试星",
        "members": [{"name_zh": "测试", "ra": 0, "dec": 0, "distance_ly": 5.0}],
    })
    assert len(interior.components) == 1
