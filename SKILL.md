---
name: "millen-plotreel"
description: "Story-structure toolchain for voiceover explainers, editing real footage and short films. From a one-line idea, a script or a folder of footage it fits the closest structure (151 in the library, explainers included) and lays the content into every beat; then it writes a voiceover sentence by sentence at speaking speed and checks that a question is always left open, or finds the usable stretches of footage, rough-cuts them with dissolves, music and voiceover and exports a timeline for Final Cut Pro, Resolve or Premiere, or plans shots and AI clips. It also checks a finished cut against the plan and takes reference videos apart. Use when the user asks how to structure an idea, script or explainer, to write or time narration, what footage can be cut into, for a rough cut or editable timeline, for a beat sheet or shot list, or says the story feels flat. Chinese: 这个想法怎么排、口播稿怎么写、这些素材怎么剪、导出剪辑工程、排节拍、出分镜、故事太平了. It does not generate video."
license: "Apache-2.0"
compatibility: "Needs Python 3.9+ (standard library only). Footage fitting, the footage check, rough cuts, timeline export, verify and teardown need ffmpeg and ffprobe. No network and no outside model unless the user configures one."
---

# millen-plotreel: a story-structure toolchain

From a one-line idea to a plan you can shoot, cut and verify. Programs choose and check what can be checked (structure, timing, rules); a reader who does not know the intent checks whether the writing reads as meant; what is on screen is yours to write.

Language: this English file is authoritative; [`zh/SKILL.zh.md`](zh/SKILL.zh.md) and [`ja/SKILL.ja.md`](ja/SKILL.ja.md) say the same in Chinese and Japanese. The programs print English by default. If the user works in Chinese, add `--lang zh` to every command (or set `PLOTREEL_LANG=zh`): messages, questions for sub-agents and the files written are then Chinese. Field names and fixed values are accepted in either language on input. For any other language, run in English and relay the results in the user's language.

The programs are in the skill's `scripts/` folder: `cd` there first. Put beat sheets and plans in the user's own project folder or a temporary folder, never inside the skill folder. Every program has `-h`.

If the skill folder has a `local/` folder with a notes file in it, read that first: it is this machine's private setup.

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

The library is `data/structures/`, one file per entry (Chinese: `data/zh/structures/`). To look at one, read `data/structures/<id>.json`; do not read `docs/STRUCTURES.md` whole (it is for people to browse, thousands of lines). Three kinds: **skeletons** (carry a film from start to end), **add-ons** (techniques layered on a skeleton), **archetypes** (for choosing a direction). One version = one skeleton + zero to two add-ons (a recommendation; nothing enforces it).

Fixed values are English codes (Chinese words are accepted too):
- types: `drama`, `voiceover`, `no-dialogue`, `stream` (stream of consciousness), `comedy`, `ad`, `suspense`, `short-drama`, `music-video`, `documentary`
- link between beats: `but`, `therefore`; for rhythm- or motif-driven skeletons also `variation`, `faster`, `slower`, `pause`; the first beat is `opening`
- cut in: `opening`, `hard-cut`, `match-cut`, `dissolve`, `jump-cut`, `no-cut`, `sound-leads`, `black`, `whip-cut`
- music: `none`, `in`, `bed`, `lift`, `stop`, `out`
- AI clip first frame: `new-key-image`, `from-key-image`, `from-previous-real-frame`, `previous-last-frame`, `video-extend`

## Start from what the user has

1. **See what the user gave you**; do not ask for what is already in the conversation:
   - only an idea → `--idea`
   - a script, scene list or voiceover text (however rough) → save it as a text file, `--script`
   - clips shot or generated → put them in one folder, `--footage`

   Pass length and type if the user said them (`--seconds`, `--type`); otherwise leave them out and let the content decide.

