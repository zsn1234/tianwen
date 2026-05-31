"""观星报告导出（JSON / Markdown）。"""

from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .stargazing import StargazingScore


def _score_block(s: StargazingScore) -> dict:
    d = s.to_dict()
    d["notes"] = list(s.notes)
    d["visible_planets"] = list(s.visible_planets)
    return d


def build_stargazing_report(
    *,
    location_label: str,
    lat_deg: float,
    lon_deg: float,
    when: datetime,
    score: StargazingScore,
    week_rows: list[dict] | None = None,
    night_curve: list[dict] | None = None,
    deep_sky: list[dict] | None = None,
    season: dict | None = None,
    bortle: int = 5,
    tz_hours: float = 8.0,
) -> dict:
    from .stargazing import stargazing_advice
    from .season_guide import month_guide

    if season is None:
        season = month_guide(when.month)

    return {
        "generated_utc": datetime.now().astimezone().isoformat(),
        "location": location_label,
        "lat_deg": lat_deg,
        "lon_deg": lon_deg,
        "tz_hours": tz_hours,
        "bortle": bortle,
        "observation_utc": when.isoformat(),
        "score": _score_block(score),
        "advice": stargazing_advice(score),
        "week_forecast": week_rows or [],
        "night_curve": night_curve or [],
        "deep_sky_targets": deep_sky or [],
        "season_guide": season,
    }


def report_to_markdown(report: dict) -> str:
    s = report["score"]
    lines = [
        f"# 观星报告 · {report['location']}",
        "",
        f"- 观测时刻 UTC: `{report['observation_utc']}`",
        f"- 波特尔光害: {report['bortle']}",
        "",
        "## 适宜度",
        "",
        f"| 项目 | 分数 | 等级 |",
        f"|------|------|------|",
        f"| 综合 | {s['score']:.0f} | {s['grade']} |",
        f"| 深空 | {s['deep_sky']:.0f} | {s['deep_sky_grade']} |",
        f"| 行星 | {s['planetary']:.0f} | {s['planetary_grade']} |",
        "",
        "### 建议",
        "",
    ]
    for tip in report.get("advice", []):
        lines.append(f"- {tip}")
    if report.get("deep_sky_targets"):
        lines.extend(["", "## 深空目标", ""])
        for t in report["deep_sky_targets"][:8]:
            lines.append(f"- {t.get('name_zh', '')} ({t.get('obj_type', '')}) 高度 {t.get('altitude_deg', 0)}°")
    sg = report.get("season_guide", {})
    if sg.get("highlights"):
        lines.extend(["", "## 当季看点", ""])
        for h in sg["highlights"]:
            lines.append(f"- {h}")
    if report.get("week_forecast"):
        lines.extend(["", "## 未来 7 晚", "", "| 日期 | 当地 | 综合 | 深空 | 行星 |", "|------|------|------|------|------|"])
        for r in report["week_forecast"]:
            lines.append(
                f"| {r['date']} | {r.get('local_time', '')} | {r['score']:.0f} | "
                f"{r['deep_sky']:.0f} | {r['planetary']:.0f} |",
            )
    return "\n".join(lines) + "\n"


def write_report(
    path: str | Path,
    report: dict,
    *,
    fmt: str | None = None,
) -> Path:
    path = Path(path)
    fmt = fmt or path.suffix.lstrip(".").lower()
    path.parent.mkdir(parents=True, exist_ok=True)
    if fmt in ("md", "markdown"):
        path.write_text(report_to_markdown(report), encoding="utf-8")
    else:
        path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return path
