---
name: se-review
description: 只读审查代码、PR 或架构，输出带文件行号与触发场景的分级发现。scope=macro 查模块边界、依赖方向、状态归属与变更热点；scope=micro 查坏味道、语言并发与生命周期陷阱、测试价值。Use when the user asks for code review, PR review, architecture audit, code smell or quality check. 不修改任何文件；工作区有项目自带的架构审查 Skill 或 AGENTS.md 时，边界与门禁以项目为准。
---

# se-review：只读审查

## 边界

- **只读**。不编辑、不格式化、不生成代码；修复建议只写在报告里。需要动手时建议使用 se-refactor，并先取得用户同意。
- **项目契约优先**：先读工作区 AGENTS.md、架构文档、ADR 和项目自带的审查 Skill。项目已定案的取舍不重新争论；项目 Skill 已覆盖的边界检查直接沿用，本 Skill 只补充其未覆盖的部分。

## 流程

1. **定范围**：明确 scope（macro / micro / 两者）、目标路径或 diff、语言。macro 且用户未指定范围时，先运行热点脚本缩小范围：
   `python3 <本 Skill 目录>/scripts/hotspots.py --repo <仓库根> --since 180.days --ext .dart,.kt --top 20`
2. **先跑确定性工具**：项目已有的 analyze、lint、架构门禁、定向测试。工具能报的问题直接引用结果，不重复人工审查；没有运行的标为 `NOT_RUN`。
3. **读规则**（只读需要的）：
   - 始终读 [裁决顺序与严重级](../../references/precedence-and-severity.md)。
   - macro：读 [模块深度与坏味道](../../references/module-depth-and-smells.md) 的“宏观”部分。
   - micro：读同文件“微观”部分、[测试价值](../../references/testing-value.md)，以及当前语言的一份胶囊：
     - Dart / Flutter → [flutter-dart.md](../../references/stacks/flutter-dart.md)
     - Kotlin / Android → [android-kotlin.md](../../references/stacks/android-kotlin.md)
     - 其他语言暂无胶囊：使用通用规则加该语言官方风格指南，并在报告中注明。
4. **取证**：每条发现都要指出代码位置和触发路径（什么输入、时序或变更会出问题）。没读到调用方、或无法确认运行时行为的，归入“疑似”，写明还缺什么证据。
5. **输出报告**（格式如下）。不打总分，不为凑数量列低价值发现；同一根因只报一次并列出全部位置。

## 报告格式

```markdown
### 结论
一两句总体判断。本次实际运行的命令与结果（PASS / FAIL / NOT_RUN）。

### 发现
| 级别 | 规则 | 位置 | 触发场景与影响 | 最小修复 | 验证方式 |
| --- | --- | --- | --- | --- | --- |
| P0 | … | path:line | … | … | … |

### 疑似（证据不足）
- 位置 / 怀疑点 / 需要的证据

### 不判为缺陷的事项
看起来像问题、但按项目契约或裁决顺序不属于缺陷的点，避免以后重复争论。
```

## 自检

- 每条 P0 都写出了具体触发路径，而不只是“可能有风险”。
- 没有要求为了“更 Clean”而新增层、接口或包。
- 没有与项目契约冲突的建议；如有偏离，已标明并说明理由。
