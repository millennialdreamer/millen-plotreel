# Limits, honestly

A reference page of [SKILL.md](../SKILL.md): that page gives the order of the steps and links here; this one holds the full detail. Run the commands in the skill's `scripts/` folder.

- The programs can check only form (check), whether the intent can be read (blind read), whether the plan follows the rules (plan), and cuts, lengths and silences (verify). They cannot tell whether the film is good; a person still has to watch. Every failure can be overridden by writing a reason: the rules are reminders, not a mould.
- The shots, cuts and sound pre-filled for each beat are the usual practice, mostly marked as rules of thumb. Treat them as reminders, not answers.
- Cut detection looks for sudden picture change: dissolves and hidden cuts are missed, dark low-contrast footage can hide hard cuts, fast whip pans can add false ones. Check teardown and verify shot counts against the frames.
- The blind reader and judge are models and can misread. A mismatch is worth a second look; a match does not prove an audience will follow. It is a second pair of eyes, not a gate.
- The library paraphrases each original author's method; nobody has watched every film example. Check the book or the film before quoting it.
- Entries numbered `N…` were added later and their type tags are unreviewed: `fit.py` and `teardown.py` do not pick them on their own and `pick.py` ranks them lower; to use one, run `beats.py <id>`, or `teardown.py --skeleton <id>`. Feature-length structures do not compress to a few minutes, and selection will not suggest them for short films.
