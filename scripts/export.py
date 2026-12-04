#!/usr/bin/env python3
"""Timeline export: turn a plan with footage (the same input roughcut.py takes) into a timeline an editing app can open, so the rough cut can be finished there.
Usage: export.py plan.json --out timeline        writes timeline.fcpxml and timeline.edl
  FCPXML 1.8: Final Cut Pro; DaVinci Resolve imports it too. Media are linked by absolute file URLs; dissolves become Cross Dissolve
              transitions, a dip to black becomes two dissolves through a gap, sound-leads becomes a split edit (audio before video);
              every beat start gets a marker named after the beat.
  CMX3600 EDL: Premiere Pro, Resolve, Avid. Clips are named in "* FROM CLIP NAME" comments (reel AX), so the app relinks them by name;
              dissolves are D events, a dip to black dissolves through BL (black); with sound-leads the audio goes in its own events;
              beat starts are "* LOC:" comments (read by Avid; other apps may ignore them).
Frame rate and source timecode come from ffprobe (the first clip's rate, or --fps). Joins follow each shot's cut_in as in roughcut.py
(--transition-seconds, --lead-seconds, --hard-cuts-only). Options: --formats fcpxml,edl  --name "My film"  --start-tc 01:00:00:00"""
import argparse, pathlib, sys, xml.etree.ElementTree as ET
from common import ArgumentParser      # usage errors exit 1: exit 2 means "waiting for an answer"
from fractions import Fraction
from common import require_ffmpeg, read_json, join, t, add_lang_arg, edit_joins, resolve_footage_paths, tc_to_seconds
from common import validate_shots, probe_footage, footage_range_problems, parse_rate
CROSS_DISSOLVE_UID = "FxPlug:4731E73A-8DAC-4113-9A30-AE85B1761265"      # Final Cut Pro's built-in Cross Dissolve; Resolve matches the transition by its name

class Clock:
    """Seconds <-> whole frames at one rate; FCPXML times as rational seconds; timecode for the EDL (non-drop frame)."""
    def __init__(self, rate): self.num, self.den = rate; self.fps = round(self.num / self.den)
    def frames(self, seconds): return int(round(seconds * self.num / self.den))
    def time(self, frames):
        x = Fraction(frames * self.den, self.num)
        return "0s" if x == 0 else f"{x.numerator}s" if x.denominator == 1 else f"{x.numerator}/{x.denominator}s"
    def tc(self, frames):
        f = frames % self.fps; s = frames // self.fps
        return f"{s // 3600:02d}:{s // 60 % 60:02d}:{s % 60:02d}:{f:02d}"

def layout(shots, joins, clock, media, warnings):
    """Every shot in whole frames: rec in/out on the timeline, src in/out in its file (file timecode included), plus how it joins the one before.
    A dissolve needs footage past the edit on both sides (half the dissolve before the incoming shot's in point, half after the outgoing
    shot's out point), and sound-leads needs the incoming sound's lead before its in point. Where the footage does not have it, the
    transition is shortened to the handle there is, or becomes a cut, and a line is added to `warnings`. A dip to black needs no handles."""
    out = []
    for i, (m, j) in enumerate(zip(shots, joins)):
        info = media[m["footage"]]; src0 = clock.frames(info["timecode_seconds"])
        rin, rout = clock.frames(m["start"]), clock.frames(m["end"]); sin = src0 + clock.frames(m["in_point"])
        half = max(1, clock.frames(j["seconds"] / 2)) if j["kind"] in ("dissolve", "black") else 0
        lead = max(1, clock.frames(j["seconds"])) if j["kind"] == "sound-leads" else 0
        kind, no = j["kind"], m.get("shot_no", i + 1)
        if kind in ("dissolve", "sound-leads") and i:
            want = half if kind == "dissolve" else lead
            head = clock.frames(m["in_point"])      # footage before this shot's in point
            p = shots[i - 1]; pinfo = media[p["footage"]]
            tail = clock.frames(pinfo["seconds"]) - clock.frames(p["in_point"]) - (out[-1]["rout"] - out[-1]["rin"]) if pinfo["seconds"] else want      # after the previous shot's out point
            have = max(0, min(head, tail) if kind == "dissolve" else head)
            if have < want:
                k = 2 if kind == "dissolve" else 1
                warnings.append(t("export.handle_short", no=no, kind=t("export.kind_" + kind.replace("-", "_")), want=want * k, have=have * k,
                                  what=t("export.handle_shortened") if have else t("export.handle_cut")))
                if not have: kind, half, lead = "cut", 0, 0
                elif kind == "dissolve": half = have
                else: lead = have
        out.append({"no": no, "beat": m.get("beat", ""), "file": m["footage"], "name": pathlib.Path(m["footage"]).name, "rin": rin, "rout": rout,
                    "sin": sin, "sout": sin + rout - rin, "join": kind, "half": half, "lead": lead, "has_audio": info["has_audio"], "src_rate": info["rate"], "src_seconds": info["timecode_seconds"] + m["in_point"]})
    return out

