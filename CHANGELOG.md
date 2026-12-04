# Changelog

## Unreleased

- **Commands the programs print work from any folder.** A suggested next step such as `python3 fit.py …` now names the script's full path when you are not inside `scripts/`.
- **The recording is found again.** `narrate.py --recording` stores the recording relative to the narration sheet, so a later separate `--plan` run hands roughcut a path that exists, not a bare file name.
- **Accurate count.** Automatic fitting picks from the 52 skeletons among the 90 core entries (add-ons and archetypes are chosen by hand); SKILL and READMEs said "90 used for automatic fitting".
- SKILL examples use full paths for recordings, maps, finished films and reference films, since the programs run from `scripts/`.
- `PLOTREEL_LOCAL_FILE` is read by every program (it was only read by `narrate.py`) and documented: keep your settings outside the skill folder when a plugin update replaces it.
- The self-test checks that each SKILL description stays within 1024 characters; the English one is now shorter.

## 0.2.3 (2026-12-04)

**Sources: no more links to unauthorised full-text copies.** Some entries cited copyrighted books and papers through full-text PDFs on course servers, personal portfolios and file-sharing sites. Each now points to the publisher's page (or the article's DOI, or the author's own page), in English and Chinese alike: Murch, *In the Blink of an Eye* (Silman-James Press, 21 entries); Reisz and Millar, *The Technique of Film Editing* (Routledge, 14 entries); Vogler, *The Writer's Journey* (Michael Wiese Productions; the link went to his 1985 memo while the title named the book); Bordwell, *The Way Hollywood Tells It* (University of California Press) and "Intensified Continuity" (Film Quarterly, DOI); Swain, *Techniques of the Selling Writer* (University of Oklahoma Press); Tarkovsky, *Sculpting in Time* and Propp, *Morphology of the Folktale* (University of Texas Press); Fink, *Dramatic Story Structure* (Routledge); McKee, *Story* (the author's site); Bell, *How to Write Best-Selling Fiction* (The Great Courses); Kennedy, *The Ultimate Sales Letter* (Simon & Schuster); Garrett's trailer article (Filmmaker Magazine); Klarer on *Sunset Boulevard* (Word & Image, DOI). F2's two *The Black Hole* scenes now cite the FILTA study pack instead of a textbook sample. Titles that said "excerpt" or "reprint" were corrected. `docs/STRUCTURES.md` and `docs/STRUCTURES.zh.md` rebuilt.

**Answer files stay out of the skill folder.** The programs run from `scripts/`, so a bare `--answer answer.json` was read from there, and an answer saved in the `--out` folder gave "Cannot read answer.json". Now a relative answer (or verdict) path that is not in the current folder is looked for in the run's folder: `--out` for `fit.py`, the folder of `--out` for `teardown.py`, the sheet's folder for `blindread.py`, `--frames` for `verify.py`; if it is still missing, the message says where it looked. The printed next commands name the answer and verdict files inside that folder. `SKILL.md`, the reference pages for fit, beat sheet, teardown and verify, and the READMEs (with their Chinese and Japanese copies) use full paths. The self-test has four new checks.

**Changelog.** The heading is English, and the Chinese-only 0.2.0-pre notes have a one-line English summary.

## 0.2.2 (2026-12-04)

**Method first.** `SKILL.md` (and its Chinese and Japanese copies) opens with "The method (by hand or in any tool)": seven rules that are the core of the skill and work with a pen or any editor; the library is plain JSON and the scripts are optional automatic checks. A new section, "Make it yours", says where to change things: fixed values in `scripts/terms.json`, thresholds by flag, speaking rates in `data/narration.json` and `--rate` / `--save-rate`, your own structure entry (then `build.py`), `PLOTREEL_RISKS`, and an outside model through `PLOTREEL_LLM_CMD` or `local/local.json`. The routes are listed voiceover and code-animation explainers first, then editing real footage, then short films and AI clips; the footage section now comes before the plan. The front-matter descriptions (and the plugin and marketplace descriptions) lead with voiceover explainers, code-animation and screen-recording explainers and editing, and the Chinese one is now as complete as the English. Where the 151 structures are counted, the docs say that automatic fitting uses the 90 core entries (`A`–`H`, `X`) and the 61 `N…` entries are extras for manual use. The line pointing agents to a private notes file in `local/` is gone. The READMEs gain a "try it in 30 seconds" pair of commands that run from the repository root with no setup. `.github/dependabot.yml` keeps the GitHub Actions up to date, weekly.

**Script fixes** (already committed after 0.2.1):
- `verify.py` treats a dip to black as a soft join like a dissolve (the rough cut renders it as a fade, so no hard cut is there to find); planned dissolves and dips end the "longest stretch without a cut"; relative footage paths are read from the plan's folder; a missing `seconds`, `beat`, `cut_in` or `shot_no` gets a default instead of a traceback.
- `export.py` shortens dissolves and sound leads to the footage handle there is (or makes them cuts) and says so, so no source timecode falls before the clip; an in point outside the clip exits 1, an out point past it warns. In the EDL, source timecode is at each clip's own frame rate (FCPXML stays the reliable format for mixed rates or drop-frame footage), clips without sound get no audio events, event numbers stay three digits past 999, and `--out` with any extension is stripped.
- Usage errors in every script exit 1 instead of 2, so 2 keeps meaning "waiting for an answer".
- One shared shot check (start and end present, end after start) in `roughcut.py`, `export.py` and `verify.py`, with clear messages.
- `roughcut.py`: the frame rate follows the footage (the first clip), `--fps` overrides it, 30 as a fallback; one ffprobe per clip; one reused-footage line per clip.
- Narration timing: a number in Chinese counts the syllables it is read with (years and codes digit by digit, capped).
- Dead code removed in `roughcut.py`, `beats.py`, `pick.py` and `footage.py`; the self-test has a regression section for all of the above.

**Small fixes.** A missing blank line in the 0.2.0 notes below, between "Licence" and "Narration timed from the recording".

## 0.2.1 (2026-12-04)

**SKILL.md split into reference pages.** `SKILL.md` was 32 KB and all of it was read every time the skill triggered. It now holds what the skill does, the order of the steps, which program to run when, and a link per step (14 KB). The full rules of each step moved unchanged to `references/`: `fit`, `beat-sheet` (reading the entries, filling the sheet, check and blind read), `narration`, `plan`, `footage`, `roughcut` (music, ducking, voiceover, snapping, loudness and its sources), `export`, `verify`, `teardown`, `values` (fixed values) and `limits`. The same split in Chinese (`zh/references/*.zh.md`) and Japanese (`ja/references/*.ja.md`); `zh/SKILL.zh.md` and `ja/SKILL.ja.md` shrank the same way. `scripts/check_docs.py` also compares the reference pages across the three languages, and fails when a page is not linked from the SKILL file of its language or a relative link points nowhere; the self-test shows it catches both.

**Source of N33 (MrBeast minute windows).** The entry cited a copy of the leaked team handbook on a third-party file host. It now cites press coverage of the handbook: GIGAZINE (2024-09-17) for the minute plan, Fortune (2024-09-26) for where the handbook came from, OMR (2024-09-19) for the usual practice. The beats say only what that coverage reports: the content proper starts at about one minute, re-hooks at about minutes 3 and 6; the second half no longer says "do not hint that it is ending" (not reported) but ends abruptly and satisfyingly. `docs/STRUCTURES.md` and `docs/STRUCTURES.zh.md` rebuilt with `build.py`.

**Small fixes.**
- `selftest.py -h` prints its help; it used to run the whole suite. Without arguments it runs exactly as before.
- `README.ja.md` says next to the sample output that the programs print English or Chinese, not Japanese, so the sample stays in English.
- The older Chinese 0.2.0 section below is now headed 0.2.0-pre, so every version heading is unique.

## 0.2.0 (2026-12-03)

The first release on GitHub.

**Three skills, one family.** millen-plotreel is one of the three skills in millen-reels, with millen-vfreel and millen-tunereel; each works alone. README and SKILL gain a section on using them together; the scripts millen-vfreel calls keep their arguments and exit codes. `fit.py --type voiceover` (or `documentary`) now offers skeletons built for explainers first (the `X` series, F5, F7, F14 …) and general story shapes such as flashback last.

**Japanese documents.** `README.ja.md`, `ja/SKILL.ja.md`, `ja/CONTRIBUTING.ja.md`: full copies of the English, like the Chinese ones. `scripts/check_docs.py` (also in CI) checks that the three languages have the same sections and tables.

**Licence.** Code is now Apache-2.0 (was MIT), the same as the other millen skills (millen-vfreel, millen-tunereel); it adds an explicit patent grant. Content under `data/`, `docs/` and `examples/` stays CC BY 4.0.

**Narration timed from the recording, and cut to it.** Estimated timings were 23% too long for one macOS voice and 31% too short for another.
- `narrate.py lines.json --recording voice.wav [--subs voice.srt]` writes each line's real `start`, `end`, `spoken_seconds`, prints the voice's speaking rate and the `--rate` that matches it, and runs the check on the real timings; `--check` and `--plan` keep using them until a line's text changes. With subtitles, cues are matched to lines by text (split and merged cues fine, unmatched ones listed); without, the N−1 pauses that best fit the lines' word shares and inner punctuation are chosen, and close calls are listed as uncertain. On the moon-drift example read by macOS `say` (one take, 0.3 s between lines) all 15 boundaries were right in English and Chinese; with 0.25 s line breaks plus background noise the Chinese take went wrong, and every boundary was flagged.
- `--save-rate NAME` keeps the measured rate in `local/local.json` (`speech_rates`); `--voice-name NAME` uses it.
- `narrate.py lines.json --plan plan.json [--footage-map map.json | --footage DIR]`: a plan `roughcut.py`, `export.py` and `verify.py` accept (one shot per line or per run of lines showing the same thing, cut where the line starts speaking), plus the narration as an SRT for `roughcut.py --voice … --subs … --snap-to-subs`.
- `teardown.py --narration` without `--subs` measures from the sound: phrases between pauses (not sentences), pauses over 0.5 s, share of time speaking; it says that the rate and the questions need the text. With `--subs` nothing changed.
- Example: steps 7–8 in `examples/moon-drift` (5–6 in `examples/zh/moon-drift`): timed from a `say` recording, then a plan; the Chinese voice is slow enough that the check now fails on length.
- Printed text that changed for existing commands without new flags: none, except `narrate.py -h` and `teardown.py -h`, and `teardown.py --narration` without `--subs`, which used to stop with an error.

**Narration for voiceover films.** New `narrate.py`: a beat sheet becomes a narration sheet timed sentence by sentence at speaking speed (English 2.5 words/s, Chinese 5.2 and Japanese 4.8 characters/s, sourced in `data/narration.json`); `--check` tests length, the first line, owed questions, breath, and notes unchanged pictures and slide-announcing words. `blindread.py` reads a narration sheet; `teardown.py --narration` (with `--subs`) measures a reference's narration rhythm; `fit.py` points voiceover scripts to the new step. Worked example `examples/moon-drift` (and `examples/zh/moon-drift`).

**Explainer skeletons.** 14 new entries in a new `X` series (137 → 151): inverted pyramid, anecdote–nut graf–kicker, SCQA, Monroe's motivated sequence, mystery-first, misconception-first, competing explanations, five whys, scale shift, follow the object, reinforcing loop, controlled comparison, evidence ladder, and the question-relay add-on. Each beat says what the viewer learns and which question it opens or answers, so it can be laid out as narration.

**Editing.** The rough cut becomes something you can edit from.
- `roughcut.py` follows each shot's `cut_in`: cross-dissolves, dips to black and J-cuts (`sound-leads`), overlapping so the length stays the plan's; `--hard-cuts-only` keeps the old behaviour, and a plan with only hard cuts is cut exactly as before.
- `roughcut.py --music` lays a music bed that follows the plan's sound cues and is lowered a fixed amount under clip sound and voiceover; `--voice` lays a voiceover; `--snap-to-subs` (with the narration's `.srt`) and `--snap-to-beats` move cuts to sentence boundaries or musical onsets and say what moved. The mix is normalised to −16 LUFS, −1.5 dBTP with two-pass `loudnorm`.
- `roughcut.py` sound, reworked after trying it on real footage and music:
  - Ducking: the fixed duck wherever `silencedetect` heard anything held the music down for the whole film on footage with constant ambience (all 60 s of a test cut of the Caminandes 2 short). New `--duck-under voice|clip|both|none`. `voice` (default with `--voice`) is an ffmpeg `sidechaincompress` keyed by the voiceover (attack 20 ms, release 400 ms, 50 ms lookahead; `mix` caps it at `--duck-db`): under a real song with a macOS `say` voiceover the music measured 11.5 dB down while words were spoken (10.8–11.8, 10th–90th percentile) and came back over about 0.8 s. `clip` (default without a voice) ducks only where the clip sound is 8 LU above the shot's own 20th-percentile momentary loudness; shots of steady sound are left alone (same Caminandes cut: 19.6 s of 60 ducked, where its own score swells out of quiet passages; the 20 s shot of steady loud score not at all; a `say` voice laid over its ambience: 71% of the speech found, 79% of what was ducked was speech). Ramps are straight in dB and evaluated every 10 ms, so there are no steps. Limit: a shot that talks without a pause from first frame to last is not ducked.
  - `--snap-to-beats` now tracks beats instead of loudness onsets: four-band spectral flux (ffmpeg filters, a 1 dB dead zone so sustained sounds count for nothing), tempo by autocorrelation (60–180 BPM, log-normal preference around 120, helped by the double lag), beats by dynamic programming (Ellis 2007). It prints the BPM and a confidence; when the pulse is weak (autocorrelation under 0.2) or holds in only one half (under 0.1), it says there is no steady pulse and moves nothing. Cuts reach up to half a beat (at most 0.4 s), so a click-track cut at 8.0 s now moves to 8.3 s. Checked on 21 real songs: the 14 with a steady beat came out within 3% of the BPM another analyser had stored for them (or at half tempo, for one swung song), the 7 ambient or rubato ones (confidence 0.03–0.10) were all refused; a click track at 97 or 113 BPM mixed under five real songs was recovered within 0.2 BPM with 88–100% of beats within 30 ms of a click. About 1–3 s for a 3–5 minute song. Swung music can lock to two-thirds or half the tempo; bars and downbeats are not attempted (no ground truth to check them against).
  - Printed text that changed: the `Music:` line describes the new ducking, and `--snap-to-beats` prints a `Tempo:` line and new limits. A plan with only hard cuts and no sound flags prints exactly what it did.
