"""邻近恒星：优先 Gaia 缓存，回退静态表；恒星/系统中文名解析。"""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Any

from .catalog_paths import NEARBY_STARS_GAIA, NEARBY_STARS_SAMPLE
from .cosmic import NEARBY_STARS, NearbyStar
from .data_catalog import _read_json

# Gaia source_id → 中文俗名
_GAIA_NAMES: dict[int, str] = {
    5853498713190525696: "比邻星",
    4472832130942575872: "巴纳德星",
    6769872444394590592: "天狼星 A",
    3864972938605115520: "天狼星 B",
    4966600876081748480: "南门二 A",
    5407117173352639232: "南门二 B",
    2583496314078099072: "沃尔夫 359",
    137540020680655616: "拉兰德 21185",
    2503464271862287104: "罗斯 154",
    1166315075262226688: "罗斯 248",
    435349600377493760: "波江座 ε",
    606481213712524032: "天仓五",
    729698805876975872: "罗斯 128",
    3026162059270037760: "格利泽 581",
}

# NASA 系外行星宿主 → 中文（常见邻近星）
_HOSTNAME_ZH: dict[str, str] = {
    "Proxima Cen": "比邻星",
    "alf Cen": "半人马座 α",
    "alf CMa": "天狼星",
    "eps Eri": "波江座 ε",
    "GJ 581": "格利泽 581",
    "GJ 876": "格利泽 876",
    "GJ 436": "格利泽 436",
    "GJ 667 C": "格利泽 667 C",
    "GJ 674": "格利泽 674",
    "GJ 832": "格利泽 832",
    "GJ 1132": "格利泽 1132",
    "GJ 1214": "格利泽 1214",
    "GJ 176": "格利泽 176",
    "GJ 205": "罗斯 248",
    "GJ 229": "拉兰德 21185",
    "GJ 273": "鲸鱼座 UV",
    "GJ 317": "格利泽 317",
    "GJ 3293": "格利泽 3293",
    "GJ 3388": "格利泽 3388",
    "GJ 3470": "格利泽 3470",
    "GJ 357": "格利泽 357",
    "GJ 3942": "格利泽 3942",
    "GJ 411": "格利泽 411",
    "GJ 422": "格利泽 422",
    "GJ 433": "格利泽 433",
    "GJ 486": "格利泽 486",
    "GJ 649": "格利泽 649",
    "GJ 676 A": "格利泽 676 A",
    "GJ 687": "格利泽 687",
    "GJ 699": "巴纳德星",
    "GJ 729": "天仓五",
    "GJ 754": "格利泽 754",
    "GJ 785": "格利泽 785",
    "GJ 832": "格利泽 832",
    "GJ 849": "格利泽 849",
    "GJ 86": "格利泽 86",
    "GJ 887": "格利泽 887",
    "HIP 65": "天狼星",
    "tau Cet": "鲸鱼座 τ",
    "Wolf 1061": "沃尔夫 1061",
    "Wolf 1069": "沃尔夫 1069",
    "YZ Cet": "鲸鱼座 YZ",
}


def _bundle_path(*, allow_sample: bool = True):
    if NEARBY_STARS_GAIA.is_file():
        return NEARBY_STARS_GAIA
    if allow_sample and NEARBY_STARS_SAMPLE.is_file():
        return NEARBY_STARS_SAMPLE
    return None


def catalog_note() -> str:
    import json

    path = _bundle_path()
    if not path or not path.is_file():
        return ""
    try:
        return str(json.loads(path.read_text(encoding="utf-8")).get("note", ""))
    except json.JSONDecodeError:
        return ""


def _angular_sep_deg(ra1: float, dec1: float, ra2: float, dec2: float) -> float:
    r1, d1 = math.radians(ra1), math.radians(dec1)
    r2, d2 = math.radians(ra2), math.radians(dec2)
    cos_d = math.sin(d1) * math.sin(d2) + math.cos(d1) * math.cos(d2) * math.cos(r1 - r2)
    cos_d = max(-1.0, min(1.0, cos_d))
    return math.degrees(math.acos(cos_d))


