# 采纳记录

记录从上游项目吸收了什么、没吸收什么。v0.1.0 只借鉴思路，所有文本均为自行改写，没有复制上游原文。

| 版本 | 来源 | 上游提交 | 采纳的思路 | 写入位置 | 不采纳的部分与原因 |
| --- | --- | --- | --- | --- | --- |
| 0.1.0 | zakariaf/Flutter-Skills | 基线见 sources.json | 按负载决定是否加层，同时防止欠设计和过度设计 | `references/precedence-and-severity.md` 第 4 条；`references/stacks/flutter-dart.md` | 默认单包文件夹起步：由项目契约决定，不写死 |
| 0.1.0 | mattpocock/skills | `bbadaa631c37af594e5a05c9cefacd9956136b18` | 删除测试；单个适配器只是假想接缝；先看变更热点再提重构 | `references/module-depth-and-smells.md`；`se-review/scripts/hotspots.py` | HTML 报告、`disable-model-invocation` 的交互形态 |
| 0.1.0 | addyosmani/agent-skills | `e997ac5b9a74eab332d5e9793bb38a38c8cfdd74` | 简化以“更易读懂”为目标而非行数；明确不该使用的场景；行为保持 | `skills/se-refactor/SKILL.md` | — |
| 0.1.0 | wondelai/skills | 未建立 | — | — | **拒绝**：0–10 评分机制，会诱导为凑分拆分代码 |
| 0.1.0 | flutter/agent-plugins | 未建立 | — | — | 架构 Skill 默认 ChangeNotifier MVVM，不作为通用规则；仅观察 |

## 0.2.0 审阅记录

见[本次差异报告](../reports/upstream/2026-12-12.md)。下列两项均已核对上游差异与变更后的正文，按本仓约定改写。

| 来源与审阅版本 | 采用 | 未采用 |
| --- | --- | --- |
| [mattpocock/skills](https://github.com/mattpocock/skills/tree/8497ce434abe59d36dc159ef47d46b4f84912c4f/skills/engineering) · `8497ce434abe59d36dc159ef47d46b4f84912c4f` | `se-review` 对工作区检查新增文件，分别核对需求和工程约定。`se-design` 先对齐已有领域词汇。 | PR 与本地工作树分开审查，避免把未提交的改动算进 PR。无需其他插件、自动写术语表或生成 HTML。 |
| [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills/tree/57d90c8b288b6d87787e6451f24af6e095ef4488/skills/code-review-and-quality) · `57d90c8b288b6d87787e6451f24af6e095ef4488` | `se-review` 区分工具失败、未执行与无结果。`hotspots.py` 使用非交互 Git 和 NUL 分隔的文件名。 | 保留项目既有工具与纯文本报告，未新增外部命令依赖。 |

另有 2 个已建基线的来源无更新。9 个待观察来源仅检查了可访问性和关注路径，尚未进行首次内容审阅，保留原状态。

## 0.2.1 工具与审查依据

[mattpocock/skills](https://github.com/mattpocock/skills/tree/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/scripts) · `dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf`。借鉴严格检查重复字段、描述类型和只读版本核对的思路。用标准库实现本仓技能头部子集和运行文件比较，保留原构建方式。安装与构建分别验证，未引入 Node 安装器。审查命令约束依据 Git 文档及[本地探针](../evals/cases/review-worktree/case.md)，见[迭代提案](../reports/iteration-plan-2026-12-14.md)。此处为专项取证，不改变原三目录基线。

## 0.2.2 跟踪范围与首次审阅

[差异快照](../reports/upstream/2026-12-14-040838-5dc10a87-diff.md)与[逐项审阅](../reports/upstream/2026-12-14-review.md)列出九个首次审阅来源的完整提交、证据、候选与拒绝理由。保留三条未变基线，确认 mattpocock/skills 的四处范围外变化。只固定经核对的版本，九项仍为观察。热点修正来自本地误筛和模拟读错回归，未引入其他项目的打分算法。

## 新增记录的要求

- 写清上游提交 SHA（`pin` 之后从 sources.json 复制）。
- 只从允许的许可证采纳（见 `scripts/validate.py` 的 `PERMISSIVE`）；需要引用原文时注明出处并同步 [NOTICE](../NOTICE.md)。
- 每条采纳都要对应一处插件改动，并尽量补一个评测用例。
