"""在临时目录里用本地 Git 仓库模拟上游，禁止访问网络或真实清单。"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class UpstreamSyncTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.remote = self.root / "origin"
        self.remote.mkdir()
        self.script = self.root / "scripts" / "upstream_sync.py"
        self.script.parent.mkdir()
        shutil.copyfile(Path(__file__).with_name(self.script.name), self.script)
        self.sources = self.root / "upstream" / "sources.json"
        self.sources.parent.mkdir()
        self.reports = self.root / "reports" / "upstream"
        self.src = dict(id="a/one", url=str(self.remote), branch="main", license="MIT",
                        status="watching", watch_paths=["rule.md"])
        self.sources.write_text(json.dumps({"sources": [self.src]}), encoding="utf-8")
        self.git("init", "--quiet", "--initial-branch=main")
        self.first = self.commit("v1")

    def command(self, *args, success=True):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_ALLOW_PROTOCOL="file",
                   GIT_TERMINAL_PROMPT="0", GIT_PAGER="cat", PAGER="cat")
        result = subprocess.run(args, cwd=self.root, env=env, stdin=subprocess.DEVNULL,
                                capture_output=True, text=True, timeout=15)
        self.assertNotIn("Traceback (most recent call last)", result.stderr)
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return result.stdout.strip()

    def git(self, *args):
        return self.command("git", "-C", self.remote, "-c", "user.name=Test",
                            "-c", "user.email=test@example.invalid", *args)

    def commit(self, text):
        (self.remote / "rule.md").write_text(text + "\n", encoding="utf-8")
        self.git("add", "rule.md")
        self.git("commit", "--quiet", "-m", text)
        return self.git("rev-parse", "HEAD")

    def sync(self, *args, **kwargs):
        return self.command(sys.executable, self.script, *args, **kwargs)

    def pinned(self):
        return json.loads(self.sources.read_text(encoding="utf-8"))["sources"][0]["pinned_sha"]

    def test_scoped_check_preserves_daily_report_and_rejects_unknown_ids(self):
        self.sync("check")
        daily, = self.reports.glob("*.md")
        original = daily.read_bytes()
        self.sync("check", "--only", success=False)
        self.sync("check", "--only", "a/one", "typo", success=False)
        self.assertEqual(list(self.reports.glob("*.md")), [daily])
        second = self.commit("v2")
        self.sync("check", "--only", "a/one")
        partial, = self.reports.glob("*-partial.md")
        self.assertIn(second, partial.read_text(encoding="utf-8"))
        self.assertEqual(daily.read_bytes(), original)

    def test_pin_stays_at_checked_commit_after_remote_advances(self):
        self.sync("check", "--diff")
        second = self.commit("v2")
        self.sync("pin", "a/one")
        self.assertEqual(self.pinned(), self.first)
        self.sync("check", "--diff")
        self.sync("pin", "a/one", "--sha", self.first)
        self.assertEqual(self.pinned(), self.first)
        self.sync("pin", "--all")
        self.assertEqual(self.pinned(), second)

    def test_rewind_has_diff_even_when_commit_range_is_empty(self):
        second = self.commit("v2")
        self.sync("check", "--diff")
        self.sync("pin", "a/one")
        self.git("update-ref", "refs/heads/main", self.first)
        self.sync("check", "--diff")
        daily, = self.reports.glob("*.md")
        self.assertIn("rule.md", daily.read_text(encoding="utf-8"))
        before = self.sources.read_bytes()
        for sha in ("HEAD", "", "f" * 40, self.git("rev-parse", "HEAD^{tree}"), second):
            with self.subTest(sha=sha):
                self.sync("pin", "a/one", "--sha", sha, success=False)
                self.assertEqual(self.sources.read_bytes(), before)

    def test_watch_path_changed_only_in_merge(self):
        self.sync("check", "--diff")
        self.sync("pin", "a/one")
        self.git("switch", "-c", "topic")
        self.git("commit", "--quiet", "--allow-empty", "-m", "topic")
        self.git("switch", "main")
        self.git("merge", "--no-ff", "--no-edit", "--no-commit", "topic")
        self.commit("merge-only change")
        self.sync("check", "--diff")
        daily, = self.reports.glob("*.md")
        report = daily.read_text(encoding="utf-8")
        self.assertIn("merge-only change", report)
        self.assertIn("rule.md", report)

    def test_multiple_targets_are_validated_before_writing(self):
        self.sync("check", "--diff")
        data = {"sources": [self.src, dict(self.src, id="a/two")]}
        self.sources.write_text(json.dumps(data), encoding="utf-8")
        before = self.sources.read_bytes()
        self.sync("pin", "--all", success=False)
        self.assertEqual(self.sources.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
