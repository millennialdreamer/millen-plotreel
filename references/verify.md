# After the cut: verify (needs ffmpeg)

A reference page of [SKILL.md](../SKILL.md): that page gives the order of the steps and links here; this one holds the full detail. Run the commands in the skill's `scripts/` folder.

```
python3 verify.py final.mp4 /somewhere/plan.json
```

Measures the real cuts, how many shots each beat really has and how long, where the first cut falls, the longest uncut stretch, and where sound drops out; then reports against the plan: planned cuts that are missing, exposed seams (a cut where the plan joins without one), extra cuts, unplanned silences, planned stops that did not stop, rhythm trends reversed, and a total length more than 1 second off. That is all it can measure; whether the picture shows what it should still needs a person to watch the whole film.

**Blind read of the cut**: does the finished cut still tell the story? `verify.py final.mp4 plan.json --frames /somewhere/cut_frames` takes a frame near the start, one in the middle of every beat and one near the end, and writes a question for a reader who knows nothing of the plan (exit code 2). Give frames and question to a sub-agent that can see images, save its answer in the frames folder, then `--answer /somewhere/cut_frames/answer.json` prints the judge's question: the reader's answer against the intent (`opening_question`, `ending_answer`, `idea`, `feeling`, and each beat's `should_achieve`; add `--sheet beats.json` when the plan lacks them). Give that to another sub-agent, then `--answer /somewhere/cut_frames/answer.json --judge /somewhere/cut_frames/verdict.json` prints each item as matching or not (exit 0 when all match), the same way `blindread.py` does for the beat sheet. You may not be the reader or the judge.
