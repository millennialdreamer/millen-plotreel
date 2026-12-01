#!/usr/bin/env python3
"""Narration sheet for a voiceover film (one narrator; the unit is the spoken sentence, not the shot).
Usage: narrate.py beat_sheet.json --out lines.json [--speech en|zh|ja] [--rate N]   slots for every beat's sentences, sized from its seconds and the speech rate
       narrate.py lines.json                                                        after writing the text: re-time every line (written back into the file)
       narrate.py lines.json --check                                                check and print; exit code 0 = all passed

The beat sheet must pass check.py. A beat may carry its part of a finished script in "narration": it is split into sentences and kept.
Speech rates (data/narration.json, with sources; --rate overrides): English 2.5 words a second, Chinese 5.2 and Japanese 4.8 characters a second.

What --check tests. It tests form and timing only; whether the narration is good, a person has to hear.
  1 text         every line has text                                                                         FAIL
  2 length       the estimated total (every line at the rate, plus pauses) is within 10% of the target
                 length (--tolerance)                                                                        FAIL
  3 first line   says in 3 s or less (--first-seconds), and either opens a question ("opens") or is marked
                 as stating a concrete fact ("states_fact": true)                                            FAIL
  4 owed         a question opens when the line that opens it ends and stays open until the line that answers
                 it ("answers": that line's id) ends. A stretch longer than 8 s (--gap) with no question
                 open fails. The first question opened must be answered by a later line. "answers" must
                 name an earlier line that opened something.                                                 FAIL
                 a question never answered (except one the last line leaves open on purpose)                 note
  5 breath       no line takes longer than 6 s to say (--breath)                                             FAIL
  6 picture      consecutive lines whose "shows" is empty or the same, running longer than 8 s (--still)     note
  7 announcing   words that announce slides instead of telling something ("in this video", "let's take a look" ...;
                 lists per language in data/narration.json)                                                       note
Any FAIL can be passed with a written reason: "reason" on the line (breath; a gap that line falls in), or under
"reasons" at the top: "length", "first_line", "opening_answered"."""
import argparse, os, pathlib, re, subprocess, sys
from common import LANG, add_lang_arg, dump_json, join, load_library, narration_data, read_json, speech_language, speech_units, t
SENTENCE_SECONDS = 4.0      # one comfortable sentence; a beat gets about one line per 4 seconds
REASON_MIN = 6              # a reason shorter than this is not a reason
def rates(): return narration_data()["rates"]
def unit_word(lang): return t("narrate.unit_" + rates()[lang]["unit"])
def split_sentences(text):
    """A finished script -> sentences (ends at . ! ? and their full-width forms, or a line break)."""
    parts = re.split(r"(?<=[.!?。！？])\s+|(?<=[。！？])|\n+", str(text or ""))
    return [p.strip() for p in parts if p and p.strip()]
def line_seconds(line, lang, rate):
    return round(speech_units(line.get("text"), lang) / rate, 1) if (line.get("text") or "").strip() else 0.0
def as_ids(v):
    """"answers" written as "L1", 1, "1", or a list of them -> ["L1", …]."""
    items = v if isinstance(v, list) else [v] if v not in (None, "") else []
    out = []
    for x in items:
        for y in re.split(r"[,;\s、，；]+", str(x)):
            if y: out.append("L" + y if y.isdigit() else y)
    return out
