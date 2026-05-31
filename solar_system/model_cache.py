"""按时刻缓存地心/日心模型，避免夜间规划与太阳轨迹重复计算。"""

from __future__ import annotations

from collections import OrderedDict
from datetime import datetime, timezone
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .frames import Frame
    from .model import SolarSystemModel

_MAX_ENTRIES = 256


def _normalize_when(when: datetime) -> datetime:
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    else:
        when = when.astimezone(timezone.utc)
    return when.replace(second=0, microsecond=0)


def _cache_key(
    when: datetime,
    frame: Frame,
    origin_id: str,
    prefer_high_precision: bool,
) -> tuple[str, str, str, bool]:
    return (_normalize_when(when).isoformat(), frame, origin_id, prefer_high_precision)


_CACHE: OrderedDict[tuple, SolarSystemModel] = OrderedDict()


def get_model(
    when: datetime | None = None,
    *,
    frame: Frame = "geocentric",
    origin_id: str = "earth",
    prefer_high_precision: bool = True,
) -> SolarSystemModel:
    """返回缓存的 SolarSystemModel（同一 UTC 分钟复用）。"""
    from .model import SolarSystemModel

    resolved = _normalize_when(when or datetime.now(timezone.utc))
    key = _cache_key(resolved, frame, origin_id, prefer_high_precision)
    if key in _CACHE:
        _CACHE.move_to_end(key)
        return _CACHE[key]
    model = SolarSystemModel(
        when=resolved,
        frame=frame,
        origin_id=origin_id,
        prefer_high_precision=prefer_high_precision,
    )
    _CACHE[key] = model
    if len(_CACHE) > _MAX_ENTRIES:
        _CACHE.popitem(last=False)
    return model


def clear_model_cache() -> None:
    _CACHE.clear()