2. **Fit**
   ```
   python3 fit.py --idea "Summer. A girl waits out a thunderstorm on her grandmother's porch." --seconds 60 --out /somewhere/fit
   python3 fit.py --script /somewhere/script.txt --out /somewhere/fit
   python3 fit.py --footage /somewhere/clips --out /somewhere/fit          # needs ffmpeg; run footage.py first and add --health, see below
   ```
   With no outside model configured, it writes `prompt.txt` into the output folder (for footage it also extracts frames into `frames/`) and exits with code 2. Give the question to a sub-agent with no context (one that can see images, for footage), have it save only the JSON as `answer.json`, and run the same command again with `--answer answer.json`.
   It then reports how well each skeleton fits, how many beats matched, which beats the material lacks, and what in the material went unused, and writes `version_A.json`, `version_B.json` …
   - **Idea**: the picture in each beat is a suggestion, not a decision. Change it to what the user means.
   - **Script**: beats marked `to-add` are not in the original. If the key beat itself has to be added, the skeleton does not really fit; move to the next version.
   - **Footage**: also writes `plan_A.json`, with the clip and the seconds used for every shot. Beats no footage covers need a reshoot, or another skeleton.
   - With a teardown of a reference video, add `--like teardown.json`: it fits only that skeleton and takes beat proportions and shot rhythm from the reference. For ideas and scripts only, not with `--footage`.
   - At most 40 clips at a time, common video formats only (mp4, mov, mkv, webm …); a script of at most 30,000 characters; split longer ones by episode or scene.

3. **Read the entries**: read `data/structures/<id>.json` for every skeleton you take further — what each beat must do, the film examples, how to compress, common mistakes. Laying out beats without reading them is guessing.

4. **Finish the beat sheet.** In a fitted version, `link` is still empty and beats marked `to-add` need deciding.
   - `picture`: what the audience can actually see and hear. Not "realises", "grows" or other things no camera can film.
   - `link`: only `but` or `therefore`. Rhythm- or motif-driven skeletons may use `variation`, `faster`, `slower`, `pause`.
   - `setups` / `payoffs`: what this beat plants, what it uses that was planted earlier; anything kept for the next episode goes in `left_for_next_episode`.
   - Beats merged or dropped go in `merged_or_dropped`, with a reason. Follow the `notes` of an empty sheet ("Beats that must not be dropped", "the seconds below are an equal split").
   - Fill `idea`, `types`, `feeling`, `opening_question`, `ending_answer`, `departs_from_idea`: the blind read compares against them.

5. **Check, then blind read.** Fix until the check passes; move on when the blind read matches item by item (four items: hook, reversal — rhythm, for rhythm- and mood-driven skeletons — ending, whole story; a fifth, feeling, if the sheet fills `feeling`).
   ```
   python3 check.py /somewhere/version_A.json            # add --aigc for AI-generated films
   python3 blindread.py /somewhere/version_A.json --question     # give the printed question to a sub-agent with no context; save its answer as answer.json
   python3 blindread.py /somewhere/version_A.json --answer answer.json       # prints the judge's question; give it to another sub-agent, save as verdict.json
   python3 blindread.py /somewhere/version_A.json --answer answer.json --judge verdict.json
   ```
   - Reader and judge must be sub-agents that do not know the intent. You may not be either. Have them write only the JSON into the file.
   - For an item that does not match, change the **picture** until it reads; do not bend the intent fields to fit. But if what the reader got is the story you really want, or the ending cannot answer the opening question anyway, change the intent or the hook.
   - Things the reader found confusing do not block: read each, fix those that affect the main line. At most two rounds; if items still do not match after two, tell the user exactly which.
   - If you cannot start sub-agents: give the user the printed question to answer in a new conversation or another model, or configure an outside model (see README). If neither works, skip this step and say "no blind read" when you deliver. Do not answer it yourself.

6. **Let the user choose.** For each version say four things: the most gripping beat, the beat most likely to collapse, why this skeleton suits this idea, and whether it departs from the idea. Recommend one, with the reason; versions can be mixed, saying what was borrowed.

