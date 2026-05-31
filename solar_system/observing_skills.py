"""观星实用技巧（静态知识库）。"""

from __future__ import annotations

SKILL_SECTIONS: dict[str, list[str]] = {
    "入门": [
        "先适应暗适应 20–30 分钟，避免白光手电，用红光照明。",
        "双筒镜 7×50 或 10×50 是深空入门性价比最高的装备。",
        "从北斗找北极星、猎户腰带、夏季大三角开始认星。",
    ],
    "深空": [
        "无月或新月前后最适合拍银河与暗星云。",
        "星系摄影宜 Bortle 4 以下；窄带星云可稍亮天空用 Ha/OIII。",
        "极轴对准对长曝光至关重要；先练 30s 短曝检星点。",
    ],
    "行星": [
        "行星适合有月光的夜晚；大气稳定时（视宁度好）细节更多。",
        "木星、土星宜高仰角观测，减少大气抖动。",
        "火星冲日前后几周是观测火星表面细节的最佳时机。",
    ],
    "安全": [
        "勿用望远镜直接观测太阳，需专业减光膜或投影法。",
        "冬季注意保暖与防潮；夏季防蚊虫与露水覆盖镜片。",
        "野外单独观测告知行程，携带手电与急救包。",
    ],
    "光害": [
        "波特尔 1–3：可拍银河、暗星云；4–5：目视梅西耶尚可。",
        "6–7：仅亮行星、月亮、少数星团；8–9：城市观星以行星为主。",
        "用手遮挡路灯方向，或利用建筑阴影改善对比度。",
    ],
}


def print_observing_skills(sections: list[str] | None = None) -> None:
    keys = sections or list(SKILL_SECTIONS.keys())
    print("=" * 60)
    print("观星实用技巧")
    print("=" * 60)
    for key in keys:
        if key not in SKILL_SECTIONS:
            continue
        print(f"  【{key}】")
        for line in SKILL_SECTIONS[key]:
            print(f"    · {line}")
    print("=" * 60)


def skills_for_bortle(bortle: int) -> list[str]:
    bortle = max(1, min(9, bortle))
    tips = list(SKILL_SECTIONS.get("光害", []))
    if bortle <= 4:
        tips.append("当前光害等级适合深空摄影与暗弱星系。")
    elif bortle <= 6:
        tips.append("可练梅西耶与行星；银河需尽量避开月光。")
    else:
        tips.append("建议以月球、行星、双星为主。")
    return tips
