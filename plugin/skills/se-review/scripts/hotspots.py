#!/usr/bin/env python3
"""变更热点：近 N 天提交次数 × ln(当前行数 + 1)。只读，无交互。

只说明“常改且大”，不等于有缺陷；需要结合审查证据判断。
"""
import argparse
import math
import os
import subprocess
import sys
from collections import Counter

GENERATED_SUFFIXES = (".g.dart", ".freezed.dart", ".mocks.dart", ".pb.dart", ".gr.dart")


def git(args, cwd):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_PAGER="cat", PAGER="cat")
    result = subprocess.run(
        ["git", "--no-pager", *args],
        cwd=cwd,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        sys.exit(f"git 失败：{result.stderr.strip()}")
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description="列出变更热点文件")
    parser.add_argument("--repo", default=".", help="仓库根目录")
    parser.add_argument("--since", default="180.days", help="git log --since 参数")
    parser.add_argument("--top", type=int, default=20)
    parser.add_argument("--ext", default="", help="逗号分隔的后缀，如 .dart,.kt")
    parser.add_argument("--path", default="", help="限定子目录（相对仓库根）")
    args = parser.parse_args()

    exts = tuple(e.strip() for e in args.ext.split(",") if e.strip())
    log_args = ["log", f"--since={args.since}", "--name-only", "--pretty=format:", "--no-merges"]
    if args.path:
        log_args += ["--", args.path]
    churn = Counter(line.strip() for line in git(log_args, args.repo).splitlines() if line.strip())

    rows = []
    for path, commits in churn.items():
        if exts and not path.endswith(exts):
            continue
        if path.endswith(GENERATED_SUFFIXES) or "/generated/" in path:
            continue
        full = os.path.join(args.repo, path)
        if not os.path.isfile(full):
            continue
        try:
            with open(full, encoding="utf-8", errors="ignore") as handle:
                loc = sum(1 for _ in handle)
        except OSError:
            continue
        rows.append((commits * math.log(loc + 1), commits, loc, path))

    rows.sort(reverse=True)
    print(f"# 变更热点（since={args.since}，score = commits × ln(LOC+1)）\n")
    print("| score | commits | LOC | path |")
    print("| ---: | ---: | ---: | --- |")
    for score, commits, loc, path in rows[: args.top]:
        print(f"| {score:.1f} | {commits} | {loc} | {path} |")
    print("\n> 近似指标：只说明“常改且大”，不等于有缺陷。")


if __name__ == "__main__":
    main()
