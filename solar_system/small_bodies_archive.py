"""小天体档案缓存（矮行星 SBDB、NHATS 近地天体摘要）。"""

from __future__ import annotations

from .catalog_paths import DWARF_PLANETS_SBDB, NEO_NHATS
from .data_catalog import _read_json


def load_dwarf_planets() -> list[dict]:
    data = _read_json(DWARF_PLANETS_SBDB)
    return list(data.get("records", [])) if data else []


def load_neo_summary() -> tuple[int, list[dict]]:
    data = _read_json(NEO_NHATS)
    if not data:
        return 0, []
    total = int(data.get("total_in_api", data.get("stored", 0)))
    return total, list(data.get("records", []))


def print_small_bodies_archive() -> None:
    dwarfs = load_dwarf_planets()
    neo_total, neo_rows = load_neo_summary()
    print("=" * 68)
    print("小天体档案（JPL SBDB / NHATS 缓存）")
    print("=" * 68)
    print("  IAU 矮行星与同类（SBDB）:")
    if not dwarfs:
        print("    （未下载）")
    else:
        for r in dwarfs:
            d = r.get("diameter_km") or "—"
            print(f"    {r.get('fullname', r.get('des')):<28} 直径 {d} km")
    print(f"  NHATS 近地天体: 档案约 {neo_total} 个可访问 NEA；本地摘要 {len(neo_rows)} 条")
    if neo_rows:
        print("  最亮若干（按 H）:")
        for r in neo_rows[:8]:
            print(f"    {r.get('fullname', r.get('des')):<30} H={r.get('h', '?')}")
    print("  注: 小行星总数达百万级，无单一「全部小行星」文件。")
    print("=" * 68)
