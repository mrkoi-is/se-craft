#!/usr/bin/env python3
"""从插件生成独立的 se-craft 技能。只打包运行时文件，不依赖源码目录。"""
import argparse
import hashlib
import json
import os
import re
import shutil
import stat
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


def zip_files(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError(f"ZIP 不是常规文件 {path}")
    files = {}
    with zipfile.ZipFile(path) as package:
        for info in package.infolist():
            name = info.filename
            relative = name.removeprefix(NAME + "/")
            if (relative == name or "\\" in relative or relative in files
                    or any(part in ("", ".", "..") for part in relative.split("/"))
                    or stat.S_IFMT(info.external_attr >> 16) not in (0, stat.S_IFREG)):
                raise ValueError(f"ZIP 文件路径重复或类型异常 {name!r}")
            with package.open(info) as stream:
                files[relative] = digest(stream)
    return files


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
    expected = packed = installed = None
    try:
        build(src)
        expected = directory_files(src)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"源码构建失败：{exc}")
    try:
        packed = zip_files(output)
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
    if source_install and not source_zip:
        print("安装与当前源码一致，可运行 python3 scripts/build_skill.py 单独重打 ZIP。")
    return 0 if source_zip and source_install else 1


def publish(src, output, target=None):
    """安装就位前始终保留旧包。两处不共享原子提交，分别报告结果。"""
    expected = directory_files(src)
    if output.parent.is_symlink():
        raise ValueError(f"输出目录不能是符号链接 {output.parent}")
    output.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        staged = Path(tmp) / output.name
        archive(src, staged)
        if zip_files(staged) != expected:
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


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--install", action="store_true", help="同时安装到 Codex 全局目录，已有安装不覆盖")
    mode.add_argument("--check", action="store_true", help="只读核对源码、ZIP 和 Codex 安装文件")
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
            publish(src, output, target if args.install else None)
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile, zlib.error, EOFError) as exc:
        action = "无法判定源码一致性" if args.check else "构建或安装失败"
        print(f"{action}：{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
