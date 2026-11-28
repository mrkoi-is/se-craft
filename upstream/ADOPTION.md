# 采纳记录

记录从上游项目吸收了什么、没吸收什么。v0.1.0 只借鉴思路，所有文本均为自行改写，没有复制上游原文。

| 版本 | 来源 | 上游提交 | 采纳的思路 | 写入位置 | 不采纳的部分与原因 |
| --- | --- | --- | --- | --- | --- |
| 0.1.0 | zakariaf/Flutter-Skills | 基线见 sources.json | 按负载决定是否加层，同时防止欠设计和过度设计 | `references/precedence-and-severity.md` 第 4 条；`references/stacks/flutter-dart.md` | 默认单包文件夹起步：由项目契约决定，不写死 |
| 0.1.0 | mattpocock/skills | 同上 | 删除测试；单个适配器只是假想接缝；先看变更热点再提重构 | `references/module-depth-and-smells.md`；`se-review/scripts/hotspots.py` | HTML 报告、`disable-model-invocation` 的交互形态 |
| 0.1.0 | addyosmani/agent-skills | 同上 | 简化以“更易读懂”为目标而非行数；明确不该使用的场景；行为保持 | `skills/se-refactor/SKILL.md` | — |
| 0.1.0 | wondelai/skills | 未建立 | — | — | **拒绝**：0–10 评分机制，会诱导为凑分拆分代码 |
| 0.1.0 | flutter/agent-plugins | 未建立 | — | — | 架构 Skill 默认 ChangeNotifier MVVM，不作为通用规则；仅观察 |

## 新增记录的要求

- 写清上游提交 SHA（`pin` 之后从 sources.json 复制）。
- 只从允许的许可证采纳（见 `scripts/validate.py` 的 `PERMISSIVE`）；需要引用原文时注明出处并同步 [NOTICE](../NOTICE.md)。
- 每条采纳都要对应一处插件改动，并尽量补一个评测用例。
