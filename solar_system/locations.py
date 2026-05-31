"""观测地预设：城市名 → 经纬度。"""

from __future__ import annotations

# id -> (lat, lon, name_zh)
CITIES: dict[str, tuple[float, float, str]] = {
    "beijing": (39.9042, 116.4074, "北京"),
    "shanghai": (31.2304, 121.4737, "上海"),
    "guangzhou": (23.1291, 113.2644, "广州"),
    "shenzhen": (22.5431, 114.0579, "深圳"),
    "chengdu": (30.5728, 104.0668, "成都"),
    "xian": (34.3416, 108.9398, "西安"),
    "wuhan": (30.5928, 114.3055, "武汉"),
    "hangzhou": (30.2741, 120.1551, "杭州"),
    "nanjing": (32.0603, 118.7969, "南京"),
    "harbin": (45.8038, 126.5350, "哈尔滨"),
    "urumqi": (43.8256, 87.6168, "乌鲁木齐"),
    "lhasa": (29.6520, 91.1721, "拉萨"),
    "hongkong": (22.3193, 114.1694, "香港"),
    "taipei": (25.0330, 121.5654, "台北"),
    "tokyo": (35.6762, 139.6503, "东京"),
    "singapore": (1.3521, 103.8198, "新加坡"),
    "sydney": (-33.8688, 151.2093, "悉尼"),
    "london": (51.5074, -0.1278, "伦敦"),
    "paris": (48.8566, 2.3522, "巴黎"),
    "newyork": (40.7128, -74.0060, "纽约"),
    "losangeles": (34.0522, -118.2437, "洛杉矶"),
}


def list_cities() -> list[tuple[str, str, float, float]]:
    return [(k, zh, lat, lon) for k, (lat, lon, zh) in sorted(CITIES.items(), key=lambda x: x[1][2])]  # by lon


def resolve_location(
    *,
    city: str | None = None,
    lat: float | None = None,
    lon: float | None = None,
) -> tuple[float, float, str]:
    """
    解析观测地。优先 city；否则 lat/lon；均缺省则北京。
    返回 (lat, lon, label_zh)。
    """
    if city:
        key = city.strip().lower().replace(" ", "").replace("-", "")
        aliases = {
            "北京": "beijing", "上海": "shanghai", "广州": "guangzhou",
            "深圳": "shenzhen", "成都": "chengdu", "西安": "xian",
            "武汉": "wuhan", "杭州": "hangzhou", "南京": "nanjing",
            "哈尔滨": "harbin", "乌鲁木齐": "urumqi", "拉萨": "lhasa",
            "香港": "hongkong", "台北": "taipei", "东京": "tokyo",
        }
        key = aliases.get(city.strip(), key)
        if key in CITIES:
            la, lo, zh = CITIES[key]
            return la, lo, zh
        known = ", ".join(sorted(CITIES))
        raise ValueError(f"未知城市: {city}，可选 id: {known}")

    if lat is not None and lon is not None:
        return lat, lon, f"{lat:.2f}°N {lon:.2f}°E" if lat >= 0 else f"{abs(lat):.2f}°S {lon:.2f}°E"

    la, lo, zh = CITIES["beijing"]
    return la, lo, zh
