# 天问 (tianwen) — Agent 指南

Python 太阳系/观星项目：J2000 黄道位置（日心/地心）、3D 可视化、观星工具。

## 环境

```bash
pip install -r requirements.txt
# 可选高精度星历
python scripts/download_ephemeris.py   # → data/de421.bsp
```

无 `de421.bsp` 时使用 `jpl_approx` 开普勒近似 + `satellites.py`，功能完整、精度略低。

## 统一入口

```bash
python tianwen.py system [main.py 参数]
python tianwen.py sky [sky.py 参数]
python tianwen.py view [view.py 参数]
python tianwen.py app                    # Streamlit
```

## 常用命令

| 目的 | 命令 |
|------|------|
| 全部天体位置 | `python tianwen.py system --detail` |
| JSON 导出 | `python tianwen.py system --json` |
| 观星表 | `python main.py --observe --frame geocentric` |
| 适宜度（自动夜晚） | `python tianwen.py sky --score --at-night --city beijing --bortle 4` |
| 观星报告 | `python sky.py --report output/report.md --at-night --week` |
| 精简/完整 | `python tianwen.py sky`（精简） / `sky --full`（全部模块） |
| NGC 摄影 | `python sky.py --ngc` |
| 日月食 | `python sky.py --eclipses` |
| 清缓存 | `python tianwen.py cache clear` |
| 7 晚预报 | `python tianwen.py sky --week --at-night --city shanghai` |
| 夜间曲线 | `python tianwen.py sky --night-curve --chart --city beijing` |
| 晨昏光 | `python tianwen.py sky --twilight --city beijing` |
| 3D 全览 | `python tianwen.py view --view full` |
| 小行星带 | `python tianwen.py view --view belt` |
| 观星模式（无 3D） | `python view.py --observe-mode all --city 上海 --at-night` |
| Web 面板 | `streamlit run app.py` |

## 代码入口

| 模块 | 职责 |
|------|------|
| `solar_system/model.py` | `SolarSystemModel` 位置 |
| `solar_system/model_cache.py` | 按 UTC 分钟缓存模型 |
| `solar_system/catalog*.py` | ~113 颗天体档案 |
| `solar_system/stargazing.py` | 综合/深空/行星评分 |
| `solar_system/night_planner.py` | 最佳时刻、夜间曲线 |
| `solar_system/deep_sky.py` | 深空目标推荐（梅西耶等） |
| `solar_system/season_guide.py` | 月份看点、流星雨 |
| `solar_system/constellations.py` | 星座连线、夏季大三角等星群 |
| `solar_system/chinese_sky.py` | 二十八宿节选、传统故事 |
| `solar_system/tonight_brief.py` | 今夜观星一览 |
| `solar_system/deep_sky_extra.py` | 扩展梅西耶与设备分级 |
| `solar_system/messier_bulk.py` | 梅西耶目录补全（约 110） |
| `solar_system/bright_stars.py` | 亮星与传统星名 |
| `solar_system/planetary_guide.py` | 行星观测要点 |
| `solar_system/sky_events.py` | 行星合、流星雨速览 |
| `solar_system/observe.py` | 观星表、赤经赤纬 |
| `solar_system/twilight.py` | 晨昏光（`build_sun_track` 有日缓存） |
| `solar_system/visualize.py` | 3D 动画/轨道 |
| `solar_system/view_sets.py` | 各视图天体子集 |

## 坐标与帧

- `frame="heliocentric"`（默认）：太阳在原点
- `frame="geocentric"`：地球在原点（观星、升落、评分）
- 单位：AU；时刻默认 UTC

## 观星评分要点

- 分项：深空 / 行星 / 综合（0–100）
- `--bortle 1–9` 光害；`--at-night` 在当地 17:00–06:00 搜最佳时刻
- 评分用 `_sun_ra_dec` 快速算太阳高度，**不要**在循环里调 `build_sun_track`
- 白天或 `--local-hour` 在夏季可能仍偏亮，分数低属正常

## 3D 动画

- 全览周期仅由**八大行星**最慢者（海王星）决定
- 小行星/远日矮行星/彗星多为静态位置；卫星随行星积分
- `view.py --view sky` 为 2D 赤道星空图，非 3D

## 测试与校准

```bash
python -m pytest tests/ -q
python scripts/compare_horizons.py --date 2026-06-15   # 需网络，对比开普勒 vs Horizons
```

Windows 中文乱码：入口已调用 `console_utf8.ensure_utf8_stdio()`；若仍异常可 `chcp 65001` 后再运行。

## 修改时注意

- 新天体：改 `catalog*.py` + 必要时 `jpl_approx._ELEMENTS`
- 升落/观星表行星：遵守 `SKY_PLANET_IDS`（不含木卫等）
- 仅用户要求时 `git commit`；勿提交 `.env`、大型 `data/*.bsp`
- 用户规则：最小 diff、匹配现有风格、不主动写无关 README

## 性能

- 批量时刻：用 `model_cache.get_model(when)`
- 太阳轨迹：`twilight.build_sun_track` 按日缓存，步长 10 分钟
- 3D 动画轨迹：`data/cache/trajectories/*.npz`；禁用 `--no-trajectory-cache`，清空 `--clear-trajectory-cache`
- 全览仍慢时：减 `--frames` 或 `--view inner`
