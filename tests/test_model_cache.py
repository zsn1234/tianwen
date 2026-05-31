"""模型缓存与快速太阳高度。"""

from datetime import datetime, timezone

from solar_system.model_cache import clear_model_cache, get_model
from solar_system.stargazing import _sun_altitude


def test_model_cache_reuse():
    clear_model_cache()
    t = datetime(2026, 6, 15, 12, 0, tzinfo=timezone.utc)
    m1 = get_model(t)
    m2 = get_model(t)
    assert m1 is m2


def test_sun_altitude_fast():
    model = get_model(datetime(2026, 6, 15, 14, tzinfo=timezone.utc), frame="geocentric")
    alt = _sun_altitude(model, 39.9, 116.4)
    assert -90 <= alt <= 90
