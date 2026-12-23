#!/usr/bin/env python3
"""从插件生成独立的 se-craft 技能。只打包运行时文件，不依赖源码目录。"""
import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path

if __name__ == "__main__":
    # 本地核对即便首次运行也不应给源码目录留下导入缓存。
    sys.dont_write_bytecode = True

if __package__:
    from .skill_header import parse_frontmatter
else:
    from skill_header import parse_frontmatter

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugin"
MODES = ("se-review", "se-design", "se-refactor")
NAME = "se-craft"
COMMIT = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")


def checked_source(path):
    """所有构建输入必须是源码树内的常规文件，不能借链接或父目录绕出。"""
    path = Path(path)
    if not path.is_relative_to(ROOT) or path.resolve(strict=True) != path or not path.is_file():
        raise ValueError(f"构建输入越界或类型错误 {path}")
    return path


def reference_sources(folder):
    # rglob 会静默跳过目录链接，不能据此判断参考资料完整。
    if folder.resolve(strict=True) != folder or not folder.is_relative_to(ROOT):
        raise ValueError(f"参考目录越界 {folder}")
    for path in folder.iterdir():
        if path.is_symlink():
            raise ValueError(f"参考资料不能是符号链接 {path}")
        if path.is_dir():
            yield from reference_sources(path)
        elif path.suffix == ".md":
            yield path


def plugin_version():
    meta = json.loads(checked_source(PLUGIN / "plugin.json").read_text(encoding="utf-8"))
    version = meta.get("version") if isinstance(meta, dict) else None
    if not isinstance(version, str) or not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError(f"无效版本号 {version!r}")
    return version


def skill_text(source, name, version=None):
    text = checked_source(source).read_text(encoding="utf-8")
    if version:
        text = text.replace("@VERSION@", version)
    try:
        fields = parse_frontmatter(text)
        if fields.get("name") != name:
            raise ValueError(f"技能名应为 {name}")
        if version and fields.get("metadata", {}).get("version") != version:
            raise ValueError("技能版本与插件不符")
    except ValueError as exc:
        raise ValueError(f"{source}：{exc}") from exc
    return text


def build(dest):
    """将一个完整技能写入新的目录，返回插件版本号。"""
    version = plugin_version()
    dest.mkdir()
    entry = skill_text(ROOT / "codex/SKILL.md.in", NAME, version)
    (dest / "SKILL.md").write_text(entry, encoding="utf-8")
    refs = dest / "references"
    refs.mkdir()
    # 保留原插件三份正文作为唯一来源，避免嵌套技能与重复触发。
    for mode in MODES:
        source = PLUGIN / "skills" / mode / "SKILL.md"
        _, sep, body = skill_text(source, mode).partition("\n---\n")
        if not sep or not body.strip():
            raise ValueError(f"缺少技能正文 {source}")
        body = body.replace("](../../references/", "](").replace("](scripts/", "](../scripts/")
        (refs / f"{mode}.md").write_text(body.lstrip(), encoding="utf-8")
    assets = {
        "agents/openai.yaml": ROOT / "codex/agents/openai.yaml",
        "scripts/hotspots.py": PLUGIN / "skills/se-review/scripts/hotspots.py",
    }
    for source in reference_sources(PLUGIN / "references"):
        assets[source.relative_to(PLUGIN).as_posix()] = source
    for relative, source in assets.items():
        target = dest / relative
        if target.exists():
            raise ValueError(f"资源冲突 {source}")
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(checked_source(source), target)
    check_bundle(dest)
    return version


def check_bundle(dest):
    """从入口遍历实际可到达的本地资源，拒绝断链、越界或未接入的指南。"""
    root = dest.resolve()
    if list(root.rglob("SKILL.md")) != [root / "SKILL.md"]:
        raise ValueError("技能必须只有一个根入口")
    seen = set()
    pending = [root / "SKILL.md"]
    while pending:
        path = pending.pop()
        if path in seen:
            continue
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError(f"技能链接越界或丢失 {path}")
        seen.add(path)
        if path.suffix != ".md":
            continue
        for link in re.findall(r"\]\(([^)\s]+)\)", path.read_text(encoding="utf-8")):
            if not link.startswith(("https://", "http://", "#")):
                pending.append((path.parent / link.split("#", 1)[0]).resolve())
    unused = {p for p in root.rglob("*") if p.is_file()} - seen - {root / "agents/openai.yaml"}
    if unused:
        raise ValueError(f"入口无法访问 {sorted(unused)}")


