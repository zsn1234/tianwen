"""一键导出观星资料包到目录。"""

from __future__ import annotations

import io
import json
from contextlib import redirect_stdout
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .model import SolarSystemModel
    from .stargazing import StargazingScore


def export_observing_bundle(
    out_dir: str | Path,
    model: SolarSystemModel,
    lat_deg: float,
    lon_deg: float,
    *,
    location_label: str = "",
    bortle: int = 5,
    gear: str = "binocular",
    tz_hours: float = 8.0,
    at_night: bool = False,
    prefer_evening: bool = True,
) -> Path:
    """导出 Markdown 报告、JSON、星空图、月历、iCal 等到指定目录。"""
    from .calendar_export import export_rise_set_ical
    from .deep_sky import recommend_targets
    from .moon_calendar import plot_moon_calendar
    from .report_export import build_stargazing_report, report_to_markdown, write_report
    from .rise_set import build_sky_schedules
    from .sky_chart import plot_sky_chart
    from .stargazing import compute_stargazing_score, week_forecast

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    label = location_label or f"lat{lat_deg}_lon{lon_deg}"

    score = compute_stargazing_score(model, lat_deg, lon_deg, bortle=bortle)
    week = week_forecast(
        lat_deg, lon_deg, model.when, tz_hours=tz_hours, bortle=bortle,
        at_best_hour=at_night, prefer_evening=prefer_evening,
    )
    dso = recommend_targets(model, lat_deg, lon_deg, bortle=bortle, gear=gear, deep_sky_score=score.deep_sky)

    report = build_stargazing_report(
        location_label=label, lat_deg=lat_deg, lon_deg=lon_deg,
        when=model.when, score=score, week_rows=week, deep_sky=dso,
        bortle=bortle, tz_hours=tz_hours,
    )
    write_report(out / "report.md", report)
    (out / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8",
    )

    buf = io.StringIO()
    with redirect_stdout(buf):
        from .tonight_brief import print_tonight_brief
        print_tonight_brief(
            model, lat_deg, lon_deg, location_label=label,
            bortle=bortle, gear=gear, tz_hours=tz_hours,
        )
    (out / "tonight_brief.txt").write_text(buf.getvalue(), encoding="utf-8")

    for name, fn in (
        ("twilight.txt", lambda: __import__("solar_system.twilight", fromlist=["print_twilight_table"]).print_twilight_table(model, lat_deg, lon_deg, location_label=label, tz_hours=tz_hours)),
        ("deepsky.txt", lambda: __import__("solar_system.deep_sky", fromlist=["print_deep_sky_guide"]).print_deep_sky_guide(model, lat_deg, lon_deg, location_label=label, bortle=bortle, gear=gear)),
        ("planets.txt", lambda: __import__("solar_system.planetary_guide", fromlist=["print_planetary_guide"]).print_planetary_guide(model, lat_deg, lon_deg, location_label=label)),
    ):
        b = io.StringIO()
        with redirect_stdout(b):
            fn()
        (out / name).write_text(b.getvalue(), encoding="utf-8")

    plot_sky_chart(
        model, lat_deg=lat_deg, lon_deg=lon_deg, show=False,
        show_all_layers=True,
        gear=gear,
        title=f"星空 · {label}",
        save_path=out / "sky_chart.png",
    )

    y, m = model.when.year, model.when.month
    cal_fig = plot_moon_calendar(y, m, show=False)
    cal_fig.savefig(out / f"moon_cal_{y}_{m:02d}.png", dpi=130, bbox_inches="tight")
    import matplotlib.pyplot as plt
    plt.close(cal_fig)

    schedules = build_sky_schedules(model, lat_deg, lon_deg, refracted=True, precise_moon=True)
    export_rise_set_ical(schedules, location=label, output=out / "rise_set.ics", tz_hours=tz_hours)

    (out / "README.txt").write_text(
        "\n".join([
            f"天问观星资料包 · {label}",
            f"UTC {model.when.isoformat()}",
            "",
            "文件:",
            "  report.md / report.json  观星报告",
            "  tonight_brief.txt        今夜一览",
            "  sky_chart.png            星空图",
            f"  moon_cal_{y}_{m:02d}.png         月历",
            "  rise_set.ics             升落日历",
            "  twilight.txt deepsky.txt planets.txt",
        ]),
        encoding="utf-8",
    )
    return out
