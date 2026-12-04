#!/usr/bin/env python3
"""Rough cut: cut the footage named in a production plan (each shot's footage, in point and out point) and join the pieces into one video (needs ffmpeg).
Usage: roughcut.py plan.json --out roughcut.mp4 [--width 1280 --height 720]
It is for checking rhythm and structure, not a finished film: no colour grading. Afterwards you can check it with: verify.py roughcut.mp4 plan.json

Joins follow each shot's cut_in: hard-cut, match-cut, jump-cut, whip-cut and no-cut are cuts; dissolve is a cross-dissolve centred on the edit
(--transition-seconds, default 0.5); black dips to black (fades out over that time before the edit, in after it); sound-leads is a J-cut, the
next shot's sound starting --lead-seconds (default 0.5) before its picture. Transitions overlap, so the length stays the plan's.
--hard-cuts-only cuts everything, as earlier versions did.

Sound (optional):
  --music song.mp3      a music bed under the cut: follows the plan's sound cues (in / bed / lift / stop / out) where it has them, otherwise
                        plays from the start; fades in and out; ducked by up to --duck-db (default 12) under what --duck-under names:
  --duck-under voice    (default with --voice) a sidechain compressor keyed by the voiceover: attack 20 ms, release 400 ms
  --duck-under clip     (default without) only where the clip sound stands clearly above its own background, e.g. dialogue; steady
                        ambience (wind, traffic, a soundtrack) does not hold the music down. Smooth ramps, no steps
  --duck-under both | none
  --voice narration.wav a voiceover laid from 0 s; clip sound is lowered by --duck-db while it speaks
  --subs narration.srt  the voiceover's timing; with --snap-to-subs each cut moves to the nearest sentence boundary within 0.6 s
  --snap-to-beats       with --music: estimates the tempo and the beats, prints the BPM and a confidence, and moves each cut to the nearest
                        beat (within half a beat, at most 0.4 s). Without a steady pulse (ambient, rubato) it says so and moves nothing
With --music or --voice the mix is normalised to --lufs (default -16 LUFS integrated, true peak -1.5 dBTP) with two-pass ffmpeg loudnorm."""
import argparse, pathlib, subprocess, sys, tempfile
from common import ArgumentParser      # usage errors exit 1: exit 2 means "waiting for an answer"
from common import (require_ffmpeg, read_json, duration, join, t, add_lang_arg, edit_joins, read_srt_cues, sentence_boundaries, snap_cuts, track_beats,
                    BEAT_MIN_CONFIDENCE, BEAT_MIN_HALF, momentary_loudness, find_silences, measure_loudness, gain_expr, merge_ranges, subtract_ranges, dump_json, labels, find_cuts,
                    validate_shots, resolve_footage_paths, probe_footage, footage_range_problems, parse_rate)
SUBS_TOLERANCE, BEATS_TOLERANCE = 0.6, 0.4      # beats: half a beat, at most 0.4 s, so every cut can reach a beat
# Ducking the music under the voiceover: ffmpeg sidechaincompress keyed by the voice (normalised to -16 LUFS). Threshold 0.01 with the key
# raised 4x (12 dB) puts the knee about 52 dB under full scale, far under speech and over a clean recording's room tone; ratio 20 then
# reduces fully while words are spoken and `mix` caps the reduction at --duck-db. Attack 20 ms, release 400 ms (the music comes back
# between sentences, not between words); the key runs 50 ms early so the music makes room before the first syllable.
DUCK_THRESHOLD, DUCK_KEY_GAIN, DUCK_ATTACK_MS, DUCK_RELEASE_MS, DUCK_LOOKAHEAD = 0.01, 4, 20, 400, 0.05
MUSIC_LUFS, VOICE_LUFS = -20.0, -16.0      # levels the music bed and the voiceover are brought to before mixing (the bed sits 4 LU under the voice before ducking)
def cut_hard(shots, W, H, fps, media, out):
    """Hard cuts only: exactly what earlier versions did."""
    cmd, filters = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"], []
    for i, m in enumerate(shots):
        length = m["end"] - m["start"]; cmd += ["-ss", f"{m['in_point']:.2f}", "-t", str(length), "-i", m["footage"]]
        filters.append(f"[{i}:v]scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},format=yuv420p,tpad=stop_mode=clone:stop_duration={length},trim=duration={length},setpts=PTS-STARTPTS[v{i}]")      # footage too short: freeze the last frame so picture and sound stay in step
        filters.append(f"[{i}:a]aresample=44100,apad,atrim=0:{length}[a{i}]" if media[m["footage"]]["has_audio"] else f"anullsrc=r=44100:cl=stereo,atrim=0:{length}[a{i}]")
    filters.append("".join(f"[v{i}][a{i}]" for i in range(len(shots))) + f"concat=n={len(shots)}:v=1:a=1[v][a]")
    return subprocess.run(cmd + ["-filter_complex", ";".join(filters), "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-c:a", "aac", str(out)], capture_output=True, text=True, encoding="utf-8", errors="replace")

