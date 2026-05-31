# 天问 · 宇宙位置模型

从太阳系开始，用 Python 计算已知天体的实时位置。数据来自 **NASA JPL DE421** 星历（经 [Skyfield](https://rhodesmill.org/skyfield/) 加载）。

## 快速开始

```bash
pip install -r requirements.txt
python tianwen.py system          # 或 python main.py
python tianwen.py sky --score --city beijing --bortle 4
python tianwen.py view --view full
```

统一入口 `tianwen.py` 子命令：`system` | `sky` | `view` | `app`（Streamlit）。

- `python tianwen.py sky` — **精简默认**（今夜一览、评分、月相、升落、晨昏光）
- `python tianwen.py sky --full` — 输出全部观星模块

命令速查：[docs/CHEATSHEET.md](docs/CHEATSHEET.md) · 外部数据：[docs/DATA_SOURCES.md](docs/DATA_SOURCES.md) · Agent 指南：[AGENTS.md](AGENTS.md)

**离线可用**：无星历文件时自动使用 JPL 开普勒近似（精度足够做 3D 示意）。

**高精度**（可选）：将 `de421.bsp`（约 17 MB）放到 `data/` 目录：

```bash
python scripts/download_ephemeris.py
```

若 NASA 下载超时，请用浏览器从 [JPL 星历页](https://ssd.jpl.nasa.gov/ftp/eph/planets/bsp/de421.bsp) 下载后手动放入 `data/de421.bsp`。

输出 JSON：

```bash
python main.py --json
```

### 3D 可视化

```bash
pip install -r requirements.txt
python view.py
```

默认 **一体模式**：各行星完整彩色轨道 + 沿轨道运动的行星标记 + **邻近恒星与本星系群星系**（外圈方向示意，图例标真实距离）+ **循环播放**（以最慢天体公转一圈为周期）。

仅静态图（不播放动画）：

```bash
python view.py --static --save output/solar_system.png
```

内行星视图：

```bash
python view.py --view inner --scale true_au
```

导出动画 GIF：

```bash
python view.py --save-animation output/orbit.gif --frames 120
```

**公转周期**（避免「没跑完就跳回起点」）：

- 默认 **循环播放**；`--no-repeat` 播完停止
- 模拟时长 = **八大行星中公转最慢者** 跑完 1 圈（内行星≈火星 687 天，全太阳系≈海王星 ~6 万天；小行星/远日矮行星仍参与显示但不拉长周期）
- 不显示恒星/星系：`--no-cosmic`
- **12 光年恒星真距图**：`python view.py --view stellar`
- **太阳系 3D 交互**（推荐：俯视静态历元、可点选行星）：

```bash
python tianwen.py galaxy
# 或
python tianwen.py solar
# 导出静态 HTML
python galaxy_cli.py --kly-per-au 0.15 --open
```

交互操作：**黄道面俯视图**、**某一历元**的真实位置；拖动旋转、滚轮缩放、**点击**行星。侧边栏可调历元、轨道、**显示比例 (kly/AU)**。

**公转动画**请用 matplotlib 版（更稳定）：

```bash
python view.py --view full
python view.py --view inner --save output/inner.gif
```

`galaxy_cli.py --animate` 可尝试导出带动画的 HTML（实验性）。

```bash
python scripts/download_ephemeris.py   # 可选：安装 DE421 提高精度
```

- **银河系静态图**（matplotlib 3D，半径约 50 kly）：

```bash
python view.py --view galaxy
python view.py --view galaxy --save output/milky_way.png
```

```bash
python view.py --view inner          # 内行星
python view.py --view belt           # 小行星带（周期约以健神星为准）
python view.py --view giants         # 四巨行星及卫星
python view.py --view outer          # 外太阳系 + 宇宙示意
python view.py --view kuiper         # 柯伊伯带（冥王星一圈为周期参考）
python view.py --frame geocentric --view inner   # 地心坐标，地球在原点
python view.py --view stellar        # 邻近恒星
python view.py --view galaxy         # 银河系全景
python view.py --orbit-ref ceres --view belt
python view.py --no-repeat           # 不循环
python view.py --no-cosmic           # 仅太阳系
python view.py --no-trajectory-cache # 禁用轨迹磁盘缓存
python view.py --clear-trajectory-cache
```

银河系含约千亿颗恒星，无法逐颗建模；`galaxy` 视图用程序化星场覆盖银盘/银晕，并标注已知重要天体。

| `--scale` | 含义 |
|-----------|------|
| `true_ratio` | 默认全览：天体大小按真实直径比例 |
| `true_au` | 半径为真实 AU，配合 `--view inner` |
| `symbolic` | 示意大小，便于辨认 |

交互：拖动旋转 · 滚轮缩放。

## 坐标说明

| 项目 | 说明 |
|------|------|
| 原点 | 默认太阳质心；`--frame geocentric` 时地球在原点 |
| 坐标系 | 黄道 J2000（日心或地心） |
| 单位 | 天文单位（AU），1 AU ≈ 1.496×10⁸ km |
| 时刻 | 默认当前 UTC，可在代码中传入任意 `datetime` |

## 项目结构

```
tianwen/
├── main.py              # 命令行入口（--detail / --observe / --moon）
├── sky.py               # 观星：星空图、月相、行星高度
├── view.py              # 3D 可视化
├── solar_system/
│   ├── catalog.py       # 核心天体档案
│   ├── catalog_extra.py / catalog_extra2.py  # 扩展天体档案
│   ├── view_sets.py     # belt / giants / outer / kuiper 视图
│   ├── frames.py / observe.py   # 地心变换、观星表
│   ├── horizons.py      # 可选 Horizons API
│   ├── model.py         # 位置计算
│   ├── satellites.py    # 卫星轨道
│   ├── night_planner.py # 夜间曲线、最佳时刻
│   ├── stargazing.py    # 适宜度评分
│   ├── jpl_approx.py    # 离线开普勒
│   ├── cosmic.py / milky_way.py
│   └── visualize.py
└── requirements.txt
```

## 天体目录（约 113 颗）

| 类型 | 数量 | 包括 |
|------|------|------|
| 恒星 | 1 | 太阳 |
| 行星 | 8 | 水金地球火木土天海 |
| 卫星 | 59+ | 伽利略/土卫/天卫/海卫群、环区牧羊卫星、冥卫等 |
| 矮行星 | 14 | 冥王星、阿罗科斯、塞德娜、夸欧尔等 |
| 小行星 | 24+ | 灶神/智神/健神星、阿波菲斯、龙宫、特洛伊等 |
| 彗星 | 6 | 哈雷、67P、恩克、海尔-波普等 |

```bash
python main.py --list              # 列出全部 id 与类型
python main.py --observe           # 观星表（距地距离、距日角距、赤经赤纬）
python main.py --moon              # 月相
python sky.py                      # 全套观星（默认北京）
python sky.py --city shanghai --rise-set --tz 8
python sky.py --city beijing --rise-set --refracted    # 折射地平约 -0.566°
python sky.py --city beijing --rise-set --precise       # 全部逐时轨迹
python sky.py --ical output/sky.ics --rise-set --city 北京
python sky.py --plotly --save output/sky.html --city shanghai
python sky.py --twilight --city beijing
python sky.py --moon-calendar --year 2026 --month 6 --save output/moon_cal.pdf --no-show
python scripts/download_ephemeris.py   # 多镜像重试下载 DE421
python sky.py --list-cities

### 观星适宜度

```bash
python sky.py --score --city beijing
python sky.py --score --at-night --city beijing          # 自动选当晚最佳时刻
python sky.py --week --city shanghai --at-night          # 每晚各取最佳时刻
python sky.py --night-curve --city beijing --chart --save output/night.png
python sky.py --score --json --at-night --city beijing   # JSON 导出
python sky.py --report output/report.md --at-night --city beijing
python sky.py --brief --at-night --city beijing --gear binocular
python sky.py --chinese --deepsky --season --constellations --chart
python sky.py --list-dso --gear eye
python sky.py --full                    # 完整输出（旧默认行为）
python sky.py --stars --planets --events --messier --ngc --eclipses
python sky.py --iss --tips
python sky.py --export-dir output/obs_pack
python tianwen.py data fetch          # 下载系外行星/Gaia/矮行星等子集
python tianwen.py sky --exoplanets --universe --data-status
```
python tianwen.py cache clear
python scripts/clear_caches.py
```

综合 / **深空** / **行星** 三项 0–100 分；`--bortle 1–9` 设置光害（默认 5 郊区）。评分输出含简短**观星建议**。

```bash
python view.py --observe-mode all --city 上海 --bortle 6 --at-night
```

### Web 观星面板

```bash
pip install -r requirements.txt
python tianwen.py app
# 或 streamlit run app.py
```

面板含 **ISS 过境**、**观星技巧** 标签，适宜度页可打包 ZIP 资料包。

```bash
python sky.py --chart --save output/sky.png --no-show
python view.py --view sky --city guangzhou
python main.py --observe --min-elongation 20
python main.py --detail --type moon --parent jupiter
python main.py --frame geocentric  # 地心坐标输出
python scripts/fetch_horizons.py 499   # Horizons 查询冥王星（需网络）
python scripts/compare_horizons.py     # 八大行星开普勒 vs Horizons 误差表
```

扩展档案：`catalog_extra*.py`。全览动画对小行星/远日矮行星仅显示瞬时位置（不逐帧积分），以加快预计算。

```bash
python main.py --detail    # 位置 + 直径 + 公转周期 + 简介
python main.py --json      # 导出全部字段
```

## 在代码中使用

```python
from datetime import datetime, timezone
from solar_system import SolarSystemModel

model = SolarSystemModel()  # 当前时刻
# model = SolarSystemModel(when=datetime(2024, 6, 21, tzinfo=timezone.utc))

for pos in model.get_positions():
    print(pos.name_zh, pos.x_au, pos.y_au, pos.z_au)

print(model.as_dict())  # 字典，便于接 3D 可视化或「全宇宙」扩展
```

## 后续扩展方向

- **地心视角**：改为相对地球的坐标（观星、升落）
- **彗星 / 更多小行星**：Horizons API 或 `de440s.bsp`
- **Gaia 星表**：邻近恒星由示意坐标换为实测历元位置
- **动画性能**：远日天体可按 `--orbit-ref neptune` 固定周期，或减少预计算帧数
#   t i a n w e n  
 