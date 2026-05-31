#!/usr/bin/env python3
"""从 NASA / ESA / JPL 等权威源下载天文数据子集到 data/catalog/。"""

from __future__ import annotations

import csv
import io
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from solar_system.catalog_paths import (  # noqa: E402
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

UA = {"User-Agent": "tianwen/1.0 (educational astronomy)"}
TIMEOUT = 180
GAIA_SYNC = "https://gea.esac.esa.int/tap-server/tap/sync"
EXO_TAP = "https://exoplanetarchive.ipac.caltech.edu/TAP/sync"
SBDB = "https://ssd-api.jpl.nasa.gov/sbdb.api"
NHATS = "https://ssd-api.jpl.nasa.gov/nhats.api"

EXO_COLS = (
    "hostname,pl_name,discoverymethod,pl_orbper,pl_rade,pl_bmasse,"
    "pl_eqt,pl_orbsmax,ra,dec,sy_dist,sy_pnum,st_teff,st_mass,tran_flag"
)
DWARF_IDS = ("1", "134340", "136199", "136108", "136472", "225088")


def _get(url: str, timeout: float = TIMEOUT) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  写入 {path.name} ({path.stat().st_size // 1024} KB)")


def fetch_exoplanets(*, sample_only: bool = False) -> int:
    print("系外行星 · NASA Exoplanet Archive (PS, default_flag=1)…")
    where = "default_flag=1"
    if sample_only:
        where += " and sy_dist < 30"
    q = f"select {EXO_COLS} from ps where {where} order by sy_dist"
    url = f"{EXO_TAP}?query={urllib.parse.quote(q)}&format=csv"
    raw = _get(url).decode("utf-8", errors="replace")
    reader = csv.DictReader(io.StringIO(raw))
    records = list(reader)
    payload = {
        "source": "NASA Exoplanet Archive — Planetary Systems (ps), default_flag=1",
        "url": "https://exoplanetarchive.ipac.caltech.edu/",
        "fetched_utc": datetime.now(timezone.utc).isoformat(),
        "query": q,
        "count": len(records),
        "note": "非全宇宙行星档案；仅为档案默认解。候选体见 KOI/TESS 表。",
        "records": records,
    }
    dest = EXOPLANETS_SAMPLE if sample_only else EXOPLANETS_FULL
    _write_json(dest, payload)
    return len(records)


def _gaia_parallax_query(
    *,
    min_parallax_mas: float,
    limit: int | None,
    order: str = "DESC",
) -> str:
    top = f"TOP {int(limit)} " if limit is not None else ""
    return (
        f"SELECT {top}source_id, ra, dec, parallax, parallax_error, "
        "phot_g_mean_mag, bp_rp, radial_velocity, ruwe "
        "FROM gaiadr3.gaia_source "
        f"WHERE parallax > {min_parallax_mas} AND parallax/parallax_error > 5 "
        f"ORDER BY parallax {order}"
    )


def _gaia_tap_records(query: str) -> list[dict]:
    params = urllib.parse.urlencode({
        "REQUEST": "doQuery", "LANG": "ADQL", "FORMAT": "json", "QUERY": query,
    })
    raw = _get(f"{GAIA_SYNC}?{params}")
    votable = json.loads(raw)
    records: list[dict] = []
    if isinstance(votable, dict) and "data" in votable:
        cols = [c["name"] for c in votable.get("metadata", [])]
        for row in votable["data"]:
            rec = dict(zip(cols, row))
            plx = rec.get("parallax")
            if plx and float(plx) > 0:
                rec["distance_pc"] = 1000.0 / float(plx)
                rec["distance_ly"] = rec["distance_pc"] * 3.26156
            records.append(rec)
    return records


def fetch_gaia_nearby(*, limit: int = 80) -> int:
    print(f"邻近恒星 · Gaia DR3 (视差>50 mas, TOP {limit})…")
    query = _gaia_parallax_query(min_parallax_mas=50.0, limit=limit, order="DESC")
    records = _gaia_tap_records(query)
    payload = {
        "source": "ESA Gaia DR3 via TAP",
        "url": "https://gea.esac.esa.int/",
        "fetched_utc": datetime.now(timezone.utc).isoformat(),
        "query": query,
        "count": len(records),
        "note": "20 pc 内亮星子集；未含全部银河系恒星。",
        "records": records,
    }
    dest = NEARBY_STARS_SAMPLE if limit <= 40 else NEARBY_STARS_GAIA
    _write_json(dest, payload)
    if limit <= 40 and not NEARBY_STARS_GAIA.is_file():
        _write_json(NEARBY_STARS_GAIA, payload)
    return len(records)


def fetch_gaia_within_ly(*, max_ly: float = 80.0, limit: int = 2500) -> int:
    """Gaia DR3：距太阳不超过 max_ly 的恒星（按视差阈值筛选）。"""
    max_pc = max_ly / 3.26156
    min_plx = 1000.0 / max_pc
    print(
        f"邻近恒星 · Gaia DR3 (≤{max_ly:.0f} ly, 视差>{min_plx:.2f} mas, TOP {limit})…",
    )
    half = max(500, limit // 2)
    q_near = _gaia_parallax_query(min_parallax_mas=min_plx, limit=half, order="DESC")
    q_far = _gaia_parallax_query(min_parallax_mas=min_plx, limit=half, order="ASC")
    print(f"  近端 TOP {half} + 远端 TOP {half}…")
    near = _gaia_tap_records(q_near)
    far = _gaia_tap_records(q_far)
    seen: set[int] = set()
    records: list[dict] = []
    for rec in near + far:
        sid = rec.get("source_id")
        try:
            key = int(sid) if sid is not None else id(rec)
        except (TypeError, ValueError):
            key = id(rec)
        if key in seen:
            continue
        seen.add(key)
        records.append(rec)
    query = f"{q_near}; {q_far}"
    payload = {
        "source": "ESA Gaia DR3 via TAP",
        "url": "https://gea.esac.esa.int/",
        "fetched_utc": datetime.now(timezone.utc).isoformat(),
        "query": query,
        "count": len(records),
        "max_distance_ly": max_ly,
        "note": f"距太阳 ≤{max_ly:.0f} ly（近端+远端各 {half} 颗，覆盖 {max_ly:.0f} ly 壳层）。",
        "records": records,
    }
    _write_json(NEARBY_STARS_GAIA, payload)
    return len(records)


def fetch_dwarf_planets() -> int:
    print("矮行星 · JPL SBDB…")
    records = []
    for des in DWARF_IDS:
        url = f"{SBDB}?des={des}&phys-par=1&discovery=1"
        try:
            data = json.loads(_get(url, timeout=60))
        except urllib.error.HTTPError:
            continue
        obj = data.get("object", {})
        phys_raw = data.get("phys_par") or []
        phys: dict[str, str] = {}
        if isinstance(phys_raw, list):
            for item in phys_raw:
                if isinstance(item, dict) and item.get("name"):
                    phys[str(item["name"])] = item.get("value")
        elif isinstance(phys_raw, dict):
            phys = {k: str(v) for k, v in phys_raw.items()}
        records.append({
            "des": des,
            "fullname": obj.get("fullname") or obj.get("shortname"),
            "class": obj.get("class"),
            "diameter_km": phys.get("diameter"),
            "H": phys.get("H"),
            "albedo": phys.get("albedo"),
            "GM": phys.get("GM"),
            "density": phys.get("density"),
            "rot_per": phys.get("rot_per"),
        })
        time.sleep(0.35)  # JPL fair-use: one request at a time
    payload = {
        "source": "NASA/JPL Small-Body Database (SBDB)",
        "url": "https://ssd.jpl.nasa.gov/sbdb.cgi",
        "fetched_utc": datetime.now(timezone.utc).isoformat(),
        "count": len(records),
        "note": "IAU 官方认可的 5 颗矮行星 + 候选阋神星同类；不含全部小行星。",
        "records": records,
    }
    _write_json(DWARF_PLANETS_SBDB, payload)
    return len(records)


def fetch_neo_nhats_summary() -> int:
    print("近地天体 · JPL NHATS 摘要…")
    data = json.loads(_get(NHATS, timeout=120))
    rows = data.get("data") or []
    # 取 H 最亮（数值最小）的前 80 条用于展示
    def _h(row: dict) -> float:
        try:
            return float(row.get("h", 99))
        except (TypeError, ValueError):
            return 99.0

    rows_sorted = sorted(rows, key=_h)[:80]
    payload = {
        "source": "NASA/JPL NHATS (accessible NEAs)",
        "url": "https://cneos.jpl.nasa.gov/nhats/",
        "fetched_utc": datetime.now(timezone.utc).isoformat(),
        "total_in_api": data.get("count", len(rows)),
        "stored": len(rows_sorted),
        "note": "仅保存 H 较亮的前 80 条；完整 SBDB 含数百万小天体。",
        "records": rows_sorted,
    }
    _write_json(NEO_NHATS, payload)
    return len(rows_sorted)


def write_universe_stats() -> None:
    payload = {
        "updated_utc": datetime.now(timezone.utc).isoformat(),
        "disclaimer": (
            "不存在覆盖「全宇宙全部星球」的单一资料文件。"
            "天文学数据分散在多个机构数据库中，且持续更新；"
            "本目录仅缓存与观星/太阳系相关的可下载子集。"
        ),
        "domains": [
            {
                "title": "太阳系",
                "lines": [
                    "8 颗行星、5 颗 IAU 矮行星、数百颗卫星、数以亿计小行星与彗星",
                    "轨道与物理参数：JPL SBDB / Horizons / DE421 星历",
                ],
                "references": [
                    "https://solarsystem.nasa.gov/",
                    "https://ssd.jpl.nasa.gov/",
                ],
            },
            {
                "title": "系外行星",
                "lines": [
                    "已确认约 6000+ 颗（档案每日更新），另有大量候选体",
                    "本仓库缓存 PS 表 default_flag=1 的默认解",
                ],
                "references": [
                    "https://exoplanetarchive.ipac.caltech.edu/",
                ],
            },
            {
                "title": "恒星与银河系",
                "lines": [
                    "银河系约千亿–四千亿颗恒星；Gaia 已编目约 18 亿源",
                    "本仓库可缓存 20 pc 内 Gaia 高视差恒星子集",
                ],
                "references": [
                    "https://www.cosmos.esa.int/web/gaia",
                ],
            },
            {
                "title": "宇宙尺度",
                "lines": [
                    "可观测宇宙直径约 930 亿光年；星系约 2 万亿个",
                    "绝大多数遥远天体仅有位置、红移、亮度等基础参数",
                ],
                "references": [
                    "https://science.nasa.gov/universe/",
                ],
            },
        ],
    }
    _write_json(UNIVERSE_STATS, payload)


def write_manifest(sources: list[dict]) -> None:
    _write_json(MANIFEST, {
        "last_fetch_utc": datetime.now(timezone.utc).isoformat(),
        "sources": sources,
        "commands": [
            "python scripts/fetch_catalog_data.py",
            "python scripts/fetch_catalog_data.py --sample-only",
            "python tianwen.py data fetch",
        ],
    })


def main() -> None:
    import argparse

    p = argparse.ArgumentParser(description="下载外部天文数据到 data/catalog/")
    p.add_argument("--sample-only", action="store_true", help="仅下载小样本（适合测试/离线演示）")
    p.add_argument("--skip-exo", action="store_true")
    p.add_argument("--skip-gaia", action="store_true")
    p.add_argument("--skip-sbdb", action="store_true")
    p.add_argument("--skip-neo", action="store_true")
    p.add_argument(
        "--within-ly",
        type=float,
        default=None,
        metavar="LY",
        help="按距离下载 Gaia 邻近星（默认 80 光年；如 100 表示 100 光年内）",
    )
    p.add_argument(
        "--gaia-limit",
        type=int,
        default=2500,
        help="Gaia 记录上限（--within-ly 时建议 2000–5000）",
    )
    args = p.parse_args()

    CATALOG_DIR.mkdir(parents=True, exist_ok=True)
    sources: list[dict] = []

    write_universe_stats()
    sources.append({"name": "universe_stats", "records": 1})

    if not args.skip_exo:
        n = fetch_exoplanets(sample_only=args.sample_only)
        sources.append({"name": "exoplanets_ps", "records": n})

    if not args.skip_gaia:
        max_ly = float(args.within_ly) if args.within_ly is not None else 80.0
        if args.sample_only:
            max_ly = min(max_ly, 30.0)
        limit = 80 if args.sample_only else max(500, args.gaia_limit)
        n = fetch_gaia_within_ly(max_ly=max_ly, limit=limit)
        sources.append({"name": "nearby_stars_gaia", "records": n, "max_ly": max_ly})

    if not args.skip_sbdb:
        n = fetch_dwarf_planets()
        sources.append({"name": "dwarf_planets_sbdb", "records": n})

    if not args.skip_neo:
        n = fetch_neo_nhats_summary()
        sources.append({"name": "neo_nhats_summary", "records": n})

    write_manifest(sources)
    print("完成。运行 python tianwen.py sky --data-status 查看缓存。")


if __name__ == "__main__":
    main()