@lru_cache(maxsize=1)
def _exoplanet_host_entries() -> list[dict[str, Any]]:
    try:
        from .exoplanets import load_exoplanet_records
    except ImportError:
        return []
    by_host: dict[str, dict[str, Any]] = {}
    for r in load_exoplanet_records():
        dist_ly = r.get("sy_dist_ly")
        ra, dec = r.get("ra_deg"), r.get("dec_deg")
        host = (r.get("hostname") or "").strip()
        if not host or dist_ly is None or ra is None or dec is None:
            continue
        if float(dist_ly) > 80.0:
            continue
        ent = by_host.setdefault(
            host,
            {
                "hostname": host,
                "ra_deg": float(ra),
                "dec_deg": float(dec),
                "distance_ly": float(dist_ly),
                "planet_count": 0,
                "planet_names": [],
            },
        )
        ent["planet_count"] += 1
        pl = r.get("pl_name")
        if pl and pl not in ent["planet_names"]:
            ent["planet_names"].append(str(pl))
    return list(by_host.values())


def _match_exoplanet_host(
    ra_deg: float, dec_deg: float, distance_ly: float,
    *, sep_deg: float = 0.12, dist_frac: float = 0.25,
) -> dict[str, Any] | None:
    best: dict[str, Any] | None = None
    best_score = 1e9
    for ent in _exoplanet_host_entries():
        sep = _angular_sep_deg(ra_deg, dec_deg, ent["ra_deg"], ent["dec_deg"])
        if sep > sep_deg:
            continue
        d_ref = float(ent["distance_ly"])
        if d_ref > 0 and abs(distance_ly - d_ref) / d_ref > dist_frac:
            continue
        score = sep + abs(distance_ly - d_ref) * 0.01
        if score < best_score:
            best_score = score
            best = ent
    return best


def _match_static_nearby(
    ra_deg: float, dec_deg: float, distance_ly: float,
    *, sep_deg: float = 0.15, dist_frac: float = 0.2,
) -> str | None:
    for star in NEARBY_STARS:
        sep = _angular_sep_deg(ra_deg, dec_deg, star.ra_deg, star.dec_deg)
        if sep > sep_deg:
            continue
        if star.distance_ly > 0 and abs(distance_ly - star.distance_ly) / star.distance_ly > dist_frac:
            continue
        return star.name_zh
    return None


def _hostname_zh(hostname: str) -> str:
    h = hostname.strip()
    if h in _HOSTNAME_ZH:
        return _HOSTNAME_ZH[h]
    for key, zh in _HOSTNAME_ZH.items():
        if key.lower() == h.lower():
            return zh
    return h


def enrich_nearby_star_record(record: dict[str, Any]) -> dict[str, Any]:
    """为 Gaia 记录附加 name_zh、system_label、has_planets 等显示字段。"""
    rec = dict(record)
    try:
        ra = float(rec["ra"])
        dec = float(rec["dec"])
    except (KeyError, TypeError, ValueError):
        rec["name_zh"] = "未知恒星"
        rec["system_label"] = rec["name_zh"]
        return rec

    plx = rec.get("parallax")
    if rec.get("distance_ly") is not None:
        dist_ly = float(rec["distance_ly"])
    elif plx:
        dist_ly = 1000.0 / float(plx) * 3.26156
    else:
        dist_ly = 0.0
    rec["distance_ly"] = dist_ly

    name: str | None = None
    sid = rec.get("source_id")
    if sid is not None:
        try:
            name = _GAIA_NAMES.get(int(sid))
        except (TypeError, ValueError):
            pass
    if not name:
        name = _match_static_nearby(ra, dec, dist_ly)

    host_ent = _match_exoplanet_host(ra, dec, dist_ly)
    system_label = ""
    planet_count = 0
    if host_ent:
        rec["_host_key"] = str(host_ent["hostname"])
        planet_count = int(host_ent.get("planet_count", 0))
        host_zh = _hostname_zh(str(host_ent["hostname"]))
        if name and name != host_zh and host_zh not in name:
            system_label = f"{host_zh} 恒星系统"
        elif planet_count > 0:
            system_label = f"{host_zh} 恒星系统"
            name = name or host_zh
        else:
            name = name or host_zh

    if not name:
        gmag = rec.get("phot_g_mean_mag")
        try:
            g = float(gmag)
            name = f"恒星 G={g:.1f}"
        except (TypeError, ValueError):
            sid_s = str(sid)[-6:] if sid is not None else "?"
            name = f"Gaia …{sid_s}"

    if not system_label:
        system_label = f"{name} 恒星系统" if planet_count > 0 else name

    rec["name_zh"] = name
    rec["system_label"] = system_label
    rec["planet_count"] = planet_count
    if host_ent and host_ent.get("planet_names"):
        rec["planet_names"] = list(host_ent["planet_names"][:8])
    else:
        rec["planet_names"] = []
    rec["_named"] = not (
        str(name).startswith("恒星 G=")
        or str(name).startswith("Gaia")
    )
    return rec


