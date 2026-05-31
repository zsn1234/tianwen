"""距太阳最近 40 个恒星系统种子（与文献内部图 catalog 对应）。"""

from __future__ import annotations

from typing import Any

from .star_system_interior import get_interior

# (system_id, 中文名, 距离 ly, RA°, Dec°)
_TOP40: tuple[tuple[str, str, float, float, float], ...] = (
    ("proxima_cen", "比邻星", 4.246, 217.429, -62.679),
    ("alf_cen", "半人马座 α", 4.367, 219.901, -60.836),
    ("barnard_star", "巴纳德星", 5.962, 269.454, 4.668),
    ("lalande_21185", "拉兰德 21185", 6.502, 165.095, -5.933),
    ("luhman_16", "卢曼 16", 6.590, 162.331, -21.030),
    ("wolf_359", "沃尔夫 359", 7.856, 164.121, 7.003),
    ("sirius", "天狼星", 8.709, 101.287, -16.716),
    ("luyten_726", "鲁坦 726-8", 8.724, 37.833, 5.852),
    ("ross_154", "罗斯 154", 9.706, 281.379, -23.835),
    ("ross_248", "罗斯 248", 10.306, 354.530, 44.968),
    ("eps_eri", "波江座 ε", 10.522, 53.233, -9.650),
    ("lacaille_9352", "拉卡伊 9352", 10.694, 346.220, -34.840),
    ("ross_128", "罗斯 128", 11.007, 176.910, 0.804),
    ("ez_aqr", "宝瓶座 EZ", 11.270, 331.794, -16.950),
    ("61_cyg", "天鹅座 61", 11.403, 316.127, 38.749),
    ("procyon", "南河三", 11.464, 114.825, 5.225),
    ("struve_2398", "斯特鲁维 2398", 11.491, 69.800, 56.300),
    ("groombridge_34", "格罗姆布里奇 34", 11.620, 0.304, 44.019),
    ("dx_cnc", "巨蟹座 DX", 11.830, 128.700, 26.800),
    ("eps_ind", "印第安座 ε", 11.867, 330.794, -56.785),
    ("tau_cet", "鲸鱼座 τ", 11.905, 26.017, -15.937),
    ("luyten_star", "鲁坦星", 12.364, 49.000, -12.000),
    ("teegarden", "蒂加登星", 12.497, 43.000, 17.000),
    ("kapteyn", "卡普坦星", 12.830, 77.000, -45.000),
    ("lacaille_8760", "拉卡伊 8760", 12.950, 346.000, -34.000),
    ("kruger_60", "克吕格 60", 13.070, 177.000, 57.000),
    ("gliese_412", "格利泽 412", 11.984, 186.450, 59.350),
    ("yz_cet", "鲸鱼座 YZ", 12.120, 28.000, -17.000),
    ("wolf_1061", "沃尔夫 1061", 14.050, 165.000, -12.000),
    ("gj_674", "格利泽 674", 14.640, 262.000, -39.000),
    ("gj_687", "格利泽 687", 14.840, 280.000, -60.000),
    ("gj_649", "格利泽 649", 15.100, 17.000, 59.000),
    ("ad_leo", "狮子座 AD", 16.000, 154.000, 20.000),
    ("gj_1002", "格利泽 1002", 16.700, 40.000, 10.000),
    ("gj_436", "格利泽 436", 16.300, 176.000, 17.000),
    ("gj_876", "格利泽 876", 15.240, 343.000, -14.000),
    ("gj_832", "格利泽 832", 16.200, 315.000, -49.000),
    ("gj_581", "格利泽 581", 20.340, 229.729, -7.772),
    ("hd_219134", "HD 219134", 21.250, 350.000, 57.000),
    ("lalande_466", "拉兰德 466", 14.200, 165.000, 5.000),
)


def seed_system_entries() -> list[dict[str, Any]]:
    """转为与 cluster_star_systems 兼容的系统条目。"""
    out: list[dict[str, Any]] = []
    for sid, label, dist, ra, dec in _TOP40:
        member = {
            "name_zh": label,
            "system_label": label,
            "ra": ra,
            "dec": dec,
            "distance_ly": dist,
            "parallax": 1000.0 / (dist / 3.26156) if dist > 0 else 0,
            "_named": True,
            "_host_key": sid,
            "planet_count": 0,
            "planet_names": [],
        }
        has_cat = get_interior(sid) is not None
        out.append({
            "system_id": sid,
            "system_label": label,
            "has_interior": has_cat,
            "distance_ly": dist,
            "ra": ra,
            "dec": dec,
            "phot_g_mean_mag": None,
            "member_count": 1,
            "star_names": [label],
            "planet_count": 0,
            "planet_names": [],
            "members": [member],
            "_named": True,
            "_uid": f"sys_{sid}",
        })
    return out


def _merge_gaia_into_seed(
    seed: dict[str, Any],
    gaia: dict[str, Any],
) -> dict[str, Any]:
    """用 Gaia 聚类结果丰富种子条目（保留种子 id 与文献内部图）。"""
    out = dict(seed)
    for key in ("ra", "dec", "distance_ly", "phot_g_mean_mag"):
        if gaia.get(key) is not None:
            out[key] = gaia[key]
    if int(gaia.get("member_count") or 0) > int(out.get("member_count") or 0):
        out["member_count"] = gaia["member_count"]
        out["members"] = gaia.get("members") or out.get("members")
        out["star_names"] = gaia.get("star_names") or out.get("star_names")
    pl_n = int(gaia.get("planet_count") or 0)
    if pl_n > int(out.get("planet_count") or 0):
        out["planet_count"] = pl_n
        out["planet_names"] = gaia.get("planet_names") or []
    out["has_interior"] = bool(seed.get("has_interior")) or get_interior(str(seed["system_id"])) is not None
    return out


def merge_top40_systems(systems: list[dict[str, Any]], *, max_ly: float) -> list[dict[str, Any]]:
    """以 TOP40 种子为主表，Gaia 仅作坐标/成员补充。"""
    gaia_by_id = {
        str(s["system_id"]): s
        for s in systems
        if float(s["distance_ly"]) <= max_ly + 0.01
    }
    merged: list[dict[str, Any]] = []
    for seed in seed_system_entries():
        if float(seed["distance_ly"]) > max_ly + 0.01:
            continue
        sid = str(seed["system_id"])
        if sid in gaia_by_id:
            merged.append(_merge_gaia_into_seed(seed, gaia_by_id[sid]))
        else:
            merged.append(seed)
    return merged
