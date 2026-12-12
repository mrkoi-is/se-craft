"""在隔离工作区验证技能分发包和本机安装，不写入真实技能目录。"""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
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

    def test_install_matches_zip_and_preserves_existing_user_edits(self):
        for name in ("codex", "plugin"):
            shutil.copytree(build_skill.ROOT / name, self.root / name)
        script = self.root / "scripts/build_skill.py"
        script.parent.mkdir()
        shutil.copyfile(build_skill.ROOT / "scripts/build_skill.py", script)
        home = self.root / "Codex Home"
        env = dict(os.environ, CODEX_HOME=str(home))

        def install():
            return subprocess.run([sys.executable, str(script), "--install"], env=env,
                                  stdin=subprocess.DEVNULL, cwd=home.parent, capture_output=True)

        result = install()
        self.assertEqual(result.returncode, 0, result.stderr)
        skills = home / "skills"
        with zipfile.ZipFile(next((self.root / "dist").glob("*.zip"))) as package:
            files = {p.relative_to(skills).as_posix(): p.read_bytes()
                     for p in skills.rglob("*") if p.is_file()}
            self.assertEqual(files, {n: package.read(n) for n in package.namelist()})
        entry = skills / "se-craft/SKILL.md"
        entry.write_bytes(b"edited")
        self.assertNotEqual(install().returncode, 0)
        self.assertEqual(entry.read_bytes(), b"edited")


if __name__ == "__main__":
    unittest.main()
