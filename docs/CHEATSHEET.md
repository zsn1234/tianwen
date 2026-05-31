# 天问 · 命令速查

## 安装

```bash
pip install -r requirements.txt
python scripts/download_ephemeris.py   # 可选 DE421
```

## 统一入口

| 命令 | 说明 |
|------|------|
| `python tianwen.py system --detail` | 太阳系全部天体位置 |
| `python tianwen.py sky` | 观星精简默认（一览+评分+月相+升落+晨昏光） |
| `python tianwen.py sky --full` | 观星完整输出 |
| `python tianwen.py sky --brief --at-night --city beijing` | 自动夜晚+一览 |
| `python tianwen.py view --view full` | 3D 全览动画 |
| `python tianwen.py app` | Streamlit 面板 |
| `python tianwen.py cache clear` | 清空缓存 |

## 观星常用

```bash
python sky.py --score --at-night --city shanghai --bortle 4
python sky.py --week --at-night
python sky.py --night-curve --chart --save output/night.png
python sky.py --deepsky --messier --ngc --gear binocular
python sky.py --stars --planets --events --chinese
python sky.py --eclipses --year 2026
python sky.py --iss --tips
python sky.py --export-dir output/obs_pack
python tianwen.py data fetch
python tianwen.py sky --exoplanets --nearby-stars --universe --data-status
python tianwen.py sky --chart --all-layers --chart-mode altaz --above-horizon --city beijing --save output/sky.png --no-show
python tianwen.py view --view sky --city beijing
python sky.py --report output/report.md
python sky.py --list-cities
python sky.py --list-dso
```

## 测试

```bash
pip install -r requirements-dev.txt
python -m pytest tests/ -q
```
