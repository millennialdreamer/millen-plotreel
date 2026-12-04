# Footage check (footage.py, needs ffmpeg)

A reference page of [SKILL.md](../SKILL.md): that page gives the order of the steps and links here; this one holds the full detail. Run the commands in the skill's `scripts/` folder.

```
python3 footage.py /somewhere/clips --out /somewhere/health
```

**Footage check** (`footage.py`): writes `footage.json` and a readable report. Per clip: length, size, frame rate, sound; black stretches, frozen stretches (frames that do not change at all), very dark or very bright stretches, silences, scene cuts inside the clip; and the usable ranges (the clip minus black, very dark and very bright stretches, split at its scene cuts, at least 1 s). Frozen stretches are listed but stay usable: a locked-off shot where nothing moves (animation, slides, screen recordings) looks exactly like a stuck recording, so look at them, and add `--exclude-frozen` for footage that should always move. Shake and focus are not measured. Use it before fitting, and keep in and out points inside the usable ranges.

- `fit.py --footage /somewhere/clips --health /somewhere/health/footage.json`: the question lists each clip's usable stretches, and any stretch the reader picks over black, frozen or badly exposed footage is moved into the usable range it overlaps most (shortened if the range is shorter); every move is printed.
