"""
太阳系位置模型（完整天体目录）。
优先 DE421 星历；离线时用开普勒近似 + 卫星轨道。
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

import numpy as np

from . import jpl_approx
from .catalog import BodyRecord, all_bodies, get_body, ordered_for_display
from .frames import Frame, transform_positions
from .satellites import moon_offset_au

_DATA_DIR = Path(__file__).resolve().parent.parent / "data"
_EPHEMERIS_NAME = "de421.bsp"

Engine = Literal["de421", "jpl_approx"]


@dataclass(frozen=True)
class BodyPosition:
    """天体日心位置 + 档案摘要。"""

    name: str
    name_zh: str
    x_au: float
    y_au: float
    z_au: float
    distance_au: float
    name_en: str = ""
    body_type: str = ""
    parent_id: str | None = None
    diameter_km: float = 0.0
    orbital_period_days: float | None = None
    mass_kg: float | None = None
    color: str = "#CCCCCC"
    has_rings: bool = False
    ring_tilt_deg: float | None = None
    description: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_record(
        cls,
        record: BodyRecord,
        x: float,
        y: float,
        z: float,
    ) -> BodyPosition:
        dist = (x * x + y * y + z * z) ** 0.5 if x == x else float("nan")
        return cls(
            name=record.id,
            name_zh=record.name_zh,
            x_au=x,
            y_au=y,
            z_au=z,
            distance_au=dist,
            name_en=record.name_en,
            body_type=record.body_type,
            parent_id=record.parent_id,
            diameter_km=record.diameter_km,
            orbital_period_days=record.orbital_period_days,
            mass_kg=record.mass_kg,
            color=record.color,
            has_rings=record.has_rings,
            ring_tilt_deg=record.ring_tilt_deg,
            description=record.description,
        )


def _resolve_when(when: datetime | None) -> datetime:
    if when is None:
        return datetime.now(timezone.utc)
    if when.tzinfo is None:
        return when.replace(tzinfo=timezone.utc)
    return when.astimezone(timezone.utc)


def _skyfield_positions(when: datetime, eph, t, sun_pos: np.ndarray) -> dict[str, tuple[float, float, float]]:
    """DE421 可直接查询的天体位置。"""
    out: dict[str, tuple[float, float, float]] = {"sun": (0.0, 0.0, 0.0)}
    for record in all_bodies():
        if not record.ephemeris_key or record.body_type == "moon":
            continue
        try:
            body = eph[record.ephemeris_key]
            pos = body.at(t).position.au - sun_pos
            out[record.id] = (float(pos[0]), float(pos[1]), float(pos[2]))
        except Exception:
            continue
    # 月球
    try:
        moon = eph["moon"]
        pos = moon.at(t).position.au - sun_pos
        out["moon"] = (float(pos[0]), float(pos[1]), float(pos[2]))
    except Exception:
        pass
    return out


def _resolve_with_parents(
    record: BodyRecord,
    when: datetime,
    cache: dict[str, tuple[float, float, float]],
) -> tuple[float, float, float]:
    if record.id in cache:
        return cache[record.id]
    if record.body_type == "star":
        cache[record.id] = (0.0, 0.0, 0.0)
        return cache[record.id]
    if record.body_type == "moon" and record.parent_id:
        if record.parent_id not in cache:
            _resolve_with_parents(get_body(record.parent_id), when, cache)
        px, py, pz = cache[record.parent_id]
        ox, oy, oz = moon_offset_au(record, when)
        cache[record.id] = (px + ox, py + oy, pz + oz)
        return cache[record.id]
    from .jpl_approx import _julian_ephemeris_date, _helio_ecliptic
    if record.kepler_key and record.kepler_key in jpl_approx._ELEMENTS:
        T = (_julian_ephemeris_date(when) - 2451545.0) / 36525.0
        x, y, z = _helio_ecliptic(record.kepler_key, T)
        cache[record.id] = (x, y, z)
        return cache[record.id]
    cache[record.id] = (float("nan"), float("nan"), float("nan"))
    return cache[record.id]


def _try_load_skyfield(when: datetime, ephemeris_path: Path) -> tuple[Engine, list[BodyPosition]] | None:
    if not ephemeris_path.is_file():
        return None
    try:
        from skyfield.api import Loader
        from skyfield.timelib import Time

        load = Loader(str(ephemeris_path.parent))
        ts = load.timescale()
        eph = load(ephemeris_path.name)
        t: Time = ts.from_datetime(when)
        sun = eph["sun"]
        sun_pos = sun.at(t).position.au
        sf_cache = _skyfield_positions(when, eph, t, sun_pos)

        cache: dict[str, tuple[float, float, float]] = dict(sf_cache)
        results: list[BodyPosition] = []
        for record in ordered_for_display():
            if record.id not in cache:
                _resolve_with_parents(record, when, cache)
            x, y, z = cache[record.id]
            results.append(BodyPosition.from_record(record, x, y, z))
        return "de421", results
    except Exception:
        return None


class SolarSystemModel:
    """太阳系完整模型。"""

    def __init__(
        self,
        when: datetime | None = None,
        prefer_high_precision: bool = True,
        *,
        frame: Frame = "heliocentric",
        origin_id: str = "earth",
    ) -> None:
        self.when = _resolve_when(when)
        self.frame: Frame = frame
        self.origin_id = origin_id
        self._positions: list[BodyPosition] | None = None
        self._engine: Engine | None = None

        if prefer_high_precision:
            loaded = _try_load_skyfield(self.when, _DATA_DIR / _EPHEMERIS_NAME)
            if loaded:
                self._engine, raw_positions = loaded
                self._positions = transform_positions(raw_positions, frame, origin_id=origin_id)
                return

        self._engine = "jpl_approx"
        raw = {b["name"]: b for b in jpl_approx.compute_positions(self.when)}
        helio: list[BodyPosition] = []
        for record in ordered_for_display():
            b = raw.get(record.id, {})
            helio.append(
                BodyPosition(
                    name=record.id,
                    name_zh=record.name_zh,
                    x_au=b.get("x_au", float("nan")),
                    y_au=b.get("y_au", float("nan")),
                    z_au=b.get("z_au", float("nan")),
                    distance_au=b.get("distance_au", float("nan")),
                    name_en=record.name_en,
                    body_type=record.body_type,
                    parent_id=record.parent_id,
                    diameter_km=record.diameter_km,
                    orbital_period_days=record.orbital_period_days,
                    mass_kg=record.mass_kg,
                    color=record.color,
                    has_rings=record.has_rings,
                    ring_tilt_deg=record.ring_tilt_deg,
                    description=record.description,
                )
            )
        self._positions = transform_positions(helio, frame, origin_id=origin_id)

    @property
    def engine(self) -> Engine:
        assert self._engine is not None
        return self._engine

    def get_positions(self) -> list[BodyPosition]:
        assert self._positions is not None
        return list(self._positions)

    def get_body(self, body_id: str) -> BodyPosition:
        for p in self.get_positions():
            if p.name == body_id:
                return p
        raise KeyError(body_id)

    def get_catalog(self) -> tuple[BodyRecord, ...]:
        return all_bodies()

    def as_dict(self) -> dict[str, Any]:
        engine_note = {
            "de421": "NASA JPL DE421 via Skyfield",
            "jpl_approx": "JPL Keplerian approximation + satellite orbits",
        }
        ref = "Earth at origin" if self.frame == "geocentric" else "Sun at origin"
        return {
            "frame": f"{self.frame}_ecliptic_J2000",
            "unit": "AU",
            "reference": ref,
            "engine": self.engine,
            "engine_note": engine_note[self.engine],
            "epoch_utc": self.when.isoformat(),
            "body_count": len(self.get_positions()),
            "bodies": [p.to_dict() for p in self.get_positions()],
        }


def ephemeris_path() -> Path:
    return _DATA_DIR / _EPHEMERIS_NAME
