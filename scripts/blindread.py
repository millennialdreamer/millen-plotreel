#!/usr/bin/env python3
"""Blind read: a reader who knows nothing of the author's plan sees only the pictures of the beat sheet and says what it reads; then each point is checked against the author's own intent.
The health check (check.py) tests form; this step tests whether what you meant to shoot and what the sheet shows agree.

With no outside model configured (the default) it takes three steps; the reader and the judge are sub-agents with no context:
  blindread.py sheet.json --question                                 print the questions for the reader -> give them to a sub-agent, save its answer as answer.json
  blindread.py sheet.json --answer answer.json                       print the questions for the judge -> give them to another sub-agent, save its answer as verdict.json
  blindread.py sheet.json --answer answer.json --judge verdict.json  print the comparison; exit code 0 = everything matches
Save answer.json and verdict.json next to the sheet: a bare name not found in the current folder is looked for in the sheet's folder.
With a "model_command" configured (local/local.json or the environment variable PLOTREEL_LLM_CMD), blindread.py sheet.json does it all in one step.
A narration sheet from narrate.py (lines.json) works the same way: the reader then sees only the sentences of the narration, in order."""
import argparse, json, pathlib, sys
from common import ArgumentParser      # usage errors exit 1: exit 2 means "waiting for an answer"
from common import KEY_TO_ZH, LANG, MESSAGES, add_lang_arg, ask_model, beat_names_other_lang, dump_json, extract_json, join, load_library, read_answer, answer_path, read_json, rhythm_driven, short_name, t, to_en
# The keys the reader answers with; the last one is an array, the rest are one sentence each.
QUESTION_KEYS = ["first_three_seconds", "question_after_three_seconds", "turns", "fastest_and_where_it_stops", "ending", "story_in_one_sentence", "feeling_after", "confusing_parts"]
# What beats.py leaves in "feeling" until the author fills it in (Chinese and English templates)
FEELING_PLACEHOLDERS = ("盲读会拿它对", "the blind read will be checked against it")
def prompt_keys():
    return [KEY_TO_ZH.get(k, k) for k in QUESTION_KEYS] if LANG == "zh" else QUESTION_KEYS
def question_prompt(sheet):
    beats = "\n".join(t("blindread.beat_line", start=x["start"], end=x["end"], picture=x["picture"]) for x in sheet["beats"])
    return t("blindread.question_prompt", seconds=sheet["seconds"], beats=beats, keys=json.dumps(prompt_keys(), ensure_ascii=False))
def beat_name(beat): return str(beat.get("name") or "")
def key_beat_names(skeleton, beats):
    """The skeleton's must-keep beat names, as written in the language the sheet's beats are in."""
    must_keep = skeleton.get("must_keep") or []
    if not must_keep: return must_keep
    lib_names = [b["name"] for b in skeleton.get("beats") or []]
    sheet_names = [beat_name(x) for x in beats]
    other = beat_names_other_lang(skeleton["id"])
    # A sheet written in the other language: match it against the same beats' names in that language (same order)
    if not (len(other) == len(lib_names) and not any(short_name(n) in m for n in lib_names for m in sheet_names)
            and any(short_name(n) and short_name(n) in m for n in other for m in sheet_names)): return must_keep
    out = []
    for n in must_keep:
        i = next((i for i, b in enumerate(lib_names) if n == short_name(b) or n in b), None)
        out.append(short_name(other[i]) if i is not None else n)
    return out
def judge_criteria(sheet, skeleton):
    """What the author meant (a dict) and the list of points the judge must rule on."""
    beats = sheet["beats"]; sep = t("blindread.sep")
    must_keep = skeleton.get("must_keep") or []; keep_names = key_beat_names(skeleton, beats)
    intent = {"hook_and_owed_question": (sheet.get("opening_question") or ""), "what_the_ending_answers": (sheet.get("ending_answer") or ""), "idea": (sheet.get("idea") or ""),
              "key_beat": join(must_keep) or t("blindread.no_key_beat"), "key_beat_picture": sep.join(x["picture"] for x in beats if any(n in beat_name(x) for n in keep_names))}
    feeling = (sheet.get("feeling") or ""); has_feeling = len(feeling) >= 2 and not any(m in str(feeling).lower() for m in FEELING_PLACEHOLDERS)
    if has_feeling: intent["intended_feeling"] = feeling
    if rhythm_driven(skeleton): second = t("blindread.item_rhythm", beats=sep.join(t("blindread.beat_span", name=x["name"], start=x["start"], end=x["end"]) for x in beats))
    else: second = t("blindread.item_reversal")
    items = [t("blindread.item_hook"), second, t("blindread.item_ending"), t("blindread.item_story")] + ([t("blindread.item_feeling")] if has_feeling else [])
    return intent, items
