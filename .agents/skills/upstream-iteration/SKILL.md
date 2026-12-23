---
name: upstream-iteration
description: 维护 se-craft 仓库本身：检查上游开源 Skill 项目的新变化，评估是否采纳，改写进插件，补评测并记录版本。Use when working in the se-craft repository and the user asks to sync upstream, review new upstream changes, add a new reference source, or release a new plugin version.
metadata:
  internal: true
---

# upstream-iteration：跟踪上游并迭代插件

## 原则

- 上游只是参考，**不自动采纳**。每次采纳都要能说清：解决了本插件的什么问题。
- 只从 MIT / BSD / Apache 等宽松许可证的项目采纳；默认用自己的话改写，不整段复制。
- 与 `plugin/references/precedence-and-severity.md` 的裁决顺序冲突的内容不采纳，并在 ADOPTION.md 记录拒绝原因。

## 流程

1. **查变化**：`python3 scripts/upstream_sync.py check --diff`，阅读 `reports/upstream/<日期>.md`。报告中“关注路径不存在”的来源，先修正 `upstream/sources.json` 的 `watch_paths`。
2. **读正文**：对关注路径上有提交的来源，读取差异和最新正文（镜像在 `.cache/upstream/`，将来源 id 的 `/` 换成 `__`，可用 `git --no-pager -C <镜像> show <sha>:<path>`）。未读正文不得下结论。
3. **逐条判断**：采纳 / 暂缓 / 拒绝。采纳的条目确定写入位置（某个 SKILL.md、reference 或语言胶囊）。
4. **改写并补用例**：修改 `plugin/`；在 `evals/cases/` 补能体现改动的用例，或更新“禁止误报”。
5. **记录**：更新 `upstream/ADOPTION.md`（版本、来源、SHA、采纳与拒绝）；`CHANGELOG.md`；按语义化版本修改 `plugin/plugin.json` 的 `version`。
6. **固定基线**：`python3 scripts/upstream_sync.py pin <id> --sha <已审阅的完整提交号>`，只固定已审阅的版本。省略 `--sha` 会使用最近一次成功的 `check --diff` 快照。
7. **自检**：运行 `python3 scripts/validate.py` 和 `python3 -m unittest discover -s scripts`，按 `evals/README.md` 用独立会话执行受影响的用例并记录到 `evals/RESULTS.md`。独立包使用 `python3 scripts/build_skill.py` 从插件生成，勿手改安装副本。
8. **提交**：一次迭代一个提交，提交说明写明版本号与采纳来源。推送需用户明确授权。

## 新增参考来源

1. 用 `npx --yes skills find <关键词> < /dev/null` 或 GitHub 搜索找到候选。
2. 确认许可证、默认分支和关注路径；先读正文再登记。
3. 在 `upstream/sources.json` 中以 `watching` 状态登记，写明 notes。