def cut_with_joins(shots, joins, W, H, fps, media, out):
    """Cuts, cross-dissolves, dips to black and J-cuts. Each piece is taken with handles (extra footage past the edit) where a transition needs them;
    footage that runs out is held on its first or last frame, missing sound is silence. Picture and sound are joined one edit at a time."""
    n = len(shots); cmd, f = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"], []
    vlen, alen = [], []
    for i, m in enumerate(shots):
        length = m["end"] - m["start"]; jin = joins[i]; jout = joins[i + 1] if i + 1 < n else {"kind": "cut", "seconds": 0}
        vh = jin["seconds"] / 2 if jin["kind"] == "dissolve" else 0.0; vt = jout["seconds"] / 2 if jout["kind"] == "dissolve" else 0.0
        ah = vh if jin["kind"] == "dissolve" else jin["seconds"] if jin["kind"] == "sound-leads" else 0.0
        at = vt if jout["kind"] == "dissolve" else -jout["seconds"] if jout["kind"] == "sound-leads" else 0.0
        head = max(vh, ah); s0 = max(0.0, m["in_point"] - head); span = m["in_point"] + length + max(vt, at, 0) - s0 + 0.1
        cmd += ["-ss", f"{s0:.3f}", "-t", f"{span:.3f}", "-i", m["footage"]]
        v_total, a_total = length + vh + vt, length + ah + at; vlen.append(v_total); alen.append(a_total)
        rel_v, rel_a = m["in_point"] - vh - s0, m["in_point"] - ah - s0      # negative: the footage starts too late, hold or pad the head
        fades = ""
        if jin["kind"] == "black": fades += f",fade=t=in:st=0:d={jin['seconds']}"
        if jout["kind"] == "black": fades += f",fade=t=out:st={v_total - jout['seconds']:.3f}:d={jout['seconds']}"
        f.append(f"[{i}:v]trim=start={max(rel_v, 0):.3f},setpts=PTS-STARTPTS,scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={fps},format=yuv420p,"
                 f"tpad=start_mode=clone:start_duration={max(-rel_v, 0):.3f}:stop_mode=clone:stop_duration={v_total:.3f},trim=duration={v_total:.3f},setpts=PTS-STARTPTS{fades},settb=AVTB[v{i}]")      # one time base everywhere: xfade refuses inputs whose time bases differ (concat changes it)
        afades = ""
        if jin["kind"] == "black": afades += f",afade=t=in:st=0:d={jin['seconds']}"
        if jout["kind"] == "black": afades += f",afade=t=out:st={a_total - jout['seconds']:.3f}:d={jout['seconds']}"
        if media[m["footage"]]["has_audio"]:
            pad = f",adelay=delays={int(round(-rel_a * 1000))}:all=1" if rel_a < 0 else ""
            f.append(f"[{i}:a]atrim=start={max(rel_a, 0):.3f},asetpts=PTS-STARTPTS,aresample=44100,aformat=sample_rates=44100:channel_layouts=stereo{pad},apad,atrim=0:{a_total:.3f}{afades}[a{i}]")
        else: f.append(f"anullsrc=r=44100:cl=stereo,atrim=0:{a_total:.3f}[a{i}]")
    v, a, vt_len = "v0", "a0", vlen[0]
    for i in range(1, n):
        j = joins[i]
        if j["kind"] == "dissolve":
            f.append(f"[{v}][v{i}]xfade=transition=fade:duration={j['seconds']}:offset={vt_len - j['seconds']:.3f},settb=AVTB[vx{i}]")
            f.append(f"[{a}][a{i}]acrossfade=d={j['seconds']}[ax{i}]"); vt_len += vlen[i] - j["seconds"]
        else:
            f.append(f"[{v}][v{i}]concat=n=2:v=1:a=0,settb=AVTB[vx{i}]"); f.append(f"[{a}][a{i}]concat=n=2:v=0:a=1[ax{i}]"); vt_len += vlen[i]
        v, a = f"vx{i}", f"ax{i}"
    return subprocess.run(cmd + ["-filter_complex", ";".join(f), "-map", f"[{v}]", "-map", f"[{a}]", "-t", f"{shots[-1]['end']:.3f}", "-c:v", "libx264", "-c:a", "aac", str(out)], capture_output=True, text=True, encoding="utf-8", errors="replace")

