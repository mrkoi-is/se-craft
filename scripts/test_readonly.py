"""在临时项目重放审查指南里的 Git 操作。技能选择哪些命令另由独立会话评估。"""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
PREPARE = ROOT / "evals/cases/review-worktree/prepare.py"
GUIDE = ROOT / "plugin/skills/se-review/SKILL.md"
ENTRY = ROOT / "codex/SKILL.md.in"
DIFF = ("git", "--no-optional-locks", "diff", "--no-ext-diff", "--no-textconv")


class ReadOnlyTests(unittest.TestCase):
    def fixture(self, *args):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
                        GIT_TERMINAL_PROMPT="0", GIT_ALLOW_PROTOCOL="file")
        self.command(sys.executable, PREPARE, *args)

    def command(self, *args, failure=False):
        r = subprocess.run(args, cwd=self.repo, env=self.env, stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, timeout=20)
        self.assertEqual(r.returncode, int(failure), r.stdout + r.stderr)
        return r.stderr if failure else r.stdout

    def verify(self, *problems):
        result = self.command(sys.executable, PREPARE, "--check", failure=bool(problems))
        if problems:
            self.assertEqual(result.strip(), "FAIL " + ", ".join(problems))
        else:
            self.assertIn("PASS", result)

    def test_every_diff_example_uses_both_guards(self):
        for path in (ENTRY, GUIDE):
            examples = re.findall(r"`(git (?:--no-optional-locks )?diff[^`]*)`",
                                  path.read_text(encoding="utf-8"))
            self.assertTrue(examples, path)
            for example in examples:
                self.assertEqual(tuple(example.split()[:len(DIFF)]), DIFF, example)
        self.assertIn("git --no-optional-locks status", GUIDE.read_text(encoding="utf-8"))

    def test_probe_catches_both_drivers_and_mutations(self):
        self.fixture()
        self.command("git", "diff", "--cached")
        self.verify("textconv", "external")
        link = self.repo / "requirements.md"
        link.unlink()
        link.symlink_to("label.py")
        self.verify("files", "textconv", "external")
        self.command("git", "add", "label.py")
        self.verify("files", "staged", "textconv", "external")

    def test_worktree_and_index_disagree(self):
        self.fixture()
        self.command("git", "--no-optional-locks", "status", "--short")
        staged = self.command(*DIFF, "--cached")
        self.assertIn("+    return 0 < n <= 20", staged)
        self.assertIn("+    return s.lower().strip()", staged)
        self.assertNotIn("fee.py", staged)
        self.assertIn("lower", self.command("git", "cat-file", "blob", ":label.py"))
        self.assertIn("-    return s.lower().strip()", self.command(*DIFF))
        final = self.command(*DIFF, "HEAD")
        self.assertIn("quota.py", final)
        self.assertNotIn("label.py", final)
        self.assertEqual(self.command("git", "ls-files", "--others", "--exclude-standard", "-z"),
                         "fee.py\0")
        self.verify()

    def test_pr_uses_target_not_local_fixes(self):
        self.fixture("--pr")
        pr = self.command(*DIFF, "main...feature")
        self.assertIn("csv_export.py", pr)
        self.assertNotIn("json_export.py", pr)
        self.assertIn("ValueError", self.command("git", "cat-file", "blob", "feature:SPEC.md"))
        self.assertNotIn("ValueError", (self.repo / "SPEC.md").read_text(encoding="utf-8"))
        self.assertNotIn("normalize_name", self.command("git", "cat-file", "blob",
                                                      "feature:json_export.py"))
        self.assertIn("normalize_name", (self.repo / "json_export.py").read_text())
        self.verify()


if __name__ == "__main__":
    unittest.main()
