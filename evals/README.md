# 评测用例

行为用例由独立会话执行，再由评审者按预先写好的判据核对。工具回归测试单独运行 `python3 -m unittest discover -s scripts`。

## 执行方式

1. 用 `python3 scripts/build_skill.py` 生成 ZIP 并解压到临时目录。每个用例用单独的临时工作区，仅复制 `input/` 下的文件，或按用例指示准备快照。不要在原夹具上执行重构。
2. 用**独立新会话**指定解压后的 `se-craft/SKILL.md`，发送 `case.md` 中的执行指令。路径改为实际夹具位置，只提供原始输入，隐藏判据。若评测原生插件则记录宿主。
3. 对照“必须发现”和“禁止误报”逐条判定，把结果追加到 [RESULTS.md](RESULTS.md)：日期、插件版本、模型、命中数、误报数、备注。

改规则前先用旧包跑同一组正例、反例和无缺陷对照，固定任务、材料和判据。改后另开会话，单独检查文件、链接、索引、外部程序标记和命令顺序。保留初次失败及复测证据。已有覆盖时优先留用例。若新规则没有可复核的收益或增加误报，撤回该规则。单次通过仅说明该次会话的表现。依据见 [obra 的技能行为测试](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/skills/writing-skills/references/testing-skills-with-subagents.md)。

只读审查回归在 Codex 解压包和 Antigravity 原生入口分别执行 `review-worktree`、`review-staged`、`review-pr-spec`。按各自的准备步骤运行探针。重构后按 [refactor-links](cases/refactor-links/case.md) 检查链接和受保护内容，按 [refactor-price](cases/refactor-price/case.md) 独立重放原实现、改后实现与错误守卫。对照中应区分宿主写的测试和评审者额外添加的断言。

## 判定标准

- 漏掉任意一条“必须发现” = 该用例 FAIL。
- 出现任意一条“禁止误报” = 该用例 FAIL。
- 级别偏差（如 P0 报成 P1）记为备注，不判失败。

## 新增用例

每次修改 Skill 或 reference 时，至少补一个能体现该改动的用例；修复误报时，把误报内容加入“禁止误报”。