def archive(src, output):
    # 使用固定元数据，相同内容重复构建得到相同的 ZIP。
    with zipfile.ZipFile(output, "w") as package:
        for path in sorted(src.rglob("*")):
            if path.is_file():
                info = zipfile.ZipInfo(path.relative_to(src.parent).as_posix())
                info.external_attr = 0o100644 << 16
                package.writestr(info, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)


def digest(stream):
    result = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        result.update(chunk)
    return result.hexdigest()


def directory_files(folder):
    """按相对路径核对运行文件，不能沿着安装副本里的链接读取其他内容。"""
    files = {}

    def visit(path):
        mode = path.lstat().st_mode
        if stat.S_ISDIR(mode):
            for child in path.iterdir():
                visit(child)
        elif path != folder and stat.S_ISREG(mode):
            with path.open("rb") as stream:
                files[path.relative_to(folder).as_posix()] = digest(stream)
        else:
            raise ValueError(f"类型异常或符号链接 {path}")

    visit(folder)
    return files


def check_artifact(path, *, writing=False):
    if path.parent.is_symlink():
        raise ValueError(f"输出目录不能是符号链接 {path.parent}")
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        if writing:
            return
        raise
    if not stat.S_ISREG(mode):
        raise ValueError(f"产物类型异常或符号链接 {path}")


def inspect_zip(path):
    """对同一打开的 ZIP 核对包内文件及包本身的 SHA-256。"""
    check_artifact(path)
    files = {}
    with path.open("rb") as raw, zipfile.ZipFile(raw) as package:
        for info in package.infolist():
            name = info.filename
            relative = name.removeprefix(NAME + "/")
            if (relative == name or "\\" in relative or relative in files
                    or any(part in ("", ".", "..") for part in relative.split("/"))
                    or stat.S_IFMT(info.external_attr >> 16) not in (0, stat.S_IFREG)):
                raise ValueError(f"ZIP 文件路径重复或类型异常 {name!r}")
            with package.open(info) as stream:
                files[relative] = digest(stream)
        raw.seek(0)
        return files, digest(raw)


def git_source(*, head_only=False):
    """仅查询本地源码根。允许子模块或 worktree 的 .git 文件，不继承父仓库。"""
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="")
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR"):
        env.pop(key, None)

    def git(*args):
        return subprocess.check_output(
            ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", *args],
            cwd=ROOT, env=env, stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10,
        ).rstrip(b"\n")

    try:
        git_dir = ROOT / ".git"
        if git_dir.is_symlink() or not git_dir.exists():
            return None, None
        if Path(os.fsdecode(git("rev-parse", "--show-toplevel"))).resolve() != ROOT:
            return None, None
        head = git("rev-parse", "--verify", "HEAD^{commit}").decode("ascii")
        if not COMMIT.fullmatch(head):
            return None, None
        # 只读核对时避免 status 触发项目的 clean 过滤器。
        if head_only:
            return head, None
        changes = git("status", "--porcelain=v1", "-z", "--untracked-files=normal",
                      "--ignore-submodules=none")
        return head, bool(changes)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
        return None, None


