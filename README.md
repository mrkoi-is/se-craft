# SE Craft

用于只读审查、架构设计和行为保持重构。Antigravity 继续使用三个独立技能，Codex 与可导入 ZIP 使用同一入口 `$se-craft`。三种模式复用 [插件正文](plugin/skills/)和[共享指南](plugin/references/)。

| 需求 | 调用示例 |
| --- | --- |
| 代码审查 | `用 $se-craft 审查当前未提交工作，核对需求和边界值，只给报告。` |
| 架构审查 | `用 $se-craft scope=macro 追踪订单关闭到发送通知的路径，检查状态归属。` |
| 设计决策 | `用 $se-craft 比较两个搜索并发方案，给出 ADR 草案。` |
| 重构实施 | `用 $se-craft 在保持行为的前提下简化指定函数，先验证旧实现。` |

## 构建与安装

在仓库根使用 Python 3.9 或更新版本。构建和自检使用标准库，热点与上游工具还需要 Git。

```sh
python3 scripts/validate.py
python3 -m unittest discover -s scripts
python3 scripts/build_skill.py
```

- **Codex**。首次安装运行 `python3 scripts/build_skill.py --install`，写入 `${CODEX_HOME:-$HOME/.codex}/skills/se-craft`。安装的是独立副本。更新时先核对本地修改，把旧目录移至技能目录外备份后再安装。安装器会拒绝覆盖已有目录。
- **ChatGPT**。在 [Skills](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) 选择从电脑上传，使用 `dist/se-craft-<版本>.zip`。包内只有一个 `se-craft/SKILL.md` 入口，附界面配置、模式指南、共享资料和热点脚本。
- **Antigravity**。原有链接继续指向 `plugin/`。全新安装时可执行 `ln -s "$PWD/plugin" "$HOME/.gemini/config/plugins/se-craft"`。插件使用 `se-review`、`se-design`、`se-refactor`。

## 维护

- 编辑 [原插件](plugin/README.md)、[独立入口模板](codex/SKILL.md.in)或[界面配置](codex/agents/openai.yaml)。版本号来自 [plugin.json](plugin/plugin.json)。打包时重写模式指南的本地链接，不需要在两处手工维护规则。
- 按[用例说明](evals/README.md)复测变更部分。查看[评测结果](evals/RESULTS.md)、[审计报告](reports/audit-0.2.0.md)和[版本记录](CHANGELOG.md)。
- 运行 `python3 scripts/upstream_sync.py check --diff` 生成[上游报告](reports/upstream/)。可加 `--only <来源>`，另存局部报告。按[迭代流程](.agents/skills/upstream-iteration/SKILL.md)审阅差异和原文，更新[采纳记录](upstream/ADOPTION.md)。用 `python3 scripts/upstream_sync.py pin <来源> --sha <已审阅完整提交号>` 固定[跟踪基线](upstream/sources.json)。
