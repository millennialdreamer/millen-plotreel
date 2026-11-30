# Security / 安全

## Reporting / 怎么报

Please report security problems privately through GitHub's "Report a vulnerability" button on the repository's Security tab. Do not open a public issue for them.

安全问题请走仓库 Security 页的「Report a vulnerability」私下报，不要开公开 issue。写清跑了什么、在什么系统上、看到什么、本来应该是什么。

## What counts / 算安全问题的

- A beat sheet, production plan, script file, subtitle file or file name that makes a program run a command, or read, write or delete a file, outside what the documentation says.
- A model answer (`--答` / `--answer` file, or the output of your model command) that does the same.
- Anything under `local/` ending up in a commit, an output file or an error message.

## What the programs do on your machine / 程序在你机器上做什么

- They run `ffmpeg` and `ffprobe` on the video files you name.
- They write into the output path you give with `--出` / `--out`. `fit.py` with footage replaces the `frames/` folder inside that output directory; `teardown.py` replaces the `<output>.frames/` folder next to its output file. Point them at a directory of their own.
- They contact no network and call no model by themselves. If you set `PLOTREEL_LLM_CMD` (or `模型命令` in `local/local.json`), they run that command through the shell and send it the prompt on standard input. Only set it to a command you trust.

## Supported versions / 支持的版本

Only the latest version on the default branch.
