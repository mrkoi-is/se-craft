#!/usr/bin/env python3
"""仓库自检：插件清单、Skill 结构、相对链接、上游清单与评测用例。无交互，失败返回 1。"""
import json
import re
import sys
import tempfile
from pathlib import Path

if __package__:
    from . import build_skill
    from .skill_header import parse_frontmatter
else:
    import build_skill
    from skill_header import parse_frontmatter

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugin"
ALLOWED_PLUGIN_FIELDS = {
    "name", "description", "logo", "suggestedPrompts", "displayName",
    "version", "author", "homepage", "repository", "disabled",
}
PERMISSIVE = {"MIT", "BSD-2-Clause", "BSD-3-Clause", "Apache-2.0", "ISC", "CC0-1.0", "Unlicense"}
STATUSES = {"watching", "adopted", "rejected"}
MAX_SKILL_LINES = 150
SKIP_DIRS = {".git", ".cache", "reports", "dist"}
errors = []


def err(message):
    errors.append(message)


def rel(path):
    return path.relative_to(ROOT) if path.is_relative_to(ROOT) else path


def check_plugin():
    meta = json.loads(build_skill.checked_source(PLUGIN / "plugin.json").read_text(encoding="utf-8"))
    if not isinstance(meta, dict):
        raise ValueError("plugin.json 需要一个对象")
    extra = set(meta) - ALLOWED_PLUGIN_FIELDS
    if extra:
        err(f"plugin.json 含加载器会静默丢弃的字段：{sorted(extra)}")
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", meta.get("name", "")):
        err("plugin.json 的 name 必须是 kebab-case")
    if len(meta.get("suggestedPrompts", [])) > 3:
        err("suggestedPrompts 最多 3 条")
    if (PLUGIN / "rules").exists():
        err("禁止 plugin/rules：插件规则在启用期间全局常驻（见 AGENTS.md）")


def check_skills(base):
    skills = sorted(p for p in base.iterdir() if p.is_dir()) if base.is_dir() else []
    if not skills:
        err(f"{rel(base)} 没有技能")
    for skill_dir in skills:
        skill = skill_dir / "SKILL.md"
        if not skill.exists():
            err(f"{rel(skill_dir)} 缺少 SKILL.md")
            continue
        try:
            if skill.is_relative_to(ROOT):
                build_skill.checked_source(skill)
            text = skill.read_text(encoding="utf-8")
            fields = parse_frontmatter(text)
        except (OSError, ValueError, RuntimeError) as exc:
            err(f"{rel(skill)}：{exc}")
            continue
        if fields.get("name") != skill_dir.name:
            err(f"{rel(skill)} 的 name 与目录名不一致")
        lines = len(text.splitlines())
        if lines > MAX_SKILL_LINES:
            err(f"{rel(skill)} 共 {lines} 行，超过 {MAX_SKILL_LINES} 行；把细节移到 references")


def check_links():
    pattern = re.compile(r"\]\(([^)\s]+)\)")
    for md in ROOT.rglob("*.md"):
        if SKIP_DIRS.intersection(md.relative_to(ROOT).parts) or md.is_symlink():
            continue
        in_code = False
        for number, line in enumerate(md.read_text(encoding="utf-8").splitlines(), 1):
            if line.lstrip().startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            for target in pattern.findall(line):
                if re.match(r"^[a-z][a-z0-9+.-]*:", target) or target.startswith("#"):
                    continue
                path = target.split("#", 1)[0]
                if path and not (md.parent / path).exists():
                    err(f"{rel(md)}:{number} 链接不存在：{target}")


