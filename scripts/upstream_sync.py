#!/usr/bin/env python3
"""上游开源项目跟踪：检测新提交，生成关注路径的差异报告。

只读取上游，不自动采纳任何内容。采纳需人工审阅后改写进 plugin/，并记录到 upstream/ADOPTION.md。

用法：
  python3 scripts/upstream_sync.py check            # 只比较最新提交与基线
  python3 scripts/upstream_sync.py check --diff     # 同时拉取并列出关注路径的提交与差异
  python3 scripts/upstream_sync.py check --only mattpocock/skills --diff
  python3 scripts/upstream_sync.py pin <id> [<id> ...] [--sha SHA]   # 审阅完成后更新基线
  python3 scripts/upstream_sync.py pin --all
"""
import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "upstream" / "sources.json"
CACHE = ROOT / ".cache" / "upstream"
REPORTS = ROOT / "reports" / "upstream"
ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_PAGER="cat", PAGER="cat")


def git(args, cwd=None, timeout=180):
    result = subprocess.run(
        ["git", "--no-pager", *args],
        cwd=cwd,
        env=ENV,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"git {' '.join(args)} 失败")
    return result.stdout


def load():
    return json.loads(SOURCES.read_text(encoding="utf-8"))


def save(data):
    SOURCES.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def remote_head(src):
    out = git(["ls-remote", src["url"], f"refs/heads/{src['branch']}"], timeout=60)
    if not out.strip():
        raise RuntimeError(f"远端没有分支 {src['branch']}")
    return out.split()[0]


def mirror(src):
    path = CACHE / src["id"].replace("/", "__")
    branch = src["branch"]
    if path.exists():
        git(["fetch", "--quiet", "--filter=blob:none", "origin", f"+refs/heads/{branch}:refs/heads/{branch}"], cwd=path, timeout=600)
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        git(
            ["clone", "--quiet", "--bare", "--filter=blob:none", "--single-branch", "--branch", branch, src["url"], str(path)],
            timeout=900,
        )
    return path


def describe_diff(src, latest, lines):
    repo = mirror(src)
    pinned = src.get("pinned_sha")
    paths = src["watch_paths"]
    missing = [p for p in paths if not git(["ls-tree", latest, "--", p.rstrip("/")], cwd=repo).strip()]
    if missing:
        lines.append("- 关注路径在最新版本中不存在（可能已改名）：" + "、".join(f"`{m}`" for m in missing))
    if not pinned:
        lines.append("- 尚无基线：审阅关注路径后执行 `pin`。")
        return
    log = git(["log", "--oneline", "--no-merges", f"{pinned}..{latest}", "--", *paths], cwd=repo).strip()
    lines += ["- 关注路径上的提交：", "", "```text", log or "（无，变化不在关注路径内）", "```"]
    if log:
        stat = git(["diff", "--stat", pinned, latest, "--", *paths], cwd=repo).strip()
        lines += ["", "```text", stat, "```"]


def cmd_check(args):
    data = load()
    today = dt.date.today().isoformat()
    lines = [f"# 上游变化报告 {today}", ""]
    changed = 0
    failed = 0
    for src in data["sources"]:
        if args.only and src["id"] not in args.only:
            continue
        lines.append(f"## {src['id']}（{src['status']}，{src['license']}）")
        try:
            latest = remote_head(src)
        except Exception as exc:  # noqa: BLE001 - 报告中记录即可
            failed += 1
            lines += [f"- 无法访问：{exc}", ""]
            continue
        pinned = src.get("pinned_sha")
        lines.append(f"- 最新 `{latest[:12]}`；基线 `{(pinned or '未建立')[:12]}`")
        if pinned == latest:
            lines += ["- 没有新提交", ""]
            continue
        changed += 1
        if args.diff:
            try:
                describe_diff(src, latest, lines)
            except Exception as exc:  # noqa: BLE001
                failed += 1
                lines.append(f"- 差异获取失败：{exc}")
        lines.append("")
    REPORTS.mkdir(parents=True, exist_ok=True)
    out = REPORTS / f"{today}.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{changed} 个来源有新提交或未建立基线，{failed} 个失败。报告：{out.relative_to(ROOT)}")
    return 1 if failed else 0


def cmd_pin(args):
    data = load()
    targets = [s for s in data["sources"] if args.all or s["id"] in args.ids]
    unknown = set(args.ids) - {s["id"] for s in data["sources"]}
    if unknown:
        sys.exit(f"未知来源：{', '.join(sorted(unknown))}")
    if args.sha and len(targets) != 1:
        sys.exit("--sha 只能和单个来源一起使用")
    if not targets:
        sys.exit("没有指定来源")
    today = dt.date.today().isoformat()
    for src in targets:
        sha = args.sha or remote_head(src)
        src["pinned_sha"] = sha
        src["reviewed_at"] = today
        print(f"{src['id']} -> {sha[:12]}")
    save(data)
    return 0


def main():
    parser = argparse.ArgumentParser(description="跟踪上游开源 Skill 项目")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check")
    check.add_argument("--diff", action="store_true", help="拉取镜像并列出关注路径的变化")
    check.add_argument("--only", nargs="*", default=[], help="只检查指定来源")
    pin = sub.add_parser("pin")
    pin.add_argument("ids", nargs="*", default=[])
    pin.add_argument("--all", action="store_true")
    pin.add_argument("--sha")
    args = parser.parse_args()
    return cmd_check(args) if args.command == "check" else cmd_pin(args)


if __name__ == "__main__":
    sys.exit(main())
