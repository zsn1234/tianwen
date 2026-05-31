"""动画轨迹磁盘缓存（npz），加速重复打开同一视图。"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:
    from .model import SolarSystemModel

_CACHE_ROOT = Path(__file__).resolve().parent.parent / "data" / "cache" / "trajectories"
_CACHE_VERSION = 1


def _cache_dir() -> Path:
    d = _CACHE_ROOT
    d.mkdir(parents=True, exist_ok=True)
    return d


def trajectory_cache_key(
    model: SolarSystemModel,
    *,
    view: str,
    frames: int,
    days: float,
    anim_names: list[str],
) -> str:
    when = model.when.astimezone(timezone.utc)
    start = when.replace(second=0, microsecond=0).isoformat()
    names_sig = ",".join(sorted(anim_names))
    raw = (
        f"v{_CACHE_VERSION}|{model.engine}|{model.frame}|{model.origin_id}|"
        f"{start}|{frames}|{days:.4f}|{view}|{names_sig}"
    )
    return hashlib.sha256(raw.encode()).hexdigest()[:24]


def _cache_path(key: str) -> Path:
    return _cache_dir() / f"{key}.npz"


def load_trajectory(key: str) -> tuple[list[datetime], dict[str, np.ndarray]] | None:
    path = _cache_path(key)
    if not path.is_file():
        return None
    try:
        data = np.load(path, allow_pickle=False)
        unix = data["times_unix"]
        times = [
            datetime.fromtimestamp(float(t), tz=timezone.utc) for t in unix
        ]
        traj: dict[str, np.ndarray] = {}
        for name in data.files:
            if name == "times_unix":
                continue
            traj[name] = data[name]
        return times, traj
    except Exception:
        return None


def save_trajectory(
    key: str,
    times: list[datetime],
    traj: dict[str, np.ndarray],
) -> Path:
    path = _cache_path(key)
    payload: dict[str, np.ndarray] = {
        "times_unix": np.array(
            [t.astimezone(timezone.utc).timestamp() for t in times],
            dtype=np.float64,
        ),
    }
    for name, arr in traj.items():
        payload[name] = arr
    np.savez_compressed(path, **payload)
    return path


def clear_trajectory_cache() -> int:
    n = 0
    for p in _cache_dir().glob("*.npz"):
        p.unlink(missing_ok=True)
        n += 1
    return n