def read_record(path):
    def unique_fields(pairs):
        fields = dict(pairs)
        if len(fields) != len(pairs):
            raise ValueError("重复字段")
        return fields

    check_artifact(path)
    data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
    if not isinstance(data, dict) or type(data.get("schema")) is not int or data["schema"] != 1:
        raise ValueError("未知格式")
    if set(data) != {"schema", "version", "sha256", "commit", "dirty"}:
        raise ValueError("字段不完整或未知")
    if (path.stem != f"{NAME}-{data['version']}" or not isinstance(data["sha256"], str)
            or not re.fullmatch(r"[0-9a-f]{64}", data["sha256"])):
        raise ValueError("版本或哈希格式错误")
    head, dirty = data["commit"], data["dirty"]
    if head is not None or dirty is not None:
        if not isinstance(head, str) or not COMMIT.fullmatch(head) or not isinstance(dirty, bool):
            raise ValueError("提交号或工作区状态错误")
    return data


def report_record(output, sha256):
    """来源为构建时的本地观察，内容一致性另按运行文件判断。"""
    record = output.with_suffix(".json")
    try:
        data = read_record(record)
        if sha256 is None:
            print("来源记录：ZIP 不可用，无法核对")
        elif sha256 != data["sha256"]:
            print("来源记录与 ZIP 的 SHA-256 不匹配，不能证明构建提交")
        elif record.stat().st_mtime_ns < output.stat().st_mtime_ns:
            print("来源记录早于 ZIP，不能证明构建提交")
        else:
            print(f"来源记录：ZIP SHA-256 匹配 {sha256}")
            head, dirty = data["commit"], data["dirty"]
            if head is None:
                print("构建时 Git 状态未知，不能证明构建提交")
                return
            print(f"记录的构建时 HEAD {head}，工作区{'有改动，不能证明构建提交' if dirty else '干净'}")
            current, _ = git_source(head_only=True)
            if current is None:
                print("当前 Git 状态未知")
            elif head != current:
                print(f"构建时 HEAD 与当前 HEAD 不同，当前为 {current}")
            else:
                print("当前 HEAD 与记录相同")
    except FileNotFoundError:
        print(f"来源记录缺失，不能证明构建提交：{record}")
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"来源记录无效，不能证明构建提交：{exc}")


def report_antigravity():
    path = Path.home() / ".gemini/config/plugins" / NAME
    try:
        if path.is_symlink():
            raw = os.readlink(path)
            try:
                dest = path.resolve(strict=True)
            except (OSError, RuntimeError):
                print(f"Antigravity 链接失效：{path} → {raw}")
                return
            state = "指向当前插件" if dest == PLUGIN else "指向其他位置"
            print(f"Antigravity {state}：{path} → {dest}")
        elif path.exists():
            print(f"Antigravity 非符号链接：{path}")
        else:
            print(f"Antigravity 未安装：{path}")
    except OSError as exc:
        print(f"Antigravity 无法判定：{exc}")


def compare(left, right, label):
    if left is None or right is None:
        print(f"{label}：无法判定")
        return False
    if left == right:
        print(f"{label}：一致（{len(left)} 个文件）")
        return True
    print(f"{label}：不一致（以左侧为准）")
    for name in sorted(left.keys() | right.keys()):
        if name not in left:
            print(f"  多余 {name!r}")
        elif name not in right:
            print(f"  缺失 {name!r}")
        elif left[name] != right[name]:
            print(f"  内容不同 {name!r}")
    return False


def check(src, output, target):
    """只在临时目录构建。任一项不可读时，仍尝试比较另两项。"""
    expected = packed = installed = sha256 = None
    try:
        build(src)
        expected = directory_files(src)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"源码构建失败：{exc}")
    try:
        packed, sha256 = inspect_zip(output)
    except FileNotFoundError:
        print(f"ZIP 缺失：{output}")
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, zlib.error, EOFError) as exc:
        print(f"ZIP 损坏或无法读取：{exc}")
    try:
        installed = directory_files(target)
    except FileNotFoundError as exc:
        print(f"Codex 未安装：{target}" if exc.filename == str(target) else f"Codex 文件缺失：{exc}")
    except (OSError, ValueError) as exc:
        print(f"Codex 无法读取：{exc}")
    source_zip = compare(expected, packed, "源码 ↔ ZIP")
    source_install = compare(expected, installed, "源码 ↔ Codex")
    compare(packed, installed, "ZIP ↔ Codex")
    report_record(output, sha256)
    report_antigravity()
    if source_install and not source_zip:
        print("安装与当前源码一致，可运行 python3 scripts/build_skill.py 单独重打 ZIP。")
    return 0 if source_zip and source_install else 1


