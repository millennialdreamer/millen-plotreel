#!/usr/bin/env python3
"""Teardown: take a reference video and pull out its skeleton: the cuts, how long each shot is, which skeleton in the library it fits best, at which second each beat falls, and what keeps viewers watching.
The result can be laid straight onto your own idea: beats.py <skeleton> --seconds 60 --like teardown.json

  teardown.py reference.mp4 --out teardown.json                    measure the cuts, take frames, write the question
      with a model command configured: the model looks at the frames and answers, all in one step
      without one (the default): hand the frames and the question to an agent that can see images, save its answer as answer.json, then run the next line
  teardown.py reference.mp4 --out teardown.json --answer answer.json    merge the answer in
      (a bare answer.json not found in the current folder is looked for in the folder of --out)
  Optional: --cuts-only (only the cut data)  --skeleton C2 (break it down by this skeleton)  --subs film.srt (add the dialogue; give it for films driven by dialogue)
  --narration (with --subs, for voiceover films): also measure the narration from the subtitles: sentences per beat, seconds per sentence,
              speaking rate, pauses over 0.5 s; and ask where questions are opened and answered. Written under "narration".
  --narration without --subs: measured from the sound alone: phrases (speech between pauses of 0.3 s or more; not sentences), seconds per
              phrase, pauses over 0.5 s, share of time speaking. No speaking rate and no questions without the text; music under the voice hides pauses."""
import argparse, json, pathlib, re, shlex, subprocess, sys
from common import ArgumentParser      # usage errors exit 1: exit 2 means "waiting for an answer"
from common import (load_library, duration, find_cuts, find_silences, ask_model, extract_json, read_answer, answer_path, require_ffmpeg,
                    to_en, dump_json, t, join, add_lang_arg, beat_names_other_lang, speech_language, speech_units, speech_activity)
def extract_frames(video, segments, length, folder, most=28):
    """Sample times: 0.5 s and 2.5 s at the start always (to see the hook); the middle of every shot; inside long shots, one more about every 4 seconds."""
    times = {0.5, min(2.5, length / 2)}
    for a, b in segments:
        times.add((a + b) / 2); n = int((b - a) // 4)
        for k in range(1, n + 1): times.add(a + (b - a) * k / (n + 1))
    kept = []
    for x in sorted(x for x in times if 0 <= x < length):
        if not kept or x - kept[-1] >= 0.8: kept.append(x)
    if len(kept) > most: kept = [kept[round(i * (len(kept) - 1) / (most - 1))] for i in range(most)]
    folder = pathlib.Path(folder); folder.mkdir(parents=True, exist_ok=True); frames = []
    for f in folder.glob("[0-9][0-9]_*s.jpg"): f.unlink()      # clear the frames this program took last time so old and new numbers don't mix; leave anything else in the folder alone
    for i, x in enumerate(kept):
        f = folder / f"{i+1:02d}_{x:.1f}s.jpg"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-ss", f"{x:.2f}", "-i", str(video), "-frames:v", "1", "-vf", "scale=480:-2", "-q:v", "5", "-y", str(f)], capture_output=True)
        if f.exists(): frames.append((i + 1, round(x, 1), str(f)))
    return frames
def read_subtitles(path):
    out = []
    try: raw = pathlib.Path(path).read_bytes()
    except OSError: sys.exit(t("teardown.cannot_read_subs", path=path))
    encodings = ["utf-16"] if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else ["utf-8-sig", "gb18030"]      # Chinese subtitles are usually UTF-8, UTF-16 with a BOM, or GBK
    for enc in encodings:
        try: text = raw.decode(enc); break
        except UnicodeDecodeError: continue
    else: text = raw.decode("utf-8", errors="replace")
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n")):
        m = re.search(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->", block)
        if m:
            words = " ".join(l.strip() for l in block.split("\n")[block.split("\n").index(next(l for l in block.split("\n") if "-->" in l)) + 1:] if l.strip())
            if words: out.append((int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]), words))
    if not out: print(t("teardown.subs_empty", path=path), file=sys.stderr)
    return out