def beat_starts(items):
    seen, out = set(), []
    for x in items:
        if x["beat"] and x["beat"] not in seen: seen.add(x["beat"]); out.append((x["rin"], x["beat"], x))
    return out

def fcpxml(items, clock, media, name, start_tc, seq_size):
    root = ET.Element("fcpxml", version="1.8"); res = ET.SubElement(root, "resources")
    formats, assets = {}, {}
    def fmt(w, h, rate):
        key = (w, h, rate)
        if key not in formats:
            formats[key] = f"r{len(formats) + len(assets) + 1}"
            ET.SubElement(res, "format", id=formats[key], frameDuration=Clock(rate).time(1), width=str(w), height=str(h))
        return formats[key]
    seq_fmt = fmt(seq_size[0], seq_size[1], (clock.num, clock.den))
    for x in items:
        f = x["file"]
        if f in assets: continue
        info = media[f]; ac = Clock(info["rate"])
        aid = f"r{len(formats) + len(assets) + 1}"; assets[f] = aid
        attrs = {"id": aid, "name": pathlib.Path(f).stem, "src": pathlib.Path(f).resolve().as_uri(), "start": ac.time(ac.frames(info["timecode_seconds"])),
                 "duration": ac.time(ac.frames(info["seconds"])), "hasVideo": "1", "format": fmt(info["width"] or seq_size[0], info["height"] or seq_size[1], info["rate"])}
        if info["has_audio"]: attrs.update(hasAudio="1", audioSources="1", audioChannels=str(info["audio_channels"]), audioRate=str(info["audio_rate"]))
        ET.SubElement(res, "asset", attrs)
    effect = None
    if any(x["join"] in ("dissolve", "black") for x in items):
        effect = f"r{len(formats) + len(assets) + 1}"; ET.SubElement(res, "effect", id=effect, name="Cross Dissolve", uid=CROSS_DISSOLVE_UID)
    lib = ET.SubElement(root, "library"); ev = ET.SubElement(lib, "event", name=name); proj = ET.SubElement(ev, "project", name=name)
    total = items[-1]["rout"]
    seq = ET.SubElement(proj, "sequence", format=seq_fmt, duration=clock.time(total), tcStart=clock.time(start_tc), tcFormat="NDF", audioLayout="stereo", audioRate="48k")
    spine = ET.SubElement(seq, "spine")
    marks = {id(x): b for _, b, x in beat_starts(items)}
    def transition(offset, frames):
        tr = ET.SubElement(spine, "transition", name="Cross Dissolve", offset=clock.time(start_tc + offset), duration=clock.time(frames))
        ET.SubElement(tr, "filter-video", ref=effect, name="Cross Dissolve")
    for i, x in enumerate(items):
        nxt = items[i + 1] if i + 1 < len(items) else None
        rin, rout, sin = x["rin"], x["rout"], x["sin"]
        if x["join"] == "black": rin += x["half"]; sin += x["half"]      # the gap through black takes half a transition off each side
        if nxt and nxt["join"] == "black": rout -= nxt["half"]
        if x["join"] == "dissolve": transition(x["rin"] - x["half"], 2 * x["half"])
        if x["join"] == "black":
            transition(x["rin"] - 2 * x["half"], 2 * x["half"])
            ET.SubElement(spine, "gap", name="Black", offset=clock.time(start_tc + x["rin"] - x["half"]), start="0s", duration=clock.time(2 * x["half"]))
            transition(x["rin"], 2 * x["half"])
        attrs = {"ref": assets[x["file"]], "offset": clock.time(start_tc + rin), "name": x["name"], "start": clock.time(sin), "duration": clock.time(rout - rin), "tcFormat": "NDF"}
        if x["lead"] and media[x["file"]]["has_audio"]: attrs.update(audioStart=clock.time(sin - x["lead"]), audioDuration=clock.time(rout - rin + x["lead"]))
        if nxt and nxt["lead"] and media[x["file"]]["has_audio"]: attrs.update(audioDuration=clock.time(rout - rin - nxt["lead"] + (x["lead"] if x["lead"] else 0)))
        clip = ET.SubElement(spine, "asset-clip", attrs)
        if id(x) in marks: ET.SubElement(clip, "marker", start=clock.time(sin), duration=clock.time(1), value=marks[id(x)])
    ET.indent(root, " ")
    return '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE fcpxml>\n\n' + ET.tostring(root, encoding="unicode") + "\n"

