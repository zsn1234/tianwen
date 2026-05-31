#!/usr/bin/env python3
"""用 Playwright 验证公转 restyle 动画在浏览器中确实移动行星。"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

J2000 = datetime(2000, 1, 1, 12, 0, tzinfo=timezone.utc)


def main() -> int:
    from playwright.sync_api import sync_playwright

    from solar_system.galaxy_animation import figure_to_solar_player_html
    from solar_system.galaxy_interactive import plot_galaxy_interactive

    fig = plot_galaxy_interactive(
        disk_stars=0,
        halo_stars=0,
        view_mode="solar",
        show_landmarks=False,
        show_solar_system=True,
        show_solar_orbits=True,
        solar_epoch=J2000,
        animate_solar=True,
        animation_span_days=60.0,
        animation_frames=24,
        animation_fps=8.0,
        show=False,
    )
    body = figure_to_solar_player_html(
        fig,
        start=J2000,
        span_days=60.0,
        n_frames=24,
        frame_duration_ms=200,
        loop=True,
    )
    out = ROOT / "output" / "_verify_solar_anim.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        f'<!DOCTYPE html><html><head><meta charset="utf-8"/>'
        f"<title>verify anim</title></head><body>{body}</body></html>",
        encoding="utf-8",
    )

    js_earth = """
    () => {
      const gd = document.querySelector('.js-plotly-plot');
      if (!gd || !gd.data) return null;
      for (const tr of gd.data) {
        const cd = tr.customdata;
        if (!cd) continue;
        for (let i = 0; i < cd.length; i++) {
          if (String(cd[i]) === 'sol_earth') {
            return { x: tr.x[i], y: tr.y[i] };
          }
        }
      }
      return null;
    }
    """

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(out.as_uri())
        page.wait_for_selector(".js-plotly-plot", timeout=30_000)
        page.wait_for_timeout(600)
        p0 = page.evaluate(js_earth)
        page.wait_for_timeout(900)
        p1 = page.evaluate(js_earth)
        browser.close()

    if not p0 or not p1:
        print("FAIL: could not read Earth marker")
        return 1
    dx = abs(p1["x"] - p0["x"])
    dy = abs(p1["y"] - p0["y"])
    if dx + dy < 1e-8:
        print(f"FAIL: Earth did not move (p0={p0}, p1={p1})")
        return 1
    print(f"OK: Earth moved dx={dx:.6f} dy={dy:.6f} kly")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
