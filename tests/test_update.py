import contextlib
import importlib.util
import io
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("update", ROOT / "scripts" / "update.py")
update = importlib.util.module_from_spec(spec)
spec.loader.exec_module(update)


class UpdateTest(unittest.TestCase):
    def run_case(self, overrides=None):
        answers = {
            ("rev-parse", "--show-toplevel"): str(update.ROOT),
            ("remote", "get-url", "origin"): "https://github.com/dhhp2k1/financial-hot-article.git",
            ("branch", "--show-current"): "main",
            ("status", "--porcelain", "--untracked-files=normal"): "",
            ("rev-parse", "HEAD"): "old",
            ("fetch", "--no-tags", "origin", "+refs/heads/main:refs/remotes/origin/main"): "",
            ("rev-parse", "refs/remotes/origin/main"): "new",
            ("merge-base", "--is-ancestor", "old", "new"): "",
            ("merge", "--ff-only", "--no-edit", "new"): "",
        }
        answers.update(overrides or {})
        calls = []

        def fake(*args, **kwargs):
            calls.append(args)
            answer = answers[args]
            if isinstance(answer, Exception):
                raise answer
            return answer

        output = io.StringIO()
        with patch.object(update, "git", side_effect=fake), contextlib.redirect_stdout(output):
            update.run()
        return output.getvalue(), calls

    def test_update_and_reload(self):
        output, calls = self.run_case()
        self.assertIn("重新读取 SKILL.md", output)
        self.assertIn(("merge", "--ff-only", "--no-edit", "new"), calls)

    def test_up_to_date(self):
        output, calls = self.run_case({("rev-parse", "refs/remotes/origin/main"): "old"})
        self.assertIn("已是最新版本", output)
        self.assertFalse(any(c[0] == "merge" for c in calls))

    def test_preserve_local_changes(self):
        output, calls = self.run_case({("status", "--porcelain", "--untracked-files=normal"): " M SKILL.md"})
        self.assertIn("已保留", output)
        self.assertFalse(any(c[0] == "fetch" for c in calls))

    def test_bad_origin(self):
        output, calls = self.run_case({("remote", "get-url", "origin"): "https://example.com/repo.git"})
        self.assertIn("地址", output)
        self.assertFalse(any(c[0] == "fetch" for c in calls))

    def test_offline(self):
        key = ("fetch", "--no-tags", "origin", "+refs/heads/main:refs/remotes/origin/main")
        output, calls = self.run_case({key: subprocess.TimeoutExpired("git", 20)})
        self.assertIn("继续使用当前版本", output)
        self.assertFalse(any(c[0] == "merge" for c in calls))

    def test_diverged(self):
        key = ("merge-base", "--is-ancestor", "old", "new")
        output, calls = self.run_case({key: subprocess.CalledProcessError(1, "git")})
        self.assertIn("继续使用当前版本", output)
        self.assertFalse(any(c[0] == "merge" for c in calls))


if __name__ == "__main__":
    unittest.main()