def edl_line(no, reel, track, how, dur, si, so, ri, ro, clock, src=None):
    """One CMX3600 event line. Event numbers have three digits: past 999 they start again at 001.
    Source times are given in timeline frames; `src` (frames -> timecode) writes them in the clip's own timecode."""
    s = src or clock.tc
    return f"{(no - 1) % 999 + 1:03d}  {reel:<8} {track:<5} {how:<4} {dur:>3} {s(si)} {s(so)} {clock.tc(ri)} {clock.tc(ro)}"

def source_tc(x, clock):
    """frames -> timecode in the clip's own timecode. A clip at the timeline's rate counts in timeline frames, as always; a clip at another
    rate is measured in seconds from its in point and written at its own rate (29.97 footage on a 25 fps timeline keeps its own frame numbers)."""
    if tuple(x["src_rate"]) == (clock.num, clock.den): return clock.tc
    c = Clock(x["src_rate"])
    return lambda f: c.tc(c.frames(x["src_seconds"] + (f - x["sin"]) * clock.den / clock.num))

def edl_events(items, clock, start_tc, track, audio=False, first_no=0):
    """CMX3600 events for one track. audio=True: the audio of a split edit (sound-leads moves the cut earlier; black is a plain cut);
    clips without sound get no audio event. `track` may be a function of the item (AA/V for a clip with sound, V without)."""
    lines, no = [], first_no
    track_of = track if callable(track) else (lambda x: track)
    src = {id(x): source_tc(x, clock) for x in items}
    cuts = []      # per item: (rec_in, src_in, join, frames)
    for x in items:
        if audio and x["join"] == "sound-leads": cuts.append((x["rin"] - x["lead"], x["sin"] - x["lead"], "cut", 0))
        elif audio and x["join"] == "black": cuts.append((x["rin"], x["sin"], "cut", 0))
        else: cuts.append((x["rin"], x["sin"], x["join"] if x["join"] != "sound-leads" else "cut", x["half"]))
    locs = {id(x): b for _, b, x in beat_starts(items)}
    for i, x in enumerate(items):
        rin, sin, how, half = cuts[i]
        if audio and not x["has_audio"]: continue
        if audio and how == "dissolve" and not items[i - 1]["has_audio"]: rin, sin, how = rin - half, sin - half, "cut"      # nothing to dissolve from: the sound starts with the dissolve
        track = track_of(x); sc = src[id(x)]
        rout = cuts[i + 1][0] if i + 1 < len(items) else x["rout"]
        nxt = cuts[i + 1] if i + 1 < len(items) else None
        if nxt and nxt[2] in ("dissolve", "black"): rout = nxt[0] - (nxt[3] if nxt[2] == "dissolve" else 2 * nxt[3])
        sout = sin + (rout - rin)
        r0, r1 = start_tc + rin, start_tc + rout
        if how == "dissolve" and i:
            p = items[i - 1]; pin, psin = cuts[i - 1][0], cuts[i - 1][1]; ps = psin + (rin - half - pin)
            no += 1; d = 2 * half
            lines += [edl_line(no, "AX", track, "C", "", ps, ps, start_tc + rin - half, start_tc + rin - half, clock, src[id(p)]),
                      edl_line(no, "AX", track, "D", f"{d:03d}", sin - half, sout, start_tc + rin - half, r1, clock, sc),
                      f"* FROM CLIP NAME: {p['name']}", f"* TO CLIP NAME: {x['name']}"]
        elif how == "black" and i:
            p = items[i - 1]; pin, psin = cuts[i - 1][0], cuts[i - 1][1]; d = 2 * half; ps = psin + (rin - d - pin)
            no += 1
            lines += [edl_line(no, "AX", track, "C", "", ps, ps, start_tc + rin - d, start_tc + rin - d, clock, src[id(p)]),
                      edl_line(no, "BL", track, "D", f"{d:03d}", 0, d, start_tc + rin - d, start_tc + rin, clock),
                      f"* FROM CLIP NAME: {p['name']}", "* TO CLIP NAME: BLACK", ""]
            no += 1
            lines += [edl_line(no, "BL", track, "C", "", 0, 0, start_tc + rin, start_tc + rin, clock),
                      edl_line(no, "AX", track, "D", f"{d:03d}", sin, sout, r0, r1, clock, sc),
                      "* FROM CLIP NAME: BLACK", f"* TO CLIP NAME: {x['name']}"]
        else:
            no += 1; lines += [edl_line(no, "AX", track, "C", "", sin, sout, r0, r1, clock, sc), f"* FROM CLIP NAME: {x['name']}"]
        if not audio and id(x) in locs: lines.append(f"* LOC: {clock.tc(start_tc + x['rin'])} YELLOW  {locs[id(x)]}")
        lines.append("")
    return lines, no

