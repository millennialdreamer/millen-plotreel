#!/usr/bin/env python3
"""After a video is cut, measure its real cuts and silences and compare them with the production sheet (or beat sheet): where the hook and the turns landed, whether the rhythm is right, whether the sound broke.
Usage: verify.py video.mp4 plan.json [--threshold 0.08]     Exit code 0 = it matches. Besides cuts, shot lengths and silences, a total length more than 1 second off the plan also counts as a mismatch."""
import argparse, sys
from common import LANG, load_library, read_json, duration, find_cuts, find_silences, trend_ok, rhythm_driven, require_ffmpeg, add_lang_arg, t, join, label
CUTTING = {"hard-cut", "match-cut", "jump-cut", "whip-cut", "black"}      # cut-ins that must show up as a real cut in the video
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("video"); p.add_argument("plan"); p.add_argument("--threshold", "--阈值", dest="threshold", type=float, default=0.08)
    add_lang_arg(p)
    a = p.parse_args(); require_ffmpeg()
    plan = read_json(a.plan, "verify.what_plan"); library = {x["id"]: x for x in load_library()}; skel = library.get(plan.get("skeleton"), {})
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
        beats = [{"name": x["name"], "start": x["start"], "end": x["end"], "cut_in": None, "planned_shots": None} for x in plan["beats"]]; planned_cuts = []; longest_planned = None
    fails, notes = [], []
    print(t("verify.summary", length=total, planned=plan["seconds"], count=len(segs), avg=total / len(segs), first_cut=cuts[0] if cuts else "—") + "\n")
    if abs(total - plan["seconds"]) > 1: fails.append(t("verify.length_off", diff=total - plan["seconds"]))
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
    if extra: notes.append(t("verify.extra", items=join(t("verify.at_seconds", at=c) for c in extra[:8])))
    soft = [(at, how) for at, how, _ in planned_cuts if how in ("dissolve", "sound-leads")]
    if soft: notes.append(t("verify.soft", items=join(t("verify.at_seconds", at=at) for at, _ in soft)))
    longest = max(segs, key=lambda d: d[1] - d[0])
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
