---
name: "millen-plotreel"
description: "Story-structure method for voiceover explainers (including code-animation and screen-recording explainers) and for editing real footage, then short films. It works by hand or in any tool; the bundled scripts are optional automatic checks. From a one-line idea, a script or a folder of footage it fits the closest structure (151 in the library) and lays the content into every beat; then it writes a voiceover sentence by sentence at speaking speed and checks that a question is always left open, or finds the usable stretches of footage, rough-cuts them and exports a timeline for Final Cut Pro, Resolve or Premiere, or plans shots and AI clips. Use when the user asks how to structure an idea, script or explainer, to write or time narration, what footage can be cut into, for a rough cut or editable timeline, for a beat sheet or shot list, or says the story feels flat. Chinese: 口播稿怎么写、代码动画讲解、录屏讲解、vibecoding 讲解片、这些素材怎么剪、导出剪辑工程、这个想法怎么排、排节拍、出分镜、故事太平了. It does not generate video."
license: "Apache-2.0"
compatibility: "Needs Python 3.9+ (standard library only). Footage fitting, the footage check, rough cuts, timeline export, verify and teardown need ffmpeg and ffprobe. No network and no outside model unless the user configures one."
---

# millen-plotreel: story structure, method first

From a one-line idea to a plan you can shoot, cut and verify. The method below works by hand or in any tool; the programs check structure, timing and rules; a reader who does not know the intent checks the reading; what is on screen is yours to write.

Language: this English file is authoritative; [`zh/SKILL.zh.md`](zh/SKILL.zh.md) and [`ja/SKILL.ja.md`](ja/SKILL.ja.md) say the same in Chinese and Japanese. The programs print English by default. If the user works in Chinese, add `--lang zh` to every command (or set `PLOTREEL_LANG=zh`): messages, questions for sub-agents and the files written are then Chinese. Field names and fixed values are accepted in either language on input. For any other language, run in English and relay the results in the user's language.

The programs are in the skill's `scripts/` folder: `cd` there first. Put beat sheets and plans in the user's own project folder or a temporary folder, never inside the skill folder. Every program has `-h`.

This page gives the order of the steps and which program to run when. Every flag, limit and rule of a step is on its page in `references/`, linked below: read it before you run that step.

## The method (by hand or in any tool)

These rules are the skill; the programs automate them.

1. **Fit the content to a known skeleton**, and read what each beat must do before filling it.
2. **Every beat's picture is something a camera, a screen or a microphone can catch**: no thoughts, no "we realise".
3. **Beats link by "but" or "therefore"**, never "and then"; skeletons driven by rhythm or a motif link by variation, faster, slower or pause.
4. **Every setup gets a payoff**, and the ending answers what the opening promised.
5. **For narration, the unit is the spoken sentence**, timed at speaking speed; a question is always left open until the end.
6. **Blind read**: someone who does not know the intent must read the sheet, or the cut, as meant. Change the picture, not the intent.
7. **Check the finished cut against the plan**: cuts, seams, silences, length; then watch it whole.

The library in `data/structures/*.json` is plain JSON, readable by hand. The scripts draft and check; they are optional.

## The chain

| Question | Program | Input | Output |
|---|---|---|---|
| Which structure fits what I have? | `fit.py` | an idea, a script, or a folder of footage | the two or three closest skeletons, with the content already laid into each beat; for footage, also a plan with in and out points |
| Does the beat sheet follow the rules? | `check.py` | a beat sheet | timing, missing beats, invisible writing, "and then" joins, setups that never pay off |
| Does it read the way I meant? | `blindread.py` | a beat sheet that passes the check | what a reader without context got, compared item by item with the intent |
| What does the narrator say, sentence by sentence? (voiceover) | `narrate.py` | a beat sheet that passes the check | a narration sheet: every line timed at speaking speed, what it leaves open, what it answers, what is on screen; `--check` tests length, the first line, owed questions, breath; `--recording` re-times it from the voice, `--plan` makes it an edit plan |
| How to shoot it, cut it, make it with AI? | `plan.py` | a beat sheet that passes the check | a plan: shot list, cuts and rhythm, sound and music, AI clips and how they join |
| Which stretches of the footage are usable? | `footage.py` | a folder of clips | per clip: size, rate, sound; black, frozen, very dark or bright stretches, silences, scene cuts; usable ranges |
| What does the footage look like cut? | `roughcut.py` | a plan with footage in points | a rough cut with the plan's transitions; optional music bed, voiceover, cuts snapped to sentences or beats |
| How do I finish it in an editing app? | `export.py` | the same plan | an FCPXML (Final Cut Pro, Resolve) and a CMX3600 EDL (Premiere, Resolve, Avid) |
| Does the cut match the plan? | `verify.py` | a cut or rough cut, and its plan | real cuts and silences; missed cuts, exposed seams, sound dropouts; with `--frames`, a blind read of the cut |
| Why does that video work; can I borrow it? | `teardown.py` | a reference video | its skeleton, beat timings, shot lengths, hook |

