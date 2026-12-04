# Guide for agents

This file tells an AI agent how to install millen-plotreel and how to change it without breaking it.

## What this repo is

One agent skill. `SKILL.md` at the repo root is what the agent reads when it works on a story; it gives the order of the steps and links to `references/`, one page per step with its full rules. `scripts/` holds small Python programs (standard library only), `data/structures/` holds the structure library (one JSON file per entry, English) and `data/zh/structures/` the same in Chinese; `docs/STRUCTURES.md` and `docs/STRUCTURES.zh.md` are generated from them; `examples/` holds worked runs; `zh/` and `ja/` hold the Chinese and Japanese documents.

English is the default. For a user working in Chinese, add `--lang zh` to every command (or set `PLOTREEL_LANG=zh`): messages, questions for sub-agents and written files become Chinese. Files and flag values are accepted in either language. For other languages, run in English and relay the results in the user's language.

## Installing it for a user

1. Put the repo where the user's agent loads skills from. For Claude Code that is `~/.claude/skills/millen-plotreel`; for Codex it is `~/.agents/skills/millen-plotreel`. Install the whole folder, not only `SKILL.md`: the programs and the data must sit next to it.
2. Python 3.9 or newer. Nothing to `pip install`. `ffmpeg` and `ffprobe` on `PATH` are needed only for fitting footage, `footage`, `roughcut`, `export`, `verify` and `teardown`.
3. Run `python3 scripts/selftest.py` in the skill folder. It needs no network and no model, and ends with `All passed` when the install works.
4. Do not set `PLOTREEL_LLM_CMD` for the user. Without it the programs write their questions to a file and the agent hands them to a sub-agent with no context; with it, they call whatever command the user configured.

## Key files

- `SKILL.md`: the order of the steps and which program to run when. `references/*.md`: the full rules of each step, linked from `SKILL.md` (Chinese `zh/references/*.zh.md`, Japanese `ja/references/*.ja.md`). `scripts/check_docs.py` checks that the three languages match and that every page is linked.
- `scripts/fit.py`: the entry point (an idea, a script, or a folder of footage).
- `scripts/common.py`: shared code: language, reading and writing files in either language, the optional local config (`local/local.json`, environment variables `PLOTREEL_LLM_CMD`, `PLOTREEL_RISKS`, `PLOTREEL_LANG`), measuring video.
- `scripts/terms.json`: every field name and fixed value, Chinese → English. `scripts/messages.json`: every sentence the programs print, in English and Chinese.
- `data/structures/*.json` (English) and `data/zh/structures/*.json` (Chinese): the library. `scripts/build.py` checks both and that they agree, and regenerates `docs/STRUCTURES.md` and `docs/STRUCTURES.zh.md`; never edit those by hand.
- `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`: let Claude Code install the repo as a plugin. `skills` points at the repo root.
- `CHANGELOG.md`: release notes, newest first.

## Rules for changes

- Standard library only.
- English first: change the English document or data, then `zh/` or `data/zh/`. A sentence the programs print lives in `scripts/messages.json` in both languages with the same placeholders; no Chinese text or full-width punctuation in the code. Field names and fixed values inside the code are the English ones from `scripts/terms.json`. Video work goes through `ffmpeg` and `ffprobe`; add no third-party package.
- Every new check needs a test in `scripts/selftest.py` that shows it catches the problem.
- Every check that can fail must leave a way past it with a written reason. The tool reminds; it does not force every film into one shape.
- Messages say in plain words what went wrong and what to do next. No stack traces for user mistakes.
- `local/` is git-ignored and belongs to whoever uses the copy. Public code reads it only through `local/local.json` and the environment variables above.
- Keep the version the same in `.claude-plugin/plugin.json` and the first versioned `CHANGELOG.md` heading (an "Unreleased" section may sit above it).
- Do not write that a film was judged good. The programs check form and numbers; a person watches.

## Checks before publishing

```bash
python3 scripts/build.py
python3 scripts/check_docs.py
python3 scripts/selftest.py
claude plugin validate .
git status --porcelain        # the checks must leave nothing behind
```