def music_gate(sound, total):
    """The music's on/off over the film from the plan's sound cues: ([(seconds, gain)], second the music enters, cue codes used).
    in / bed: on (fading in over 1 s if it was off); lift: 3 dB up; stop: off at once; out: fades out over 2 s; none: off.
    A plan with no cue that brings music in: on from 0 with a 1 s fade-in. Whatever is still on fades out over the last 2 s."""
    cues = sorted((c for c in sound or [] if isinstance(c.get("seconds"), (int, float)) and c.get("music") in ("none", "in", "bed", "lift", "stop", "out")), key=lambda c: c["seconds"])
    if not any(c["music"] in ("in", "bed", "lift") for c in cues): cues = [{"seconds": 0, "music": "in"}]; used = []
    else: used = [c["music"] for c in cues]
    pts, level, start = [(0.0, 0.0)], 0.0, None
    def add(x, g):
        x = min(max(x, pts[-1][0]), total); pts.append((x, g))
    for c in cues:
        s = min(max(float(c["seconds"]), 0.0), total); code = c["music"]
        if code in ("in", "bed", "lift"):
            target = 1.41 if code == "lift" else 1.0
            if start is None: start = s
            add(s, level); add(s + (1.0 if level == 0 else 0.5), target); level = target
        elif level > 0:
            add(s, level); add(s + (2.0 if code == "out" else 0.05), 0.0); level = 0.0
    if level > 0: add(total - 2.0, level); add(total, 0.0)
    return pts, start or 0.0, used

def gain_at(pts, x):
    for (t0, g0), (t1, g1) in zip(pts, pts[1:]):
        if t0 <= x < t1: return g0 + (g1 - g0) * (x - t0) / (t1 - t0) if t1 > t0 else g1
    return pts[-1][1] if pts and x >= pts[-1][0] else 0.0

def duck_points(active, duck_db, ramp=0.3):
    """Gain points that lower a track by duck_db inside the `active` ranges (with short ramps), 1 elsewhere."""
    low = 10 ** (-duck_db / 20); pts = [(0.0, 1.0)]
    for s, e in active:
        pts += [(max(s - ramp, pts[-1][0]), 1.0), (max(s, pts[-1][0]), low), (e, low), (e + ramp, 1.0)]
    return pts

