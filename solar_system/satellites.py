"""卫星相对父天体的位置（圆轨道近似）。"""

from __future__ import annotations

import math
from datetime import datetime, timezone

from .catalog import BodyRecord


def _julian_day(when: datetime) -> float:
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    else:
        when = when.astimezone(timezone.utc)
    y, m, d = when.year, when.month, when.day
    h = when.hour + when.minute / 60 + when.second / 3600 + when.microsecond / 3.6e9
    if m <= 2:
        y -= 1
        m += 12
    a = int(y / 100)
    b = 2 - a + int(a / 4)
    return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + d + b - 1524.5 + h / 24


def moon_offset_au(record: BodyRecord, when: datetime) -> tuple[float, float, float]:
    """相对父天体中心的偏移 (AU)，黄道面内圆轨道。"""
    if record.moon_orbit_au is None or record.moon_period_days is None:
        return 0.0, 0.0, 0.0
    jd = _julian_day(when)
    days = jd - 2451545.0
    period = record.moon_period_days
    if period == 0:
        return 0.0, 0.0, 0.0
    angle = math.radians(
        record.moon_phase_deg + 360.0 * (days / period)
    )
    r = record.moon_orbit_au
    return r * math.cos(angle), r * math.sin(angle), 0.0
