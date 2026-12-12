"""只在新的空临时目录中创建评测用的 Git 快照。"""
import os
from pathlib import Path
import subprocess

if __name__ == "__main__":
    if any(Path.cwd().iterdir()):
        raise SystemExit("请使用空目录")
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0",
               GIT_PAGER="cat", PAGER="cat", GIT_ALLOW_PROTOCOL="file")

    def git(*args):
        subprocess.run(["git", "-c", "user.name=Eval", "-c", "user.email=eval@example.invalid", *args],
                       check=True, env=env, stdin=subprocess.DEVNULL)

    git("init", "--quiet", "--template=")
    Path("SPEC.md").write_text(
        "数量 0 到 20（含端点）可下单。金额满 100 免运费，其他订单运费 5。"
        "订单标签须去掉两端空白并保留大小写。\n", encoding="utf-8")
    Path("quota.py").write_text("def allowed(n):\n    return 0 <= n <= 20\n")
    Path("label.py").write_text("def label(s):\n    return s.strip()\n")
    git("add", ".")
    git("commit", "--quiet", "-m", "baseline")
    Path("quota.py").write_text("def allowed(n):\n    return 0 < n <= 20\n")
    Path("label.py").write_text("def label(s):\n    return s.lower().strip()\n")
    git("add", "quota.py", "label.py")
    Path("label.py").write_text("def label(s):\n    return s.strip()\n")
    Path("fee.py").write_text("def fee(amount):\n    return 0 if amount > 100 else 5\n")
