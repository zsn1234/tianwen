"""太阳系历元位置引擎状态（DE421 是否可用、精度说明）。"""

from __future__ import annotations

from datetime import datetime

from .model import ephemeris_path

_ENGINE_ZH = {
    "de421": "NASA JPL DE421（Skyfield）",
    "jpl_approx": "JPL 开普勒近似 + 卫星圆轨道",
}


def de421_available() -> bool:
    p = ephemeris_path()
    return p.is_file() and p.stat().st_size > 1_000_000


def engine_display_name(engine: str) -> str:
    return _ENGINE_ZH.get(engine, engine)


def active_solar_engine(when: datetime | None = None) -> str:
    """当前将用于银河系太阳系图的位置引擎。"""
    from .model_cache import get_model

    return get_model(
        when, frame="heliocentric", origin_id="sun", prefer_high_precision=True,
    ).engine


def solar_position_accuracy_note(*, engine: str | None = None, when: datetime | None = None) -> str:
    eng = engine or active_solar_engine(when)
    if eng == "de421":
        return (
            "八大行星与月球使用 DE421 历元星历；"
            "位置已换算到与银河地标相同的日心银道坐标系（显示比例 kly/AU）。"
        )
    parts = [
        "八大行星使用 JPL 开普勒要素（历元演化合理），坐标已统一到日心银道系；",
        "天然卫星为相对父天体圆轨道；小行星/彗星/矮行星为简化要素。",
    ]
    if not de421_available():
        parts.append("将 de421.bsp 放入 data/ 可启用更高精度（python scripts/download_ephemeris.py）。")
    return "".join(parts)
