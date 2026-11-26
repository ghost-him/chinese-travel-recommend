# chinese-travel-recommend

**English** · [简体中文](README.zh-CN.md)

Turn a vague "where should we go for the holiday?" into a **bookable, offline, illustrated HTML report**.

It does not hand you a list of ten trending cities. It asks the questions that actually decide the trip, filters out destinations that cannot work, scores the rest against *your* weights, quotes only prices it really looked up, and ships a folder you double-click (itinerary, real photos, rail/air prices, cost table, route map).

Built for travel inside mainland China: it knows the 12306 presale window, Chinese holiday pricing, and carries a queryable library of 163 domestic attractions.

- Version: **1.9.0** · License: MIT
- Methodology lives in [`chinese-travel-recommend/SKILL.md`](chinese-travel-recommend/SKILL.md) (index: positioning, hard gates, workflow table) with the step-by-step detail in [`chinese-travel-recommend/steps/`](chinese-travel-recommend/steps/); this file covers **how to use it, what it produces, and where it stops**

---

## When to use it

| You say | It does |
|---|---|
| "5 days off around National Day, leaving from Hangzhou — where can we go?" | Bounds the radius by trip length, proposes at least five mutually exclusive location combos, each with a full plan (closed/visited places you decline get a reason card instead) |
| "I'm in Beijing, my friend is in Guangzhou — where should we meet?" | Asks how to split the budget first (shared / per-person caps / uniform cap) instead of forcing one person's cap on the other |
| "¥4,000 per person — is that enough?" | Flags destinations over the cap instead of dropping them; **places you named are exempt**, and un-named ones may exceed by up to ¥3,000 per person before being dropped |
| "We talked about going to Dunhuang" | Dunhuang must appear as a candidate with its own complete plan |
| "I've already been to half of these" | Shows the shortlist before digging; confirmed visited/disliked clusters are replaced as a whole |
| "Harbin in July" | Runs the season gate; Ice World is flagged off-season instead of being quietly scheduled |

Not a good fit: a plain list of attractions (too heavy), in-city routing only (a maps app is faster), or booking on your behalf (this skill checks prices, it does not purchase).

---

## Quick start

```text
Use chinese-travel-recommend to plan: 5 days off, I leave from Hangzhou East,
my friend from Guangzhou South, budget ¥4,000 per person.
```

The agent asks a few rounds of questions — not twelve at once:

1. **Question 0**: have you and your companion already talked about places you want to go? Any shortlist? Every place mentioned becomes a candidate; closed or already-visited ones get a second confirmation before a full plan is written.
2. **Five required fields**: origin (city + station/airport), companions and their origins, departure date, return date (trip length is derived), budget cap.
3. **Budget mode**: shared total / per-person caps / uniform cap — travelers rarely have the same distance or income.
4. **Map mode**: offline SVG (default, opens by double-click) or an AMap JS API key (needs network, user-provided).

Then it restates all seven confirmations (including map mode) and waits for your OK. **Missing any field stops the process — it will not fill gaps with sample data.**

