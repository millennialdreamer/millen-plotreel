#!/usr/bin/env python3
"""Footage health check: scan a folder of clips with ffmpeg and say, clip by clip, what is there and which stretches are usable.
Usage: footage.py CLIPS_DIR --out DIR        writes footage.json and a readable report (footage_report.txt) into DIR, and prints the report
For each clip: length, frame size, frame rate, whether it has sound; black stretches (blackdetect), frozen stretches (freezedetect: frames
that do not change at all), very dark or very bright stretches (average brightness, signalstats YAVG), silences, and scene cuts inside the clip.
The usable ranges are the clip minus the black, dark and bright stretches, split at its scene cuts, keeping pieces of at least
--min-usable seconds (default 1). Frozen stretches are listed but stay usable unless --exclude-frozen is given: a locked-off shot with
nothing moving (common in animation, slides and screen recordings) is exactly as frozen as a stuck recording. Silence is listed only.
Not measured: camera shake and focus/blur. ffmpeg has no shake measure without extra libraries, and its blur score depends on what is in
the frame (a clear sky reads as blurry), so neither is reported rather than guessed.
fit.py --footage can take these ranges as the in and out points it may choose from (footage.json, "usable_ranges")."""
import argparse, pathlib, re, subprocess, sys
from common import ArgumentParser      # usage errors exit 1: exit 2 means "waiting for an answer"
from common import require_ffmpeg, add_lang_arg, t, join, dump_json, probe_media, find_cuts, find_silences, merge_ranges, subtract_ranges
VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi", ".mts", ".m2ts"}

def runs(samples, bad, min_len):
    """[(seconds, value)] -> [(start, end)] stretches where bad(value) holds for at least min_len seconds."""
    out, start = [], None
    for ts, v in samples:
        if bad(v):
            if start is None: start = ts
        elif start is not None:
            if ts - start >= min_len: out.append((round(start, 2), round(ts, 2)))
            start = None
    if start is not None and samples and samples[-1][0] - start + 0.04 >= min_len: out.append((round(start, 2), round(samples[-1][0] + 0.04, 2)))
    return out

def scan_picture(path, a):
    """One ffmpeg pass: black and frozen stretches from the detectors' logs, brightness per frame from signalstats."""
    vf = (f"scale=320:-2,format=yuv420p,blackdetect=d={a.black_seconds}:pix_th=0.10,freezedetect=n=-60dB:d={a.freeze_seconds},"
          "signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-")
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vf", vf, "-an", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    black = [(round(float(s), 2), round(float(e), 2)) for s, e in re.findall(r"black_start:(-?[\d.]+)\s+black_end:(-?[\d.]+)", r.stderr)]
    frozen, start = [], None
    for key, val in re.findall(r"lavfi\.freezedetect\.freeze_(start|end): (-?[\d.]+)", r.stderr):
        if key == "start": start = float(val)
        elif start is not None: frozen.append((round(start, 2), round(float(val), 2))); start = None
    samples, stamp = [], None
    for line in r.stdout.splitlines():
        m = re.search(r"pts_time:(-?[\d.]+)", line)
        if m: stamp = float(m[1]); continue
        m = re.search(r"YAVG=([\d.]+)", line)
        if m and stamp is not None: samples.append((stamp, float(m[1]))); stamp = None
    return black, frozen, samples, r.returncode == 0

def fmt_ranges(ranges):
    return join(f"{s:.1f}-{e:.1f}" for s, e in ranges) if ranges else t("footage.none")

