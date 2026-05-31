"""夜间观星规划：逐小时适宜度、自动选取夜晚最佳时刻。"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import TYPE_CHECKING

from .stargazing import StargazingScore, compute_stargazing_score, _sun_altitude

if TYPE_CHECKING:
    from .model import SolarSystemModel


def local_to_utc(day: date, local_hour: float, tz_hours: float) -> datetime:
    base = datetime(day.year, day.month, day.day, tzinfo=timezone.utc)
    return base + timedelta(hours=local_hour - tz_hours)


def _local_hours_range(step_minutes: int) -> list[float]:
    return [m / 60.0 for m in range(0, 24 * 60, step_minutes)]


def hourly_scores_for_night(
    day: date,
    lat_deg: float,
    lon_deg: float,
    *,
    tz_hours: float = 8.0,
    bortle: int = 5,
    step_minutes: int = 60,
    local_hours: list[float] | None = None,
) -> list[dict]:
    """当地逐时段评分（默认 60 分钟步长，24 点）。"""
    from .model_cache import get_model

    hours = local_hours if local_hours is not None else _local_hours_range(step_minutes)
    rows: list[dict] = []
    for local_h in hours:
        when = local_to_utc(day, local_h, tz_hours)
        model = get_model(when, frame="geocentric")
        s = compute_stargazing_score(model, lat_deg, lon_deg, bortle=bortle)
        sun_alt = _sun_altitude(model, lat_deg, lon_deg)
        mins = int(round((local_h % 1) * 60))
        row = s.to_dict()
        row["notes"] = list(s.notes)
        rows.append({
            "local_hour": local_h,
            "local_time": f"{int(local_h):02d}:{mins:02d}",
            "when_utc": when.isoformat(),
            "sun_alt_deg": round(sun_alt, 1),
            **row,
        })
    return rows


def _evening_rank_score(row: dict, best_score: float, *, prefer_evening: bool) -> float:
    """同分附近优先当地 19:00–23:59，略降凌晨偏好。"""
    score = row["score"]
    if not prefer_evening:
        return score
    lh = row["local_hour"]
    if score >= best_score - 5.0 and 19.0 <= lh < 24.0:
        return score + 4.0
    if score >= best_score - 5.0 and 0.0 <= lh < 6.0:
        return score - 3.0
    return score


def _pick_best_row(candidates: list[dict], *, prefer_evening: bool) -> dict | None:
    if not candidates:
        return None
    best_score = max(r["score"] for r in candidates)
    return max(
        candidates,
        key=lambda r: _evening_rank_score(r, best_score, prefer_evening=prefer_evening),
    )


def best_hour_for_night(
    day: date,
    lat_deg: float,
    lon_deg: float,
    *,
    tz_hours: float = 8.0,
    bortle: int = 5,
    min_score: float = 0.0,
    require_astro_night: bool = True,
    prefer_evening: bool = True,
) -> tuple[float, StargazingScore, datetime] | None:
    """
    返回 (当地小时, 评分, UTC 时刻)。
    require_astro_night: 仅考虑太阳高度 ≤ -18° 的时段。
    prefer_evening: 分数接近时优先傍晚而非凌晨。
    """
    search_hours = sorted({h % 24 for h in range(17, 31)})  # 当地约 17:00–次日 06:00
    rows = hourly_scores_for_night(
        day, lat_deg, lon_deg, tz_hours=tz_hours, bortle=bortle, local_hours=search_hours,
    )
    candidates = rows
    if require_astro_night:
        candidates = [r for r in rows if r["sun_alt_deg"] <= -18.0]
    if not candidates:
        candidates = [r for r in rows if r["sun_alt_deg"] < 0]
    if not candidates:
        candidates = rows
    if prefer_evening and candidates:
        peak = max(r["score"] for r in candidates)
        evening = [
            r for r in candidates
            if 18.0 <= r["local_hour"] < 24.0 and r["score"] >= peak - 8.0
        ]
        if evening:
            candidates = evening
    best = _pick_best_row(candidates, prefer_evening=prefer_evening)
    if best is None:
        return None
    if best["score"] < min_score:
        return None
    when = datetime.fromisoformat(best["when_utc"])
    from .stargazing import score_from_dict
    return best["local_hour"], score_from_dict(best), when


def resolve_observation_time(
    when: datetime | None,
    *,
    tz_hours: float = 8.0,
    at_night: bool = False,
    local_hour: float | None = None,
) -> datetime:
    """
    解析观测时刻。
    - 指定 when：原样使用（补 UTC）
    - at_night：取 when 的日期（或今天）夜间最佳小时
    - 否则：当前 UTC
    """
    if when is None:
        when = datetime.now(timezone.utc)
    elif when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    else:
        when = when.astimezone(timezone.utc)

    if local_hour is not None:
        return local_to_utc(when.date(), local_hour, tz_hours)

    if not at_night:
        return when

    return when  # caller must replace with best_hour using lat/lon


def print_night_curve(
    day: date,
    lat_deg: float,
    lon_deg: float,
    *,
    location_label: str = "",
    tz_hours: float = 8.0,
    bortle: int = 5,
) -> list[dict]:
    rows = hourly_scores_for_night(day, lat_deg, lon_deg, tz_hours=tz_hours, bortle=bortle)
    loc = location_label or ""
    print("=" * 72)
    print(f"夜间适宜度曲线 · {loc} · {day.isoformat()} · Bortle {bortle}")
    print(f"本地时区 UTC{'+' if tz_hours >= 0 else ''}{tz_hours:g}")
    print("=" * 72)
    print(f"{'本地':>8}{'综合':>6}{'深空':>6}{'行星':>6}{'太阳高度°':>10}{'等级':>6}")
    print("-" * 72)
    astro = [x for x in rows if x["sun_alt_deg"] <= -18.0]
    best_key = max(astro, key=lambda x: x["score"])["when_utc"] if astro else None
    for r in rows:
        if r["sun_alt_deg"] > -6:
            continue  # 仅打印民用昏影后
        mark = "*" if best_key and r["when_utc"] == best_key else " "
        print(
            f"{r['local_time']:>8}{r['score']:>6.0f}{r['deep_sky']:>6.0f}{r['planetary']:>6.0f}"
            f"{r['sun_alt_deg']:>10.1f}{r['grade']:>6}{mark}"
        )
    print("-" * 72)
    best = best_hour_for_night(day, lat_deg, lon_deg, tz_hours=tz_hours, bortle=bortle)
    if best:
        lh, s, w = best
        print(
            f"推荐时刻: 当地 {int(lh):02d}:{int((lh % 1) * 60):02d} "
            f"({w.strftime('%H:%M')} UTC) · 综合 {s.total:.0f} 分 ({s.grade_zh})"
        )
    print("=" * 72)
    return rows


def plot_night_curve(
    day: date,
    lat_deg: float,
    lon_deg: float,
    *,
    tz_hours: float = 8.0,
    bortle: int = 5,
    title: str | None = None,
    save_path: str | Path | None = None,
    show: bool = True,
):
    import matplotlib.pyplot as plt

    rows = hourly_scores_for_night(day, lat_deg, lon_deg, tz_hours=tz_hours, bortle=bortle)
    hours = [r["local_hour"] for r in rows]
    scores = [r["score"] for r in rows]
    deep = [r["deep_sky"] for r in rows]
    planet = [r["planetary"] for r in rows]

    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    fig, ax = plt.subplots(figsize=(11, 4.5), facecolor="#0a0a12")
    ax.set_facecolor("#0a0a12")
    ax.plot(hours, scores, "o-", color="#88CCFF", label="综合", linewidth=2, markersize=4)
    ax.plot(hours, deep, "--", color="#AA88FF", label="深空", alpha=0.85)
    ax.plot(hours, planet, "--", color="#FFAA66", label="行星", alpha=0.85)
    ax.axvspan(0, 24, alpha=0.0)
    # 天文黑夜区示意（太阳<-18 的连续段不精确画，用分数突变提示）
    ax.set_xlim(0, 24)
    ax.set_ylim(0, 100)
    ax.set_xlabel("当地时间 (小时)", color="#AAA")
    ax.set_ylabel("适宜度", color="#AAA")
    ax.tick_params(colors="#888")
    ax.legend(facecolor="#1a1a24", labelcolor="#CCC")
    if title is None:
        title = f"夜间适宜度 · {day.isoformat()} · Bortle {bortle}"
    ax.set_title(title, color="#EEE")
    plt.tight_layout()
    if save_path:
        fig.savefig(Path(save_path), dpi=130, facecolor=fig.get_facecolor(), bbox_inches="tight")
    if show:
        plt.show()
    else:
        plt.close(fig)
    return fig
