"""在一次性本地 Git 仓库中验证热点统计，不依赖本仓历史。"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "plugin/skills/se-review/scripts/hotspots.py"


class HotspotsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "代码 仓库"
        self.repo.mkdir()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(
            GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
            GIT_TERMINAL_PROMPT="0", GIT_PAGER="cat", PAGER="cat",
            GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="test@example.invalid",
            GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="test@example.invalid",
        )
        self.git("init", "--quiet", "--template=")

    def git(self, *args):
        subprocess.run(
            ["git", "--no-pager", *args], cwd=self.repo, env=self.env,
            stdin=subprocess.DEVNULL, check=True,
        )

    def snapshot(self, files):
        for name, text in files.items():
            path = self.repo / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "--quiet", "-m", "fixture")

    def report(self, *args, repo=None, fails=False):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--repo", str(repo or self.repo), *args],
            cwd=self.root, env=self.env, stdin=subprocess.DEVNULL,
            capture_output=True, encoding="utf-8",
        )
        if fails:
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("Traceback", result.stderr)
            self.assertTrue(result.stderr.strip())
            self.assertEqual(result.stdout, "")
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, "")
        return result.stdout

    def test_score_uses_commit_count_and_current_lines(self):
        self.snapshot({"中文.dart": "a\n", "other.dart": "one\ntwo\nthree\n"})
        self.snapshot({"中文.dart": "b\n"})
        (self.repo / "中文.dart").write_text("x\ny", encoding="utf-8")
        report = self.report("--top", "1")
        self.assertIn("| 2.2 | 2 | 2 | 中文.dart |", report)
        self.assertNotIn("other.dart", report)
        self.git("diff", "--quiet", "--cached")
        self.assertEqual((self.repo / "中文.dart").read_text(encoding="utf-8"), "x\ny")

    def test_unusual_names_stay_on_one_row(self):
        self.snapshot({" first.dart": "x", "a|b\nc.dart": "x", "src/中文.kt": "x"})
        report = self.report("--ext", ".dart,.kt")
        self.assertIn("|  first.dart |", report)
        self.assertIn(r"| a\|b\nc.dart |", report)
        self.assertIn("| src/中文.kt |", report)

    def test_subdirectory_and_path_filters(self):
        self.snapshot({
            "main.py": "x", "app/main.py": "x", "app/lib/inner.py": "x",
            "app/lib/skip/util.py": "x", "app/lib/t.txt": "x",
        })
        report = self.report(
            "--path", "lib", "--ext", ".py", "--exclude-path", "skip/,misc/",
            repo=self.repo / "app",
        )
        self.assertIn("| lib/inner.py |", report)
        for excluded in ("main.py", "util.py", "t.txt"):
            self.assertNotIn(excluded, report)

    def test_repo_and_literal_path_override_ambient_git_context(self):
        self.snapshot({":!foo/only.py": "x", "foo/x.py": "x", "other.py": "x"})
        self.env["GIT_DIR"] = str(self.root / "unrelated.git")
        report = self.report("--path", ":!foo")
        self.assertIn(":!foo/only.py", report)
        self.assertNotIn("other.py", report)
        self.assertNotIn("foo/x.py", report)

    def test_generated_files_and_optional_test_exclusions(self):
        generated = {
            "generated/gen.py": "x", "src/generated/proto.py": "x", "file.g.kt": "x",
            "src/GeneratedPluginRegistrant.java": "x", ".widget_preview/preview.dart": "x",
            "auto.py": "# 自动生成", "build.dart": "// DO NOT EDIT",
        }
        tests = ["test/a.dart", "src/tests/s.py", "test_util.py", "src/FooTest.java"]
        self.snapshot({**generated, **dict.fromkeys(tests, "x"), "main.dart": "x"})
        report = self.report()
        for path in generated:
            self.assertNotIn(path, report)
        filtered = self.report("--exclude-tests")
        for path in tests:
            self.assertIn(path, report)
            self.assertNotIn(path, filtered)
        self.assertIn("main.dart", filtered)

    def test_no_binary_deleted_or_symlinked_content(self):
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "data.py").write_text("external", encoding="utf-8")
        (self.repo / "link.py").symlink_to(outside / "data.py")
        self.snapshot({
            "asset.bin": "a\0b", "deleted.py": "x", "src/data.py": "x", "keep.py": "x",
        })
        (self.repo / "deleted.py").unlink()
        (self.repo / "src/data.py").unlink()
        (self.repo / "src").rmdir()
        (self.repo / "src").symlink_to(outside, target_is_directory=True)
        report = self.report()
        for name in ("asset.bin", "deleted.py", "data.py", "link.py"):
            self.assertNotIn(name, report)
        self.assertIn("keep.py", report)

    def test_empty_filter_distinct_from_git_or_argument_failure(self):
        self.report(repo=self.root / "missing", fails=True)
        self.report(repo=self.root, fails=True)
        self.report(fails=True)  # Git 尚无提交
        self.snapshot({"a.py": "x"})
        self.report("--top", "0", fails=True)
        self.report("--top", "-1", fails=True)
        self.assertIn("无匹配文件", self.report("--ext", ".dart"))


if __name__ == "__main__":
    unittest.main()
