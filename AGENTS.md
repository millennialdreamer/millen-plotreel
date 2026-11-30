# Guide for agents

This file tells an AI agent how to install millen-plotreel and how to change it without breaking it.

## What this repo is

One agent skill. `SKILL.md` at the repo root is what the agent reads when it works on a story. `scripts/` holds small Python programs (standard library only), `data/structures/` holds the structure database (one JSON file per entry), `docs/STRUCTURES.md` is generated from it, and `examples/veranda-rain/` is a complete worked run.

The skill's documents, the data and the program output are in Chinese. Flag names have English aliases (`--seconds`, `--type`, `--out` …); flag values and JSON keys are Chinese. Run the programs as written and tell the user what they printed, in the user's language.

## Installing it for a user

1. Put the repo where the user's agent loads skills from. For Claude Code that is `~/.claude/skills/millen-plotreel`; for Codex it is `~/.agents/skills/millen-plotreel`. Install the whole folder, not only `SKILL.md`: the programs and the data must sit next to it.
2. Python 3.9 or newer. Nothing to `pip install`. `ffmpeg` and `ffprobe` on `PATH` are needed only for footage, `roughcut`, `verify` and `teardown`.
3. Run `python3 scripts/selftest.py` in the skill folder. It needs no network and no model, and ends with `全过` ("all passed") when the install works.
4. Do not set `PLOTREEL_LLM_CMD` for the user. Without it the programs write their questions to a file and the agent hands them to a sub-agent with no context; with it, they call whatever command the user configured.

## Key files

- `SKILL.md`: the rules and the order of the steps.
- `scripts/fit.py`: the entry point (an idea, a script, or a folder of footage).
- `scripts/common.py`: shared code, the controlled vocabularies, and the optional local config (`local/local.json`, environment variables `PLOTREEL_LLM_CMD`, `PLOTREEL_RISKS`).
- `data/structures/*.json`: the database. `scripts/build.py` checks every entry and regenerates `docs/STRUCTURES.md`; never edit that file by hand.
- `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json`: let Claude Code install the repo as a plugin. `skills` points at the repo root.
- `CHANGELOG.md`: release notes, newest first.

## Rules for changes

- Standard library only. Video work goes through `ffmpeg` and `ffprobe`; add no third-party package.
- Every new check needs a test in `scripts/selftest.py` that shows it catches the problem.
- Every check that can fail must leave a way past it with a written reason. The tool reminds; it does not force every film into one shape.
- Messages say in plain words what went wrong and what to do next. No stack traces for user mistakes.
- `local/` is git-ignored and belongs to whoever uses the copy. Public code reads it only through `local/local.json` and the environment variables above.
- Keep the version the same in `.claude-plugin/plugin.json` and the first versioned `CHANGELOG.md` heading (an "Unreleased" section may sit above it).
- Do not write that a film was judged good. The programs check form and numbers; a person watches.

## Checks before publishing

```bash
python3 scripts/build.py
python3 scripts/selftest.py
claude plugin validate .
git status --porcelain        # the checks must leave nothing behind
```
