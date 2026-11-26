# 步骤 13–14：生成报告与地图

> 引用名：第 13 / 14 步。模板：`assets/report-template/`；图片口径：`steps/support-images.md`。

## 13. 交付物：从自带模板生成，不要从零写页面

模板在 `assets/report-template/`：完整的 `index.html + css + js` + 4 张 SVG 占位图，**空数据也能直接打开**。
分享本 skill 时不需要附带任何成品报告——模板就是全部前端代码。

```bash
# 如果澄清循环第 7 步「落库 + 复制模板」已经复制过，跳过这一步
cp -r <skill-dir>/assets/report-template ./travel-report
```

```text
travel-report/
  index.html          # 结构已定，通常不改
  css/style.css       # 视觉系统，改配色再动
  js/data.js          # ★ 只改这个：画像 / 每个地点一份完整方案 / 行程 / 票价
  js/app.js           # 渲染逻辑，通常不改（加地图时改这一段）
  images/             # 删掉占位图，放真实图片（张数口径见 steps/support-images.md）
  README.md           # 改法、字段说明
```

**开箱三步**

1. `cp -r` 模板到输出目录（澄清阶段已复制就跳过）；
2. 改 `js/data.js`：`meta.isTemplate`、`title`、`chips`、`clusters`、`plans` 换成真数据；
3. 按 `manifest.tsv`（一行一个点位：`slug|检索词|目标张数|最小宽度`）抓图进 `images/`，再删掉 `placeholder-*.svg`：
   ```bash
   uv run --no-project scripts/fetch_images_search.py <report-dir>/images manifest.tsv --sources web,bing,commons
   ```
   清单列与图源规则见 `steps/support-images.md`；`fetch_images.py` 只在已经知道 Commons 精确文件名时用（清单是 `slug|File:xxx|宽度`），不要拿它跑关键词。

模板自带两个保护：`meta.isTemplate: true` 时页面顶部挂红色横幅，`verify_report.py` 也会警告。
**改完数据务必置为 `false`**，否则会把占位数据当成品交付。

硬性要求：
- **每个推荐的地点，都要有一份完整方案**（行程 / 景点 / 交通 / 费用四项齐全），用户自己切换比较；只给 1–2 个写详情、其余一句话点评 = 不合格。用户明确不要方案的闭园/已去过候选除外：只出原因卡或进「已替你排除」表。
- **每个方案必须带 `sources`**：数组，元素形如 `{ claim, source, date }`，至少 3 条，覆盖该地点最关键的结论（开园/停止入场/预约放行时间/票价/限流）；每条关键结论的 `source` 里必须有两个独立来源，用「 + 」连接。页面「本方案情报来源」只在 `p.sources` 非空时渲染——不写这个数组，等于所有关键结论在页面上没有出处；
- 每个方案带一张**路线地图**（离线可开，见第 14 步）；
- `file://` 直接可开（不用 ES module、不用 fetch 读本地 JSON）；
- 图片本地化，`<img>` 必须写 `alt`，`loading="lazy"`；
- **图片**：免署名、每张必须是该地点本身、一张图只给一个点位用、抓完逐张目检——口径与流程见 `steps/support-images.md`。带图片的报告不可公开发布。
- 费用表区分「实查/估算」，并逐人列出人均与总额；大额体验项目单独标价；
- 移动端 390px 无横向溢出（表格放滚动容器，网格子项 `min-width:0`）。

## 14. 地图：实现与自检（模式已在输入契约确定）

已核实（2026-11）：没有能「单文件离线 + 免 key」的现成瓦片方案。模板提供两条路，按输入契约里用户选定的模式实现：

| 模式 | 适用 | 代价 |
|---|---|---|
| `svg`（默认） | 所有人；要双击即开、本地打开 | 示意地图，不是真实底图 |
| `amap`（可选） | 用户有高德 JS API key、能联网 | 需要 key；`file://` 可能被域名白名单限制；加载失败自动回退 SVG |

**A. SVG（默认）**
1. `data.js` 给每座城、每个景点补 `geo: { lat, lng }`（小数 3 位够用）；
2. `app.js` 做等距圆柱投影：`x = lng * cos(lat0)`、`y = -lat`，再线性缩放到 `viewBox`；
3. 画三层：城市间路线（折线）、景点序号圆点、名称；点位太密时做小幅屏幕避让（`geo.jx/jy`），图注写「密集点位有避让」；
4. 文案必须写「示意地图 · 按经纬度投影绘制，非瓦片底图」；
5. 页面内不要出现 `http(s)` 图片引用，离线自检会拦。

**B. 高德在线（用户提供 key 时）**
1. `meta.mapMode: "amap"`、`meta.amapKey: "<用户的 key>"`，需要安全密钥时加 `meta.amapSecurity`；
2. 模板动态加载 `https://webapi.amap.com/loader.js`，画城市折线 + 景点序号标记；
3. 报告顶部写明「地图需联网」；加载失败自动切回 SVG 并在图注说明；
4. 没 key 就**先单独要 key**（见 `steps/contract-map.md`），用户明确说「先用离线」再降级为 SVG，**不要用静态图 API 假装离线**。

自检要加一条：`mapMode: "svg"` 时地图容器坐标齐全且无外链图片；`mapMode: "amap"` 时 `amapKey` 非空。

**备选地图方案（能力对比）**

| 方案 | 需要什么 | 离线能否用 | 结论 |
|---|---|---|---|
| 离线 SVG（默认） | 无 | 是，`file://` 双击即开 | 始终可用；只是示意图 |
| 高德 JS API 2.0 | web 端 key（免费配额；**¥5 万/年是商用授权，个人非商用不需要**） | 否，需联网 | 可用；`file://` + Chrome 可加载 `AMap v2.0`；`file://` 的 referer 白名单可能拦，失败自动回退 SVG |
| 天地图 WMTS | 免费注册 key | 否 | 瓦片为国内节点，`file://` 下同样受 referer 限制 |
| Leaflet + OSM/Carto 瓦片 | 免 key | 否（瓦片在线） | OSM 官方瓦片政策禁止批量下载；国内访问不稳，仅适合海外用户 |
| MapLibre + PMTiles | 自备 `.pmtiles` 文件 | 是（需随包带几 MB 文件） | 唯一「真离线底图」路线；需要预先切图，报告体积变大 |

**不要**用高德/百度「静态图 API」把一张 PNG 贴上去冒充交互地图；也**不要**为省事把 OSM 瓦片塞进「离线」报告——`file://` 打开就是白屏。

> 浏览器差异：omp 自带 headless WebKit 没有 TLS，无法加载任何 `https` 资源，**不能**用它验证在线地图；验证在线地图必须用真实 Chrome/Edge（`browser.open({ app: "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe" })`）。
