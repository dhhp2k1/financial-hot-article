import argparse
import json
import tempfile
import unittest
from pathlib import Path

from tests._helpers import load_mkt

mkt = load_mkt()


class XqcheckTest(unittest.TestCase):
    def test_valid_verbatim_quote(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            (d / "xq-600519.json").write_text(json.dumps({
                "posts": [{
                    "id": 987654321,
                    "user": "价值老张",
                    "text": "茅台批价稳在1700元附近，中期分红提升至320亿元，股息率有支撑。"
                }]
            }, ensure_ascii=False), encoding="utf-8")
            xq = d / "xueqiu.md"
            xq.write_text("""雪球讨论摘录

01 白酒
看多
1. @价值老张｜2026-12-04 10:00｜https://xueqiu.com/123/987654321
   「茅台批价稳在1700元附近，中期分红提升至320亿元」
   要点：批价与分红支撑｜已核实：公司公告
""", encoding="utf-8")
            res = mkt.cmd_xqcheck(argparse.Namespace(file=str(xq), src=None))
            self.assertEqual(res["errors"], 0, res["issues"])
            self.assertEqual(res["warnings"], 0, res["issues"])

    def test_fabricated_quote_and_engagement_warns(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            (d / "xq-600519.json").write_text(json.dumps({
                "posts": [{"id": 111222333, "user": "真实用户", "text": "原帖只有这一句"}]
            }, ensure_ascii=False), encoding="utf-8")
            xq = d / "xueqiu.md"
            xq.write_text("""雪球讨论摘录

1. @假冒用户｜2026-12-04｜https://xueqiu.com/123/999888777
   「这是编造出来根本不存在的雪球摘录」
   要点：编造测试（点赞120，热度第一）
""", encoding="utf-8")
            res = mkt.cmd_xqcheck(argparse.Namespace(file=str(xq), src=None))
            msgs = [i["msg"] for i in res["issues"]]
            self.assertGreaterEqual(res["errors"], 3)
            self.assertTrue(any("用户名" in m for m in msgs))
            self.assertTrue(any("帖子链接" in m for m in msgs))
            self.assertTrue(any("摘录" in m for m in msgs))
            self.assertTrue(any("点赞" in m for m in msgs))

    def test_valid_skip_when_scraper_not_installed(self):
        with tempfile.TemporaryDirectory() as td:
            xq = Path(td) / "xueqiu.md"
            xq.write_text(
                "雪球讨论摘录（供选用，不随正文发布）\n\n"
                "状态：已跳过（当前环境未安装 `xueqiu-scraper` 技能，工作区亦无 `xq-` 开头原始抓取文件）。",
                encoding="utf-8",
            )
            res = mkt.cmd_xqcheck(argparse.Namespace(file=str(xq), src=None))
            self.assertEqual(res["errors"], 0, res["issues"])
            self.assertEqual(res["warnings"], 0, res["issues"])
            self.assertTrue(any(i["level"] == "info" and "跳过" in i["msg"] for i in res["issues"]))


if __name__ == "__main__":
    unittest.main()