- `roughcut.py` warns before you watch when two shots reuse the same seconds of a clip, or a cut between neighbours stays inside one take (a jump cut that may not show).
- New `export.py`: the plan as an FCPXML 1.8 (Final Cut Pro, Resolve) and a CMX3600 EDL (Premiere, Resolve, Avid), with transitions, split edits and a marker per beat.
- New `footage.py`: per clip, black, frozen, very dark or bright stretches, silences, scene cuts, and the usable ranges (`footage.json`). Frozen stretches stay usable unless `--exclude-frozen` (a still shot and a stuck recording look the same). `fit.py --footage … --health footage.json` puts the usable ranges into the question and moves any chosen stretch that falls on bad footage into a usable range, printing each move.
- `verify.py --frames / --answer / --judge`: a blind read of the finished cut, compared item by item with the plan's intent.
- `verify.py` on a plan cut from footage: an unplanned cut that comes from the source footage is named with its shot and source second; other unplanned cuts are flagged as likely flashes or light changes.
- Printed text that changed for existing commands without new flags: `roughcut.py` on a plan containing `dissolve`, `black` or `sound-leads` now reports those transitions instead of "hard cuts only", and a plan with `no-cut` shots gets a note that they are cut; its `-h` text describes the new options. `verify.py -h` lists the new options. Nothing else.