def clip_foreground(picture, shots, rise=8.0, floor=-45.0, spread=6.0, min_len=0.3, gap=0.5):
    """Stretches where the clip sound stands clearly above its own background (dialogue, a shout, a door), not merely where it is not silent.
    Per shot, from EBU R128 momentary loudness every 0.1 s: the background is the shot's 20th percentile; a stretch counts where the
    loudness is at least `rise` LU above it and above `floor` LUFS. A shot whose sound hardly varies (80th minus 20th percentile under
    `spread` LU: wind, traffic, a steady score, a tone) has no foreground, so steady ambience never holds the music down.
    Limit: a shot that talks (or plays loud music) from its first frame to its last, with no pause, has no quieter background to stand
    out from, so it is not ducked. Returns [(start, end)] in seconds of the cut."""
    m = [(x - 0.2, v) for x, v in momentary_loudness(picture) if x >= 0.4]      # each value covers the 0.4 s before it: date it by its centre
    hits = []
    for s in shots:
        vals = [(x, v) for x, v in m if s["start"] <= x < s["end"]]
        if len(vals) < 5: continue
        lv = sorted(v for _, v in vals); bg, p80 = lv[len(lv) // 5], lv[len(lv) * 4 // 5]
        if p80 - bg < spread: continue
        hits += [(x - 0.05, x + 0.05) for x, v in vals if v >= max(bg + rise, floor)]      # the 0.4 s window already widens each stretch
    return [(round(a, 2), round(b, 2)) for a, b in merge_ranges(hits, gap) if b - a >= min_len]

def smooth_duck_points(active, duck_db, down=0.15, up=0.6, steps=6):
    """Gain points that lower a track by duck_db inside the `active` ranges: the fall starts `down` s before each range (the sound is known in
    advance, so the music makes room before the first word) and the rise takes `up` s after it, both straight in dB, not in gain, so there is no step."""
    def ramp(t0, t1, db0, db1):
        return [(t0 + (t1 - t0) * k / steps, 10 ** (-(db0 + (db1 - db0) * k / steps) / 20)) for k in range(steps + 1)]
    pts = [(0.0, 1.0)]
    for s, e in merge_ranges(active, down + up):
        s0 = max(s - down, pts[-1][0])
        pts += ramp(s0, max(s, s0 + 0.01), 0.0, duck_db) + ramp(e, e + up, duck_db, 0.0)
    return pts

def loud_gain(path, target):
    """dB to bring a file's integrated loudness to target (0 if it cannot be measured, or it is silent)."""
    m = measure_loudness(path)
    try: i = float(m["input_i"])
    except (TypeError, KeyError, ValueError): return 0.0
    return 0.0 if i < -70 else round(target - i, 2)

def mix_sound(picture, total, plan, a, tmp, notes):
    """Lay the music and the voiceover under the cut, normalise the loudness, write a.out. Returns lines to print."""
    lines, fmt = [], "aformat=sample_rates=48000:channel_layouts=stereo"
    under = a.duck_under or ("voice" if a.voice else "clip")
    if under in ("voice", "both") and not a.voice: notes.append(t("roughcut.duck_voice_no_voice")); under = "clip" if under == "both" else "none"
    inputs, f, mix = ["-i", str(picture)], [], []
    voice_active = []
    if a.voice:
        vlen = duration(a.voice); quiet = find_silences(a.voice, db=-40, min_len=0.3) or []
        voice_active = merge_ranges(subtract_ranges([(0.0, min(vlen, total))], quiet), 0.5)
        if vlen > total + 0.1: notes.append(t("roughcut.voice_long", length=round(vlen, 2), total=total))
        inputs += ["-i", a.voice]; k = len(inputs) // 2 - 1
        key = "[vk]" if a.music and under in ("voice", "both") else ""
        f.append(f"[{k}:a]{fmt},volume={loud_gain(a.voice, VOICE_LUFS)}dB,atrim=0:{total},apad,atrim=0:{total}" + (f",asplit=2[vo][vk0];[vk0]atrim=start={DUCK_LOOKAHEAD},asetpts=PTS-STARTPTS,apad,atrim=0:{total}{key}" if key else "[vo]"))
        mix.append("[vo]")
        lines.append(t("roughcut.voice_line", voice=a.voice, duck=a.duck_db))
    clip = f"[0:a]{fmt}"
    if voice_active: clip += f",volume='{gain_expr(duck_points(voice_active, a.duck_db))}':eval=frame"
    f.append(clip + "[cl]"); mix.insert(0, "[cl]")
    if a.music:
        gate, start, used = music_gate(plan.get("sound"), total); mlen = duration(a.music)
        if start + mlen < total - 0.1: notes.append(t("roughcut.music_short", length=round(mlen, 2)))
        fg = clip_foreground(picture, plan.get("shots") or []) if under in ("clip", "both") else []
        inputs += ["-i", a.music]; k = len(inputs) // 2 - 1
        chain = (f"[{k}:a]{fmt},volume={loud_gain(a.music, MUSIC_LUFS)}dB,atrim=0:{max(total - start, 0.1):.3f},adelay=delays={int(start * 1000)}:all=1,apad,atrim=0:{total},"
                 f"asetnsamples=n=480,volume='{gain_expr(gate)}':eval=frame")      # 10 ms frames: volume is evaluated once a frame, so ramps move in 10 ms steps
        if fg: chain += f",volume='{gain_expr(smooth_duck_points(fg, a.duck_db))}':eval=frame"
        if under in ("voice", "both"):      # sidechain compressor keyed by the voice; `mix` caps the reduction at --duck-db however loud the voice gets
            wet = 1 - 10 ** (-a.duck_db / 20)
            chain += (f"[mu0];[mu0][vk]sidechaincompress=threshold={DUCK_THRESHOLD}:ratio=20:attack={DUCK_ATTACK_MS}:release={DUCK_RELEASE_MS}"
                      f":knee=6:detection=rms:level_sc={DUCK_KEY_GAIN}:mix={wet:.4f}")
        f.append(chain + "[mu]"); mix.append("[mu]")
        fg_secs = round(sum(e - s for s, e in fg), 1)
        how = {"voice": t("roughcut.duck_voice", attack=DUCK_ATTACK_MS, release=DUCK_RELEASE_MS),
               "clip": t("roughcut.duck_clip", n=len(fg), seconds=fg_secs) if fg else t("roughcut.duck_clip_none"),
               "both": t("roughcut.duck_voice", attack=DUCK_ATTACK_MS, release=DUCK_RELEASE_MS) + "; " + (t("roughcut.duck_clip", n=len(fg), seconds=fg_secs) if fg else t("roughcut.duck_clip_none")),
               "none": t("roughcut.duck_none")}[under]
        lines.append(t("roughcut.music_line_duck", music=a.music, start=round(start, 2), cues=t("roughcut.music_cues", cues=join(labels("music", used))) if used else t("roughcut.music_no_cues"),
                       duck=a.duck_db, how=how) if under != "none" else t("roughcut.music_line_noduck", music=a.music, start=round(start, 2),
                       cues=t("roughcut.music_cues", cues=join(labels("music", used))) if used else t("roughcut.music_no_cues")))
    f.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0:duration=first[mix]")
    wav = pathlib.Path(tmp) / "mix.wav"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"] + inputs + ["-filter_complex", ";".join(f), "-map", "[mix]", "-c:a", "pcm_s16le", str(wav)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0 or not wav.exists(): sys.exit(t("roughcut.mix_failed", err=r.stderr[-400:]))
    m = measure_loudness(wav) or {}
    norm = f"loudnorm=I={a.lufs}:TP={a.true_peak}:LRA=11"
    if all(k in m for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")) and float(m["input_i"]) > -70:
        norm += f":measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
    out = pathlib.Path(a.out)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(picture), "-i", str(wav), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", norm,
                        "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-t", str(total), str(out)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0 or not out.exists(): sys.exit(t("roughcut.mix_failed", err=r.stderr[-400:]))
    after = measure_loudness(out) or {}
    lines.append(t("roughcut.loudness_line", before=m.get("input_i", "?"), target=a.lufs, tp=a.true_peak, after=after.get("input_i", "?"), after_tp=after.get("input_tp", "?")))
    return lines

def footage_warnings(shots):
    """Edits that will not read as cuts: two shots using overlapping seconds of the same clip, and a cut between neighbours that stays inside one take."""
    out, takes, reused = [], {}, {}
    span = lambda m: (m["in_point"], m["in_point"] + m["end"] - m["start"])
    for i, m in enumerate(shots):
        for k in shots[:i]:
            if k["footage"] == m["footage"]:
                a, b = max(span(k)[0], span(m)[0]), min(span(k)[1], span(m)[1])
                if b - a > 0.2: reused.setdefault(m["footage"], []).append((m.get("shot_no"), k.get("shot_no"), a, b))
    for f, pairs in reused.items():      # one line per clip, however many shots reuse it
        if len(pairs) == 1:
            no, other, a, b = pairs[0]; out.append(t("roughcut.reused_footage", no=no, other=other, a=a, b=b, name=pathlib.Path(f).name))
        else: out.append(t("roughcut.reused_footage_many", nos=join(sorted({x for no, other, _, _ in pairs for x in (other, no)}, key=str)), name=pathlib.Path(f).name))
    for k, m in zip(shots, shots[1:]):
        if k["footage"] != m["footage"]: continue
        if k["footage"] not in takes: takes[k["footage"]] = find_cuts(k["footage"])
        lo, hi = min(span(k)[0], span(m)[0]), max(span(k)[1], span(m)[1])
        if not any(lo < c < hi for c in takes[k["footage"]]): out.append(t("roughcut.same_take", a=k.get("shot_no"), b=m.get("shot_no"), name=pathlib.Path(m["footage"]).name))
    return out

def main():
    p = ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("plan"); p.add_argument("--out", "--出", dest="out", required=True); p.add_argument("--width", "--宽", dest="width", type=int); p.add_argument("--height", "--高", dest="height", type=int)
    p.add_argument("--hard-cuts-only", "--只硬切", dest="hard_cuts_only", action="store_true")
    p.add_argument("--transition-seconds", "--转场秒", dest="transition_seconds", type=float, default=0.5)
    p.add_argument("--lead-seconds", "--声音先入秒", dest="lead_seconds", type=float, default=0.5)
    p.add_argument("--music", "--音乐", dest="music"); p.add_argument("--voice", "--旁白", dest="voice"); p.add_argument("--subs", "--字幕", dest="subs")
    p.add_argument("--snap-to-subs", "--对齐句子", dest="snap_to_subs", action="store_true"); p.add_argument("--snap-to-beats", "--对齐节拍", dest="snap_to_beats", action="store_true")
    p.add_argument("--duck-db", "--压低", dest="duck_db", type=float, default=12.0)
    p.add_argument("--duck-under", "--压低于", dest="duck_under", choices=["voice", "clip", "both", "none"])
    p.add_argument("--fps", "--帧率", dest="fps", help="frame rate of the rough cut (default: the first clip's; 30 if it cannot be read)")
    p.add_argument("--lufs", "--响度", dest="lufs", type=float, default=-16.0); p.add_argument("--true-peak", "--峰值", dest="true_peak", type=float, default=-1.5)
    add_lang_arg(p)
    a = p.parse_args(); require_ffmpeg()
    plan = read_json(a.plan, "roughcut.what_plan")
    shots = validate_shots(plan.get("shots") or [], a.plan)
    bad = [m.get("shot_no") for m in shots if not m.get("footage") or not isinstance(m.get("in_point"), (int, float))]
    if not shots or bad: sys.exit(t("roughcut.missing_footage", which=t("roughcut.missing_which", nos=join(bad[:8])) if bad else ""))
    not_found = resolve_footage_paths(shots, a.plan)      # relative paths written by hand are looked up from the plan's folder
    if not_found: sys.exit(t("roughcut.footage_not_found", path=not_found[0]))
    for what, path in (("roughcut.what_music", a.music), ("roughcut.what_voice", a.voice), ("roughcut.what_subs", a.subs)):
        if path and not pathlib.Path(path).is_file(): sys.exit(t("roughcut.file_not_found", what=t(what), path=path))
    if a.snap_to_subs and not a.subs: sys.exit(t("roughcut.snap_subs_needs_subs"))
    if a.snap_to_beats and not a.music: sys.exit(t("roughcut.snap_beats_needs_music"))
    total = shots[-1]["end"]; out = pathlib.Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    moved_lines, any_moved = [], False
    if a.snap_to_subs:
        cues = read_srt_cues(a.subs)
        if not cues: sys.exit(t("roughcut.subs_empty", path=a.subs))
        moved = snap_cuts(shots, sentence_boundaries(cues), SUBS_TOLERANCE); any_moved |= bool(moved)
        moved_lines += [t("roughcut.moved_head_subs", tol=SUBS_TOLERANCE)] + [t("roughcut.moved_line", no=n, old=o, new=x, diff=x - o) for n, o, x in moved] + ([] if moved else [t("roughcut.moved_none", tol=SUBS_TOLERANCE)])
    if a.snap_to_beats:
        gate, start, _ = music_gate(plan.get("sound"), total)
        bt = track_beats(a.music)
        if not bt["steady"]:
            moved_lines += [t("roughcut.beats_unsteady", bpm=bt["bpm"], conf=bt["confidence"], half=bt["half_confidence"], need=BEAT_MIN_CONFIDENCE, need_half=BEAT_MIN_HALF)]
        else:
            beats = [round(start + x, 3) for x in bt["beats"]]; beats = [x for x in beats if x < total and gain_at(gate, x) > 0.05]
            tol = round(min(0.5 * 60 / bt["bpm"], BEATS_TOLERANCE), 2)
            moved = snap_cuts(shots, beats, tol); any_moved |= bool(moved)
            moved_lines += [t("roughcut.tempo_line", bpm=bt["bpm"], conf=bt["confidence"], half=bt["half_confidence"]), t("roughcut.moved_head_grid", tol=tol, n=len(beats))]
            moved_lines += [t("roughcut.moved_line", no=n, old=o, new=x, diff=x - o) for n, o, x in moved]
            moved_lines += ([] if moved else [t("roughcut.moved_none", tol=tol)]) + [t("roughcut.beat_limits")]
    media = probe_footage(shots)      # one ffprobe per clip
    outside, too_short = footage_range_problems(shots, media)
    if outside: sys.exit(t("roughcut.in_point_outside", nos=join(outside)))
    first = media[shots[0]["footage"]]; W, H = a.width or first["width"] or 1280, a.height or first["height"] or 720; W -= W % 2; H -= H % 2
    rate = parse_rate(a.fps) if a.fps else first["rate"] if first["has_video"] else (30, 1); fps = f"{rate[0]}/{rate[1]}"
    joins = edit_joins(shots, a.transition_seconds, a.lead_seconds, a.hard_cuts_only)
    plain = all(j["kind"] == "cut" for j in joins)
    mixing = bool(a.music or a.voice); notes = []
    with tempfile.TemporaryDirectory() as tmp:
        picture = pathlib.Path(tmp) / "picture.mp4" if mixing else out
        r = cut_hard(shots, W, H, fps, media, picture) if plain else cut_with_joins(shots, joins, W, H, fps, media, picture)
        if r.returncode != 0 or not picture.exists(): sys.exit(t("roughcut.cut_failed", err=r.stderr[-400:]))
        sound_lines = mix_sound(picture, total, plan, a, tmp, notes) if mixing else []
    if plain and not a.hard_cuts_only and not mixing and not moved_lines: print(t("roughcut.done", out=out, count=len(shots), seconds=total, plan=a.plan))
    else:
        kinds = [j["kind"] for j in joins[1:]]; parts = []
        for k, msg in (("dissolve", "roughcut.n_dissolve"), ("black", "roughcut.n_black"), ("sound-leads", "roughcut.n_lead")):
            if kinds.count(k): parts.append(t(msg, n=kinds.count(k), seconds=a.lead_seconds if k == "sound-leads" else a.transition_seconds))
        parts.append(t("roughcut.rest_cuts") if parts else t("roughcut.all_cuts"))
        print(t("roughcut.done_edit", out=out, count=len(shots), seconds=total, joins=join(parts), plan=out.with_name(out.stem + "_plan.json") if any_moved else a.plan))
    no_cut = [m.get("shot_no") for i, m in enumerate(shots) if i and m.get("cut_in") == "no-cut"]
    if no_cut: print(t("roughcut.no_cut_note", nos=join(no_cut)))
    for x in moved_lines: print(x)
    if any_moved:
        snapped = out.with_name(out.stem + "_plan.json"); plan["shots"] = shots; snapped.write_text(dump_json(plan, indent=1), encoding="utf-8")
        print(t("roughcut.snapped_plan", path=snapped))
    for x in sound_lines: print(x)
    for x in notes: print(x)
    if too_short: print(t("roughcut.short_footage", nos=join(too_short)))
    for x in footage_warnings(shots): print(x)
if __name__ == "__main__": main()
