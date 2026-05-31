"""各可视化视图包含的天体集合。"""

from __future__ import annotations

from .catalog import BodyRecord, all_bodies

# 全览动画中不逐帧积分（仍显示瞬时位置）的远日/小天体
STATIC_ONLY_IDS = frozenset({
    "sedna", "eris", "gonggong", "haumea", "makemake", "quaoar", "orcus",
    "ixion", "varuna", "salacia",
})

KUIPER_DWARF_IDS = frozenset({
    "pluto", "charon", "nix", "hydra", "styx", "kerberos",
    "haumea", "makemake", "makemake_moon", "eris",
    "quaoar", "orcus", "gonggong", "ixion", "varuna", "salacia", "sedna",
    "arrokoth", "varda",
})

GIANT_PLANET_IDS = frozenset({"jupiter", "saturn", "uranus", "neptune"})

BELT_INNER_AU = 1.75
BELT_OUTER_AU = 4.2


def _children_map() -> dict[str | None, list[BodyRecord]]:
    m: dict[str | None, list[BodyRecord]] = {}
    for r in all_bodies():
        m.setdefault(r.parent_id, []).append(r)
    return m


def collect_descendants(root_ids: frozenset[str] | set[str]) -> frozenset[str]:
    """收集根天体及其全部卫星（递归）。"""
    children = _children_map()
    out: set[str] = set()

    def walk(bid: str) -> None:
        if bid in out:
            return
        out.add(bid)
        for child in children.get(bid, []):
            walk(child.id)

    for rid in root_ids:
        walk(rid)
    return frozenset(out)


def belt_body_ids() -> frozenset[str]:
    roots = {"sun", "mercury", "venus", "earth", "moon", "mars", "phobos", "deimos", "ceres"}
    ids = set(roots)
    for r in all_bodies():
        if r.body_type == "asteroid":
            a = r.semi_major_au
            if a is not None and BELT_INNER_AU <= a <= BELT_OUTER_AU:
                ids.add(r.id)
        if r.body_type == "comet" and r.semi_major_au and r.semi_major_au < 5.0:
            ids.add(r.id)
    return frozenset(ids)


def giants_body_ids() -> frozenset[str]:
    return collect_descendants(frozenset({"sun", *GIANT_PLANET_IDS}))


def kuiper_body_ids() -> frozenset[str]:
    """柯伊伯带 / 离散盘视图：太阳 + 远日矮行星及卫星。"""
    return collect_descendants(frozenset({"sun", *KUIPER_DWARF_IDS}))


def outer_body_ids() -> frozenset[str]:
    roots = {"sun", *GIANT_PLANET_IDS, "ceres", *KUIPER_DWARF_IDS}
    # 半人马等外带小行星
    extra: set[str] = set()
    for r in all_bodies():
        if r.body_type == "asteroid" and r.semi_major_au and r.semi_major_au >= 5.0:
            extra.add(r.id)
        if r.body_type == "comet":
            extra.add(r.id)
    return collect_descendants(frozenset(roots)) | frozenset(extra)


def body_ids_for_view(view: str) -> frozenset[str] | None:
    """None 表示全目录；否则为视图子集。"""
    if view == "full":
        return None
    if view == "inner":
        from .body_constants import INNER_SYSTEM_BODIES
        return frozenset(INNER_SYSTEM_BODIES)
    if view == "belt":
        return belt_body_ids()
    if view == "giants":
        return giants_body_ids()
    if view == "outer":
        return outer_body_ids()
    if view == "kuiper":
        return kuiper_body_ids()
    if view in ("stellar", "galaxy"):
        return frozenset({"sun"})
    return None


def should_animate_body(body_id: str, view: str) -> bool:
    """是否参与轨迹预计算（远日天体在 full 视图中静态显示）。"""
    if view == "kuiper":
        if body_id in ("sun", "sedna"):
            return False
        return body_id in kuiper_body_ids()
    if view != "full":
        return True
    if body_id in STATIC_ONLY_IDS:
        return False
    try:
        from .catalog import get_body
        r = get_body(body_id)
    except KeyError:
        return True
    if r.body_type in ("asteroid", "comet"):
        return False
    if r.body_type == "dwarf_planet" and body_id not in ("ceres", "pluto"):
        return False
    return True
