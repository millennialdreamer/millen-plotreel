#!/usr/bin/env python3
"""Given a skeleton and a film length, write an empty beat sheet (JSON) with seconds for every beat. Fill it in, then give it to check.py.
Usage: beats.py C1 --seconds 60 [--out beat_sheet.json] [--like teardown.json]"""
import argparse, os, sys
from common import ArgumentParser      # usage errors exit 1: exit 2 means "waiting for an answer"
from common import add_lang_arg, beat_names_other_lang, dump_json, join, label, load_library, read_json, t, to_lang


def split_seconds(beats, total):
    """Cut the film at the positions (percent) the library gives; beats without a position share the length equally. Whole seconds, continuous, adding up to the total."""
    n = len(beats)
    has_positions = all(b.get("position") and None not in b["position"] for b in beats)
    if has_positions:
        edges = [round(b["position"][0] / 100 * total) for b in beats] + [total]
        edges[0] = 0
    else:
        edges = [round(i * total / n) for i in range(n)] + [total]
    for i in range(1, n + 1):                       # every beat gets at least 1 second
        if edges[i] <= edges[i - 1]: edges[i] = edges[i - 1] + 1
    if edges[-1] != total:
        return None
    return [(edges[i], edges[i + 1]) for i in range(n)]


def share_length(beat):
    """Length of a beat as a share of the reference film, or None if the beat has no usable share."""
    share = beat.get("share")
    ok = isinstance(share, list) and len(share) == 2 and all(isinstance(v, (int, float)) for v in share)
    return max(0.0, share[1] - share[0]) if ok else None


def main():
    parser = ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("id", help="structure id, e.g. C1")
    parser.add_argument("--seconds", "--秒", dest="seconds", type=int, required=True, help="film length in seconds (at least 3)")
    parser.add_argument("--out", "--出", dest="out", help="write the empty beat sheet here (otherwise print it)")
    parser.add_argument("--like", "--照", dest="like", help="a reference film taken apart by teardown.py: lay out each beat's share and shot rhythm after it")
    add_lang_arg(parser)
    a = parser.parse_args(); a.id = a.id.upper()
    if a.seconds < 3: sys.exit(t("beats.too_short"))
    s = next((x for x in load_library() if x["id"] == a.id), None)
    if not s: sys.exit(t("beats.not_in_library", id=a.id))
    if s.get("kind") != "skeleton" or not s.get("beats"):
        sys.exit(t("beats.not_a_skeleton", id=a.id, name=s["name"], kind=label("kind", s.get("kind")), usage=s.get("summary", "")))
    beats = s["beats"]
    notes, ref, reference_shots = [], None, {}
    if a.like:
        ref = read_json(a.like, "beats.what_teardown")
        if not ref.get("skeleton"): sys.exit(t("beats.teardown_unmerged"))
        if ref.get("skeleton") != s["id"]: sys.exit(t("beats.wrong_skeleton", got=ref.get("skeleton"), got_name=ref.get("skeleton_name", ""), id=s["id"]))
        own_names = [b["name"] for b in s["beats"]]
        rename = {o: n for o, n in zip(beat_names_other_lang(s["id"]), own_names) if o not in own_names}      # a teardown written in the other language
        def canon(name): return rename.get(name, name)
        ref_beats = ref.get("beats") or []
        by_name = {canon(x["name"]): x for x in ref_beats}
        beats = [dict(b, reference_film=by_name[b["name"]].get("in_this_film", ""), reference_length=share_length(by_name[b["name"]])) for b in beats if b["name"] in by_name]
        beats = [b for b in beats if b["reference_length"]]
        if not beats: sys.exit(t("beats.no_beat_match", id=s["id"]))
        if len(beats) < len(s["beats"]):
            kept = {x["name"] for x in beats}
            notes.append(t("beats.note_missing_beats", names=join(b["name"] for b in s["beats"] if b["name"] not in kept)))
        order = [canon(x["name"]) for x in sorted((x for x in ref_beats if share_length(x)), key=lambda x: x["share"][0])]
        if [x for x in order if x in {b["name"] for b in beats}] != [b["name"] for b in beats]: notes.append(t("beats.note_order", order="→".join(order)))
        whole = sum(b["reference_length"] for b in beats); start = 0.0
        for b in beats: b["position"] = [start / whole * 100, (start + b["reference_length"]) / whole * 100]; start += b["reference_length"]
        reference_shots = {canon(x["name"]): x["shot_lengths"] for x in ref_beats if x.get("shot_lengths")}
        notes.append(t("beats.note_reference", source=ref.get("from", ""), seconds=ref["seconds"], hook=ref.get("hook", "").rstrip("。；; "), keeps=ref.get("what_keeps_viewers", "").rstrip("。；; ")))
    seconds = split_seconds(beats, a.seconds)
    if seconds is None:
        notes.append(t("beats.note_too_many_beats", n=len(beats), seconds=a.seconds, how=s.get("how_to_compress", t("beats.not_written"))))
        seconds = [(None, None)] * len(beats)
    if not ref and not all(b.get("position") and None not in b["position"] for b in beats):
        notes.append(t("beats.note_even_split"))
    if seconds[0][0] is not None and a.seconds / len(beats) < 3:
        notes.append(t("beats.note_crowded", how=s.get("how_to_compress", t("beats.not_written"))))
    if s.get("must_keep"): notes.append(t("beats.note_must_keep", names=join(s["must_keep"])))
    beat_key, reason_key = to_lang({"beat": 0, "reason": 0})
    sheet = {"idea": "", "seconds": a.seconds, "types": [], "feeling": t("beats.draft_feeling"),
             "skeleton": s["id"], "skeleton_name": s["name"], "addons": [],
             "opening_question": t("beats.draft_opening_question"), "ending_answer": "",
             "beats": [{"name": b["name"], "start": x, "end": y, "should_achieve": b.get("function", ""),
                        "reference": (t("beats.reference_beat", text=b["reference_film"]) if b.get("reference_film")
                                      else t("beats.example_ref", film=b["example"]["film"], what=b["example"]["what_happens"]) if b.get("example") else ""),
                        "picture": "", "link": "opening" if i == 0 else "", "setups": [], "payoffs": []}
                       for i, (b, (x, y)) in enumerate(zip(beats, seconds))],
             "merged_or_dropped": [], "left_for_next_episode": [], "departs_from_idea": "",
             "reference_shots": reference_shots,
             "how_to_fill": t("beats.how_to_fill", beat_key=beat_key, reason_key=reason_key),
             "notes": notes + ([t("beats.note_common_mistakes", items=join(s["common_mistakes"], t("beats.semicolon")))] if s.get("common_mistakes") else [])}
    text = dump_json(sheet, indent=1)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as f: f.write(text)
        print(t("beats.written", path=a.out))
    else: print(text)


if __name__ == "__main__": main()
