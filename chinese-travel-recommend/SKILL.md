---
name: chinese-travel-recommend
description: 按用户画像、出行时间、假期长度、同行者所在地推荐目的地，并交付可直接打开的图文 HTML 报告（行程、风土人情、交通票价、费用估算、路线地图）。用于「元旦/春节去哪」「帮我规划几天行程」「多人从不同城市出发在哪会合」「预算 X 元能去哪」这类请求。
license: MIT
triggers:
  - 用户给出日期/假期长度，询问去哪、怎么排、要花多少钱
  - 多个出发地需要选一个会合目的地
  - 用户已经聊过 / 已经心仪某个目的地，需要在它和别处之间做比较
  - 需要本地打开、可私发给同行者查看的行程报告（含图片、票价、费用、地图）；带图片的版本不可公开发布或公开分享
tools:
  - bash（调用 uv / Python 脚本）
  - uv（Python 3.11+；脚本用 PEP 723 声明依赖，优先用 requests/json5/Pillow 等成熟库，不硬搓标准库）
  - 浏览器（验证渲染）
---

# 中文旅行推荐（chinese-travel-recommend）

**定位：个人使用的行程报告。** 报告只给用户自己和同行者看，**不得公开发布、不得作为公开内容传播**；带图片的版本不可公开分享。因此图片可以直接用网络上抓到的图，**不需要署名、不需要按许可筛选**——唯一硬要求是：图必须是这个地点本身的实景。

## 这份 skill 怎么读

1. **本文件只讲定位、硬门槛和工作流总表**，细则全在 `steps/`。执行第 N 步前，先打开总表里对应的文件。步号就是引用名：正文出现的「见第 N 步」都指回总表。
2. 路径都相对 skill 根目录；在 omp 里即 `skill://chinese-travel-recommend/steps/<文件名>`。
3. **一个规则只写一处**：预算算式在 `steps/step-04-meet-cost.md`，季节判定在 `steps/contract-season.md`，群数公式在 `steps/step-06-clustering.md`，图片口径在 `steps/support-images.md`，票价纪律在 `steps/step-12-fares.md`，验证条目在 `steps/step-15-16-verify-deliver.md`。其余文件只放一句话指针。
4. **改规则时只改权威文件**；发现别处还有旧数字/旧口径，就地改成指针，不要两份都留着。历史教训：「预算公式、图片张数、群数」曾被复制到四五处，改一处漏四处。
5. **例外是镜像**：子 agent 提示词、模板 README、校验脚本拿不到上文，必须自包含，所以它们各自复述一份数字。改权威文件后按下表同步，并 `grep` 旧数字确认清零：

   | 改了 | 必须同步 |
   |---|---|
   | 预算公式 / 容差 / 分摊 | `prompts/final-review.md`、`assets/report-template/README.md`、`scripts/calc_budget.py`（公式）、`scripts/verify_report.py`（字段与结构，不复算金额也不判容差） |
   | 图片张数 / 一图一用 / 地标 tag | `prompts/final-review.md`、`assets/report-template/README.md`、`steps/support-anti-patterns.md`、`scripts/verify_report.py` |
   | 群数公式 / 展示名规则 | `prompts/final-review.md`、`assets/report-template/README.md`、`scripts/verify_report.py` |
   | 季节状态 / 二次确认 | `prompts/season-factcheck.md`、`prompts/final-review.md`、`assets/report-template/README.md` |

   本文件的「硬门槛速查」表也是镜像（群数公式、图片张数），改权威文件时一起改。

6. 开工前把 `contract-*.md` 四份读完；`support-*` 随用随查。子 agent 提示词是独立文件（`prompts/`），不塞进流程文档。

## 目录结构

