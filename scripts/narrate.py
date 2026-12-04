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
"reasons" at the top: "length", "first_line", "opening_answered".

Once the voice is recorded (needs ffmpeg):
  narrate.py lines.json --recording voice.wav [--subs voice.srt]   time every line from the recording: real start, end, spoken_seconds
                 written into the sheet; prints the voice's measured speaking rate and the check on the real timings
       with --subs: the subtitle cues are matched to the lines by their text (split and merged cues are fine; anything unmatched is listed)
       without:     the recording is cut at its pauses: of all the pauses, the N-1 that best fit the lines' lengths in words or characters
                    are chosen; boundaries that are a close call, or with no pause at all, are listed as uncertain
  --save-rate NAME     keep the measured rate in local/local.json under "speech_rates" (this machine only)
  --voice-name NAME    draft, re-time and check at a rate kept that way (--rate still wins)
  narrate.py lines.json --plan plan.json [--footage-map map.json | --footage DIR] [--srt narration.srt]
                 a plan roughcut.py, export.py and verify.py accept: one shot per line, or per run of lines in one beat that show the same
                 thing (an empty "shows" continues the shot before); each cut falls where its first line starts speaking; the first shot opens,
                 the rest hard-cut; "picture" is "shows". Timings come from the recording if the sheet was timed from one, otherwise they are
                 estimates. Also writes the narration as an SRT (default: next to the plan) for roughcut.py --voice … --subs … --snap-to-subs.
       --footage-map: {"L3": "clip.mp4", "L5": {"footage": "clip.mp4", "in_point": 12.5}, "<shows text>": …} keyed by line id or "shows" text
       --footage DIR: clips named after a line id (L3.mp4) or a shot number (03.mp4, shot3.mov) are laid in from their start
       anything else stays empty ("footage", "in_point") to fill by hand."""
import argparse, difflib, hashlib, json, math, os, pathlib, re, subprocess, sys
from common import ArgumentParser      # usage errors exit 1: exit 2 means "waiting for an answer"
from common import (LANG, ROOT, add_lang_arg, dump_json, join, load_library, narration_data, read_json, speech_language, speech_units, t,
                    require_ffmpeg, duration, read_srt_cues, speech_activity, local_config, KEY_TO_EN)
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
def norm_text(text):
    """Text reduced to what is said: lower case letters, digits, Han and kana; no spaces or punctuation."""
    return re.sub(r"[^0-9a-z぀-ヿ㐀-鿿豈-﫿]", "", str(text or "").lower())
def fingerprint(d): return hashlib.sha1("\n".join(norm_text(x.get("text")) for x in d.get("lines") or []).encode("utf-8")).hexdigest()[:12]
def recorded(d):
    """True when the sheet was timed from a recording and no line's text has changed since."""
    rec = d.get("recording")
    return (isinstance(rec, dict) and rec.get("fingerprint") == fingerprint(d) and bool(d.get("lines"))
            and all(isinstance(x.get("start"), (int, float)) and isinstance(x.get("end"), (int, float)) for x in d["lines"]))
