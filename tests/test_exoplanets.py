from solar_system.exoplanets import catalog_meta, filter_exoplanets, load_exoplanet_records


def test_exoplanet_catalog_loads_or_empty():
    meta = catalog_meta()
    rows = load_exoplanet_records()
    if meta["loaded"]:
        assert len(rows) == meta["count"]
        assert rows[0].get("pl_name")
    else:
        assert rows == []


def test_filter_exoplanets_structure():
    rows = load_exoplanet_records()
    if not rows:
        return
    near = filter_exoplanets(rows, max_dist_pc=50, limit=5)
    assert len(near) <= 5
    for r in near:
        assert r["sy_dist_pc"] is None or r["sy_dist_pc"] <= 50
