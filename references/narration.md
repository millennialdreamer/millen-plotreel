# Voiceover films: the narration sheet

A reference page of [SKILL.md](../SKILL.md): that page gives the order of the steps and links here; this one holds the full detail. Run the commands in the skill's `scripts/` folder.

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