# ---- narration rhythm from subtitles (--narration) ----
def read_subtitle_spans(path):
    """Subtitles as [(start, end, text)] in seconds, with fractions (read_subtitles keeps whole start seconds only)."""
    try: raw = pathlib.Path(path).read_bytes()
    except OSError: sys.exit(t("teardown.cannot_read_subs", path=path))
    encodings = ["utf-16"] if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else ["utf-8-sig", "gb18030"]
    for enc in encodings:
        try: text = raw.decode(enc); break
        except UnicodeDecodeError: continue
    else: text = raw.decode("utf-8", errors="replace")
    out = []
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n")):
        rows = block.split("\n")
        for i, row in enumerate(rows):
            m = re.search(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", row)
            if not m: continue
            def sec(h, mi, se, frac): return int(h) * 3600 + int(mi) * 60 + int(se) + int(frac) / 10 ** len(frac)
            words = " ".join(l.strip() for l in rows[i + 1:] if l.strip())
            if words: out.append((round(sec(*m.groups()[:4]), 3), round(sec(*m.groups()[4:]), 3), words))
            break
    return sorted(out)
STOPS = r"[.!?\u3002\uff01\uff1f\u2026]['\"\u201d\u300d)]*\s*$"
def measure_narration(spans):
    """Sentences (subtitle cues joined until a full stop or a pause over 0.5 s; each cue is one if the text has no full stops), speaking rate, pauses."""
    text = " ".join(w for *_, w in spans); lang = speech_language(text); stops = any(re.search(STOPS, w) for *_, w in spans)
    glue = "" if lang in ("zh", "ja") else " "; sentences, cur = [], None
    for s, e, w in spans:
        if cur and (s - cur[1] > 0.5 or not stops): sentences.append(cur); cur = None
        cur = [s, e, w] if cur is None else [cur[0], e, cur[2] + glue + w]
        if stops and re.search(STOPS, w): sentences.append(cur); cur = None
    if cur: sentences.append(cur)
    speaking = sum(e - s for s, e, _ in spans); units = sum(speech_units(w, lang) for *_, w in spans)
    pauses = [[round(a[1], 2), round(b[0], 2)] for a, b in zip(spans, spans[1:]) if b[0] - a[1] > 0.5]
    return {"language": lang, "units": units, "unit": {"en": "words"}.get(lang, "characters"), "speaking_seconds": round(speaking, 2),
            "rate": round(units / speaking, 2) if speaking else 0, "sentence_count": len(sentences),
            "average_sentence_seconds": round(sum(e - s for s, e, _ in sentences) / len(sentences), 2) if sentences else 0,
            "pauses": pauses, "sentences": [{"start": round(s, 2), "end": round(e, 2), "text": w} for s, e, w in sentences], "questions": []}
PHRASE_PAUSE = 0.3      # without subtitles, a phrase is speech between pauses at least this long
def measure_narration_audio(video):
    """No subtitles: phrases from the sound alone (speech between pauses of PHRASE_PAUSE s or more), pauses over 0.5 s, the share of time
    spent speaking. Phrases are not sentences, and without text there is no speaking rate. None if no speech can be told from quiet."""
    act = speech_activity(video, min_pause=PHRASE_PAUSE)
    if not act: return None
    phrases = act["speech"]; speaking = sum(e - s for s, e in phrases)
    return {"measured_from": "sound", "phrase_count": len(phrases), "average_phrase_seconds": round(speaking / len(phrases), 2) if phrases else 0,
            "speaking_seconds": round(speaking, 2), "speaking_ratio": round(speaking / act["seconds"], 2) if act["seconds"] else 0,
            "pauses": [[s, e] for s, e in act["pauses"] if e - s > 0.5], "phrases": [{"start": s, "end": e} for s, e in phrases]}
def phrases_by_beat(result):
    n = result.get("narration")
    if not n or "phrases" not in n: return
    for x in result.get("beats") or []:
        mine = [y for y in n["phrases"] if x["start"] <= (y["start"] + y["end"]) / 2 < x["end"]]
        x["phrase_count"] = len(mine); x["average_phrase_seconds"] = round(sum(y["end"] - y["start"] for y in mine) / len(mine), 2) if mine else 0
        print(t("teardown.narration_phrase_beat_line", name=x["name"][:10], phrases=x["phrase_count"], average=x["average_phrase_seconds"]))
def narration_by_beat(result, answer):
    """After the skeleton is merged: sentences per beat and seconds per sentence; the questions the model found."""
    n = result.get("narration")
    if n and "phrases" in n: phrases_by_beat(result); return
    if not n: return
    n["questions"] = [q for q in (answer or {}).get("questions") or [] if isinstance(q, dict)]
    for x in result.get("beats") or []:
        mine = [y for y in n["sentences"] if x["start"] <= (y["start"] + y["end"]) / 2 < x["end"]]
        x["sentence_count"] = len(mine); x["average_sentence_seconds"] = round(sum(y["end"] - y["start"] for y in mine) / len(mine), 2) if mine else 0
        print(t("teardown.narration_beat_line", name=x["name"][:10], sentences=x["sentence_count"], average=x["average_sentence_seconds"]))
    for q in n["questions"]:
        print(t("teardown.narration_question_line", opened=q.get("opened_at", "?"), question=q.get("question", ""),
                answered=t("teardown.narration_never") if q.get("answered_at") is None else q.get("answered_at")))
def make_prompt(frames, length, cuts, skeletons, chosen, lines):
    catalog = "\n".join(t("teardown.catalog_line", id=s["id"], name=s["name"], summary=s["summary"], beats=" → ".join(b["name"] for b in s["beats"])) for s in skeletons)
    frame_list = join(t("teardown.frame_at", n=n, x=x) for n, x, _ in frames)
    dialogue = (t("teardown.dialogue_head") + "\n".join(t("teardown.dialogue_line", sec=sec, text=w) for sec, w in lines[:120]) + "\n") if lines else ""
    pick = t("teardown.pick_given", sid=chosen) if chosen else t("teardown.pick_from_catalog")
    return t("teardown.prompt", seconds=length, frames=frame_list, cuts=cuts or t("teardown.no_cuts_measured"), dialogue=dialogue,
             and_dialogue=t("teardown.and_dialogue") if lines else "", pick=pick, unsure_example="" if lines else t("teardown.unsure_example"), catalog=catalog)
def match_beat_names(items, names, sid):
    """A beat name written in the library's other language counts as the name at the same index in this language."""
    other = beat_names_other_lang(sid)
    for x in items:
        if isinstance(x, dict) and x.get("name") not in names and x.get("name") in other:
            i = other.index(x["name"])
            if i < len(names): x["name"] = names[i]
def merge(result, answer, library, segments, length):
    s = next((x for x in library if x["id"] == answer.get("skeleton")), None)
    if not s: print(t("teardown.unknown_skeleton")); return
    names = [b["name"] for b in s["beats"]]
    match_beat_names(answer.get("beats") or [], names, s["id"])
    beats = sorted((x for x in answer.get("beats") or [] if x.get("name") in names and isinstance(x.get("start"), (int, float)) and isinstance(x.get("end"), (int, float)) and x["end"] > x["start"]), key=lambda x: x["start"])
    if not beats: print(t("teardown.no_beat_matched", sid=s["id"])); return
    for x in beats:
        inside = [d for d in segments if d[0] < x["end"] - 0.2 and d[1] > x["start"] + 0.2]
        x["shot_lengths"] = [round(min(d[1], x["end"]) - max(d[0], x["start"]), 2) for d in inside]; x["shot_count"] = len(inside)
        x["average_shot_seconds"] = round((x["end"] - x["start"]) / max(len(inside), 1), 2); x["share"] = [round(x["start"] / length * 100, 1), round(x["end"] / length * 100, 1)]
    result.update(skeleton=s["id"], skeleton_name=s["name"], why_this_one=answer.get("why_this_one", ""), alternative_skeleton=answer.get("alternative_skeleton"), beats=beats,
                  hook=answer.get("hook", ""), what_keeps_viewers=answer.get("what_keeps_viewers", ""), unsure=answer.get("unsure", ""), per_frame=answer.get("per_frame") or [])
    print(t("teardown.skeleton_line", sid=s["id"], name=s["name"], why=result["why_this_one"],
            alternative=t("teardown.alternative", sid=result["alternative_skeleton"]) if result["alternative_skeleton"] else ""))
    for x in beats: print(t("teardown.beat_line", name=x["name"][:10], start=x["start"], end=x["end"], share_start=x["share"][0], share_end=x["share"][1],
                            count=x["shot_count"], average=x["average_shot_seconds"], what=x.get("in_this_film", "")))
    print(t("teardown.hook_line", hook=result["hook"], keeps=result["what_keeps_viewers"]) + (t("teardown.unsure_line", unsure=result["unsure"]) if result["unsure"] else ""))
    print(t("teardown.apply_hint", sid=s["id"]))
def main():
    p = ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("video"); p.add_argument("--out", "--出", dest="out", required=True); p.add_argument("--cuts-only", "--只切", dest="cuts_only", action="store_true")
    p.add_argument("--answer", "--答", dest="answer"); p.add_argument("--skeleton", "--骨架", dest="skeleton"); p.add_argument("--subs", "--字幕", dest="subs"); p.add_argument("--threshold", "--阈值", dest="threshold", type=float, default=0.08)
    p.add_argument("--narration", "--口播", dest="narration", action="store_true")
    add_lang_arg(p)
    a = p.parse_args()
    require_ffmpeg()
    length = duration(a.video) or sys.exit(t("teardown.no_duration"))
    out = pathlib.Path(a.out); old = {}
    if a.answer and out.exists():
        try: old = to_en(json.loads(out.read_text(encoding="utf-8")))
        except ValueError: old = {}
    cuts = old["cuts"] if old.get("cuts") is not None and abs(old.get("seconds", 0) - length) < 0.1 else find_cuts(a.video, a.threshold)      # when merging an answer, keep the cuts measured when the question was made
    bounds = [0.0] + cuts + [round(length, 2)]; segments = [(bounds[i], bounds[i + 1]) for i in range(len(bounds) - 1)]
    result = {"from": pathlib.Path(a.video).name, "seconds": round(length, 2), "cuts": cuts, "shot_count": len(segments), "average_shot_seconds": round(length / len(segments), 2), "first_cut": cuts[0] if cuts else None,
              "longest_uncut": round(max(b - x for x, b in segments), 2), "shot_lengths_all": [round(b - x, 2) for x, b in segments], "silences": find_silences(a.video)}
    print(t("teardown.summary", name=result["from"], seconds=length, shots=len(segments), average=result["average_shot_seconds"], first=result["first_cut"], longest=result["longest_uncut"]))
    if a.narration and a.subs:
        n = result["narration"] = measure_narration(read_subtitle_spans(a.subs))
        print(t("teardown.narration_summary", lang=n["language"], sentences=n["sentence_count"], average=n["average_sentence_seconds"], rate=n["rate"], unit=t("narrate.unit_" + n["unit"]), pauses=len(n["pauses"])))
    elif a.narration:
        n = measure_narration_audio(a.video)
        if n is None: print(t("teardown.narration_audio_none"))
        else:
            result["narration"] = n
            print(t("teardown.narration_audio_summary", phrases=n["phrase_count"], average=n["average_phrase_seconds"], pauses=len(n["pauses"]), ratio=round(n["speaking_ratio"] * 100), min_pause=PHRASE_PAUSE))
            if n["phrase_count"] < length / 15: print(t("teardown.narration_audio_music"))
            print(t("teardown.narration_audio_no_questions"))
    out.parent.mkdir(parents=True, exist_ok=True); library = load_library()
    if len(segments) <= length / 12: print(t("teardown.few_shots"))
    if a.answer:
        answer = read_answer(a.answer, dict, ["skeleton", "beats"], look_in=[out.parent]); merge(result, answer, library, segments, length)
        if a.narration: narration_by_beat(result, answer)
    elif not a.cuts_only:
        if a.skeleton and not any(s["id"] == a.skeleton and s["kind"] == "skeleton" for s in library): sys.exit(t("teardown.not_a_skeleton", sid=a.skeleton))
        skeletons = [s for s in library if s["kind"] == "skeleton" and (s["id"] == a.skeleton if a.skeleton else not s["id"].startswith("N"))]
        frames = extract_frames(a.video, segments, length, out.with_suffix(".frames")); prompt = make_prompt(frames, length, cuts, skeletons, a.skeleton, read_subtitles(a.subs) if a.subs else [])
        if a.narration and a.subs: prompt += t("teardown.narration_ask")
        answer = extract_json(ask_model(prompt, [f for *_, f in frames]), dict)
        if isinstance(answer, dict):
            merge(result, to_en(answer), library, segments, length)
            if a.narration: narration_by_beat(result, to_en(answer))
        else:
            prompt_file = out.with_suffix(t("teardown.prompt_suffix")); prompt_file.write_text(prompt, encoding="utf-8")
            print(t("teardown.no_model", count=len(frames), frames_dir=out.with_suffix(".frames"), prompt_file=prompt_file, video=shlex.quote(a.video), out=shlex.quote(a.out), answer=answer_path(out.parent)))
    out.write_text(dump_json(result, indent=1), encoding="utf-8")
if __name__ == "__main__": main()
