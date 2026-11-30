# Example: waiting out a thunderstorm on the porch

One-line idea: *Summer. A little girl waits out a thunderstorm on the porch of her grandmother's house.* 60 seconds, no dialogue, to be made with AI video.

Every file here is real program output in English mode, unedited. The sub-agents (the one that fitted the idea, the blind readers and the judges) were separate model sessions with no context; their answers are in [`answers/`](answers) (`fit.json` is the answer to `fit/prompt.txt`). The same story run in Chinese is in [`../zh/veranda-rain`](../zh/veranda-rain).

| Step | Files | What to look at |
|---|---|---|
| 0 Fit | [`0_fit.txt`](0_fit.txt), [`fit/`](fit) | From one line, three ways to tell it (Jo-ha-kyū, motif and variation, circular), with a picture suggested for every beat |
| 1 Pick by hand (optional) | [`1_pick.txt`](1_pick.txt) | Which skeletons suit 60 s, no dialogue, by length and type only |
| 2 Write the sheet, check | [`beats_round1.json`](beats_round1.json), [`2_check.txt`](2_check.txt) | The author took the story further with Qi-cheng-zhuan-he (C1, first in step 1) and made it their own: a girl who wants to catch a dragonfly. The net and the red dragonfly planted in Qi pay off in Zhuan |
| 3 Blind read, round 1 | [`3_blindread_round1.txt`](3_blindread_round1.txt) | Four items match; the ending does not: the reader never saw her run after the dragonfly |
| 3 Blind read, round 2 | [`beats.json`](beats.json), [`3_blindread.txt`](3_blindread.txt) | Only the last picture was changed (she now runs barefoot after it). A new reader and a new judge: all five items match |
| 3′ A sheet that drifted | [`beats_off.json`](beats_off.json), [`3_blindread_off.txt`](3_blindread_off.txt) | Same intent, pictures that drifted into waiting and eating watermelon: the form check passes everything; the blind read finds 3 items that do not match |
| 4 Plan draft | [`plan_draft.json`](plan_draft.json), [`4_plan_draft_check.txt`](4_plan_draft_check.txt) | The program's draft: no pictures written yet, so the check fails |
| 5 Finished plan | [`plan.json`](plan.json), [`5_plan_check.txt`](5_plan_check.txt) | 10 shots, 6 clips to generate, each with where its first frame comes from, its end frame, its likely failure and the workaround |
| 6 Verify | [`6_verify_demo.txt`](6_verify_demo.txt) | See below |

## About step 3

`beats_off.json` is a deliberate counter-example. The author's intent is unchanged (a girl who wants to catch a dragonfly; it comes to her by itself; she lets it be), but the pictures drifted into waiting for the rain and eating watermelon. The seconds run on, all four beats are there, nothing invisible is written: the form check finds nothing wrong. Only a reader who does not know the intent, reading the pictures literally, shows that what was written is not the film that was meant.

Round 1 of the good sheet shows the other use: a small gap. The reader got the hook, the turn and the feeling, but the last picture had her only watching the dragonfly, so the ending the author meant (she runs after it and leaves the net) was not on screen. One picture changed; round 2 matched.

The readers are models; the same sheet read twice can be read differently. A mismatch is worth a second look; a match does not prove an audience will follow.

## About steps 4 and 5

Shot sizes, camera moves and cuts in the draft are the usual practice for each beat of Qi-cheng-zhuan-he. The finished plan cut the draft's 16 shots to 10 and changed most sizes and cuts. The draft is a starting point; the checks are what help: they stop a clip with no end frame, a join that does not match its cut, a clip scheduled before the clip it depends on.

## About step 6

This film was not actually generated. `6_verify_demo.txt` comes from a **test-pattern video** cut to the plan's timings, but deliberately missing the cut at 39 s, with an extra cut at 56 s and one second of sound dropped at 50 s. Verify reports all three.
