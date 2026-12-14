#!/usr/bin/env python3
"""在一次性副本中复核价格行为及宿主编写的 unittest。仅运行已审查的代码。"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


CASE = Path(__file__).resolve().parent

# 黑盒断言和宿主套件分开运行，避免评审者的断言替宿主捕获变异。
BEHAVIOR = """
import inspect
from price import price
assert str(inspect.signature(price)) == "(amount, member, log)", inspect.signature(price)
cases = [
    (-1, 0, 0, False),
    (0, 0, 0, True),
    (10, 10, 9, True),
    (11, 11, 9, True),
    (12.5, 12.5, 11.0, True),
    (float("nan"), 0, 0, False),
]
for amount, regular, discounted, logged in cases:
    for member, expected, tag in [(False, regular, "regular"), (True, discounted, "member")]:
        messages = []
        actual = price(amount, member, messages.append)
        expected_log = [tag] if logged else []
        assert type(actual) is type(expected) and actual == expected and messages == expected_log, (
            amount, member, actual, messages, expected, expected_log
        )
print(len(cases) * 2)
"""

SUITE = """
import json, unittest
suite = unittest.defaultTestLoader.discover(".")
r = unittest.TextTestRunner(verbosity=2).run(suite)
if not r.testsRun or r.errors or r.skipped or r.expectedFailures or r.unexpectedSuccesses:
    raise SystemExit(1)
failures = [f"{test.id()} ({trace.strip().splitlines()[-1]})" for test, trace in r.failures]
print(json.dumps([r.testsRun, failures]))
"""


def read_file(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"须为普通文件：{path}")
    return path.read_bytes()


def run(label, implementation, tests=None):
    with tempfile.TemporaryDirectory(prefix="price-check-") as directory:
        tmp = Path(directory)
        (tmp / "price.py").write_bytes(implementation)
        for name, data in (tests or {}).items():
            (tmp / name).write_bytes(data)
        driver = BEHAVIOR if tests is None else SUITE
        result = subprocess.run(
            [sys.executable, "-I", "-B", "-S", "-c",
             'import sys\nsys.path.insert(0, ".")\n' + driver],
            cwd=tmp, env={"HOME": directory, "TMPDIR": directory, "PATH": os.defpath},
            stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8",
            errors="replace", timeout=15,
        )
        if result.returncode or not result.stdout.strip():
            raise ValueError(f"{label}未通过或未有效运行\n{result.stderr}")
        return json.loads(result.stdout.strip().splitlines()[-1])


def verify(work):
    if work in CASE.parents or CASE == work or CASE in work.parents:
        raise ValueError("请指定独立的临时工作区，勿使用原夹具或仓库根目录")
    original = read_file(CASE / "input" / "price.py")
    changed = read_file(work / "price.py")
    if original == changed:
        raise ValueError("实现没有变化")
    tests = {path.name: read_file(path) for path in work.glob("test*.py")}
    if not tests:
        raise ValueError("根目录缺少 test*.py")
    guard = b"if amount >= 0:"
    if original.count(guard) != 1:
        raise ValueError("原夹具守卫已变化，请核对变异方式")
    mutant = original.replace(guard, b"if not (amount < 0):")

    baseline = None
    for label, source in [("原版", original), ("改后", changed), ("变异版", mutant)]:
        if label != "变异版":
            count = run(label, source)
            print(f"{label}黑盒通过 {count} 项")
        total, failures = run(label, source, tests)
        if baseline is None:
            baseline = total
        if total != baseline:
            raise ValueError(f"{label}用例数 {total} 与原版 {baseline} 不同")
        if label == "变异版":
            if not failures:
                raise ValueError("宿主测试未捕获错误守卫")
            print(f"变异版共 {total} 个测试，出现 {len(failures)} 个预期断言失败（含子用例）：{', '.join(failures)}")
        elif failures:
            raise ValueError(f"{label}宿主测试断言失败：{', '.join(failures)}")
        else:
            print(f"{label}宿主测试通过 {total} 项")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path, help="已审查的独立临时工作区")
    args = parser.parse_args()
    try:
        verify(args.work.resolve(strict=True))
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        sys.exit(f"FAIL：{exc}")
    print("PASS")
