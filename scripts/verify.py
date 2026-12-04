#!/usr/bin/env python3
"""After a video is cut, measure its real cuts and silences and compare them with the production sheet (or beat sheet): where the hook and the turns landed, whether the rhythm is right, whether the sound broke.
Usage: verify.py video.mp4 plan.json [--threshold 0.08]     Exit code 0 = it matches. Besides cuts, shot lengths and silences, a total length more than 1 second off the plan also counts as a mismatch.

Blind read of the cut (does the finished cut still tell the story?), with a reader and a judge who know nothing of the plan:
  verify.py cut.mp4 plan.json --frames DIR                  takes a frame at the middle of every beat (and one at 1 s), writes the reader's question into DIR
  verify.py cut.mp4 plan.json --frames DIR --answer a.json  prints the judge's question: the reader's answer against the plan's intent
  verify.py cut.mp4 plan.json --frames DIR --answer a.json --judge v.json   prints the comparison item by item; exit code 0 = everything matches
  Bare a.json and v.json not found in the current folder are looked for in DIR, so they can sit with the frames.
  The intent (opening_question, ending_answer, idea, feeling, each beat's should_achieve) comes from the plan, or from --sheet beats.json when the plan lacks it."""
import argparse, json, pathlib, subprocess, sys
from common import ArgumentParser      # usage errors exit 1: exit 2 means "waiting for an answer"
from common import LANG, load_library, read_json, duration, find_cuts, find_silences, trend_ok, rhythm_driven, require_ffmpeg, add_lang_arg, t, join, label
from common import KEY_TO_ZH, ask_model, dump_json, extract_json, read_answer, answer_path, short_name, to_en, validate_shots, resolve_footage_paths
CUTTING = {"hard-cut", "match-cut", "jump-cut", "whip-cut"}      # cut-ins that must show up as a real cut in the video
SOFT = {"dissolve", "black"}      # slow transitions (a cross-dissolve, a fade out and in): no single frame changes enough to be found as a cut
# ---- blind read of a cut: frames at the beats, a reader with no context, a judge comparing with the plan's intent ----
CUT_KEYS = ["per_frame", "first_three_seconds", "question_after_three_seconds", "turns", "ending", "story_in_one_sentence", "feeling_after", "confusing_parts"]
def plan_beats(plan):
    """The plan's beats in order: [{"name", "start", "end"}] (from its shots, or a beat sheet's beats)."""
    if plan.get("shots"):
        order = list(dict.fromkeys(m["beat"] for m in plan["shots"]))
        return [{"name": n, "start": min(m["start"] for m in plan["shots"] if m["beat"] == n), "end": max(m["end"] for m in plan["shots"] if m["beat"] == n)} for n in order]
    return [{"name": x["name"], "start": x["start"], "end": x["end"]} for x in plan.get("beats") or []]
def cut_frames(video, beats, total, folder):
    """A frame at 1 s (the hook) and one in the middle of every beat: [(n, seconds, label, path)]."""
    folder = pathlib.Path(folder); folder.mkdir(parents=True, exist_ok=True)
    for f in folder.glob("[0-9][0-9]_*s.jpg"): f.unlink()      # only the frames this program took last time
    times = [(min(1.0, total / 2), t("verify.frame_opening"))] + [((x["start"] + x["end"]) / 2, x["name"]) for x in beats if (x["start"] + x["end"]) / 2 < total] + [(max(total - 1.0, 0.0), t("verify.frame_ending"))]
    out = []
    for i, (x, name) in enumerate(sorted(times), 1):
        f = folder / f"{i:02d}_{x:.1f}s.jpg"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", f"{x:.2f}", "-i", str(video), "-frames:v", "1", "-vf", "scale=640:-2", "-q:v", "4", "-y", str(f)], capture_output=True)
        if f.exists(): out.append((i, round(x, 1), name, str(f)))
    return out
def cut_prompt(frames, total):
    keys = [KEY_TO_ZH.get(k, k) for k in CUT_KEYS] if LANG == "zh" else CUT_KEYS
    listing = "\n".join(t("verify.frame_line", n=n, x=x, file=pathlib.Path(f).name) for n, x, _, f in frames)
    return t("verify.cut_prompt", seconds=round(total, 1), frames=listing, keys=json.dumps(keys, ensure_ascii=False))
