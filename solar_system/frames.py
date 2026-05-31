"""坐标系变换：日心 ↔ 地心（黄道 J2000）。"""

from __future__ import annotations

from typing import Literal

Frame = Literal["heliocentric", "geocentric"]


def _dist(x: float, y: float, z: float) -> float:
    return (x * x + y * y + z * z) ** 0.5


def transform_positions(
    positions: list,
    frame: Frame,
    *,
    origin_id: str = "earth",
) -> list:
    """将日心坐标转为指定参考系。"""
    from .model import BodyPosition

    if frame == "heliocentric":
        return list(positions)

    origin = next((p for p in positions if p.name == origin_id), None)
    if origin is None or origin.distance_au != origin.distance_au:
        return list(positions)

    ox, oy, oz = origin.x_au, origin.y_au, origin.z_au
    out: list[BodyPosition] = []
    for p in positions:
        x, y, z = p.x_au - ox, p.y_au - oy, p.z_au - oz
        out.append(
            BodyPosition(
                name=p.name,
                name_zh=p.name_zh,
                x_au=x,
                y_au=y,
                z_au=z,
                distance_au=_dist(x, y, z),
                name_en=p.name_en,
                body_type=p.body_type,
                parent_id=p.parent_id,
                diameter_km=p.diameter_km,
                orbital_period_days=p.orbital_period_days,
                mass_kg=p.mass_kg,
                color=p.color,
                has_rings=p.has_rings,
                ring_tilt_deg=p.ring_tilt_deg,
                description=p.description,
            )
        )
    return out


def transform_trajectory(
    traj: dict[str, list[tuple[float, float, float]] | object],
    earth_traj: list[tuple[float, float, float]],
    frame: Frame,
) -> dict[str, object]:
    """将预计算轨迹转为地心（与 traj 同结构，值为 ndarray 或列表）。"""
    if frame == "heliocentric":
        return traj

    import numpy as np

    out: dict[str, np.ndarray] = {}
    earth = np.asarray(earth_traj)
    for name, pts in traj.items():
        arr = np.asarray(pts)
        if name == "earth":
            out[name] = np.zeros_like(arr)
            continue
        out[name] = arr - earth
    return out
