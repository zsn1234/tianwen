"""今夜观星一览：综合评分、行星、深空、月相、晨昏光。"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .model import SolarSystemModel


def build_tonight_brief(
    model: SolarSystemModel,
    lat_deg: float,
    lon_deg: float,
    *,
    location_label: str = "",
    bortle: int = 5,
    gear: str = "binocular",
    tz_hours: float = 8.0,
) -> dict:
    from datetime import timedelta

    from .deep_sky import recommend_targets
    from .moon import moon_phase_info
    from .stargazing import compute_stargazing_score, stargazing_advice
    from .twilight import twilight_events_for_day

    score = compute_stargazing_score(model, lat_deg, lon_deg, bortle=bortle)
    moon = moon_phase_info(model)
    tw = twilight_events_for_day(model, lat_deg, lon_deg)
    dso = recommend_targets(
        model, lat_deg, lon_deg, bortle=bortle, gear=gear,
        max_count=5, deep_sky_score=score.deep_sky,
        moon_illum=moon.get("illumination", 0.5) if "error" not in moon else 0.5,
    )
    tips = stargazing_advice(score, model=model, lat_deg=lat_deg, lon_deg=lon_deg)
    from .sky_events import find_close_pairs
    pairs = find_close_pairs(model, max_sep_deg=5.0)[:4]

    def _loc(ts):
        if ts is None:
            return None
        return (ts + timedelta(hours=tz_hours)).strftime("%H:%M")

    return {
        "location": location_label,
        "when_utc": model.when.isoformat(),
        "score": score.to_dict(),
        "moon": {k: moon[k] for k in moon if k != "error"} if "error" not in moon else {},
        "twilight_local": {
            "天文昏影终": _loc(tw.get("天文昏影终")),
            "天文晨光始": _loc(tw.get("天文晨光始")),
        },
        "visible_planets": score.visible_planets,
        "deep_sky_top": dso,
        "advice": tips,
        "close_pairs": pairs,
        "gear": gear,
        "bortle": bortle,
    }


def print_tonight_brief(
    model: SolarSystemModel,
    lat_deg: float,
    lon_deg: float,
    *,
    location_label: str = "",
    bortle: int = 5,
    gear: str = "binocular",
    tz_hours: float = 8.0,
) -> dict:
    b = build_tonight_brief(
        model, lat_deg, lon_deg,
        location_label=location_label, bortle=bortle, gear=gear, tz_hours=tz_hours,
    )
    loc = b["location"] or f"{lat_deg:.2f}°N"
    s = b["score"]
    print("╔" + "═" * 62 + "╗")
    print(f"║  今夜观星一览 · {loc:<42}║")
    print(f"║  UTC {b['when_utc']:<52}║")
    print("╠" + "═" * 62 + "╣")
    print(f"║  综合 {s['score']:.0f} 分 ({s['grade']})  深空 {s['deep_sky']:.0f}  行星 {s['planetary']:.0f}  Bortle {bortle:<3}║")
    moon = b.get("moon", {})
    if moon:
        print(f"║  月相: {moon.get('phase_name_zh', '—')}  照明 {moon.get('illumination_pct', 0):.0f}%{' ' * 28}║")
    tw = b.get("twilight_local", {})
    if tw.get("天文昏影终"):
        print(f"║  天文黑夜始(当地): {tw['天文昏影终']}  晨光始: {tw.get('天文晨光始', '—'):<18}║")
    if b["visible_planets"]:
        vp = ", ".join(b["visible_planets"][:5])
        print(f"║  行星: {vp[:54]:<54}║")
    if b.get("close_pairs"):
        cp = ", ".join(f"{p['a_zh']}-{p['b_zh']}" for p in b["close_pairs"][:2])
        print(f"║  近距离: {cp[:54]:<54}║")
    if b["deep_sky_top"]:
        print("║  深空推荐:" + " " * 51 + "║")
        for d in b["deep_sky_top"][:3]:
            line = f"    · {d['name_zh']} ({d['gear_zh']}) 高度{d['altitude_deg']:.0f}°"
            print(f"║  {line[:60]:<60}║")
    print("║  建议:" + " " * 55 + "║")
    for tip in b["advice"][:3]:
        print(f"║    {tip[:56]:<56}  ║")
    print("╚" + "═" * 62 + "╝")
    return b
