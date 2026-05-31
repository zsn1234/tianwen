from datetime import datetime, timezone

from solar_system.model_cache import get_model
from solar_system.sky_events import find_close_pairs


def test_find_close_pairs():
    model = get_model(datetime(2026, 6, 15, 12, tzinfo=timezone.utc), frame="geocentric")
    pairs = find_close_pairs(model, max_sep_deg=30.0)
    assert isinstance(pairs, list)
