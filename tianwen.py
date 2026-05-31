#!/usr/bin/env python3
"""
天问 · 统一入口

  python tianwen.py system [--detail]     # 太阳系位置
  python tianwen.py sky [sky.py 参数…]    # 观星
  python tianwen.py view [view.py 参数…]  # 3D 可视化
  python tianwen.py app                     # Streamlit 观星面板
  python tianwen.py cache clear             # 清空各类缓存
  python tianwen.py data fetch              # 下载外部天文数据子集
  python tianwen.py data status             # 查看 data/catalog 缓存状态
  python tianwen.py galaxy                  # 太阳系 3D 交互（Streamlit，推荐）
  python tianwen.py solar                   # 同上（别名）
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from solar_system.console_utf8 import ensure_utf8_stdio


def _run_cache_clear() -> None:
    from solar_system.model_cache import clear_model_cache
    from solar_system.trajectory_cache import clear_trajectory_cache
    from solar_system.twilight import _SUN_TRACK_CACHE

    clear_model_cache()
    n_traj = clear_trajectory_cache()
    n_sun = len(_SUN_TRACK_CACHE)
    _SUN_TRACK_CACHE.clear()
    print(f"已清空缓存（动画轨迹 {n_traj} 个，太阳轨迹 {n_sun} 个）")


def main() -> None:
    ensure_utf8_stdio()
    argv = sys.argv[1:]
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        print("子命令: system | sky | view | app | galaxy | solar | cache | data")
        return

    cmd = argv[0]
    rest = argv[1:]

    if cmd == "data":
        if not rest:
            print("用法: python tianwen.py data fetch | status | universe", file=sys.stderr)
            sys.exit(1)
        sub = rest[0]
        if sub == "fetch":
            script = Path(__file__).resolve().parent / "scripts" / "fetch_catalog_data.py"
            subprocess.run([sys.executable, str(script), *rest[1:]], check=False)
        elif sub == "status":
            from solar_system.data_catalog import print_catalog_status
            print_catalog_status()
        elif sub == "universe":
            from solar_system.data_catalog import print_universe_context
            print_universe_context()
        else:
            print(f"未知 data 子命令: {sub}", file=sys.stderr)
            sys.exit(1)
        return

    if cmd == "cache":
        if rest and rest[0] == "clear":
            _run_cache_clear()
        else:
            print("用法: python tianwen.py cache clear", file=sys.stderr)
            sys.exit(1)
        return

    if cmd == "system":
        sys.argv = ["main.py", *rest]
        import main as system_main
        system_main.main()
    elif cmd == "sky":
        sys.argv = ["sky.py", *rest]
        import sky as sky_main
        sky_main.main()
    elif cmd == "view":
        sys.argv = ["view.py", *rest]
        import view as view_main
        view_main.main()
    elif cmd == "app":
        app_path = Path(__file__).resolve().parent / "app.py"
        subprocess.run([sys.executable, "-m", "streamlit", "run", str(app_path), *rest], check=False)
    elif cmd in ("galaxy", "solar"):
        app_path = Path(__file__).resolve().parent / "galaxy_app.py"
        subprocess.run([sys.executable, "-m", "streamlit", "run", str(app_path), *rest], check=False)
    else:
        print(f"未知子命令: {cmd}", file=sys.stderr)
        print("可用: system, sky, view, app, galaxy, solar, cache, data", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
