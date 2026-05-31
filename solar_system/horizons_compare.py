"""本地开普勒 vs NASA Horizons 位置对比（供 CLI / Streamlit）。"""

from __future__ import annotations

from datetime import datetime, timezone

from .horizons import fetch_helio_ecliptic_au
from .model_cache import get_model

HORIZONS_IDS: dict[str, str] = {
    "mercury": "199",
    "venus": "299",
    "mars": "499",
    "jupiter": "599",
    "saturn": "699",
    "uranus": "799",
    "neptune": "899",
    "pluto": "999",
}


def _dist_au(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2) ** 0.5


def compare_planets_to_horizons(
    when: datetime | None = None,
    *,
    tolerance_au: float = 0.05,
) -> list[dict]:
    """返回每颗行星的对比行；Horizons 失败时含 error 字段。"""
    if when is None:
        when = datetime.now(timezone.utc)
    model = get_model(when, frame="heliocentric", prefer_high_precision=False)
    rows: list[dict] = []
    for body_id, hz_id in HORIZONS_IDS.items():
        try:
            local = model.get_body(body_id)
            local_xyz = (local.x_au, local.y_au, local.z_au)
        except KeyError:
            continue
        remote = fetch_helio_ecliptic_au(hz_id, when)
        row: dict = {
            "body": body_id,
            "body_zh": local.name_zh,
            "horizons_id": hz_id,
            "engine": model.engine,
        }
        if remote is None:
            row["error"] = "horizons_failed"
            rows.append(row)
            continue
        err = _dist_au(local_xyz, remote)
        row["delta_au"] = round(err, 6)
        row["ok"] = err <= tolerance_au
        rows.append(row)
    return rows
