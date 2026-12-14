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

## 0.3.0 分层采纳

候选、竞争做法与反例见[逐项证据](../reports/upstream/2026-12-14-review.md)。下表记录本版实际落点，均为自行改写。以[同题对照](../evals/RESULTS.md)检查效果。其余首审来源继续观察。

| 来源与固定版本 | 实际采纳与本仓问题 | 取舍 |
| --- | --- | --- |
| mattpocock/skills · MIT · `dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf`，[初始化技能](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/skills/engineering/setup-matt-pocock-skills/SKILL.md)与 [README](https://github.com/mattpocock/skills/blob/dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf/README.md) | `se-refactor` 先看用途和真实目标，保留链接并说明边界。原版漏报断链与越界链接。`scripts/build_skill.py` 借鉴固定来源，用外置 JSON 区分同内容与同一次构建。 | 限制编辑范围来自本地任务约定，元数据格式为本地设计。未引入自动迁移、锁文件或外部安装器。 |
| Zhen-Bo/smell-check · MIT · `be754f15da3a0c511c1400c479d0c20399ecdd11`，[代码规则 L268–279](https://github.com/Zhen-Bo/smell-check/blob/be754f15da3a0c511c1400c479d0c20399ecdd11/references/rules-code.md#L268-L279) | `se-refactor` 从真实入口核实动态调用。`refactor-links` 用角色切换验证同名实现独立可达。 | 沿用原有证据优先级，不推导全局死代码、通用阈值或分数。 |
| ciembor/agent-rules-books · MIT · `893a88a6fce3a80c565bf39ac65021b43a8b2990`，[接口复杂度 L96–114](https://github.com/ciembor/agent-rules-books/blob/893a88a6fce3a80c565bf39ac65021b43a8b2990/a-philosophy-of-software-design/a-philosophy-of-software-design.md#L96-L114) | `se-design` 要求写出调用顺序和恢复责任。`design-tradeoff-adr.md` 从比较抽象数改为比较状态、交接与副作用，解决仅改名转发和重复通知问题。 | 超时与重试的验证来自本仓案例。没有单凭函数长度或接口数量强制拆分。 |
| obra/superpowers · MIT · `522986dabe61efd8bee711a6ffe30df679cf6195`，[测试说明 L21–52](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/skills/test-driven-development/writing-good-tests.md#L21-L52)与[技能评测](https://github.com/obra/superpowers/blob/522986dabe61efd8bee711a6ffe30df679cf6195/skills/writing-skills/references/testing-skills-with-subagents.md) | `testing-value.md` 在按需阅读时补边界对照和实际触发的断言，改前干净样本只笼统说验证了门槛。`evals/README.md` 补同题对照、侧效应复核与保留失败证据。 | 运费重复错误和替身偏差已能检出，核心审查入口不再加一遍。表征测试先通过原实现，拒绝先删除实现。 |

**本地补强**。价格守卫采用 Python 比较语义和原实现的日志契约，用独立脚本把两种会员状态和异常输入交叉验证。Flutter 异步路径根据 Dart API 和历史回归修正。PR 未改动入口与无可靠基线停手已经覆盖，仅留用例。历史改写防护基于本地 Git 分叉、回退夹具。

**暂缓或拒绝**。wondelai 的折扣反例用于比对既有表征测试思路，不引入通用分数。evanca、kevmoo、serverpod 和 ECC 的平台建议在出现具备 SDK 版本和公开 API 边界的正反例后复核。samber 的 Go 专属做法待有实际工程与语言用例后再评估。九项完整提交、文件位置、现有覆盖和反例均见[首审报告](../reports/upstream/2026-12-14-review.md)。

## 新增记录的要求

- 写清上游提交 SHA（`pin` 之后从 sources.json 复制）。
- 只从允许的许可证采纳（见 `scripts/validate.py` 的 `PERMISSIVE`）；需要引用原文时注明出处并同步 [NOTICE](../NOTICE.md)。
- 每条采纳都要对应一处插件改动，并尽量补一个评测用例。