def has_reason(x): return len(str(x or "").strip()) >= REASON_MIN
# ---------- beat sheet -> narration sheet ----------
def make_sheet(sheet, lang, rate):
    lines, beats = [], []
    for b in sheet.get("beats") or []:
        start, end = b.get("start"), b.get("end")
        length = (end - start) if isinstance(start, (int, float)) and isinstance(end, (int, float)) else SENTENCE_SECONDS
        beats.append({"name": b.get("name", ""), "start": start, "end": end, "should_achieve": b.get("should_achieve", ""), "picture": b.get("picture", "")})
        given = split_sentences(b.get("narration"))
        count = len(given) or max(1, round(length / SENTENCE_SECONDS))
        for k in range(count):
            target = round(length / count, 1)
            line = {"id": f"L{len(lines) + 1}", "beat": b.get("name", ""), "text": given[k] if given else "", "target_seconds": target,
                    "target_units": max(1, round(target * rate)), "seconds": 0.0, "opens": "", "answers": "", "shows": "", "pause_after": 0}
            line["seconds"] = line_seconds(line, lang, rate)
            lines.append(line)
    if lines:
        lines[0]["opens"] = sheet.get("opening_question") or ""; lines[0]["states_fact"] = False
        if len(lines) > 1: lines[-1]["answers"] = "L1"
    return {"idea": sheet.get("idea", ""), "seconds": sheet.get("seconds"), "types": sheet.get("types") or [], "feeling": sheet.get("feeling", ""),
            "skeleton": sheet.get("skeleton"), "skeleton_name": sheet.get("skeleton_name", ""),
            "opening_question": sheet.get("opening_question", ""), "ending_answer": sheet.get("ending_answer", ""),
            "language": lang, "rate": rate, "rate_unit": rates()[lang]["unit"], "total_seconds": round(sum(x["seconds"] for x in lines), 1),
            "beats": beats, "lines": lines, "reasons": {}, "how_to_fill": t("narrate.how_to_fill"), "notes": [t("narrate.note_rate", rate=rate, unit=unit_word(lang), lang=lang)]}
# ---------- timing ----------
def timeline(d, lang, rate):
    """[(line, start, end_of_speech, end_with_pause)], seconds estimated from the text; an empty line counts its slot."""
    out, clock = [], 0.0
    for x in d.get("lines") or []:
        say = line_seconds(x, lang, rate) or float(x.get("target_seconds") or 0)
        pause = float(x.get("pause_after") or 0) if isinstance(x.get("pause_after"), (int, float)) else 0.0
        out.append((x, clock, clock + say, clock + say + pause)); clock += say + pause
    return out
