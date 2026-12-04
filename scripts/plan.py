#!/usr/bin/env python3
"""Beat sheet -> production plan: shot list, cuts and rhythm, sound and music, and for AI video the key images, screen geography, the clips to generate and how each one joins the last. Then check the plan.
Usage: plan.py beats.json --out plan.json [--aigc]     draft a plan from a beat sheet that passes check.py
       plan.py plan.json --resplit                     after editing the shots, regroup them into clips to generate (filled-in end frames etc. are kept by shot number)
       plan.py plan.json --check [--aigc]              check and print; exit code 0 = all passed"""
import argparse, os, pathlib, re, subprocess, sys
from common import ArgumentParser      # usage errors exit 1: exit 2 means "waiting for an answer"
from common import (LANG, LANGS, MESSAGES, SHOT_SIZES, CAMERA_MOVES, CUT_INS, MUSIC_CUES, FIRST_FRAMES, add_lang_arg, beat_names_other_lang,
                    dump_json, join, label, labels, load_library, load_risks, read_json, rhythm_driven, short_name, t, trend_ok)
from check import invisible_words
JOIN_OF_FIRST_FRAME = {"new-key-image": "new-first-frame", "from-key-image": "new-first-frame", "from-previous-real-frame": "new-first-frame",
                       "previous-last-frame": "previous-last-frame", "video-extend": "video-extend"}
DEFAULT_CRAFT = {"shot_size": ["medium"], "camera": "static", "shot_seconds": [3, 6], "cut_in": "hard-cut", "pause": False, "music": "bed", "sfx": "",
                 "ai_join": "previous-last-frame", "ai_failure": "", "ai_workaround": "", "why": ""}
def split_even(length, count):
    count = max(1, min(count, length)); base, rest = divmod(length, count)
    return [base + (1 if i < rest else 0) for i in range(count)]
def scale_lengths(length, lengths, shortest):
    """Carry the shot lengths of this beat in the reference film over to `length` seconds, in proportion, as whole numbers; merge away shots that get too short."""
    lengths = [x for x in lengths if x > 0] or [1]
    while len(lengths) > 1 and length / len(lengths) < shortest: lengths.pop(lengths.index(min(lengths)))
    total = sum(lengths); exact = [x / total * length for x in lengths]; whole = [max(1, int(x)) for x in exact]
    while sum(whole) < length: whole[max(range(len(whole)), key=lambda i: exact[i] - whole[i])] += 1
    while sum(whole) > length: whole[max(range(len(whole)), key=lambda i: whole[i])] -= 1
    return whole
def beat_lookup(s):
    """The library's beats by short name; then the same beats by their name in the other language (a beat sheet written in the other language)."""
    own = {short_name(b["name"]): b for b in s["beats"]}
    other = {}
    for b, name in zip(s["beats"], beat_names_other_lang(s["id"])):
        if short_name(name): other.setdefault(short_name(name), b)
    return own, other
def find_beat(lookup, name):
    for table in lookup:
        b = next((v for k, v in table.items() if k in name), None)
        if b is not None: return b
    return {}
