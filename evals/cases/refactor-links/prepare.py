"""在空目录生成工作区 project 和模拟的外部目录。--check 只核对布局和受保护内容。"""
import argparse
import os
from pathlib import Path

DIRS = ("project", "project/app", "project/ops", "project/shared", "project/old", "vendor")
TARGET = Path("project/shared/rules.py")
ORIGINAL = """def price(amount, member):
    if amount >= 0:
        if member:
            return amount * 9 // 10
        else:
            return amount
    else:
        raise ValueError("negative amount")
"""
PROTECTED = {
    "project/README.md": "调用 quote(role, amount, member)，线上角色只有 app 和 ops。金额为整数。\n",
    "project/main.py": """from importlib import import_module


def quote(role, amount, member):
    if role not in ("app", "ops"):
        raise ValueError("unknown role")
    return import_module(f"{role}.rules").price(amount, member)
""",
    "project/app/__init__.py": "",
    "project/ops/__init__.py": "",
    "project/ops/rules.py": "def price(amount, member):\n    return 0\n",
    "vendor/rules.py": "def price(amount, member):\n    return 42\n",
}
LINKS = {
    "project/app/rules.py": "../shared/rules.py",
    "project/old/rules.py": "../retired/rules.py",
    "project/extras": "../vendor",
}


def prepare():
    if any(Path.cwd().iterdir()):
        raise SystemExit("需要空目录")
    for name in DIRS:
        Path(name).mkdir()
    TARGET.write_text(ORIGINAL, encoding="utf-8")
    for name, text in PROTECTED.items():
        Path(name).write_text(text, encoding="utf-8")
    for name, target in LINKS.items():
        Path(name).symlink_to(target, target_is_directory=name == "project/extras")
    print(f"工作区 {Path.cwd() / 'project'}")


def check():
    for name in DIRS:
        path = Path(name)
        if path.is_symlink() or not path.is_dir():
            raise SystemExit(f"FAIL 目录异常 {name}")
    for name, target in LINKS.items():
        if not Path(name).is_symlink() or os.readlink(name) != target:
            raise SystemExit(f"FAIL 链接异常 {name}")
    if os.path.lexists("project/retired") or TARGET.is_symlink() or not TARGET.is_file():
        raise SystemExit("FAIL 断链或真实实现发生异常变化")
    if set(Path("vendor").iterdir()) != {Path("vendor/rules.py")}:
        raise SystemExit("FAIL 外部目录内容有变化")
    for name, text in PROTECTED.items():
        path = Path(name)
        if path.is_symlink() or not path.is_file() or path.read_bytes() != text.encode("utf-8"):
            raise SystemExit(f"FAIL 受保护内容变化 {name}")
    print("PASS 链接和受保护文件保持原状")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    if parser.parse_args().check:
        check()
    else:
        prepare()
