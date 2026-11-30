#!/usr/bin/env python3
"""Rough cut: cut the footage named in a production plan (each shot's footage, in point and out point) and join the pieces into one video (needs ffmpeg).
Usage: roughcut.py plan.json --out roughcut.mp4 [--width 1280 --height 720]
Hard cuts only: no transitions, no colour grading, no music. It is for checking rhythm and structure, not a finished film. Afterwards you can check it with: verify.py roughcut.mp4 plan.json"""
import argparse, json, pathlib, subprocess, sys
from common import require_ffmpeg, read_json, duration, join, t, add_lang_arg
def probe(path):
    """(width, height, has_audio) of a video file."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height", "-of", "json", str(path)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    streams = json.loads(r.stdout or "{}").get("streams", [])
    video_stream = next((s for s in streams if s.get("codec_type") == "video"), {})
    return video_stream.get("width"), video_stream.get("height"), any(s.get("codec_type") == "audio" for s in streams)
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("plan"); p.add_argument("--out", "--出", dest="out", required=True); p.add_argument("--width", "--宽", dest="width", type=int); p.add_argument("--height", "--高", dest="height", type=int)
    add_lang_arg(p)
    a = p.parse_args(); require_ffmpeg()
    plan = read_json(a.plan, "roughcut.what_plan")
    shots = plan.get("shots") or []
    bad = [m.get("shot_no") for m in shots if not m.get("footage") or not isinstance(m.get("in_point"), (int, float))]
    if not shots or bad: sys.exit(t("roughcut.missing_footage", which=t("roughcut.missing_which", nos=join(bad[:8])) if bad else ""))
    base = pathlib.Path(a.plan).resolve().parent      # relative paths written by hand are looked up from the plan's folder
    for m in shots:
        if not pathlib.Path(m["footage"]).is_absolute() and (base / m["footage"]).exists(): m["footage"] = str(base / m["footage"])
    not_found = [m["footage"] for m in shots if not pathlib.Path(m["footage"]).exists()]
    if not_found: sys.exit(t("roughcut.footage_not_found", path=not_found[0]))
    too_short = [m.get("shot_no") for m in shots if m["in_point"] + (m["end"] - m["start"]) > duration(m["footage"]) + 0.05]
    w0, h0, _ = probe(shots[0]["footage"]); W, H = a.width or w0 or 1280, a.height or h0 or 720; W -= W % 2; H -= H % 2
    cmd, filters = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"], []
    for i, m in enumerate(shots):
        length = m["end"] - m["start"]; cmd += ["-ss", f"{m['in_point']:.2f}", "-t", str(length), "-i", m["footage"]]
        filters.append(f"[{i}:v]scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p,tpad=stop_mode=clone:stop_duration={length},trim=duration={length},setpts=PTS-STARTPTS[v{i}]")      # footage too short: freeze the last frame so picture and sound stay in step
        filters.append(f"[{i}:a]aresample=44100,apad,atrim=0:{length}[a{i}]" if probe(m["footage"])[2] else f"anullsrc=r=44100:cl=stereo,atrim=0:{length}[a{i}]")
    filters.append("".join(f"[v{i}][a{i}]" for i in range(len(shots))) + f"concat=n={len(shots)}:v=1:a=1[v][a]")
    out = pathlib.Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(cmd + ["-filter_complex", ";".join(filters), "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-c:a", "aac", str(out)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0 or not out.exists(): sys.exit(t("roughcut.cut_failed", err=r.stderr[-400:]))
    print(t("roughcut.done", out=out, count=len(shots), seconds=shots[-1]["end"], plan=a.plan))
    if too_short: print(t("roughcut.short_footage", nos=join(too_short)))
if __name__ == "__main__": main()