def timeline(d, lang, rate, use_recording=True):
    """[(line, start, end_of_speech, end_with_pause)], seconds estimated from the text; an empty line counts its slot.
    A sheet timed from a recording (and unchanged since) gives the recorded times instead; the pause after a line runs to the next line's start."""
    if use_recording and recorded(d):
        lines = d["lines"]
        return [(x, x["start"], x["end"], max(x["end"], lines[k + 1]["start"]) if k + 1 < len(lines) else x["end"]) for k, x in enumerate(lines)]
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
    real = recorded(d)
    def say(x): return round(float(x.get("spoken_seconds") or x["end"] - x["start"]), 1) if real else line_seconds(x, lang, rate)
    ids = [str(x.get("id") or f"L{i + 1}") for i, x in enumerate(lines)]
    # 1 text
    empty = [i for i, x in zip(ids, lines) if not (x.get("text") or "").strip()]
    record(bool(lines) and not empty, t("narrate.ok_text"), t("narrate.bad_no_lines") if not lines else t("narrate.bad_empty", ids=join(empty[:12]), n=len(empty)))
    if not lines: return passed, failed, notes, tl, total
    # 2 length
    off = abs(total - target) / target if target else 1.0
    record(off <= a.tolerance or has_reason(reasons.get("length")), t("narrate.ok_length_recorded" if real else "narrate.ok_length", pct=round(a.tolerance * 100)),
           t("narrate.bad_length", total=total, target=target, pct=round(off * 100), more=round(total - target, 1)))
    # 3 first line
    first, bad = lines[0], []
    first_sec = say(first)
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
    long = [(i, say(x)) for i, x in zip(ids, lines) if say(x) > a.breath and not has_reason(x.get("reason"))]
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
# ---------- timing from a recording ----------
PAUSE_WEIGHT = 1.0       # how much a pause shorter than the usual line break costs, per unit of log(length ratio)
NO_PAUSE_COST = 4.0      # a boundary placed inside speech (no pause found there)
PUNCT_WEIGHT = 0.3       # each pause inside a line more or fewer than the punctuation inside it
CLOSE_CALL = 0.5         # a boundary whose best alternative costs less than this much more is listed as uncertain
def from_subtitles(lines, cues):
    """Line -> (start, end) from subtitle cues matched by text. Cues may split a line or hold several lines; a boundary inside a cue is
    placed by the share of characters. Returns (spans, notes, unmatched line indices, unmatched cue indices, shared-cue line indices)."""
    L = [norm_text(x.get("text")) for x in lines]; C = [norm_text(w) for _, _, w in cues]
    ls, cs = "".join(L), "".join(C)
    line_off = [sum(len(v) for v in L[:i]) for i in range(len(L) + 1)]; cue_off = [sum(len(v) for v in C[:j]) for j in range(len(C) + 1)]
    where = [None] * len(ls); hit_cue = [0] * len(C)
    for blk in difflib.SequenceMatcher(None, ls, cs, autojunk=False).get_matching_blocks():
        for k in range(blk.size): where[blk.a + k] = blk.b + k
    def cue_of(p): return max(j for j in range(len(C)) if cue_off[j] <= p) if C else 0
    for p in where:
        if p is not None: hit_cue[cue_of(p)] += 1
    def time_at(p, j):      # time at character boundary p, inside cue j
        s, e, _ = cues[j]; size = max(len(C[j]), 1)
        return s + (e - s) * min(max(p - cue_off[j], 0), size) / size
    spans, missing, shared = [], [], []
    for i in range(len(L)):
        got = [where[p] for p in range(line_off[i], line_off[i + 1]) if where[p] is not None]
        if not L[i] or len(got) < 0.5 * len(L[i]): spans.append(None); missing.append(i); continue
        lo, hi = min(got), max(got) + 1; jl, jh = cue_of(lo), cue_of(hi - 1)
        spans.append([time_at(lo, jl), time_at(hi, jh)])
        if lo > cue_off[jl] or hi < cue_off[jh + 1]: shared.append(i)
    bad_cues = [j for j in range(len(C)) if C[j] and hit_cue[j] < 0.5 * len(C[j])]
    for i in missing:      # placeholder: from the end of the matched line before to the start of the matched line after
        prev = next((spans[k][1] for k in range(i - 1, -1, -1) if spans[k]), cues[0][0] if cues else 0.0)
        nxt = next((spans[k][0] for k in range(i + 1, len(L)) if spans[k]), cues[-1][1] if cues else prev)
        spans[i] = [prev, nxt]
    k = 0
    while k < len(L):      # spread runs of unmatched lines over the time between their matched neighbours
        if k in missing:
            j = k
            while j + 1 < len(L) and j + 1 in missing: j += 1
            s, e = spans[k][0], spans[j][1]; w = [max(len(L[m]), 1) for m in range(k, j + 1)]; clock = s
            for m, wm in zip(range(k, j + 1), w): spans[m] = [clock, clock + (e - s) * wm / sum(w)]; clock = spans[m][1]
            k = j + 1
        else: k += 1
    for k in range(1, len(spans)):      # keep them in order, never overlapping
        spans[k][0] = max(spans[k][0], spans[k - 1][1]); spans[k][1] = max(spans[k][1], spans[k][0])
    return spans, missing, bad_cues, shared
