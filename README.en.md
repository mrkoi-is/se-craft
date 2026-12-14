# SE Craft

[简体中文](README.md) · **English**

[![Latest release](https://img.shields.io/github/v/release/mrkoi-is/se-craft?logo=github&label=Release&color=2563eb)](https://github.com/mrkoi-is/se-craft/releases/latest)
[![Build with Python 3.9 or later](https://img.shields.io/badge/Python-3.9%2B-3776ab?logo=python&logoColor=white)](#installation)
[![Codex setup](https://img.shields.io/badge/Codex-24292f)](#codex)
[![ChatGPT setup](https://img.shields.io/badge/ChatGPT-087f68)](#chatgpt)
[![Antigravity setup](https://img.shields.io/badge/Antigravity-6554c0)](#antigravity)

SE Craft gives Codex, ChatGPT, and Antigravity a set of software engineering skills. Review a change before you commit, compare designs before you implement them, or refactor code with tests that check for changes in behavior.

**[Download v0.3.0](https://github.com/mrkoi-is/se-craft/releases/download/v0.3.0/se-craft-0.3.0.zip)** · [Build record and SHA-256](https://github.com/mrkoi-is/se-craft/releases/download/v0.3.0/se-craft-0.3.0.json) · [Latest release](https://github.com/mrkoi-is/se-craft/releases/latest) · [All releases](https://github.com/mrkoi-is/se-craft/releases)

## What you can do

| Task | What SE Craft checks | What you get |
| --- | --- | --- |
| **Review code or a pull request** | Checks the working tree, staged changes, or target commit against the requirements. Looks for boundary errors, failure paths, and entry points the change missed. | A read-only report with file locations, triggers, impact, and ways to verify each finding. |
| **Review architecture** | Follows a real operation through state updates, resource cleanup, and external side effects. | A trace of the calls that cause the problem and a focused recommendation. |
| **Compare designs** | Walks each option through the same success, failure, and retry scenarios. Identifies who owns state and who handles recovery. | A recommendation, the conditions that would change it, or a draft architecture decision record (ADR). |
| **Refactor code** | Runs tests against the original implementation, makes small changes, and reruns the same tests. | Code changes, commands, and before-and-after results. If a reliable baseline is unavailable, the implementation stays untouched. |

The workflows apply across languages. SE Craft also loads [Flutter and Dart](plugin/references/stacks/flutter-dart.md) and [Android and Kotlin](plugin/references/stacks/android-kotlin.md) guidance when relevant.

## Installation

| Platform | Installation method | How to invoke it |
| --- | --- | --- |
| [Codex](#codex) | Install a standalone copy from a tagged release | `$se-craft` |
| [ChatGPT](#chatgpt) | Upload the skill ZIP from GitHub Releases | `se-craft` |
| [Antigravity](#antigravity) | Link the repository's `plugin/` directory into the plugin directory | `se-review`, `se-design`, `se-refactor` |

The commands below work on macOS and Linux. Cloning the repository requires Git. Building and verifying a local installation also require Python 3.9 or later. The scripts use only the Python standard library.

### Codex

For a fresh installation of v0.3.0, run these commands in order.

```sh
git clone --branch v0.3.0 --depth 1 https://github.com/mrkoi-is/se-craft.git
cd se-craft
python3 scripts/build_skill.py --install
python3 scripts/build_skill.py --check
```

The installer writes to `~/.codex/skills/se-craft` by default. If you set `CODEX_HOME`, it uses `$CODEX_HOME/skills/se-craft`. The check prints three comparisons in Chinese. Look for `一致` (match) on all three lines. Open a new Codex session and type `$se-craft` followed by your task.

**Upgrading an existing installation?** The installer refuses to overwrite it. Check for local edits, then move the entire installed `se-craft` directory outside the skills directory as a backup. Run the install and check commands from a checkout of the version you want.

### ChatGPT

1. Download [se-craft-0.3.0.zip](https://github.com/mrkoi-is/se-craft/releases/download/v0.3.0/se-craft-0.3.0.zip) and leave it compressed. GitHub's separate `Source code (zip)` contains the full repository.
2. In a workspace with Skills enabled, open **Plugins → Skills → Add → Upload from your computer**. Select the skill ZIP and finish the installation. See [Skills in ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt).
3. Share the relevant files, patch, or code and ask ChatGPT to review them using `se-craft`. If you share only a snippet, the review covers only that snippet.

### Antigravity

If you already cloned the repository, start at the `plugins=` line from the repository root. You can skip the Codex installer.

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

If the destination already exists, the commands show its location and leave it intact. Check that `agy plugin list` shows `se-craft (enabled, 0.3.0)` with three skills. Keep the checkout in place because Antigravity reads the plugin directly from it.

## Examples

Use these prompts in Codex. For Antigravity, replace `$se-craft` with the native skill name in each heading. Most bundled guides and CLI messages are in Chinese. You can ask the assistant to reply in English.

### Review staged changes · `se-review`

> Use $se-craft to review only my staged changes without editing files. Check the free shipping rule in SPEC.md for orders of 100 or more. Report only issues introduced by these changes and include an input that reproduces each one.

If the code and its test both use `amount > 100`, the test can pass while an order of exactly 100 still incurs a shipping fee. A useful review identifies that case and suggests independent expectations for 99, 100, and 101.

### Trace a workflow · `se-review`

> Use $se-craft scope=macro to trace how a ticket is closed from the list and detail views. Who updates the ticket and who sends the notification? Check whether using both views in sequence can send two notifications. Report findings only.

### Compare designs · `se-design`

> Use $se-craft to compare two search designs. Requests cannot be canceled. Only the latest query may display results or an error. Draft an ADR and explain how to test out-of-order responses and responses that arrive after the user leaves the page.

### Refactor with tests · `se-refactor`

> Use $se-craft to simplify the nested branches in price.py. Add tests and run them against the original code first. Preserve discount rounding, exceptions, and logging. Rerun the same tests after the change and show the commands and results.

## Releases and verification

[v0.3.0 release notes](https://github.com/mrkoi-is/se-craft/releases/tag/v0.3.0) · [Changelog](CHANGELOG.md) · [Evaluation results](evals/RESULTS.md) · [Sources and licensing notes](NOTICE.md)

Download the ZIP and JSON for the same version into one directory. Run this command there to compare the ZIP's SHA-256 digest with the build record. It exits with an error if they differ.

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

Run `python3 scripts/build_skill.py --check` from the repository root. It builds a temporary copy and compares the source build, the ZIP for that version, and the Codex installation in pairs. It compares relative paths, file types, and SHA-256 digests. Exit code 0 means all three match. Exit code 1 means a difference, a missing file, or an inconclusive check. Run `--check` separately from `--install`. The check leaves the installation and artifacts untouched and makes no network requests.

Starting with v0.3.0, the command also reports two diagnostics that do not affect the file comparison exit code.

- **Build record.** The file `dist/se-craft-<version>.json` stores the format version (`schema`, currently 1), skill `version`, ZIP `sha256`, full Git `commit`, and whether the working tree had changes (`dirty`). The last two fields are `null` when Git information is unavailable. Treat the source commit as unknown if the record is missing, invalid, older than the ZIP, uses an unknown schema, or has a mismatched digest. Even a matching unsigned record cannot uniquely identify a commit. Documentation-only changes can produce identical ZIPs.
- **Antigravity link.** The expected link is `~/.gemini/config/plugins/se-craft`, pointing to this checkout's `plugin/` directory. The check reports a different destination, broken or missing links, and regular directories. It leaves the link untouched. Use `agy plugin list` to verify that the host loaded the plugin.

The installer checks the destination before staging the installation and ZIP. It refuses existing paths, including dangling symlinks, and leaves the previous ZIP intact. If the installation succeeds but the ZIP update fails, the new installation stays in place. Use `--check` to confirm that the source still matches the installation, then run `python3 scripts/build_skill.py` to rebuild the ZIP from the current source.

If writing the build record fails after the ZIP is saved, the command exits with an error and keeps the ZIP and installation. Resolve the write error and rebuild from the same source. The check command does not regenerate records, fetch remotes, or determine whether your checkout is up to date.

</details>

<details>
<summary>Build from source, run tests, and track upstream projects</summary>

Run these commands from the repository root. The build writes the ZIP and JSON to `dist/` and leaves the global installation untouched.

```sh
python3 scripts/validate.py
python3 -m unittest discover -s scripts
python3 scripts/build_skill.py
```

Build inputs must be regular files inside the source tree. Keep input files and their parent directories free of symlinks. Skill headers support single-line strings and optional `metadata` fields indented by two spaces. Double-quote ambiguous values, such as strings containing a colon followed by a space. The validator supports the subset of YAML used in this repository.

- Edit the [native plugin](plugin/README.md), [standalone entry template](codex/SKILL.md.in), or [interface configuration](codex/agents/openai.yaml). The version comes from [plugin.json](plugin/plugin.json). The build rewrites local links so the guides share one source.
- Follow the [evaluation instructions](evals/README.md) for affected cases. See the [results](evals/RESULTS.md), [audit](reports/audit-0.2.0.md), and [changelog](CHANGELOG.md).
- Run `python3 scripts/upstream_sync.py check` to query branch heads. Add `--diff` to compare commits and net changes in watched paths against the reviewed baseline and sample changes elsewhere. Both modes accept `--only mattpocock/skills` and save [separate reports](reports/upstream/).
- Follow the [review workflow](.agents/skills/upstream-iteration/SKILL.md) and read the source at the exact commit under review. See the [assessment](reports/upstream/2026-12-14-review.md). Run `python3 scripts/upstream_sync.py pin <source> --sha <full-reviewed-commit>` to update the [baseline](upstream/sources.json). Document adopted ideas in the [adoption log](upstream/ADOPTION.md).
- The latest successful diff snapshot must match the source, branch, paths, full commit, and report. Repeat failed checks. Specify each commit explicitly for first reviews, scope changes, branch rewinds, or divergent histories. Use `pin --all` only after reviewing every source and confirming unchanged scope and valid snapshots.

</details>
