# SE Craft

**简体中文** · [English](README.en.md)

[![最新版本](https://img.shields.io/github/v/release/mrkoi-is/se-craft?logo=github&label=Release&color=2563eb)](https://github.com/mrkoi-is/se-craft/releases/latest)
[![构建需要 Python 3.9 或更高版本](https://img.shields.io/badge/Python-3.9%2B-3776ab?logo=python&logoColor=white)](#安装)
[![Codex 安装指南](https://img.shields.io/badge/Codex-24292f)](#codex)
[![ChatGPT 安装指南](https://img.shields.io/badge/ChatGPT-087f68)](#chatgpt)
[![Antigravity 安装指南](https://img.shields.io/badge/Antigravity-6554c0)](#antigravity)

给 Codex、ChatGPT 和 Antigravity 的软件工程技能集。用它在提交前做只读代码审查，在动手前比较架构方案，在测试保护下重构代码。

**[下载 v0.3.0 安装包](https://github.com/mrkoi-is/se-craft/releases/download/v0.3.0/se-craft-0.3.0.zip)** · [构建来源与 SHA-256](https://github.com/mrkoi-is/se-craft/releases/download/v0.3.0/se-craft-0.3.0.json) · [最新 Release](https://github.com/mrkoi-is/se-craft/releases/latest) · [所有版本](https://github.com/mrkoi-is/se-craft/releases)

## 核心功能

| 你要做什么 | SE Craft 会检查什么 | 交付结果 |
| --- | --- | --- |
| **审查代码与 PR** | 区分工作树、暂存区和目标提交。对照需求追踪边界、异常和漏改的入口 | 只读报告，列出代码位置、触发条件、影响和验证方法 |
| **审查架构** | 从业务入口追踪状态写入、资源释放和外部副作用 | 用具体调用路径解释问题，给出最小改进建议 |
| **比较设计方案** | 在同一组成功、失败和重试场景下比较方案，说明谁保存状态、谁负责恢复 | 推荐方案、推翻条件，或架构决策记录（ADR）草案 |
| **保持行为重构** | 先在原实现上建立测试基线，再小步修改并复跑同组测试 | 代码改动、验证命令和前后结果。无法建立可靠基线时保留原实现 |

通用流程可用于不同语言，另有 [Flutter / Dart](plugin/references/stacks/flutter-dart.md) 和 [Android / Kotlin](plugin/references/stacks/android-kotlin.md) 专项指南，按需加载。

## 安装

| 使用环境 | 选择哪种安装方式 | 调用入口 |
| --- | --- | --- |
| [Codex](#codex) | 从指定版本源码安装独立副本 | `$se-craft` |
| [ChatGPT](#chatgpt) | 上传 Release 中的技能 ZIP | `se-craft` |
| [Antigravity](#antigravity) | 将源码中的 `plugin/` 链接到插件目录 | `se-review`、`se-design`、`se-refactor` |

以下命令适用于 macOS / Linux。使用源码时需要 Git，构建和核对还需要 Python 3.9 或更高版本，无需安装第三方 Python 包。

### Codex

首次安装并核对 v0.3.0，依次运行以下命令。

```sh
git clone --branch v0.3.0 --depth 1 https://github.com/mrkoi-is/se-craft.git
cd se-craft
python3 scripts/build_skill.py --install
python3 scripts/build_skill.py --check
```

默认安装到 `~/.codex/skills/se-craft`。设置了 `CODEX_HOME` 时，安装到该目录下的 `skills/se-craft`。核对时应看到源码、ZIP 和 Codex 三组比较均为「一致」。打开新的 Codex 会话，输入 `$se-craft` 并描述任务。

**已有安装时**，安装器会拒绝覆盖。先检查本地修改，把旧版整个 `se-craft` 目录移到技能目录之外备份，再从目标版本的源码目录执行上面的安装和核对命令。

### ChatGPT

1. 下载 [se-craft-0.3.0.zip](https://github.com/mrkoi-is/se-craft/releases/download/v0.3.0/se-craft-0.3.0.zip)，保持压缩状态。GitHub 自动生成的 `Source code (zip)` 是整个源码仓库。
2. 在已开放 Skills 的工作区，进入 **Plugins → Skills → Add → Upload from your computer**，选择技能 ZIP 并完成安装。参见 [ChatGPT 官方说明](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)。
3. 在对话中提供代码、补丁或相关文件，请 ChatGPT 使用 `se-craft` 审查。只能看到片段时，审查范围限于已提供的内容。

### Antigravity

如果已按上文克隆仓库，直接在仓库根目录从 `plugins=` 这一行开始。仅使用 Antigravity 时无需执行 Codex 安装脚本。

```sh
git clone --branch v0.3.0 --depth 1 https://github.com/mrkoi-is/se-craft.git
cd se-craft
plugins="$HOME/.gemini/config/plugins"
mkdir -p "$plugins"
if [ -e "$plugins/se-craft" ] || [ -L "$plugins/se-craft" ]; then
  ls -ld "$plugins/se-craft"
else
  ln -s "$PWD/plugin" "$plugins/se-craft"
fi
agy plugin list
```

若目标已存在，命令会显示原路径供核对，保留现有安装。列表中应显示 `se-craft (enabled, 0.3.0)` 和 3 个技能。插件直接读取源码，请保留克隆目录。

## 使用示例

下面的提示可直接发给 Codex。Antigravity 用户将 `$se-craft` 替换为每个示例标题中的原生技能名。

**提交前审查 · `se-review`**

> 用 $se-craft 只读审查暂存区，对照 SPEC.md 检查满 100 免运费的规则。只报告本次提交引入的问题，给出能复现的输入。

例如，若实现和测试都写成 `amount > 100`，测试即使通过也会漏掉金额恰好为 100 的订单。审查应指出这条错误路径，并建议用独立期望验证 99、100、101 三个金额。

**架构审查 · `se-review`**

> 用 $se-craft scope=macro 追踪列表和详情两个入口关闭工单的流程。找出谁写入状态、谁发送通知，检查先后点击是否会重复发送。只给报告。

**比较设计 · `se-design`**

> 用 $se-craft 比较两种搜索方案。请求不能取消，只有最后一次查询的结果或错误可以显示。请给出 ADR 草案，说明如何验证乱序返回和页面销毁。

**实施重构 · `se-refactor`**

> 用 $se-craft 简化 price.py 的嵌套分支。先补测试并在原版运行，保留折扣取整、异常和日志行为。修改后复跑同组测试，列出命令和结果。

## 版本与验证

[查看 v0.3.0 发布说明](https://github.com/mrkoi-is/se-craft/releases/tag/v0.3.0) · [变更记录](CHANGELOG.md) · [行为评测](evals/RESULTS.md) · [参考来源与许可说明](NOTICE.md)

将 ZIP 和同版本 JSON 下载到同一目录，可用以下命令核对安装包。若文件与记录不匹配，命令会返回失败。

```sh
python3 - <<'PY'
import hashlib, json
from pathlib import Path

package = Path("se-craft-0.3.0.zip")
record = json.loads(package.with_suffix(".json").read_text(encoding="utf-8"))
if hashlib.sha256(package.read_bytes()).hexdigest() != record["sha256"]:
    raise SystemExit("SHA-256 不匹配，请重新检查下载文件")
print("SHA-256 一致", record["version"], record["commit"])
PY
```

<details>
<summary>本机核对、构建来源与故障恢复</summary>


运行 `python3 scripts/build_skill.py --check`。命令在临时目录构建，通过相对路径、文件类型和 SHA-256 比较当前运行文件、同版本 ZIP 与 Codex 安装副本，分别显示三组差异。不会重装、改写 ZIP 或检查网络。内容全相同返回 0，有差异、缺失或不可判定返回 1。与 `--install` 互斥。

从 0.3.0 起，核对结果还包括两项独立诊断。两者均不改变上述运行文件的退出码。

- ZIP 旁的 `dist/se-craft-<版本>.json` 记录 `schema`（当前为 1）、`version`、最终 ZIP 的 `sha256`、构建时的完整 `commit` 和工作区是否有改动的 `dirty`。Git 不可用时后两项为 `null`。记录缺失、损坏、格式未知、早于 ZIP 或哈希不匹配时，提交来源无法确认。即使哈希匹配，未签名的本地记录也不能唯一确定产生这些字节的提交。只改文档的多次提交可以生成相同 ZIP。
- Antigravity 的 `~/.gemini/config/plugins/se-craft` 应指向本仓的 `plugin/`。命令单独说明链接改向、失效、缺失或普通目录。它不会修改链接或代替宿主加载验证。

若 ZIP 已写入而来源记录更新失败，命令返回非零，保留 ZIP 和已有安装。排除记录路径的写入故障后，可用同一份源码重新打包。核对不会补写记录、拉取远端或判断本地代码是否是远端最新版本。

安装会先检查目标，再暂存并校验两份产物。已有安装（包括悬空链接）会被拒绝，原 ZIP 不变。若安装成功后替换 ZIP 失败，命令返回非零并保留新安装。先用 `--check` 确认源码仍与安装一致，再运行 `python3 scripts/build_skill.py` 单独重打。源码已改时，重打包会包含当前改动。

</details>

<details>
<summary>从源码构建、运行测试与维护上游</summary>

在仓库根目录运行以下命令。生成的 ZIP 和构建来源记录位于 `dist/`，单独构建不会改动全局安装。

```sh
python3 scripts/validate.py
python3 -m unittest discover -s scripts
python3 scripts/build_skill.py
```

构建只读取源码树中的常规输入文件。请从真实源码修改，勿把输入或其父目录替换成链接。技能头部采用单行字符串，可有两空格缩进的 `metadata`。含冒号加空格等歧义的值请用双引号包裹。校验器只支持本仓使用的格式。

- 编辑 [原插件](plugin/README.md)、[独立入口模板](codex/SKILL.md.in)或[界面配置](codex/agents/openai.yaml)。版本号来自 [plugin.json](plugin/plugin.json)。打包时重写模式指南的本地链接，不需要在两处手工维护规则。
- 按[用例说明](evals/README.md)复测变更部分。查看[评测结果](evals/RESULTS.md)、[审计报告](reports/audit-0.2.0.md)和[版本记录](CHANGELOG.md)。
- `python3 scripts/upstream_sync.py check` 只查分支头。`check --diff` 对比已审提交，列关注路径的提交与净变化、范围外文件总数和样例。两者都可加 `--only mattpocock/skills`，每次检查[单独存档](reports/upstream/)。
- 按[迭代流程](.agents/skills/upstream-iteration/SKILL.md)阅读固定提交的正文和[评估](reports/upstream/2026-12-14-review.md)。完成后运行 `python3 scripts/upstream_sync.py pin <来源> --sha <已审阅完整提交号>` 固定[跟踪基线](upstream/sources.json)，实际采用另写[采纳记录](upstream/ADOPTION.md)。
- 最近的成功差异快照须匹配来源、分支、路径、完整提交和报告。失败后重新检查。首审、范围变化、分支回退或历史分叉时必须逐个指定提交。仅在全部来源均已审阅、范围稳定且快照有效时才用 `pin --all`。

</details>
