import argparse
import datetime as dt
import unittest
from unittest.mock import patch

from tests._helpers import load_mkt

mkt = load_mkt()


class MktCoreTest(unittest.TestCase):
    def test_phrase_natural_formatting(self):
        self.assertEqual(mkt.phrase(0.02), "基本收平")
        self.assertEqual(mkt.phrase(-0.34), "跌约0.3%")
        self.assertEqual(mkt.phrase(5.12), "涨超5%")
        self.assertEqual(mkt.phrase(-4.85), "跌近5%")
        self.assertEqual(mkt.phrase(3.45), "涨3.5%")
        self.assertEqual(mkt.phrase(9.99, "20CM涨停"), "20CM涨停")

    def test_limit_ratio_and_state(self):
        self.assertEqual(mkt.limit_ratio("sz300308", "中际旭创"), 0.20)
        self.assertEqual(mkt.limit_ratio("sh688268", "ST华特"), 0.20)
        self.assertEqual(mkt.limit_ratio("bj835185", "北交所"), 0.30)
        self.assertEqual(mkt.limit_ratio("sh600000", "ST某某"), 0.05)
        self.assertEqual(mkt.limit_ratio("sh600519", "贵州茅台"), 0.10)
        self.assertEqual(mkt.limit_state("sz300308", "中际旭创", 120.0, 100.0), "20CM涨停")
        self.assertEqual(mkt.limit_state("sh600519", "贵州茅台", 90.0, 100.0), "跌停")

    def test_norm_code(self):
        self.assertEqual(mkt.norm_code("300308.SZ"), "sz300308")
        self.assertEqual(mkt.norm_code("600519"), "sh600519")
        self.assertEqual(mkt.norm_code("00700"), "hk00700")
        self.assertEqual(mkt.norm_code("NVDA"), "usNVDA")
        self.assertEqual(mkt.norm_code("920001"), "bj920001")

    def test_approx_count_and_same_board(self):
        self.assertEqual(mkt.approx_count(4750), "近4800只")
        self.assertEqual(mkt.approx_count(1220), "超1200只")
        self.assertEqual(mkt.approx_count(37), "近40只")
        self.assertTrue(mkt._same_board("汽车零部件", "汽车零部"))
        self.assertFalse(mkt._same_board("半导体设备", "半导体"))

    def test_basis_of_old_intraday_close(self):
        fake_st = {"today": "2026-12-04", "is_trading_day": True, "last_trade_date": "2026-12-04"}
        with patch.object(mkt, "trade_status", return_value=fake_st):
            self.assertTrue(mkt.basis_of({"data_date": "2026-12-02", "data_time": "15:00:00"}).startswith("旧数据"))
            self.assertEqual(mkt.basis_of({"data_date": "2026-12-04", "data_time": "14:29:00"}), "盘中（截至14:29）")
            self.assertEqual(mkt.basis_of({"data_date": "2026-12-04", "data_time": "15:00:00"}), "收盘（2026-12-04）")

    def test_selftest_contract_required_and_groups(self):
        base = [{"source": s, "ok": True} for s in mkt.SELFTEST_REQUIRED]
        base += [{"source": "新浪 板块", "ok": True}, {"source": "乐咕 涨跌家数(akshare)", "ok": True}]
        passed, req_fail, grp = mkt.evaluate_selftest_results(base)
        self.assertTrue(passed)
        self.assertEqual(req_fail, [])
        self.assertTrue(all(grp.values()))

        missing_req = [r for r in base if r["source"] != "Yahoo 直连"]
        passed2, req_fail2, _ = mkt.evaluate_selftest_results(missing_req)
        self.assertFalse(passed2)
        self.assertEqual(req_fail2, ["Yahoo 直连"])

        missing_grp = [r for r in base if r["source"] != "新浪 板块"]
        passed3, _, grp3 = mkt.evaluate_selftest_results(missing_grp)
        self.assertFalse(passed3)
        self.assertFalse(grp3["板块"])

    def test_recap_top_boards_capped_by_up_count(self):
        fake_pre = {
            "quote": (True, [
                {"code": "sh000001", "pct": -1.24, "price": 3618.69, "basis": "收盘", "cross_check": "ok"},
                {"code": "sz399001", "pct": -3.03, "price": 10701.06, "basis": "收盘", "cross_check": "ok"},
                {"code": "sz399006", "pct": -4.48, "price": 2354.09, "basis": "收盘", "cross_check": "ok"},
            ]),
            "cls": (True, {"scope": "沪深两市", "amount": "2.02万亿", "change_dir": "放量", "change": "3950亿", "source": "财联社", "time": "15:01", "quote": "2.02万亿"}),
            "counts": (True, {"up": 3, "down": 46, "flat": 0, "source": "sina", "level": "sina", "level_note": "新浪"}),
            "boards": (True, {"top": [{"name": "开发区"}, {"name": "酿酒"}, {"name": "陶瓷"}, {"name": "家电"}], "bottom": [{"name": "玻璃"}, {"name": "化工"}], "source": "sina", "level": "sina", "level_note": "新浪"}),
            "breadth": (True, {"up": 449, "down": 4750, "flat": 21, "source": "eastmoney", "scope": "沪深"}),
            "zt": (True, []),
        }
        fake_st = {"today": "2026-12-04", "is_trading_day": True, "last_trade_date": "2026-12-04"}
        with patch.object(mkt, "trade_status", return_value=fake_st), \
             patch.object(mkt, "session_state", return_value="已收盘"), \
             patch.object(mkt, "parallel", return_value=fake_pre):
            res = mkt.cmd_recap(argparse.Namespace(no_ledger=True))
        self.assertIn("开发区、酿酒、陶瓷板块涨幅居前", res["draft"])
        self.assertNotIn("家电板块涨幅居前", res["draft"])

    def test_clean_boards_filters_noise_concepts(self):
        rows = [
            {"name": "昨日连板_含一字", "pct": 4.78, "count": 20},
            {"name": "昨日连板", "pct": 4.63, "count": 20},
            {"name": "昨日打二板以上表现", "pct": 3.45, "count": 20},
            {"name": "同步磁阻电机", "pct": 2.96, "count": 20},
            {"name": "国产GPU", "pct": 2.40, "count": 25},
        ]
        kept, _ = mkt._clean_boards(rows, top=5, min_size=5)
        names = [x["name"] for x in kept]
        self.assertEqual(names, ["同步磁阻电机", "国产GPU"])

    def test_active_movers_grouping(self):
        fake_rows = [
            {"code": "sh688041", "name": "海光信息", "pct": 5.72, "amount": 9.0e9, "amount_text": "90.0亿", "write_as": "涨5.7%", "turnover": 3.1, "price": 150.0},
            {"code": "sh688795", "name": "摩尔线程", "pct": 6.34, "amount": 6.5e9, "amount_text": "65.0亿", "write_as": "涨超6%", "turnover": 8.0, "price": 400.0},
            {"code": "sh603259", "name": "药明康德", "pct": -4.02, "amount": 8.2e9, "amount_text": "82.0亿", "write_as": "跌超4%", "turnover": 2.2, "price": 149.6},
            {"code": "sz300502", "name": "新易盛", "pct": -1.10, "amount": 11.0e9, "amount_text": "110.0亿", "write_as": "跌1.1%", "turnover": 4.0, "price": 200.0},
        ]
        with patch.object(mkt, "_movers_sina", return_value=(fake_rows, "sina")):
            res = mkt.active_movers(top_n=80, min_abs_pct=3.5)
        self.assertEqual([x["name"] for x in res["surge"]], ["海光信息", "摩尔线程"])
        self.assertEqual([x["name"] for x in res["plunge"]], ["药明康德"])

    def test_active_movers_intraday_pulse(self):
        fake_rows = [
            mkt._attach_intraday_metrics(
                {"code": "sz002281", "name": "光迅科技", "pct": 5.02, "amount": 7.6e9, "amount_text": "76.0亿"},
                "sz002281", "光迅科技", 5.02, 101.78, 111.96, 96.69
            ),
            mkt._attach_intraday_metrics(
                {"code": "sh600519", "name": "贵州茅台", "pct": 0.50, "amount": 5.0e9, "amount_text": "50.0亿"},
                "sh600519", "贵州茅台", 0.50, 1500.0, 1515.0, 1490.0
            ),
        ]
        with patch.object(mkt, "_movers_sina", return_value=(fake_rows, "sina")):
            res = mkt.active_movers(top_n=80, min_abs_pct=3.5)
        self.assertEqual([x["name"] for x in res["intraday_pulse"]], ["光迅科技"])
        self.assertTrue(res["intraday_pulse"][0]["touched_limit_up"])
        self.assertEqual(res["intraday_pulse"][0]["high_pct"], 10.0)
        self.assertEqual(res["intraday_pulse"][0]["amp_pct"], 15.0)

    def test_news_cls_afternoon_alerts(self):
        fake_rows = [
            {"time": "12-15 10:00", "title": "早间异动", "content": "某公司突发公告"},
            {"time": "12-15 13:13", "title": "美股期货短线拉升", "content": "午后纳指期货拉升，英伟达突传账期消息"},
            {"time": "12-15 14:10", "title": "光迅科技直线拉升触及涨停", "content": "午后光迅科技直线拉升触及涨停"},
        ]
        with patch.object(mkt, "cls_telegraph", return_value=(fake_rows, {"complete": True})):
            res = mkt.cmd_news(argparse.Namespace(kind="cls", hours=8, important=True, limit=60))
        self.assertEqual(len(res["afternoon_alerts"]), 2)
        self.assertIn("美股期货短线拉升", res["afternoon_alerts"][0]["title"])
        self.assertIn("光迅科技直线拉升触及涨停", res["afternoon_alerts"][1]["title"])


if __name__ == "__main__":
    unittest.main()
