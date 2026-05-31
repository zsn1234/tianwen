"""中国传统星空文化：星官、故事与当季看点。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class StarLore:
    id: str
    name_zh: str
    western: str
    story: str
    best_months: tuple[int, ...]


STAR_LORE: tuple[StarLore, ...] = (
    StarLore("niulang_zhinu", "牛郎·织女", "Altair/Vega", "夏季银河两侧，七夕传说来源；晴夜银河清晰时可找", (7, 8, 9)),
    StarLore("beidou", "北斗七星", "Big Dipper", "勺柄指极；春建夏长秋收冬藏（古谚）", (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12)),
    StarLore("tianmen", "天门（北河）", "Gemini", "轩辕十四附近，古代占星天门", (12, 1, 2)),
    StarLore("antares", "心宿二", "Antares", "天蝎座红色大火，夏季南方标志", (6, 7, 8)),
    StarLore("sirius", "天狼星", "Sirius", "冬季全天最亮恒星，古埃及尼罗河泛滥关联", (12, 1, 2)),
    StarLore("polaris", "北极星", "Polaris", "勾陈一，指北定向；小北斗找北极", (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12)),
)

# 二十八宿节选（含宿名、大致赤经范围、主星、文化一句）
LUNAR_MANSIONS: tuple[dict, ...] = (
    {"name": "角", "pinyin": "Jiao", "ra_hint": "180°–200°", "note": "东方青龙之首，春夜东方可见"},
    {"name": "亢", "pinyin": "Kang", "ra_hint": "200°–220°", "note": "青龙第二宿"},
    {"name": "氐", "pinyin": "Di", "ra_hint": "220°–240°", "note": "天秤座一带"},
    {"name": "房", "pinyin": "Fang", "ra_hint": "240°–260°", "note": "天蝎座 π 星区"},
    {"name": "心", "pinyin": "Xin", "ra_hint": "260°–280°", "note": "心宿二（大火）所在"},
    {"name": "尾", "pinyin": "Wei", "ra_hint": "280°–300°", "note": "银河稠密区，夏夜南方"},
    {"name": "箕", "pinyin": "Ji", "ra_hint": "300°–320°", "note": "人马座方向"},
    {"name": "斗", "pinyin": "Dou", "ra_hint": "320°–340°", "note": "南斗六星，与北斗相对"},
    {"name": "牛", "pinyin": "Niu", "ra_hint": "20°–40°", "note": "牛郎星（河鼓二）"},
    {"name": "女", "pinyin": "Nü", "ra_hint": "40°–60°", "note": "织女星（婺女）"},
    {"name": "虚", "pinyin": "Xu", "ra_hint": "60°–80°", "note": "北方玄武"},
    {"name": "危", "pinyin": "Wei", "ra_hint": "80°–100°", "note": "宝瓶座区域"},
    {"name": "室", "pinyin": "Shi", "ra_hint": "100°–120°", "note": "飞马座 α、β"},
    {"name": "壁", "pinyin": "Bi", "ra_hint": "120°–140°", "note": "飞马座 γ、仙女座"},
    {"name": "奎", "pinyin": "Kui", "ra_hint": "140°–160°", "note": "西方白虎之首"},
    {"name": "娄", "pinyin": "Lou", "ra_hint": "160°–180°", "note": "白羊座 β"},
    {"name": "胃", "pinyin": "Wei", "ra_hint": "180°–200°", "note": "白羊座 35 星区"},
    {"name": "昴", "pinyin": "Mao", "ra_hint": "50°–70°", "note": "昴宿星团 M45，《诗经》「昴」"},
    {"name": "毕", "pinyin": "Bi", "ra_hint": "70°–90°", "note": "金牛座毕宿五一带"},
    {"name": "觜", "pinyin": "Zi", "ra_hint": "90°–110°", "note": "猎户座 λ 区"},
    {"name": "参", "pinyin": "Shen", "ra_hint": "80°–100°", "note": "猎户座腰带，冬季标志"},
    {"name": "井", "pinyin": "Jing", "ra_hint": "110°–130°", "note": "双子座，「井宿」"},
    {"name": "鬼", "pinyin": "Gui", "ra_hint": "130°–150°", "note": "巨蟹座 M44 鬼星团"},
    {"name": "柳", "pinyin": "Liu", "ra_hint": "150°–170°", "note": "长蛇座"},
    {"name": "星", "pinyin": "Xing", "ra_hint": "170°–190°", "note": "狮子座"},
    {"name": "张", "pinyin": "Zhang", "ra_hint": "190°–210°", "note": "狮子座 λ"},
    {"name": "翼", "pinyin": "Yi", "ra_hint": "210°–230°", "note": "巨爵座"},
    {"name": "轸", "pinyin": "Zhen", "ra_hint": "230°–250°", "note": "乌鸦座，南方朱雀之尾"},
)

SEASON_LORE: dict[int, list[str]] = {
    1: ["参宿（猎户）高悬，「冬季大椭圆」易辨认", "北斗勺柄向下指北"],
    2: ["仍属冬季星空，昴宿星团（七姐妹）醒目"],
    3: ["春季大曲线：轩辕十四、角宿一、大角", "银河尚浅，适合星系观测"],
    4: ["狮子座轩辕十四，春季银河升起前"],
    5: ["夏季银河渐显，心宿二（大火）南方升起"],
    6: ["牛郎织女星升高，银河拱桥季开始"],
    7: ["银河核心最亮，尾宿、箕宿方向", "七夕前后观银河文化"],
    8: ["天津四、牛郎、织女星构成夏季大三角"],
    9: ["秋季四边形（飞马座），仙女座 M31"],
    10: ["北落师门（南鱼座）南方可见", "鬼宿星团 M44"],
    11: ["昴宿、毕宿再度醒目，冬季星空回归"],
    12: ["参宿三星、天狼星，传统「观星岁首」"],
}


def lore_for_month(month: int) -> list[StarLore]:
    return [s for s in STAR_LORE if month in s.best_months]


def print_chinese_sky_guide(when: datetime, *, lat_hint: str = "中纬度北半球") -> None:
    m = when.month
    print("=" * 64)
    print(f"中国传统星空 · {m} 月 · {lat_hint}")
    print("=" * 64)
    print("  本月星官与故事:")
    for line in SEASON_LORE.get(m, []):
        print(f"    · {line}")
    for s in lore_for_month(m):
        print(f"    · {s.name_zh}（{s.western}）— {s.story}")
    print("  二十八宿（节选，赤道坐标示意）:")
    for mans in LUNAR_MANSIONS[:8]:
        print(f"    · {mans['name']}宿 {mans['pinyin']}  RA≈{mans['ra_hint']}  {mans['note']}")
    print("    … 完整二十八宿见文档 / 后续版本星图叠加")
    print("=" * 64)