def gaia_display_name(record: dict[str, Any]) -> str:
    if record.get("system_label"):
        return str(record["system_label"])
    if record.get("name_zh"):
        return str(record["name_zh"])
    return enrich_nearby_star_record(record)["system_label"]


def load_gaia_nearby_records(*, allow_sample: bool = True) -> list[dict[str, Any]]:
    path = _bundle_path(allow_sample=allow_sample)
    if not path:
        return []
    data = _read_json(path)
    if not data:
        return []
    return list(data.get("records", []))


def nearby_stars_for_display() -> tuple[NearbyStar, ...]:
    rows = load_gaia_nearby_records()
    if not rows:
        return NEARBY_STARS
    out: list[NearbyStar] = []
    for r in rows:
        plx = r.get("parallax")
        if not plx:
            continue
        try:
            dist_pc = 1000.0 / float(plx)
        except (TypeError, ValueError):
            continue
        dist_ly = dist_pc * 3.26156
        er = enrich_nearby_star_record({**r, "distance_ly": dist_ly})
        try:
            ra = float(er["ra"])
            dec = float(er["dec"])
        except (KeyError, TypeError, ValueError):
            continue
        out.append(NearbyStar(str(er["name_zh"]), dist_ly, ra, dec))
    out.sort(key=lambda s: s.distance_ly)
    return tuple(out) if out else NEARBY_STARS


def print_nearby_stars_table(*, limit: int = 25) -> list[dict[str, Any]]:
    rows = load_gaia_nearby_records()
    print("=" * 68)
    print("邻近恒星（Gaia DR3）")
    if not rows:
        print("  无缓存；使用内置静态表或运行 fetch_catalog_data.py")
        for s in NEARBY_STARS[:limit]:
            print(f"  {s.name_zh:<16} {s.distance_ly:6.3f} ly  RA {s.ra_deg:.2f}° Dec {s.dec_deg:.2f}°")
        print("=" * 68)
        return []
    print(f"  记录: {len(rows)} 条（按距离排序展示前 {limit}）")
    print("-" * 68)
    enriched = [enrich_nearby_star_record(r) for r in rows]
    enriched.sort(key=lambda r: float(r.get("distance_ly", 1e9)))
    table: list[dict[str, Any]] = []
    for er in enriched[:limit]:
        dist_ly = float(er["distance_ly"])
        name = er.get("system_label") or er.get("name_zh")
        gmag = er.get("phot_g_mean_mag", "—")
        print(
            f"  {str(name):<20} {dist_ly:6.3f} ly  G={gmag}  "
            f"RA {float(er['ra']):7.2f}° Dec {float(er['dec']):6.2f}°"
        )
        table.append({
            "name_zh": name,
            "distance_ly": round(dist_ly, 3),
            "ra_deg": float(er["ra"]),
            "dec_deg": float(er["dec"]),
            "phot_g_mean_mag": gmag,
            "source_id": er.get("source_id"),
        })
    print("=" * 68)
    return table
