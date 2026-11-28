# se-craft 仓库协作规则

- 本仓库是 Antigravity 插件 `se-craft` 的源码；插件本体在 `plugin/`，通过符号链接安装到 `~/.gemini/config/plugins/se-craft`。修改后从 Agent 下一轮起生效。
- 文档以中文为主，代码标识、命令、API 名称保留英文。
- 维护上游跟踪与版本迭代时使用 `.agents/skills/upstream-iteration`。

## 硬性约束

- 不得创建 `plugin/rules/`：插件规则会在所有对话中常驻。
- 每个 `SKILL.md` 不超过 150 行，细节放到 `plugin/references/`。
- 规则需要注明依据（书籍、官方文档或上游项目）；不确定的内容不写成规则。
- 只从宽松许可证项目采纳内容，默认自行改写；采纳记录写入 `upstream/ADOPTION.md`。
- 修改 Skill 或 reference 后补充或更新 `evals/cases/` 中的用例。

## 提交前

```sh
python3 scripts/validate.py
```

必须输出 `PASS`。评测用例为手动执行，结果记录在 `evals/RESULTS.md`，未执行时如实写明。
