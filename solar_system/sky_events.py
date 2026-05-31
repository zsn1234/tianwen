"""简易天象：行星合月、行星近距离。"""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .model import SolarSystemModel


def _sep_deg(v1: tuple[float, float, float], v2: tuple[float, float, float]) -> float:
    n1 = math.sqrt(sum(c * c for c in v1))
    n2 = math.sqrt(sum(c * c for c in v2))
    if n1 < 1e-15 or n2 < 1e-15:
        return 180.0
    c = sum(v1[i] * v2[i] for i in range(3)) / (n1 * n2)
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


def _body_vectors(model: SolarSystemModel) -> dict[str, tuple[float, float, float]]:
    return {
        p.name: (p.x_au, p.y_au, p.z_au)
        for p in model.get_positions()
        if p.distance_au == p.distance_au
    }


def find_close_pairs(
    model: SolarSystemModel,
    *,
    body_ids: frozenset[str] | None = None,
    max_sep_deg: float = 5.0,
) -> list[dict]:
    ids = body_ids or frozenset({
        "moon", "mercury", "venus", "mars", "jupiter", "saturn", "uranus", "neptune",
    })
    vecs = _body_vectors(model)
    names = {p.name: p.name_zh for p in model.get_positions()}
    out: list[dict] = []
    items = [i for i in ids if i in vecs]
    for i, a in enumerate(items):
        for b in items[i + 1:]:
            sep = _sep_deg(vecs[a], vecs[b])
            if sep <= max_sep_deg:
                out.append({
                    "a": a,
                    "b": b,
                    "a_zh": names.get(a, a),
                    "b_zh": names.get(b, b),
                    "separation_deg": round(sep, 2),
                })
    out.sort(key=lambda x: x["separation_deg"])
    return out


def scan_conjunctions(
    center: datetime,
    lat_deg: float,
    lon_deg: float,
    *,
    days: int = 14,
    step_hours: int = 12,
    max_sep_deg: float = 3.0,
) -> list[dict]:
    """扫描未来数日行星合（地心角距）。"""
    from .model_cache import get_model

    found: list[dict] = []
    seen: set[tuple[str, str, str]] = set()
    center = center.astimezone(timezone.utc) if center.tzinfo else center.replace(tzinfo=timezone.utc)
    for h in range(0, days * 24, step_hours):
        t = center + timedelta(hours=h)
        model = get_model(t, frame="geocentric")
        for pair in find_close_pairs(model, max_sep_deg=max_sep_deg):
            key = (pair["a"], pair["b"], t.date().isoformat())
            if key in seen:
                continue
            seen.add(key)
            pair["when_utc"] = t.isoformat()
            found.append(pair)
    found.sort(key=lambda x: (x["when_utc"], x["separation_deg"]))
    return found


def print_sky_events(
    model: SolarSystemModel,
    lat_deg: float,
    lon_deg: float,
    *,
    location_label: str = "",
    scan_days: int = 14,
) -> None:
    from .season_guide import meteor_showers_near

    loc = location_label or ""
    print("=" * 64)
    print(f"天象速览 · {loc}  ·  {model.when.isoformat()}")
    print("=" * 64)
    print("  当前近距离:")
    pairs = find_close_pairs(model, max_sep_deg=6.0)
    if not pairs:
        print("    （无 ≤6° 的行星/月球配对）")
    for p in pairs:
        print(f"    · {p['a_zh']} — {p['b_zh']}  角距 {p['separation_deg']:.1f}°")
    print(f"  未来 {scan_days} 日内合（≤3°，每 12h 采样）:")
    upcoming = scan_conjunctions(model.when, lat_deg, lon_deg, days=scan_days, max_sep_deg=3.0)
    for p in upcoming[:8]:
        print(f"    · {p['when_utc'][:16]}  {p['a_zh']}—{p['b_zh']}  {p['separation_deg']:.1f}°")
    if not upcoming:
        print("    （未检测到，可增大 scan_days 或放宽角距）")
    showers = meteor_showers_near(model.when.date(), window_days=21)
    if showers:
        print("  近期流星雨:")
        for s in showers:
            print(f"    · {s.name_zh} 峰值约 {s.peak_month}/{s.peak_day}")
    print("=" * 64)
