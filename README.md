# se-craft

个人软件工程体系的 Antigravity 插件源码：架构设计、只读审查、行为保持重构，规则按语言按需加载，并持续跟踪上游开源项目迭代。

## 目录

| 路径 | 内容 |
| --- | --- |
| `plugin/` | 插件本体（安装目录指向这里） |
| `plugin/skills/` | `se-design`、`se-review`、`se-refactor` |
| `plugin/references/` | 共享规则：裁决顺序与严重级、模块深度与坏味道、测试价值、设计权衡与 ADR、语言胶囊 |
| `upstream/sources.json` | 跟踪的上游项目、许可证、关注路径和已审阅基线 |
| `upstream/ADOPTION.md` | 采纳与拒绝记录 |
| `scripts/upstream_sync.py` | 检查上游变化、生成差异报告、固定基线 |
| `scripts/validate.py` | 仓库自检 |
| `evals/` | 手动评测用例与结果 |
| `reports/upstream/` | 每次上游检查的报告 |
| `.agents/skills/upstream-iteration/` | 维护本仓库时使用的 Skill（仅在本仓库内生效） |

## 安装

```sh
ln -s "$PWD/plugin" ~/.gemini/config/plugins/se-craft
```

## 迭代循环

```sh
python3 scripts/upstream_sync.py check --diff   # 1. 看上游变化
# 2. 阅读报告与正文，改写进 plugin/，补 evals，记录 ADOPTION.md 和 CHANGELOG.md
python3 scripts/upstream_sync.py pin <id>       # 3. 固定已审阅基线
python3 scripts/validate.py                      # 4. 自检
```

在本仓库中对 Agent 说“同步上游并评估”即可触发 `upstream-iteration` 流程。

## 可移植性

`plugin/skills/` 与 `plugin/references/` 是通用的 SKILL.md 格式，可复制给其他支持 Agent Skills 的工具；`plugin.json` 为 Antigravity 专用。
