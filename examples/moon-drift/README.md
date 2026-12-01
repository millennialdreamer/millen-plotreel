# Example: the Moon is leaving (a 60-second voiceover explainer)

Idea: *The Moon drifts 3.8 cm a year away from Earth; one day it will be too small for total solar eclipses, so go and see the 2027 one.* 60 seconds, one narrator, pictures made with code animation. Skeleton: F7 And–But–Therefore.

Every `.txt` file here is real program output in English mode, unedited. The blind readers and judges were separate model sessions with no context; their answers are in [`answers/`](answers). The same film in Chinese is in [`../zh/moon-drift`](../zh/moon-drift).

| Step | Files | What to look at |
|---|---|---|
| 1 Beat sheet, check | [`beats.json`](beats.json), [`1_check.txt`](1_check.txt) | Three beats: how we know the Moon drifts (And), why that costs us total eclipses (But), the one you can still see (Therefore) |
| 2 Narration slots | [`lines_draft.json`](lines_draft.json), [`2_narrate_draft.txt`](2_narrate_draft.txt) | 15 empty lines, about 4 s and 10 words each; the opening question already on line 1, the last line set to answer it |
| 3 First draft of the text | [`lines_round1.json`](lines_round1.json), [`3_narrate_check_round1.txt`](3_narrate_check_round1.txt) | A typical first draft. Four failures: 69 s instead of 60; a 6-second first line; the opening question answered at 15 s and nothing open for the remaining 54 s; one 9.6-second sentence. Notes: "In this video, let's take a look", and two stretches with nothing new on screen |
| 4 Rewritten, check | [`lines_round2.json`](lines_round2.json), [`4_narrate_check_round2.txt`](4_narrate_check_round2.txt) | All passed: a 2.4-second first line, a new question opened every few lines, each answered later |
| 5 Blind read, round 1 | [`5_blindread_round1.txt`](5_blindread_round1.txt) | Hook and feeling do not match: "The Moon is slowly leaving us" made the reader ask how fast and how we know, not what we lose; ending on "while the Moon is still close enough" made the push feel stretched over 620 million years |
| 6 Rewritten, blind read round 2 | [`lines.json`](lines.json), [`4_narrate_check.txt`](4_narrate_check.txt), [`5_blindread_round2.txt`](5_blindread_round2.txt) | First line now "The Moon is leaving. It's taking something."; the ending now contrasts the Moon's slowness with six minutes of darkness. A new reader and a new judge: hook, ending, whole story and feeling match; the reversal does not |
| 7 Timed from a recording | [`lines_recorded.json`](lines_recorded.json), [`6_narrate_recording.txt`](6_narrate_recording.txt) | The text read in one take by the macOS voice Samantha (`say`, with `[[slnc 300]]` between lines; the recording is not in the repository), cut at its pauses with no subtitles: all 15 boundaries clear. The voice speaks 3.23 words a second, not 2.5: 50.1 s of speech against 64.8 s estimated, 57.5 s in all. Still passes the check |
| 8 Edit plan | [`plan.json`](plan.json), [`plan.srt`](plan.srt), [`7_plan.txt`](7_plan.txt), [`8_verify_roughcut.txt`](8_verify_roughcut.txt) | One shot per line, each cut where its line starts speaking, and the narration as subtitles. Footage is left empty here; for the test a footage map laid in 16 stretches of *Caminandes 2: Gran Dillama* (Blender Foundation, CC BY 3.0; not included), cut with `roughcut.py --voice --subs --snap-to-subs`. `verify.py` on that cut: matches the plan; every planned cut found (mean 0.07 s off, at most 0.3 s); the extra cuts are the film's own |

## What round 2 left open

The reader felt the biggest turn at "You won't be here to see that. But you can be in Egypt on 2 August 2027" (the Therefore beat); the skeleton's key beat is But (tides, the perfect fit, the end of totality). The Chinese run, with its own reader and judge, came out the same way. After two rounds the rule is to stop and report it, so it stays as it is. Read as a finding, not a failure: in an explainer that ends on something the viewer can do, the turn the audience feels most is often the turn towards them. The author could either accept that (and say so) or end But on a sharper surprise.

The check tests form and timing only. It cannot tell whether a question is interesting or whether the narration is accurate; that is why the facts are sourced below and why the blind read exists. Until step 7, seconds are estimates at 2.5 words a second; step 7 replaces them with the recording's.

## Sources for the facts in the narration

- The Moon recedes about 3.8 cm (1.5 in) a year, measured by laser ranging to the reflector Apollo 11 left in 1969: NASA JPL, [Apollo 11 Experiment Continues to Return Valuable Data](https://www.jpl.nasa.gov/news/apollo-11-experiment-continues-to-return-valuable-data/) (1999). More than two metres since 1969 is 3.8 cm × 57 years.
- Tides raised on Earth run ahead of the Moon and pull it onto a wider orbit: [Tidal acceleration](https://en.wikipedia.org/wiki/Tidal_acceleration) (Wikipedia).
- Total solar eclipses begin to disappear in about 620 million years, leaving only annular ("ring") eclipses: D. Benningfield, [The End of the Eclipse](https://eos.org/features/the-end-of-the-eclipse), *Eos*, 26 March 2024. The figure is an estimate; it assumes today's rate holds.
- 2 August 2027: totality near Luxor lasts 6 minutes 22 seconds, the longest total solar eclipse until 2114: [Plan for the 2027 "Eclipse of the Century"](https://skyandtelescope.org/astronomy-news/plan-for-the-2027-eclipse-of-the-century-one-year-from-now/), *Sky & Telescope*.

## Commands (from `scripts/`)

```
python3 check.py ../examples/moon-drift/beats.json
python3 narrate.py ../examples/moon-drift/beats.json --out ../examples/moon-drift/lines_draft.json
python3 narrate.py ../examples/moon-drift/lines.json            # after writing the text: re-time
python3 narrate.py ../examples/moon-drift/lines.json --check
python3 blindread.py ../examples/moon-drift/lines.json --question
python3 blindread.py ../examples/moon-drift/lines.json --answer answers/reader_round2.json --judge answers/judge_round2.json
# step 7-8: voice.wav is your own recording (here: macOS say -v Samantha), not in the repository
python3 narrate.py ../examples/moon-drift/lines_recorded.json --recording voice.wav
python3 narrate.py ../examples/moon-drift/lines_recorded.json --plan ../examples/moon-drift/plan.json
python3 narrate.py ../examples/moon-drift/lines_recorded.json --plan plan_cut.json --footage-map map.json
python3 roughcut.py plan_cut.json --out rough.mp4 --voice voice.wav --subs plan_cut.srt --snap-to-subs
python3 verify.py rough.mp4 plan_cut.json
```