def check(d, lang, rate, a):
    failed, notes, passed = [], [], []
    def record(ok, name, detail=""): (passed if ok else failed).append(name if ok else t("narrate.failed_item", name=name, detail=detail))
    sep = t("narrate.sep"); reasons = d.get("reasons") or {}
    tl = timeline(d, lang, rate); lines = [x for x, *_ in tl]; total = round(tl[-1][3], 1) if tl else 0.0; target = d.get("seconds") or 0
    ids = [str(x.get("id") or f"L{i + 1}") for i, x in enumerate(lines)]
    # 1 text
    empty = [i for i, x in zip(ids, lines) if not (x.get("text") or "").strip()]
    record(bool(lines) and not empty, t("narrate.ok_text"), t("narrate.bad_no_lines") if not lines else t("narrate.bad_empty", ids=join(empty[:12]), n=len(empty)))
    if not lines: return passed, failed, notes, tl, total
    # 2 length
    off = abs(total - target) / target if target else 1.0
    record(off <= a.tolerance or has_reason(reasons.get("length")), t("narrate.ok_length", pct=round(a.tolerance * 100)),
           t("narrate.bad_length", total=total, target=target, pct=round(off * 100), more=round(total - target, 1)))
    # 3 first line
    first, bad = lines[0], []
    first_sec = line_seconds(first, lang, rate)
    if not (first.get("text") or "").strip(): bad.append(t("narrate.bad_first_empty"))
    elif first_sec > a.first_seconds: bad.append(t("narrate.bad_first_long", sec=first_sec, max=f"{a.first_seconds:g}", units=speech_units(first.get("text"), lang), unit=unit_word(lang)))
    if not (first.get("opens") or "").strip() and first.get("states_fact") is not True: bad.append(t("narrate.bad_first_nothing"))
    record(not bad or has_reason(reasons.get("first_line")), t("narrate.ok_first", max=f"{a.first_seconds:g}"), sep.join(bad))
    # 4 owed questions
    index = {i: k for k, i in enumerate(ids)}; bad = []
    answered_by = {}      # opener id -> first line that answers it
    for k, x in enumerate(lines):
        for ref in as_ids(x.get("answers")):
            j = index.get(ref)
            if j is None: bad.append(t("narrate.bad_ref_unknown", id=ids[k], ref=ref))
            elif j >= k: bad.append(t("narrate.bad_ref_later", id=ids[k], ref=ref))
            elif not (lines[j].get("opens") or "").strip(): bad.append(t("narrate.bad_ref_nothing", id=ids[k], ref=ref))
            else: answered_by.setdefault(ref, k)
    spans = []
    for k, (x, _, end, _) in enumerate(tl):
        if (x.get("opens") or "").strip():
            j = answered_by.get(ids[k]); spans.append((end, tl[j][2] if j is not None else total))
    gaps, clock = [], 0.0
    for s, e in sorted(spans):
        if s > clock: gaps.append((clock, s))
        clock = max(clock, e)
    if clock < total: gaps.append((clock, total))
    for s, e in gaps:
        if e - s <= a.gap: continue
        inside = [k for k, (_, ls, le, lp) in enumerate(tl) if ls < e and lp > s]
        if any(has_reason(lines[k].get("reason")) for k in inside): continue
        bad.append(t("narrate.bad_gap", start=round(s, 1), end=round(e, 1), sec=round(e - s, 1), lines=join(ids[k] for k in inside) or "-"))
    openers = [k for k, x in enumerate(lines) if (x.get("opens") or "").strip()]
    if not openers: bad.append(t("narrate.bad_no_question"))
    elif ids[openers[0]] not in answered_by and not has_reason(reasons.get("opening_answered")):
        bad.append(t("narrate.bad_opening_unanswered", id=ids[openers[0]], q=lines[openers[0]]["opens"]))
    for k in openers[1:]:
        if ids[k] not in answered_by and k != len(lines) - 1: notes.append(t("narrate.note_unanswered", id=ids[k], q=lines[k]["opens"]))
    record(not bad, t("narrate.ok_owed", gap=f"{a.gap:g}"), sep.join(bad[:8]) + (t("narrate.more") if len(bad) > 8 else ""))
    # 5 breath
    long = [(i, line_seconds(x, lang, rate)) for i, x in zip(ids, lines) if line_seconds(x, lang, rate) > a.breath and not has_reason(x.get("reason"))]
    record(not long, t("narrate.ok_breath", max=f"{a.breath:g}"), t("narrate.bad_breath", items=join(t("narrate.long_item", id=i, sec=s) for i, s in long)))
    # 6 nothing new on screen
    def blank(k): return not (lines[k].get("shows") or "").strip()
    def same(k): return (lines[k].get("shows") or "").strip().lower() == (lines[k - 1].get("shows") or "").strip().lower()
    k = 0
    while k < len(lines):
        j = k
        while j + 1 < len(lines) and (blank(j + 1) or same(j + 1)): j += 1
        span = tl[j][3] - tl[k][1]
        if (j > k or blank(k)) and span > a.still: notes.append(t("narrate.note_still", first=ids[k], last=ids[j], sec=round(span, 1)))
        k = j + 1
    no_shows = [i for i, x in zip(ids, lines) if not (x.get("shows") or "").strip()]
    if no_shows: notes.append(t("narrate.note_no_shows", ids=join(no_shows[:12]), n=len(no_shows)))
    # 7 announcing words
    words = narration_data()["announce_words"]
    for i, x in zip(ids, lines):
        text = (x.get("text") or "")
        hits = [w for lst in words.values() for w in lst if (re.search(r"(?<![A-Za-z])" + re.escape(w) + r"(?![A-Za-z])", text, re.I) if re.match(r"[A-Za-z]", w) else w in text)]
        if hits: notes.append(t("narrate.note_announce", id=i, words=join(hits)))
    return passed, failed, notes, tl, total
