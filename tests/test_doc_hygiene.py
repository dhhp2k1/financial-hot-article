import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VALID_SUBCMDS = {
    "now", "weekday", "quote", "index", "boards", "flow", "limit", "scan",
    "movers", "recap", "kline", "reports", "news", "calendar", "global",
    "ledger", "lint", "xqcheck", "selftest",
}


class DocHygieneTest(unittest.TestCase):
    def test_referenced_files_exist(self):
        md_files = [ROOT / "SKILL.md"] + list((ROOT / "references").glob("*.md"))
        for md in md_files:
            txt = md.read_text(encoding="utf-8")
            for rel in re.findall(r"references/[a-zA-Z0-9._-]+\.(?:md|txt)", txt):
                self.assertTrue((ROOT / rel).exists(), f"{md.name} 引用了不存在的文件: {rel}")

    def test_mkt_subcommands_exist(self):
        md_files = [ROOT / "SKILL.md"] + list((ROOT / "references").glob("*.md"))
        for md in md_files:
            txt = md.read_text(encoding="utf-8")
            for sub in re.findall(r"mkt\.py\s+([a-z]+)", txt):
                self.assertIn(sub, VALID_SUBCMDS, f"{md.name} 引用了不存在的 mkt.py 子命令: {sub}")

    def test_mkt_cli_help_runs(self):
        p = subprocess.run([sys.executable, str(ROOT / "scripts" / "mkt.py"), "-h"],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(p.returncode, 0, p.stderr)
        for sub in ("recap", "xqcheck", "lint", "selftest"):
            self.assertIn(sub, p.stdout)


if __name__ == "__main__":
    unittest.main()