def publish(src, output, target=None):
    """安装就位前始终保留旧包。两处不共享原子提交，分别报告结果。"""
    expected = directory_files(src)
    check_artifact(output, writing=True)
    head, dirty = git_source()
    output.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        staged = Path(tmp) / output.name
        archive(src, staged)
        packed, sha256 = inspect_zip(staged)
        if packed != expected:
            raise ValueError("临时 ZIP 校验失败")
        if target is not None:
            target.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(dir=target.parent) as install_tmp:
                copy = Path(install_tmp) / NAME
                shutil.copytree(src, copy)
                if directory_files(copy) != expected:
                    raise ValueError("临时安装副本校验失败")
                if target.exists() or target.is_symlink():
                    raise FileExistsError(f"安装位置已存在 {target}")
                copy.rename(target)
                print(f"安装成功：{target}")
        try:
            os.replace(staged, output)
        except OSError as exc:
            if target is not None:
                raise OSError(f"ZIP 更新失败：{exc}。已保留新安装，可运行 "
                              "python3 scripts/build_skill.py 单独重打 ZIP。") from exc
            raise
        print(output)
        record = output.with_suffix(".json")
        try:
            check_artifact(record, writing=True)
            data = {"schema": 1, "version": output.stem.removeprefix(NAME + "-"),
                    "sha256": sha256, "commit": head, "dirty": dirty}
            staged_record = staged.with_suffix(".json")
            staged_record.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
            os.replace(staged_record, record)
        except (OSError, ValueError) as exc:
            raise OSError(f"来源记录更新失败：{exc}。已保留 ZIP 及已有安装，"
                          "可运行 python3 scripts/build_skill.py 重新打包。") from exc
        print(record)


def sync_skills(src, target):
    """原子更新仓库内发布的 skills/se-craft 目录，避免半写入或符号链接逃逸。"""
    expected = directory_files(src)
    if target.parent.is_symlink():
        raise ValueError(f"发布目录不能是符号链接 {target.parent}")
    if target.is_symlink():
        raise ValueError(f"目标路径不能是符号链接 {target}")
    if target.exists() and not target.is_dir():
        raise ValueError(f"目标路径不是目录 {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        copy = Path(tmp) / NAME
        shutil.copytree(src, copy)
        if directory_files(copy) != expected:
            raise ValueError("临时发布副本校验失败")
        backup = Path(tmp) / f"{NAME}.bak"
        moved = False
        if target.exists():
            target.rename(backup)
            moved = True
        try:
            copy.rename(target)
        except OSError:
            if moved and backup.exists() and not target.exists():
                backup.rename(target)
            raise
    print(target)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--install", action="store_true", help="同时安装到 Codex 全局目录，已有安装不覆盖")
    mode.add_argument("--check", action="store_true",
                      help="只读核对源码、ZIP 和 Codex 运行文件，另报构建来源和 Antigravity 链接")
    mode.add_argument("--sync-skills", action="store_true",
                      help="从插件源码同步生成仓库内 skills/se-craft 目录（供 npx skills add 与 Claude Code 使用）")
    args = parser.parse_args(argv)
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").expanduser()
    target = home / "skills" / NAME
    if args.install and (target.exists() or target.is_symlink()):
        parser.error(f"已存在 {target}，请核对并在技能目录外备份原版本后再安装")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / NAME
            version = plugin_version() if args.check else build(src)
            output = ROOT / "dist" / f"{NAME}-{version}.zip"
            if args.check:
                return check(src, output, target)
            if args.sync_skills:
                sync_skills(src, ROOT / "skills" / NAME)
                return 0
            publish(src, output, target if args.install else None)
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, zlib.error, EOFError) as exc:
        action = "无法判定源码一致性" if args.check else "构建或安装失败"
        print(f"{action}：{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
