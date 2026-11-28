# 变更记录

## 0.1.2 - 2026-11-28

- `hotspots.py`：新增中文生成头标记识别、复数 `/tests/` 与 Python/Java 测试文件过滤（`test_*.py`、`*_test.py`、`*Test.java`）、默认排除 `.widget_preview/`，以及 `--exclude-path` 子路径排除参数。

## 0.1.1 - 2026-11-28

- `hotspots.py`：新增过滤 `.g.kt`、`GeneratedPluginRegistrant`、文件头含生成标记的投影文件，以及可选 `--exclude-tests` 参数。
- 完成 `flutter-async-gap` 首次独立冷启动盲测（5/5 命中，0 误报，PASS）。

## 0.1.0 - 2026-11-27

- 新建插件：`se-design`、`se-review`（含 `hotspots.py`）、`se-refactor`。
- 共享 reference：裁决顺序与严重级、模块深度与坏味道、测试价值、设计权衡与 ADR。
- 语言胶囊：Flutter / Dart、Android / Kotlin。
- 上游跟踪：`upstream/sources.json`（13 个来源）、`scripts/upstream_sync.py`、采纳记录。
- 自检脚本 `scripts/validate.py`；首个评测用例 `flutter-async-gap`。