def write(path, d):
    tmp = pathlib.Path(path).with_suffix(".json.tmp"); tmp.write_text(dump_json(d, indent=1), encoding="utf-8"); os.replace(tmp, path)      # an error halfway cannot destroy what was written by hand
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file"); p.add_argument("--out", "--出", dest="out"); p.add_argument("--check", "--查", dest="check", action="store_true")
    p.add_argument("--speech", "--口播语言", dest="speech", choices=("en", "zh", "ja"), help=t("narrate.help_speech"))
    p.add_argument("--rate", "--语速", dest="rate", type=float, help=t("narrate.help_rate"))
    p.add_argument("--tolerance", dest="tolerance", type=float, default=0.10, help=t("narrate.help_tolerance"))
    p.add_argument("--first-seconds", dest="first_seconds", type=float, default=3.0, help=t("narrate.help_first_seconds"))
    p.add_argument("--gap", dest="gap", type=float, default=8.0, help=t("narrate.help_gap"))
    p.add_argument("--breath", dest="breath", type=float, default=6.0, help=t("narrate.help_breath"))
    p.add_argument("--still", dest="still", type=float, default=8.0, help=t("narrate.help_still"))
    add_lang_arg(p)
    a = p.parse_args()
    if a.rate is not None and a.rate <= 0: sys.exit(t("narrate.bad_rate"))
    d = read_json(a.file, "narrate.what_file")
    if "lines" not in d:      # a beat sheet: draft the narration sheet
        if a.check: sys.exit(t("narrate.check_needs_lines"))
        if "beats" not in d: sys.exit(t("narrate.not_beat_sheet"))
        if not a.out: sys.exit(t("narrate.need_out"))
        if not any(x["id"] == d.get("skeleton") for x in load_library()): sys.exit(t("narrate.unknown_skeleton"))
        if subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("check.py")), a.file, "--lang", LANG], capture_output=True).returncode != 0:
            sys.exit(t("narrate.sheet_fails_check", file=a.file))
        text = " ".join(str(x) for x in [d.get("opening_question"), d.get("ending_answer")] + [b.get("narration") or b.get("picture") for b in d.get("beats") or []] if x)
        lang = a.speech or speech_language(text); rate = a.rate or rates()[lang]["rate"]
        out = make_sheet(d, lang, rate)
        pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True); write(a.out, out)
        print(t("narrate.written", out=a.out, n=len(out["lines"]), lang=lang, rate=rate, unit=unit_word(lang), seconds=out["seconds"]))
        return
    if a.out: sys.exit(t("narrate.out_with_lines"))
    lang = a.speech or (d.get("language") if d.get("language") in rates() else speech_language(" ".join(str(x.get("text") or "") for x in d["lines"])))
    rate = a.rate or (d.get("rate") if isinstance(d.get("rate"), (int, float)) and d.get("rate") > 0 else rates()[lang]["rate"])
    if not a.check:      # re-time after the text was written
        for x in d["lines"]: x["seconds"] = line_seconds(x, lang, rate)
        d.update(language=lang, rate=rate, rate_unit=rates()[lang]["unit"])
        tl = timeline(d, lang, rate); d["total_seconds"] = round(tl[-1][3], 1) if tl else 0.0
        write(a.file, d)
        print(t("narrate.retimed", n=len(d["lines"]), empty=sum(not (x.get("text") or "").strip() for x in d["lines"]), total=d["total_seconds"], target=d.get("seconds"), file=a.file)); return
    passed, failed, notes, tl, total = check(d, lang, rate, a)
    print(t("narrate.header", id=d.get("skeleton", ""), name=d.get("skeleton_name", ""), target=d.get("seconds"), n=len(tl), lang=lang, rate=rate, unit=unit_word(lang), total=total))
    for x, s, e, _ in tl:
        print(t("narrate.line", id=x.get("id", ""), start=f"{s:.1f}", end=f"{e:.1f}", beat=x.get("beat", ""), text=x.get("text") or t("narrate.no_text"))
              + (t("narrate.line_opens", q=x["opens"]) if (x.get("opens") or "").strip() else "")
              + (t("narrate.line_answers", ids=join(as_ids(x.get("answers")))) if as_ids(x.get("answers")) else ""))
    print()
    for x in passed: print(t("narrate.passed_line", x=x))
    for x in failed: print(t("narrate.failed_line", x=x))
    if notes:
        print(t("narrate.notes_header"))
        for x in notes: print(t("narrate.note_line", x=x))
    print(t("narrate.footer_all_passed") if not failed else t("narrate.footer_some_failed", n=len(failed)))
    sys.exit(1 if failed else 0)
if __name__ == "__main__": main()