INNER_PUNCT = re.compile(r"(?<![0-9])[,.;:!?，。！？、；：…—](?![0-9])(?=.*[^\s,.;:!?，。！？、；：…—\"'”」）)])")      # punctuation inside a line (not a decimal point, not at its end)
def from_pauses(units, act, texts=None):
    """Line -> (start, end) by choosing, among the recording's pauses, the N-1 that best fit the lines (dynamic programming): each line's
    share of the speaking time should match its share of the words or characters, and the pauses left inside a line should match the
    punctuation inside it (a narrator pauses at commas and full stops). A group of up to 4 lines may share one stretch of speech when too
    few pauses were found; the boundaries inside it are placed by the share of units and marked.
    Returns (spans, uncertain [(line index of the boundary's second line, why, alternative seconds)])."""
    N = len(units); s0, s1 = act["speech"][0][0], act["speech"][-1][1]; P = act["pauses"]; K = len(P)
    inner = [len(INNER_PUNCT.findall(str(x or "").strip())) for x in (texts or [""] * N)]; inner_cum = [0]
    for v in inner: inner_cum.append(inner_cum[-1] + v)
    pts = [(s0, s0)] + list(P) + [(s1, s1)]      # point 0 = the start of speech, K+1 = its end; a line runs from one point's end to the next's start
    U = sum(units) or N; ranked = sorted((e - s for s, e in P), reverse=True)[:max(N - 1, 1)]
    ref = ranked[len(ranked) // 2] if ranked else 0.3
    speech = max((s1 - s0) - sum(ranked[:N - 1]), 0.5 * (s1 - s0))
    expect = [max(speech * u / U, 0.2) for u in units]; cum = [0.0]
    for v in expect: cum.append(cum[-1] + v)
    def seg(j, i, a, b):
        return (math.log(max(pts[b][0] - pts[a][1], 0.05) / (cum[i] - cum[j])) ** 2 + NO_PAUSE_COST * (i - j - 1)
                + (PUNCT_WEIGHT * abs((b - a - 1) - (inner_cum[i] - inner_cum[j])) if texts else 0.0))
    def pause(b): return 0.0 if b == K + 1 else PAUSE_WEIGHT * max(0.0, math.log(ref / max(pts[b][1] - pts[b][0], 0.01)))
    INF = float("inf"); best = [[INF] * (K + 2) for _ in range(N + 1)]; back = [[None] * (K + 2) for _ in range(N + 1)]; best[0][0] = 0.0
    for i in range(1, N + 1):
        for b in range(1, K + 2):
            if (b == K + 1) != (i == N): continue
            pc = pause(b)
            for j in range(max(0, i - 4), i):
                for a in range(0, b):
                    if best[j][a] == INF: continue
                    c = best[j][a] + seg(j, i, a, b) + pc
                    if c < best[i][b]: best[i][b] = c; back[i][b] = (j, a)
    i, b, groups = N, K + 1, []
    if best[N][K + 1] == INF: return None, []
    while i > 0:
        j, a = back[i][b]; groups.append((j, i, a, b)); i, b = j, a
    groups.reverse(); spans = [None] * N; uncertain = []
    for j, i, a, b in groups:
        s, e = pts[a][1], pts[b][0]; clock = s
        for m in range(j, i):
            share = expect[m] / (cum[i] - cum[j]); spans[m] = [clock, clock + (e - s) * share]; clock = spans[m][1]
            if m > j: uncertain.append((m, "no_pause", None))
    rest = [[INF] * (K + 2) for _ in range(N + 1)]; rest[N][K + 1] = 0.0      # best cost of the lines from i on, starting after point a
    for i in range(N - 1, -1, -1):
        for a in range(0, K + 1):
            for i2 in range(i + 1, min(N, i + 4) + 1):
                for b in range(a + 1, K + 2):
                    if (b == K + 1) != (i2 == N) or rest[i2][b] == INF: continue
                    c = seg(i, i2, a, b) + pause(b) + rest[i2][b]
                    if c < rest[i][a]: rest[i][a] = c
    total = best[N][K + 1]
    for j, i, a, b in groups[:-1]:      # close calls: the best whole layout with this boundary at another pause costs little more (a shifted chain counts too)
        alts = [(best[i][x] + rest[i][x], x) for x in range(1, K + 1) if x != b and best[i][x] < INF and rest[i][x] < INF]
        if alts:
            cost, x = min(alts)
            if cost - total < CLOSE_CALL: uncertain.append((i, "close", round(pts[x][1], 2)))
        if pts[b][1] - pts[b][0] < 0.12: uncertain.append((i, "short", None))
    return spans, sorted(set(uncertain), key=lambda u: u[0])
def sheet_relative(f, sheet):
    """A file as written into the narration sheet: relative to the sheet's folder (no absolute local folders in shared files)."""
    try: return pathlib.Path(os.path.relpath(os.path.abspath(f), os.path.dirname(os.path.abspath(sheet)))).as_posix()
    except ValueError: return pathlib.Path(f).name      # another drive on Windows
def recording_path(d, a):
    """The recording named in the narration sheet: stored relative to the sheet's folder (older sheets hold a bare name, read the same way)."""
    return pathlib.Path(os.path.abspath(a.file)).parent / d["recording"]["file"]
def local_file():
    return pathlib.Path(os.environ.get("PLOTREEL_LOCAL_FILE") or ROOT / "local" / "local.json")
def saved_rates():
    """Speech rates kept on this machine: {name: {"language", "rate"}} from local/local.json (or the file PLOTREEL_LOCAL_FILE names)."""
    if os.environ.get("PLOTREEL_LOCAL_FILE"):
        try: conf = {KEY_TO_EN.get(k, k): v for k, v in json.loads(local_file().read_text(encoding="utf-8")).items()}
        except (OSError, ValueError): conf = {}
    else: conf = local_config()
    rates_ = conf.get("speech_rates") or {}
    return {k: v for k, v in rates_.items() if isinstance(v, dict) and isinstance(v.get("rate"), (int, float)) and v["rate"] > 0} if isinstance(rates_, dict) else {}
def save_rate(name, lang, rate):
    f = local_file(); conf = {}
    if f.exists():
        try: conf = json.loads(f.read_text(encoding="utf-8"))
        except ValueError: sys.exit(t("narrate.local_broken", path=f))
    key = next((k for k in conf if KEY_TO_EN.get(k, k) == "speech_rates"), "speech_rates")
    if not isinstance(conf.get(key), dict): conf[key] = {}
    conf[key][name] = {"language": lang, "rate": rate}
    f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(conf, ensure_ascii=False, indent=1), encoding="utf-8")
    return f
