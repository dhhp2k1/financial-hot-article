import argparse
import json
import tempfile
import unittest
from pathlib import Path

from tests._helpers import load_mkt

mkt = load_mkt()

VALID_LEDGER = """# 事实底稿 2026-12-04

| 编号 | 题目 | 正文里的写法 | 数值/原文 | 信源（机构/媒体） | 标题 | 链接或落盘文件 | 事件时间 | 发布时间 | 抓取时间 | 核验 |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 收评 | 沪指跌1.24%，收报3618.69点 | -1.24% / 3618.69 | 新浪+腾讯 | - | 150522-recap.json | 12-04 收盘 | - | 15:05 | 双源 |
| 2 | 算力 | 中际旭创跌超9%，成交253亿元 | -9.12% / 252.97亿 | 新浪+腾讯 | - | 150515-quote.json | 12-04 收盘 | - | 15:05 | 双源 |
| 3 | 算力 | 开源证券12月2日研报指出自主可控强化 | 10万颗 | 开源证券 | 电子点评 | https://data.eastmoney.com/report/1 | 12-02 | 12-02 | 14:33 | 原文核对 |
| 4 | 缺口 | 数据缺口：雪球社区情绪未取数 | 未安装 | - | - | - | - | - | 14:33 | 缺口 |
"""


def run_lint_text(body: str, ledger: str | None = None, before: str | None = None,
                  recap: dict | None = None, year: int = 2026) -> dict:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        fp = tmp / "draft.md"
        fp.write_text(body, encoding="utf-8")
        lp = bp = rp = None
        if ledger is not None:
            lp = tmp / "ledger.md"
            lp.write_text(ledger, encoding="utf-8")
        if before is not None:
            bp = tmp / "before.md"
            bp.write_text(before, encoding="utf-8")
        if recap is not None:
            rp = tmp / "recap.json"
            rp.write_text(json.dumps(recap, ensure_ascii=False), encoding="utf-8")
        args = argparse.Namespace(
            file=str(fp),
            ledger=str(lp) if lp else None,
            before=str(bp) if bp else None,
            recap=str(rp) if rp else None,
            year=year,
        )
        return mkt.cmd_lint(args)


