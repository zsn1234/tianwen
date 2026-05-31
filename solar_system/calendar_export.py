"""观星日历 iCal (.ics) 导出。"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path


def _ics_dt(t: datetime) -> str:
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    else:
        t = t.astimezone(timezone.utc)
    return t.strftime("%Y%m%dT%H%M%SZ")


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace(",", "\\,").replace(";", "\\;")


def export_rise_set_ical(
    schedules: list[dict],
    *,
    location: str,
    output: str | Path,
    tz_hours: float = 8.0,
    horizon_note: str = "",
) -> Path:
    """
    将升/落/中天写入 iCal。
    每个事件 15 分钟时长（提醒用），非精确持续事件。
    """
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    day = datetime.now(timezone.utc).strftime("%Y%m%d")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//tianwen//观星日历//ZH",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{_escape('天问观星 ' + location)}",
    ]

    uid_n = 0
    for s in schedules:
        name = s.get("name_zh", s.get("id", "?"))
        for key, label in (("rise_utc", "升起"), ("transit_utc", "中天"), ("set_utc", "落下")):
            t = s.get(key)
            if t is None:
                continue
            uid_n += 1
            t_end = t + timedelta(minutes=15)
            summary = f"{name} {label}"
            desc = f"观测地: {location}"
            if horizon_note:
                desc += f" · {horizon_note}"
            if abs(tz_hours) > 0.01:
                local = t + timedelta(hours=tz_hours)
                desc += f" · 本地约 {local.strftime('%H:%M')}"
            lines.extend([
                "BEGIN:VEVENT",
                f"UID:tianwen-{day}-{uid_n}@tianwen.local",
                f"DTSTAMP:{_ics_dt(datetime.now(timezone.utc))}",
                f"DTSTART:{_ics_dt(t)}",
                f"DTEND:{_ics_dt(t_end)}",
                f"SUMMARY:{_escape(summary)}",
                f"DESCRIPTION:{_escape(desc)}",
                "END:VEVENT",
            ])

    lines.append("END:VCALENDAR")
    path.write_text("\r\n".join(lines) + "\r\n", encoding="utf-8")
    return path