def calibrate(d, a, lang, rate):
    """Time every line from a.recording (and a.subs if given); write start, end, spoken_seconds and "recording" into the sheet. Returns lines to print."""
    require_ffmpeg()
    lines = d["lines"]; ids = [str(x.get("id") or f"L{i + 1}") for i, x in enumerate(lines)]
    if not pathlib.Path(a.recording).is_file(): sys.exit(t("narrate.no_recording", path=a.recording))
    empty = [i for i, x in zip(ids, lines) if not (x.get("text") or "").strip()]
    if empty: sys.exit(t("narrate.calibrate_needs_text", ids=join(empty[:12])))
    length = duration(a.recording) or sys.exit(t("narrate.recording_unreadable", path=a.recording))
    units = [speech_units(x.get("text"), lang) for x in lines]; out = []
    estimated = timeline(d, lang, rate, use_recording=False); est_total = round(estimated[-1][3], 1); est_say = sum(e - s for _, s, e, _ in estimated)
    if a.subs:
        cues = read_srt_cues(a.subs)
        if not cues: sys.exit(t("narrate.subs_empty", path=a.subs))
        spans, missing, bad_cues, shared = from_subtitles(lines, cues); how = "subtitles"
        out.append(t("narrate.cal_head_subs", file=pathlib.Path(a.recording).name, subs=pathlib.Path(a.subs).name, n=len(lines), cues=len(cues)))
        if missing: out.append(t("narrate.cal_lines_unmatched", ids=join(ids[i] for i in missing)))
        if bad_cues: out.append(t("narrate.cal_cues_unmatched", items=join(t("narrate.cue_item", no=j + 1, text=cues[j][2][:30]) for j in bad_cues[:8]), n=len(bad_cues)))
        if shared: out.append(t("narrate.cal_shared", ids=join(ids[i] for i in shared)))
        guessed = set(missing) | set(shared); act = speech_activity(a.recording) if guessed else None; snapped = []
        for k in range(1, len(lines)):      # a boundary placed by character count moves to the recording's nearest pause within 0.8 s
            if not act or not ({k - 1, k} & guessed): continue
            at = (spans[k - 1][1] + spans[k][0]) / 2
            near = [p for p in act["pauses"] if abs((p[0] + p[1]) / 2 - at) <= 0.8 and p[0] > spans[k - 1][0] and p[1] < spans[k][1]]
            if near:
                p = min(near, key=lambda p: abs((p[0] + p[1]) / 2 - at))
                if abs(spans[k][0] - p[1]) > 0.02 or abs(spans[k - 1][1] - p[0]) > 0.02: snapped.append(ids[k])
                spans[k - 1][1], spans[k][0] = p[0], p[1]
        if snapped: out.append(t("narrate.cal_snapped", ids=join(snapped)))
        uncertain_ids = [ids[i] for i in sorted(guessed)]
    else:
        act = speech_activity(a.recording)
        if not act: sys.exit(t("narrate.recording_silent", path=a.recording))
        P = act["pauses"]; how = "pauses"
        out.append(t("narrate.cal_head_pauses", file=pathlib.Path(a.recording).name, n=len(lines), pauses=len(P), need=len(lines) - 1, start=act["speech"][0][0], end=act["speech"][-1][1]))
        spans, unsure = from_pauses(units, act, [x.get("text") for x in lines]) if len(lines) > 1 else ([[act["speech"][0][0], act["speech"][-1][1]]], [])
        if spans is None: sys.exit(t("narrate.cal_failed", n=len(lines), pauses=len(P)))
        if len(P) < len(lines) - 1: out.append(t("narrate.cal_too_few", pauses=len(P), need=len(lines) - 1))
        why = {"no_pause": "narrate.why_no_pause", "close": "narrate.why_close", "short": "narrate.why_short"}
        for i, kind, alt in unsure:
            out.append(t("narrate.cal_unsure_line", a=ids[i - 1], b=ids[i], at=round(spans[i][0], 2), why=t(why[kind], alt=alt)))
        uncertain_ids = list(dict.fromkeys(ids[i] for i, _, _ in unsure))
        out.append(t("narrate.cal_sure", n=len(lines) - 1 - len(uncertain_ids), total=len(lines) - 1) + (t("narrate.cal_advice") if uncertain_ids else ""))
    for x, (s, e) in zip(lines, spans):
        x["start"], x["end"] = round(s, 2), round(max(e, s), 2); x["spoken_seconds"] = round(x["end"] - x["start"], 2)
    speaking = sum(x["spoken_seconds"] for x in lines); measured = round(sum(units) / speaking, 2) if speaking else 0.0
    real_total = round(lines[-1]["end"], 1)
    d["recording"] = {"file": sheet_relative(a.recording, a.file), "seconds": round(length, 2), "timed_by": how, "speaking_seconds": round(speaking, 2),
                      "rate": measured, "rate_unit": rates()[lang]["unit"], "estimated_seconds": est_total, "uncertain": uncertain_ids, "fingerprint": fingerprint(d)}
    pct = round((real_total - est_total) / est_total * 100) if est_total else 0
    out.append(t("narrate.cal_rate", rate=measured, unit=unit_word(lang), old=rate, est=est_total, real=real_total, pct=f"{pct:+d}",
                 say_est=round(est_say, 1), say_real=round(speaking, 1)))
    return out
