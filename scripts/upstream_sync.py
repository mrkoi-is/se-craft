#!/usr/bin/env python3
"""上游跟踪。check 只查分支，check --diff 保存逐来源检查快照与分层报告。
首次审阅、范围变动或分支历史改写后用 pin <来源> --sha <报告中的完整提交号>。
只读取上游。采纳需审阅正文并在 upstream/ADOPTION.md 单独记录。
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "upstream" / "sources.json"
CACHE = ROOT / ".cache" / "upstream"
REPORTS = ROOT / "reports" / "upstream"
ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_PAGER="cat", PAGER="cat")
CHECKED = "refs/se-craft/checked"


def git(args, cwd=None, timeout=180, local=False):
    result = subprocess.run(
        ["git", "--no-pager", "--literal-pathspecs", *args],
        cwd=cwd,
        env=dict(ENV, GIT_NO_LAZY_FETCH="1") if local else ENV,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=timeout,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.decode(errors="replace").strip() or f"git {' '.join(args)} 失败")
    return result.stdout.decode(errors="backslashreplace")


def load():
    return json.loads(SOURCES.read_text(encoding="utf-8"))


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        staging = Path(tmp.name)
    try:
        staging.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if path.exists():
            staging.chmod(path.stat().st_mode & 0o777)
        staging.replace(path)
    finally:
        staging.unlink(missing_ok=True)


def remote_head(src):
    out = git(["ls-remote", src["url"], f"refs/heads/{src['branch']}"], timeout=60)
    if not out.strip():
        raise RuntimeError(f"远端没有分支 {src['branch']}")
    return out.split()[0]


def mirror_path(src):
    path = CACHE / src["id"].replace("/", "__")
    if path.exists() and git(["config", "--get", "remote.origin.url"], cwd=path).strip() != src["url"]:
        raise RuntimeError(f"{src['id']} 的镜像地址与 sources.json 不符")
    return path


def mirror(src):
    path = mirror_path(src)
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


def scope(src):
    # 顺序变化不影响审阅范围。传给 Git 的路径按字面匹配。
    paths = sorted({p.rstrip("/") for p in src["watch_paths"]})
    if not paths or any(part in ("", ".", "..") for p in paths for part in p.split("/")):
        raise ValueError("关注路径需为非空的仓库内相对路径")
    return dict(id=src["id"], url=src["url"], branch=src["branch"], paths=paths)


def reviewed(src):
    return (bool(src.get("pinned_sha"))
            and src.get("reviewed_branch") == src["branch"]
            and sorted(src.get("reviewed_paths") or []) == scope(src)["paths"])


def names(paths):
    return "、".join(f"`{repr(p)[1:-1]}`" for p in paths)


def history_counts(repo, base, latest, *, local=False):
    """返回仅旧基线可达、仅当前分支可达的提交数。"""
    counts = git(["rev-list", "--left-right", "--count", f"{base}...{latest}"], cwd=repo, local=local)
    old, new = counts.split()
    return int(old), int(new)


def describe_diff(src, repo, latest, lines):
    """返回异常路径。即使有改名或删除，也要显示对应的净变化。"""
    paths = scope(src)["paths"]
    missing = [p for p in paths if not git(["ls-tree", "-z", latest, "--", p], cwd=repo)]
    if missing:
        lines.append("- 关注路径不存在，需核实删除、改名或配置错误：" + names(missing))
    pinned = src.get("pinned_sha")
    previous = src.get("reviewed_paths")
    if not pinned:
        lines.append("- 尚无已审基线，全部关注路径待首审。")
        return missing
    if not src.get("reviewed_branch") or previous is None:
        lines.append("- 旧基线缺少分支或范围证据，需核实全部关注路径。")
    elif src["reviewed_branch"] != src["branch"]:
        lines.append(f"- 分支变更（原为 `{src['reviewed_branch']}`），全部关注路径待首审。")
        return missing
    else:
        added, removed = set(paths) - set(previous), set(previous) - set(paths)
        if added:
            lines.append("- 新增待首审：" + names(sorted(added)))
        if removed:
            lines.append("- 移出关注范围，需确认：" + names(sorted(removed)))
    if pinned == latest:
        return missing

    revisions = f"{pinned}..{latest}"
    old, new = history_counts(repo, pinned, latest)
    if old:
        change = "分支历史分叉" if new else "分支回退"
        lines.append(f"- {change}，仅旧基线可达 {old} 个提交，仅当前分支可达 {new} 个提交。"
                     "请复核两端内容后逐个来源指定 `--sha`。")
    else:
        lines.append(f"- 相对基线，分支新增 {new} 个提交。以下按两端内容比较。")
    log = git(["log", "--oneline", "--simplify-merges", revisions, "--", *paths], cwd=repo).strip()
    if log:
        lines += ["- 关注路径上的提交：", "", "```text", log, "```"]

    # 关闭改名检测以同时保留跨范围移动的两端，并避免在部分克隆中下载无关正文。
    diff = ["diff", "--no-ext-diff", "--no-textconv", "--no-renames"]
    stat = git([*diff, "--stat", pinned, latest, "--", *paths], cwd=repo).strip()
    if stat:
        lines += ["- 当前关注路径的净变化：", "", "```text", stat, "```"]
    elif not missing and reviewed(src):
        lines.append("- 关注路径净变化为零。")

    files = git([*diff, "--name-only", "-z", pinned, latest], cwd=repo).split("\0")
    outside = [f for f in files if f and not any(f == p or f.startswith(p + "/") for p in paths)]
    outside.sort(key=lambda p: (Path(p).name not in ("SKILL.md", "README.md"), p.startswith("."), p))
    lines.append(f"- 范围外净变化 {len(outside)} 个路径（仅作提示，移动按删除和新增分别统计）。")
    if outside:
        lines.append("- 范围外样例（最多 8 项）：" + names(outside[:8]))
    return missing


def validate_ids(data, ids):
    unknown = set(ids) - {s["id"] for s in data["sources"]}
    if unknown:
        sys.exit(f"未知来源：{', '.join(sorted(unknown))}")


def snapshot_path(src):
    return CACHE / "checks" / (src["id"].replace("/", "__") + ".json")


def cmd_check(args):
    data = load()
    validate_ids(data, args.only)
    targets = [s for s in data["sources"] if not args.only or s["id"] in args.only]
    when = dt.datetime.now().astimezone()
    mode = "diff" if args.diff else "summary"
    run = when.strftime("%Y-%m-%d-%H%M%S") + "-" + uuid.uuid4().hex[:8]
    out = REPORTS / (f"{run}-{mode}" + ("-partial.md" if args.only else ".md"))
    lines = [f"# 上游变化报告 {when.isoformat(timespec='seconds')}", "",
             f"- 检查方式：{mode}。{'指定来源' if args.only else '全部来源'}，共 {len(targets)} 个。", ""]
    snapshots = []
    failed = 0
    changed = 0
    # 旧检查不能在最新拉取失败或报告未保存时替代新证据。
    if args.diff:
        for src in targets:
            snapshot_path(src).unlink(missing_ok=True)
    for src in targets:
        lines.append(f"## {src['id']}（{src['status']}，{src['license']}）")
        check = scope(src)
        lines.append(f"- 分支 `{src['branch']}`。关注范围：" + names(check["paths"]))
        pinned = src.get("pinned_sha")
        check.update(base=pinned, sha=None, error=None)
        try:
            if args.diff:
                repo = mirror(src)
                latest = git(["rev-parse", "--verify", f"refs/heads/{src['branch']}"], cwd=repo).strip()
            else:
                latest = remote_head(src)
            check["sha"] = latest
            lines.append(f"- 最新 `{latest}`，基线 `{pinned or '未建立'}`。")
            if pinned == latest:
                lines.append("- 分支提交号与基线相同。")
            else:
                changed += 1
            if args.diff:
                missing = describe_diff(src, repo, latest, lines)
                if missing:
                    check["error"] = "路径异常：" + names(missing)
            else:
                lines.append("- 仅查询分支，未比较路径。")
        except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
            check["error"] = str(exc)
            lines.append(f"- 检查失败：{exc}")
        if check["error"]:
            failed += 1
        if args.diff:
            snapshots.append((src, check))
        lines.append("")

    REPORTS.mkdir(parents=True, exist_ok=True)
    report = ("\n".join(lines).rstrip() + "\n").encode("utf-8")
    with out.open("xb") as handle:
        handle.write(report)
    digest = hashlib.sha256(report).hexdigest()
    for src, check in snapshots:
        if not check["error"]:
            git(["update-ref", CHECKED, check["sha"]], cwd=mirror_path(src))
        save_json(snapshot_path(src), dict(check, report=out.name, report_sha256=digest))
    pending = sum(not reviewed(src) for src in targets)
    print(f"{changed} 个来源与基线提交不同或无基线，{pending} 个来源待核实审阅范围，"
          f"{failed} 个失败。报告：{out.relative_to(ROOT)}")
    return 1 if failed else 0


def pin_target(src, sha):
    repo = mirror_path(src)
    check = json.loads(snapshot_path(src).read_text(encoding="utf-8"))
    if not isinstance(check, dict) or check["error"] is not None or any(check.get(k) != v for k, v in scope(src).items()):
        raise RuntimeError("检查有异常或来源、分支、关注范围已变")
    if check["base"] != src.get("pinned_sha") and check["sha"] != src.get("pinned_sha"):
        raise RuntimeError("检查时的基线与当前不符")
    report = REPORTS / check["report"]
    if report.parent != REPORTS or report.is_symlink() or not report.is_file():
        raise RuntimeError("检查报告丢失或路径异常")
    if hashlib.sha256(report.read_bytes()).hexdigest() != check["report_sha256"]:
        raise RuntimeError("报告内容已变化")
    implicit = sha is None
    if implicit:
        if not reviewed(src):
            raise RuntimeError("首次审阅或范围变更需逐个来源指定 --sha")
        sha = check["sha"]
    if not re.fullmatch(r"[0-9a-fA-F]{40}([0-9a-fA-F]{24})?", sha):
        raise RuntimeError("--sha 需指定完整提交号")
    sha = sha.lower()
    if sha != check["sha"] or sha != git(["rev-parse", "--verify", CHECKED], cwd=repo, local=True).strip():
        raise RuntimeError("提交与最近一次成功报告不符")
    if git(["cat-file", "-t", sha], cwd=repo, local=True).strip() != "commit":
        raise RuntimeError("--sha 必须指向提交")
    git(["merge-base", "--is-ancestor", sha, f"refs/heads/{src['branch']}"], cwd=repo, local=True)
    # 根据实际提交复核祖先关系，兼容原有检查快照。
    if implicit and src["pinned_sha"] != sha:
        old, _ = history_counts(repo, src["pinned_sha"], sha, local=True)
        if old:
            raise RuntimeError("分支已回退或历史分叉，需逐个来源指定 --sha")
    return sha


def cmd_pin(args):
    data = load()
    validate_ids(data, args.ids)
    if args.all and (args.ids or args.sha is not None):
        sys.exit("--all 不能与来源或 --sha 同用")
    targets = [s for s in data["sources"] if args.all or s["id"] in args.ids]
    if args.sha is not None and len(targets) != 1:
        sys.exit("--sha 只能和单个来源一起使用")
    if not targets:
        sys.exit("没有指定来源")
    today = dt.date.today().isoformat()
    for src in targets:
        try:
            src["pinned_sha"] = pin_target(src, args.sha)
        except (OSError, ValueError, TypeError, KeyError, RuntimeError, subprocess.TimeoutExpired) as exc:
            sys.exit(f"{src['id']} 无法固定基线：{exc}。请核对提交并先执行 check --diff。")
        src.update(reviewed_at=today, reviewed_branch=src["branch"], reviewed_paths=scope(src)["paths"])
    save_json(SOURCES, data)
    for src in targets:
        print(f"{src['id']} -> {src['pinned_sha']}")
    return 0


def main():
    parser = argparse.ArgumentParser(description="跟踪上游开源 Skill 项目")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check")
    check.add_argument("--diff", action="store_true", help="拉取镜像并列出关注路径及范围外摘要")
    check.add_argument("--only", nargs="+", default=[], help="只检查指定来源，每次运行单独存档")
    pin = sub.add_parser("pin")
    pin.add_argument("ids", nargs="*", default=[])
    pin.add_argument("--all", action="store_true", help="批量确认已审、范围不变且历史未改写的来源，任一异常则全部取消")
    pin.add_argument("--sha", help="最近一次 check --diff 报告中已读的完整提交号，首审、范围变更或历史改写时必填")
    args = parser.parse_args()
    try:
        return cmd_check(args) if args.command == "check" else cmd_pin(args)
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as exc:
        sys.exit(f"上游跟踪失败：{exc}")


if __name__ == "__main__":
    sys.exit(main())