Requirements: [`uv`](https://docs.astral.sh/uv/) and Python 3.11+. Every script declares its own dependencies in a PEP 723 header, so `uv` installs them on the fly; no `pip install`, no Node, no Git Bash required.

---

## Flow

```mermaid
flowchart TD
  A[Question 0<br/>existing shortlist] --> B[5 required fields<br/>+ budget mode + map mode]
  B --> C[Season gate<br/>off-season / closed first]
  C --> R[Restate confirmation<br/>7 items including map]
  R --> D[Hard filter<br/>transit / budget / climate]
  D --> E[Clustering<br/>same or adjacent province]
  E --> F[Sub-agent pre-check<br/>per attraction: hours / entry / booking]
  F --> G[Shortlist review<br/>confirmed visited/unwanted → replace; no reply = unconfirmed]
  G --> H[Weighted scoring<br/>overrun by budget mode]
  H --> I[Local first-hand research<br/>pitfalls / timing / local food]
  I --> J[Itinerary + attraction cards]
  J --> K[12306 trains + Tongcheng domestic / Ctrip international flights]
  K --> L[Generate HTML + map]
  L --> M[verify_report.py]
  M --> N[Sub-agent final review]
  N --> O[Package zip]
```

Non-negotiable steps:

- **Season gate** — every cluster carries `seasonStatus` (`ok` / `off` / `closed`); off-season is marked; closed is dropped unless the user named it, in which case a second confirmation decides whether a plan is written.
- **Pre-check** — prompt at `chinese-travel-recommend/prompts/season-factcheck.md`, verified **per attraction**: open today, which gate, last entry, booking method, season mismatch.
- **Shortlist review** — the cluster list goes to you before research; confirmed visited/unwanted clusters are replaced whole, while no-reply stays with an explicit "unconfirmed" note.
- **Final review** — prompt at `chinese-travel-recommend/prompts/final-review.md`; a `FAIL` must be fixed before packaging.

---

## What you get

```
travel-report/
├─ index.html          # opens offline (except amap mode)
├─ css/style.css
├─ js/data.js          # ★ the only file to edit: profile / clusters / itinerary / fares
├─ js/app.js           # rendering logic
├─ images/             # 4–6 per attraction (6–10 for landmarks); shortfalls topped up before delivery, no attribution needed
└─ README.md           # sources, assumptions, how to edit
```

Inside the report:

- **Location scorecard**: seven weighted dimensions, season status, whether you named it, budget overrun.
- **A complete plan per location combo**: day-by-day itinerary, attraction cards (intro + ticket + duration + hours + **status + gate** + how to get there + one practical tip), rail/flight options with fares, cost calculator. Closed/visited places you explicitly decline a plan for get a reason card or an "excluded for you" entry instead.
- **Attraction-level season warnings**: closed or off-season items get a badge and a top-of-plan alert — never buried in a tip.
- **Fare provenance**: query time + reference travel date + verified/estimated, plus "not yet on sale" instead of "no train".
- **Route map**: SVG projected from real coordinates by default; AMap only with the user's key, with automatic fallback.
- **Cost calculator**: changing per-person rail fare, room rate or headcount recomputes instantly; overrun is judged under `shared` / `per_person` / `uniform`.

---

## Repository layout

Paths are relative to this README; the skill itself lives in `chinese-travel-recommend/`.

| Path | Purpose |
|---|---|
| `chinese-travel-recommend/SKILL.md` | Index: positioning, hard gates, 16-step workflow table, pointers to `steps/` |
| `chinese-travel-recommend/steps/` | The methodology itself, one rule per file: four `contract-*.md` (input gate, clarify loop, map mode, season gate), twelve `step-*.md` covering steps 1–16, four `support-*.md` (images, toolchain, anti-patterns, output format) |
| `chinese-travel-recommend/prompts/season-factcheck.md` | Per-attraction fact-check prompt used before showing the shortlist |
| `chinese-travel-recommend/prompts/final-review.md` | Whole-report review prompt used before delivery |
| `chinese-travel-recommend/assets/report-template/` | Report template, opens with empty data; includes four SVG placeholders |
| `chinese-travel-recommend/assets/attractions/` | Attraction library: `attractions.jsonl` (163 entries), `curated.jsonl`, field docs |
| `chinese-travel-recommend/scripts/` | Python toolchain (see below) |

### Toolchain

| Script | Purpose |
|---|---|
| `build_attractions.py` | Scrape public rankings → parse → dedupe → tag → enrich intros → JSONL |
| `attractions.py` | Query the library by province/type/tag/keyword; exclude visited, find alternatives; `--all --format compact` dumps the whole pool |
| `fetch_rail_fares.py` | 12306 trains and per-class fares, with cookie handling and real departure-station checks |
| `fetch_flight_fares.py` | Live flight list + lowest bookable fare from the Tongcheng (ly.com) domestic list; city names auto-mapped to IATA codes, no login; exit `3` for login-gated international routes |
| `fetch_images.py` | Bulk Commons download by exact file name; rate limit, retry, md5 dedupe |
| `fetch_images_search.py` | Multi-source image search (Baidu / Bing / Commons / Commons categories / Openverse / Wikipedia lead image), public search engines first; no topic filtering — the AI inspects every image |
| `fetch_geo.py` | Name → coordinates (Wikipedia coordinates, Wikidata P625 fallback) |
| `optimize_images.py` | Downscale/compress images before packaging |
| `verify_report.py` | Static self-check: files, images, duplicate images, external links, placeholders, price structure |
| `package_report.py` | Self-check then zip, keeping the top-level folder |
| `calc_budget.py` | Recompute the budget with the same formula as the page |
| `lib.py` | Shared helpers (HTTP session, retry, md5) |

---

## Running scripts manually

```bash
cd chinese-travel-recommend

# Rail fares (beyond the ~14-day 12306 presale window it reports "not on sale", not "no train")
uv run --no-project scripts/fetch_rail_fares.py 上海虹桥 黄山北 2026-11-25

# Flight fares (Tongcheng domestic list; city names or IATA codes; exits 2 when no direct flight, 3 when login is required)
uv run --no-project scripts/fetch_flight_fares.py 杭州 丽江 2026-12-05 --limit 5
uv run --no-project scripts/fetch_flight_fares.py --from-code PVG --to-code PEK 2026-12-05 --json

# Images: manifest lines are slug|Commons file name|width
uv run --no-project scripts/fetch_images.py ../travel-report/images manifest.tsv --sleep 4

# Top up images (existing files are kept, numbering continues)
uv run --no-project scripts/fetch_images_search.py ../travel-report/images more.tsv

# Attraction library
uv run --no-project scripts/attractions.py --province 浙江 --type 山岳
uv run --no-project scripts/attractions.py --exclude 丽江,平遥 --province 云南
uv run --no-project scripts/attractions.py --all --format compact

# Self-check → package
uv run --no-project scripts/verify_report.py ../travel-report
uv run --no-project scripts/package_report.py ../travel-report out.zip
```

---

## Design stances

| It insists on | Why |
|---|---|
| Ask before producing; never fill gaps with samples | A plan built on invented inputs dies at the booking page |
| Every price carries a query time and source | "About ¥500" is the least useful sentence in travel planning |
| Ask for the budget mode instead of defaulting to the worst case | Different distances and incomes; one person's cap is not the other's |
| Season gate before scoring | Recommendations that ignore seasons are wrong no matter how well written |
| Verify opening hours, gates and last entry per attraction | "It was closed" and "wrong gate, one hour detour" are the most common failures |
| Clusters stay within one or adjacent provinces | Cross-country "clusters" spend more time in transit than at the destination |
| A complete plan for every location combo (unless you declined one for a closed/visited place) | Detailing only the top pick makes the choice for the user |
| 4–6 images per attraction (6–10 for landmarks) | Two images read like a catalogue, not a report |
| Offline SVG map by default | Tile maps need network or tens of MB; AMap stays an opt-in enhancement |

---

## Known limits

- **The SVG map is a schematic projection**, not tiles: it shows relative positions and how segments connect, not streets. For a real basemap use `mapMode: "amap"` with your own key — it needs network and `file://` may hit the key's referer allowlist.
- **12306 presale is about 14 days**: for later dates the report quotes the same train's most recent available fare, labels the reference date, and notes that rail fares are usually stable; confirm seat availability once sales open.
- **Domestic flight fares are looked up live on Tongcheng (ly.com)**: `fetch_flight_fares.py` returns the flights and lowest bookable fare for the exact date. The number is the list "from" price for the cheapest cabin; baggage, changes and the final total are confirmed on the booking page. If Tongcheng shows no data (no direct flight, not yet on sale, or a captcha), the report says so and falls back to a marked estimate instead of inventing a flight.
- **International flights use Ctrip's web list**: for international/regional routes the script exits `3` and returns a Ctrip list URL (`source: "ctrip_web"`). The skill opens it in a browser and reads the flight cards; Ctrip's international list works anonymously in testing. If Ctrip shows a login prompt, the skill asks the user first: log in in a visible browser and continue, or decline and use public web prices marked `estimated` ("not a live quote").
- **Hotels and some tickets are estimates**: marked `estimated` with ranges; no fake precision.
- **Attraction status changes**: strong winds close the Tianchi, museums close temporarily, cable cars go into maintenance. Status is as-of-check-time; confirm official notices before departure.
- **Itineraries are approximate, not minute-level**: opening hours, transport and queues can change. Treat the report as a skeleton and cross-check recent notes on Xiaohongshu, Dianping and other travel platforms before booking.
- **Deep single-city travel** is supported for a few cities with enough depth (Beijing, Xi'an, Chengdu, Hangzhou), but the skill is optimized for comparing candidate clusters; single-city itineraries are still approximate.

---

Reports are decision support, not a booking guarantee. Fares, tickets and opening hours change; confirm with official channels before paying, especially on holidays.
