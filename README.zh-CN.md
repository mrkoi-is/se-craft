# SE Craft

[English](README.md) · **简体中文**

[![最新版本](https://img.shields.io/github/v/release/mrkoi-is/se-craft?logo=github&label=Release&color=2563eb)](https://github.com/mrkoi-is/se-craft/releases/latest)
[![MIT 许可证](https://img.shields.io/badge/License-MIT-16a34a)](LICENSE)
[![skills.sh](https://img.shields.io/badge/skills.sh-npx%20skills%20add-111827)](#快速安装)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-d97757)](#claude-code)
[![Codex](https://img.shields.io/badge/Codex-24292f)](#codex)
[![Cursor](https://img.shields.io/badge/Cursor-1f2937)](#通用安装skills-cli)
[![ChatGPT](https://img.shields.io/badge/ChatGPT-087f68)](#chatgpt)
[![Antigravity](https://img.shields.io/badge/Antigravity-6554c0)](#antigravity)

面向 **Claude Code、Codex、Cursor、ChatGPT 和 Antigravity** 的软件工程技能集（`SKILL.md`）。在提交前做严格只读的代码与 PR 审查，在动手前比较架构方案并起草 ADR，在测试保护下执行行为保持重构。按需加载 **Flutter / Dart** 与 **Android / Kotlin** 专项指南。

> **[下载 v0.3.0 安装包](https://github.com/mrkoi-is/se-craft/releases/download/v0.3.0/se-craft-0.3.0.zip)** · [构建来源与 SHA-256](https://github.com/mrkoi-is/se-craft/releases/download/v0.3.0/se-craft-0.3.0.json) · [行为评测（14 个盲测，0 误报）](evals/RESULTS.md)

## 快速安装

### 通用一行安装（`skills.sh` — 覆盖 Claude Code、Codex、Cursor、Copilot、Windsurf、Gemini CLI 等 25+ Agent）

```sh
npx skills add mrkoi-is/se-craft
```

### Claude Code 插件市场

```text
/plugin install se-craft --marketplace mrkoi-is/se-craft
```

较早版本的 Claude Code 可分两步安装：

```text
/plugin marketplace add mrkoi-is/se-craft
/plugin install se-craft
```

## 为什么选择 SE Craft

多数代码审查 Prompt 喜欢塞进上百条清单和打分表，制造大量风格噪音和误报。SE Craft 强调证据、克制与可复现验证：

- **14 个盲测用例，0 误报**：覆盖审查、架构设计、重构、Flutter/Dart 与 Android/Kotlin 场景（见[评测结果](evals/RESULTS.md)）。
- **严格只读 Git 审查**：统一使用 `git --no-optional-locks diff --no-ext-diff --no-textconv` 与 `git --no-optional-locks status`，探针验证不改动工作文件、符号链接、暂存区或索引字节，不触发 `textconv` 过滤器。
- **测试保护的重构门禁**：先在原实现上跑通表征测试再小步修改；缺乏可靠基线时拒绝改代码，保留原实现。
- **渐进式披露**：核心入口仅 16–36 行，按需读取引用胶囊，不引入任何全局常驻规则。
- **移动端深水区专项胶囊**：覆盖 Flutter/Dart 异步间隙、`mounted`、Riverpod 3 `ref.mounted`、`unawaited` 异常逸出，以及 Android/Kotlin 协程吞 `CancellationException`、`repeatOnLifecycle`、`goAsync` 等真实线上陷阱。

## 核心功能

| 你要做什么 | SE Craft 会检查什么 | 交付结果 |
| --- | --- | --- |
| **审查代码与 PR**（`se-review`） | 区分工作树、暂存区和目标提交。对照需求追踪边界、异常和漏改的入口 | 只读报告，列出代码位置、触发条件、影响和验证方法，不打虚构总分 |
| **审查架构**（`scope=macro`） | 从业务入口追踪状态写入、资源释放和外部副作用 | 用具体调用路径解释问题，给出最小改进建议 |
| **比较设计方案**（`se-design`） | 在同一组成功、失败和重试场景下比较方案，说明谁保存状态、谁负责恢复 | 推荐方案、推翻条件，或架构决策记录（ADR）草案 |
| **保持行为重构**（`se-refactor`） | 先在原实现上建立测试基线，再小步修改并复跑同组测试 | 代码改动、验证命令和前后结果。无法建立可靠基线时保留原实现 |

通用流程可用于不同语言，另有 [Flutter / Dart](plugin/references/stacks/flutter-dart.md) 和 [Android / Kotlin](plugin/references/stacks/android-kotlin.md) 专项指南，按需加载。

## 各平台安装

| 使用环境 | 安装方式 | 调用入口 |
| --- | --- | --- |
| [Claude Code / Cursor / 25+ Agent](#通用安装skills-cli) | `npx skills add mrkoi-is/se-craft` | `se-craft` |
| [Claude Code 插件](#claude-code) | `/plugin install se-craft --marketplace mrkoi-is/se-craft` | `/se-craft:se-craft` |
| [Codex](#codex) | `npx skills add` 或从指定版本源码安装独立副本 | `$se-craft` |
| [ChatGPT](#chatgpt) | 上传 Release 中的技能 ZIP | `se-craft` |
| [Antigravity](#antigravity) | 将源码中的 `plugin/` 链接到插件目录 | `se-review`、`se-design`、`se-refactor` |

### 通用安装（`skills` CLI）

基于开放的 [Agent Skills（`SKILL.md`）](https://skills.sh) 标准，支持 Claude Code、Codex、Cursor、Windsurf、GitHub Copilot、Gemini CLI、Cline、Roo Code 等：

```sh
npx skills add mrkoi-is/se-craft
```

### Claude Code

直接通过本仓 `.claude-plugin/marketplace.json` 安装：

```text
/plugin install se-craft --marketplace mrkoi-is/se-craft
```

或分两步执行：

```text
/plugin marketplace add mrkoi-is/se-craft
/plugin install se-craft
```

### Codex

可直接使用 `npx skills add mrkoi-is/se-craft` 一行安装，或从指定版本源码安装并核对独立副本（需要 Git 与 Python 3.9+，无需第三方依赖）：

```sh
git clone --branch v0.3.0 --depth 1 https://github.com/mrkoi-is/se-craft.git
cd se-craft
python3 scripts/build_skill.py --install
python3 scripts/build_skill.py --check
```

默认安装到 `~/.codex/skills/se-craft`（设置了 `CODEX_HOME` 时安装到 `$CODEX_HOME/skills/se-craft`）。核对时应看到源码、ZIP 和 Codex 三组比较均为「一致」。打开新的 Codex 会话，输入 `$se-craft` 并描述任务。

**已有安装时**，安装器会拒绝覆盖。先检查本地修改，把旧版整个 `se-craft` 目录移到技能目录之外备份，再从目标版本源码目录执行安装和核对命令。

### ChatGPT

1. 下载 [se-craft-0.3.0.zip](https://github.com/mrkoi-is/se-craft/releases/download/v0.3.0/se-craft-0.3.0.zip)，保持压缩状态。GitHub 自动生成的 `Source code (zip)` 是整个源码仓库。
2. 在已开放 Skills 的工作区，进入 **Plugins → Skills → Add → Upload from your computer**，选择技能 ZIP 并完成安装。参见 [ChatGPT 官方说明](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)。
3. 在对话中提供代码、补丁或相关文件，请 ChatGPT 使用 `se-craft` 审查。只能看到片段时，审查范围限于已提供的内容。

### Antigravity

克隆仓库并将 `plugin/` 软链到插件目录（插件直接读取源码，请保留克隆目录）：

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

列表中应显示 `se-craft (enabled, 0.3.0)` 和 3 个技能（`se-review`、`se-design`、`se-refactor`）。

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

[查看 v0.3.0 发布说明](https://github.com/mrkoi-is/se-craft/releases/tag/v0.3.0) · [变更记录](CHANGELOG.md) · [行为评测](evals/RESULTS.md) · [参考来源与许可说明](NOTICE.md) · [MIT 许可证](LICENSE)

将 ZIP 和同版本 JSON 下载到同一目录，可用以下命令核对安装包：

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

运行 `python3 scripts/build_skill.py --check`。命令在临时目录构建，通过相对路径、文件类型和 SHA-256 比较当前运行文件、同版本 ZIP 与 Codex 安装副本，分别显示三组差异。内容全相同返回 `0`，有差异、缺失或不可判定返回 `1`。

另报两项独立诊断（不影响上述退出码）：

- `dist/se-craft-<版本>.json` 记录 `schema`（1）、`version`、最终 ZIP 的 `sha256`、构建时的完整 `commit` 和 `dirty`。
- 检查 Antigravity 的 `~/.gemini/config/plugins/se-craft` 是否指向本仓 `plugin/`，不会修改链接。

</details>

<details>
<summary>从源码构建、同步发布目录与维护上游</summary>

```sh
python3 scripts/build_skill.py --sync-skills
python3 scripts/validate.py
python3 -m unittest discover -s scripts
python3 scripts/build_skill.py
```

- 单一真源：编辑[原插件](plugin/README.md)、[独立入口模板](codex/SKILL.md.in)或[界面配置](codex/agents/openai.yaml)。版本号来自 [plugin.json](plugin/plugin.json)。
- `build_skill.py --sync-skills` 会同步生成仓库内的 `skills/se-craft/`（供 `npx skills add` 与 Claude Code 直接消费），`validate.py` 会拦截任何漂移。
- 按[用例说明](evals/README.md)复测变更部分。查看[评测结果](evals/RESULTS.md)、[审计报告](reports/audit-0.2.0.md)和[版本记录](CHANGELOG.md)。
- 上游跟踪命令为 `python3 scripts/upstream_sync.py check --diff`，详见[迭代流程](.agents/skills/upstream-iteration/SKILL.md)、[跟踪基线](upstream/sources.json)和[采纳记录](upstream/ADOPTION.md)。

</details>

## 许可证

[MIT](LICENSE) © 2026 mrkoi-is。参考来源与致谢见 [NOTICE.md](NOTICE.md)。