```
chinese-travel-recommend/
├─ SKILL.md                        # 本文件：定位 / 硬门槛 / 工作流总表
├─ steps/
│  ├─ contract-input.md            # 输入契约：Gate / 第 0 问 / 必填字段 / 预算口径 / 建议字段
│  ├─ contract-clarify.md          # 澄清循环：状态机 / 提问模板 / 「随便」/ 终止条件 / 落库
│  ├─ contract-map.md              # 地图模式：SVG / 高德 key 的确认与追问
│  ├─ contract-season.md           # 季节门槛：ok / off / closed 判定与二次确认
│  ├─ step-01-03-window-filter.md  # 步骤 1–3：定窗口 / 季节复核 / 硬筛
│  ├─ step-04-meet-cost.md         # 步骤 4：会合成本 + 唯一费用公式 + 排序
│  ├─ step-05-attraction-lib.md    # 步骤 5：景点库
│  ├─ step-06-clustering.md        # 步骤 6：组群（含单城深度）
│  ├─ step-07-precheck.md          # 步骤 7：子 agent 预审
│  ├─ step-08-candidate-review.md  # 步骤 8：候选回看
│  ├─ step-09-scoring.md           # 步骤 9：打分
│  ├─ step-10-local-intel.md       # 步骤 10：本地一手资料
│  ├─ step-11-itinerary-cards.md   # 步骤 11：行程与景点卡片
│  ├─ step-12-fares.md             # 步骤 12：交通与票价
│  ├─ step-13-14-report-map.md     # 步骤 13–14：报告生成与地图实现
│  ├─ step-15-16-verify-deliver.md # 步骤 15–16：验证清单 / 复审 / 打包
│  ├─ support-images.md            # 图片：图源 / 目检 / 补抓 / 一图一用
│  ├─ support-toolchain.md         # 工具链与脚本纪律
│  ├─ support-anti-patterns.md     # 反模式
│  └─ support-output-format.md     # 输出格式
├─ assets/report-template/         # 报告模板（index.html + css + js + 占位图）
│  └─ README.md                    # 模板怎么填
├─ assets/attractions/             # 景点库（可查询的中国景点池）
│  ├─ attractions.jsonl            # 主库：名称/别名/省份/类型/标签/介绍/亮点/来源
│  ├─ curated.jsonl                # 外部名单：核心亮点与别名（只补不覆盖）
│  ├─ sources.md                   # 来源与可用性（构建脚本生成）
│  └─ README.md                    # 字段说明与用法
├─ prompts/                        # 子 agent 提示词（独立文件）
│  ├─ season-factcheck.md          # 第 7 步预审提示词
│  └─ final-review.md              # 第 16 步复审提示词
├─ scripts/                        # Python（PEP 723 声明依赖，uv 直接跑；见 steps/support-toolchain.md）
│  ├─ build_attractions.py        ├─ fetch_geo.py
│  ├─ attractions.py              ├─ optimize_images.py
│  ├─ fetch_rail_fares.py         ├─ verify_report.py
│  ├─ fetch_flight_fares.py       ├─ package_report.py
│  ├─ fetch_images.py             ├─ calc_budget.py
│  ├─ fetch_images_search.py      └─ lib.py
└─ tests/                          # 脚本单测（如 test_fetch_flight_fares.py）
```

模板自带全部前端代码，**skill 本身可独立分享，不需要附带任何成品报告**；生成的带图片报告不可公开发布。

## 硬门槛速查

任一条不满足就不交付；判定细节一律以右侧文件为准。

| 门槛 | 判定 | 权威文件 |
|---|---|---|
| 输入 Gate | 第 0 问已问（用户说「没有」也要复确认）；5 个硬字段 + 预算口径 + 地图模式齐全；无内部矛盾；复述已确认。缺一项就停 | `steps/contract-input.md`、`steps/contract-clarify.md`、`steps/contract-map.md` |
| 季节 | 每个候选有 `seasonStatus`；`closed` 未获用户确认不进方案；不出现反季推荐 | `steps/contract-season.md` |
| 候选数量 | ≥ 用户点名数 + max(3, 5 − 点名数)，且总数 ≥5；同省或相邻省、相邻站 ≤2 小时、风格互斥 | `steps/step-06-clustering.md` |
| 完整方案 | 每个推荐地点一份（行程 / 景点 / 交通 / 费用），用户明确不要的闭园·去过候选除外 | `steps/step-13-14-report-map.md` |
| 费用 | 页面 / `calc_budget.py` / 复审共用同一条公式；金额不许手写 | `steps/step-04-meet-cost.md` |
| 票价 | 只有实查才写具体数字，并带查询时间与适用日期 | `steps/step-12-fares.md` |
| 图片 | 每点位 4–6 张（地标/世遗/5A 6–10），逐张目检，不足补抓，一图一用 | `steps/support-images.md` |
| 两次子 agent | 给用户看名单前预审；交付前复审必须 `PASS` | `steps/step-07-precheck.md`、`steps/step-15-16-verify-deliver.md` |

