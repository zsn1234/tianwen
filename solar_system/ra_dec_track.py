"""逐时刻赤经赤纬轨迹（线性插值，用于精确升落）。"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from .observe import build_observation_rows


def _to_utc(when: datetime) -> datetime:
    if when.tzinfo is None:
        return when.replace(tzinfo=timezone.utc)
    return when.astimezone(timezone.utc)


def _lerp(a: float, b: float, f: float) -> float:
    return a + (b - a) * f


def _lerp_ra(ra0: float, ra1: float, f: float) -> float:
    d = ra1 - ra0
    if d > 180.0:
        d -= 360.0
    elif d < -180.0:
        d += 360.0
    return (ra0 + d * f) % 360.0


class RaDecTrack:
    """按时间插值 RA/Dec（度）。"""

    __slots__ = ("times", "ra", "dec")

    def __init__(
        self,
        times: list[datetime],
        ra_deg: list[float],
        dec_deg: list[float],
    ) -> None:
        if len(times) < 2:
            raise ValueError("轨迹至少需要 2 个时刻")
        self.times = [_to_utc(t) for t in times]
        self.ra = ra_deg
        self.dec = dec_deg

    def at(self, when: datetime) -> tuple[float, float]:
        when = _to_utc(when)
        if when <= self.times[0]:
            return self.ra[0], self.dec[0]
        if when >= self.times[-1]:
            return self.ra[-1], self.dec[-1]
        for i in range(len(self.times) - 1):
            t0, t1 = self.times[i], self.times[i + 1]
            if t0 <= when <= t1:
                span = (t1 - t0).total_seconds()
                f = (when - t0).total_seconds() / span if span > 0 else 0.0
                return _lerp_ra(self.ra[i], self.ra[i + 1], f), _lerp(self.dec[i], self.dec[i + 1], f)
        return self.ra[-1], self.dec[-1]


def build_ra_dec_track(
    body_id: str,
    center: datetime,
    *,
    window_hours: float = 36.0,
    step_minutes: int = 60,
    prefer_high_precision: bool = True,
) -> RaDecTrack:
    """在 center 前后窗口内采样天体赤经赤纬。"""
    from .model_cache import get_model

    center = _to_utc(center)
    t0 = center - timedelta(hours=window_hours / 2)
    n = max(2, int(window_hours * 60 / step_minutes) + 1)
    times: list[datetime] = []
    ras: list[float] = []
    decs: list[float] = []

    for i in range(n):
        t = t0 + timedelta(minutes=i * step_minutes)
        model = get_model(t, frame="geocentric", prefer_high_precision=prefer_high_precision)
        rows = {r["id"]: r for r in build_observation_rows(model.get_positions(), min_elongation=0.0)}
        if body_id not in rows:
            continue
        r = rows[body_id]
        times.append(t)
        ras.append(r["ra_deg"])
        decs.append(r["dec_deg"])

    if len(times) < 2:
        raise ValueError(f"无法构建 {body_id} 的轨迹")
    return RaDecTrack(times, ras, decs)
