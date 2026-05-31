from datetime import datetime, timezone

from solar_system.model_cache import get_model
from solar_system.tonight_brief import build_tonight_brief


def test_build_tonight_brief():
    model = get_model(datetime(2026, 8, 15, 14, tzinfo=timezone.utc), frame="geocentric")
    b = build_tonight_brief(model, 39.9, 116.4, bortle=5, gear="binocular")
    assert "score" in b
    assert "advice" in b