## Voiceover films: the narration sheet

For a film carried by one narrator (an explainer, a news piece, a 30–90 s code-animation video), the unit is the spoken sentence, not the shot. After the beat sheet passes the check:

```
python3 narrate.py /somewhere/version_A.json --out /somewhere/lines.json     # --speech en|zh|ja (guessed from the text), --rate to change the speed
python3 narrate.py /somewhere/lines.json                                    # after writing the text: re-time every line
python3 narrate.py /somewhere/lines.json --check
python3 blindread.py /somewhere/lines.json --question                       # the blind read, on the narration alone; then --answer / --judge as above
```

- The draft has about one line per 4 seconds of each beat, sized at the default speech rate: English 2.5 words a second, Chinese 5.2 and Japanese 4.8 characters a second (sources in `data/narration.json`). A beat that already carries its part of a script in `narration` gets those sentences, kept as written.
- For every line write `text`, `opens` (the question it leaves the viewer with), `answers` (the id of the earlier line whose question it answers), `shows` (what is on screen, in plain words), and `pause_after` if needed. A first line that states a surprising fact instead of asking gets `"states_fact": true`.
- `--check` fails: an empty line; a total more than 10% off the length; a first line over 3 s, or one that neither opens a question nor states a fact; a stretch over 8 s with no question open; an opening question never answered; a line over 6 s (one breath). It notes: questions never answered, stretches with nothing new on screen, words that announce slides ("in this video", "let's take a look"). Each limit has a flag; a written `reason` on the line, or under `reasons` (`length`, `first_line`, `opening_answered`), passes a failure on purpose.
- Limits: until there is a recording, seconds are estimates from the word count. Voices differ a lot: read by the macOS system voices, the English example spoke 3.2 words a second against the 2.5 assumed (speaking time 23% shorter), the Chinese one 4.0 characters a second against 5.2 (31% longer). The check cannot tell whether a question is interesting or a fact is true: source the facts, and do the blind read.

**Once the voice is recorded** (TTS or a person; needs ffmpeg), time the sheet from the recording and turn it into an edit plan:

```
python3 narrate.py /somewhere/lines.json --recording voice.wav [--subs voice.srt] [--save-rate NAME]
python3 narrate.py /somewhere/lines.json --plan /somewhere/plan.json [--footage-map map.json | --footage /somewhere/clips]
python3 roughcut.py /somewhere/plan.json --out rough.mp4 --voice voice.wav --subs /somewhere/plan.srt --snap-to-subs
```