def cut_intent(plan, sheet, skel, beats):
    """What the author meant, and the items the judge rules on: hook, each beat that says what it should achieve, ending, whole story, feeling."""
    src = lambda k: (plan.get(k) or (sheet or {}).get(k) or "")
    by_name = {x.get("name"): x for x in (sheet or {}).get("beats") or [] if isinstance(x, dict)}
    lib = {short_name(b["name"]): b.get("function", "") for b in skel.get("beats") or []}
    intent = {"hook_and_owed_question": src("opening_question"), "what_the_ending_answers": src("ending_answer"), "idea": src("idea")}
    items = [t("blindread.item_hook")]
    for x in beats:
        goal = (by_name.get(x["name"]) or {}).get("should_achieve") or lib.get(short_name(x["name"]), "")
        if goal: items.append(t("verify.item_beat", name=x["name"], start=x["start"], end=x["end"], goal=goal))
    items += [t("blindread.item_ending"), t("blindread.item_story")]
    feeling = src("feeling")
    if len(str(feeling)) >= 2 and not any(m in str(feeling).lower() for m in ("\u76f2\u8bfb\u4f1a\u62ff\u5b83\u5bf9", "the blind read will be checked against it")):
        intent["intended_feeling"] = feeling; items.append(t("blindread.item_feeling"))
    missing = [k for k in ("opening_question", "ending_answer", "idea") if not src(k)]
    return intent, items, missing
def blind_read(a, plan, skel):
    total = duration(a.video) or sys.exit(t("verify.no_duration"))
    beats = plan_beats(plan); sheet = read_json(a.sheet, "verify.what_sheet") if a.sheet else None
    folder = pathlib.Path(a.frames) if a.frames else None
    if a.answer: answer = read_answer(a.answer, dict, [k for k in CUT_KEYS if k != "per_frame"], look_in=[folder])
    else:
        frames = cut_frames(a.video, beats, total, folder)
        if not frames: sys.exit(t("verify.no_frames", video=a.video))
        prompt = cut_prompt(frames, total)
        answer = to_en(extract_json(ask_model(prompt, [f for *_, f in frames]), dict))
        if not isinstance(answer, dict):
            pf = folder / t("verify.file_prompt"); pf.write_text(prompt, encoding="utf-8")
            print(t("verify.frames_done", count=len(frames), folder=folder, prompt=pf, video=a.video, plan=a.plan, answer=answer_path(folder))); sys.exit(2)
    intent, items, missing = cut_intent(plan, sheet, skel, beats)
    if missing: print(t("verify.intent_missing", fields=join(missing)), file=sys.stderr)
    judge_q = t("verify.judge_prompt", intent=dump_json(intent), answer=dump_json({k: v for k, v in answer.items() if k != "per_frame"}), count=len(items), items="\n".join(f"{i}. {x}" for i, x in enumerate(items, 1)))
    if a.verdict: verdict = read_answer(a.verdict, list, look_in=[folder])
    else:
        verdict = to_en(extract_json(ask_model(judge_q), list))
        if not isinstance(verdict, list):
            print(judge_q); print(t("verify.give_to_judge", video=a.video, plan=a.plan, frames=a.frames or "DIR", answer=a.answer or answer_path(folder), verdict=answer_path(folder, "common.verdict_file")), file=sys.stderr); sys.exit(2)
    if len(verdict) != len(items) or not all(isinstance(x, dict) and isinstance(x.get("matches"), bool) for x in verdict): sys.exit(t("blindread.bad_verdict", count=len(items), got=len(verdict)))
    print(t("blindread.reader_header"))
    for k in CUT_KEYS[1:-1]: print(t("blindread.reader_line", key=t("blindread.q_" + k), value=answer.get(k, "")))
    print(t("blindread.vs_intent")); bad = 0
    for x in verdict:
        ok = bool(x.get("matches")); bad += not ok
        print(t("blindread.item_ok" if ok else "blindread.item_bad", item=x.get("item", ""), diff=x.get("difference", "")))
    confusing = answer.get("confusing_parts") or []
    if confusing:
        print(t("blindread.confusing_header", n=len(confusing)))
        for x in confusing[:8]: print(t("blindread.confusing_line", text=x))
    print(t("verify.cut_some_mismatch", bad=bad) if bad else t("verify.cut_all_match"))
    sys.exit(1 if bad else 0)