def main():
    p = ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder"); p.add_argument("--out", "--出", dest="out", required=True)
    p.add_argument("--min-usable", "--最短可用秒", dest="min_usable", type=float, default=1.0)
    p.add_argument("--black-seconds", dest="black_seconds", type=float, default=0.5); p.add_argument("--freeze-seconds", dest="freeze_seconds", type=float, default=1.0)
    p.add_argument("--dark", dest="dark", type=float, default=30.0, help="average brightness (0-255) below which a stretch counts as very dark (default 30)")
    p.add_argument("--bright", dest="bright", type=float, default=230.0, help="average brightness (0-255) above which a stretch counts as very bright (default 230)")
    p.add_argument("--threshold", "--阈值", dest="threshold", type=float, default=0.08)
    p.add_argument("--exclude-frozen", "--剔除定格", dest="exclude_frozen", action="store_true", help=t("footage.help_exclude_frozen"))
    add_lang_arg(p)
    a = p.parse_args(); require_ffmpeg()
    folder = pathlib.Path(a.folder)
    videos = sorted(x for x in (folder.iterdir() if folder.is_dir() else [folder]) if x.is_file() and x.suffix.lower() in VIDEO_EXTS)
    if not videos: sys.exit(t("footage.none_found", path=a.folder, exts=join(sorted(VIDEO_EXTS))))
    clips, lines = [], [t("footage.header", n=len(videos), path=a.folder)]
    for no, v in enumerate(videos, 1):
        info = probe_media(v)
        if not info["has_video"] or info["seconds"] <= 0:
            lines.append(t("footage.unreadable", name=v.name)); continue
        length = round(info["seconds"], 2)
        black, frozen, yavg, ok = scan_picture(v, a)
        dark = runs(yavg, lambda y: y < a.dark, 1.0); bright = runs(yavg, lambda y: y > a.bright, 1.0)
        dark = subtract_ranges(dark, black); frozen = [x for x in subtract_ranges(frozen, black) if x[1] - x[0] >= a.freeze_seconds]      # black is reported once, as black
        silences = find_silences(v) if info["has_audio"] else None
        cuts = find_cuts(v, a.threshold)
        bad = merge_ranges(black + (frozen if a.exclude_frozen else []) + dark + bright)
        pieces = subtract_ranges([(0.0, length)], bad); usable = []
        for s, e in pieces:
            edges = [s] + [c for c in cuts if s < c < e] + [e]
            usable += [(round(x, 2), round(y, 2)) for x, y in zip(edges, edges[1:]) if y - x >= a.min_usable]
        clip = {"no": no, "file": str(v.resolve()), "name": v.name, "seconds": length, "width": info["width"], "height": info["height"], "fps": info["fps"],
                "has_audio": info["has_audio"], "black_stretches": [list(x) for x in black], "frozen_stretches": [list(x) for x in frozen],
                "dark_stretches": [list(x) for x in dark], "bright_stretches": [list(x) for x in bright], "silences": [list(x) for x in silences or []],
                "internal_cuts": cuts, "usable_ranges": [list(x) for x in usable], "usable_seconds": round(sum(y - x for x, y in usable), 2)}
        clips.append(clip)
        lines.append(t("footage.clip_line", no=no, name=v.name, seconds=length, width=info["width"], height=info["height"], fps=info["fps"],
                       sound=t("footage.sound_yes") if info["has_audio"] else t("footage.sound_no")))
        lines.append(t("footage.stretches_line", black=fmt_ranges(black), frozen=fmt_ranges(frozen), dark=fmt_ranges(dark), bright=fmt_ranges(bright)))
        lines.append(t("footage.sound_line", silences=fmt_ranges(silences) if silences is not None else t("footage.no_audio"), cuts=join(cuts) if cuts else t("footage.none")))
        lines.append(t("footage.usable_line", ranges=fmt_ranges(usable), seconds=clip["usable_seconds"]))
        if frozen and not a.exclude_frozen: lines.append(t("footage.frozen_kept"))
        if not ok: lines.append(t("footage.partial", name=v.name))
    if not clips: sys.exit("\n".join(lines))
    lines += ["", t("footage.not_measured")]
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    jf, rf = out / t("footage.file_json"), out / t("footage.file_report")
    jf.write_text(dump_json({"footage": clips, "not_measured": t("footage.not_measured")}, indent=1), encoding="utf-8")
    rf.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines)); print("\n" + t("footage.done", json=jf, report=rf))
if __name__ == "__main__": main()
