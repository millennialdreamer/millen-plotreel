#!/usr/bin/env python3
"""Fit: whatever you start from (a one-line idea, a script, or a pile of footage already shot), find the skeletons that suit it best and map the content onto every beat.

  fit.py --idea "…" [--seconds 60] [--type no-dialogue] --out DIR
  fit.py --script script.txt [--seconds 90] --out DIR
  fit.py --footage CLIPS_DIR [--seconds 60] --out DIR          (needs ffmpeg)

With no outside model configured (the default) it writes prompt.txt into DIR (for footage it also grabs frames into frames/).
Give the prompt to a sub-agent with no context (one that can see images, for footage), save its answer as answer.json,
then run the same command again with --answer DIR/answer.json added (a bare answer.json is also looked for in DIR).
Output: DIR/fit.json (how well each candidate skeleton fits, what each beat got, what must be added, what goes unused); beat sheets
pre-filled from it, version_A.json, version_B.json…; for footage also plan_A.json… (which clip, from which second to which, for each
shot), ready for roughcut.py to cut a rough cut."""
import argparse, json, pathlib, re, subprocess, sys
from common import ArgumentParser      # usage errors exit 1: exit 2 means "waiting for an answer"
from common import (short_name, load_library, TYPES, SHOT_SIZES, ask_model, extract_json, read_answer, answer_path, to_en, t, join, labels,
                    parse_vocab, dump_json, add_lang_arg, LANG, beat_names_other_lang)
HERE = pathlib.Path(__file__).resolve().parent
VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".webm", ".mkv"}
STRICT_TYPES = {"voiceover", "documentary"}
def candidates(library, seconds, types, most=14):
    """Pick a batch of skeletons for the model to try, by length and type; with no length known, by type and how common they are."""
    out = []
    for s in library:
        if s["kind"] != "skeleton" or (s["id"].startswith("N") and not s.get("types_reviewed")): continue
        span = s.get("length_range_seconds") or [0, 10 ** 6]
        if seconds and not span[0] / 2 <= seconds <= span[1] * 2: continue
        if seconds and seconds / len(s["beats"]) < 2: continue
        hits = len(set(types) & set(s.get("type_tags") or []))
        if types and not hits and (not s.get("common_uses") or STRICT_TYPES & set(types)): continue      # a voiceover or documentary asks for skeletons built for it, not general story shapes
        built_for = 3 if STRICT_TYPES & set(types) & set(s.get("type_tags") or []) and "drama" not in (s.get("type_tags") or []) else 0      # explainers first, general story shapes after
        out.append((hits * 2 + built_for + (2 if s.get("common_uses") else 0) + (1 if seconds and span[0] <= seconds <= span[1] else 0), s))
    out.sort(key=lambda x: -x[0])
    return [s for _, s in out[:most + (6 if STRICT_TYPES & set(types) else 0)]]      # the explainer family is larger; let all of it be considered
def catalog_text(skeletons):
    return "\n".join(t("fit.catalog_entry", id=s["id"], name=s["name"], drivers=join(labels("drivers", s.get("drivers"))), summary=s["summary"],
                       beats=t("fit.semicolon").join(t("fit.catalog_beat", name=b["name"], function=b.get("function", "")) for b in s["beats"])) for s in skeletons)
def type_hints(types):
    return dict(types=join(labels("types", TYPES)), user_types=t("fit.user_types", types=join(labels("types", types))) if types else "")
def text_prompt(what, text, skeletons, seconds, types, pick=None):
    return t("fit.prompt_text", what=what, text=text, pick=pick or t("fit.pick_three"), **type_hints(types),
             seconds_note=t("fit.seconds_fixed", seconds=str(seconds)) if seconds else t("fit.seconds_guess"), catalog=catalog_text(skeletons))