Two more for manual use: `pick.py` (only a length and a type, no content yet: see which skeletons suit) and `beats.py` (one named skeleton → an empty beat sheet with timings).

The library is `data/structures/`, one file per entry (Chinese: `data/zh/structures/`): 151 entries: the 90 core ones (`A`–`H`, `X`) are the vetted set, and automatic fitting picks from their 52 skeletons; the 61 `N…` are extras for manual use. To look at one, read `data/structures/<id>.json`; do not read `docs/STRUCTURES.md` whole (thousands of lines, for people to browse). Three kinds: **skeletons** (carry a film from start to end), **add-ons** (techniques layered on a skeleton), **archetypes** (for choosing a direction). One version = one skeleton + zero to two add-ons (a recommendation; nothing enforces it).

Fixed values (types, links between beats, cuts, music, AI first frames) are English codes; Chinese words are accepted too. The lists: [references/values.md](references/values.md).

## Start from what the user has

Three routes, strongest first: a voiceover or code-animation explainer, editing real footage, a short film or AI clips. All start here.

1. **See what the user gave you**; do not ask for what is already in the conversation:
   - a script, scene list or voiceover text (however rough) → save it as a text file, `--script`
   - clips shot or generated → put them in one folder, `--footage`
   - only an idea → `--idea`

   Pass length and type if the user said them (`--seconds`, `--type`); otherwise leave them out and let the content decide.

2. **Fit** ([references/fit.md](references/fit.md))
   ```
   python3 fit.py --script /somewhere/script.txt --out /somewhere/fit
   python3 fit.py --footage /somewhere/clips --health /somewhere/health/footage.json --out /somewhere/fit    # needs ffmpeg; run footage.py first
   python3 fit.py --idea "Summer. A girl waits out a thunderstorm on her grandmother's porch." --seconds 60 --out /somewhere/fit
   ```
   Exit code 2 means a question is waiting: give `prompt.txt` to a sub-agent with no context, have it save only the JSON as `answer.json` in the `--out` folder, and run the same command again with `--answer /somewhere/fit/answer.json` (the exact command is printed; a bare `answer.json` not found in the current folder is looked for in the `--out` folder). It reports how well each skeleton fits and writes `version_A.json`, `version_B.json` … (for footage also `plan_A.json`). What to do with each kind of input, `--like` and the size limits are on the reference page.

3. **Read the entries**: `data/structures/<id>.json` for every skeleton you take further. Laying out beats without reading them is guessing.

4. **Finish the beat sheet**: `picture` only what can be seen and heard; `link` only `but` or `therefore` (rhythm- or motif-driven skeletons also `variation`, `faster`, `slower`, `pause`); setups and payoffs; merged or dropped beats with a reason; the intent fields the blind read compares against. Every field: [references/beat-sheet.md](references/beat-sheet.md).

5. **Check, then blind read** ([references/beat-sheet.md](references/beat-sheet.md))
   ```
   python3 check.py /somewhere/version_A.json            # add --aigc for AI-generated films
   python3 blindread.py /somewhere/version_A.json --question     # give the printed question to a sub-agent with no context; save its answer as /somewhere/answer.json
   python3 blindread.py /somewhere/version_A.json --answer /somewhere/answer.json       # prints the judge's question; give it to another sub-agent, save as /somewhere/verdict.json
   python3 blindread.py /somewhere/version_A.json --answer /somewhere/answer.json --judge /somewhere/verdict.json
   ```
   Fix until the check passes; move on when the blind read matches item by item. Reader and judge are sub-agents that do not know the intent, never you. Change the picture, not the intent; at most two rounds. If you cannot start sub-agents, the reference page says what to do instead; do not answer it yourself.

6. **Let the user choose.** For each version say four things: the most gripping beat, the beat most likely to collapse, why this skeleton suits this idea, and whether it departs from the idea. Recommend one, with the reason; versions can be mixed, saying what was borrowed.

## Voiceover films: the narration sheet

For a film carried by one narrator (an explainer, a news piece, a 30–90 s code-animation video), the unit is the spoken sentence, not the shot. After the beat sheet passes the check: draft, write and check the narration; once the voice is recorded, time it from the recording and make it an edit plan. Every field, limit and flag: [references/narration.md](references/narration.md).

```
python3 narrate.py /somewhere/version_A.json --out /somewhere/lines.json     # --speech en|zh|ja (guessed from the text), --rate to change the speed
python3 narrate.py /somewhere/lines.json --check
python3 blindread.py /somewhere/lines.json --question                       # the blind read, on the narration alone; then --answer / --judge as above
python3 narrate.py /somewhere/lines.json --recording /somewhere/voice.wav [--subs /somewhere/voice.srt] [--save-rate NAME]
python3 narrate.py /somewhere/lines.json --plan /somewhere/plan.json [--footage-map /somewhere/map.json | --footage /somewhere/clips]
```

## With footage: check it, cut it, take it to an editor (needs ffmpeg)

