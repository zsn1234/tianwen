"""文献示意内部结构预设（教育用，非精密历元）。"""

from __future__ import annotations

from .star_system_interior import (
    BinaryOrbit,
    StarComponent,
    SystemInterior,
    WideCompanion,
    _orbit_xy,
)


def preset_single(
    system_id: str,
    label_zh: str,
    summary: str,
    *,
    spectral: str = "—",
    mass_solar: float = 1.0,
    color: str = "#FFE566",
    size: float = 14.0,
    planets: tuple[str, ...] = (),
    view_extent_au: float = 8.0,
) -> SystemInterior:
    return SystemInterior(
        system_id=system_id,
        label_zh=label_zh,
        summary=summary,
        components=(
            StarComponent(
                "primary", label_zh, spectral, mass_solar,
                0.0, 0.0, 0.0, color, size,
            ),
        ),
        planets=planets,
        view_extent_au=view_extent_au,
    )


def preset_binary(
    system_id: str,
    label_zh: str,
    summary: str,
    *,
    name_a: str,
    name_b: str,
    spec_a: str,
    spec_b: str,
    mass_a: float,
    mass_b: float,
    semi_au: float,
    ecc: float,
    period_yr: float,
    nu_a: float = 90.0,
    nu_b: float = 270.0,
    color_a: str = "#FFF8E8",
    color_b: str = "#FFCC66",
    view_extent_au: float | None = None,
    planets: tuple[str, ...] = (),
) -> SystemInterior:
    extent = view_extent_au if view_extent_au is not None else max(22.0, semi_au * 1.35)
    return SystemInterior(
        system_id=system_id,
        label_zh=label_zh,
        summary=summary,
        components=(
            StarComponent(
                "a", name_a, spec_a, mass_a,
                *_orbit_xy(semi_au, ecc, nu_a), 0.0, color_a, 14.0,
            ),
            StarComponent(
                "b", name_b, spec_b, mass_b,
                *_orbit_xy(semi_au, ecc, nu_b), 0.0, color_b, 12.0,
            ),
        ),
        binaries=(BinaryOrbit("双星轨道", semi_au, ecc, period_yr, nu_a),),
        planets=planets,
        view_extent_au=extent,
    )


def preset_wide_companion(
    system_id: str,
    label_zh: str,
    summary: str,
    *,
    primary: tuple[str, str, str, float, str],
    wide_name: str,
    wide_spec: str,
    wide_mass: float,
    wide_dist_au: float,
    wide_color: str = "#FF8866",
    view_extent_au: float = 50.0,
    planets: tuple[str, ...] = (),
) -> SystemInterior:
    pname, pspec, pcol, pmass = primary[0], primary[1], primary[2], primary[3]
    return SystemInterior(
        system_id=system_id,
        label_zh=label_zh,
        summary=summary,
        components=(
            StarComponent(
                "primary", pname, pspec, pmass,
                0.0, 0.0, 0.0, pcol, 15.0,
            ),
        ),
        wide=(
            WideCompanion(
                StarComponent(
                    "wide", wide_name, wide_spec, wide_mass,
                    0.0, 0.0, 0.0, wide_color, 11.0,
                    f"距主星约 {wide_dist_au:,.0f} AU（图中缩放）",
                ),
                true_distance_au=wide_dist_au,
            ),
        ),
        planets=planets,
        view_extent_au=view_extent_au,
    )