def measure_footage(path, out_dir):
    from common import duration, find_cuts, require_ffmpeg
    require_ffmpeg(); path = pathlib.Path(path)
    videos = sorted(p for p in (path.iterdir() if path.is_dir() else [path]) if p.suffix.lower() in VIDEO_EXTS)
    if not videos: sys.exit(t("fit.footage_none", path=path, exts=join(sorted(VIDEO_EXTS))))
    if len(videos) > 40: sys.exit(t("fit.footage_too_many", n=len(videos)))
    frame_dir = out_dir / "frames"; frame_dir.mkdir(parents=True, exist_ok=True)
    for f in frame_dir.glob(t("fit.frame_glob")): f.unlink()      # clear only the frames this program grabbed last time; leave anything else in the folder alone
    out, images = [], []
    for i, p in enumerate(videos, 1):
        length = duration(p)
        if length <= 0: continue
        stamps = [length / 2] if length < 4 else [length * 0.2, length * 0.8]
        if len(videos) <= 12 and length >= 8: stamps = [length * 0.15, length * 0.5, length * 0.85]
        nums = []
        for sec in stamps:
            f = frame_dir / t("fit.frame_file", k=len(images) + 1, i=i, sec=sec)
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", f"{sec:.2f}", "-i", str(p), "-frames:v", "1", "-vf", "scale=480:-2", "-q:v", "5", "-y", str(f)], capture_output=True)
            if f.exists(): images.append(str(f)); nums.append((len(images), round(sec, 1)))
        out.append({"no": i, "file": str(p.resolve()), "name": p.name, "seconds": round(length, 2), "internal_cuts": find_cuts(p), "frames": nums})
    if not out: sys.exit(t("fit.footage_no_duration", path=path, n=len(videos), names=join(p.name for p in videos[:5])))
    if len(out) < len(videos): print(t("fit.footage_skipped", names=join(p.name for p in videos if p.name not in {c["name"] for c in out})), file=sys.stderr)
    return out, images
def fmt_ranges(ranges):
    return join(t("fit.range", a=f"{a:g}", b=f"{b:g}") for a, b in ranges)
def usable_note(c):
    if "usable_ranges" not in c: return ""
    return t("fit.clip_usable", ranges=fmt_ranges(c["usable_ranges"])) if c["usable_ranges"] else t("fit.clip_unusable")
def attach_health(clips, health_file):
    """Copy footage.py's usable ranges onto the measured clips (matched by full path, then by file name)."""
    try: data = to_en(json.loads(pathlib.Path(health_file).read_text(encoding="utf-8")))
    except (OSError, ValueError): sys.exit(t("fit.cannot_read_health", path=health_file))
    items = data.get("footage") if isinstance(data, dict) else None
    if not isinstance(items, list): sys.exit(t("fit.cannot_read_health", path=health_file))
    by_file = {str(x.get("file")): x for x in items if isinstance(x, dict)}; by_name = {x.get("name"): x for x in items if isinstance(x, dict)}
    missing = []
    for c in clips:
        h = by_file.get(c["file"]) or by_name.get(c["name"])
        if h is None: missing.append(c["name"]); continue
        c["usable_ranges"] = [[round(float(a), 2), round(float(b), 2)] for a, b in h.get("usable_ranges") or []]
    if missing: print(t("fit.health_unmatched", names=join(missing)), file=sys.stderr)
def keep_usable(t_in, length, ranges):
    """Move a stretch [t_in, t_in+length] into the usable range that overlaps it most (or the nearest); shorten it if the range is shorter."""
    if not ranges: return None
    if any(a - 0.01 <= t_in and t_in + length <= b + 0.01 for a, b in ranges): return t_in, length
    def overlap(r): return min(r[1], t_in + length) - max(r[0], t_in)
    best = max(ranges, key=lambda r: (overlap(r), -abs(r[0] - t_in)))
    length = max(1, min(length, int(best[1] - best[0])))
    return round(min(max(t_in, best[0]), best[1] - length), 2), length
def footage_prompt(clips, skeletons, seconds, types):
    lines = "\n".join(t("fit.clip_line", no=c["no"], name=c["name"], seconds=c["seconds"], cuts=(t("fit.clip_cuts", cuts=c["internal_cuts"]) if c["internal_cuts"] else "") + usable_note(c),
                        frames=join(t("fit.frame_at", n=n, sec=sec) for n, sec in c["frames"])) for c in clips)
    total = sum(c["seconds"] for c in clips)
    return t("fit.prompt_footage", count=len(clips), total=f"{total:.0f}", clips=lines, shot_sizes=join(labels("shot_size", SHOT_SIZES)), **type_hints(types),
             seconds_note=t("fit.footage_seconds_fixed", seconds=str(seconds)) if seconds else t("fit.footage_seconds_free"), catalog=catalog_text(skeletons)) + (t("fit.usable_rule") if any("usable_ranges" in c for c in clips) else "")
