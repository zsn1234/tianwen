"""外部天文数据目录路径（NASA / ESA / JPL 等下载缓存）。"""

from __future__ import annotations

from pathlib import Path

CATALOG_DIR = Path(__file__).resolve().parent.parent / "data" / "catalog"
_PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _resolve_csv(name: str) -> Path:
    for base in (CATALOG_DIR, _PROJECT_ROOT):
        p = base / name
        if p.is_file():
            return p
    return CATALOG_DIR / name


BODIES_CSV = _resolve_csv("bodies.csv")
MOONS_CSV = _resolve_csv("moons.csv")
KEPLER_ELEMENTS_CSV = _resolve_csv("kepler_elements.csv")
RINGS_AND_ZONES_CSV = _resolve_csv("rings_and_zones.csv")
CSV_CATALOG_DIR = BODIES_CSV.parent

EXOPLANETS_FULL = CATALOG_DIR / "exoplanets_ps.json"
EXOPLANETS_SAMPLE = CATALOG_DIR / "exoplanets_sample.json"
NEARBY_STARS_GAIA = CATALOG_DIR / "nearby_stars_gaia.json"
NEARBY_STARS_SAMPLE = CATALOG_DIR / "nearby_stars_sample.json"
DWARF_PLANETS_SBDB = CATALOG_DIR / "dwarf_planets_sbdb.json"
NEO_NHATS = CATALOG_DIR / "neo_nhats_summary.json"
MANIFEST = CATALOG_DIR / "manifest.json"
UNIVERSE_STATS = CATALOG_DIR / "universe_stats.json"