## 工作流总表（16 步）

> 16 步按顺序执行，**步号就是引用名**。
> **前置检查**：回到输入契约——第 0 问已问、5 个硬字段 + 预算口径 + 地图模式齐全、无矛盾、季节门槛已过、且用户已确认复述。任一条不满足，停在 `steps/contract-clarify.md` 继续问，不进入第 1 步。

```mermaid
flowchart LR
  C["输入契约<br/>Gate · 澄清 · 地图 · 季节"] -->|字段齐 + 复述确认| A["筛选<br/>步 1–4"]
  A -->|过季节与硬筛| B["候选<br/>步 5–8"]
  B -->|名单过用户回看| D["内容<br/>步 9–12"]
  D -->|方案齐 + 票价实查| E["交付<br/>步 13–16"]
```

| 步 | 做什么 | 文件 |
|---|---|---|
| 1 | 定窗口：日期 → D 天 N 晚，标法定假期溢价 | `steps/step-01-03-window-filter.md` |
| 2 | 季节门槛复核：补齐候选的季节信息与判定 | 同上 |
| 3 | 硬筛：在途比例 / 气候冲突 / 换店次数 / 预算风险 / 证件 | 同上 |
| 4 | 多出发地会合成本：`cost_i` / `total_i` / `over_i` + 按预算口径排序 | `steps/step-04-meet-cost.md` |
| 5 | 景点库：先查库，缺了才联网补 | `steps/step-05-attraction-lib.md` |
| 6 | 组群：地点组合、数量公式、地理邻近、单城深度 | `steps/step-06-clustering.md` |
| 7 | 子 agent 预审：景点级状态、入口、预约、季节错配 | `steps/step-07-precheck.md` |
| 8 | 候选回看：让用户划掉去过 / 不想去的，整群替换 | `steps/step-08-candidate-review.md` |
| 9 | 打分：7 维加权 + 「为什么不是第二名」 | `steps/step-09-scoring.md` |
| 10 | 本地一手资料：本地人视角、每条结论 ≥2 个独立来源 | `steps/step-10-local-intel.md` |
| 11 | 行程编排与景点卡片：九项齐全 | `steps/step-11-itinerary-cards.md` |
| 12 | 交通与票价：12306 / 同程 / 携程网页实查 | `steps/step-12-fares.md` |
| 13 | 生成报告：复制模板，只改 `js/data.js` | `steps/step-13-14-report-map.md` |
| 14 | 地图：SVG 默认，高德可选，含自检 | 同上 |
| 15 | 验证清单：脚本能判的以 `verify_report.py` 为准 | `steps/step-15-16-verify-deliver.md` |
| 16 | 二次审核 + 打包：`reviewer` 出 `PASS` 才打 zip | 同上 |

## 交付

一份双击可开的 `travel-report/`（`index.html` + `data.js` + `images/`）和一个 zip，另附对话内的文字版结论。文字版按 `steps/support-output-format.md` 输出。

## 参考

- 反模式清单：`steps/support-anti-patterns.md`
- 工具链与脚本纪律：`steps/support-toolchain.md`
- 输出格式：`steps/support-output-format.md`
- 子 agent 提示词：`prompts/season-factcheck.md`（第 7 步）、`prompts/final-review.md`（第 16 步）
