from solar_system.data_catalog import catalog_status, load_universe_stats


def test_catalog_status_keys():
    st = catalog_status()
    assert "catalog_dir" in st
    assert "files" in st
    assert "exoplanets_ps" in st["files"]


def test_universe_stats_disclaimer():
    u = load_universe_stats()
    if u:
        assert "disclaimer" in u or "domains" in u
