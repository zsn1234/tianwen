"""日食与月食预报（静态表，2025–2028）。"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone


@dataclass(frozen=True)
class EclipseEvent:
    kind: str  # solar | lunar
    subtype: str
    peak_utc: str  # ISO date or datetime
    visible_zh: str
    notes: str


ECLIPSES: tuple[EclipseEvent, ...] = (
    EclipseEvent("lunar", "全食", "2025-03-14T06:55", "美洲为主；中国不可见", "血月"),
    EclipseEvent("solar", "偏食", "2025-03-29T10:47", "欧洲/北非；中国不可见", ""),
    EclipseEvent("lunar", "全食", "2025-09-07T18:12", "欧洲/非洲/亚洲西部", "中秋前后关注"),
    EclipseEvent("solar", "全食", "2026-08-12T17:47", "北极/格陵兰", "中国不可见"),
    EclipseEvent("lunar", "全食", "2026-08-28T04:12", "太平洋/美洲", "中国东部可能可见带食月落"),
    EclipseEvent("solar", "环食", "2026-02-17T12:13", "南极", "中国不可见"),
    EclipseEvent("solar", "全食", "2027-08-02T10:07", "北非/中东/南亚", "中国西部可能可见偏食"),
    EclipseEvent("lunar", "全食", "2027-07-18T20:22", "美洲", "中国不可见"),
    EclipseEvent("solar", "全食", "2028-07-22T02:56", "澳新/南美", "中国不可见"),
    EclipseEvent("lunar", "全食", "2028-01-12T04:13", "欧亚/非洲/澳", "中国可见全过程"),
    EclipseEvent("solar", "偏食", "2028-01-26T15:08", "欧亚", "中国可见偏食"),
)


def eclipses_in_year(year: int) -> list[EclipseEvent]:
    y = str(year)
    return [e for e in ECLIPSES if e.peak_utc.startswith(y)]


def upcoming_eclipses(from_date: date | None = None, *, limit: int = 5) -> list[EclipseEvent]:
    if from_date is None:
        from_date = datetime.now(timezone.utc).date()
    out: list[EclipseEvent] = []
    for e in ECLIPSES:
        d = date.fromisoformat(e.peak_utc[:10])
        if d >= from_date:
            out.append(e)
    out.sort(key=lambda x: x.peak_utc)
    return out[:limit]


def print_eclipse_calendar(year: int | None = None) -> None:
    year = year or datetime.now(timezone.utc).year
    rows = eclipses_in_year(year)
    print("=" * 64)
    print(f"{year} 年日月食预报（静态参考，精确时刻以专业历为准）")
    print("=" * 64)
    if not rows:
        print("  本年表中无条目，请查看相邻年份或 NASA Eclipse 网站。")
    for e in rows:
        kind = "日食" if e.kind == "solar" else "月食"
        print(f"  {e.peak_utc[:10]}  {kind}{e.subtype}  可见: {e.visible_zh}")
        if e.notes:
            print(f"           {e.notes}")
    print("-" * 64)
    print("  近期:")
    for e in upcoming_eclipses(limit=4):
        kind = "日" if e.kind == "solar" else "月"
        print(f"    {e.peak_utc[:16]}  {kind}{e.subtype}  {e.visible_zh}")
    print("=" * 64)
