# 变更记录

## 0.2.2 - 2026-12-14

- 区分已审范围和关注范围。摘要与差异分开存档，固定提交时核对报告、来源和范围。首审 9 个来源的 22 个入口，见[审阅与反例](reports/upstream/2026-12-14-review.md)。
- 热点仅用于当前工作树。修正业务字符串误判为生成头的问题，部分或全部漏读时返回失败并保留有效行。

## 0.2.1 - 2026-12-14

- 审查的预览、补查和复核统一禁用外部差异程序和文本转换器。新增暂存区、分叉 PR 和只读副作用探针。
- 自检和构建共用技能头部检查，拒绝越界输入和无效链接。评测须有执行指令和非空判据。
- 安装前检查目标，最后更新 ZIP。提供 `--check` 对照当前构建、ZIP 和 Codex 副本，支持独立补包。

## 0.2.0 - 2026-12-12

- 保留 Antigravity 的三个独立技能，新增 Codex 的 `$se-craft` 入口。由同一份正文构建可移植 ZIP，附界面元数据和热点脚本。
- 审查区分未提交工作、暂存区、PR 和片段，分开判断需求、风险和证据。修正异步错误传播、协程取消、单实现端口和外部副作用断言的误判。
- 设计交付提议并说明取舍。重构要求原实现和变更后运行同组行为测试，保留工作区内其他改动。
- 热点脚本支持中文与特殊路径，排除生成目录、链接和疑似二进制文件。`--path` 改为字面路径，`--top` 要求正整数。
- 上游跟踪分离局部报告，比较净差异，固定已核实的提交。见[审阅记录](upstream/ADOPTION.md)与[评测结果](evals/RESULTS.md)。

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
