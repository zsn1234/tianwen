"""月相月历：整月逐日示意图。"""

from __future__ import annotations

import calendar
import math
from datetime import datetime, timezone
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Wedge

from .model import SolarSystemModel
from .moon import moon_phase_info


def _setup_font() -> None:
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False


def _draw_mini_moon(ax, elong_deg: float, sun_angle_deg: float, illum: float) -> None:
    ax.set_xlim(-1.1, 1.1)
    ax.set_ylim(-1.1, 1.1)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.add_patch(Circle((0, 0), 1.0, facecolor="#252530", edgecolor="#555", linewidth=0.5))
    ax.add_patch(Wedge(
        (0, 0), 1.0, sun_angle_deg - 90, sun_angle_deg + 90,
        facecolor="#E8E4D0", edgecolor="none",
    ))
    ax.add_patch(Circle((0, 0), 1.0, facecolor="none", edgecolor="#888", linewidth=0.5))
    ax.text(0, -1.35, f"{illum * 100:.0f}%", ha="center", va="top", fontsize=7, color="#AAA")


def plot_moon_calendar(
    year: int,
    month: int,
    *,
    save_path: str | Path | None = None,
    show: bool = True,
) -> plt.Figure:
    """绘制指定年月的月相月历（每日 12:00 UTC）。"""
    _setup_font()
    cal = calendar.Calendar(firstweekday=6)  # 周日为首列
    weeks = cal.monthdayscalendar(year, month)
    nrows = len(weeks)

    fig, axes = plt.subplots(nrows, 7, figsize=(14, 2.2 * nrows), facecolor="#0a0a12")
    if nrows == 1:
        axes = [axes]
    fig.suptitle(f"{year} 年 {month} 月月相月历（每日 12:00 UTC）", color="#EEE", fontsize=14, y=0.98)

    weekdays = ["日", "一", "二", "三", "四", "五", "六"]
    for c, wd in enumerate(weekdays):
        axes[0][c].set_title(wd, color="#888", fontsize=10, pad=4)

    for r, week in enumerate(weeks):
        for c, day in enumerate(week):
            ax = axes[r][c]
            ax.set_facecolor("#0a0a12")
            if day == 0:
                ax.axis("off")
                continue
            when = datetime(year, month, day, 12, 0, tzinfo=timezone.utc)
            model = SolarSystemModel(when=when, frame="geocentric")
            info = moon_phase_info(model)
            if "error" in info:
                ax.text(0.5, 0.5, "?", ha="center", va="center", transform=ax.transAxes, color="#666")
                ax.axis("off")
                continue
            from .moon import _moon_sun_geocentric
            ms = _moon_sun_geocentric(model)
            sun_angle = 0.0
            if ms:
                _, sun_g = ms
                sun_angle = math.degrees(math.atan2(sun_g[1], sun_g[0]))
            _draw_mini_moon(ax, info["elongation_deg"], sun_angle, info["illumination"])
            ax.text(
                0.02, 0.98, str(day), transform=ax.transAxes,
                color="#CCC", fontsize=9, va="top", ha="left",
            )
            ax.text(
                0.98, 0.02, info["phase_name_zh"][:3], transform=ax.transAxes,
                color="#999", fontsize=6, va="bottom", ha="right",
            )

    plt.tight_layout(rect=[0, 0, 1, 0.96])
    if save_path:
        path = Path(save_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.suffix.lower() == ".pdf":
            from matplotlib.backends.backend_pdf import PdfPages
            with PdfPages(path) as pdf:
                pdf.savefig(fig, dpi=130, facecolor=fig.get_facecolor())
        else:
            fig.savefig(path, dpi=130, facecolor=fig.get_facecolor(), bbox_inches="tight")
    if show:
        plt.show()
    elif not save_path:
        plt.close(fig)
    else:
        plt.close(fig)
    return fig
