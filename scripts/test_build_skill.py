"""在隔离工作区验证技能分发包和本机安装，不写入真实技能目录。"""
import contextlib
import hashlib
import io
import json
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
        self.link = self.root / ".gemini/config/plugins/se-craft"
        self.env = dict(os.environ, CODEX_HOME=str(self.home), HOME=str(self.root))
        self.dist = self.src / "dist"
        self.template = self.src / "codex/SKILL.md.in"

    def command(self, *args, code=0):
        result = subprocess.run([sys.executable, str(self.script), *args],
                                env=self.env, text=True,
                                stdin=subprocess.DEVNULL, cwd=self.root, capture_output=True)
        out = result.stdout + result.stderr
        self.assertEqual(result.returncode, code, out)
        self.assertNotIn("Traceback", out)
        return out

    def git(self, *args, cwd=None):
        return subprocess.check_output(
            ["git", "-c", "user.name=test", "-c", "user.email=test@example.test",
             "-c", "commit.gpgSign=false", *args],
            env=self.env, cwd=cwd or self.src, text=True, stderr=subprocess.PIPE,
        ).strip()

    def create_repo(self, cwd=None):
        folder = cwd or self.src
        (folder / ".gitignore").write_text("dist/\n", encoding="utf-8")
        self.git("init", "-q", cwd=folder)
        self.git("add", ".", cwd=folder)
        self.git("commit", "-qm", "initial", cwd=folder)
        return self.git("rev-parse", "HEAD", cwd=folder)

    def artifacts(self):
        output, = self.dist.glob("*.zip")
        return output, output.with_suffix(".json")

    def check(self, code=0):
        log = io.StringIO()
        with mock.patch.multiple(build_skill, ROOT=self.src, PLUGIN=self.src / "plugin"), \
                mock.patch.dict(os.environ, self.env), \
                contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            result = build_skill.main(["--check"])
        self.assertEqual(result, code, log.getvalue())
        return log.getvalue()

    def test_provenance_matches_zip_and_records_local_git_without_remote(self):
        first = self.create_repo()
        self.command("--install")
        output, record = self.artifacts()
        old = output.read_bytes()
        info = json.loads(record.read_bytes())
        self.assertEqual(info["sha256"], hashlib.sha256(old).hexdigest())
        self.assertEqual(info["commit"], first)
        self.assertIs(info["dirty"], False)
        # status 可能触发项目的 clean 过滤器。核对阶段只取当前 HEAD。
        with mock.patch.object(subprocess, "check_output", wraps=subprocess.check_output) as calls:
            self.assertIn(first, self.check())
            self.assertFalse(any("status" in call.args[0] for call in calls.call_args_list))
        # 修改非运行文件，ZIP 仍应逐字节一致。
        (self.src / "notes").touch()
        self.command()
        self.assertEqual(output.read_bytes(), old)
        self.assertIs(json.loads(record.read_bytes())["dirty"], True)
        self.assertIn("不能证明", self.check())
        self.git("add", "notes")
        self.command()
        self.assertIs(json.loads(record.read_bytes())["dirty"], True)
        self.git("commit", "-qm", "notes")
        out = self.check()
        self.assertIn("当前 HEAD 不同", out)
        self.command()
        self.assertEqual(output.read_bytes(), old)
        self.assertEqual(json.loads(record.read_bytes())["commit"], self.git("rev-parse", "HEAD"))

    def test_unknown_git_and_enclosing_repository_do_not_claim_commit(self):
        self.create_repo(self.root)
        self.command("--install")
        output, record = self.artifacts()
        old = output.read_bytes()
        for missing in (False, True):
            if missing:
                self.create_repo()
                self.env["PATH"] = ""
            self.command()
            data = json.loads(record.read_bytes())
            self.assertIsNone(data["commit"])
            self.assertIsNone(data["dirty"])
            self.assertEqual(output.read_bytes(), old)
            self.assertIn("未知", self.command("--check"))

    def test_gitfile_and_dirty_submodule(self):
        self.create_repo()
        child = self.root / "dependency"
        child.mkdir()
        self.create_repo(child)
        self.git("-c", "protocol.file.allow=always", "submodule", "add", str(child), "child")
        self.git("commit", "-qm", "submodule")
        # 子模块目录中的 .git 是文件，应识别子模块自己的提交。
        with mock.patch.object(build_skill, "ROOT", self.src / "child"):
            self.assertEqual(build_skill.git_source(), (self.git("rev-parse", "HEAD", cwd=child), False))
        (self.src / "child/untracked").touch()
        self.command()
        _, record = self.artifacts()
        self.assertIs(json.loads(record.read_bytes())["dirty"], True)

    def test_check_reports_missing_bad_or_unrelated_record_separately(self):
        self.command("--install")
        output, record = self.artifacts()
        original = json.loads(record.read_bytes())
        record.unlink()
        self.assertIn("来源记录缺失", self.check())
        self.assertFalse(record.exists())
        for bad in ("{", "[]", json.dumps(dict(original, dirty=0)),
                    json.dumps(dict(original, schema=2)),
                    '{"dirty":false,' + json.dumps(original)[1:],
                    json.dumps(dict(original, sha256=int("1" * 64))),
                    json.dumps(dict(original, commit="short")),
                    json.dumps(dict(original, version="9.8.7"))):
            with self.subTest(bad=bad):
                record.write_text(bad, encoding="utf-8")
                out = self.check()
                self.assertIn("来源记录无效", out)
                self.assertIn("源码 ↔ ZIP：一致", out)
                self.assertNotIn("ZIP 损坏", out)
                self.assertEqual(record.read_text(encoding="utf-8"), bad)
        record.write_text(json.dumps(original), encoding="utf-8")
        os.utime(record, (1, 1))
        self.assertIn("早于 ZIP", self.check())
        # 仅改压缩包注释，运行文件完全不变，来源记录须独立报错。
        with zipfile.ZipFile(output, "a") as package:
            package.comment = b"other package"
        out = self.check()
        self.assertIn("SHA-256 不匹配", out)
        self.assertIn("源码 ↔ ZIP：一致", out)
        self.assertNotIn("ZIP 损坏", out)

    def test_record_publication_error_preserves_new_install_and_zip(self):
        self.command()
        output, record = self.artifacts()
        before = record.read_bytes()
        self.change_template()
        replace = os.replace

        def deny_record(src, dest):
            if dest == record:
                raise OSError("interrupted")
            replace(src, dest)

        log = self.run_fault(mock.patch.object(os, "replace", deny_record))
        self.assertIn("来源记录更新失败", log)
        self.assertIn("已保留", log)
        self.assertEqual(record.read_bytes(), before)
        self.assertIn("SHA-256 不匹配", self.check())
        self.command()
        self.assertIn("SHA-256 匹配", self.check())
        self.assertEqual(set(self.dist.iterdir()), {record, output})

    def test_output_links_are_neither_read_nor_replaced(self):
        self.command("--install")
        output, record = self.artifacts()
        for item in (record, output, self.dist):
            with self.subTest(item=item):
                original = self.root / item.name
                item.rename(original)
                item.symlink_to(original)
                self.assertIn("符号链接", self.check(code=0 if item == record else 1))
                self.assertIn("符号链接", self.command(code=1))
                self.assertTrue(item.is_symlink())
                item.unlink()
                original.rename(item)

    def test_antigravity_location_report_does_not_rewrite_links(self):
        self.command("--install")
        self.assertIn("Antigravity 未安装", self.check())
        self.link.parent.mkdir(parents=True)
        for target, expected in ((self.src / "plugin", "指向当前插件"),
                                 (self.root, "指向其他位置"),
                                 ("missing", "链接失效"), (self.link.name, "链接失效")):
            with self.subTest(target=target):
                self.link.symlink_to(target)
                out = self.check()
                self.assertIn(expected, out)
                self.assertIn(str(target), out)
                self.assertEqual(os.readlink(self.link), str(target))
                self.link.unlink()
        self.link.mkdir()
        self.assertIn("非符号链接", self.check())

    def test_missing_codex_reports_valid_package(self):
        self.command()
        out = self.command("--check", code=1)
        self.assertIn("源码 ↔ ZIP：一致", out)
        self.assertIn("SHA-256 匹配", out)
        self.assertIn("Codex 未安装", out)
        self.assertNotIn("ZIP 损坏", out)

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
                mock.patch.dict(os.environ, self.env), \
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
                self.assertEqual(set(self.dist.iterdir()), {output, output.with_suffix(".json")})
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
