"""轨迹磁盘缓存读写。"""

from datetime import datetime, timezone

import numpy as np

from solar_system.model_cache import clear_model_cache
from solar_system.model_cache import get_model
from solar_system.trajectory_cache import (
    clear_trajectory_cache,
    load_trajectory,
    save_trajectory,
    trajectory_cache_key,
)


def test_trajectory_cache_roundtrip():
    clear_trajectory_cache()
    clear_model_cache()
    when = datetime(2026, 6, 15, 12, 0, tzinfo=timezone.utc)
    model = get_model(when, frame="heliocentric")
    names = ["earth", "mars"]
    key = trajectory_cache_key(model, view="inner", frames=3, days=10.0, anim_names=names)
    times = [when, when, when]
    traj = {
        "earth": np.array([[1.0, 0.0, 0.0]] * 3),
        "mars": np.array([[1.5, 0.1, 0.0]] * 3),
    }
    save_trajectory(key, times, traj)
    loaded = load_trajectory(key)
    assert loaded is not None
    t2, tr2 = loaded
    assert len(t2) == 3
    assert np.allclose(tr2["mars"][1], [1.5, 0.1, 0.0])
    clear_trajectory_cache()
