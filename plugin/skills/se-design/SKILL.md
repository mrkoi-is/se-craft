---
name: se-design
description: 为新功能、模块拆分、分层或技术选型产出可评审的设计：业务不变量、状态唯一拥有者、失败语义、至少两个备选方案的权衡，以及 ADR。Use when the user asks to design or architect a feature, module or system, decide where code belongs, choose between approaches, or record an architecture decision. 不审查已有代码（用 se-review），不修改代码（用 se-refactor）。
---

# se-design：架构设计

## 边界

- 只产出设计文档与决策，不写实现代码；用户批准后再进入实现。
- 需求含糊、需要多轮追问时，建议用户使用 `/grill-me`；需要分步实施计划时使用 `/plan`。本 Skill 只负责设计产出物。
- 项目已有的架构文档与 ADR 是前提，不推翻；确需偏离时写成新的 ADR 并说明原因。

## 流程

1. **读现状**：项目 AGENTS.md、架构文档、ADR、相关模块入口和测试。先说明现有代码如何组织，再谈新设计。
2. **写清问题**：目标、非目标、约束（平台、性能、离线、安全、团队）。
3. **列不变量与拥有者**：每项业务状态和资源由谁创建、谁修改、谁释放；哪些操作必须幂等、可取消、可重试；失败如何对外呈现。
4. **给出至少两个方案**：其中一个必须是“新增抽象最少”的方案。按 [设计权衡与 ADR](../../references/design-tradeoff-adr.md) 的矩阵比较。
5. **检查模块深度**：每个新增的接口、层、包都要回答“它隐藏了什么复杂度”，答不出就去掉（判据见 [模块深度与坏味道](../../references/module-depth-and-smells.md)）。
6. **定落点**：推荐方案、目录或包的位置、公共入口、依赖方向。语言相关约束读对应的语言胶囊：
   - Dart / Flutter → [flutter-dart.md](../../references/stacks/flutter-dart.md)
   - Kotlin / Android → [android-kotlin.md](../../references/stacks/android-kotlin.md)
7. **验证策略**：哪些行为用测试锁定；哪些约束值得写成静态门禁（同类问题出现第二次、或违规代价高时才写）。
8. **输出 ADR**（模板见 reference），并在冲突时遵守 [裁决顺序](../../references/precedence-and-severity.md)。

## 验收

- 每项状态和资源都有唯一拥有者和释放时机。
- 被拒绝的方案写明了原因。
- 没有“为将来可能需要”而加的抽象。
- 失败、取消、迟到结果的处理方式都写清楚了。
