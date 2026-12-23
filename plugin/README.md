# SE Craft 插件

插件本体。源码仓库说明见上级目录 [README](../README.md) · [简体中文](../README.zh-CN.md)。

| Skill | 职责 | 权限 |
| --- | --- | --- |
| `se-design` | 设计方案、权衡、ADR | 只产出文档 |
| `se-review` | 架构（macro）与代码质量（micro）审查 | 只读 |
| `se-refactor` | 测试保护下的行为保持重构 | 可修改代码 |

共享规则位于 `references/`，由各 Skill 按需读取。插件不包含常驻 rules。