# ---------- narration -> edit plan and subtitles ----------
VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mkv", ".avi", ".webm", ".mxf", ".mts"}
def srt_time(x):
    ms = int(round(x * 1000)); return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
def write_srt(path, tl):
    blocks = [f"{k + 1}\n{srt_time(s)} --> {srt_time(e)}\n{(x.get('text') or '').strip()}\n" for k, (x, s, e, _) in enumerate(tl)]
    pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True); pathlib.Path(path).write_text("\n".join(blocks), encoding="utf-8")
def hint_path(p, plan_path):
    """A path as written into the plan: relative to the plan's folder when inside it, otherwise just the file name (no local folders in shared files)."""
    p = pathlib.Path(p).resolve(); base = pathlib.Path(plan_path).resolve().parent
    try: return str(p.relative_to(base))
    except ValueError: return p.name
def read_footage_map(path):
    try: m = json.loads(pathlib.Path(path).read_text(encoding="utf-8-sig"))
    except OSError: sys.exit(t("narrate.map_unreadable", path=path))
    except ValueError as e: sys.exit(t("narrate.map_bad", path=path, line=getattr(e, "lineno", "?")))
    items = m.items() if isinstance(m, dict) else [(x.get("line") or x.get("shows") or x.get("id"), x) for x in m if isinstance(x, dict)] if isinstance(m, list) else []
    base = pathlib.Path(path).resolve().parent; out = {}
    for k, v in items:
        v = {"footage": v} if isinstance(v, str) else {KEY_TO_EN.get(kk, kk): vv for kk, vv in v.items()} if isinstance(v, dict) else {}
        if not k or not v.get("footage"): continue
        f = pathlib.Path(v["footage"]); f = f if f.is_absolute() else base / f
        out[str(k).strip().lower()] = {"footage": str(f.resolve()), "in_point": float(v.get("in_point") or 0)}
    return out
