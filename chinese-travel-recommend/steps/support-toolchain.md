# 工具链与脚本纪律

> 脚本是唯一事实源；下面的表只是索引。

`scripts/` 下的每个脚本都是可直接运行的版本。同类任务先跑脚本；脚本报错就修脚本，不要在对话里手算一遍了事。

| 脚本 | 作用 | 典型用法 |
|---|---|---|
| `build_attractions.py` | 抓取公开榜单 → 解析 → 去重 → 打标签 → 维基补介绍，生成景点库 JSONL | `uv run --no-project scripts/build_attractions.py --enrich` |
| `attractions.py` | 查景点库：按省/类型/标签/关键词筛选，排除去过的地方，找同类替代；`--all --format compact` 输出整表快照（约 11k 字符） | `uv run --no-project scripts/attractions.py --similar 泸沽湖` |
| `fetch_rail_fares.py` | 12306 车次 + 各席别实价；自动带 cookie、核对实际发车站；空结果时提示「可能未开售」 | `uv run --no-project scripts/fetch_rail_fares.py 上海虹桥 泉州南 2026-11-25 O` |
| `fetch_flight_fares.py` | 同程机票列表实查：航班 + 最低可售起价；城市名自动转三字码，打印查询时间与来源；退出码 2 = 无直飞/未放票，3 = 需登录（国际/港澳台，先问用户） | `uv run --no-project scripts/fetch_flight_fares.py 杭州 丽江 2026-12-05 --limit 5` |
| `fetch_images.py` | Commons 批量抓图；限速、重试、md5 去重、尺寸校验 | `uv run --no-project scripts/fetch_images.py images manifest.tsv --sleep 4` |
| `fetch_images_search.py` | **多源检索抓图**（百度图片 / 必应图片 / Commons 搜索 / Commons 分类 / 维基首图 / Openverse），公开搜索引擎优先，各自限速 + 熔断 + md5 去重；不做题材判断 | `uv run --no-project scripts/fetch_images_search.py images manifest.tsv` |
| `verify_report.py` | 报告包静态自检（图片/重复/跨点位复用/外链/占位符/价格结构/季节与预算口径）；`--topup-tsv` 直接生成缺图补抓清单 | `uv run --no-project scripts/verify_report.py travel-report --topup-tsv topup.tsv` |
| `package_report.py` | 先自检再打 zip，保留顶层目录，排除中间文件 | `uv run --no-project scripts/package_report.py travel-report out.zip` |
| `optimize_images.py` | 把图片压到便于传输的体积（长边 ≤1400、JPEG q82）；实测 74.4 MB → 20.6 MB | `uv run --no-project scripts/optimize_images.py travel-report/images` |
| `fetch_geo.py` | 按名称查经纬度（维基 `prop=coordinates` + Wikidata P625 兜底），输出可粘进 `data.js` 的坐标 | `uv run --no-project scripts/fetch_geo.py geo.tsv --out geo.json` |
| `calc_budget.py` | 与页面同公式的预算复算（可传多个 `--rail`，人数按 `--rail` 个数；含 `groupTransport`） | `uv run --no-project scripts/calc_budget.py --rail 1500 --rail 925 --stay 350 --nights 5 --rooms 1 --food 120 --days 6 --local 30 --tickets 150 --exp 100 --group-transport 80 --buffer 10` |
| `lib.py` | 公共函数（UA、cookie、重试、md5） | 由其他脚本 import |

## 脚本纪律

脚本是唯一事实源：同类任务先跑脚本，脚本报错就修脚本，不要在对话里手算。依赖用 PEP 723 写在脚本头部（`requests` 负责 HTTP/重试，`json5` 解析 `data.js`，`Pillow` 校验图片），uv 会按脚本元数据自动安装，不要手动 `pip install`。

脚本依赖：`uv`（会自动选择本机 Python 3.11+）。不再需要 curl / jq / node / Git Bash；Windows 的 `cmd` 或 PowerShell 也能直接调 `uv`。
