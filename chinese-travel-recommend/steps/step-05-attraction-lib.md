# 步骤 5：景点库，先查库再联网

> 引用名：第 5 步。字段与维护方式见 `assets/attractions/README.md`。

## 5. 景点库：先查库，再联网，再谈推荐

`assets/attractions/attractions.jsonl` 是一个可查询的中国景点池（163 条起，字段见该目录 README）：
名称 / 别名 / 省份 / 城市 / 类型 / 标签 / 介绍（几十到两百多字）/ 一句话核心亮点 / 来源链接。
**候选景点不该由模型凭印象临时挑**——先查库，库里有就直接用；库里没有才联网补，补完写回库。
外部名单（`curated.jsonl`）里的「核心亮点」只补不覆盖：介绍缺失时用亮点兜底，有介绍时以介绍为准。

两种用法，按场景选：

| 场景 | 命令 | 成本 |
|---|---|---|
| 没有明确目标，要做横向比较 | `--all --format compact` 全量入上下文 | 163 行 ≈ 11.0k 字符（介绍 60 字）/ 15.7k（120 字），一次读完不算负担 |
| 有目标、要排除、要校验 | 按省/类型/标签/关键词过滤 | 只输出命中的几条 |

```bash
uv run --no-project scripts/attractions.py                              # 概览：多少条、哪些省份/类型/标签
uv run --no-project scripts/attractions.py --all --format compact        # 全量精简表，直接贴进上下文
uv run --no-project scripts/attractions.py --all --format compact --intro-chars 120
uv run --no-project scripts/attractions.py --province 浙江 --type 山岳
uv run --no-project scripts/attractions.py --tag 摄影 --tag 秋色          # 多标签是「同时满足」
uv run --no-project scripts/attractions.py --exclude 丽江,平遥            # 用户去过 → 直接排除
uv run --no-project scripts/attractions.py --similar 泸沽湖               # 同省同类型替代（没有则逐级回退并提示）
uv run --no-project scripts/attractions.py --suggest 8 --seed 7          # 每类抽 1 个，取前 N 条
uv run --no-project scripts/attractions.py --missing-intro               # 还缺介绍的条目
```

规则：

0. **先选模式**：用户没给方向、或要「这个季节哪里值得去」这类横向判断 → 全量入上下文，由你自己比对；
   用户点名、说过去过、或要求核对某一类 → 走过滤，别把 163 行都塞进去。
1. **第 0 问之后、组群之前先查库**：用户点名的地名用 `--name` 查（含别名），能查到就带着它的类型与卖点进入组群；
2. **用户说「去过 X / 不想去 X」**：`--exclude X` 排除，再用 `--similar X` 找同省同类型的替代，按第 8 步的规则**整群替换**；
3. **库里没有的景点**：`build_attractions.py --enrich` 或人工联网补介绍，写回库并注明 `sources[]`；不要用模型记忆硬写；
4. **库只回答「是什么、在哪、为什么值得」**；门票、开放时间、预约规则、限流仍按第 7、10 步实查官方公告，不得把榜单当公告；
5. 库里的介绍要**改写成本次行程语境**（与风土人情呼应），不要原样复制榜单的排比句。

维护：`build_attractions.py` 负责抓取/解析/去重/打标签/补介绍；`sources.md` 记录来源与可用性，
被反爬拦下的站点（知乎、百度百科、今日头条）不要写进 `SOURCES`。
