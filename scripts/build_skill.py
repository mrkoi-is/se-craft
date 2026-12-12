#!/usr/bin/env python3
"""从插件生成独立的 se-craft 技能。只打包运行时文件，不依赖源码目录。"""
import argparse
import json
import os
import re
import shutil
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugin"
MODES = ("se-review", "se-design", "se-refactor")
NAME = "se-craft"


def build(dest):
    """将一个完整技能写入新的目录，返回插件版本号。"""
    version = json.loads((PLUGIN / "plugin.json").read_text(encoding="utf-8"))["version"]
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError(f"无效版本号 {version!r}")
    dest.mkdir()
    template = (ROOT / "codex/SKILL.md.in").read_text(encoding="utf-8")
    (dest / "SKILL.md").write_text(template.replace("@VERSION@", version), encoding="utf-8")
    refs = dest / "references"
    refs.mkdir()
    # 保留原插件三份正文作为唯一来源，避免嵌套技能与重复触发。
    for mode in MODES:
        source = PLUGIN / "skills" / mode / "SKILL.md"
        _, sep, body = source.read_text(encoding="utf-8").partition("\n---\n")
        if not sep or not body.strip():
            raise ValueError(f"缺少技能正文 {source}")
        body = body.replace("](../../references/", "](").replace("](scripts/", "](../scripts/")
        (refs / f"{mode}.md").write_text(body.lstrip(), encoding="utf-8")
    assets = {
        "agents/openai.yaml": ROOT / "codex/agents/openai.yaml",
        "scripts/hotspots.py": PLUGIN / "skills/se-review/scripts/hotspots.py",
    }
    for source in (PLUGIN / "references").rglob("*.md"):
        assets[source.relative_to(PLUGIN).as_posix()] = source
    for relative, source in assets.items():
        target = dest / relative
        if target.exists() or source.is_symlink() or not source.resolve().is_relative_to(ROOT):
            raise ValueError(f"资源冲突或越界 {source}")
        target.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(source, target)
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", action="store_true", help="同时安装到 Codex 全局目录，已有安装不覆盖")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / NAME
        version = build(src)
        output = ROOT / "dist" / f"{NAME}-{version}.zip"
        output.parent.mkdir(exist_ok=True)
        archive(src, output)
        print(output)
        if args.install:
            home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").expanduser()
            target = home / "skills" / NAME
            if target.exists() or target.is_symlink():
                parser.error(f"已存在 {target}，请核对并在技能目录外备份原版本后再安装")
            shutil.copytree(src, target)
            print(target)


if __name__ == "__main__":
    main()
