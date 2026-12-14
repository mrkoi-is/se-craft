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

    def read_config(self):
        return json.loads(self.sources.read_text(encoding="utf-8"))["sources"]

    def configure(self, *sources):
        self.sources.write_text(json.dumps({"sources": list(sources)}), encoding="utf-8")

    def diff(self, *options, success=True):
        before = set(self.reports.glob("*.md"))
        self.sync("check", "--diff", *options, success=success)
        new, = set(self.reports.glob("*.md")) - before
        return new.read_text(encoding="utf-8")

    def first_review(self):
        tip = self.git("rev-parse", "HEAD")
        self.diff()
        self.sync("pin", self.src["id"], "--sha", tip)
        return tip

    def test_no_baseline_requires_explicit_review_of_reported_sha(self):
        self.sync("check")
        self.sync("pin", "a/one", "--sha", self.first, success=False)
        report = self.diff()
        self.assertIn("待首审", report)
        self.assertNotIn("净变化为零", report)
        for args in [("--all",), ("a/one",)]:
            self.sync("pin", *args, success=False)
        self.sync("pin", "a/one", "--sha", self.first)
        src, = self.read_config()
        self.assertEqual(src["reviewed_branch"], "main")
        self.assertEqual(src["reviewed_paths"], ["rule.md"])

    def test_new_scope_on_same_commit_and_branch_change_need_review(self):
        (self.remote / "setup.md").write_text("unreviewed\n")
        self.git("add", "setup.md")
        latest = self.commit("unchanged scope")
        self.first_review()
        src, = self.read_config()
        src["watch_paths"].append("setup.md")
        self.configure(src)
        self.sync("pin", "a/one", "--sha", latest, success=False)
        report = self.diff()
        self.assertIn("新增待首审", report)
        self.assertIn("setup.md", report)
        self.sync("pin", "a/one", success=False)
        self.sync("pin", "--all", success=False)
        self.sync("pin", "a/one", "--sha", latest)
        self.assertNotIn("待首审", self.diff())
        self.git("branch", "topic")
        src, = self.read_config()
        self.configure(dict(src, branch="topic"))
        self.sync("pin", "a/one", "--sha", latest, success=False)
        self.assertIn("分支变更", self.diff())
        self.sync("pin", "a/one", success=False)
        self.sync("pin", "a/one", "--sha", latest)
        self.assertEqual(self.read_config()[0]["reviewed_branch"], "topic")

    def test_legacy_pin_and_invalid_snapshot_must_not_imply_reviewed_scope(self):
        self.configure(dict(self.src, pinned_sha=self.first, reviewed_at="2026-11-27"))
        self.assertIn("旧基线缺少分支或范围证据", self.diff())
        self.sync("pin", "--all", success=False)
        self.sync("pin", "a/one", "--sha", self.first)
        self.assertEqual(self.read_config()[0]["reviewed_paths"], ["rule.md"])
        stamp, = (self.root / ".cache" / "upstream" / "checks").glob("*.json")
        broken = json.loads(stamp.read_text(encoding="utf-8"))
        del broken["error"]
        stamp.write_text(json.dumps(broken), encoding="utf-8")
        self.sync("pin", "a/one", "--sha", self.first, success=False)
        stamp.write_text("[]", encoding="utf-8")
        self.sync("pin", "a/one", "--sha", self.first, success=False)

    def test_outside_summary_and_merge_revert(self):
        self.first_review()
        for name in ("README.md", ".changeset/a.md", ".changeset/b.md", "setup/SKILL.md"):
            path = self.remote / name
            path.parent.mkdir(exist_ok=True)
            path.write_text("outside\n")
        self.git("add", ".")
        self.git("commit", "-qm", "outside")
        self.git("commit", "-qm", "second", "--allow-empty")
        report = self.diff()
        self.assertIn("分支新增 2", report)
        self.assertIn("关注路径净变化为零", report)
        self.assertIn("范围外净变化 4", report)
        self.assertLess(report.index("README.md"), report.index(".changeset/"))
        self.assertLess(report.index("setup/SKILL.md"), report.index(".changeset/"))
        self.commit("changed")
        self.commit("v1")
        report = self.diff()
        self.assertIn("changed", report)
        self.assertIn("关注路径净变化为零", report)

    def test_rename_out_of_scope_is_anomaly_and_recovery_works(self):
        self.first_review()
        self.git("mv", "rule.md", "other.md")
        self.git("commit", "-qm", "rename")
        latest = self.git("rev-parse", "HEAD")
        report = self.diff(success=False)
        self.assertIn("不存在", report)
        self.assertIn("other.md", report)
        self.assertIn("rule.md", report)
        self.assertNotIn("净变化为零", report)
        self.sync("pin", "a/one", success=False)
        self.sync("pin", "a/one", "--sha", latest, success=False)
        self.assertEqual(self.pinned(), self.first)
        self.configure(dict(self.read_config()[0], watch_paths=["other.md"]))
        self.assertIn("新增待首审", self.diff())
        self.sync("pin", "a/one", "--sha", latest)

    def test_failed_report_or_corrupted_report_cannot_pin(self):
        self.first_review()
        second = self.commit("v2")
        self.diff()
        old = self.reports.with_name("saved")
        self.reports.rename(old)
        self.reports.touch()
        self.sync("check", "--diff", success=False)
        self.reports.unlink()
        old.rename(self.reports)
        self.sync("pin", "a/one", success=False)
        self.sync("pin", "a/one", "--sha", second, success=False)
        self.assertEqual(self.pinned(), self.first)
        before = set(self.reports.glob("*.md"))
        self.diff()
        report, = set(self.reports.glob("*.md")) - before
        report.write_text("truncated\n")
        self.sync("pin", "a/one", "--sha", second, success=False)
        report.unlink()
        self.sync("pin", "a/one", success=False)
        self.assertEqual(self.pinned(), self.first)
        self.diff()
        self.sync("pin", "a/one")
        self.assertEqual(self.pinned(), second)

    def test_two_sources_partial_failure_and_retry(self):
        self.configure(self.src, dict(self.src, id="a/two", watch_paths=["setup.md"]))
        report = self.diff(success=False)
        self.assertIn("setup.md", report)
        self.sync("pin", "a/one", "--sha", self.first)
        self.sync("pin", "a/two", "--sha", self.first, success=False)
        first, other = self.read_config()
        self.configure(first, dict(other, watch_paths=["rule.md"]))
        self.diff("--only", "a/two")
        self.sync("pin", "a/two", "--sha", self.first)
        self.commit("v2")
        self.diff()
        self.remote.rename(self.root / "missing")
        self.diff("--only", "a/two", success=False)
        before = self.sources.read_bytes()
        self.sync("pin", "--all", success=False)
        self.assertEqual(self.sources.read_bytes(), before)
        self.sync("pin", "a/one")

    def test_diff_summary_and_two_partial_reports_survive(self):
        self.configure(self.src, dict(self.src, id="a/two"))
        self.diff()
        original, = self.reports.glob("*.md")
        previous = original.read_bytes()
        self.sync("check")
        self.diff("--only", "a/one")
        self.diff("--only", "a/two")
        self.assertEqual(len(list(self.reports.glob("*.md"))), 4)
        self.assertEqual(original.read_bytes(), previous)
        summary, = self.reports.glob("*-summary.md")
        self.assertIn("未比较路径", summary.read_text(encoding="utf-8"))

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
        self.sync("pin", "a/one", "--sha", self.first)
        self.assertEqual(self.pinned(), self.first)
        self.sync("check", "--diff")
        self.sync("pin", "a/one", "--sha", self.first, success=False)
        self.assertEqual(self.pinned(), self.first)
        self.sync("pin", "--all")
        self.assertEqual(self.pinned(), second)

    def test_rewind_has_diff_even_when_commit_range_is_empty(self):
        second = self.commit("v2")
        self.first_review()
        self.git("update-ref", "refs/heads/main", self.first)
        report = self.diff()
        self.assertIn("分支回退", report)
        self.assertIn("当前关注路径的净变化", report)
        self.assertGreaterEqual(report.count("rule.md"), 2)
        before = self.sources.read_bytes()
        self.sync("pin", "--all", success=False)
        self.sync("pin", "a/one", success=False)
        for sha in ("HEAD", "", "f" * 40, self.git("rev-parse", "HEAD^{tree}"), second):
            with self.subTest(sha=sha):
                self.sync("pin", "a/one", "--sha", sha, success=False)
                self.assertEqual(self.sources.read_bytes(), before)
        self.sync("pin", "a/one", "--sha", self.first)
        self.assertEqual(self.pinned(), self.first)

    def test_rewritten_history_requires_confirmation_even_with_same_tree(self):
        previous = self.commit("v2")
        self.first_review()
        self.git("commit", "--amend", "--quiet", "-m", "replacement")
        replacement = self.git("rev-parse", "HEAD")
        report = self.diff()
        self.assertIn("分支历史分叉", report)
        self.assertIn("关注路径净变化为零", report)
        self.assertIn("--sha", report)
        before = self.sources.read_bytes()
        self.sync("pin", "--all", success=False)
        self.sync("pin", "a/one", success=False)
        self.sync("pin", "a/one", "--sha", previous, success=False)
        self.assertEqual(self.sources.read_bytes(), before)
        self.sync("pin", "a/one", "--sha", replacement)
        self.assertEqual(self.pinned(), replacement)
        self.sync("pin", "--all")

    def test_checked_commit_no_longer_on_mirror_branch_is_rejected(self):
        self.first_review()
        second = self.commit("v2")
        self.diff()
        mirror = self.root / ".cache" / "upstream" / "a__one"
        self.command("git", "-C", mirror, "update-ref", "refs/heads/main", self.first)
        self.sync("pin", "a/one", "--sha", second, success=False)
        self.sync("pin", "--all", success=False)
        self.assertEqual(self.pinned(), self.first)

    def test_watch_path_changed_only_in_merge(self):
        self.first_review()
        self.git("switch", "-c", "topic")
        self.git("commit", "--quiet", "--allow-empty", "-m", "topic")
        self.git("switch", "main")
        self.git("merge", "--no-ff", "--no-edit", "--no-commit", "topic")
        self.commit("merge-only change")
        report = self.diff()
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
