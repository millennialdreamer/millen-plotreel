# Borrowing from a reference: teardown (needs ffmpeg)

A reference page of [SKILL.md](../SKILL.md): that page gives the order of the steps and links here; this one holds the full detail. Run the commands in the skill's `scripts/` folder.

```
python3 teardown.py reference.mp4 --out /somewhere/teardown.json
```

It measures cuts, extracts frames over time, and writes a question (`<out>.prompt.txt` next to the output file). Give the frames and the question to a sub-agent that can see images (or answer yourself if you can see images), save the answer as `answer.json` next to the output file, then run `teardown.py reference.mp4 --out /somewhere/teardown.json --answer /somewhere/answer.json` (a bare `answer.json` not found in the current folder is looked for in the output file's folder).

- Check the shot count first: if the frames clearly show more shots than were measured, re-run with `--threshold 0.04` (dark, low-contrast footage hides cuts); raise it if there are too many.
- For films driven by dialogue add `--subs film.srt`; if the skeleton it chose is wrong, re-run with `--skeleton C2`.

Then:

```
python3 fit.py --idea "…" --seconds 60 --like /somewhere/teardown.json --out /somewhere/fit
```

`--like` fits only the reference's skeleton and rescales each beat's share and each shot's length to your length; the plan then cuts the same way. What is borrowed is the skeleton and the rhythm; picture and story must be the user's own. Do not use it to copy a creator's video shot by shot.
