"""只在临时源码副本中制造无效的入口、链接和评测文件。"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class ValidateTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "repo"
        shutil.copytree(Path(__file__).resolve().parents[1], self.root, symlinks=True,
                        ignore=shutil.ignore_patterns(".git", ".cache", "dist", "__pycache__"))

    def validate(self, error=None):
        result = subprocess.run([sys.executable, "-B", "scripts/validate.py"], cwd=self.root,
                                capture_output=True, text=True, timeout=30)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(result.returncode, int(bool(error)), result.stdout + result.stderr)
        if error:
            self.assertIn(error, result.stdout)
        else:
            self.assertEqual("PASS", result.stdout.strip())

    def test_valid_metadata_and_invalid_scalars(self):
        self.validate()
        entry = self.root / "plugin/skills/se-design/SKILL.md"
        text = entry.read_text(encoding="utf-8")
        for invalid in ["name: second\ndescription: ", "description: Note: ",
                        "description: [" + "a" * 44 + "] # ", 'description: "未闭合']:
            with self.subTest(prefix=invalid):
                entry.write_text(text.replace("description: ", invalid), encoding="utf-8")
                self.validate("se-design/SKILL.md")
        entry.write_text(text, encoding="utf-8")
        template = self.root / "codex/SKILL.md.in"
        template.write_text(template.read_text(encoding="utf-8").replace(
            "  version:", '  version: "1.0.0"\n  version:'), encoding="utf-8")
        self.validate("version")

    def test_source_scope_is_recorded_separately(self):
        path = self.root / "upstream/sources.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        src = next(s for s in data["sources"] if s["pinned_sha"])
        src["watch_paths"].append("new/path")
        path.write_text(json.dumps(data), encoding="utf-8")
        self.validate()
        for key, value in (("reviewed_branch", None), ("reviewed_paths", []),
                           ("watch_paths", ["../parent"]), ("watch_paths", ["a", "a"]),
                           ("reviewed_paths", ["/etc"]), ("reviewed_paths", [None])):
            with self.subTest(key=key, value=value):
                previous, src[key] = src[key], value
                path.write_text(json.dumps(data), encoding="utf-8")
                self.validate(key)
                src[key] = previous

    def test_empty_sections(self):
        spec = self.root / "evals/cases/refactor-price/case.md"
        for empty in ("执行指令", "必须发现", "禁止误报"):
            with self.subTest(section=empty):
                spec.write_text("\n".join(f"## {title}\n" + ("   " if title == empty else "内容")
                                          for title in ("执行指令", "必须发现", "禁止误报")),
                                encoding="utf-8")
                self.validate(empty)

    def test_external_source(self):
        entry = self.root / "plugin/skills/se-refactor/SKILL.md"
        original = self.root.parent / "outside.md"
        entry.rename(original)
        entry.symlink_to(original)
        self.validate("se-refactor")

    def test_internal_metadata_boolean_only(self):
        self.validate()
        entry = self.root / ".agents/skills/upstream-iteration/SKILL.md"
        text = entry.read_text(encoding="utf-8")
        entry.write_text(text.replace("internal: true", "internal: false"), encoding="utf-8")
        self.validate()
        entry.write_text(text.replace("internal: true", "internal: true\n  flag: true"), encoding="utf-8")
        self.validate("flag")
        entry.write_text(text.replace("internal: true", "version: true"), encoding="utf-8")
        self.validate("version")

    def test_published_skills_drift_detected(self):
        skill_md = self.root / "skills/se-craft/SKILL.md"
        skill_md.write_text(skill_md.read_text(encoding="utf-8") + "\ndrift\n", encoding="utf-8")
        self.validate("skills/se-craft 与源码不一致")
        result = subprocess.run([sys.executable, "-B", "scripts/build_skill.py", "--sync-skills"],
                                cwd=self.root, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.validate()


if __name__ == "__main__":
    unittest.main()
