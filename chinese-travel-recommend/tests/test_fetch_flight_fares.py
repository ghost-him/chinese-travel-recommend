"""fetch_flight_fares.py 的离线单元测试（不联网）。

运行：
  cd chinese-travel-recommend
  uv run --no-project --with beautifulsoup4 python -m unittest discover -s tests -v
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

SPEC = importlib.util.spec_from_file_location("fetch_flight_fares", SCRIPTS / "fetch_flight_fares.py")
ff = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(ff)


class NormalizeTests(unittest.TestCase):
    def test_strips_city_suffix(self):
        self.assertEqual(ff.normalize("黄山市"), "黄山")
        self.assertEqual(ff.normalize("大兴安岭地区"), "大兴安岭")
        self.assertEqual(ff.normalize("神农架林区"), "神农架")

    def test_strips_autonomous_prefecture_and_ethnic_groups(self):
        self.assertEqual(ff.normalize("延边朝鲜族自治州"), "延边")
        self.assertEqual(ff.normalize("甘孜藏族自治州"), "甘孜")
        self.assertEqual(ff.normalize("黔西南布依族苗族自治州"), "黔西南")
        self.assertEqual(ff.normalize("红河哈尼族彝族自治州"), "红河")


class ResolveTests(unittest.TestCase):
    def test_resolves_city_names_with_suffix(self):
        self.assertEqual(ff.resolve("杭州市", label="出发地"), ("HGH", "杭州"))
        self.assertEqual(ff.resolve("延边朝鲜族自治州", label="目的地"), ("YNJ", "延边"))

    def test_accepts_three_letter_codes(self):
        self.assertEqual(ff.resolve("TYO", label="目的地"), ("TYO", "TYO"))

    def test_unknown_city_mentions_international_and_ctrip(self):
        with contextlib.redirect_stderr(io.StringIO()) as err:
            with self.assertRaises(SystemExit) as cm:
                ff.resolve("东京", label="目的地")
        self.assertEqual(cm.exception.code, 1)
        self.assertIn("国际", err.getvalue())
        self.assertIn("携程", err.getvalue())


class GuardTests(unittest.TestCase):
    def test_domestic_airport_codes_are_not_international(self):
        for code in ("PVG", "PEK", "SHA", "TAO", "HGH"):
            self.assertNotIn(code, ff.INTERNATIONAL_CODES)

    def test_international_cli_returns_login_required(self):
        argv = ["fetch_flight_fares.py", "--from-code", "SHA", "--to-code", "TYO", "2026-12-10"]
        with mock.patch.object(sys, "argv", argv), contextlib.redirect_stderr(io.StringIO()) as err:
            with mock.patch.object(ff.Client, "get", side_effect=AssertionError("should not fetch")):
                code = ff.main()
        self.assertEqual(code, 3)
        self.assertIn("携程", err.getvalue())
        self.assertIn("非实时", err.getvalue())

    def test_international_json_reports_login_url(self):
        argv = ["fetch_flight_fares.py", "--from-code", "SHA", "--to-code", "TYO", "2026-12-10", "--json"]
        out = io.StringIO()
        with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(out):
            with mock.patch.object(ff.Client, "get", side_effect=AssertionError("should not fetch")):
                code = ff.main()
        payload = json.loads(out.getvalue())
        self.assertEqual(code, 3)
        self.assertEqual(payload["login_required"], "maybe")
        self.assertTrue(payload["web_query_available"])
        self.assertFalse(payload["app_required"])
        self.assertEqual(payload["source"], "ctrip_web")
        self.assertTrue(payload["url"].startswith("https://flights.ctrip.com/online/list/oneway-sha-tyo?depdate="))
        self.assertEqual(payload["fallback"], "ask_login_then_ctrip_or_public_estimate")


class DateTests(unittest.TestCase):
    def test_accepts_future_date(self):
        self.assertEqual(ff.ensure_date("2099-01-01"), "2099-01-01")

    def test_rejects_past_date(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                ff.ensure_date("2000-01-01")

    def test_rejects_bad_format(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                ff.ensure_date("2026/12/10")


FLIGHT_HTML = """
<div class="flight-item">
  <div class="flight-item-name">中国国际航空CA8322</div>
  <div class="f-startTime"><strong>06:40</strong><em>浦东机场T2</em></div>
  <div class="f-line-to"><i>2h20m</i></div>
  <div class="f-endTime"><strong>09:00</strong><em>大兴机场</em></div>
  <div class="head-prices"><em>¥350</em><i class="gray-style">1.7折经济舱</i></div>
</div>
<div class="flight-item">
  <div class="flight-item-name">上海航空FM9103</div>
  <div class="f-startTime"><strong>07:00</strong><em>虹桥机场T2</em></div>
  <div class="f-line-to"><i>2h0m</i></div>
  <div class="f-endTime"><strong>09:00</strong><em>大兴机场</em></div>
  <div class="head-prices"><em>¥470</em><i class="gray-style">3.2折经济舱</i></div>
</div>
<div class="flight-item">
  <div class="flight-item-name">无价格航班XX0000</div>
  <div class="f-startTime"><strong>10:00</strong><em>A机场</em></div>
  <div class="f-endTime"><strong>11:00</strong><em>B机场</em></div>
</div>
"""


class ParseTests(unittest.TestCase):
    def test_parses_and_sorts_by_price(self):
        rows = ff.parse_flights(FLIGHT_HTML)
        self.assertEqual([r["flight_no"] for r in rows], ["CA8322", "FM9103"])
        self.assertEqual(rows[0]["price"], 350)
        self.assertEqual(rows[0]["depart"], "06:40 浦东机场T2")
        self.assertEqual(rows[0]["arrive"], "09:00 大兴机场")
        self.assertEqual(rows[0]["duration"], "2h20m")
        self.assertEqual(rows[0]["cabin"], "1.7折经济舱")

    def test_no_data_page_reason(self):
        self.assertIn("没有可售", ff.page_reason('<div class="flight-no-data"></div>'))

    def test_captcha_page_reason(self):
        self.assertIn("人机验证", ff.page_reason("<p>请完成安全验证，拖动滑块</p>"))

    def test_unknown_route_page_reason(self):
        self.assertIn("三字码", ff.page_reason("<title>undefined到undefined机票预订</title>"))


class PlaceTests(unittest.TestCase):
    def test_avoids_duplicate_code(self):
        self.assertEqual(ff.place("SHA", "SHA"), "SHA")
        self.assertEqual(ff.place("上海", "SHA"), "上海(SHA)")


if __name__ == "__main__":
    unittest.main()
