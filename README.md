<p align="center"><img src="docs/img/hero.en.png" alt="millen-plotreel: from a one-line idea to a plan you can shoot, cut, and verify" width="100%"></p>

<p align="center">
<a href="https://github.com/millennialdreamer/millen-plotreel/actions/workflows/selftest.yml"><img src="https://github.com/millennialdreamer/millen-plotreel/actions/workflows/selftest.yml/badge.svg" alt="selftest"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0%20%2B%20CC%20BY%204.0-24292f" alt="Apache-2.0 + CC BY 4.0"></a>
<a href="SKILL.md"><img src="https://img.shields.io/badge/agent%20skill-SKILL.md-d1462f" alt="Agent skill"></a>
<img src="https://img.shields.io/badge/dependencies-none-2f7d4f" alt="no dependencies">
</p>

<p align="center"><b>English</b> · <a href="README.zh.md">中文</a> · <a href="README.ja.md">日本語</a> · <a href="docs/STRUCTURES.md">151 structures (90 core, 61 extra)</a> · <a href="examples/moon-drift">Voiceover example</a> · <a href="examples/veranda-rain">Short-film example</a> · <a href="CONTRIBUTING.md">Contributing</a></p>

# millen-plotreel

> millen-plotreel is one of the three skills in [millen-reels](https://github.com/millennialdreamer/millen-reels), with [millen-vfreel](https://github.com/millennialdreamer/millen-vfreel) and [millen-tunereel](https://github.com/millennialdreamer/millen-tunereel). Each works on its own.

A story-structure skill for AI agents (Claude Code and similar). Three jobs, one chain:

- **Voiceover explainers** (news pieces, code-animation videos, 30–90 s): pick a structure, write the narration sentence by sentence at speaking speed, and check that a question is always left open and the opening question gets answered.
- **Editing real footage**: check which stretches of the clips are usable, fit them to a structure, rough-cut with dissolves, music and voiceover, and open the result as a timeline in Final Cut Pro, DaVinci Resolve or Premiere.
- **Short films** (live action or AI video): from a one-line idea to a shot list and a clip plan.

Most story-structure tools stop at a beat sheet. The real work comes after: the sentences, the shots, the cut, and checking whether the finished film still says what you meant. This skill connects those steps. Form and numbers are checked by programs; whether the writing actually reads the way you meant is checked by a reader who has no idea what you intended. The rules work by hand or in any tool; the scripts are optional checks (see "The method" in [SKILL.md](SKILL.md)).

> **Languages.** English and Chinese. Everything — the structure library, program messages, questions for sub-agents, field names and the files written — exists in both; English is the default, `--lang zh` (or `PLOTREEL_LANG=zh`) switches to Chinese, and files written in either language are read by both. Your agent can relay the results in any other language.

<p align="center"><img src="docs/img/pipeline.en.png" alt="From an idea, a script, or footage to a verified cut" width="100%"></p>

## What it answers

| Your question | What you get |
|---|---|
| Which structure fits what I have? | **Fit** (`fit.py`): give it a one-line idea, a script, or a folder of footage. It matches the best two or three skeletons, lays your content into every beat, and tells you which beats are still missing |
| Is the beat sheet sound? | **Check** (`check.py`) verifies timing, missing beats, writing no camera can film, "and then" joins, and setups that never pay off |
| Did I write what I meant? | **Blind read** (`blindread.py`): a reader with no context says what they got from the pictures (or, for a voiceover, the narration) alone; a judge compares it with your stated intent |
| What does the narrator say, line by line? | **Narrate** (`narrate.py`): every sentence timed at speaking speed (English, Chinese, Japanese), with the question it leaves open and the one it answers; the check fails a slow first line, a stretch with nothing left open, an opening question never answered, a sentence too long for one breath |
| Which stretches of my footage are usable? | **Footage check** (`footage.py`): black, frozen, too dark or too bright stretches, silences and scene cuts, and the usable ranges; fit then keeps in and out points inside them |
| What can this footage become? | Fit assigns each shot a piece of footage with in and out points; **roughcut** (`roughcut.py`) assembles them with the plan's dissolves, dips to black and J-cuts, optionally a music bed and a voiceover, cuts snapped to sentences or beats, loudness normalised |
| Can I finish it in my editor? | **Export** (`export.py`): the same plan as FCPXML (Final Cut Pro, Resolve) and CMX3600 EDL (Premiere, Resolve, Avid), with a marker at every beat |
| How do I shoot it? | **Plan** (`plan.py`): a shot list with shot size, camera move, duration, how each shot cuts in, where music enters and stops; for AI video, the clips, where each first frame comes from, its end frame and its likely failure |
| Does the final cut match? | **Verify** (`verify.py`): measures real cuts and silences (missed cuts, a visible seam, dropped sound); with `--frames`, a blind read of the finished cut |
| Why does that video work? Can I borrow it? | **Teardown** (`teardown.py`): its skeleton, beat timings, shot lengths and hook, rescaled to your own length; with subtitles, its narration rhythm too |

## Example: a 60-second voiceover explainer

Idea: *the Moon drifts 3.8 cm a year away from Earth; one day it will be too small for total solar eclipses, so go and see the 2027 one.* Skeleton F7, And–But–Therefore. A typical first draft of the narration:

```
  L1 0.0–6.0 s [And] Scientists have discovered something surprising about the Moon that most people have never heard of.  ? What did they discover?
  L2 6.0–10.4 s [And] In this video, let's take a look at how we know.
  L3 10.4–15.2 s [And] Every year the Moon drifts about 3.8 centimetres further away from Earth.  -> answers L1
  …
  FAIL  The first line is said within 3 s and opens a question or states a fact: the first line takes about 6.0 s to say (15 words); keep it within 3 s
  FAIL  A question is always open (no stretch over 8 s without one), and the first question is answered: from 15.2 s to 69.2 s (54.0 s, lines L4, L5, L6, L7, L8, L9, L10, L11, L12, L13, L14) no question is open; leave something unanswered there
  · L2 announces instead of telling (in this video, let's take a look); say the thing itself
```

Rewritten, it opens with *"The Moon is leaving. It's taking something."*, opens a new question every few lines and answers the first one in the last line; the check passes, and a reader who sees only the narration gets the hook, the ending, the whole story and the feeling. All files, both blind-read rounds and the sources for every fact: [`examples/moon-drift`](examples/moon-drift).

## Example: a 60-second silent short

Idea: *Summer. A little girl waits out a thunderstorm on the porch of her grandmother's house. 60 seconds, no dialogue, AI video.*

First, a beat sheet whose **pictures drifted**. The author means "a girl wants to catch a dragonfly; it comes to her by itself; she lets it be", but the pictures turned into waiting for the rain and eating watermelon. The form check passes everything: timing, beats, format. A blind reader, given only the pictures, reads another film:

```
  The story in one sentence: A girl on a porch is caught by a sudden thunderstorm, and her grandmother turns the scare into a quiet shared moment over watermelon while the rain keeps falling.

  no match  hook: The author wants the audience left asking whether she will catch the dragonfly (net in hand, reaching for it); the reader only asked whether a storm is coming and what the girl is waiting for or worried about.
  no match  ending: … The rain has not stopped, there is no run after the dragonfly, and the dragonfly question is left unresolved.
  no match  whole story: … the dragonfly arc and her letting it go are missing.
```

The rewritten sheet, round 1, still missed one thing: the last picture only had her watching the dragonfly, so the ending the author meant was not on screen. One picture changed; a new reader and a new judge, round 2:

```
  The story in one sentence: A girl out to net a red dragonfly is driven indoors by a sudden storm, and when the soaked dragonfly lands on her net she chooses to let it be, then chases it barefoot after the rain with the net left behind.
  matches   hook · reversal · ending · whole story · feeling
```

In the plan, every clip to generate looks like this:

```
  clip 4 | 25–39 s | multi-shot, shots [6, 7] | first frame: from-previous-real-frame, Same camera position as clip 2: derive from its medium real frame
         | end frame: The dragonfly settled on the pole, wings flat, the girl out of focus behind it
         | likely failure: An extra dragonfly appears as it lands, or it lands somewhere else | workaround: Show the dragonfly only flying in from the left and settling, two steps
```

After the cut, verify measures the real cuts and silences. This run is on a deliberately broken test video (the story itself was not generated):

```
  MISMATCH  Longest stretch without a cut: 31.0–45.0 s, 14.0 s in all, well over the longest shot in the plan (8 s)
  MISMATCH  No sound from 50.02 to 51.01 s; the plan does not stop the sound here: most likely the ambience dropped out between two clips
  · Cuts in the video that the plan does not have: 56.0 s (a generated clip that cut by itself midway also shows up here; check each one)
```

Every file of this run, including the sub-agents' answers, is in [`examples/veranda-rain`](examples/veranda-rain); the outputs are quoted with light trimming (marked …). The readers are models; a mismatch is worth a second look, a match proves nothing about an audience.

## Install

**Claude Code**, as a plugin:

```text
/plugin marketplace add millennialdreamer/millen-plotreel
/plugin install millen-plotreel@millen-plotreel
```

**Any agent the Skills CLI supports** (Claude Code, Codex, Cursor, Gemini CLI and others):

```bash
npx skills add millennialdreamer/millen-plotreel
```

**By hand**: clone the whole repository into the folder your agent loads skills from (`~/.claude/skills/` for Claude Code, `~/.agents/skills/` for Codex):

```bash
git clone https://github.com/millennialdreamer/millen-plotreel ~/.claude/skills/millen-plotreel
```

Python 3.9+, no third-party packages. The footage check, footage fitting, `roughcut`, `export`, `verify` and `teardown` need `ffmpeg` and `ffprobe`. To check the install, run `python3 scripts/selftest.py` in the skill folder: it needs no network and no model, and its last line is `All passed`.

**Try it in 30 seconds**, from the repository root, with nothing to set up: both commands check the files of the voiceover example above and print `All passed`.

```bash
python3 scripts/check.py examples/moon-drift/beats.json
python3 scripts/narrate.py examples/moon-drift/lines.json --check
```

Then just talk to your agent: *"A 60-second explainer on why the Moon is drifting away. Structure it and write the narration."* or *"Here is a folder of clips from my trip. What can they be cut into?"* See [SKILL.md](SKILL.md) for the commands.

## How a run goes

The programs need no model of their own. Where a step needs reading (fitting an idea to structures, the blind read, a teardown), the program writes the question to a file (`prompt.txt`), prints the next command and exits with code `2`. Your agent hands the question to a sub-agent that has no context, saves its JSON answer, and runs the same command again with `--answer` and the path of that answer file, which the program prints and which sits in the run's output folder, never in the skill folder. See [SKILL.md](SKILL.md) for the full order of steps, and [`examples/veranda-rain`](examples/veranda-rain) for every file of a complete run.

To let the programs call a model themselves instead, set a command that reads the prompt on standard input and prints the answer:

```bash
export PLOTREEL_LLM_CMD="your-command"        # image paths, if any, arrive one per line in PLOTREEL_IMAGES
export PLOTREEL_RISKS=/path/to/my-risks.json  # optional: your own list of shots AI video gets wrong, same format as data/risks.json
```

The same settings can go in `local/local.json` (`{"model_command": "…", "risk_file": "…", "language": "zh"}`). `local/` is ignored by git; it is for your own machine. If you installed through the plugin marketplace or `npx`, an update replaces the skill folder: set `PLOTREEL_LOCAL_FILE=~/.config/plotreel.json` (any path) to keep the file, and the saved speech rates in it, outside.

## Use with millen-vfreel and millen-tunereel

millen-plotreel works on its own; nothing here needs the other two.

- **[millen-vfreel](https://github.com/millennialdreamer/millen-vfreel)** makes code-animation explainer videos. When millen-plotreel is installed next to it, millen-vfreel calls it before writing a script: `fit.py` picks a skeleton for the topic (with `--type voiceover`, explainer skeletons come first), `check.py` checks the beat sheet, `narrate.py --check` checks the narration, `blindread.py` reads it blind. The skeleton is recorded in the script as `plotreel:<id> <name>`. Without millen-plotreel, millen-vfreel makes its videos as before.
- **[millen-tunereel](https://github.com/millennialdreamer/millen-tunereel)** chooses and lays the music. `roughcut.py --music` here only lays a bed under a rough cut so the rhythm can be judged; choosing the track, the levels and the final mix are millen-tunereel's job.

The scripts millen-vfreel calls, their arguments and their exit codes (0 passed, 1 failed, 2 waiting for an answer) are kept stable; a change is announced before it is made.

## What is in the library

151 entries, one file each, in [`data/structures/`](data/structures): 66 skeletons (three-act, story circle, seven-point, kishōtenketsu, jo-ha-kyū, short-drama payoff loop, motif variation, Rashomon-style, trailer three-part, and explainer structures such as the inverted pyramid, SCQA, mystery-first, misconception-first, follow the object …), 54 add-on techniques (dramatic irony, Chekhov's gun, But/Therefore, paywall cliffhangers, J and L cuts …), and 31 archetypes. Each beat carries its function (for explainers: what the viewer learns, which question it opens or answers), a scene from a real film, conventional shot and cut choices and where AI video tends to fail; each entry adds how to compress it to 60 or 15 seconds and its common mistakes. Automatic fitting (`fit.py`, `teardown.py`) picks from the 52 skeletons among the 90 core entries (`A`–`H`, `X`); the 61 `N…` entries are extras you pick by hand (`beats.py <id>`).

## What has and has not been verified

The library was researched by AI and spot-checked by a human. 147 entries cite sources (15 of those have a source that was not opened and checked during research; `docs/STRUCTURES.md` marks them), and 4 follow common usage without a source. Entries numbered `N…` were added later and their type tags are unreviewed, so `fit.py` and `teardown.py` do not pick them on their own; name them explicitly to use them. 374 of 388 beats have a film example (for the explainer skeletons `X1`–`X13` the example is a real article, talk or video read against its text or transcript, with paragraph or timestamp; 5 of their 68 beats stay empty where the piece had no such part); a second pass corrected 37 of them, but **nobody has watched every film**. Default shot and cut suggestions are conventions, mostly marked as rules of thumb. Speaking times in the narration sheet are estimates from word counts, not a recording. The beat detector for snapping cuts to music is a plain loudness-onset detector. The exported timelines were checked against the format specifications but not opened in Final Cut Pro, Resolve or Premiere by the test suite. Cut detection misses dissolves and can miss hard cuts in dark, low-contrast footage, so check the shot count against the extracted frames. The blind reader and judge are models and can be wrong. The programs check form and numbers. **They cannot tell whether your film is good.**

## Contributing

Correct an entry, add a film example, add a structure: see [CONTRIBUTING.md](CONTRIBUTING.md). Every entry exists in English (`data/structures/`) and Chinese (`data/zh/structures/`); `build.py` checks that the two agree. After a change:

```bash
python3 scripts/build.py && python3 scripts/selftest.py
```

## What it is not

Not a script generator, not an image or video generator, not a template that makes every film look the same (every rule can be overridden with a written reason), and not a tool for cloning someone else's video shot by shot.

## License

Code: [Apache-2.0](LICENSE). Content under `data/`, `docs/`, and `examples/`: [CC BY 4.0](LICENSE-DATA). Structure methods mentioned here, including trademarked names, belong to their authors and rights holders. This project is not affiliated with them; it paraphrases and links to the originals. To really learn a method, read the book.

<!-- more-from-author:start -->

## If it helped

A ⭐ on [millen-plotreel](https://github.com/millennialdreamer/millen-plotreel) is how other people find it. Questions, ideas, or what you made with it: [open a discussion](https://github.com/millennialdreamer/millen-plotreel/discussions).

More from the same author:

- [millen-prism](https://github.com/millennialdreamer/millen-prism): rank social posts by save-rate instead of likes (Xiaohongshu, Bilibili, Douyin)
- [millen-cheaplane](https://github.com/millennialdreamer/millen-cheaplane): an MCP server that hands grunt work to cheap models and keeps your premium quota
- [millen-reels](https://github.com/millennialdreamer/millen-reels): three skills that make a short explainer video: structure, video, music
- [millen-vfreel](https://github.com/millennialdreamer/millen-vfreel): a news topic in, a sourced vertical explainer video out (Remotion)
- [millen-tunereel](https://github.com/millennialdreamer/millen-tunereel): score a video with music that already exists
- [millen-mirage](https://github.com/millennialdreamer/millen-mirage): know when your browser automation is being throttled, before you are banned
- [millen-projtree](https://github.com/millennialdreamer/millen-projtree): break teams, goals and projects into trees where every node answers the same questions

<!-- more-from-author:end -->
