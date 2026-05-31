# 外部天文数据源

天问**不提供**也**无法提供**「全宇宙全部星球完整资料」的单一文件。天文学数据分散在多个机构维护的动态数据库中，且持续更新。

本项目的 `data/catalog/` 目录用于缓存**与观星、太阳系教学相关的可下载子集**。

## 采集命令

```bash
# 完整子集（需联网，约数分钟）
python tianwen.py data fetch

# 小样本（适合测试 / 演示）
python scripts/fetch_catalog_data.py --sample-only

# 查看缓存状态
python tianwen.py data status

# 宇宙尺度说明（静态 + 引用）
python tianwen.py data universe
```

## 太阳系本地 CSV（用户维护）

| 文件 | 说明 |
|------|------|
| `data/catalog/bodies.csv` | 恒星/行星/矮行星/小行星/彗星静态档案 |
| `data/catalog/moons.csv` | 天然卫星轨道与尺寸 |
| `data/catalog/kepler_elements.csv` | 开普勒 12 元（覆盖 `jpl_approx` 同名键） |
| `data/catalog/rings_and_zones.csv` | 行星环、小行星带/柯伊伯带等示意参数 |

项目根目录同名文件亦可；优先读取 `data/catalog/`。存在 `bodies.csv` + `moons.csv` 时，`catalog.py` **自动采用 CSV 目录** 替代内置 112 体列表。

```bash
python -c "from solar_system.catalog_csv import catalog_csv_summary; print(catalog_csv_summary())"
```

## 数据源一览

| 文件 | 来源 | 内容 | 规模说明 |
|------|------|------|----------|
| `exoplanets_ps.json` | [NASA Exoplanet Archive](https://exoplanetarchive.ipac.caltech.edu/) TAP `ps` 表 | `default_flag=1` 默认行星解 | ~6000+ 颗已确认行星，非全部候选体 |
| `exoplanets_sample.json` | 同上 | 距离 <30 pc 子集 | 仓库可附带小样本 |
| `nearby_stars_gaia.json` | [Gaia DR3](https://gea.esac.esa.int/) TAP | 高视差邻近星 | 银河系千亿恒星中的极小样本 |
| `dwarf_planets_sbdb.json` | [JPL SBDB](https://ssd.jpl.nasa.gov/sbdb.cgi) | 5 颗 IAU 矮行星等 | 不含百万小行星 |
| `neo_nhats_summary.json` | [JPL NHATS](https://cneos.jpl.nasa.gov/nhats/) | 可访问 NEA 中最亮 80 条 | 完整 NEA 数千，SBDB 更小天体更多 |
| `universe_stats.json` | 项目整理 | 尺度说明与参考链接 | 静态教育文本 |

## 观星 CLI

```bash
python tianwen.py sky --data-status
python tianwen.py sky --universe
python tianwen.py sky --exoplanets --max-dist-pc 20
python tianwen.py sky --exo-habitable
python tianwen.py sky --nearby-stars
python tianwen.py sky --small-bodies
```

## 使用政策

- JPL SSD API：请**串行**请求，勿并发（见 [Fair Use](https://ssd-api.jpl.nasa.gov/doc/)）。
- 数据可能有版本字段变化，请定期 `data fetch` 更新。
- 系外行星位置为**宿主星** J2000 坐标，未含自行长期修正。

## 未纳入（可后续扩展）

- TESS / KOI 候选体全表
- 全 Gaia 18 亿源
- 变星 / 瞬变 alert（AAVSO、TNS）
- OpenNGC 完整深空目录替换静态梅西耶表
