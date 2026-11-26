#!/usr/bin/env -S uv run --no-project --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["requests>=2.32", "beautifulsoup4>=4.12"]
# ///
"""同程机票列表页实查国内航班与最低可售票价（只读，不登录、不下单）。

用法：
  uv run --no-project scripts/fetch_flight_fares.py 杭州 丽江 2026-12-05
  uv run --no-project scripts/fetch_flight_fares.py 上海 北京 2026-12-05 --limit 5
  uv run --no-project scripts/fetch_flight_fares.py --from-code PVG --to-code PEK 2026-12-05 --json

城市名会自动换成三字码；也可以直接写机场/城市三字码（SHA、PVG、BJS……）。
输出（TSV）：航班号 / 出发 / 到达 / 历时 / 起价(元) / 舱位折扣

范围：只覆盖大陆国内航线。国际/港澳台航线会直接报错，并提示改用携程网页列表
（`https://flights.ctrip.com/online/list/oneway-<dep>-<arr>?depdate=YYYY-MM-DD`，匿名可查）。

口径：价格是同程列表页该航班当前最低可售舱位的「起价」，不含未选座的行李/保险等附加项，
最终总价以同程出票页为准；本脚本只做查询，不构成报价承诺。

退出码：0 有数据；2 未查到航班（无直飞/未放票/风控）；3 国际/港澳台航线——改用携程网页列表；
        1 参数或网络错误。退出码 3 时用浏览器打开 JSON 里的 url；若出现登录弹窗，先问用户是否登录：
        同意就让用户登录后继续，不同意就用公开网页价估价并标“非实时”。

测试：uv run --no-project --with beautifulsoup4 python -m unittest discover -s tests -v
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lib import Client, UA_BROWSER, die, info

BASE = "https://www.ly.com/flights/itinerary/oneway"
CTRIP_LOGIN_URL = "https://passport.ctrip.com/user/login"
TZ = dt.timezone(dt.timedelta(hours=8))

# 城市/机场 → 三字码。只收有民航机场的城市；纯三字码输入会原样使用。
CITY_CODE: dict[str, str] = {
    "北京": "BJS", "上海": "SHA", "天津": "TSN", "重庆": "CKG",
    "广州": "CAN", "深圳": "SZX", "珠海": "ZUH", "佛山": "FUO", "惠州": "HUZ",
    "汕头": "SWA", "潮汕": "SWA", "揭阳": "SWA", "湛江": "ZHA", "梅州": "MXZ",
    "韶关": "HSC",
    "杭州": "HGH", "宁波": "NGB", "温州": "WNX", "舟山": "HSN", "台州": "HYN",
    "义乌": "YIW", "金华": "YIW", "衢州": "JUZ",
    "南京": "NKG", "无锡": "WUX", "常州": "CZX", "徐州": "XUZ", "扬州": "YTY",
    "南通": "NTG", "盐城": "YNZ", "连云港": "LYG", "淮安": "HIA",
    "合肥": "HFE", "黄山": "TXN", "池州": "JUH", "安庆": "AQG", "阜阳": "FUG",
    "济南": "TNA", "青岛": "TAO", "烟台": "YNT", "威海": "WEH", "临沂": "LYI",
    "济宁": "JNG", "日照": "RIZ", "东营": "DOY",
    "郑州": "CGO", "洛阳": "LYA", "南阳": "NNY", "信阳": "XAI",
    "武汉": "WUH", "宜昌": "YIH", "襄阳": "XFN", "十堰": "WDS",
    "神农架": "HPG", "恩施": "ENH",
    "长沙": "CSX", "张家界": "DYG", "衡阳": "HNY", "邵阳": "WGN",
    "常德": "CGD", "怀化": "HJJ",
    "南昌": "KHN", "赣州": "KOW", "九江": "JIU", "景德镇": "JDZ",
    "上饶": "SQD", "宜春": "YIC", "井冈山": "JGS",
    "福州": "FOC", "厦门": "XMN", "泉州": "JJN", "武夷山": "WUS",
    "三明": "SQJ", "连城": "LCX",
    "香港": "HKG", "澳门": "MFM", "台北": "TPE", "高雄": "KHH",
    "成都": "CTU", "绵阳": "MIG", "南充": "NAO", "巴中": "BZX",
    "九寨沟": "JZH", "康定": "KGT", "甘孜": "KGT", "稻城": "DCY",
    "西昌": "XIC", "泸州": "LZO", "宜宾": "YBP", "达州": "DZH", "广元": "GYS",
    "昆明": "KMG", "丽江": "LJG", "大理": "DLU", "西双版纳": "JHG",
    "景洪": "JHG", "腾冲": "TCZ", "香格里拉": "DIG", "迪庆": "DIG",
    "芒市": "LUM", "文山": "WNH", "昭通": "ZAT", "临沧": "LNJ", "普洱": "SYM",
    "贵阳": "KWE", "安顺": "AVA", "铜仁": "TEN", "毕节": "BFJ", "兴义": "ACX",
    "荔波": "LLB", "遵义": "ZYI",
    "南宁": "NNG", "桂林": "KWL", "北海": "BHY", "柳州": "LZH",
    "梧州": "WUZ", "百色": "AEB", "河池": "HCJ",
    "海口": "HAK", "三亚": "SYX", "琼海": "BAR", "博鳌": "BAR",
    "西安": "XIY", "延安": "ENY", "榆林": "UYN", "汉中": "HZG", "安康": "AKA",
    "兰州": "LHW", "敦煌": "DNH", "嘉峪关": "JGN", "酒泉": "JGN",
    "张掖": "YZY", "庆阳": "IQN", "天水": "THQ", "夏河": "GXH",
    "西宁": "XNN", "格尔木": "GOQ", "玉树": "YUS", "果洛": "GMQ",
    "银川": "INC", "中卫": "ZHY", "固原": "GYU",
    "呼和浩特": "HET", "包头": "BAV", "鄂尔多斯": "DSN", "赤峰": "CIF",
    "通辽": "TGO", "海拉尔": "HLD", "呼伦贝尔": "HLD", "满洲里": "NZH",
    "乌兰浩特": "HLH", "锡林浩特": "XIL", "二连浩特": "ERL", "阿尔山": "YIE",
    "哈尔滨": "HRB", "齐齐哈尔": "NDG", "牡丹江": "MDG", "佳木斯": "JMU",
    "大庆": "DQA", "黑河": "HEK", "漠河": "OHE", "伊春": "LDS",
    "大兴安岭": "JGD", "加格达奇": "JGD",
    "长春": "CGQ", "延吉": "YNJ", "延边": "YNJ", "长白山": "NBS",
    "通化": "TNH", "白城": "DBC",
    "沈阳": "SHE", "大连": "DLC", "丹东": "DDG", "锦州": "JNZ",
    "鞍山": "AOG", "朝阳": "CHG",
    "石家庄": "SJW", "秦皇岛": "BPE", "唐山": "TVS", "承德": "CDE",
    "张家口": "ZQZ", "邯郸": "HDG",
    "太原": "TYN", "大同": "DAT", "忻州": "WUT", "五台山": "WUT",
    "运城": "YCU", "长治": "CIH", "临汾": "LFQ", "吕梁": "LLV",
    "乌鲁木齐": "URC", "喀什": "KHG", "伊宁": "YIN", "阿勒泰": "AAT",
    "阿克苏": "AKU", "库尔勒": "KRL", "克拉玛依": "KRY", "哈密": "HMI",
    "和田": "HTN", "塔城": "TCG", "博乐": "BPL", "石河子": "SHF",
    "库车": "KCA", "且末": "IQM", "富蕴": "FYN", "喀纳斯": "KJI",
    "拉萨": "LXA", "林芝": "LZY", "日喀则": "RKZ", "昌都": "BPX", "阿里": "NGQ",
}

# 同程「国内机票」列表页只覆盖大陆航线；港澳台与海外走国际机票产品，接口需登录。
INTERNATIONAL_CODES = frozenset({
    "HKG", "MFM", "TPE", "KHH", "TSA",
    "TYO", "NRT", "HND", "OSA", "KIX", "ITM", "UKB", "CTS", "FUK", "OKA",
    "ICN", "GMP", "SEL", "PUS", "BKK", "SIN", "KUL", "SGN", "HAN",
})

# 只有「市 / 地区 / 自治州」后缀的写法，统一剥掉后再查表。
_SUFFIXES = ("自治州", "自治县", "自治旗", "地区", "林区", "新区", "市", "盟")
_ETHNIC_GROUPS = tuple(sorted({
    "蒙古族", "回族", "藏族", "维吾尔族", "苗族", "彝族", "壮族", "布依族",
    "朝鲜族", "满族", "侗族", "瑶族", "白族", "土家族", "哈尼族", "哈萨克族",
    "傣族", "黎族", "傈僳族", "佤族", "畲族", "高山族", "拉祜族", "水族",
    "东乡族", "纳西族", "景颇族", "柯尔克孜族", "土族", "达斡尔族", "仫佬族",
    "羌族", "布朗族", "撒拉族", "毛南族", "仡佬族", "锡伯族", "阿昌族",
    "普米族", "塔吉克族", "怒族", "乌孜别克族", "俄罗斯族", "鄂温克族",
    "德昂族", "保安族", "裕固族", "京族", "塔塔尔族", "独龙族", "鄂伦春族",
    "赫哲族", "门巴族", "珞巴族", "基诺族",
}, key=len, reverse=True))


def _strip_ethnic(value: str) -> str:
    while True:
        for group in _ETHNIC_GROUPS:
            if value.endswith(group) and len(value) > len(group):
                value = value[: -len(group)]
                break
        else:
            return value


def normalize(name: str) -> str:
    value = name.strip()
    for suffix in _SUFFIXES:
        if value.endswith(suffix) and len(value) > len(suffix):
            value = value[: -len(suffix)]
            break
    # 「延边朝鲜族自治州」→「延边朝鲜族」→「延边」
    return _strip_ethnic(value)


def resolve(name: str, *, label: str) -> tuple[str, str]:
    """返回 (三字码, 用于展示的地名)。"""
    raw = name.strip()
    if re.fullmatch(r"[A-Za-z]{3}", raw):
        return raw.upper(), raw.upper()
    key = normalize(raw)
    code = CITY_CODE.get(key) or CITY_CODE.get(raw)
    if not code:
        known = "、".join(sorted({k for k in CITY_CODE})[:12])
        die(
            f"无法把「{name}」映射到机场三字码（{label}）。"
            f"海外/港澳台城市需直接传三字码；当前脚本只查大陆国内航线，"
            f"国际/港澳台机票用携程网页列表查。"
            f"或改用邻近城市，例如 --from-code PVG / --to-code PEK。可供参考的城市：{known}…"
        )
    return code, key


def place(name: str, code: str) -> str:
    return name if name.upper() == code else f"{name}({code})"


def ensure_date(value: str) -> str:
    try:
        day = dt.date.fromisoformat(value)
    except ValueError:
        die(f"日期格式应为 YYYY-MM-DD，收到：{value}")
    if day < dt.date.today():
        die(f"出发日期 {value} 已过去；同程只查询未来航班。")
    return day.isoformat()


def parse_flights(html: str) -> list[dict[str, str | int]]:
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    rows: list[dict[str, str | int]] = []
    for item in soup.select("div.flight-item"):
        name_el = item.select_one(".flight-item-name")
        price_el = item.select_one(".head-prices em")
        if not name_el or not price_el:
            continue
        name = name_el.get_text(" ", strip=True)
        match = re.search(r"([A-Z0-9]{2}\d{3,4})\s*$", name)
        flight_no = match.group(1) if match else name
        airline = name[: match.start()].strip(" ｜|") if match else ""

        def pick(selector: str) -> str:
            el = item.select_one(selector)
            return el.get_text(" ", strip=True) if el else ""

        price_text = price_el.get_text(strip=True)
        price_match = re.search(r"(\d+)", price_text)
        rows.append(
            {
                "flight_no": flight_no,
                "airline": airline,
                "depart": f"{pick('.f-startTime strong')} {pick('.f-startTime em')}".strip(),
                "arrive": f"{pick('.f-endTime strong')} {pick('.f-endTime em')}".strip(),
                "duration": pick(".f-line-to i"),
                "price": int(price_match.group(1)) if price_match else 0,
                "cabin": pick(".head-prices .gray-style"),
            }
        )
    rows.sort(key=lambda row: (row["price"] or 10**9, str(row["depart"])))
    return rows


def page_reason(html: str) -> str:
    text = re.sub(r"<[^>]+>", " ", html)
    if "flight-no-data" in html or "没有对应航班" in text or "未找到符合条件的航班" in text or "暂无航班" in text:
        return "该日期没有可售航班（可能无直飞、当天无航班或尚未放票）"
    if "验证" in text and ("滑动" in text or "安全" in text):
        return "同程返回了人机验证页，本次未取到航班"
    if "undefined到undefined" in text:
        return "三字码无法识别（页面标题为 undefined）"
    return "页面结构可能已变化，未解析到航班卡片"


def main() -> int:
    parser = argparse.ArgumentParser(description="同程机票列表实查（只读）")
    parser.add_argument("rest", nargs="*", help="出发地 目的地 日期（顺序固定，可用 --from-code/--to-code 替换地点）")
    parser.add_argument("--date", help="出发日期 YYYY-MM-DD（不写第 3 个位置参数时使用）")
    parser.add_argument("--from-code", help="直接指定出发三字码（跳过城市名映射）")
    parser.add_argument("--to-code", help="直接指定到达三字码")
    parser.add_argument("--limit", type=int, default=8, help="最多输出几条（默认 8）")
    parser.add_argument("--all", action="store_true", help="输出页面上的全部航班")
    parser.add_argument("--json", action="store_true", help="输出 JSON（便于程序消费）")
    args = parser.parse_args()

    rest = list(args.rest)
    date_text = args.date
    if not date_text:
        if not rest:
            die("缺少出发日期。用法：fetch_flight_fares.py 杭州 丽江 2026-12-05")
        date_text = rest.pop()

    origin_name = args.from_code or (rest.pop(0) if rest else None)
    destination_name = args.to_code or (rest.pop(0) if rest else None)
    if rest:
        die(f"多余的参数：{' '.join(rest)}。用法：fetch_flight_fares.py 杭州 丽江 2026-12-05")
    if not origin_name or not destination_name:
        die("缺少出发地或目的地。城市名或三字码均可。")

    date = ensure_date(date_text)
    dep_code, dep_name = (
        (args.from_code.upper(), args.from_code.upper())
        if args.from_code
        else resolve(origin_name, label="出发地")
    )
    arr_code, arr_name = (
        (args.to_code.upper(), args.to_code.upper())
        if args.to_code
        else resolve(destination_name, label="目的地")
    )

    if dep_code in INTERNATIONAL_CODES or arr_code in INTERNATIONAL_CODES:
        ctrip = f"https://flights.ctrip.com/online/list/oneway-{dep_code.lower()}-{arr_code.lower()}?depdate={date}"
        reason = (
            f"国际/港澳台航线（{dep_code} → {arr_code}）：同程国内列表不支持，"
            "改用携程网页列表查（匿名可查）。若出现登录弹窗，先问用户是否登录。"
        )
        if args.json:
            print(json.dumps(
                {
                    "login_required": "maybe",
                    "departure": dep_code,
                    "arrival": arr_code,
                    "date": date,
                    "web_query_available": True,
                    "app_required": False,
                    "source": "ctrip_web",
                    "url": ctrip,
                    "login_url": CTRIP_LOGIN_URL,
                    "message": reason,
                    "fallback": "ask_login_then_ctrip_or_public_estimate",
                    "how_to": "用浏览器打开 url 读取航班卡片；若出现登录弹窗，先问用户是否登录：同意就让用户登录后继续，不同意就用公开网页价估价并标“非实时”。",
                },
                ensure_ascii=False,
                indent=2,
            ))
        else:
            info(f"{reason}用浏览器打开：{ctrip}；要登录先问用户，不登录就用公开网页价估价并标注“非实时”。")
        return 3

    url = f"{BASE}/{dep_code.lower()}-{arr_code.lower()}?date={date}"
    client = Client(user_agent=UA_BROWSER)
    html = client.get(
        url,
        headers={
            "Accept": "text/html,application/xhtml+xml",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": "https://www.ly.com/flights/home",
        },
    ).decode("utf-8", errors="replace")

    if "undefined到undefined" in html:
        die(f"同程不识别航线 {dep_code}-{arr_code}，请检查三字码是否正确。")

    flights = parse_flights(html)
    now = dt.datetime.now(TZ).isoformat(timespec="seconds")

    if not flights:
        info(f"未查到 {place(dep_name, dep_code)} → {place(arr_name, arr_code)} {date} 的航班：{page_reason(html)}")
        if args.json:
            print(json.dumps(
                {
                    "queried_at": now,
                    "source": url,
                    "departure": dep_code,
                    "arrival": arr_code,
                    "date": date,
                    "flights": [],
                    "reason": page_reason(html),
                },
                ensure_ascii=False,
                indent=2,
            ))
        return 2

    shown = flights if args.all else flights[: max(1, args.limit)]
    if args.json:
        print(json.dumps(
            {
                "queried_at": now,
                "source": url,
                "departure": dep_code,
                "arrival": arr_code,
                "date": date,
                "caveat": "列表起价=当前最低可售舱位，最终总价与行李额以同程出票页为准",
                "flights": shown,
            },
            ensure_ascii=False,
            indent=2,
        ))
        return 0

    print(f"# 同程机票列表实查 {now}")
    print(f"# 航线 {place(dep_name, dep_code)} → {place(arr_name, arr_code)}　适用日期 {date}　本页 {len(flights)} 班（显示 {len(shown)} 班）")
    print(f"# 来源 {url}")
    print("# 起价=该航班当前最低可售舱位的列表价；经停/中转、行李额、退改与最终总价以同程出票页为准")
    print("航班号\t出发\t到达\t历时\t起价(元)\t舱位")
    for row in shown:
        print(f"{row['flight_no']}\t{row['depart']}\t{row['arrive']}\t{row['duration']}\t{row['price']}\t{row['cabin']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
