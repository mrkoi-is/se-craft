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

## 核对本机版本

运行 `python3 scripts/build_skill.py --check`。命令在临时目录构建，通过相对路径、文件类型和 SHA-256 比较当前运行文件、同版本 ZIP 与 Codex 安装副本，分别显示三组差异。不会重装、改写 ZIP 或检查网络。内容全相同返回 0，有差异、缺失或不可判定返回 1。与 `--install` 互斥。

从 0.3.0 起，核对结果还包括两项独立诊断。两者均不改变上述运行文件的退出码。

- ZIP 旁的 `dist/se-craft-<版本>.json` 记录 `schema`（当前为 1）、`version`、最终 ZIP 的 `sha256`、构建时的完整 `commit` 和工作区是否有改动的 `dirty`。Git 不可用时后两项为 `null`。记录缺失、损坏、格式未知、早于 ZIP 或哈希不匹配时，提交来源无法确认。即使哈希匹配，未签名的本地记录也不能唯一确定产生这些字节的提交。只改文档的多次提交可以生成相同 ZIP。
- Antigravity 的 `~/.gemini/config/plugins/se-craft` 应指向本仓的 `plugin/`。命令单独说明链接改向、失效、缺失或普通目录。它不会修改链接或代替宿主加载验证。

若 ZIP 已写入而来源记录更新失败，命令返回非零，保留 ZIP 和已有安装。排除记录路径的写入故障后，可用同一份源码重新打包。核对不会补写记录、拉取远端或判断本地代码是否是远端最新版本。

安装会先检查目标，再暂存并校验两份产物。已有安装（包括悬空链接）会被拒绝，原 ZIP 不变。若安装成功后替换 ZIP 失败，命令返回非零并保留新安装。先用 `--check` 确认源码仍与安装一致，再运行 `python3 scripts/build_skill.py` 单独重打。源码已改时，重打包会包含当前改动。

构建只读取源码树中的常规输入文件。请从真实源码修改，勿把输入或其父目录替换成链接。技能头部采用单行字符串，可有两空格缩进的 `metadata`。含冒号加空格等歧义的值请用双引号包裹。校验器只支持本仓使用的格式。

## 维护

- 编辑 [原插件](plugin/README.md)、[独立入口模板](codex/SKILL.md.in)或[界面配置](codex/agents/openai.yaml)。版本号来自 [plugin.json](plugin/plugin.json)。打包时重写模式指南的本地链接，不需要在两处手工维护规则。
- 按[用例说明](evals/README.md)复测变更部分。查看[评测结果](evals/RESULTS.md)、[审计报告](reports/audit-0.2.0.md)和[版本记录](CHANGELOG.md)。
- `python3 scripts/upstream_sync.py check` 只查分支头。`check --diff` 对比已审提交，列关注路径的提交与净变化、范围外文件总数和样例。两者都可加 `--only mattpocock/skills`，每次检查[单独存档](reports/upstream/)。
- 按[迭代流程](.agents/skills/upstream-iteration/SKILL.md)阅读固定提交的正文和[评估](reports/upstream/2026-12-14-review.md)。完成后运行 `python3 scripts/upstream_sync.py pin <来源> --sha <已审阅完整提交号>` 固定[跟踪基线](upstream/sources.json)，实际采用另写[采纳记录](upstream/ADOPTION.md)。
- 最近的成功差异快照须匹配来源、分支、路径、完整提交和报告。失败后重新检查。首审、范围变化、分支回退或历史分叉时必须逐个指定提交。仅在全部来源均已审阅、范围稳定且快照有效时才用 `pin --all`。