def footage_by_name(folder, n_shots, groups, ids):
    """Clips in a folder named after a line id or a shot number -> {key: {"footage", "in_point": 0}} keyed like a footage map."""
    folder = pathlib.Path(folder)
    if not folder.is_dir(): sys.exit(t("narrate.footage_not_dir", path=folder))
    out, unused = {}, []
    for f in sorted(folder.iterdir()):
        if f.suffix.lower() not in VIDEO_EXT: continue
        stem = f.stem.strip().lower(); m = re.fullmatch(r"(?:shot|镜)?[_ -]?0*(\d+)", stem)
        if stem in (i.lower() for i in ids): out[stem] = {"footage": str(f.resolve()), "in_point": 0.0}
        elif m and 1 <= int(m[1]) <= n_shots: out[ids[groups[int(m[1]) - 1][0]].lower()] = {"footage": str(f.resolve()), "in_point": 0.0}
        else: unused.append(f.name)
    return out, unused
def make_plan(d, lang, rate, a):
    """The narration sheet as a production plan; writes the plan and the SRT. Returns lines to print."""
    lines = d["lines"]; ids = [str(x.get("id") or f"L{i + 1}") for i, x in enumerate(lines)]
    real = recorded(d); tl = timeline(d, lang, rate); out = []
    if d.get("recording") and not real: out.append(t("narrate.recording_stale", file=d["recording"].get("file", "")))
    def shows(k): return (lines[k].get("shows") or "").strip()
    groups = []
    for k in range(len(lines)):
        if groups and lines[k].get("beat", "") == lines[groups[-1][0]].get("beat", "") and (not shows(k) or shows(k).lower() == shows(groups[-1][0]).lower()): groups[-1].append(k)
        else: groups.append([k])
    total = round(max(float(d["recording"].get("seconds") or 0), tl[-1][3]) if real else tl[-1][3], 2)
    starts = [0.0] + [round(tl[g[0]][1], 2) for g in groups[1:]]
    known = read_footage_map(a.footage_map) if a.footage_map else {}; unused = []
    if a.footage: known, unused = footage_by_name(a.footage, len(groups), groups, ids)
    shots = []
    for n, g in enumerate(groups):
        start, end = starts[n], (starts[n + 1] if n + 1 < len(groups) else total)
        clip = next((known[key] for k in g for key in (ids[k].lower(), shows(k).lower()) if key and key in known), None)
        shots.append({"shot_no": n + 1, "beat": lines[g[0]].get("beat", ""), "start": start, "end": end, "cut_in": "opening" if n == 0 else "hard-cut",
                      "picture": shows(g[0]), "line_ids": [ids[k] for k in g], "narration": " ".join((lines[k].get("text") or "").strip() for k in g) if lang == "en" else "".join((lines[k].get("text") or "").strip() for k in g),
                      "footage": clip["footage"] if clip else "", "in_point": clip["in_point"] if clip else None,
                      "out_point": round(clip["in_point"] + end - start, 2) if clip else None})
    plan_path = pathlib.Path(a.plan); srt = pathlib.Path(a.srt) if a.srt else plan_path.with_suffix(".srt")
    for m in shots:
        if m["footage"]: m["footage"] = hint_path(m["footage"], plan_path) if pathlib.Path(m["footage"]).resolve().is_relative_to(plan_path.resolve().parent) else m["footage"]
    plan = {"idea": d.get("idea", ""), "seconds": total, "target_seconds": d.get("seconds"), "skeleton": d.get("skeleton"), "skeleton_name": d.get("skeleton_name", ""),
            "types": d.get("types") or ["voiceover"], "feeling": d.get("feeling", ""), "opening_question": d.get("opening_question", ""), "ending_answer": d.get("ending_answer", ""),
            "language": lang, "timed_by": "recording" if real else "estimate", "rhythm_trend": "free",
            "rhythm_reason": t("narrate.plan_rhythm_reason"), "voice": hint_path(recording_path(d, a), plan_path) if real else "", "subs": hint_path(srt, plan_path),
            "sound": [], "shots": shots}
    empty = [m["shot_no"] for m in shots if not m["footage"]]
    plan["next_step"] = t("narrate.plan_next_fill", nos=join(empty[:12] + (["…"] if len(empty) > 12 else []))) if empty else t("narrate.plan_next_cut")
    plan_path.parent.mkdir(parents=True, exist_ok=True); write(plan_path, plan); write_srt(srt, tl)
    out.append(t("narrate.plan_written", plan=plan_path, n=len(shots), lines=len(lines), seconds=total, how=t("narrate.timed_recording" if real else "narrate.timed_estimate"), srt=srt))
    if not real: out.append(t("narrate.plan_estimate_warning"))
    if a.footage or a.footage_map: out.append(t("narrate.plan_filled", n=len(shots) - len(empty), total=len(shots)))
    if unused: out.append(t("narrate.footage_unused", names=join(unused[:8]), n=len(unused)))
    if empty: out.append(t("narrate.plan_missing", nos=join(empty[:12] + (["…"] if len(empty) > 12 else [])), n=len(empty)))
    else:
        voice = a.recording or (str(recording_path(d, a)) if real else "voice.wav")
        out.append(t("narrate.plan_cut_hint", plan=plan_path, out=plan_path.with_name(plan_path.stem + "_rough.mp4"), voice=voice, srt=srt))
        short = []
        for m in shots:
            f = pathlib.Path(m["footage"]); f = f if f.is_absolute() else plan_path.resolve().parent / f
            if f.exists() and m["in_point"] + (m["end"] - m["start"]) > (duration(f) or 1e9) + 0.05: short.append(m["shot_no"])
        if short: out.append(t("narrate.plan_short_footage", nos=join(short)))
    return out