- `--recording` writes each line's real `start`, `end` and `spoken_seconds` into the sheet, prints the voice's speaking rate (words or characters a second) with the `--rate` that would have matched, and prints the check on the real timings. `--check` and `--plan` keep using them until a line's text changes; then they fall back to estimates and say so.
- With `--subs` (most TTS tools can write subtitles), cues are matched to lines by their text: a line split over several cues or several lines in one cue are fine; a boundary inside a cue goes to the recording's nearest pause; cues and lines that match nothing are listed. Prefer this.
- Without subtitles the recording is cut at its pauses: of all pauses (quiet stretches of 0.15 s or more, measured against the recording's own noise), it picks the N−1 that best fit each line's share of the words and the punctuation inside each line. Every boundary that another layout fits almost as well, that has no pause, or whose pause is very short, is listed as uncertain. Measured on the moon-drift example read by the macOS voices (16 lines, one take with 0.3 s silences between lines): all 15 boundaries right in English and in Chinese, line lengths within 0.14 s of each line read alone. With line breaks no longer than the commas (0.25 s), the Chinese take was still right when clean but went wrong with background noise, and then every boundary was listed as uncertain. Music or room noise under the voice hides pauses: use subtitles.
- `--save-rate NAME` keeps the rate in `local/local.json` under `speech_rates` (this machine only, not published); `--voice-name NAME` drafts, re-times and checks at it later (`--rate` still wins).
- `--plan` writes a plan `roughcut.py`, `export.py` and `verify.py` accept: one shot per line, or per run of lines in one beat whose `shows` is the same (an empty `shows` continues the shot before); `picture` is `shows`; each cut falls where its first line starts speaking; the first shot opens and the rest hard-cut (change `cut_in` by hand, e.g. `dissolve` at a new beat); `rhythm_trend` is `free` because the sentences set the shot lengths. Timings come from the recording if the sheet was timed from one, otherwise from estimates, with a warning. It also writes the narration as an SRT (`plan.srt`, or `--srt`), one cue per line. Footage: `--footage-map` is a JSON object from line id or `shows` text to a clip, `{"L3": {"footage": "clip.mp4", "in_point": 12.5}, "L5": "other.mp4"}`; `--footage DIR` takes clips named after a line id (`L3.mp4`) or a shot number (`03.mp4`, `shot3.mov`) from their start. Shots left without footage are listed; fill `footage` and `in_point` by hand.
- A reference voiceover film: `teardown.py film.mp4 --out t.json --subs film.srt --narration` also measures sentences per beat, seconds per sentence, speaking rate and pauses over 0.5 s, and asks where questions open and close. Without `--subs` it measures from the sound alone: phrases (speech between pauses of 0.3 s or more; these are not sentences), seconds per phrase, pauses over 0.5 s and the share of time spent speaking; no speaking rate and no questions without the text, and music under the voice makes the phrase count too low.
- `plan.py` still works on the beat sheet if you also want a shot list; `shows` in the narration sheet is the plainer alternative.

## After choosing: the plan

```
python3 plan.py /somewhere/version_A.json --out /somewhere/plan.json     # --aigc for AI-generated films; --clip-seconds 4,10 if one generation is not 5–15 s
python3 plan.py /somewhere/plan.json --resplit                            # --aigc plans: run after changing shots
python3 plan.py /somewhere/plan.json --check                             # with --aigc as well
```

Shot sizes, camera moves, shot lengths, cuts and music in the draft are the usual practice for each beat of that skeleton: a starting point. Change whatever does not suit this story. The checks afterwards are where the time is saved. Your part:

- **Write picture and sound shot by shot**: one thing per shot; `sfx` lists sounds that are really in this film.
- **Change** sizes, moves, cuts, the number of shots; seconds must stay continuous. A shot over 8 seconds needs `long_shot_reason`; a first shot over the skeleton's limit needs `first_shot_reason`; shot lengths that do not follow `rhythm_trend` need `rhythm_reason`.
- **Sound**: each entry is music `in`, `bed`, `lift`, `stop` or `out`; move its second to the moment it really enters or stops.

**For AI-generated films, also** (`--check --aigc` blocks without them):

- `key_images`: which images to make, and which one is the reference for people, place and light across the film. Make the fullest one first; derive close-ups and details from it.
- `geography`: fix left and right, and where the light comes from.
- After changing shots, run `--resplit`: shots are grouped into generation clips, and a `no-cut` shot starts its own clip that joins the previous one. Each clip's `first_frame` is one of:
  - `new-key-image` / `from-key-image`: the film's first clip, or a real change of place, time or light.
  - `from-previous-real-frame`: a cut, but still the same place — wait until the previous clip is generated and derive from a real frame of it, rather than inventing a new one.
  - `previous-last-frame`: no cut, and the previous clip ends still.
  - `video-extend`: no cut, and the previous shot is moving (keeps camera speed and ambient sound).
- Each clip gets `end_frame` (what the picture settles on, which the next clip joins from), `likely_failure` and `workaround`.
- Shoot in order: a clip that uses what an earlier clip produced cannot come before it.

The plan is a plan, not prompts. Writing each clip's prompt, making images and generating is the next step, yours or the user's.

## With footage: check it, cut it, take it to an editor (needs ffmpeg)

```
python3 footage.py /somewhere/clips --out /somewhere/health
python3 roughcut.py /somewhere/fit/plan_A.json --out /somewhere/rough_A.mp4
python3 export.py /somewhere/fit/plan_A.json --out /somewhere/rough_A
```

**Footage check** (`footage.py`): writes `footage.json` and a readable report. Per clip: length, size, frame rate, sound; black stretches, frozen stretches (frames that do not change at all), very dark or very bright stretches, silences, scene cuts inside the clip; and the usable ranges (the clip minus black, very dark and very bright stretches, split at its scene cuts, at least 1 s). Frozen stretches are listed but stay usable: a locked-off shot where nothing moves (animation, slides, screen recordings) looks exactly like a stuck recording, so look at them, and add `--exclude-frozen` for footage that should always move. Shake and focus are not measured. Use it before fitting, and keep in and out points inside the usable ranges.

**Rough cut** (`roughcut.py`): cuts the footage named in each shot into one film, for judging structure and rhythm (no grading). Each shot starts at its `in_point` and lasts from its `start` to its `end`; `out_point` is a record only. Joins follow `cut_in`: `hard-cut`, `match-cut`, `jump-cut`, `whip-cut` cut; `no-cut` also cuts (separate footage cannot be one take; it says so); `dissolve` cross-dissolves, centred on the edit (`--transition-seconds`, default 0.5); `black` fades out before the edit and in after it; `sound-leads` starts the next shot's sound 0.5 s before its picture (`--lead-seconds`). Transitions overlap, so the length stays the plan's. `--hard-cuts-only` cuts everything. If the footage runs out, the last frame is held, with a note. It also warns, before you watch, when two shots use the same seconds of a clip, or when the cut between neighbours stays inside one take of the footage (it would read as a jump cut, or not show at all).
- `--music song.mp3`: a music bed. It follows the plan's `sound` cues (`in`, `bed`, `lift`, `stop`, `out` at their seconds; none written: it plays throughout), fades in and out, and is not looped. It is ducked by up to `--duck-db` (default 12) under what `--duck-under` names:
  - `voice` (the default with `--voice`): an ffmpeg `sidechaincompress` keyed by the voiceover (attack 20 ms, release 400 ms, the key 50 ms early so the music makes room before the first word; its `mix` caps the reduction at `--duck-db`). Measured under a real song: about 11.5 dB down while words are spoken, back over about 0.8 s between sentences. Practice puts music 10–20 dB under a voice ([Syracuse Newhouse, The Art of Sound Mixing](https://nhtraining.syr.edu/the-art-of-sound-mixing/)); there is no standard, so set `--duck-db` by ear.
  - `clip` (the default without a voiceover): only where the clip sound stands clearly above its own background: per shot, 8 LU over the shot's 20th-percentile momentary loudness. Steady sound (wind, traffic, a score that does not change, a tone) never holds the music down. A shot that talks from first frame to last with no pause has no quieter background, so it is not ducked. Ramps are straight in dB (0.15 s down, 0.6 s up), no steps.
  - `both`, or `none`.
- `--voice narration.wav`: a voiceover from 0 s; clip sound is lowered by `--duck-db` while it speaks. `--subs narration.srt --snap-to-subs` moves each cut to the nearest sentence boundary within 0.6 s.
- `--snap-to-beats` (with `--music`): estimates the tempo and the beats (four-band spectral flux from ffmpeg, tempo by autocorrelation between 60 and 180 BPM, beats by dynamic programming after [Ellis 2007](https://www.ee.columbia.edu/~dpwe/pubs/Ellis07-beattrack.pdf)), prints the BPM and a confidence, and moves each cut to the nearest beat within half a beat (at most 0.4 s). If the pulse is weak or holds in only one half of the music (ambient, rubato, free time) it says so and moves nothing. It may lock to half or double the felt tempo, or to off-beats in swung music, and it does not know bars or downbeats. Listen to the result.
- Every move is printed, and the plan with the moved cuts is written next to the film (`<name>_plan.json`): give that one to `verify.py` and `export.py`.
- With music or a voiceover the mix is normalised to −16 LUFS integrated, true peak −1.5 dBTP (two-pass ffmpeg `loudnorm`; `--lufs`, `--true-peak`), and the measured result is printed. −16 is Apple Podcasts' spoken-word target and sits between the platforms that turn loud files down to about −14 (Spotify, YouTube) and AES's −18 for speech; for broadcast use `--lufs -23` (EBU R128). Sources: [Apple Podcasts audio requirements](https://podcasters.apple.com/support/893-audio-requirements), [Spotify loudness normalization](https://support.spotify.com/artists/article/loudness-normalization/), [EBU R128](https://tech.ebu.ch/docs/r/r128-2014.pdf), [AES TD1008 summary](https://productionadvice.co.uk/td1008/), [ffmpeg loudnorm](https://ffmpeg.org/ffmpeg-filters.html#loudnorm).

To adjust, change the shot order, in points and start/end seconds (seconds stay continuous), pass `plan.py --check`, then cut again.

**Timeline export** (`export.py`): the same plan as an editable timeline. FCPXML 1.8 for Final Cut Pro (DaVinci Resolve imports it too): media by absolute file URL, dissolves as Cross Dissolve, a dip to black as two dissolves through a gap, sound-leads as a split edit, a marker at every beat start named after the beat. CMX3600 EDL for Premiere, Resolve and Avid: clips relink by name (`* FROM CLIP NAME`), dissolves are `D` events, black goes through `BL`, beats are `* LOC:` comments. Frame rate and source timecode come from ffprobe (`--fps` to override). The FCPXML is checked against Apple's 1.8 DTD during development; it has not been opened in Final Cut Pro or Resolve by the test suite.
- CapCut desktop: version 9.9 lists "Import AAF, XML, and FCPXML files" in its interface and bundles converters for FCPXML 1.8 and Premiere XML; it has no EDL importer. Read back with the OpenTimelineIO 0.18.1 FCPXML adapter that CapCut bundles, a real 30 s, six-shot export came through with the right length, clips, the dip to black as a gap and every beat marker; the dissolves were dropped, so expect hard cuts there. Its own help page still says third-party projects cannot be imported ([CapCut help](https://www.capcut.com/help/how-to-export-pro-project)), so check your version. JianYing Pro (剪映专业版): no official statement found that it imports FCPXML, EDL or Premiere XML.
- `fit.py --footage /somewhere/clips --health /somewhere/health/footage.json`: the question lists each clip's usable stretches, and any stretch the reader picks over black, frozen or badly exposed footage is moved into the usable range it overlaps most (shortened if the range is shorter); every move is printed.

## After the cut: verify (needs ffmpeg)

```
python3 verify.py final.mp4 /somewhere/plan.json
```

Measures the real cuts, how many shots each beat really has and how long, where the first cut falls, the longest uncut stretch, and where sound drops out; then reports against the plan: planned cuts that are missing, exposed seams (a cut where the plan joins without one), extra cuts, unplanned silences, planned stops that did not stop, rhythm trends reversed, and a total length more than 1 second off. That is all it can measure; whether the picture shows what it should still needs a person to watch the whole film.

**Blind read of the cut**: does the finished cut still tell the story? `verify.py final.mp4 plan.json --frames /somewhere/cut_frames` takes a frame near the start, one in the middle of every beat and one near the end, and writes a question for a reader who knows nothing of the plan (exit code 2). Give frames and question to a sub-agent that can see images, save its answer, then `--answer answer.json` prints the judge's question: the reader's answer against the intent (`opening_question`, `ending_answer`, `idea`, `feeling`, and each beat's `should_achieve`; add `--sheet beats.json` when the plan lacks them). Give that to another sub-agent, then `--answer answer.json --judge verdict.json` prints each item as matching or not (exit 0 when all match), the same way `blindread.py` does for the beat sheet. You may not be the reader or the judge.

## Borrowing from a reference: teardown (needs ffmpeg)

```
python3 teardown.py reference.mp4 --out /somewhere/teardown.json
```

It measures cuts, extracts frames over time, and writes a question (`<out>.prompt.txt` next to the output file). Give the frames and the question to a sub-agent that can see images (or answer yourself if you can see images), save the answer as `answer.json`, then run `teardown.py reference.mp4 --out /somewhere/teardown.json --answer answer.json`.

- Check the shot count first: if the frames clearly show more shots than were measured, re-run with `--threshold 0.04` (dark, low-contrast footage hides cuts); raise it if there are too many.
- For films driven by dialogue add `--subs film.srt`; if the skeleton it chose is wrong, re-run with `--skeleton C2`.

Then:

```
python3 fit.py --idea "…" --seconds 60 --like /somewhere/teardown.json --out /somewhere/fit
```

`--like` fits only the reference's skeleton and rescales each beat's share and each shot's length to your length; the plan then cuts the same way. What is borrowed is the skeleton and the rhythm; picture and story must be the user's own. Do not use it to copy a creator's video shot by shot.

## The story already exists, or it feels flat

Lay it into the closest skeleton as a beat sheet, run the check and the blind read. Then ask three questions: can it be said in one sentence; is there a beat in the middle where the situation turns; does the protagonist get out of the lowest point by their own action. For mood-driven films ask instead: does the feeling rise and fall; does the recurring thing mean something different each time it returns.

Three remedies for flatness: replace every "and then" with "but" or "therefore" (F3); add something the audience knows and a character does not (E6); move the best image to the front and tell the rest as a flashback (D1).

## Working with millen-vfreel and millen-tunereel

This skill works alone. It is also one of three in millen-reels:
- millen-vfreel (code-animation explainer videos) calls `fit.py --type voiceover`, `check.py`, `narrate.py --check` and `blindread.py` from its own episode folder before writing a script, and records the skeleton as `plotreel:<id> <name>`. Keep those scripts' arguments and exit codes (0 passed, 1 failed, 2 waiting for an answer) as they are.
- millen-tunereel chooses and lays the music. If the user wants a track chosen for a film, that is its job; `roughcut.py --music` only lays a bed under a rough cut.

## Limits, honestly

- The programs can check only form (check), whether the intent can be read (blind read), whether the plan follows the rules (plan), and cuts, lengths and silences (verify). They cannot tell whether the film is good; a person still has to watch. Every failure can be overridden by writing a reason: the rules are reminders, not a mould.
- The shots, cuts and sound pre-filled for each beat are the usual practice, mostly marked as rules of thumb. Treat them as reminders, not answers.
- Cut detection looks for sudden picture change: dissolves and hidden cuts are missed, dark low-contrast footage can hide hard cuts, fast whip pans can add false ones. Check teardown and verify shot counts against the frames.
- The blind reader and judge are models and can misread. A mismatch is worth a second look; a match does not prove an audience will follow. It is a second pair of eyes, not a gate.
- The library paraphrases each original author's method; nobody has watched every film example. Check the book or the film before quoting it.
- Entries numbered `N…` were added later and their type tags are unreviewed: `fit.py` and `teardown.py` do not pick them on their own and `pick.py` ranks them lower; to use one, run `beats.py <id>`, or `teardown.py --skeleton <id>`. Feature-length structures do not compress to a few minutes, and selection will not suggest them for short films.

Optional setup (an outside model command, your own list of shots AI gets wrong) is in `README.md` under "How a run goes". After changing programs or data, run `python3 selftest.py` and `python3 build.py`.
