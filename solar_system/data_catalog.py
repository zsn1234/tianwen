"""加载与展示外部天文数据缓存（非全宇宙完整档案）。"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .catalog_paths import (
    CATALOG_DIR,
    DWARF_PLANETS_SBDB,
    EXOPLANETS_FULL,
    EXOPLANETS_SAMPLE,
    MANIFEST,
    NEO_NHATS,
    NEARBY_STARS_GAIA,
    NEARBY_STARS_SAMPLE,
    UNIVERSE_STATS,
)

CatalogKey = str


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def _file_meta(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {"path": str(path.name), "present": False}
    st = path.stat()
    return {
        "path": path.name,
        "present": True,
        "bytes": st.st_size,
        "modified_utc": datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat(),
    }


def catalog_status() -> dict[str, Any]:
    """各数据文件是否已下载及体积。"""
    files = {
        "exoplanets_ps": _file_meta(EXOPLANETS_FULL),
        "exoplanets_sample": _file_meta(EXOPLANETS_SAMPLE),
        "nearby_stars_gaia": _file_meta(NEARBY_STARS_GAIA),
        "nearby_stars_sample": _file_meta(NEARBY_STARS_SAMPLE),
        "dwarf_planets_sbdb": _file_meta(DWARF_PLANETS_SBDB),
        "neo_nhats_summary": _file_meta(NEO_NHATS),
        "universe_stats": _file_meta(UNIVERSE_STATS),
        "manifest": _file_meta(MANIFEST),
    }
    manifest = _read_json(MANIFEST) or {}
    return {
        "catalog_dir": str(CATALOG_DIR),
        "files": files,
        "manifest": manifest,
        "has_full_exoplanets": EXOPLANETS_FULL.is_file(),
        "has_gaia_stars": NEARBY_STARS_GAIA.is_file(),
    }


def print_catalog_status() -> None:
    st = catalog_status()
    print("=" * 68)
    print("天问 · 外部数据缓存状态")
    print(f"目录: {st['catalog_dir']}")
    print("说明: 无「全宇宙星球完整档案」；以下为权威库的可下载子集。")
    print("-" * 68)
    for key, meta in st["files"].items():
        if meta["present"]:
            kb = meta["bytes"] / 1024
            print(f"  ✓ {meta['path']:<28} {kb:8.1f} KB  {meta['modified_utc'][:19]}")
        else:
            print(f"  · {meta['path']:<28} （未下载）")
    m = st.get("manifest") or {}
    if m.get("last_fetch_utc"):
        print("-" * 68)
        print(f"  上次采集: {m['last_fetch_utc']}")
        for src in m.get("sources", []):
            print(f"    · {src.get('name', '?')}: {src.get('records', '?')} 条")
    if not st["has_full_exoplanets"]:
        print("-" * 68)
        print("  提示: python scripts/fetch_catalog_data.py  或  python tianwen.py data fetch")
    print("=" * 68)


def load_universe_stats() -> dict[str, Any]:
    data = _read_json(UNIVERSE_STATS)
    return data if data else {}


def print_universe_context() -> None:
    """打印可观测宇宙尺度说明（静态参考值 + 数据源链接）。"""
    u = load_universe_stats()
    print("=" * 68)
    print("宇宙天体数据尺度说明（天问）")
    print("=" * 68)
    if u.get("disclaimer"):
        print(u["disclaimer"])
        print()
    for block in u.get("domains", []):
        title = block.get("title", "")
        print(f"【{title}】")
        for line in block.get("lines", []):
            print(f"  · {line}")
        refs = block.get("references", [])
        if refs:
            print("  参考:")
            for r in refs:
                print(f"    - {r}")
        print()
    print("本软件仅缓存可下载子集；新发现每日更新，请定期运行 data fetch。")
    print("=" * 68)