def print_check(d, lang, rate, a):
    """Run the check and print it; returns the exit code (0 = all passed)."""
    passed, failed, notes, tl, total = check(d, lang, rate, a)
    if recorded(d): print(t("narrate.header_recorded", id=d.get("skeleton", ""), name=d.get("skeleton_name", ""), target=d.get("seconds"), n=len(tl), file=d["recording"].get("file", ""), total=total))
    else: print(t("narrate.header", id=d.get("skeleton", ""), name=d.get("skeleton_name", ""), target=d.get("seconds"), n=len(tl), lang=lang, rate=rate, unit=unit_word(lang), total=total))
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
    return 1 if failed else 0
def write(path, d):
    tmp = pathlib.Path(path).with_suffix(".json.tmp"); tmp.write_text(dump_json(d, indent=1), encoding="utf-8"); os.replace(tmp, path)      # an error halfway cannot destroy what was written by hand
def main():
    p = ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("file"); p.add_argument("--out", "--出", dest="out"); p.add_argument("--check", "--查", dest="check", action="store_true")
    p.add_argument("--speech", "--口播语言", dest="speech", choices=("en", "zh", "ja"), help=t("narrate.help_speech"))
    p.add_argument("--rate", "--语速", dest="rate", type=float, help=t("narrate.help_rate"))
    p.add_argument("--tolerance", dest="tolerance", type=float, default=0.10, help=t("narrate.help_tolerance"))
    p.add_argument("--first-seconds", dest="first_seconds", type=float, default=3.0, help=t("narrate.help_first_seconds"))
    p.add_argument("--gap", dest="gap", type=float, default=8.0, help=t("narrate.help_gap"))
    p.add_argument("--breath", dest="breath", type=float, default=6.0, help=t("narrate.help_breath"))
    p.add_argument("--still", dest="still", type=float, default=8.0, help=t("narrate.help_still"))
    p.add_argument("--recording", "--录音", dest="recording", help=t("narrate.help_recording"))
    p.add_argument("--subs", "--字幕", dest="subs", help=t("narrate.help_subs"))
    p.add_argument("--save-rate", "--存语速", dest="save_rate", help=t("narrate.help_save_rate"))
    p.add_argument("--voice-name", "--声音", dest="voice_name", help=t("narrate.help_voice_name"))
    p.add_argument("--plan", "--出制作单", dest="plan", help=t("narrate.help_plan"))
    p.add_argument("--footage-map", "--素材表", dest="footage_map", help=t("narrate.help_footage_map"))
    p.add_argument("--footage", "--素材", dest="footage", help=t("narrate.help_footage"))
    p.add_argument("--srt", dest="srt", help=t("narrate.help_srt"))
    add_lang_arg(p)
    a = p.parse_args()
    if a.rate is not None and a.rate <= 0: sys.exit(t("narrate.bad_rate"))
    if a.subs and not a.recording: sys.exit(t("narrate.subs_needs_recording"))
    if a.save_rate and not a.recording: sys.exit(t("narrate.save_needs_recording"))
    if (a.footage or a.footage_map or a.srt) and not a.plan: sys.exit(t("narrate.footage_needs_plan"))
    if a.footage and a.footage_map: sys.exit(t("narrate.footage_one_way"))
    if a.voice_name:
        saved = saved_rates()
        if a.voice_name not in saved: sys.exit(t("narrate.unknown_voice", name=a.voice_name, names=join(saved) or "-"))
        if a.rate is None: a.rate = float(saved[a.voice_name]["rate"])
        if not a.speech and saved[a.voice_name].get("language") in rates(): a.speech = saved[a.voice_name]["language"]
    d = read_json(a.file, "narrate.what_file")
    if "lines" not in d and (a.recording or a.plan): sys.exit(t("narrate.needs_lines_sheet"))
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
    if a.recording or a.plan:
        code = 0
        if a.recording:
            for x in calibrate(d, a, lang, rate): print(x)
            write(a.file, d)
            if a.save_rate:
                f = save_rate(a.save_rate, lang, d["recording"]["rate"]); print(t("narrate.rate_saved", name=a.save_rate, rate=d["recording"]["rate"], unit=unit_word(lang), path=f))
            else: print(t("narrate.rate_save_hint", rate=d["recording"]["rate"]))
            print(); code = print_check(d, lang, rate, a)
        if a.plan:
            if a.recording: print()
            for x in make_plan(d, lang, rate, a): print(x)
        sys.exit(code)
    if not a.check:      # re-time after the text was written
        for x in d["lines"]: x["seconds"] = line_seconds(x, lang, rate)
        d.update(language=lang, rate=rate, rate_unit=rates()[lang]["unit"])
        tl = timeline(d, lang, rate, use_recording=False); d["total_seconds"] = round(tl[-1][3], 1) if tl else 0.0
        write(a.file, d)
        print(t("narrate.retimed", n=len(d["lines"]), empty=sum(not (x.get("text") or "").strip() for x in d["lines"]), total=d["total_seconds"], target=d.get("seconds"), file=a.file))
        if d.get("recording"): print(t("narrate.recording_kept", file=d["recording"].get("file", "")) if recorded(d) else t("narrate.recording_stale", file=d["recording"].get("file", "")))
        return
    if d.get("recording") and not recorded(d): print(t("narrate.recording_stale", file=d["recording"].get("file", "")))
    sys.exit(print_check(d, lang, rate, a))
if __name__ == "__main__": main()
