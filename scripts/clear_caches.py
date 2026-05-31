#!/usr/bin/env python3
"""清空模型/太阳轨迹/动画轨迹缓存。"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from solar_system.model_cache import clear_model_cache
from solar_system.trajectory_cache import clear_trajectory_cache
from solar_system.twilight import _SUN_TRACK_CACHE


def main() -> None:
    n_model = 0
    clear_model_cache()
    n_traj = clear_trajectory_cache()
    n_sun = len(_SUN_TRACK_CACHE)
    _SUN_TRACK_CACHE.clear()
    print(f"已清空: 模型缓存, 动画轨迹 {n_traj} 个, 太阳轨迹 {n_sun} 个")


if __name__ == "__main__":
    main()