class LintRulesTest(unittest.TestCase):
    def test_clean_article_and_delivery_separator(self):
        doc = """市场聚焦算力主线

A股三大指数今日回调，沪指跌1.24%，收报3618.69点。

01
算力硬件回撤

今日中际旭创跌超9%，成交额达253亿元。开源证券12月2日研报指出，海外云厂商芯片核查已覆盖超10万颗GPU，国产替代逻辑强化。

风险提示：市场有风险，投资需谨慎。
数据来源：新浪、腾讯、开源证券。

---

核查清单
01｜开源证券12月2日研报｜https://data.eastmoney.com/report/1
"""
        res = run_lint_text(doc, ledger=VALID_LEDGER)
        self.assertEqual(res["errors"], 0, res["issues"])
        self.assertEqual(res["warnings"], 0, res["issues"])

    def test_markdown_and_section_heading_bugs(self):
        doc = """# 主标题用了井号

## 01 芯片普涨，英伟达掉队但是这标题太长超过了十二字

本文引用了[路透](https://example.com)和白酒Ⅱ板块，主力资金净流入45.3亿元，元件吸金45.3亿元。

---

| col1 | col2 |
|---|---|

因此未来仍需关注。
"""
        res = run_lint_text(doc)
        msgs = [i["msg"] for i in res["issues"]]
        self.assertTrue(any("Markdown 标题" in m for m in msgs))
        self.assertTrue(any("Markdown 表格" in m for m in msgs))
        self.assertTrue(any("独立分隔线" in m for m in msgs))
        self.assertTrue(any("正文含网址" in m for m in msgs))
        self.assertTrue(any("东财板块后缀" in m for m in msgs))
        self.assertTrue(any("东财主力资金流" in m for m in msgs))
        self.assertTrue(any("结尾是总结句" in m for m in msgs))
        self.assertTrue(any("小标题偏长" in m for m in msgs))

    def test_allowed_etf_and_northbound_flow(self):
        doc = """宽基与北向资金流向

沪深300ETF昨日净流入1024亿元，北向资金净流入35亿元，世界黄金协会数据显示黄金ETF净流入211吨。

风险提示：市场有风险。
数据来源：Wind、世界黄金协会。
"""
        res = run_lint_text(doc)
        msgs = [i["msg"] for i in res["issues"]]
        self.assertFalse(any("主力资金" in m for m in msgs), msgs)

    def test_forecast_without_attribution_vs_with_org(self):
        bad = "算力板块后市有望继续大涨，周一必然高开。\n\n风险提示：无。\n数据来源：公开。"
        good = "开源证券预计算力板块后市有望延续景气。\n\n风险提示：无。\n数据来源：开源证券。"
        res_bad = run_lint_text(bad)
        res_good = run_lint_text(good)
        self.assertTrue(any("后市预测" in i["msg"] for i in res_bad["issues"]))
        self.assertFalse(any("后市预测" in i["msg"] for i in res_good["issues"]))

    def test_ai_phrases_dups_and_lead_repeat(self):
        doc = """标题

沪指跌1.24%，收报3618.69点。

01
板块冷暖分化

对于PCB和半导体环节的冷暖分化，PCB的走强有订单缺口支撑。将在在2026年看到变化，当天沪指收报3618.69点，市场强行修复。

风险提示：有风险。
数据来源：公开。
"""
        res = run_lint_text(doc)
        msgs = [i["msg"] for i in res["issues"]]
        self.assertTrue(any("AI结论帽" in m for m in msgs))
        self.assertTrue(any("重复字" in m for m in msgs))
        self.assertTrue(any("重复精确收盘点位" in m for m in msgs))
        self.assertTrue(any("情绪强词" in m for m in msgs))

    def test_recap_consistency_check(self):
        recap = {
            "result": {
                "indexes": [{"name": "沪指", "pct": -1.24, "close": 3618.69}],
                "breadth": {"up": 449, "down": 4750},
            }
        }
        bad = "沪指跌1.00%，收报3600.00点。个股方面，上涨股票近500只。\n\n风险提示：有风险。\n数据来源：recap。"
        res = run_lint_text(bad, recap=recap)
        msgs = [i["msg"] for i in res["issues"]]
        self.assertTrue(any("recap 不一致" in m for m in msgs))
        self.assertTrue(any("涨跌家数方向错误" in m for m in msgs))

    def test_etf_proxy_and_old_data_guard(self):
        ledger = VALID_LEDGER + (
            "| 5 | 海外 | SOXX跌2% | -2.0% | 腾讯行情 | ETF代替指数(SOXX) | g.json | 12-03 | - | 15:00 | 代理 |\n"
            "| 6 | 旧闻 | 寒武纪（不要写入：旧数据） | 4.88% | 腾讯 | - | q.json | 11-20 | - | 15:00 | 旧数据 |\n"
        )
        bad = "隔夜费城半导体指数跌2%，寒武纪涨4.88%。\n\n风险提示：有风险。\n数据来源：腾讯。"
        res = run_lint_text(bad, ledger=ledger)
        msgs = [i["msg"] for i in res["issues"]]
        self.assertTrue(any("ETF代替指数" in m for m in msgs), msgs)
        self.assertTrue(any("旧数据/不要写入" in m for m in msgs), msgs)

    def test_before_fidelity_diff(self):
        before = "公司拟投资100亿元，预计明年投产。\n\n风险提示：有。\n数据来源：公告。"
        after = "公司投资120亿元，明年投产。\n\n风险提示：有。\n数据来源：公告。"
        res = run_lint_text(after, before=before)
        msgs = [i["msg"] for i in res["issues"]]
        self.assertTrue(any("新增或改变的数字" in m for m in msgs))
        self.assertTrue(any("确定性/状态词" in m for m in msgs))

    def test_ablation_failure_modes_turned_into_lints(self):
        recap = {
            "result": {
                "indexes": [{"name": "沪指", "pct": -1.24, "close": 3618.69}],
                "breadth": {"up": 449, "down": 4750},
                "industry_counts": {"up": 3, "down": 46},
            }
        }
        doc = """A股三大指数今日集体回调，沪指跌1.24%，收报3618.69点，行业板块开发区、酿酒、陶瓷、家电板块涨幅居前，下跌股票近4800只。

01
红海航运与核查口径

该海峡日均通行量维持在1420万桶，经双源核对及英文一手原文确认（单源报价），报道中必须严格区分单方宣称。

风险提示：市场有风险。
数据来源：路透社。
"""
        res = run_lint_text(doc, recap=recap)
        msgs = [i["msg"] for i in res["issues"]]
        self.assertTrue(any("缺少主标题" in m for m in msgs), msgs)
        self.assertTrue(any("悬空指代" in m for m in msgs), msgs)
        self.assertTrue(any("内部核查腔" in m for m in msgs), msgs)
        self.assertTrue(any("涨幅居前板块数多于上涨行业总数" in m for m in msgs), msgs)

    def test_lint_catches_market_data_bloat_and_allows_concise_lead(self):
        bloated = """缩量行情下的主线分化

01
国产芯片走强

今日大盘缩量偏弱，海光信息盘中一度涨超7%后收涨近6%，成交逾90亿元；摩尔线程涨逾6%，成交近65亿元、换手率逾8%；中科曙光涨逾4%，成交近51亿元；寒武纪涨约3%，成交近108亿元；沐曦股份几乎收平，换手率近11%；龙芯中科微涨不足0.5%，科创50收涨约1.1%，成交近1000亿元。

拉长近几个交易日看，该板块近3日反弹逾20%，近10日大涨近37%，隔夜费城半导体收跌约0.7%，英伟达跌约0.8%。

风险提示：市场有风险。
数据来源：新浪、腾讯。
"""
        res_bad = run_lint_text(bloated)
        msgs_bad = [i["msg"] for i in res_bad["issues"]]
        self.assertTrue(any("首段纯盘面描述过长" in m for m in msgs_bad), msgs_bad)
        self.assertTrue(any("行情数据堆砌过多" in m for m in msgs_bad), msgs_bad)
        self.assertTrue(any("前两段均为盘面/行情罗列" in m for m in msgs_bad), msgs_bad)

        concise = """中科曙光新品催化国产GPU大涨

01
国产GPU大涨

今日海光信息与摩尔线程双双涨超6%，中科曙光涨逾4%。

早间财联社报道称，中科曙光即将发布搭载国产全新GPU的超节点新品，引发算力芯片板块走强。

风险提示：市场有风险。
数据来源：新浪、腾讯、财联社。
"""
        res_good = run_lint_text(concise)
        msgs_good = [i["msg"] for i in res_good["issues"]]
        self.assertFalse(any("盘面" in m or "堆砌" in m for m in msgs_good), msgs_good)

    def test_lint_catches_search_tone_and_broker_list_bloat(self):
        bad = """药明康德回调与外部扰动

01
CXO放量回调

药明康德今日收跌超4%，金斯瑞生物科技跌约8%。截至发稿未检索到药明康德、金斯瑞生物科技等CXO头部公司今日发布的突发利空公告。

近7天多家机构行业研报对行业周期总体偏多：招银国际12月7日认为创新药BD总额达1806亿美元；大公国际预计2027年CRO行业步入复苏；华安证券统计8家订单增超30%；粤开证券与西南证券均提示监管风险。

风险提示：市场有风险。
数据来源：新浪、招银国际、大公国际、华安证券、粤开证券、西南证券。
"""
        res_bad = run_lint_text(bad)
        msgs_bad = [i["msg"] for i in res_bad["issues"]]
        self.assertGreaterEqual(res_bad["errors"], 1)
        self.assertTrue(any("AI搜索工具腔" in m for m in msgs_bad), msgs_bad)
        self.assertTrue(any("内部核查腔" in m for m in msgs_bad), msgs_bad)
        self.assertTrue(any("单段堆砌5家机构观点" in m for m in msgs_bad), msgs_bad)

        good = """药明康德回调与监管窗口临近

01
CXO高位回调

药明康德今日收跌超4%，金斯瑞生物科技同步走弱。截至发稿，两家公司尚未发布突发利空或订单取消公告，回调主要对应年内大涨逾76%后的获利消化与12月18日《生物安全法案》清单窗口临近。

行业节奏上，招银国际12月7日认为至11月23日中国创新药BD总额已达1806亿美元，全球CXO上行周期仍处中场；但粤开证券12月8日也提醒，海外地缘与监管政策变化仍是估值核心扰动变量。

风险提示：市场有风险。
数据来源：新浪、招银国际、粤开证券。
"""
        res_good = run_lint_text(good)
        msgs_good = [i["msg"] for i in res_good["issues"]]
        self.assertEqual(res_good["errors"], 0, res_good["issues"])
        self.assertFalse(any("AI搜索工具腔" in m or "堆砌" in m or "内部核查腔" in m for m in msgs_good), msgs_good)

    def test_org_regex_no_false_positives_and_long_paragraph_warn(self):
        long_p = "今天产业资本与社会资本持续关注半导体行业设备支出，能源价格回落与资本成本下行支撑美股科技股与股指期货走强。" + ("公司推进产能扩张与产品交付验证工作稳步落地。" * 10)
        doc = f"""市场聚焦算力与半导体主线

A股三大指数今日回调，沪指跌1.24%，收报3618.69点。

01
算力硬件回撤

今日中际旭创跌超9%，成交额达253亿元。

据证券时报与上海证券报报道，{long_p}

风险提示：市场有风险，投资需谨慎。
数据来源：新浪、腾讯、证券时报、上海证券报。
"""
        res = run_lint_text(doc, ledger=VALID_LEDGER)
        msgs = [i["msg"] for i in res["issues"]]
        self.assertEqual(res["errors"], 0, res["issues"])
        self.assertTrue(any("段落偏长" in m for m in msgs), msgs)

    def test_before_soft_qualifiers_downgraded_to_info(self):
        before = "行业设备支出支撑市场预期。公司预计投资100亿元。\n\n风险提示：有。\n数据来源：公告。"
        after = "行业设备支出持续增长。公司预计投资100亿元。\n\n风险提示：有。\n数据来源：公告。"
        res = run_lint_text(after, before=before)
        self.assertEqual(res["errors"], 0, res["issues"])
        self.assertEqual(res["warnings"], 0, res["issues"])
        self.assertTrue(any(i["level"] == "info" and "市场预期" in i["msg"] for i in res["issues"]), res["issues"])


if __name__ == "__main__":
    unittest.main()
