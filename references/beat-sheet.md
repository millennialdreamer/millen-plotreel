# Read the entries, finish the beat sheet, check and blind read

A reference page of [SKILL.md](../SKILL.md): that page gives the order of the steps and links here; this one holds the full detail. Run the commands in the skill's `scripts/` folder.

3. **Read the entries**: read `data/structures/<id>.json` for every skeleton you take further — what each beat must do, the film examples, how to compress, common mistakes. Laying out beats without reading them is guessing.

4. **Finish the beat sheet.** In a fitted version, `link` is still empty and beats marked `to-add` need deciding.
   - `picture`: what the audience can actually see and hear. Not "realises", "grows" or other things no camera can film.
   - `link`: only `but` or `therefore`. Rhythm- or motif-driven skeletons may use `variation`, `faster`, `slower`, `pause`.
   - `setups` / `payoffs`: what this beat plants, what it uses that was planted earlier; anything kept for the next episode goes in `left_for_next_episode`.
   - Beats merged or dropped go in `merged_or_dropped`, with a reason. Follow the `notes` of an empty sheet ("Beats that must not be dropped", "the seconds below are an equal split").
   - Fill `idea`, `types`, `feeling`, `opening_question`, `ending_answer`, `departs_from_idea`: the blind read compares against them.

5. **Check, then blind read.** Fix until the check passes; move on when the blind read matches item by item (four items: hook, reversal — rhythm, for rhythm- and mood-driven skeletons — ending, whole story; a fifth, feeling, if the sheet fills `feeling`).
   ```
   python3 check.py /somewhere/version_A.json            # add --aigc for AI-generated films
   python3 blindread.py /somewhere/version_A.json --question     # give the printed question to a sub-agent with no context; save its answer as /somewhere/answer.json
   python3 blindread.py /somewhere/version_A.json --answer /somewhere/answer.json       # prints the judge's question; give it to another sub-agent, save as /somewhere/verdict.json
   python3 blindread.py /somewhere/version_A.json --answer /somewhere/answer.json --judge /somewhere/verdict.json
   ```
   - Reader and judge must be sub-agents that do not know the intent. You may not be either. Have them write only the JSON into the file.
   - For an item that does not match, change the **picture** until it reads; do not bend the intent fields to fit. But if what the reader got is the story you really want, or the ending cannot answer the opening question anyway, change the intent or the hook.
   - Things the reader found confusing do not block: read each, fix those that affect the main line. At most two rounds; if items still do not match after two, tell the user exactly which.
   - If you cannot start sub-agents: give the user the printed question to answer in a new conversation or another model, or configure an outside model (see README). If neither works, skip this step and say "no blind read" when you deliver. Do not answer it yourself.