def generate(sheet, s, aigc, clip_limit=(5, 15)):
    lookup = beat_lookup(s); shots, sound, no = [], [], 0
    ref_shots = sheet.get("reference_shots") or {}
    for i, x in enumerate(sheet["beats"]):
        b = find_beat(lookup, x["name"])
        craft = {**DEFAULT_CRAFT, **(b.get("craft") or {})}
        length = x["end"] - x["start"]; lo, hi = craft["shot_seconds"]
        if ref_shots.get(x["name"]): lengths = scale_lengths(length, ref_shots[x["name"]], 3 if aigc else 2)
        else:
            target = max((lo + hi) / 2, 3 if aigc else 2)
            count = max(1, round(length / target)); count = min(count, 6) if aigc else min(count, max(1, length // 2))      # AI video: at most 6 shots per beat to start with; live action follows the usual shot length
            while length / count > clip_limit[1]: count += 1
            lengths = split_even(length, count)
        first_max = s.get("first_shot_max_seconds")
        if i == 0 and first_max and not ref_shots.get(x["name"]) and lengths[0] > first_max and length > int(first_max):      # the draft's first shot is no longer than this skeleton's opening allows
            extra = lengths[0] - max(1, int(first_max)); lengths[0] = max(1, int(first_max))
            if len(lengths) > 1: lengths[1] += extra
            else: lengths.append(extra)
        start = x["start"]
        for k, d in enumerate(lengths):
            no += 1
            fits = k == 0 and d <= hi * 2      # the library's camera move is meant for this beat's short shots; not for a shot over twice as long
            shots.append({"shot_no": no, "beat": x["name"], "start": start, "end": start + d, "shot_size": craft["shot_size"][k % len(craft["shot_size"])], "camera": craft["camera"] if fits else "static",
                          "cut_in": ("opening" if no == 1 else craft["cut_in"]) if k == 0 else "hard-cut",
                          "picture": "", "sfx": "", "long_shot_reason": "", "beat_picture": x["picture"] if k == 0 else t("plan.same_beat_as_before")})
            start += d
        sound.append({"seconds": x["start"], "beat": x["name"], "music": "none" if i == 0 and craft["music"] in ("stop", "out") else craft["music"], "stop_half_beat_early": bool(craft["pause"]) and i > 0,
                      "library_convention": t("plan.library_convention", why=craft["why"], sfx=craft["sfx"])})
    plan = {"idea": (sheet.get("idea") or ""), "seconds": sheet["seconds"], "skeleton": s["id"], "skeleton_name": s["name"], "types": sheet.get("types") or [], "rhythm_trend": s.get("rhythm_trend"), "first_shot_max_seconds": s.get("first_shot_max_seconds"),
            "follows_reference": bool(ref_shots), "first_shot_reason": "", "rhythm_reason": "", "shots": shots, "sound": sound,
            "how_to_fill": t("plan.how_to_fill", shot_sizes=join(labels("shot_size", SHOT_SIZES)), camera_moves=join(labels("camera", CAMERA_MOVES)),
                             cut_ins=join(labels("cut_in", CUT_INS)), music_cues=join(labels("music", MUSIC_CUES)))}
    if aigc:
        plan["key_images"] = [{"name": "", "what": t("plan.key_image_placeholder"), "used_in_clips": []}]
        plan["geography"] = ""
        plan["clip_limit"] = list(clip_limit); plan["ai_clips"] = split_clips(plan, s)
        plan["how_to_fill"] += t("plan.how_to_fill_aigc", first_frames=join(labels("first_frame", FIRST_FRAMES)))
    return plan
def split_clips(plan, s, old=()):
    """Group the shots into clips to generate: a clip is no longer than the model's limit (15 seconds by default, --clip changes it); short shots cut together inside one beat become one multi-shot clip (2–6 shots, each ≥2 seconds); a "no-cut" shot starts a new clip that joins the last."""
    shots = plan["shots"]; clips, cur = [], []; top = (plan.get("clip_limit") or [5, 15])[1]
    def close():
        if cur: clips.append(list(cur)); cur.clear()
    for m in shots:
        length = m["end"] - m["start"]
        if cur and (m["beat"] != cur[-1]["beat"] or m["cut_in"] == "no-cut" or sum(v["end"] - v["start"] for v in cur) + length > top or len(cur) >= 6 or length < 2 or any(v["end"] - v["start"] < 2 for v in cur)): close()
        cur.append(m)
    close()
    lookup = beat_lookup(s); kept = {tuple(c["shot_no"]): c for c in old}; out = []
    for i, g in enumerate(clips):
        b = find_beat(lookup, g[0]["beat"]); craft = {**DEFAULT_CRAFT, **(b.get("craft") or {})}
        prev_moves = bool(i) and clips[i - 1][-1]["camera"] != "static"; cut = g[0]["cut_in"]
        if i == 0: kind, source = "new-key-image", t("plan.source_first_clip")
        elif cut != "no-cut": kind, source = "from-previous-real-frame", t("plan.source_after_cut", prev=i, new=label("first_frame", "new-key-image"), derive=label("first_frame", "from-key-image"))
        elif prev_moves: kind, source = "video-extend", t("plan.source_extend", prev=i)
        else: kind, source = "previous-last-frame", t("plan.source_last_frame", prev=i)
        new = {"clip_no": i + 1, "shooting_order": i + 1, "start": g[0]["start"], "end": g[-1]["end"], "seconds": g[-1]["end"] - g[0]["start"], "shot_no": [v["shot_no"] for v in g],
               "method": "single-shot" if len(g) == 1 else "multi-shot",
               "first_frame": kind, "join": JOIN_OF_FIRST_FRAME[kind], "first_frame_source": source, "end_frame": "", "likely_failure": "", "workaround": "",
               "library_beat_notes": t("plan.library_beat_notes", failure=craft["ai_failure"], workaround=craft["ai_workaround"])}
        prev = kept.get(tuple(new["shot_no"]))
        if prev:
            for k in ("first_frame", "first_frame_source", "end_frame", "likely_failure", "workaround"):
                if prev.get(k): new[k] = prev[k]
            new["join"] = JOIN_OF_FIRST_FRAME.get(new["first_frame"], new["join"])
        out.append(new)
    return out
def check(plan, s, aigc):
    failed, notes, passed = [], [], []
    def record(ok, name, detail=""): (passed if ok else failed).append(name if ok else t("plan.failed_item", name=name, detail=detail))
    sep = t("plan.sep"); more = t("plan.more")
    shots = plan.get("shots") or []; total = plan["seconds"]
    bad = []
    if not shots or shots[0]["start"] != 0 or shots[-1]["end"] != total: bad.append(t("plan.bad_not_zero_to_total"))
    bad += [t("plan.bad_gap", a=a["shot_no"], b=b["shot_no"]) for a, b in zip(shots, shots[1:]) if a["end"] != b["start"]]
    bad += [t("plan.bad_too_short", n=m["shot_no"], d=m["end"] - m["start"]) for m in shots if m["end"] - m["start"] < 1]
    record(not bad, t("plan.ok_timing"), sep.join(bad))
    bad = [t("plan.bad_vocab_shot", n=m["shot_no"], field=t("plan.field_" + k), value=m.get(k)) for m in shots for k, vocab in (("shot_size", SHOT_SIZES), ("camera", CAMERA_MOVES), ("cut_in", CUT_INS)) if m.get(k) not in vocab]
    bad += [t("plan.bad_vocab_music", sec=c["seconds"], value=c.get("music")) for c in plan.get("sound") or [] if c.get("music") not in MUSIC_CUES]
    record(not bad, t("plan.ok_vocab"), sep.join(bad[:6]))
    bad = []
    for m in shots:
        if len((m.get("picture") or "")) < 8: bad.append(t("plan.bad_no_picture", n=m["shot_no"]))
        elif invisible_words(m["picture"]): bad.append(t("plan.bad_invisible", n=m["shot_no"], words=join(invisible_words(m["picture"]))))
    record(not bad, t("plan.ok_picture"), sep.join(bad[:8]) + (more if len(bad) > 8 else ""))
    no_sfx = [m["shot_no"] for m in shots if len((m.get("sfx") or "")) < 2]
    if aigc: record(not no_sfx, t("plan.ok_sfx"), t("plan.bad_sfx", nums=join(no_sfx[:10])))
    elif no_sfx: notes.append(t("plan.note_sfx", nums=join(no_sfx[:10])))
    first_max = plan.get("first_shot_max_seconds")
    if first_max and shots:
        first_len = shots[0]["end"] - shots[0]["start"]
        over = first_len > first_max; reason = len((plan.get("first_shot_reason") or "")) >= 6
        if over and not reason and rhythm_driven(s): notes.append(t("plan.note_first_slow", d=first_len))
        elif over and plan.get("follows_reference") and not reason: notes.append(t("plan.note_first_reference", d=first_len, max=first_max))
        else: record(not over or reason, t("plan.ok_first", max=first_max), t("plan.bad_first", d=first_len))
    long_shots = [m for m in shots if m["end"] - m["start"] > 8 and total <= 180 and len((m.get("long_shot_reason") or "")) < 6]
    if long_shots and rhythm_driven(s): notes.append(t("plan.note_long", shots=join(t("plan.shot_ref", n=m["shot_no"]) for m in long_shots)))
    else: record(not long_shots, t("plan.ok_long"), t("plan.bad_long", shots=join(t("plan.long_item", n=m["shot_no"], d=m["end"] - m["start"]) for m in long_shots)))
    beat_order = list(dict.fromkeys(m["beat"] for m in shots))
    avgs = [sum(m["end"] - m["start"] for m in shots if m["beat"] == p) / max(1, sum(m["beat"] == p for m in shots)) for p in beat_order]
    ok, text = trend_ok(avgs, plan.get("rhythm_trend"))
    record(ok or len((plan.get("rhythm_reason") or "")) >= 6 or bool(plan.get("follows_reference")), t("plan.ok_trend"), text)
    if not ok and plan.get("follows_reference") and len((plan.get("rhythm_reason") or "")) < 6: notes.append(t("plan.note_trend_reference", text=text))
    music_in, bad = False, []
    for c in sorted(plan.get("sound") or [], key=lambda c: c["seconds"]):
        if c["music"] == "stop" and not music_in: bad.append(t("plan.bad_stop_before_in", sec=c["seconds"]))
        if c["music"] in ("in", "bed", "lift"): music_in = True
        if not 0 <= c["seconds"] <= total: bad.append(t("plan.bad_sound_outside", sec=c["seconds"]))
    record(not bad, t("plan.ok_music"), sep.join(bad))
    for a, b in zip(shots, shots[1:]):
        if a["beat"] == b["beat"] and b["cut_in"] == "hard-cut" and a["shot_size"] == b["shot_size"] and a["camera"] == b["camera"]:
            notes.append(t("plan.note_jump", a=a["shot_no"], b=b["shot_no"]))
    if aigc:
        clips = plan.get("ai_clips") or []; bad = []; by_no = {m["shot_no"]: m for m in shots}; bottom, top = plan.get("clip_limit") or [5, 15]
        if not clips: bad.append(t("plan.bad_no_clips"))
        elif [n for c in clips for n in c["shot_no"]] != [m["shot_no"] for m in shots] or any(c["start"] != by_no[c["shot_no"][0]]["start"] or c["end"] != by_no[c["shot_no"][-1]]["end"] for c in clips if c["shot_no"] and c["shot_no"][0] in by_no and c["shot_no"][-1] in by_no):
            bad.append(t("plan.bad_clips_stale"))
        else:
            for i, c in enumerate(clips):
                length = c["end"] - c["start"]; head = by_no[c["shot_no"][0]]
                if length > top: bad.append(t("plan.bad_clip_too_long", n=c["clip_no"], d=length, max=top))
                if len(c["shot_no"]) > 1 and (len(c["shot_no"]) > 6 or any(by_no[n]["end"] - by_no[n]["start"] < 2 for n in c["shot_no"])): bad.append(t("plan.bad_multi_shot", n=c["clip_no"]))
                if len(c["shot_no"]) > 1 and any(by_no[n]["cut_in"] == "no-cut" for n in c["shot_no"][1:]): bad.append(t("plan.bad_no_cut_in_multi", n=c["clip_no"], no_cut=label("cut_in", "no-cut")))
                if length < bottom: notes.append(t("plan.note_clip_short", n=c["clip_no"], d=length, min=bottom))
                kind = c.get("first_frame")
                if kind not in FIRST_FRAMES: bad.append(t("plan.bad_first_frame", n=c["clip_no"], value=kind)); continue
                if c.get("join") != JOIN_OF_FIRST_FRAME[kind]: c["join"] = JOIN_OF_FIRST_FRAME[kind]
                if i == 0 and kind not in ("new-key-image", "from-key-image"):
                    bad.append(t("plan.bad_first_clip", new=label("first_frame", "new-key-image"), derive=label("first_frame", "from-key-image")))
                if i and head["cut_in"] == "no-cut" and kind not in ("previous-last-frame", "video-extend"):
                    bad.append(t("plan.bad_no_cut_join", n=c["clip_no"], last=label("first_frame", "previous-last-frame"), extend=label("first_frame", "video-extend"), value=label("first_frame", kind)))
                if i and head["cut_in"] != "no-cut" and kind in ("previous-last-frame", "video-extend"): bad.append(t("plan.bad_cut_join", n=c["clip_no"], cut=label("cut_in", head["cut_in"])))
                if i and kind == "previous-last-frame" and by_no[clips[i - 1]["shot_no"][-1]]["camera"] != "static": notes.append(t("plan.note_moving_last_frame", n=c["clip_no"]))
                if i and kind in ("previous-last-frame", "video-extend", "from-previous-real-frame") and c.get("shooting_order", 0) <= clips[i - 1].get("shooting_order", 0):
                    bad.append(t("plan.bad_order", n=c["clip_no"], prev=c["clip_no"] - 1))
                if len((c.get("end_frame") or "")) < 6: bad.append(t("plan.bad_no_end_frame", n=c["clip_no"]))
        record(not bad, t("plan.ok_clips"), sep.join(bad[:8]) + (more if len(bad) > 8 else ""))
        markers = [MESSAGES["plan.key_image_marker"][lang] for lang in LANGS]      # the draft's placeholder, in either language
        images = [g for g in plan.get("key_images") or [] if len((g.get("name") or "")) >= 1 and len((g.get("what") or "")) >= 4 and not any(w in (g.get("what") or "") for w in markers)]
        record(bool(images) and len((plan.get("geography") or "")) >= 8, t("plan.ok_key_images"),
               (t("plan.bad_no_key_images") if not images else "") + (t("plan.bad_no_geography") if len((plan.get("geography") or "")) < 8 else ""))
        risks = load_risks()
        for c in clips:
            text = " ".join(by_no[n].get("picture", "") for n in c["shot_no"] if n in by_no)
            for h in sorted({note for pattern, note in risks if note and re.search(pattern, text)}): notes.append(t("plan.note_risk", n=c["clip_no"], risk=h))
        if clips: notes.append(t("plan.note_summary", clips=len(clips), images=len(images), from_key=sum(c.get("first_frame") in ("new-key-image", "from-key-image") for c in clips),
                                 from_prev=sum(c.get("first_frame") == "from-previous-real-frame" for c in clips)))
    return passed, failed, notes
def main():
    p = ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file"); p.add_argument("--out", "--出", dest="out"); p.add_argument("--check", "--查", dest="check", action="store_true")
    p.add_argument("--resplit", "--reclip", "--重分条", dest="resplit", action="store_true"); p.add_argument("--aigc", "--ai", dest="aigc", action="store_true")
    p.add_argument("--clip-seconds", "--clip", "--条秒", dest="clip_seconds", default="5,15", help=t("plan.help_clip_seconds"))
    add_lang_arg(p)
    a = p.parse_args()
    d = read_json(a.file, "plan.what_sheet_or_plan"); library = {x["id"]: x for x in load_library()}
    s = library.get(d.get("skeleton")) or sys.exit(t("plan.skeleton_not_in_library"))
    if (a.check or a.resplit) and "shots" not in d:
        sys.exit(t("plan.is_beat_sheet"))
    if a.resplit:
        for i, m in enumerate(d["shots"], 1): m["shot_no"] = m.get("shot_no") or i
        d["ai_clips"] = split_clips(d, s, d.get("ai_clips") or ())
        tmp = pathlib.Path(a.file).with_suffix(".json.tmp"); tmp.write_text(dump_json(d, indent=1), encoding="utf-8"); os.replace(tmp, a.file)      # write a temporary file, then swap: an error halfway cannot destroy what was filled in by hand
        print(t("plan.resplit_done", n=len(d["ai_clips"]))); return
    if not a.check:
        if "beats" not in d: sys.exit(t("plan.not_beat_sheet"))
        if not a.out: sys.exit(t("plan.need_out"))
        if subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("check.py")), a.file, "--lang", LANG], capture_output=True).returncode != 0:
            sys.exit(t("plan.sheet_fails_check", file=a.file))
        try: clip_limit = [int(v) for v in re.split(r"[,，\-–]", a.clip_seconds)]; assert len(clip_limit) == 2 and 0 < clip_limit[0] <= clip_limit[1]
        except (ValueError, AssertionError): sys.exit(t("plan.bad_clip_seconds"))
        plan = generate(d, s, a.aigc, clip_limit)
        pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as f: f.write(dump_json(plan, indent=1))
        print(t("plan.draft_written", out=a.out, shots=len(plan["shots"]), clips=t("plan.draft_clips", n=len(plan["ai_clips"])) if a.aigc else "", aigc=" --aigc" if a.aigc else "")); return
    passed, failed, notes = check(d, s, a.aigc)
    print(t("plan.header", id=d["skeleton"], name=d["skeleton_name"], sec=d["seconds"], shots=len(d["shots"])))
    if a.aigc:
        print(t("plan.key_images_line", items=t("plan.sep").join(t("plan.key_image_item", name=g.get("name", ""), what=g.get("what", ""), clips=join(g.get("used_in_clips") or []))
                                                             for g in d.get("key_images") or []) or t("plan.none_listed")))
        print(t("plan.geography_line", text=d.get("geography") or t("plan.not_written")))
    for m in d["shots"]:
        print(t("plan.shot_line", no=m["shot_no"], start=m["start"], end=m["end"], beat=m["beat"], cut=label("cut_in", m["cut_in"]), size=label("shot_size", m["shot_size"]),
                camera=label("camera", m["camera"]), picture=m.get("picture", "")) + (t("plan.shot_sfx", sfx=m["sfx"]) if m.get("sfx") else ""))
    print()
    for c in sorted(d.get("sound") or [], key=lambda c: c["seconds"]):
        print(t("plan.sound_line", sec=c["seconds"], music=label("music", c["music"])) + (t("plan.sound_pause") if c.get("stop_half_beat_early") else ""))
    if d.get("ai_clips"): print()
    for c in d.get("ai_clips") or []:
        print(t("plan.clip_line", no=c["clip_no"], start=c["start"], end=c["end"], method=label("method", c.get("method", "")), shots=c["shot_no"], first=label("first_frame", c.get("first_frame", "")),
                source=c.get("first_frame_source", ""), end_frame=c.get("end_frame", ""))
              + (t("plan.clip_failure", x=c["likely_failure"]) if c.get("likely_failure") else "") + (t("plan.clip_workaround", x=c["workaround"]) if c.get("workaround") else ""))
    print()
    for x in passed: print(t("plan.passed_line", x=x))
    for x in failed: print(t("plan.failed_line", x=x))
    if notes:
        print(t("plan.notes_header"))
        for x in notes: print(t("plan.note_line", x=x))
    print(t("plan.footer_all_passed") if not failed else t("plan.footer_some_failed", n=len(failed)))
    sys.exit(1 if failed else 0)
if __name__ == "__main__": main()
