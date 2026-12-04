# After choosing: the plan

A reference page of [SKILL.md](../SKILL.md): that page gives the order of the steps and links here; this one holds the full detail. Run the commands in the skill's `scripts/` folder.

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
