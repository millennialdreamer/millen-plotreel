# Fit: from an idea, a script or footage to beat sheets

A reference page of [SKILL.md](../SKILL.md): that page gives the order of the steps and links here; this one holds the full detail. Run the commands in the skill's `scripts/` folder.

```
python3 fit.py --idea "Summer. A girl waits out a thunderstorm on her grandmother's porch." --seconds 60 --out /somewhere/fit
python3 fit.py --script /somewhere/script.txt --out /somewhere/fit
python3 fit.py --footage /somewhere/clips --out /somewhere/fit          # needs ffmpeg; run footage.py first and add --health, see footage.md
```

With no outside model configured, it writes `prompt.txt` into the output folder (for footage it also extracts frames into `frames/`) and exits with code 2. Give the question to a sub-agent with no context (one that can see images, for footage), have it save only the JSON as `answer.json` in the output folder, and run the same command again with `--answer /somewhere/fit/answer.json`: the exact command is printed. The programs run from the skill's `scripts/` folder, so a bare `answer.json` there would be inside the skill; a bare name that is not in the current folder is looked for in the output folder instead.
It then reports how well each skeleton fits, how many beats matched, which beats the material lacks, and what in the material went unused, and writes `version_A.json`, `version_B.json` …

- **Idea**: the picture in each beat is a suggestion, not a decision. Change it to what the user means.
- **Script**: beats marked `to-add` are not in the original. If the key beat itself has to be added, the skeleton does not really fit; move to the next version.
- **Footage**: also writes `plan_A.json`, with the clip and the seconds used for every shot. Beats no footage covers need a reshoot, or another skeleton.
- With a teardown of a reference video, add `--like teardown.json`: it fits only that skeleton and takes beat proportions and shot rhythm from the reference. For ideas and scripts only, not with `--footage`.
- At most 40 clips at a time, common video formats only (mp4, mov, mkv, webm …); a script of at most 30,000 characters; split longer ones by episode or scene.