def judge_prompt(sheet, answer, skeleton):
    intent, items = judge_criteria(sheet, skeleton)
    return t("blindread.judge_prompt", intent=dump_json(intent), answer=dump_json(answer), count=len(items), items="\n".join(f"{i}. {x}" for i, x in enumerate(items, 1)))
# ---- a narration sheet (narrate.py): the reader gets only the sentences, in order; the judge gets the same intent and items ----
def narration_prompt(d):
    lines = "\n".join(t("blindread.narration_line", n=i, text=x.get("text", "")) for i, x in enumerate(d["lines"], 1))
    return t("blindread.narration_question_prompt", seconds=d.get("seconds"), lines=lines, keys=json.dumps(prompt_keys(), ensure_ascii=False))
def narration_as_sheet(d):
    """The narration sheet seen as a beat sheet: each beat's "picture" is what is said in it (the judge compares the key beat with it)."""
    beats = [dict(b, picture=" ".join(x.get("text", "") for x in d["lines"] if x.get("beat") == b.get("name"))) for b in d.get("beats") or []]
    return dict(d, beats=beats)
def narration_judge_prompt(sheet, answer, skeleton):
    intent, items = judge_criteria(sheet, skeleton)
    return t("blindread.narration_judge_prompt", intent=dump_json(intent), answer=dump_json(answer), count=len(items), items="\n".join(f"{i}. {x}" for i, x in enumerate(items, 1)))
def main():
    p = ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("beat_sheet"); p.add_argument("--question", "--题", dest="question", action="store_true"); p.add_argument("--answer", "--答", dest="answer"); p.add_argument("--judge", "--verdict", "--判", dest="verdict")
    add_lang_arg(p)
    a = p.parse_args()
    sheet = read_json(a.beat_sheet, "blindread.what_beat_sheet")
    skeleton = next((x for x in load_library() if x["id"] == sheet.get("skeleton")), None) or sys.exit(t("blindread.unknown_skeleton"))
    narration = "lines" in sheet      # a narration sheet from narrate.py: the reader sees only what is said
    if narration:
        if not sheet["lines"] or any(not (x.get("text") or "").strip() for x in sheet["lines"]): sys.exit(t("blindread.narration_no_text"))
        reader_prompt = narration_prompt(sheet); sheet = narration_as_sheet(sheet)
    else: reader_prompt = question_prompt(sheet)
    if a.question: print(reader_prompt); return
    folder = pathlib.Path(a.beat_sheet).parent      # answers live next to the sheet, not in the skill folder
    if a.answer: answer = read_answer(a.answer, dict, QUESTION_KEYS, look_in=[folder])
    else:
        answer = to_en(extract_json(ask_model(reader_prompt), dict))
        if not isinstance(answer, dict): sys.exit(t("blindread.no_model", sheet=a.beat_sheet, answer=answer_path(folder)))
    if a.verdict: verdict = read_answer(a.verdict, list, look_in=[folder])
    else:
        judge = narration_judge_prompt if narration else judge_prompt
        verdict = to_en(extract_json(ask_model(judge(sheet, answer, skeleton)), list))
        if not isinstance(verdict, list):
            print(judge(sheet, answer, skeleton))
            print(t("blindread.give_to_judge", sheet=a.beat_sheet, answer=a.answer or answer_path(folder), verdict=answer_path(folder, "common.verdict_file")), file=sys.stderr); sys.exit(2)
    count = len(judge_criteria(sheet, skeleton)[1])
    if len(verdict) != count or not all(isinstance(x, dict) and isinstance(x.get("matches"), bool) for x in verdict):
        sys.exit(t("blindread.bad_verdict", count=count, got=len(verdict)))
    print(t("blindread.narration_reader_header" if narration else "blindread.reader_header"))
    for k in QUESTION_KEYS[:-1]: print(t("blindread.reader_line", key=t(("blindread.nq_" + k) if narration and ("blindread.nq_" + k) in MESSAGES else ("blindread.q_" + k)), value=answer.get(k, '')))
    confusing = answer.get(QUESTION_KEYS[-1]) or []
    print(t("blindread.vs_intent"))
    bad = 0
    for x in verdict:
        ok = bool(x.get("matches")); bad += not ok
        print(t("blindread.item_ok" if ok else "blindread.item_bad", item=x.get("item", ""), diff=x.get("difference", "")))
    if confusing:
        print(t("blindread.confusing_header", n=len(confusing)))
        for x in confusing[:8]: print(t("blindread.confusing_line", text=x))
        if len(confusing) > 8: print(t("blindread.confusing_more", n=len(confusing) - 8))
    print(t("blindread.narration_some_mismatch" if narration else "blindread.some_mismatch", bad=bad) if bad else t("blindread.all_match"))
    sys.exit(1 if bad else 0)
if __name__ == "__main__": main()
