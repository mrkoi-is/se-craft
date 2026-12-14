"""在隔离工作区验证技能分发包和本机安装，不写入真实技能目录。"""
import contextlib
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zipfile

if __package__:
    from . import build_skill
else:
    import build_skill


class SkillPackageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_reproducible_archive_runs_after_relocation(self):
        src = self.root / "se-craft"
        build_skill.build(src)
        first, second = self.root / "a.zip", self.root / "b.zip"
        build_skill.archive(src, first)
        build_skill.archive(src, second)
        self.assertEqual(first.read_bytes(), second.read_bytes())
        with zipfile.ZipFile(first) as package:
            self.assertIsNone(package.testzip())
            self.assertEqual([n for n in package.namelist() if n.endswith("SKILL.md")],
                             ["se-craft/SKILL.md"])
            package.extractall(self.root / "解压 位置")
        skill = self.root / "解压 位置" / "se-craft"
        build_skill.check_bundle(skill)
        self.assertEqual([p.name for p in skill.rglob("*.py")], ["hotspots.py"])
        subprocess.run([sys.executable, "scripts/hotspots.py", "--help"], cwd=skill,
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, check=True)

    def test_bad_links_and_unreachable_files_fail(self):
        src = self.root / "se-craft"
        build_skill.build(src)
        other = self.root / "outside.md"
        other.touch()
        entry = src / "SKILL.md"
        original = entry.read_text(encoding="utf-8")
        for link in ("missing.md", "../outside.md"):
            entry.write_text(original + f"\n[引用]({link})\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                build_skill.check_bundle(src)
        entry.write_text(original, encoding="utf-8")
        (src / "unexpected.md").touch()
        with self.assertRaises(ValueError):
            build_skill.check_bundle(src)


class BuildCommandTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.src = self.root / "source"
        for name in ("codex", "plugin"):
            shutil.copytree(build_skill.ROOT / name, self.src / name)
        self.script = self.src / "scripts/build_skill.py"
        self.script.parent.mkdir()
        for name in ("build_skill.py", "skill_header.py"):
            shutil.copyfile(build_skill.ROOT / "scripts" / name, self.script.parent / name)
        self.home = self.root / "Codex Home"
        self.target = self.home / "skills/se-craft"
        self.dist = self.src / "dist"
        self.template = self.src / "codex/SKILL.md.in"

    def command(self, *args, code=0):
        result = subprocess.run([sys.executable, str(self.script), *args],
                                env=dict(os.environ, CODEX_HOME=str(self.home)), text=True,
                                stdin=subprocess.DEVNULL, cwd=self.root, capture_output=True)
        out = result.stdout + result.stderr
        self.assertEqual(result.returncode, code, out)
        self.assertNotIn("Traceback", out)
        return out

    def change_template(self):
        with self.template.open("a", encoding="utf-8") as f:
            f.write("\n同版本改动\n")

    def test_install_matches_zip_and_preserves_existing_user_edits(self):
        self.command("--install")
        output, = self.dist.glob("*.zip")
        old = output.read_bytes()
        with zipfile.ZipFile(output) as package:
            files = {p.relative_to(self.target.parent).as_posix(): p.read_bytes()
                     for p in self.target.rglob("*") if p.is_file()}
            self.assertEqual(files, {n: package.read(n) for n in package.namelist()})
        entry = self.target / "SKILL.md"
        entry.write_bytes(b"edited")
        self.change_template()
        self.command("--install", code=2)
        self.assertEqual(entry.read_bytes(), b"edited")
        self.assertEqual(output.read_bytes(), old)

    def test_existing_file_and_dangling_install_link_prevent_publication(self):
        self.target.parent.mkdir(parents=True)
        self.target.touch()
        self.command("--install", code=2)
        self.target.unlink()
        self.target.symlink_to("missing")
        self.command("--install", code=2)
        self.assertTrue(self.target.is_symlink())
        self.assertFalse(self.dist.exists())

    def test_rejects_external_sources_and_broken_links_without_changing_package(self):
        self.command()
        output, = self.dist.glob("*.zip")
        old = output.read_bytes()
        for item in ("plugin/plugin.json", "codex/SKILL.md.in", "plugin/skills/se-refactor/SKILL.md",
                     "plugin/skills/se-design", "plugin/references", "plugin/references/stacks",
                     "codex/agents/openai.yaml", "plugin/skills/se-review/scripts/hotspots.py"):
            with self.subTest(item=item):
                source = self.src / item
                outside = self.root / "external"
                source.rename(outside)
                source.symlink_to(outside)
                self.command(code=1)
                source.unlink()
                outside.rename(source)
        self.template.unlink()
        self.template.symlink_to("missing")
        self.command(code=1)
        self.template.unlink()
        self.template.symlink_to(self.template.name)
        self.command(code=1)
        self.assertIn("无法判定", self.command("--check", code=1))
        self.assertEqual(output.read_bytes(), old)

    def test_build_validates_both_source_and_generated_header(self):
        for path in (self.src / "plugin/skills/se-review/SKILL.md", self.template):
            with self.subTest(path=path):
                original = path.read_text(encoding="utf-8")
                path.write_text(original.replace("description: ", "description: Note: "), encoding="utf-8")
                self.assertIn(str(path), self.command(code=1))
                path.write_text(original, encoding="utf-8")

    def test_check_is_read_only_and_detects_same_version_divergence(self):
        self.command("--install", "--check", code=2)
        out = self.command("--check", code=1)
        self.assertIn("未安装", out)
        self.assertIn("ZIP 缺失", out)
        self.assertFalse(self.dist.exists())
        self.assertFalse(self.home.exists())
        self.assertFalse((self.src / "scripts/__pycache__").exists())
        self.command("--install")
        self.command("--check")
        output, = self.dist.glob("*.zip")
        old = output.read_bytes()
        self.change_template()
        out = self.command("--check", code=1)
        self.assertIn("ZIP ↔ Codex：一致", out)
        self.assertIn("源码 ↔ Codex：不一致", out)
        self.assertIn("内容不同 'SKILL.md'", out)
        self.assertNotIn("重打", out)
        self.assertEqual(output.read_bytes(), old)
        self.assertNotIn("同版本改动", (self.target / "SKILL.md").read_text(encoding="utf-8"))
        (self.target / "SKILL.md").unlink()
        (self.target / "extra").touch()
        out = self.command("--check", code=1)
        self.assertIn("缺失 'SKILL.md'", out)
        self.assertIn("多余 'extra'", out)
        self.assertFalse((self.target / "SKILL.md").exists())
        self.assertTrue((self.target / "extra").exists())

    def test_check_reports_independent_failures(self):
        self.command("--install")
        output, = self.dist.glob("*.zip")
        self.template.write_text("broken", encoding="utf-8")
        out = self.command("--check", code=1)
        self.assertIn("无法判定", out)
        self.assertIn("ZIP ↔ Codex：一致", out)
        shutil.copyfile(build_skill.ROOT / "codex/SKILL.md.in", self.template)
        output.write_bytes(b"broken")
        out = self.command("--check", code=1)
        self.assertIn("ZIP 损坏", out)
        self.assertIn("源码 ↔ Codex：一致", out)
        self.assertEqual(output.read_bytes(), b"broken")
        (self.target / "unsafe").symlink_to(self.template)
        self.assertIn("符号链接", self.command("--check", code=1))

    def test_unreadable_install_still_allows_zip_comparison(self):
        self.command("--install")
        output, = self.dist.glob("*.zip")
        log = io.StringIO()
        read = build_skill.directory_files

        def deny_target(folder):
            if folder == self.target:
                raise PermissionError("denied")
            return read(folder)

        with mock.patch.multiple(build_skill, ROOT=self.src, PLUGIN=self.src / "plugin"), \
                mock.patch.object(build_skill, "directory_files", deny_target), \
                contextlib.redirect_stdout(log):
            self.assertEqual(build_skill.check(self.root / "build", output, self.target), 1)
        self.assertIn("源码 ↔ ZIP：一致", log.getvalue())
        self.assertIn("Codex 无法读取", log.getvalue())

    def run_fault(self, fault):
        log = io.StringIO()
        with mock.patch.multiple(build_skill, ROOT=self.src, PLUGIN=self.src / "plugin"), \
                mock.patch.dict(os.environ, CODEX_HOME=str(self.home)), fault, \
                contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            self.assertEqual(build_skill.main(["--install"]), 1)
        return log.getvalue()

    def test_interrupt_before_install_leaves_old_zip_and_no_partial_target(self):
        self.command()
        output, = self.dist.glob("*.zip")
        old = output.read_bytes()
        self.change_template()
        for owner, name in ((build_skill, "archive"), (shutil, "copytree")):
            with self.subTest(name=name):
                self.run_fault(mock.patch.object(owner, name, side_effect=OSError("interrupted")))
                self.assertEqual(output.read_bytes(), old)
                self.assertEqual(list(self.dist.iterdir()), [output])
                self.assertFalse(self.target.exists())

    def test_last_replace_failure_preserves_install_and_supports_rebuild(self):
        self.command()
        output, = self.dist.glob("*.zip")
        old = output.read_bytes()
        self.change_template()
        log = self.run_fault(mock.patch.object(os, "replace", side_effect=OSError("interrupted")))
        self.assertIn("安装成功", log)
        self.assertIn("ZIP 更新失败", log)
        self.assertEqual(output.read_bytes(), old)
        installed = build_skill.directory_files(self.target)
        out = self.command("--check", code=1)
        self.assertIn("源码 ↔ Codex：一致", out)
        self.assertIn("单独重打", out)
        self.command()
        self.command("--check")
        self.assertEqual(build_skill.directory_files(self.target), installed)
        self.assertNotEqual(output.read_bytes(), old)

    def test_failed_first_zip_replace_leaves_no_package(self):
        self.run_fault(mock.patch.object(os, "replace", side_effect=OSError("interrupted")))
        self.assertEqual(list(self.dist.iterdir()), [])
        self.assertIn("源码 ↔ Codex：一致", self.command("--check", code=1))


if __name__ == "__main__":
    unittest.main()