def check_sources():
    data = json.loads((ROOT / "upstream" / "sources.json").read_text(encoding="utf-8"))
    seen = set()
    if not data.get("sources"):
        err("缺少上游来源")
    for src in data.get("sources", []):
        sid = src.get("id", "<无 id>")
        for field in ("id", "url", "branch", "license", "status", "watch_paths"):
            if field not in src:
                err(f"sources.json {sid} 缺少字段 {field}")
        if sid in seen:
            err(f"sources.json 重复的 id：{sid}")
        seen.add(sid)
        pinned = src.get("pinned_sha")
        if pinned is not None and not re.fullmatch(r"[0-9a-f]{40}([0-9a-f]{24})?", str(pinned)):
            err(f"{sid} 的基线需使用完整提交号")
        if bool(pinned) != bool(src.get("reviewed_at")):
            err(f"{sid} 的基线和审阅日期需同时存在或同时为空")
        if src.get("status") not in STATUSES:
            err(f"sources.json {sid} 的 status 非法：{src.get('status')}")
        if src.get("status") == "adopted" and src.get("license") not in PERMISSIVE:
            err(f"sources.json {sid} 许可证 {src.get('license')} 不在允许采纳的列表中")
        if not isinstance(src.get("branch"), str) or not src["branch"].strip():
            err(f"sources.json {sid} 的 branch 不能为空")
        branch = src.get("reviewed_branch")
        if (pinned and (not isinstance(branch, str) or not branch.strip())) or (not pinned and branch is not None):
            err(f"{sid} 的 reviewed_branch 必须与基线同时记录")
        for key in ("watch_paths", "reviewed_paths"):
            paths = src.get(key)
            if key == "reviewed_paths" and not pinned:
                if paths != []:
                    err(f"{sid} 未建立基线，reviewed_paths 应为空列表")
                continue
            if (not isinstance(paths, list) or not paths
                    or any(not isinstance(p, str) or not p.strip() or "\x00" in p
                           or any(part in ("", ".", "..") for part in p.split("/")) for p in paths)
                    or len(set(paths)) != len(paths)):
                err(f"sources.json {sid} 的 {key} 必须为不重复的仓库相对路径列表")
    adoption = (ROOT / "upstream" / "ADOPTION.md").read_text(encoding="utf-8")
    for src in data.get("sources", []):
        if src.get("status") == "adopted" and src["id"] not in adoption:
            err(f"{src['id']} 标为 adopted，但 ADOPTION.md 没有记录")


def check_evals():
    cases = ROOT / "evals" / "cases"
    folders = sorted(p for p in cases.iterdir() if p.is_dir()) if cases.is_dir() else []
    if not folders:
        err("缺少评测用例")
    for case in folders:
        spec = case / "case.md"
        if not spec.exists():
            err(f"{rel(case)} 缺少 case.md")
            continue
        text = spec.read_text(encoding="utf-8")
        for section in ("执行指令", "必须发现", "禁止误报"):
            body = re.search(rf"^## +{section}[ \t]*\n(.*?)(?=^#{{1,2}} |\Z)", text, re.M | re.S)
            if not body or not body[1].strip():
                err(f"{rel(spec)} 缺少“{section}”小节或正文为空")


def check_codex():
    try:
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / build_skill.NAME
            version = build_skill.build(dest)
            check_skills(dest.parent)
            if f'version: "{version}"' not in (dest / "SKILL.md").read_text(encoding="utf-8"):
                err("技能版本与插件不符")
            if "$se-craft" not in (dest / "agents/openai.yaml").read_text(encoding="utf-8"):
                err("Codex 示例缺少技能名")
            published = ROOT / "skills" / build_skill.NAME
            if not published.is_dir() or published.is_symlink():
                err("skills/se-craft 缺失或类型异常，请运行 python3 scripts/build_skill.py --sync-skills")
            else:
                check_skills(ROOT / "skills")
                if build_skill.directory_files(published) != build_skill.directory_files(dest):
                    err("skills/se-craft 与源码不一致，请运行 python3 scripts/build_skill.py --sync-skills")
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        err(f"独立技能打包失败 {exc}")


def main():
    try:
        check_plugin()
    except (ValueError, OSError, RuntimeError) as exc:
        err(f"plugin.json：{exc}")
    check_codex()
    check_skills(PLUGIN / "skills")
    check_skills(ROOT / ".agents" / "skills")
    check_links()
    check_sources()
    check_evals()
    if errors:
        print("FAIL")
        for message in errors:
            print(f"- {message}")
        return 1
    print("PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
