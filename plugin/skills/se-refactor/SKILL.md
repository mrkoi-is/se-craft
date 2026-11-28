---
name: se-refactor
description: 在测试保护下执行行为保持的结构重构：提炼或内联函数与组件、卫语句扁平化、以类型或多态替代条件分支、消除透传层、引入参数对象。Use when the user explicitly asks to refactor, clean up, simplify or restructure existing code without changing behavior. 不混入新功能或 bug 修复；只做审查时用 se-review。
---

# se-refactor：行为保持的重构

## 前置条件（任一不满足就先停下说明）

- 用户明确要求或批准了重构范围。
- 目标代码的可观察行为有测试覆盖。没有时，第一步补**表征测试**：记录现有输出（包括看起来不对的输出），本次不修正它。
- 工作区干净，或已知现有改动范围，便于逐步回退。

## 流程

1. **定目标**：引用 se-review 的发现或用户描述，写明要消除的具体问题和完成标准。
2. **选手法**：从 [模块深度与坏味道](../../references/module-depth-and-smells.md) 的“对应手法”列中选择；语言细节查语言胶囊：
   - Dart / Flutter → [flutter-dart.md](../../references/stacks/flutter-dart.md)
   - Kotlin / Android → [android-kotlin.md](../../references/stacks/android-kotlin.md)
3. **小步执行**：每步只做一种结构变换 → 运行最小定向测试或 analyze → 通过后再继续。失败就回退这一步，不在失败状态上叠加修补。
4. **结构与行为分离**：重构中发现的 bug 记录下来另行处理，不在同一改动里修。
5. **收尾**：运行受影响范围的 analyze 和测试；对照完成标准说明结果；列出没有覆盖到的风险。

## 禁止

- 修改公共 API、序列化格式、持久化 schema、平台通道契约，除非用户单独批准。
- 为“看起来更 Clean”增加接口、层或包（违反 [裁决顺序](../../references/precedence-and-severity.md) 第 4 条）。
- 用格式化或批量重命名掩盖实质改动。
- 编辑生成文件（应修改生成输入或生成器）。

## 验证

报告每一步运行的命令和结果；没运行的检查标为 `NOT_RUN`，不写成通过。
