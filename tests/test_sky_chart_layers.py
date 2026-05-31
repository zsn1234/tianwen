from datetime import datetime, timezone

from solar_system.model_cache import get_model
from solar_system.sky_chart_layers import collect_sky_markers, resolve_layer_flags


def test_resolve_all_layers():
    f = resolve_layer_flags(show_all_layers=True)
    assert f["bright_stars"] and f["exoplanets"] and f["messier"]


def test_collect_markers_nonempty():
    when = datetime(2026, 8, 15, 14, 0, tzinfo=timezone.utc)
    model = get_model(when, frame="geocentric")
    flags = resolve_layer_flags(show_all_layers=True)
    markers = collect_sky_markers(model, 39.9, 116.4, flags=flags, gear="telescope")
    layers = {m.layer for m in markers}
    assert "bright_star" in layers or "deep_sky" in layers or "messier" in layers


def test_legacy_deep_sky_only():
    f = resolve_layer_flags(show_deep_sky=True, show_messier=None)
    assert f["deep_sky"] and not f["messier"]


def test_all_layers_includes_overlays():
    f = resolve_layer_flags(show_all_layers=True)
    assert f["milky_way"] and f["meteors"] and f["moon"]
