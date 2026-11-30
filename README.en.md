<p align="center"><img src="docs/img/hero.png" alt="Story Structures: from a one-line idea to a plan you can shoot, cut, and verify" width="100%"></p>

<p align="center"><a href="README.md">中文</a> · <a href="docs/STRUCTURES.md">137 structures</a> · <a href="examples/veranda-rain">Worked example</a> · <a href="CONTRIBUTING.md">Contributing</a></p>

# Story Structures

A story-structure skill for AI agents (Claude Code and similar): **take a one-line idea all the way to a production plan you can shoot, cut, and verify.**

Most story-structure tools stop at a beat sheet. The real work comes after: splitting each beat into shots, deciding how each one cuts in, breaking the film into AI-generated clips, working out where every clip's first frame comes from, and checking whether the final cut matches what you planned. This skill connects those steps, Form and numbers are checked by programs; whether the writing actually reads the way you meant is checked by a reader who has no idea what you intended.

> **Language note.** The structure database, CLI output, and field names are in Chinese. Your agent runs the scripts and answers in your language. Flag names have English aliases (`--seconds`, `--type`, `--out` …); flag values and JSON keys are Chinese. English data is on the roadmap, and help is welcome.

<p align="center"><img src="docs/img/pipeline.png" alt="From an idea, a script, or footage to a verified cut" width="100%"></p>

## What it answers

| Your question | What you get |
|---|---|
| Which structure fits what I have? | **Fit**: give it a one-line idea, a script, or a folder of footage. It matches the best two or three skeletons, lays your content into every beat, and tells you which beats are still missing |
| Is the beat sheet sound? | A checker verifies timing, missing beats, vague writing, "and then" joins, and setups that never pay off |
| Did I write what I meant? | **Blind read**: a reader with no context says what they got from the visuals alone; a judge compares it with your stated intent |
| How do I shoot and cut it? | A shot list: shot size, camera move, duration, how each shot cuts in, where music enters and stops |
| How do I make it with AI video? | Key-image list, screen geography, clips within your model's length limit, where each clip's first frame comes from, its end pose, and its likely failure |
| What can this footage become? | Fit assigns each shot a clip with in and out points; **roughcut** assembles them into a hard-cut edit |
| Does the final cut match? | **Verify**: measures real cuts and silences. Missed cuts, a visible seam where clips should join, dropped ambience |
| Why does that video work? Can I borrow it? | **Teardown**: its skeleton, beat timings, shot lengths, and hook, rescaled to your own length |

## Install

```bash
git clone https://github.com/millennialdreamer/story-structures ~/.claude/skills/story-structures
```

Python 3.9+, no third-party packages. `verify` and `teardown` need `ffmpeg`.

Then just talk to your agent: *"60-second silent short, a girl waiting out a thunderstorm on her grandmother's porch. Build me a structure."* See [SKILL.md](SKILL.md) for the commands.

## What is in the database

137 entries, one file each, in [`data/structures/`](data/structures): 53 skeletons (three-act, story circle, seven-point, kishōtenketsu, jo-ha-kyū, short-drama payoff loop, motif variation, Rashomon-style, trailer three-part …), 53 add-on techniques (dramatic irony, Chekhov's gun, But/Therefore, paywall cliffhangers, J and L cuts …), and 31 archetypes. Each beat of each skeleton carries its function, a scene from a real film, how to compress it to 60 or 15 seconds, common mistakes, conventional shot and cut choices, and where AI video tends to fail.

## What has and has not been verified

The database was researched by AI and spot-checked by a human. 133 entries cite sources. 311 of 320 beats have a film example; a second pass corrected 37 of them, but **nobody has watched every film**. Default shot and cut suggestions are conventions, mostly marked as rules of thumb. Cut detection misses dissolves and can miss hard cuts in dark, low-contrast footage, so check the shot count against the extracted frames. The blind reader and judge are models and can be wrong. The programs check form and numbers. **They cannot tell whether your film is good.**

## What it is not

Not a script generator, not an image or video generator, not a template that makes every film look the same (every rule can be overridden with a written reason), and not a tool for cloning someone else's video shot by shot.

## License

Code: [MIT](LICENSE). Content under `data/`, `docs/`, and `examples/`: [CC BY 4.0](LICENSE-DATA). Structure methods mentioned here, including trademarked names, belong to their authors and rights holders. This project is not affiliated with them; it paraphrases and links to the originals. To really learn a method, read the book.
