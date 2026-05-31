"""行星目视与小型望远镜观测要点。"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .observe import build_observation_rows
from .sky_chart import SKY_PLANET_IDS, add_rise_set

if TYPE_CHECKING:
    from .model import SolarSystemModel

PLANET_TIPS: dict[str, str] = {
    "mercury": "距日最近，仅昏曙见；高倍望远镜可见盈亏",
    "venus": "最亮行星；盈亏明显，大气折射呈月牙",
    "mars": "大距前后最佳；表面极冠与暗斑需稳定视宁",
    "jupiter": "云带与伽利略卫星；双筒可见四卫",
    "saturn": "环系标志；小型望远镜可见土卫六",
    "uranus": "肉眼极难；双筒可辨淡绿圆盘",
    "neptune": "需望远镜；视半径小，定位靠邻近恒星",
    "pluto": "仅大望远镜摄影；本程序为示意位置",
    "moon": "月面环形山与「海」；新月前后赏地球照",
}


def planetary_observation_rows(
    model: SolarSystemModel,
    lat_deg: float,
    lon_deg: float,
) -> list[dict]:
    rows = build_observation_rows(model.get_positions(), min_elongation=0.0)
    rows = [r for r in rows if r["id"] in SKY_PLANET_IDS and r["id"] != "earth"]
    return add_rise_set(rows, model.when, lat_deg, lon_deg)


def print_planetary_guide(
    model: SolarSystemModel,
    lat_deg: float,
    lon_deg: float,
    *,
    location_label: str = "",
    min_alt: float = 10.0,
) -> list[dict]:
    rows = planetary_observation_rows(model, lat_deg, lon_deg)
    visible = [r for r in rows if r.get("altitude_deg", -90) >= min_alt]
    visible.sort(key=lambda r: -r.get("altitude_deg", 0))
    loc = location_label or ""
    print("=" * 72)
    print(f"行星观测指南 · {loc}  ·  {model.when.isoformat()}")
    print("=" * 72)
    if not visible:
        print("  当前无行星高于地平 10°，请查看升落表择时。")
    for r in visible:
        tip = PLANET_TIPS.get(r["id"], "")
        phase = ""
        elong = r.get("elongation_deg", 0)
        if r["id"] in ("mercury", "venus") and elong == elong:
            phase = "（内行星，距日角距 {:.0f}°）".format(elong)
        elif r["id"] == "mars" and elong > 150:
            phase = "（接近冲日，较亮）"
        print(
            f"  {r['name_zh']:<6} 高度 {r.get('altitude_deg', 0):5.1f}°  "
            f"距日 {elong:5.1f}°  {phase}"
        )
        if tip:
            print(f"         → {tip}")
    print("=" * 72)
    return visible
