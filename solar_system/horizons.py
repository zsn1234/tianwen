"""
NASA JPL Horizons 在线查询（可选，需网络）。
失败时返回 None，由调用方回退到本地开普勒近似。
"""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone

HORIZONS_URL = "https://ssd.jpl.nasa.gov/api/horizons.api"


def fetch_helio_ecliptic_au(
    target: str,
    when: datetime,
    *,
    timeout: float = 20.0,
) -> tuple[float, float, float] | None:
    """
    查询 Horizons 日心黄道直角坐标 (AU)。
    target: Horizons 名称，如 '499' (冥王星), '1' (水星)
    """
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    else:
        when = when.astimezone(timezone.utc)
    t = when.strftime("%Y-%m-%d %H:%M:%S")

    params = {
        "format": "json",
        "COMMAND": f"'{target}'",
        "OBJ_DATA": "'NO'",
        "MAKE_EPHEM": "'YES'",
        "EPHEM_TYPE": "'VECTORS'",
        "CENTER": "'@sun'",
        "REF_PLANE": "'ECLIPTIC'",
        "REF_SYSTEM": "'J2000'",
        "VEC_TABLE": "'2'",
        "VEC_LABELS": "'NO'",
        "VEC_CORR": "'NONE'",
        "OUT_UNITS": "'AU-D'",
        "START_TIME": f"'{t}'",
        "STOP_TIME": f"'{t}'",
        "STEP_SIZE": "'1 d'",
        "CSV_FORMAT": "'NO'",
    }
    url = HORIZONS_URL + "?" + urllib.parse.urlencode(params)
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        block = data.get("result", "")
        for line in block.splitlines():
            parts = line.split(",")
            if len(parts) >= 4 and parts[0].strip().replace(".", "").isdigit():
                return float(parts[1]), float(parts[2]), float(parts[3])
        return None
    except Exception:
        return None