**English first.** English is now the main language; Chinese stays complete.
- Programs print English by default; `--lang zh`, `PLOTREEL_LANG=zh` or `"language": "zh"` in `local/local.json` switches messages, questions for sub-agents and written files to Chinese. Field names, fixed values and flags are accepted in either language, so files written in one language work in the other.
- Inside the code everything is English: identifiers, field names (`scripts/terms.json`), fixed values as codes (`no-dialogue`, `hard-cut`, `bed` …). Every printed sentence lives in `scripts/messages.json` in both languages.
- The structure library exists in English (`data/structures/`) and Chinese (`data/zh/structures/`); `build.py` checks that the two agree and writes `docs/STRUCTURES.md` and `docs/STRUCTURES.zh.md`. English risk list `data/risks.json`; English list of words no camera can film.
- Documents: English `SKILL.md`, `README.md`, `CONTRIBUTING.md`; Chinese in `zh/` and `README.zh.md`. A new worked example run in English (`examples/veranda-rain`, with the sub-agents' answers and a second blind-read round); the Chinese run moved to `examples/zh/veranda-rain`.
- In Chinese mode the output is unchanged: 702 runs compared word for word against the previous version, no difference.
- Self-test rewritten in English, 102 checks, including a Chinese section and cross-language input; CI also smoke-tests Chinese mode.
- Fixed on the way: in check, a beat name such as "Qi" did not match "Qi (setup)"; fit now matches "[Cheng]" to "Cheng (development)"; "single shot / multi-shot" is a fixed value instead of free text.

## 0.2.0-pre（中文，12-01 那一轮的说明；之后的改动见上面英文）

*In English:* renamed to `millen-plotreel`; added the Claude plugin manifest, `AGENTS.md`, `SECURITY.md` and CI on Linux, Windows and macOS; fixed crashes on Windows when printing Chinese, frame folders being wiped, stack traces on bad input, and several answer-merging bugs. Details below in Chinese.

**改名**：技能名、仓库名改为 `millen-plotreel`。环境变量前缀 `PLOTREEL_` 不变。

**装法和门面**
- 加了 Claude 插件清单（`.claude-plugin/`），可以用 `/plugin marketplace add` 装；首页写了插件、`npx skills add`、手动三种装法和 Codex 的目录
- 加了 `AGENTS.md`（给代理看的安装和改动规矩）、`SECURITY.md`、合并请求模板；首页加徽章；技能头部写明许可和运行条件
- 英文首页补了「一次怎么跑」（出题、答卷、退出码 2）和外部模型配置；封面图、流程图出了英文版；流程图上「每一步都有检查」改成照实的「形式和数字由程序查」
- 自动测试从 Linux 一个环境扩到 Linux（Python 3.9、3.11、3.13）、Windows、macOS，并查跑完工作区是干净的

**修掉的程序毛病**
- Windows 上一打印中文就崩：统一按 UTF-8 输出、按 UTF-8 读子进程输出
- 素材适配、拆片每次会把输出目录里整个抽帧文件夹删掉：改成只删程序自己上次抽的图
- `--照` 的参考片拍名一拍都对不上时报错堆栈；参考片拍序和骨架不同（倒叙开场）时秒数被压扁：改成说人话，按骨架顺序、只借每拍长短并提醒
- 拆片并答案时拍名都对不上会写出半成品；字幕只认 UTF-8：改成说明清楚，字幕也认带 BOM 的 UTF-16 和 GBK
- 读到写坏的稿、制作单直接甩报错堆栈；格子写成 null 会崩；「种」「收」写成一个字符串会被逐字拆开
- 从模型答案里取 JSON：文字里先出现方括号时会取错
- 粗剪：素材从入点往后不够长时画面和声音错位（改成定格补齐并提醒）；手写的相对路径按制作单所在目录找
- 量切点、量静音：时间戳是负数时配对会错位；ffmpeg 读不了片子时被当成「没有切点」
- 数据检查遇到坏数据自己先崩、报不出哪条坏；网址一栏写的不是链接也能过；内容没变也重写文档
- 剧本估片长只按中文字数算，英文剧本会被估长好几倍
- `fit --照` 和 `--素材` 一起给时 `--照` 被悄悄忽略；素材全都量不出时长时继续出空题
- `plan.py --重分条` 先写临时文件再替换，写到一半出错不会毁掉手填的内容

**数据**
- 12 处把书名章节写在「网址」一栏的，挪进「标题」；去掉一条指向教材全文转载站的链接
- 去掉 6 处整理时留下的「你已有」「不重复计收」这类口吻，改成指明是库里哪一条
- 去掉 6 处写在「一句话」里的「（未查到出处）」
- 「草蛇灰线」的提出者改为：金圣叹命名，脂砚斋等沿用
- Bordwell 的译名统一为「波德维尔」

**说明**：盲读几项、粗剪不读出点、对片也看总长、N 开头的骨架怎么用、素材和剧本的上限、`--照` 的适用范围，都照程序实际写清；首页示例注明是节选，出处核对情况照实写。

**自测**：69 项增到 85 项。新加的测试拿上一版程序跑有 14 项不过，这一版全过。

## 0.1.0

第一版（只在本机用过，没有在 GitHub 发布）。

- 结构库 137 条：骨架 53、加料 53、原型 31
- 入口 `fit`（适配）：一句想法、一份剧本或一堆素材，自动对上最贴的骨架并把内容排进每一拍
- `check`（体检）、`blindread`（盲读）、`plan`（落成制作单）、`roughcut`（粗剪）、`verify`（对片）、`teardown`（拆片）；手动用的 `pick`、`beats`
- `build` 检查数据格式并生成 `docs/STRUCTURES.md`；`selftest` 自测
- 一个完整示例：`examples/veranda-rain`