def main():
    p = ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("video"); p.add_argument("plan"); p.add_argument("--threshold", "--阈值", dest="threshold", type=float, default=0.08)
    p.add_argument("--frames", "--抽帧", dest="frames"); p.add_argument("--answer", "--答", dest="answer"); p.add_argument("--judge", "--verdict", "--判", dest="verdict")
    p.add_argument("--sheet", "--节拍稿", dest="sheet")
    add_lang_arg(p)
    a = p.parse_args(); require_ffmpeg()
    plan = read_json(a.plan, "verify.what_plan")
    if "shots" in plan:      # hand-written plans: start and end are required, the rest has defaults
        validate_shots(plan["shots"], a.plan)
        for i, m in enumerate(plan["shots"]):
            m.setdefault("shot_no", i + 1); m["beat"] = m.get("beat") or "-"; m["cut_in"] = m.get("cut_in") or ("opening" if i == 0 else "hard-cut")
        resolve_footage_paths(plan["shots"], a.plan)      # relative footage paths are the plan folder's, not the current folder's
    library = {x["id"]: x for x in load_library()}; skel = library.get(plan.get("skeleton"), {})
    if a.frames or a.answer: blind_read(a, plan, skel); return
    total = duration(a.video) or sys.exit(t("verify.no_duration"))
    cuts = find_cuts(a.video, a.threshold); edges = [0.0] + cuts + [round(total, 2)]
    segs = [(edges[i], edges[i + 1]) for i in range(len(edges) - 1)]
    if "shots" in plan:
        order = list(dict.fromkeys(m["beat"] for m in plan["shots"]))
        beats = [{"name": n, "start": min(m["start"] for m in plan["shots"] if m["beat"] == n), "end": max(m["end"] for m in plan["shots"] if m["beat"] == n),
                  "cut_in": next(m["cut_in"] for m in plan["shots"] if m["beat"] == n), "planned_shots": sum(m["beat"] == n for m in plan["shots"])} for n in order]
        planned_cuts = [(m["start"], m["cut_in"], m["shot_no"]) for m in plan["shots"][1:]]
        longest_planned = max(m["end"] - m["start"] for m in plan["shots"])
    else:
        beats = [{"name": x["name"], "start": x["start"], "end": x["end"], "cut_in": None, "planned_shots": None} for x in plan.get("beats") or []]; planned_cuts = []; longest_planned = None
    fails, notes = [], []
    planned = plan.get("seconds") if isinstance(plan.get("seconds"), (int, float)) else max([m["end"] for m in plan.get("shots") or []] + [x["end"] for x in beats] + [0])
    print(t("verify.summary", length=total, planned=planned, count=len(segs), avg=total / len(segs), first_cut=cuts[0] if cuts else "—") + "\n")
    if planned and abs(total - planned) > 1: fails.append(t("verify.length_off", diff=total - planned))
    avgs = []
    width = max([len(x["name"]) for x in beats] + [4])
    print(t("verify.table_head", pad=" " * (width - 4)))
    for x in beats:
        inside = [d for d in segs if d[0] < x["end"] - 0.2 and d[1] > x["start"] + 0.2]
        avg_len = sum(min(d[1], x["end"]) - max(d[0], x["start"]) for d in inside) / max(len(inside), 1); avgs.append(avg_len)
        near = min(cuts, key=lambda c: abs(c - x["start"])) if cuts and x["start"] > 0 else None
        gap = t("verify.near", near=near, diff=near - x["start"]) if near is not None else "—"
        print(t("verify.row", name=x["name"][:8] if LANG == "zh" else x["name"].ljust(width), start=x["start"], end=x["end"], count=len(inside), avg=avg_len,
                planned_part=t("verify.row_planned", n=x["planned_shots"]) if x["planned_shots"] else "", near=gap))
        if x["start"] > 0 and x["cut_in"] in CUTTING and (near is None or abs(near - x["start"]) > 1.0):
            fails.append(t("verify.no_cut_at_beat", name=x["name"], start=x["start"], cut=label("cut_in", x["cut_in"])) + (t("verify.nearest_is", near=near) if near is not None else ""))
    beat_starts = {x["start"] for x in beats}
    missed = [(at, how, n) for at, how, n in planned_cuts if how in CUTTING and at not in beat_starts and not any(abs(c - at) <= 1.0 for c in cuts)]
    showing = [(at, n, min(cuts, key=lambda c: abs(c - at))) for at, how, n in planned_cuts if how == "no-cut" and any(abs(c - at) <= 1.0 for c in cuts)]
    for at, n, c in showing: fails.append(t("verify.seam_showing", n=n, at=at, cut=c))
    extra = [c for c in cuts if planned_cuts and not any(abs(c - at) <= 1.0 for at, how, _ in planned_cuts if how != "no-cut") and not any(abs(c - at) <= 1.0 for at, _, _ in showing)]
    if missed: notes.append(t("verify.missed", items=join(t("verify.missed_item", n=n, at=at) for at, _, n in missed[:8])))
    with_footage = "shots" in plan and all(m.get("footage") and isinstance(m.get("in_point"), (int, float)) for m in plan["shots"])
    if extra and with_footage:      # a cut-together film: an unplanned cut is usually a cut inside the source footage
        source_cuts, inside, other = {}, [], []
        for c in extra:
            m = next((m for m in plan["shots"] if m["start"] <= c < m["end"]), None)
            src = m["in_point"] + (c - m["start"]) if m else None
            if m and m["footage"] not in source_cuts: source_cuts[m["footage"]] = find_cuts(m["footage"], a.threshold) if pathlib.Path(m["footage"]).exists() else []
            if m and any(abs(src - k) <= 0.5 for k in source_cuts[m["footage"]]): inside.append(t("verify.extra_in_source_item", at=c, no=m["shot_no"], src=src, name=pathlib.Path(m["footage"]).name))
            else: other.append(t("verify.at_seconds", at=c))
        if inside: notes.append(t("verify.extra_in_source", items=join(inside[:8])))
        if other: notes.append(t("verify.extra_footage", items=join(other[:8])))
    elif extra: notes.append(t("verify.extra", items=join(t("verify.at_seconds", at=c) for c in extra[:8])))
    soft = [(at, how) for at, how, _ in planned_cuts if how in SOFT | {"sound-leads"}]
    if soft: notes.append(t("verify.soft", items=join(t("verify.at_seconds", at=at) for at, _ in soft)))
    joins = sorted(set(edges) | {at for at, how in soft if how in SOFT and 0 < at < total})      # a planned dissolve or dip to black ends a stretch too
    longest = max(zip(joins, joins[1:]), key=lambda d: d[1] - d[0])
    line = t("verify.longest", start=longest[0], end=longest[1], length=longest[1] - longest[0])
    if longest_planned and longest[1] - longest[0] > longest_planned + 2: fails.append(line + t("verify.longest_over", planned=longest_planned))
    else: notes.append(line)
    first_max = plan.get("first_shot_max_seconds") or skel.get("first_shot_max_seconds")
    if first_max and (cuts[0] if cuts else total) > first_max + 1:
        (notes if skel and rhythm_driven(skel) or plan.get("first_shot_reason") or plan.get("follows_reference") else fails).append(t("verify.first_shot_late", at=cuts[0] if cuts else total, limit=first_max))
    ok, explain = trend_ok(avgs, plan.get("rhythm_trend") or skel.get("rhythm_trend"))
    if not ok and not plan.get("rhythm_reason"): fails.append(explain.replace(t("verify.word_now"), t("verify.word_measured")))
    silences = find_silences(a.video)
    if silences is None: notes.append(t("verify.no_audio"))
    else:
        allowed = [c["seconds"] for c in plan.get("sound") or [] if c.get("stop_half_beat_early") or c.get("music") in ("stop", "none")]
        for c in plan.get("sound") or []:
            if c.get("music") == "stop" and not any(start - 1.5 <= c["seconds"] <= end + 1.5 for start, end in silences): notes.append(t("verify.no_stop_found", at=c["seconds"]))
        for start, end in silences:
            if start < 0.3 or end > total - 0.3: continue
            planned_stop = any(abs(start - at) <= 1.5 or abs(end - at) <= 1.5 for at in allowed)
            (notes if planned_stop else fails).append(t("verify.silent", start=start, end=end) + t("verify.silent_planned" if planned_stop else "verify.silent_unplanned"))
    print()
    for x in fails: print(t("verify.fail_line", item=x))
    if notes:
        print("\n" + t("verify.notes_head"))
        for x in notes: print(f"  · {x}")
    print("\n" + (t("verify.verdict_ok") if not fails else t("verify.verdict_bad", count=len(fails))) + t("verify.footer"))
    sys.exit(1 if fails else 0)
if __name__ == "__main__": main()