def make_draft(s, seconds, out_file, like=None):
    r = subprocess.run([sys.executable, str(HERE / "beats.py"), s["id"], "--seconds", str(seconds), "--out", str(out_file)] + (["--like", str(like)] if like else []) + ["--lang", LANG],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0: sys.exit(t("fit.draft_failed", id=s["id"], err=r.stderr[-300:]))
    return to_en(json.loads(pathlib.Path(out_file).read_text(encoding="utf-8")))
def match_beat(written, names, other):
    """The library beat name an answer's beat name stands for: exact first, then the part before = : ]; the other language's name at the same index counts too."""
    pairs = list(zip(names, names)) + list(zip(other, names))
    head = re.split(r"[＝=：:\]］]", written)[0].strip("[]【】 ")
    return (next((n for w, n in pairs if written == w), None) or next((n for w, n in pairs if head == w), None)
            or next((n for w, n in pairs if head and head == short_name(w)), None))      # "[Cheng] …" for "Cheng (development)"
def main():
    p = ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--idea", "--想法", dest="idea", metavar=t("fit.metavar_idea")); g.add_argument("--script", "--剧本", dest="script", metavar=t("fit.metavar_script"))
    g.add_argument("--footage", "--素材", dest="footage", metavar=t("fit.metavar_footage"))
    p.add_argument("--seconds", "--秒", dest="seconds", type=int, metavar=t("fit.metavar_seconds"))
    p.add_argument("--type", "--类型", dest="types", action="extend", nargs="+", default=[], metavar=t("fit.metavar_type"), help=t("fit.help_type", allowed=join(labels("types", TYPES))))
    p.add_argument("--out", "--出", dest="out", required=True, metavar=t("fit.metavar_out")); p.add_argument("--answer", "--答", dest="answer", metavar=t("fit.metavar_answer"))
    p.add_argument("--like", "--照", dest="like", metavar=t("fit.metavar_like"), help=t("fit.help_like"))
    p.add_argument("--health", "--体检", dest="health", metavar=t("fit.metavar_health"), help=t("fit.help_health"))
    add_lang_arg(p)
    a = p.parse_args()
    if a.like and a.footage: sys.exit(t("fit.like_with_footage"))
    if a.health and not a.footage: sys.exit(t("fit.health_needs_footage"))
    if a.seconds is not None and a.seconds < 3: sys.exit(t("fit.too_short"))
    a.types = parse_vocab("types", a.types)
    out_dir = pathlib.Path(a.out); out_dir.mkdir(parents=True, exist_ok=True); library = load_library(); by_id = {s["id"]: s for s in library}
    clips, images = None, []
    if a.footage:
        cache = out_dir / t("fit.file_footage")
        if a.answer and cache.exists(): clips = to_en(json.loads(cache.read_text(encoding="utf-8")))      # when merging an answer, reuse what was measured when the prompt was made
        else:
            clips, images = measure_footage(a.footage, out_dir)
            if a.health: attach_health(clips, a.health)
            cache.write_text(dump_json(clips, indent=1), encoding="utf-8")
        sec_guess = a.seconds or int(sum(c["seconds"] for c in clips) * 0.7); skeletons = candidates(library, sec_guess, a.types); prompt = footage_prompt(clips, skeletons, a.seconds, a.types)
    else:
        if a.script:
            try: text = pathlib.Path(a.script).read_text(encoding="utf-8")
            except OSError: sys.exit(t("fit.cannot_read_script", path=a.script))
            if len(text) > 30000: sys.exit(t("fit.script_too_long"))
            guess = max(10, int(len(re.findall(r"[぀-ヿ㐀-鿿]", text)) / 5 + len(re.findall(r"[A-Za-z0-9']+", text)) / 2.5))      # very rough: five CJK characters a second, two or three English words a second
        else: text, guess = a.idea, None
        skeletons = candidates(library, a.seconds or guess, a.types); prompt = text_prompt(t("fit.what_script") if a.script else t("fit.what_idea"), text, skeletons, a.seconds, a.types)
    if a.like and not a.footage:
        try: ref = to_en(json.loads(pathlib.Path(a.like).read_text(encoding="utf-8")))
        except (OSError, ValueError): sys.exit(t("fit.cannot_read_like", path=a.like))
        if ref.get("skeleton") not in by_id: sys.exit(t("fit.like_no_skeleton"))
        skeletons = [by_id[ref["skeleton"]]]; prompt = text_prompt(t("fit.what_script") if a.script else t("fit.what_idea"), text, skeletons, a.seconds, a.types, t("fit.pick_one"))
    if not skeletons: sys.exit(t("fit.no_candidates"))
    if a.answer: ans = read_answer(a.answer, dict, ["candidates"], look_in=[out_dir])
    else:
        raw = ask_model(prompt, images); ans = extract_json(raw, dict)
        if isinstance(ans, dict): ans = to_en(ans)
        if raw: (out_dir / t("fit.file_raw_answer")).write_text(raw, encoding="utf-8")
        if not isinstance(ans, dict) or "candidates" not in ans:
            (out_dir / t("fit.file_prompt")).write_text(prompt, encoding="utf-8")
            args = " ".join(__import__("shlex").quote(x) for x in sys.argv[1:])
            print(t("fit.prompt_written", path=out_dir / t("fit.file_prompt"), images=t("fit.prompt_images", n=len(images), dir=out_dir / "frames") if images else "",
                    see=t("fit.prompt_see") if images else "", args=args, answer=answer_path(out_dir))); sys.exit(2)
    seconds = a.seconds or ans.get("seconds"); types = a.types or [x for x in ans.get("types") or [] if x in TYPES]
    if not isinstance(seconds, (int, float)) or seconds < 3: sys.exit(t("fit.no_seconds"))
    seconds = int(round(seconds)); clip_by_no = {c["no"]: c for c in clips or []}; seen = {x.get("no"): x for x in ans.get("footage") or [] if isinstance(x, dict)}
    results = []
    for c in ans["candidates"]:
        s = by_id.get(c.get("skeleton"))
        if not s or s not in skeletons: print(t("fit.skip_not_candidate", id=c.get("skeleton"))); continue
        names = [b["name"] for b in s["beats"]]; other = beat_names_other_lang(s["id"]); got = {}
        for x in c.get("beats") or []:
            if not isinstance(x, dict): continue
            hit = match_beat(str(x.get("name", "")).strip().strip("[]【】"), names, other)
            if hit and hit not in got: got[hit] = x
        if [n for n in names if n not in got]: print(t("fit.skip_incomplete", id=s["id"], name=s["name"], missing=join(n for n in names if n not in got))); continue
        to_add = [n for n in names if "to-add" in str(got[n].get("origin", "")) or "补" in str(got[n].get("origin", ""))]
        key_missing = [n for n in s.get("must_keep") or [] if any(n in m for m in to_add)]
        dropped = c.get("unused_source_text") or c.get("unused_footage") or []
        fit = c.get("fit") if isinstance(c.get("fit"), (int, float)) else 3
        score = fit if a.idea else fit + 2 * (1 - len(to_add) / len(names)) - 0.3 * len(dropped) - 1.5 * len(key_missing)      # a one-line idea always needs adding to; "to add" costs nothing there
        results.append({"skeleton": s, "score": round(score, 2), "fit": fit, "why": c.get("why", ""), "beats": got, "to_add": to_add, "key_missing": key_missing, "dropped": dropped, "c": c})
    if not results: sys.exit(t("fit.no_usable"))
    results.sort(key=lambda x: -x["score"])
    report = {"entry": t("fit.entry_footage") if a.footage else t("fit.entry_script") if a.script else t("fit.entry_idea"), "seconds": seconds, "types": types,
              "feeling": ans.get("feeling", ""), "story_in_one_line": ans.get("story_in_one_line", ""), "rank": []}
    print(t("fit.header", story=report["story_in_one_line"], seconds=seconds, types=join(labels("types", types)) or t("fit.undecided")))
    for i, r in enumerate(results[:3]):
        v = "ABC"[i]; s = r["skeleton"]; c = r["c"]; draft_f = out_dir / t("fit.file_draft", v=v)
        shots, moves = [], []
        if clips is not None:      # footage: each beat lasts as long as the footage actually used in it
            clock = 0
            for n in [b["name"] for b in s["beats"]]:
                for u in r["beats"][n].get("use") or []:
                    k = clip_by_no.get(u.get("footage")); t_in, t_out = u.get("in"), u.get("out")
                    if not k or not isinstance(t_in, (int, float)) or not isinstance(t_out, (int, float)): continue
                    t_in = max(0.0, min(float(t_in), k["seconds"] - 1)); length = max(1, int(round(min(float(t_out), k["seconds"]) - t_in)))
                    if t_in + length > k["seconds"]: length = max(1, int(k["seconds"] - t_in))
                    if "usable_ranges" in k:
                        kept = keep_usable(t_in, length, k["usable_ranges"])
                        if kept is None: moves.append(t("fit.no_usable_for_shot", no=len(shots) + 1, name=k["name"]))
                        elif kept != (t_in, length):
                            moves.append(t("fit.moved_into_usable", no=len(shots) + 1, name=k["name"], old=t("fit.range", a=f"{t_in:g}", b=f"{t_in + length:g}"), new=t("fit.range", a=f"{kept[0]:g}", b=f"{kept[0] + kept[1]:g}")))
                            t_in, length = kept
                    size = (seen.get(k["no"]) or {}).get("shot_size"); size = size if size in SHOT_SIZES else "medium"
                    shots.append({"shot_no": len(shots) + 1, "beat": n, "start": clock, "end": clock + length, "shot_size": size, "camera": "static", "cut_in": "opening" if not shots else "hard-cut",
                                  "picture": (seen.get(k["no"]) or {}).get("seen", ""), "sfx": "", "long_shot_reason": "", "footage": k["file"], "in_point": round(t_in, 2), "out_point": round(t_in + length, 2)})
                    clock += length
            total = shots[-1]["end"] if shots else 0
            if total < 3: print(t("fit.skip_no_footage", id=s["id"])); continue
        draft = make_draft(s, (shots[-1]["end"] if shots else seconds), draft_f, None if shots else a.like)
        kept = [n for n in [b["name"] for b in s["beats"]] if not shots or any(m["beat"] == n for m in shots)]
        draft["beats"] = [x for x in draft["beats"] if x["name"] in kept and x["name"] in r["beats"]]
        for x in draft["beats"]:
            x["picture"] = str(r["beats"][x["name"]].get("content", ""))
            if shots: mine = [m for m in shots if m["beat"] == x["name"]]; x["start"], x["end"] = mine[0]["start"], mine[-1]["end"]
        missing = [n for n in [b["name"] for b in s["beats"]] if n not in kept]
        draft.update(idea=ans.get("story_in_one_line", "") or (a.idea or ""), types=types, feeling=ans.get("feeling", ""), opening_question=c.get("opening_question", ""), ending_answer=c.get("ending_answer", ""),
                     merged_or_dropped=[{"beat": n, "reason": t("fit.drop_reason")} for n in missing], beats_to_add=r["to_add"])
        draft["notes"] = [(t("fit.note_idea") if a.idea else t("fit.note_auto", entry=report["entry"], beats=join(r["to_add"]) or t("fit.none"))) + t("fit.note_link")] + draft.get("notes", [])
        draft_f.write_text(dump_json(draft, indent=1), encoding="utf-8")
        row = {"version": v, "skeleton": s["id"], "name": s["name"], "fit": r["fit"], "why": r["why"], "matched": len(s["beats"]) - len(r["to_add"]), "total": len(s["beats"]),
               "to_add": r["to_add"], "key_beat_missing": r["key_missing"], "unused": r["dropped"], "beat_sheet": str(draft_f)}
        if shots:
            plan = {"idea": draft["idea"], "seconds": shots[-1]["end"], "skeleton": s["id"], "skeleton_name": s["name"], "types": types, "rhythm_trend": s.get("rhythm_trend"),
                    "first_shot_max_seconds": s.get("first_shot_max_seconds"), "follows_reference": False, "first_shot_reason": "", "rhythm_reason": "", "shots": shots, "sound": [],
                    "how_to_fill": t("fit.plan_how_to_fill")}
            plan_f = out_dir / t("fit.file_plan", v=v); plan_f.write_text(dump_json(plan, indent=1), encoding="utf-8"); row["plan"] = str(plan_f); row["final_seconds"] = shots[-1]["end"]; row["shot_count"] = len(shots)
        report["rank"].append(row)
        print(t("fit.version_line", v=v, id=s["id"], name=s["name"], drivers=join(labels("drivers", s.get("drivers"))), fit=r["fit"],
                matched="" if a.idea else t("fit.version_matched", matched=row["matched"], total=row["total"]),
                shots=t("fit.version_shots", n=row["shot_count"], seconds=row["final_seconds"]) if shots else ""))
        print(t("fit.why", why=r["why"]))
        for x in moves: print(x)
        if a.idea:
            for x in draft["beats"]: print(t("fit.beat_line", name=x["name"], start=x["start"], end=x["end"], picture=x["picture"]))
        elif r["to_add"]: print(t("fit.to_add", beats=join(r["to_add"]), key=t("fit.to_add_key", beats=join(r["key_missing"])) if r["key_missing"] else ""))
        if r["dropped"]: print(t("fit.unused", items=t("fit.semicolon").join(map(str, r["dropped"]))[:120]))
        print(t("fit.files", path=draft_f, plan=t("fit.files_plan", plan=row["plan"], v=v) if shots else ""))
    (out_dir / t("fit.file_report")).write_text(dump_json(report, indent=1), encoding="utf-8")
    if not report["rank"]: sys.exit(t("fit.nothing"))
    print(t("fit.next", more=t("fit.next_more") if len(report["rank"]) > 1 else ""))
    if a.script and "voiceover" in a.types: print(t("fit.next_narration"))      # a voiceover script: the next step is the narration sheet
if __name__ == "__main__": main()