```
python3 footage.py /somewhere/clips --out /somewhere/health
python3 roughcut.py /somewhere/fit/plan_A.json --out /somewhere/rough_A.mp4
python3 export.py /somewhere/fit/plan_A.json --out /somewhere/rough_A
```

- **Footage check** (`footage.py`): black, frozen and badly exposed stretches, silences, scene cuts and the usable ranges; run it before fitting. [references/footage.md](references/footage.md)
- **Rough cut** (`roughcut.py`): the plan cut into one film with its transitions; optional music bed with ducking, voiceover, cuts snapped to sentences or beats, loudness normalisation. Give the plan it writes next to the film (`<name>_plan.json`) to `verify.py` and `export.py`. [references/roughcut.md](references/roughcut.md)
- **Timeline export** (`export.py`): an FCPXML 1.8 and a CMX3600 EDL, and what each editing app keeps of them. [references/export.md](references/export.md)

## After choosing: the plan

```
python3 plan.py /somewhere/version_A.json --out /somewhere/plan.json     # --aigc for AI-generated films; --clip-seconds 4,10 if one generation is not 5–15 s
python3 plan.py /somewhere/plan.json --resplit                            # --aigc plans: run after changing shots
python3 plan.py /somewhere/plan.json --check                             # with --aigc as well
```

The draft's shot sizes, moves, lengths, cuts and music are a starting point: change what does not suit the story; seconds stay continuous, and a rule broken on purpose needs its reason field. AI-generated films also need key images, geography and how each clip joins the one before (`--check --aigc` blocks without them). The plan is a plan, not prompts. Your part, shot by shot, and the AI fields: [references/plan.md](references/plan.md).

## After the cut: verify (needs ffmpeg)

```
python3 verify.py /somewhere/final.mp4 /somewhere/plan.json
```

Reports where the cut departs from the plan (missing cuts, exposed seams, unplanned silences, the length); `--frames` adds a blind read of the cut. It measures; a person still has to watch the whole film. [references/verify.md](references/verify.md)

## Borrowing from a reference: teardown (needs ffmpeg)

```
python3 teardown.py /somewhere/reference.mp4 --out /somewhere/teardown.json
python3 fit.py --idea "…" --seconds 60 --like /somewhere/teardown.json --out /somewhere/fit
```

`teardown.py` measures a reference's skeleton, beat timings and shot rhythm; `fit.py --like` borrows them. What is borrowed is the skeleton and the rhythm; picture and story must be the user's own. Do not use it to copy a creator's video shot by shot. [references/teardown.md](references/teardown.md)

## The story already exists, or it feels flat

Lay it into the closest skeleton as a beat sheet, run the check and the blind read. Then ask three questions: can it be said in one sentence; is there a beat in the middle where the situation turns; does the protagonist get out of the lowest point by their own action. For mood-driven films ask instead: does the feeling rise and fall; does the recurring thing mean something different each time it returns.

Three remedies for flatness: replace every "and then" with "but" or "therefore" (F3); add something the audience knows and a character does not (E6); move the best image to the front and tell the rest as a flashback (D1).

## Working with millen-vfreel and millen-tunereel

This skill works alone. It is also one of three in millen-reels:
- millen-vfreel (code-animation explainer videos) calls `fit.py --type voiceover`, `check.py`, `narrate.py --check` and `blindread.py` from its own episode folder before writing a script, and records the skeleton as `plotreel:<id> <name>`. Keep those scripts' arguments and exit codes (0 passed, 1 failed, 2 waiting for an answer) as they are.
- millen-tunereel chooses and lays the music. If the user wants a track chosen for a film, that is its job; `roughcut.py --music` only lays a bed under a rough cut.

## Make it yours

- Fixed values and their Chinese words: `scripts/terms.json`.
- Thresholds are flags (e.g. `footage.py --dark --min-usable`, `verify.py --threshold`, `roughcut.py --duck-db`); each program's `-h` lists its own.
- Speaking rates, with sources: `data/narration.json`; per run `narrate.py --rate`; a measured voice kept with `--save-rate NAME`, reused with `--voice-name NAME`.
- A structure of your own: add `data/structures/<id>.json` shaped like the others, with its Chinese twin in `data/zh/structures/`, and run `python3 build.py` (checks both, rebuilds `docs/`).
- Your own list of shots AI video gets wrong: `PLOTREEL_RISKS=/path/risks.json`, same format as `data/risks.json`.
- An outside model instead of exit code 2: `PLOTREEL_LLM_CMD="command"` (prompt on stdin, answer on stdout, image paths in `PLOTREEL_IMAGES`). Or put `model_command`, `risk_file`, `language` in `local/local.json` (ignored by git).

## Limits, honestly

The programs check form, whether the intent reads, whether the plan follows the rules, and cuts, lengths and silences; they cannot tell whether the film is good, so a person still has to watch. Every failure can be passed with a written reason: the rules are reminders, not a mould. Cut detection, the blind reader and the library each have limits, and entries numbered `N…` are not picked on their own: [references/limits.md](references/limits.md).

After changing programs or data, run `python3 selftest.py` and `python3 build.py`.