def edl(items, clock, name, start_tc):
    """The EDL text and its number of events."""
    head = [f"TITLE: {name}", "FCM: NON-DROP FRAME", ""]
    split = any(x["join"] == "sound-leads" for x in items) and any(x["has_audio"] for x in items)
    if not split:
        body, n = edl_events(items, clock, start_tc, lambda x: "AA/V" if x["has_audio"] else "V")
        return "\n".join(head + body), n
    video, n = edl_events(items, clock, start_tc, "V")
    audio, n = edl_events(items, clock, start_tc, "AA", audio=True, first_no=n)      # audio events continue the numbering after the video ones
    return "\n".join(head + video + audio), n

def main():
    p = ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("plan"); p.add_argument("--out", "--出", dest="out", required=True)
    p.add_argument("--formats", "--格式", dest="formats", default="fcpxml,edl"); p.add_argument("--fps", "--帧率", dest="fps"); p.add_argument("--name", "--名", dest="name")
    p.add_argument("--start-tc", "--起始时间码", dest="start_tc", default="00:00:00:00")
    p.add_argument("--hard-cuts-only", "--只硬切", dest="hard_cuts_only", action="store_true")
    p.add_argument("--transition-seconds", "--转场秒", dest="transition_seconds", type=float, default=0.5)
    p.add_argument("--lead-seconds", "--声音先入秒", dest="lead_seconds", type=float, default=0.5)
    add_lang_arg(p)
    a = p.parse_args(); require_ffmpeg()
    formats = [x.strip().lower().lstrip(".") for x in a.formats.split(",") if x.strip()]
    if not formats or any(x not in ("fcpxml", "edl") for x in formats): sys.exit(t("export.bad_formats", formats=a.formats))
    plan = read_json(a.plan, "export.what_plan"); shots = validate_shots(plan.get("shots") or [], a.plan)
    bad = [m.get("shot_no") for m in shots if not m.get("footage") or not isinstance(m.get("in_point"), (int, float))]
    if not shots or bad: sys.exit(t("export.missing_footage", nos=join(bad[:8]) or "-"))
    missing = resolve_footage_paths(shots, a.plan)
    if missing: sys.exit(t("export.footage_not_found", path=missing[0]))
    for m in shots: m["footage"] = str(pathlib.Path(m["footage"]).resolve())
    media = probe_footage(shots)
    outside, short = footage_range_problems(shots, media)
    if outside: sys.exit(t("export.in_point_outside", nos=join(outside)))
    first = media[shots[0]["footage"]]
    rate = parse_rate(a.fps) if a.fps else first["rate"]; clock = Clock(rate)
    seq_size = (first["width"] or 1920, first["height"] or 1080)
    joins = edit_joins(shots, a.transition_seconds, a.lead_seconds, a.hard_cuts_only)
    warnings = []; items = layout(shots, joins, clock, media, warnings)
    start_tc = clock.frames(tc_to_seconds(a.start_tc, rate)) if a.start_tc else 0
    name = a.name or pathlib.Path(a.plan).stem
    base = pathlib.Path(a.out); base = base.with_suffix("") if base.suffix else base      # --out cut.mp4 or cut.edl -> cut.fcpxml and cut.edl
    base.parent.mkdir(parents=True, exist_ok=True); written = []
    if "fcpxml" in formats:
        f = base.with_name(base.name + ".fcpxml"); f.write_text(fcpxml(items, clock, media, name, start_tc, seq_size), encoding="utf-8"); written.append(str(f))
    if "edl" in formats:
        text, events = edl(items, clock, name, start_tc)
        f = base.with_name(base.name + ".edl"); f.write_text(text + "\n", encoding="utf-8"); written.append(str(f))
        if events > 999: warnings.append(t("export.edl_over_999", n=events))
    kinds = [x["join"] for x in items[1:]]
    print(t("export.done", files=join(written), count=len(items), seconds=round(items[-1]["rout"] * rate[1] / rate[0], 3), fps=round(rate[0] / rate[1], 3),
            dissolves=kinds.count("dissolve"), blacks=kinds.count("black"), leads=kinds.count("sound-leads"), markers=len(beat_starts(items))))
    rates = sorted({v["fps"] for v in media.values()})
    if len(rates) > 1 or rates[0] != round(rate[0] / rate[1], 3):
        print(t("export.mixed_rates", rates=join(rates), fps=round(rate[0] / rate[1], 3)))
        if "edl" in formats: print(t("export.mixed_rates_edl"))
    if "edl" in formats and any(";" in str(v.get("timecode") or "") for v in media.values()): print(t("export.drop_frame_edl"))
    if short: print(t("export.short_footage", nos=join(short)))
    for x in warnings: print(x)
    if len({tuple(m) for m in [(v["width"], v["height"]) for v in media.values()]}) > 1: print(t("export.mixed_sizes"))
    if any(m.get("cut_in") == "no-cut" for m in shots[1:]): print(t("export.no_cut_note"))
    print(t("export.how_to_open"))
if __name__ == "__main__": main()
