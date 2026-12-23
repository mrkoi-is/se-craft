# SE Craft

**English** · [简体中文](README.zh-CN.md)

[![Latest release](https://img.shields.io/github/v/release/mrkoi-is/se-craft?logo=github&label=Release&color=2563eb)](https://github.com/mrkoi-is/se-craft/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-16a34a)](LICENSE)
[![skills.sh](https://img.shields.io/badge/skills.sh-npx%20skills%20add-111827)](#quick-install)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-d97757)](#claude-code)
[![Codex](https://img.shields.io/badge/Codex-24292f)](#codex)
[![Cursor](https://img.shields.io/badge/Cursor-1f2937)](#universal-install-skills-cli)
[![ChatGPT](https://img.shields.io/badge/ChatGPT-087f68)](#chatgpt)
[![Antigravity](https://img.shields.io/badge/Antigravity-6554c0)](#antigravity)

**Agent Skills (`SKILL.md`) for Claude Code, Codex, Cursor, ChatGPT, and Antigravity** — perform strict read-only code and PR reviews, compare architecture trade-offs with draft ADRs, and execute test-gated behavior-preserving refactoring. Ships with progressive-disclosure reference capsules for **Flutter/Dart** and **Android/Kotlin**.

> **[Download v0.3.0 Skill ZIP](https://github.com/mrkoi-is/se-craft/releases/download/v0.3.0/se-craft-0.3.0.zip)** · [Build record & SHA-256](https://github.com/mrkoi-is/se-craft/releases/download/v0.3.0/se-craft-0.3.0.json) · [Evaluation Results (14 blind evals, 0 false positives)](evals/RESULTS.md)

## Quick Install

### Universal install (`skills.sh` — 25+ agents including Claude Code, Codex, Cursor, Copilot, Windsurf, Gemini CLI)

```sh
npx skills add mrkoi-is/se-craft
```

### Claude Code Plugin Marketplace

```text
/plugin install se-craft --marketplace mrkoi-is/se-craft
```

On older Claude Code releases, add the marketplace first:

```text
/plugin marketplace add mrkoi-is/se-craft
/plugin install se-craft
```

## Why SE Craft

Most code-review prompts dump huge checklists into context and drown engineers in style nits and false alarms. SE Craft is built around evidence, restraint, and reproducible verification:

- **14 blind evals, 0 false positives** across review, architecture design, refactoring, Flutter/Dart, and Android/Kotlin cases ([see full results](evals/RESULTS.md)).
- **Strict read-only Git review**: uses `git --no-optional-locks diff --no-ext-diff --no-textconv` and `git --no-optional-locks status`, verified with probes not to alter working files, symlinks, staged entries, index bytes, or trigger `textconv` filters.
- **Test-gated refactoring**: characterization tests run against the original implementation before editing; if no reliable baseline exists, SE Craft stops and preserves the code.
- **Progressive disclosure**: tiny 16–36 line entrypoints load only the needed reference capsule on demand — zero always-on global rules.
- **Production mobile stack capsules**: catches Flutter/Dart async gaps, `mounted` checks, Riverpod 3 `ref.mounted`, and `unawaited` error escape, plus Android/Kotlin coroutine `CancellationException` swallowing, `repeatOnLifecycle`, and `goAsync` pitfalls.

## Core Capabilities

| Task | What SE Craft checks | What you get |
| --- | --- | --- |
| **Review code or a PR** (`se-review`) | Distinguishes working tree, staged changes, and target commits. Checks requirements, edge cases, failure paths, and missed entry points. | A read-only report with file locations, triggering inputs, impact, and verification steps. No fabricated scores. |
| **Review architecture** (`scope=macro`) | Follows a real operation through state ownership, resource cleanup, and external side effects. | Call-path trace explaining the root cause and a minimal recommended fix. |
| **Compare designs** (`se-design`) | Evaluates at least two options across the same success, failure, and retry scenarios; defines who owns state and recovery. | A recommendation, falsifying conditions, or a draft Architecture Decision Record (ADR). |
| **Refactor safely** (`se-refactor`) | Runs characterization tests on the original code, applies small changes, and reruns the same test suite. | Code changes, reproducible commands, and before/after results — or a safe stop if blocked. |

Core workflows are language-agnostic, with on-demand capsules for [Flutter / Dart](plugin/references/stacks/flutter-dart.md) and [Android / Kotlin](plugin/references/stacks/android-kotlin.md).

## Installation by Platform

| Platform | Method | How to invoke |
| --- | --- | --- |
| [Claude Code / Cursor / 25+ agents](#universal-install-skills-cli) | `npx skills add mrkoi-is/se-craft` | `se-craft` |
| [Claude Code Plugin](#claude-code) | `/plugin install se-craft --marketplace mrkoi-is/se-craft` | `/se-craft:se-craft` |
| [Codex](#codex) | `npx skills add` or build from tagged source (`--install`) | `$se-craft` |
| [ChatGPT](#chatgpt) | Upload `se-craft-0.3.0.zip` from Releases | `se-craft` |
| [Antigravity](#antigravity) | Symlink `plugin/` into `~/.gemini/config/plugins/` | `se-review`, `se-design`, `se-refactor` |

### Universal Install (`skills` CLI)

Works with Claude Code, Codex, Cursor, Windsurf, GitHub Copilot, Gemini CLI, Cline, Roo Code, and more via the open [Agent Skills (`SKILL.md`)](https://skills.sh) standard:

```sh
npx skills add mrkoi-is/se-craft
```

### Claude Code

Install directly from this repository's plugin marketplace manifest (`.claude-plugin/marketplace.json`):

```text
/plugin install se-craft --marketplace mrkoi-is/se-craft
```

If your Claude Code version does not support the one-step flag:

```text
/plugin marketplace add mrkoi-is/se-craft
/plugin install se-craft
```

### Codex

Use `npx skills add mrkoi-is/se-craft` for the fastest setup, or install a reproducible copy from the tagged release (requires Git and Python 3.9+, standard library only):

```sh
git clone --branch v0.3.0 --depth 1 https://github.com/mrkoi-is/se-craft.git
cd se-craft
python3 scripts/build_skill.py --install
python3 scripts/build_skill.py --check
```

The installer writes to `~/.codex/skills/se-craft` by default (or `$CODEX_HOME/skills/se-craft`). Confirm all three comparisons in `--check` match (`一致`). Open a new Codex session and invoke `$se-craft`.

**Upgrading an existing installation?** The installer refuses to overwrite it. Check for local edits, move the existing `se-craft` folder outside the skills directory as a backup, then run `--install` and `--check` from the target release.

### ChatGPT

1. Download [se-craft-0.3.0.zip](https://github.com/mrkoi-is/se-craft/releases/download/v0.3.0/se-craft-0.3.0.zip) and keep it zipped (do not use GitHub's `Source code (zip)`).
2. In a workspace with Skills enabled, go to **Plugins → Skills → Add → Upload from your computer** and select the ZIP. See [Skills in ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt).
3. Share relevant files, patches, or snippets and ask ChatGPT to use `se-craft`.

### Antigravity

Clone the repository and link `plugin/` directly into your plugins directory (requires keeping the checkout in place):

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

Confirm `agy plugin list` reports `se-craft (enabled, 0.3.0)` with 3 skills (`se-review`, `se-design`, `se-refactor`).

## Usage Examples

> **Language note:** The bundled reference guides and CLI messages are currently written in Simplified Chinese, while skill entry metadata is bilingual. Modern coding agents follow them accurately and reply in English whenever you prompt in English.

**Review staged changes (`se-review`)**

> Use $se-craft to review only my staged changes without editing files. Check the free shipping rule in SPEC.md for orders of 100 or more. Report only issues introduced by these changes and include an input that reproduces each one.

If both the implementation and test use `amount > 100`, the test passes while an order of exactly 100 still pays shipping. SE Craft catches that boundary mismatch and recommends independent expectations for 99, 100, and 101.

**Trace an architecture workflow (`se-review` `scope=macro`)**

> Use $se-craft scope=macro to trace how a ticket is closed from the list and detail views. Who updates the ticket and who sends the notification? Check whether using both views in sequence can send two notifications. Report findings only.

**Compare designs & draft an ADR (`se-design`)**

> Use $se-craft to compare two search designs. Requests cannot be canceled. Only the latest query may display results or an error. Draft an ADR and explain how to test out-of-order responses and responses that arrive after the user leaves the page.

**Refactor under test protection (`se-refactor`)**

> Use $se-craft to simplify the nested branches in price.py. Add tests and run them against the original code first. Preserve discount rounding, exceptions, and logging. Rerun the same tests after the change and show the commands and results.

## Releases & Verification

[v0.3.0 Release Notes](https://github.com/mrkoi-is/se-craft/releases/tag/v0.3.0) · [Changelog](CHANGELOG.md) · [Evaluation Results](evals/RESULTS.md) · [Sources & Licensing Notes](NOTICE.md) · [MIT License](LICENSE)

Download both `se-craft-0.3.0.zip` and `se-craft-0.3.0.json` into the same directory to verify the SHA-256 checksum:

```sh
python3 - <<'PY'
import hashlib, json
from pathlib import Path

package = Path("se-craft-0.3.0.zip")
record = json.loads(package.with_suffix(".json").read_text(encoding="utf-8"))
if hashlib.sha256(package.read_bytes()).hexdigest() != record["sha256"]:
    raise SystemExit("SHA-256 mismatch. Check the downloaded files.")
print("SHA-256 verified", record["version"], record["commit"])
PY
```

<details>
<summary>Local checks, build records, and recovery</summary>

Run `python3 scripts/build_skill.py --check` from the repository root. It builds a temporary copy and compares the source build, the ZIP for that version, and the Codex installation in pairs by relative path, file type, and SHA-256 digest. Exit code `0` means all three match; `1` means a difference, missing file, or inconclusive check.

Two extra diagnostics are reported without changing the exit code:

- **Build record (`dist/se-craft-<version>.json`)**: records `schema` (1), `version`, ZIP `sha256`, full Git `commit`, and `dirty`. Treat the source commit as unknown if missing, invalid, older than the ZIP, or mismatched.
- **Antigravity link**: checks `~/.gemini/config/plugins/se-craft` points to this checkout's `plugin/`. It never modifies the link.

</details>

<details>
<summary>Build from source, sync published skills, and track upstream</summary>

```sh
python3 scripts/build_skill.py --sync-skills
python3 scripts/validate.py
python3 -m unittest discover -s scripts
python3 scripts/build_skill.py
```

- Single source of truth: edit [native plugin](plugin/README.md), [standalone entry template](codex/SKILL.md.in), or [UI config](codex/agents/openai.yaml). Version comes from [plugin.json](plugin/plugin.json).
- `build_skill.py --sync-skills` regenerates the committed self-contained `skills/se-craft/` directory used by `npx skills add` and Claude Code. `validate.py` fails on any drift between source and `skills/se-craft/`.
- Follow the [evaluation instructions](evals/README.md) when modifying rules. See [results](evals/RESULTS.md), [audit](reports/audit-0.2.0.md), and [changelog](CHANGELOG.md).
- Track upstream skill projects with `python3 scripts/upstream_sync.py check --diff`, documented in [upstream-iteration](.agents/skills/upstream-iteration/SKILL.md), [sources.json](upstream/sources.json), and [ADOPTION.md](upstream/ADOPTION.md).

</details>

## License

[MIT](LICENSE) © 2026 mrkoi-is. Reference sources and attributions are listed in [NOTICE.md](NOTICE.md).
