#!/usr/bin/env python3
"""Run after changing a program or the data: python3 selftest.py   Only "All passed" means nothing broke.
No network, no outside model (the blind read is driven by hand-written answers here).
Default language is English; a separate section proves Chinese still works end to end."""
import argparse, copy, json, os, pathlib, re, shutil, string, subprocess, sys, tempfile
argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()      # only -h; takes no other arguments
for _stream in (sys.stdout, sys.stderr):      # Windows consoles are not UTF-8 by default
    try: _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError): pass
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parent; failures = []
# Never read this machine's private config or call an outside model; never set PLOTREEL_LANG, so the default (English) is what is tested
CLEAN_ENV = {**{k: v for k, v in os.environ.items() if not k.startswith("PLOTREEL_")}, "PLOTREEL_NO_LOCAL": "1"}
for _k in [k for k in os.environ if k.startswith("PLOTREEL_")]: del os.environ[_k]      # the modules imported below read the environment too
os.environ["PLOTREEL_NO_LOCAL"] = "1"
sys.path.insert(0, str(HERE))
HAS_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))

def run(*args):
    return subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=HERE, env=CLEAN_ENV)
def check(name, ok, detail=""):
    print(("  pass  " if ok else "  FAIL  ") + name + ("" if ok else f": {detail}"))
    if not ok: failures.append(name)
def pick_ids(*args):
    """The skeleton ids pick.py lists, in order ("[1] C1 ..." in English, "【1】C1 ..." in Chinese)."""
    return [m[1] for m in (re.match(r"^(?:\[\d+\]|【\d+】)\s*(\S+)", l) for l in run("pick.py", *args).stdout.splitlines()) if m]
def write_json(path, obj): path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
def read_json(path): return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
def lib_entry(sid, lang="en"): return json.loads((ROOT / "data" / ("structures" if lang == "en" else "zh/structures") / f"{sid}.json").read_text(encoding="utf-8"))
def beat_names(sid, lang="en"): return [b["name"] for b in lib_entry(sid, lang)["beats"]]
def short(name): return re.split(r"[（(]", name)[0].strip()
def fail_lines(text): return [l for l in text.splitlines() if l.startswith("  FAIL  ")]
C1 = beat_names("C1"); C1_ZH = beat_names("C1", "zh"); QI, CHENG, ZHUAN, HE = C1
C1_NAME = lib_entry("C1")["name"]
NET = "butterfly net"
PICTURES = ["On the veranda a girl sits with her knees drawn up, sandals and a butterfly net at her feet, the sky darkening",
            'Rain hammers the stepping stones, grandma pulls in the sheets, the girl covers her ears and says "I realized it"',
            "A wet dragonfly lands on the pole of the butterfly net; the girl stops breathing and watches, her hand does not touch the net",
            "The rain eases, the dragonfly flies off, the girl steps barefoot into a puddle, the net left behind on the veranda"]
INTENT = dict(idea="A little girl waits for a thunderstorm to pass", opening_question="She has her butterfly net and the rain is coming: will she still get out?",
              ending_answer="The rain stops and she goes out, but without the net", departs_from_idea="no")

# ---------- pick ----------
for args, must, must_not in [
    (["--seconds", "90", "--type", "short-drama"], ["F2"], ["A2"]),
    (["--seconds", "90", "--type", "short-drama,drama"], ["F2"], ["A2"]),
    (["--seconds", "90", "--type", "drama,short-drama"], ["F2"], []),
    (["--seconds", "60", "--type", "no-dialogue", "--need-mood"], ["C2"], ["A2", "A3"]),
    (["--seconds", "15", "--type", "comedy"], ["G1"], ["A1"]),
    (["--seconds", "5400", "--type", "drama"], ["A2"], ["F1", "G1"]),
    (["--seconds", "45", "--type", "no-dialogue", "--limit", "realistic"], ["C1"], ["D9"]),
    (["--seconds", "30", "--type", "ad"], ["F6"], ["A3"])]:
    got = pick_ids(*args)
    check(f"pick {' '.join(args)} -> {' '.join(got)}", len(got) == 3 and all(x in got for x in must) and not any(x in got for x in must_not), f"should have {must}, should not have {must_not}")
check("pick: an unknown type is an error", run("pick.py", "--seconds", "60", "--type", "nonsense").returncode != 0)

# ---------- beats and check ----------
with tempfile.TemporaryDirectory() as tmp:
    f = pathlib.Path(tmp) / "sub" / "sheet.json"
    r = run("beats.py", "C1", "--seconds", "60", "--out", f)
    sheet = read_json(f); beats = sheet.get("beats") or []
    check("beats C1 60 s: four beats, continuous seconds, ending at 60", len(beats) == 4 and beats[0]["start"] == 0 and beats[-1]["end"] == 60 and all(a["end"] == b["start"] for a, b in zip(beats, beats[1:])), r.stderr[-200:])
    check("beats F2: the first beat is a hook of about 0-5 s", json.loads(run("beats.py", "F2", "--seconds", "90").stdout)["beats"][0]["end"] <= 8)
    check("beats: an add-on has no beats to lay out and says so", run("beats.py", "E6", "--seconds", "60").returncode != 0)
    check("beats: a skeleton without positions warns that the seconds are an equal split", "equal split" in run("beats.py", "A4", "--seconds", "90").stdout)
    sheet.update(INTENT)
    for b, pic, link in zip(beats, PICTURES, ["opening", "but", "but", "therefore"]): b.update(picture=pic, link=link)
    beats[0]["setups"] = [NET]; beats[2]["payoffs"] = [NET]
    def check_sheet(change, *flags):
        d = copy.deepcopy(sheet); change(d); g = pathlib.Path(tmp) / "check.json"; write_json(g, d)
        return run("check.py", g, *flags)
    r = check_sheet(lambda d: None)
    check('check: a good sheet passes ("realized" inside dialogue is not an abstraction)', r.returncode == 0, r.stdout[-300:])
    def broken_seconds(d): d["beats"][1]["end"] = 30
    def invisible(d): d["beats"][2]["picture"] = "Deep down the girl has mixed feelings and realizes she is no longer afraid of thunder"
    def and_then(d): d["beats"][3]["link"] = "then"
    def unplanted(d): d["beats"][3]["payoffs"] = ["straw hat"]
    def unpaid(d): d["beats"][0]["setups"] = [NET, "wind chime"]
    def drop_turn(d): del d["beats"][2]; d["beats"][1]["end"] = 45; d["beats"][0]["setups"] = []; d["merged_or_dropped"] = [{"beat": short(ZHUAN), "reason": "not enough time, so it was cut"}]
    def sneak_merge(d): del d["beats"][2]; d["beats"][1]["end"] = 45; d["beats"][1]["name"] = f"{short(CHENG)} {short(ZHUAN)} (development and turn)"; d["beats"][0]["setups"] = []
    def no_hook(d): d["opening_question"] = ""
    for name, change, phrase in [("broken seconds", broken_seconds, "does not end where"), ("invisible inner life", invisible, "cannot be seen"), ('linked by "then"', and_then, 'has link "then"'),
                                 ("paid off but never set up", unplanted, "never set up before"), ("set up but never paid off", unpaid, "never paid off"),
                                 ("a must-keep beat dropped", drop_turn, "cannot do without"), ("two beats quietly merged into one", sneak_merge, "merges two beats"), ("no opening hook", no_hook, "opening_question")]:
        r = check_sheet(change); check(f"check catches: {name}", r.returncode == 1 and phrase in r.stdout, r.stdout[-200:])
    def next_episode(d): d["beats"][3]["setups"] = ["hook for the next episode"]; d["left_for_next_episode"] = ["hook for the next episode"]
    check("check: a hook left for the next episode is not an unpaid setup", check_sheet(next_episode).returncode == 0)
    def risky(d): d["beats"][1]["picture"] = "One long take, sped up as a time-lapse, eight men and dozens of people on the shore, at the end it freezes into that painting"
    out = check_sheet(risky, "--aigc").stdout
    check("check --aigc spots long take, speed-up, many people, becoming a painting", all(k in out for k in ["Long takes", "Speed-up", "Many people in frame", "becoming a painting"]), out[-300:])

# ---------- plan, verify, teardown (verify and teardown need ffmpeg; skipped without it) ----------
with tempfile.TemporaryDirectory() as tmp:
    tmp = pathlib.Path(tmp); f = tmp / "sheet.json"; run("beats.py", "C1", "--seconds", "60", "--out", f)
    sheet = read_json(f); sheet.update(INTENT)
    for b, link in zip(sheet["beats"], ["opening", "but", "but", "therefore"]):
        b.update(picture="On the veranda a girl sits with her knees drawn up, a butterfly net at her feet, the sky darkening, thunder far off", link=link)
    write_json(f, sheet)
    plan_f = tmp / "plan.json"; r = run("plan.py", f, "--out", plan_f, "--aigc")
    plan = read_json(plan_f)
    shots, clips = plan.get("shots") or [], plan.get("ai_clips") or []
    check("plan: shot list and AI clips: continuous seconds to 60, every clip at most 15 s, the first clip a new first frame",
          bool(shots) and shots[0]["start"] == 0 and shots[-1]["end"] == 60 and all(a["end"] == b["start"] for a, b in zip(shots, shots[1:])) and bool(clips) and all(c["seconds"] <= 15 for c in clips) and clips[0]["join"] == "new-first-frame",
          r.stdout[-200:] + r.stderr[-200:])
    check("plan: unwritten pictures fail the check", run("plan.py", plan_f, "--check", "--aigc").returncode == 1)
    for m in shots: m["picture"] = f"Shot {m['shot_no']}: the girl on the veranda makes one visible movement"; m["long_shot_reason"] = "test"; m["sfx"] = "rain"
    for c in clips: c["end_frame"] = "The girl stops at the edge of the veranda and stays still"
    plan["key_images"] = [{"name": "Veranda wide shot", "what": "The girl, the veranda, the yard and the light all follow it", "used_in_clips": [1]}]
    plan["geography"] = "The yard is on the left of frame, the house on the right, light from the top left"
    write_json(plan_f, plan)
    r = run("plan.py", plan_f, "--check", "--aigc"); check("plan: with pictures written everything passes", r.returncode == 0, r.stdout[-300:])
    def check_plan(change):
        d = copy.deepcopy(plan); change(d); g = tmp / "changed.json"; write_json(g, d); return run("plan.py", g, "--check", "--aigc")
    def off_vocab(d): d["shots"][1]["shot_size"] = "super-close-up"
    def gap(d): d["shots"][1]["start"] += 1
    def out_of_order(d): d["ai_clips"][1]["shooting_order"] = 0
    def stop_first(d): d["sound"][0]["music"] = "stop"
    def no_end_frame(d): d["ai_clips"][0]["end_frame"] = ""
    def no_geography(d): d["geography"] = ""
    def no_sfx(d): d["shots"][0]["sfx"] = ""
    def cut_but_last_frame(d): d["ai_clips"][1]["first_frame"] = "previous-last-frame"
    def shots_changed(d): i = len(d["ai_clips"][0]["shot_no"]) - 1; d["shots"][i]["end"] += 1; d["shots"][i + 1]["start"] += 1      # moves the boundary between two clips
    for name, change, phrase in [("shot size not in the word list", off_vocab, "not in the word list"), ("shot seconds broken", gap, "do not meet in time"), ("clips not shot in order", out_of_order, "is shot before it"),
                                 ("music stops before it came in", stop_first, "no music came in before"), ("no end frame", no_end_frame, "has no end_frame"), ("no geography", no_geography, "no geography written"),
                                 ("AI shot without sound effects", no_sfx, "have none"), ("a cut but the clip takes the last frame", cut_but_last_frame, "needs its own first frame"),
                                 ("shots changed, clips not regrouped", shots_changed, "--resplit")]:
        r = check_plan(change); check(f"plan catches: {name}", r.returncode == 1 and phrase in r.stdout, r.stdout[-200:])
    d = copy.deepcopy(plan); d["shots"][1]["cut_in"] = "no-cut"; g = tmp / "resplit.json"; write_json(g, d)
    run("plan.py", g, "--resplit"); new = read_json(g).get("ai_clips") or []
    check("plan --resplit: a shot changed to no-cut starts a new clip joining the last frame; unchanged clips keep their end frame",
          len(new) == len(clips) + 1 and new[1]["first_frame"] in ("previous-last-frame", "video-extend") and new[-1]["end_frame"] == "The girl stops at the edge of the veranda and stays still",
          str([(c["shot_no"], c["first_frame"]) for c in new]))
    if HAS_FFMPEG:
        video = tmp / "fake.mp4"; lengths = [3, 5, 7, 10, 8, 7, 5, 7, 8]
        sources = ["testsrc2", "mandelbrot", "smptebars", "rgbtestsrc", "testsrc", "color=c=darkblue", "yuvtestsrc", "color=c=orange", "pal75bars"]
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
        for d, s in zip(lengths, sources): cmd += ["-f", "lavfi", "-t", str(d), "-i", s + (":" if "=" in s else "=") + "s=320x240:r=24"]
        cmd += ["-f", "lavfi", "-t", "60", "-i", "sine=frequency=330", "-filter_complex", "".join(f"[{i}:v]" for i in range(9)) + "concat=n=9:v=1:a=0[v];[9:a]volume=enable='between(t,20,21.2)':volume=0[a]",
                "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(video)]
        subprocess.run(cmd, capture_output=True)
        from common import find_cuts, find_silences
        cuts = find_cuts(str(video)); silences = find_silences(str(video)) or []
        check(f"verify: measures cuts: {cuts}", [round(x) for x in cuts] == [3, 8, 15, 25, 33, 40, 45, 52])
        check(f"verify: measures silences: {silences}", len(silences) == 1 and abs(silences[0][0] - 20) < 0.3)
        edges = [0, 3, 8, 15, 25, 33, 40, 45, 52, 60]; beat_of = [QI, QI, CHENG, CHENG, ZHUAN, ZHUAN, ZHUAN, HE, HE]
        vplan = {"seconds": 60, "skeleton": "C1", "skeleton_name": C1_NAME, "rhythm_trend": "free", "first_shot_max_seconds": 4,
                 "shots": [{"shot_no": i + 1, "beat": beat_of[i], "start": edges[i], "end": edges[i + 1], "cut_in": "opening" if i == 0 else "hard-cut"} for i in range(9)],
                 "sound": [{"seconds": 20, "beat": CHENG, "music": "stop", "stop_half_beat_early": True}]}
        g = tmp / "verify.json"; write_json(g, vplan)
        r = run("verify.py", video, g); check("verify: a plan that matches the video passes", r.returncode == 0, r.stdout[-300:])
        vplan["sound"] = []; write_json(g, vplan)
        r = run("verify.py", video, g); check("verify: an unplanned silence is reported", r.returncode == 1 and "No sound from" in r.stdout, r.stdout[-300:])
        vplan["shots"][3]["end"] = 29; vplan["shots"][4]["start"] = 29; write_json(g, vplan)
        r = run("verify.py", video, g); check("verify: a planned cut missing from the video is reported", r.returncode == 1 and "has no cut within" in r.stdout, r.stdout[-300:])
        vplan["shots"][3]["end"] = 25; vplan["shots"][4]["start"] = 25; vplan["shots"][4]["cut_in"] = "no-cut"
        vplan["sound"] = [{"seconds": 20, "beat": CHENG, "music": "stop", "stop_half_beat_early": True}, {"seconds": 50, "beat": HE, "music": "stop", "stop_half_beat_early": False}]
        write_json(g, vplan); r = run("verify.py", video, g)
        check('verify: a cut where the plan says no-cut is reported as "seam showing"', r.returncode == 1 and "Seam showing" in r.stdout, r.stdout[-300:])
        check("verify: a planned stop that does not happen is noted", "does not stop there" in r.stdout, r.stdout[-300:])
        teardown = {"skeleton": "C1", "skeleton_name": C1_NAME, "seconds": 85.5, "from": "reference", "hook": "x", "what_keeps_viewers": "y",
                    "beats": [{"name": n, "share": z, "average_shot_seconds": 12, "shot_lengths": [10, 20], "in_this_film": "some part"} for n, z in zip(C1, [[0, 20], [20, 60], [60, 85], [85, 100]])]}
        h = tmp / "teardown.json"; write_json(h, teardown)
        like = json.loads(run("beats.py", "C1", "--seconds", "60", "--like", h).stdout)
        check("beats --like: seconds follow the reference film's shares", [b["end"] for b in like["beats"]] == [12, 36, 51, 60] and like["reference_shots"][CHENG] == [10, 20])
        check("beats --like: a different skeleton is refused", run("beats.py", "F1", "--seconds", "60", "--like", h).returncode != 0)
        h2 = tmp / "teardown2.json"; write_json(h2, dict(teardown, beats=[dict(x, name="Opening") for x in teardown["beats"]]))
        r = run("beats.py", "C1", "--seconds", "60", "--like", h2)
        check("beats --like: no reference beat name matches -> a plain message", r.returncode != 0 and "Traceback" not in r.stderr and "beat names match" in r.stderr, r.stderr[-200:])
        by_name = {x["name"]: x for x in teardown["beats"]}
        flashback = [dict(by_name[ZHUAN], share=[0, 25]), dict(by_name[QI], share=[25, 45]), dict(by_name[CHENG], share=[45, 85]), dict(by_name[HE], share=[85, 100])]
        h3 = tmp / "teardown3.json"; write_json(h3, dict(teardown, beats=flashback)); like = json.loads(run("beats.py", "C1", "--seconds", "60", "--like", h3).stdout)
        check("beats --like: a reference opening in flashback is laid out in skeleton order, borrowing only each beat's length, with a note",
              [b["end"] for b in like["beats"]] == [12, 36, 51, 60] and any("differs from the skeleton's order" in x for x in like["notes"]), str(like["beats"])[:200])
        td = tmp / "td.json"; r = run("teardown.py", video, "--out", td)
        check("teardown: without a model it takes frames, writes the question and says what to do next",
              td.with_suffix(".prompt.txt").exists() and len(list(td.with_suffix(".frames").glob("*.jpg"))) >= 6 and "--answer" in r.stdout, r.stdout[-300:] + r.stderr[-300:])
        answer = tmp / "td_answer.json"
        write_json(answer, {"per_frame": [], "skeleton": "C1", "why_this_one": "test", "alternative_skeleton": "", "hook": "x", "what_keeps_viewers": "y", "unsure": "",
                            "beats": [{"name": HE, "start": 45, "end": 60, "in_this_film": "d"}, {"name": QI, "start": 0, "end": 8, "in_this_film": "a"},
                                      {"name": CHENG, "start": 8, "end": 25, "in_this_film": "b"}, {"name": ZHUAN, "start": 25, "end": 45, "in_this_film": "c"}]})
        r = run("teardown.py", video, "--out", td, "--answer", answer); result = read_json(td)
        check("teardown merges the answer: beats sorted by time, shots counted per beat",
              r.returncode == 0 and result.get("skeleton") == "C1" and [x["name"] for x in result.get("beats", [])] == C1 and [x["shot_count"] for x in result["beats"]] == [2, 2, 3, 2],
              r.stdout[-300:] + r.stderr[-300:])
        write_json(answer, {"skeleton": "C1", "beats": [{"name": "Opening", "start": 0, "end": 60}]}); td2 = tmp / "td2.json"
        r = run("teardown.py", video, "--out", td2, "--answer", answer); result = read_json(td2)
        check("teardown: no beat name in the answer matches -> says so, writes no half-made skeleton",
              r.returncode == 0 and "skeleton" not in result and "Not one beat name" in r.stdout, r.stdout[-300:])
    else: print("  skip  verify and teardown (no ffmpeg)")

# ---------- blind read, plan drafts: the "question -> answer" path with no outside model ----------
with tempfile.TemporaryDirectory() as tmp:
    tmp = pathlib.Path(tmp); f = tmp / "sheet.json"; run("beats.py", "C1", "--seconds", "60", "--out", f)
    sheet = read_json(f); sheet.update(idea="A little girl waits for a thunderstorm to pass", opening_question="Will she still get out?", ending_answer="The rain stops and she goes out", feeling="quiet")
    for b in sheet["beats"]: b["picture"] = "On the veranda a girl sits with her knees drawn up, a butterfly net at her feet, the sky darkening"
    write_json(f, sheet)
    r = run("blindread.py", f, "--question"); check("blindread --question gives the reader the pictures, not the author's intent", "veranda" in r.stdout and "still get out" not in r.stdout)
    full = {"first_three_seconds": "A girl sitting", "question_after_three_seconds": "What is she waiting for", "turns": "cannot tell", "fastest_and_where_it_stops": "cannot tell",
            "ending": "She sits", "story_in_one_sentence": "A girl sits", "feeling_after": "quiet", "confusing_parts": ["the second and third parts are the same"]}
    answer = tmp / "answer.json"; answer.write_text("Sure, here is the answer:\n```json\n" + json.dumps(full, ensure_ascii=False) + "\n```", encoding="utf-8")
    def verdict(*oks): return json.dumps([{"item": n, "matches": v, "difference": "" if v else "cannot tell"} for n, v in zip(["hook", "reversal", "ending", "whole story", "feeling"], oks)], ensure_ascii=False)
    judge = tmp / "verdict.json"; judge.write_text(verdict(False, True, True, True, True), encoding="utf-8")
    r = run("blindread.py", f, "--answer", answer, "--judge", judge); check("blindread: one mismatch does not pass", r.returncode == 1 and "no match" in r.stdout, r.stdout[-200:])
    judge.write_text(verdict(True, True, True, True, True), encoding="utf-8"); r = run("blindread.py", f, "--answer", answer, "--judge", judge)
    check("blindread: all five match passes; the reader's small complaints are noted, not blocking; an answer in a code fence is read",
          r.returncode == 0 and "do not block" in r.stdout, r.stdout[-200:] + r.stderr[-200:])
    judge.write_text("[]", encoding="utf-8"); r = run("blindread.py", f, "--answer", answer, "--judge", judge)
    check("blindread: an empty verdict does not pass", r.returncode != 0 and "Traceback" not in r.stderr, r.stderr[-200:])
    partial = tmp / "partial.json"; write_json(partial, {"first_three_seconds": "x"}); r = run("blindread.py", f, "--answer", partial)
    check("blindread: an answer missing items gets a plain message", r.returncode != 0 and "is missing:" in r.stderr and "Traceback" not in r.stderr, r.stderr[-200:])
    r = run("plan.py", f, "--check"); check("plan: checking a beat sheet as a plan gets a plain message", r.returncode != 0 and "Traceback" not in r.stderr and "beat sheet" in r.stderr, r.stderr[-200:])
    r = run("beats.py", "c1", "--seconds", "60"); check("beats: ids are case-insensitive", r.returncode == 0)
    for sid in ("F2", "F1", "A4", "C2"):
        g = tmp / f"{sid}.json"; run("beats.py", sid, "--seconds", "90", "--out", g); d = read_json(g)
        for b in d["beats"]: b["picture"] = "A man stands at the door looking at the table inside, a bag in his hand"; b["link"] = b["link"] or "but"
        d.update(opening_question="Will he get through this door?", ending_answer="He puts the bag down and leaves", departs_from_idea="no"); write_json(g, d)
        h = tmp / f"{sid}_plan.json"; run("plan.py", g, "--out", h); r = run("plan.py", h, "--check")
        check(f"plan: {sid}'s generated draft only lacks pictures, nothing else fails", len(fail_lines(r.stdout)) == 1 and "has no picture written" in r.stdout, r.stdout[-400:])
    d = copy.deepcopy(sheet); d["addons"] = ["A1"]; g = tmp / "addons.json"; write_json(g, d)
    check("check: an addon id that is not an add-on is caught", "are not add-on ids" in run("check.py", g).stdout)

# ---------- fit: idea and script go "question -> answer"; footage is also cut into a rough cut and verified ----------
def candidate(sid, beats, fit=5): return {"skeleton": sid, "fit": fit, "why": "fits", "beats": beats, "opening_question": "Will she get out?", "ending_answer": "She gets out"}
with tempfile.TemporaryDirectory() as tmp:
    tmp = pathlib.Path(tmp); out = tmp / "idea"
    r = run("fit.py", "--idea", "A little girl waits for a thunderstorm to pass", "--seconds", "60", "--type", "no-dialogue", "--out", out)
    prompt = (out / "prompt.txt").read_text(encoding="utf-8") if (out / "prompt.txt").exists() else ""
    check("fit: without a model it writes the prompt and says what to do next", r.returncode == 2 and f"[{QI}]" in prompt and "--answer" in r.stdout, r.stdout[-200:] + r.stderr[-200:])
    answer = tmp / "answer.json"
    answer.write_text("```json\n" + json.dumps({"types": ["no-dialogue"], "seconds": 60, "feeling": "quiet", "story_in_one_line": "A girl waits for the rain to stop", "candidates": [
        candidate("C1", [{"name": QI, "content": "The girl sits at the edge of the veranda looking at the sky", "origin": "in-source"},
                         {"name": f"[{CHENG}] it carries on", "content": "Heavy rain comes down", "origin": "to-add"},
                         {"name": f"{ZHUAN} = a surprise", "content": "A dragonfly flies in", "origin": "to-add"},
                         {"name": HE, "content": "The rain stops", "origin": "in-source"}]),
        candidate("C2", [{"name": beat_names("C2")[0], "content": "Sultry heat", "origin": "to-add"}], 4), candidate("ZZ", [])]}, ensure_ascii=False) + "\n```", encoding="utf-8")
    r = run("fit.py", "--idea", "A little girl waits for a thunderstorm to pass", "--seconds", "60", "--type", "no-dialogue", "--out", out, "--answer", answer)
    draft = read_json(out / "version_A.json")
    check("fit merges the answer: beat names with notes attached are matched, pictures filled in, incomplete candidates and unknown skeletons skipped",
          r.returncode == 0 and draft.get("skeleton") == "C1" and [b["picture"] for b in draft["beats"]][2] == "A dragonfly flies in" and not (out / "version_B.json").exists() and "Skipped" in r.stdout,
          r.stdout[-300:] + r.stderr[-200:])
    script = tmp / "script.txt"
    script.write_text("1. NIGHT - DELIVERY STATION\nChen Ye takes the last order.\n2. NIGHT - BANQUET HALL\nHe is humiliated in front of everyone.\n3. NIGHT - ENTRANCE\nThree black cars pull up.", encoding="utf-8")
    r = run("fit.py", "--script", script, "--out", tmp / "script")
    check("fit: the script entry writes a prompt carrying the source text", r.returncode == 2 and "Three black cars" in ((tmp / "script" / "prompt.txt").read_text(encoding="utf-8") if (tmp / "script" / "prompt.txt").exists() else ""), r.stdout[-200:] + r.stderr[-200:])
    if HAS_FFMPEG:
        footage = tmp / "footage"; footage.mkdir()
        for i, (src, length) in enumerate([("testsrc2", 6), ("mandelbrot", 5), ("smptebars", 7), ("rgbtestsrc", 4)], 1):
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-t", str(length), "-i", src + "=s=320x240:r=24", "-f", "lavfi", "-t", str(length), "-i", "sine=frequency=330",
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(footage / f"c{i}.mp4")], capture_output=True)
        out = tmp / "footage_out"; (out / "frames").mkdir(parents=True); (out / "frames" / "mine.txt").write_text("do not delete", encoding="utf-8")
        run("fit.py", "--footage", footage, "--out", out); r = run("fit.py", "--footage", footage, "--out", out)
        jpgs = list((out / "frames").glob("*.jpg"))
        check("fit: rerunning on footage clears only its own frames from last time, leaves other files in the folder alone", (out / "frames" / "mine.txt").exists() and len(jpgs) == len({x.name for x in jpgs}) <= 12)
        check("fit footage entry: measures each clip, takes frames, writes the prompt",
              r.returncode == 2 and len(jpgs) >= 4 and "Footage 4" in ((out / "prompt.txt").read_text(encoding="utf-8") if (out / "prompt.txt").exists() else ""), r.stdout[-200:] + r.stderr[-300:])
        write_json(answer, {"footage": [{"no": i, "seen": f"The test pattern in clip {i} is moving", "shot_size": "full"} for i in range(1, 5)], "types": ["no-dialogue"], "seconds": 14, "feeling": "x",
                            "story_in_one_line": "Four pattern clips",
                            "candidates": [candidate("C1", [{"name": QI, "use": [{"footage": 3, "in": 0, "out": 3}], "content": "colour bars", "origin": "in-footage"},
                                                            {"name": CHENG, "use": [{"footage": 1, "in": 1, "out": 5}], "content": "pattern", "origin": "in-footage"},
                                                            {"name": ZHUAN, "use": [{"footage": 2, "in": 0, "out": 4}], "content": "fractal", "origin": "in-footage"},
                                                            {"name": HE, "use": [{"footage": 4, "in": 0, "out": 99}], "content": "colour blocks", "origin": "in-footage"}])]})
        r = run("fit.py", "--footage", footage, "--out", out, "--answer", answer); plan_f = out / "plan_A.json"
        plan = read_json(plan_f) or {"shots": []}
        check("fit footage merges the answer: a plan with in/out points; an out point past the end of the clip is pulled back",
              r.returncode == 0 and [(m["start"], m["end"]) for m in plan["shots"]] == [(0, 3), (3, 7), (7, 11), (11, 15)] and plan["shots"][3]["out_point"] <= 4, r.stdout[-300:] + r.stderr[-300:])
        rough = tmp / "rough.mp4"; r = run("roughcut.py", plan_f, "--out", rough); check("roughcut cuts the footage into one video following the plan", r.returncode == 0 and rough.exists(), r.stderr[-300:])
        r = run("verify.py", rough, plan_f); check("the rough cut matches its plan", r.returncode == 0 and "4 shots measured" in r.stdout, r.stdout[-400:])
        r = run("roughcut.py", tmp / "idea" / "version_A.json", "--out", tmp / "x.mp4"); check("roughcut: a sheet without footage gets a plain message", r.returncode != 0 and "Traceback" not in r.stderr)
r = run("build.py"); check("every entry of the structure library is well formed", r.returncode == 0, r.stdout[-300:])

# ---------- broken files, nulls, stray text in model answers ----------
with tempfile.TemporaryDirectory() as tmp:
    tmp = pathlib.Path(tmp); bad = tmp / "bad.json"; bad.write_text('{"seconds": 60,}', encoding="utf-8")
    for prog in ("check.py", "plan.py", "verify.py", "blindread.py"):
        r = run(prog, bad) if prog != "verify.py" else run(prog, tmp / "missing.mp4", bad)
        if prog != "verify.py" or HAS_FFMPEG: check(f"{prog}: invalid JSON gets a plain message, no stack trace", r.returncode != 0 and "Traceback" not in r.stderr, r.stderr[-200:])
    f = tmp / "nulls.json"; run("beats.py", "C1", "--seconds", "60", "--out", f); sheet = read_json(f)
    for b in sheet["beats"]: b["picture"] = None; b["setups"] = NET
    sheet["opening_question"] = None; write_json(f, sheet); r = run("check.py", f)
    check("check: null fields and setups written as one string do not crash; the string is not split into letters",
          "Traceback" not in r.stderr and NET in r.stdout and '"b"' not in r.stdout and "b, u" not in r.stdout, r.stderr[-300:] + r.stdout[-300:])
    from common import extract_json
    check("extract a model's answer: leading brackets and code fences are tolerated",
          extract_json('Note[1]: {"a":1}') == {"a": 1} and extract_json('```json\n{"candidates": []}\n```', dict) == {"candidates": []} and extract_json("[1] remark {bad}", list) == [1])
    import build; errors = []; sample = tmp / "X1.json"
    write_json(sample, {"id": "X1", "name": "Sample", "summary": "Sample", "kind": "addon", "drivers": ["conflict"], "sources": [{"title": "Some book", "url": "Some book, chapter three"}]})
    build.check_entry(sample, errors); check("data check: a source url that is not a link is caught", any("http" in x for x in errors), str(errors))
    from teardown import read_subtitles
    for enc in ("utf-8", "utf-16", "gbk"):
        f = tmp / f"subs_{enc}.srt"; f.write_bytes("1\r\n00:00:01,000 --> 00:00:03,000\r\n她推开门\r\n".encode(enc))
        check(f"teardown reads {enc} subtitles", read_subtitles(f) == [(1, "她推开门")], str(read_subtitles(f)))

# ---------- Chinese mode, cross-language input ----------
with tempfile.TemporaryDirectory() as tmp:
    tmp = pathlib.Path(tmp); f = tmp / "zh_sheet.json"
    r = run("beats.py", "C1", "--seconds", "60", "--out", f, "--lang", "zh"); zh = read_json(f)
    check("zh: an empty beat sheet uses Chinese keys and Chinese beat names (起承转合)",
          r.returncode == 0 and "节拍" in zh and "beats" not in zh and all("画面" in b and "接上一拍" in b for b in zh["节拍"]) and [b["名"] for b in zh["节拍"]] == C1_ZH == ["起", "承", "转", "合"], r.stderr[-200:])
    check("zh: messages are printed in Chinese", "已" in r.stdout or any("一" <= ch <= "鿿" for ch in r.stdout), r.stdout[-200:])
    zh.update(想法="小女孩等雷阵雨过去", 开头欠着="她带着捕虫网，雨要来了，还出不出得去", 结尾还了="雨停了她出去了，但没带网", 偏离原想法="没有")
    zh_pics = ["檐廊上女孩抱膝坐着，脚边一双凉鞋和一支捕虫网，天色发暗", "暴雨砸在踏脚石上，外婆收被单，女孩捂住耳朵，她说「我明白了」",
               "一只淋湿的蜻蜓停在捕虫网的杆上，女孩屏住气看，手没有去碰网", "雨小了，蜻蜓飞走，女孩光脚踩进水洼，网留在檐廊上"]
    for b, pic, link in zip(zh["节拍"], zh_pics, ["开头", "但是", "但是", "所以"]): b.update(画面=pic, 接上一拍=link)
    zh["节拍"][0]["种"] = ["捕虫网"]; zh["节拍"][2]["收"] = ["捕虫网"]; write_json(f, zh)
    r = run("check.py", f, "--lang", "zh"); check("zh: a Chinese-keyed sheet passes check in Chinese mode", r.returncode == 0 and "全过" in r.stdout, r.stdout[-300:])
    r = run("check.py", f); check("cross-language: a Chinese-keyed sheet passes check in English mode", r.returncode == 0 and "All passed" in r.stdout, r.stdout[-300:])
    def zh_broken(d): d["节拍"][3]["接上一拍"] = "然后"
    d = copy.deepcopy(zh); zh_broken(d); g = tmp / "zh_bad.json"; write_json(g, d); r = run("check.py", g, "--lang", "zh")
    check("zh: check still catches a bad link in a Chinese sheet", r.returncode == 1 and "然后" in r.stdout, r.stdout[-300:])
    en_f = tmp / "en_sheet.json"; run("beats.py", "C1", "--seconds", "60", "--out", en_f); en = read_json(en_f); en.update(INTENT)
    for b, pic, link in zip(en["beats"], PICTURES, ["opening", "but", "but", "therefore"]): b.update(picture=pic, link=link)
    en["beats"][0]["setups"] = [NET]; en["beats"][2]["payoffs"] = [NET]; write_json(en_f, en)
    r = run("check.py", en_f, "--lang", "zh"); check("cross-language: an English-keyed sheet passes check in Chinese mode", r.returncode == 0 and "全过" in r.stdout, r.stdout[-300:])
    zh_plan = tmp / "zh_plan.json"; r = run("plan.py", f, "--out", zh_plan, "--aigc", "--lang", "zh"); p = read_json(zh_plan)
    check("zh: plan drafts a Chinese plan from a Chinese sheet", r.returncode == 0 and "镜头" in p and "AI分条" in p and p["镜头"][0]["拍"] == "起", r.stdout[-200:] + r.stderr[-200:])
    got = pick_ids("--lang", "zh", "--秒", "45", "--类型", "无台词", "--限制", "写实")
    check(f"zh: pick accepts --类型 无台词 -> {' '.join(got)}", len(got) == 3 and "C1" in got and "D9" not in got)
    got = pick_ids("--seconds", "45", "--类型", "无台词", "--limit", "写实")
    check(f"cross-language: pick in English mode accepts Chinese flags and values -> {' '.join(got)}", len(got) == 3 and "C1" in got and "D9" not in got)
    zh_answer = {"类型": ["无台词"], "秒": 60, "感觉": "安静", "一句话故事": "女孩等雨停", "候选": [
        {"骨架": "C1", "贴合": 5, "为什么": "贴", "开头欠着": "她出不出得去", "结尾还了": "她出去了",
         "节拍": [{"名": "起", "内容": "女孩坐在檐廊边看天", "来源": "原文里有"}, {"名": "[承] 顺着发展", "内容": "暴雨落下", "来源": "要补"},
                {"名": "转＝意外", "内容": "蜻蜓飞进来", "来源": "要补"}, {"名": "合", "内容": "雨停了", "来源": "原文里有"}]}]}
    za = tmp / "zh_answer.json"; write_json(za, zh_answer); out = tmp / "zh_fit"
    r = run("fit.py", "--lang", "zh", "--想法", "小女孩等雷阵雨过去", "--秒", "60", "--类型", "无台词", "--出", out, "--答", za); v = read_json(out / "版A.json")
    check("zh: fit merges a Chinese answer (Chinese keys, 要补 / 原文里有) into a Chinese beat sheet",
          r.returncode == 0 and v.get("骨架") == "C1" and [b["画面"] for b in v.get("节拍", [])][2] == "蜻蜓飞进来" and v.get("要补的拍") == ["承", "转"], r.stdout[-300:] + r.stderr[-200:])
    out = tmp / "zh_fit_en"; r = run("fit.py", "--idea", "A girl waits", "--seconds", "60", "--type", "no-dialogue", "--out", out, "--answer", za); v = read_json(out / "version_A.json")
    check("cross-language: fit in English mode merges a Chinese answer with Chinese beat names into an English sheet",
          r.returncode == 0 and v.get("skeleton") == "C1" and [b["name"] for b in v.get("beats", [])] == C1 and v["beats"][2]["picture"] == "蜻蜓飞进来" and v.get("beats_to_add") == [CHENG, ZHUAN],
          r.stdout[-300:] + r.stderr[-200:])
    r = run("fit.py", "--lang", "zh", "--想法", "小女孩等雷阵雨过去", "--秒", "60", "--类型", "无台词", "--出", tmp / "zh_prompt")
    check("zh: fit writes a Chinese prompt file (题.txt) with Chinese beat names", r.returncode == 2 and "[起]" in ((tmp / "zh_prompt" / "题.txt").read_text(encoding="utf-8") if (tmp / "zh_prompt" / "题.txt").exists() else ""),
          r.stdout[-200:] + r.stderr[-200:])

# ---------- narration: voiceover sheets (narrate.py), blind read on narration, teardown --narration ----------
from common import speech_language, speech_units
check("narration: units counted per language (English words, Chinese and Japanese characters, numbers by digits)",
      (speech_units("In 1969, two men walked on the Moon.", "en"), speech_units("1969年，两个人走上了月球。", "zh"), speech_units("1969年、二人が月を歩いた。", "ja")) == (9, 13, 13)
      and (speech_language("The Moon"), speech_language("月亮"), speech_language("月が")) == ("en", "zh", "ja"))
with tempfile.TemporaryDirectory() as tmp:
    tmp = pathlib.Path(tmp); f = tmp / "f7.json"; run("beats.py", "F7", "--seconds", "36", "--out", f); sheet = read_json(f)
    sheet.update(idea="The Moon drifts away a little every year", types=["voiceover"], opening_question="What do we lose as the Moon leaves?",
                 ending_answer="Total solar eclipses, one day", departs_from_idea="no")
    for b, link in zip(sheet["beats"], ["opening", "but", "therefore"]): b.update(picture="A laser beam leaves an observatory dome and flashes back from the Moon", link=link)
    write_json(f, sheet); lines_f = tmp / "lines.json"
    r = run("narrate.py", f, "--out", lines_f); d = read_json(lines_f); lines = d.get("lines") or []
    check("narrate: a beat sheet becomes a narration sheet, about one line per 4 s, English at 2.5 words a second, the opening question on the first line",
          r.returncode == 0 and len(lines) == 9 and d.get("rate") == 2.5 and d.get("language") == "en" and lines[0]["opens"] == sheet["opening_question"]
          and lines[-1]["answers"] == "L1" and lines[0]["target_units"] == 10, r.stdout[-300:] + r.stderr[-300:])
    zh_sheet = copy.deepcopy(sheet); zh_sheet["beats"][0]["narration"] = "月亮正在离开我们。它每年远三点八厘米！"; g = tmp / "zh_text.json"; write_json(g, zh_sheet)
    r = run("narrate.py", g, "--out", tmp / "zh_lines.json"); z = read_json(tmp / "zh_lines.json")
    check("narrate: a beat's \"narration\" is split into sentences and kept; Chinese text is timed in characters at 5.2 a second",
          r.returncode == 0 and z.get("language") == "zh" and z.get("rate") == 5.2 and [x["text"] for x in z["lines"][:2]] == ["月亮正在离开我们。", "它每年远三点八厘米！"]
          and z["lines"][0]["seconds"] == round(8 / 5.2, 1), r.stdout[-300:] + r.stderr[-300:])
    r = run("narrate.py", f, "--out", tmp / "ja.json", "--speech", "ja"); check("narrate: --speech ja uses the Japanese rate (4.8 characters a second)", read_json(tmp / "ja.json").get("rate") == 4.8, r.stderr[-200:])
    r = run("narrate.py", f, "--out", tmp / "r.json", "--rate", "3"); check("narrate: --rate overrides the default", read_json(tmp / "r.json").get("rate") == 3.0)
    bad = copy.deepcopy(sheet); bad["beats"][1]["link"] = "then"; write_json(tmp / "bad.json", bad)
    r = run("narrate.py", tmp / "bad.json", "--out", tmp / "x.json"); check("narrate: a beat sheet that fails check.py is refused with a plain message", r.returncode != 0 and "check.py" in r.stderr and "Traceback" not in r.stderr, r.stderr[-200:])
    TEXT = ["The Moon is leaving us.", "It drifts four centimetres a year.", "Apollo 11 left a mirror up there.", "Lasers bounce off it every night.",
            "Tides on Earth pull the Moon outward.", "So it slowly looks smaller.", "Today it just covers the Sun.", "One day it will not.", "See an eclipse while you can."]
    good = copy.deepcopy(d)
    for x, text in zip(good["lines"], TEXT): x.update(text=text, shows=f"Picture for: {text}")
    good["lines"][2]["opens"] = "Why leave a mirror?"; good["lines"][3]["answers"] = "L3"
    write_json(lines_f, good); r = run("narrate.py", lines_f); good = read_json(lines_f); good["seconds"] = round(good["total_seconds"]); write_json(lines_f, good)
    check("narrate: re-running on the narration sheet re-times every line from its text", r.returncode == 0 and good["lines"][1]["seconds"] == 2.4 and good["total_seconds"] > 0, r.stdout[-300:] + r.stderr[-200:])
    def check_lines(change, *flags):
        x = copy.deepcopy(good); change(x); g = tmp / "changed_lines.json"; write_json(g, x); return run("narrate.py", g, "--check", *flags)
    r = check_lines(lambda x: None); check("narrate --check: a good narration sheet passes", r.returncode == 0 and "All passed" in r.stdout, r.stdout[-500:])
    def long_first(x): x["lines"][0]["text"] = "Scientists have found something surprising about the Moon that few people know."
    def no_hook(x): x["lines"][0]["opens"] = ""
    def fact_hook(x): x["lines"][0]["opens"] = ""; x["lines"][0]["states_fact"] = True; x["lines"][2]["opens"] = "What do we lose?"; x["lines"][3]["answers"] = ""; x["lines"][-1]["answers"] = "L3"
    def too_long(x): x["lines"][4]["text"] = "Tides raised on Earth by the Moon run slightly ahead of it, and their pull drags the Moon forward onto a wider orbit every year."
    def long_ok(x): too_long(x); x["lines"][4]["reason"] = "the one sentence that explains the cause; read fast"; x["reasons"] = {"length": "the cut will run long here on purpose"}
    def length_off(x): x["lines"][-1]["pause_after"] = 8
    def early_answer(x): x["lines"][1]["answers"] = "L1"; x["lines"][-1]["answers"] = ""
    def never(x): x["lines"][-1]["answers"] = ""
    def bad_ref(x): x["lines"][5]["answers"] = "L9"
    def empty(x): x["lines"][4]["text"] = ""
    def announce(x): x["lines"][3]["text"] = "Next up, let's take a look at lasers."
    for name, change, phrase in [("a first line too long to say in 3 s", long_first, "keep it within 3 s"), ("a first line that opens nothing", no_hook, "neither opens a question"),
                                 ("a line too long for one breath", too_long, "one breath"), ("the length more than 10% off", length_off, "% off"),
                                 ("the opening question answered early, nothing open after", early_answer, "no question is open"), ("the opening question never answered", never, "is never answered"),
                                 ("an answer pointing at a later line", bad_ref, "does not come before it"), ("a line with no text", empty, "have no text yet")]:
        r = check_lines(change); check(f"narrate --check catches: {name}", r.returncode == 1 and phrase in r.stdout, r.stdout[-400:])
    r = check_lines(fact_hook); check("narrate --check: a first line marked as stating a fact passes without a question", r.returncode == 0, r.stdout[-400:])
    r = check_lines(long_ok); check("narrate --check: a long line and a long film with written reasons pass", r.returncode == 0, r.stdout[-400:])
    r = check_lines(announce); check("narrate --check: words that announce slides are noted, not blocking", r.returncode == 0 and "announces instead of telling" in r.stdout, r.stdout[-400:])
    r = check_lines(lambda x: [y.update(shows="") for y in x["lines"]]); check("narrate --check: a long stretch with nothing new on screen is noted", r.returncode == 0 and "nothing new on screen" in r.stdout, r.stdout[-400:])
    r = check_lines(lambda x: None, "--gap", "1"); check("narrate --check: --gap changes how long nothing may be open", r.returncode == 1 and "no question is open" in r.stdout, r.stdout[-300:])
    r = run("narrate.py", f, "--check"); check("narrate --check on a beat sheet gets a plain message", r.returncode != 0 and "Traceback" not in r.stderr and "beat sheet" in r.stderr, r.stderr[-200:])
    r = run("blindread.py", lines_f, "--question")
    check("blindread on a narration sheet: the reader gets the sentences in order, not the intent or the pictures",
          r.returncode == 0 and "1. The Moon is leaving us." in r.stdout and "9. See an eclipse" in r.stdout and "What do we lose" not in r.stdout and "Picture for" not in r.stdout, r.stdout[-300:])
    answer = tmp / "answer.json"; write_json(answer, {k: "x" for k in ["first_three_seconds", "question_after_three_seconds", "turns", "fastest_and_where_it_stops", "ending", "story_in_one_sentence", "feeling_after"]} | {"confusing_parts": []})
    r = run("blindread.py", lines_f, "--answer", answer)
    check("blindread on a narration sheet: the judge gets the intent and the narration of the key beat", r.returncode == 2 and "saw only the narration text" in r.stdout and "What do we lose as the Moon leaves?" in r.stdout and "Tides on Earth" in r.stdout, r.stdout[-300:])
    judge = tmp / "verdict.json"; judge.write_text(json.dumps([{"item": n, "matches": True, "difference": ""} for n in ["hook", "reversal", "ending", "whole story", "feeling"]]), encoding="utf-8")
    sheet_f = tmp / "sheet_feeling.json"; d2 = read_json(lines_f); d2["feeling"] = "Wonder"; write_json(sheet_f, d2)
    r = run("blindread.py", sheet_f, "--answer", answer, "--judge", judge); check("blindread on a narration sheet: all items match passes", r.returncode == 0 and "from the narration alone" in r.stdout, r.stdout[-300:])
    stray = (HERE / "answer.json").exists() or (HERE / "verdict.json").exists(); r = run("blindread.py", sheet_f, "--answer", "answer.json", "--judge", "verdict.json")
    check("blindread: bare answer.json and verdict.json not in the current folder are read from the sheet's folder", not stray and r.returncode == 0, r.stdout[-200:] + r.stderr[-200:])
    d3 = read_json(lines_f); d3["lines"][2]["text"] = ""; write_json(tmp / "holes.json", d3)
    r = run("blindread.py", tmp / "holes.json", "--question"); check("blindread: a narration sheet with empty lines gets a plain message", r.returncode != 0 and "without text" in r.stderr, r.stderr[-200:])
    # Chinese mode
    zf = tmp / "zh_narr.json"; r = run("narrate.py", f, "--out", zf, "--lang", "zh", "--speech", "zh"); z = read_json(zf)
    check("zh: narrate writes Chinese field names (口播句, 文字, 留下的问题) and prints Chinese", r.returncode == 0 and "口播句" in z and "文字" in z["口播句"][0] and "留下的问题" in z["口播句"][0] and "口播稿已写到" in r.stdout, r.stdout[-200:] + r.stderr[-200:])
    ZH = ["月亮正在离开我们。", "它每年远四厘米。", "阿波罗十一号放了镜子。", "激光每晚打过去。", "潮汐把月亮往外拽。", "所以它越来越小。", "现在刚好挡住太阳。", "将来就挡不住了。", "趁还能看，去看日全食。"]
    for x, text in zip(z["口播句"], ZH): x.update(文字=text, 画面上=f"画面：{text}")
    z["口播句"][2]["留下的问题"] = "为什么放镜子？"; z["口播句"][3]["回答了"] = "L3"; write_json(zf, z)
    run("narrate.py", zf, "--lang", "zh"); z = read_json(zf); z["秒"] = round(z["估计总秒"]); write_json(zf, z); r = run("narrate.py", zf, "--查", "--lang", "zh")
    check("zh: a Chinese narration sheet is re-timed and passes the check in Chinese", r.returncode == 0 and "全过" in r.stdout, r.stdout[-500:])
    r = run("narrate.py", zf, "--check"); check("cross-language: a Chinese-keyed narration sheet passes the check in English mode", r.returncode == 0 and "All passed" in r.stdout, r.stdout[-300:])
    r = run("blindread.py", zf, "--question", "--lang", "zh"); check("zh: the blind-read question on narration is Chinese and lists the sentences", "旁白" in r.stdout and "1. 月亮正在离开我们。" in r.stdout, r.stdout[-300:])
    # fit: a voiceover script points to the narration step
    script = tmp / "vo.txt"; script.write_text("The Moon is leaving us. It drifts away every year. One day there will be no total eclipses.", encoding="utf-8")
    F7 = beat_names("F7"); fa = tmp / "fit_answer.json"
    write_json(fa, {"types": ["voiceover"], "seconds": 30, "feeling": "wonder", "story_in_one_line": "The Moon leaves",
                    "candidates": [candidate("F7", [{"name": n, "content": "x", "origin": "in-source"} for n in F7])]})
    r = run("fit.py", "--script", script, "--type", "voiceover", "--out", tmp / "fit", "--answer", fa)
    check("fit: a voiceover script names narrate.py as the next step", r.returncode == 0 and "narrate.py" in r.stdout, r.stdout[-300:] + r.stderr[-200:])
    r = run("fit.py", "--script", script, "--out", tmp / "fit2", "--answer", fa); check("fit: without --type voiceover the hint is not printed", r.returncode == 0 and "narrate.py" not in r.stdout)
    # fit: the answer file lives in the --out folder, not in scripts/ (the programs run from scripts/; a bare answer.json used to be looked for only there)
    r = run("fit.py", "--script", script, "--out", tmp / "fit3")
    check("fit: the printed next command names the answer file inside the --out folder", r.returncode == 2 and f"--answer {tmp / 'fit3' / 'answer.json'}".replace("'", "") in r.stdout.replace("'", ""), r.stdout[-300:])
    shutil.copy(fa, tmp / "fit3" / "answer.json"); stray = (HERE / "answer.json").exists()
    r = run("fit.py", "--script", script, "--out", tmp / "fit3", "--answer", "answer.json")
    check("fit: a bare --answer answer.json that is not in the current folder is read from the --out folder", not stray and r.returncode == 0 and (tmp / "fit3" / "fit.json").exists(), r.stdout[-200:] + r.stderr[-200:])
    r = run("fit.py", "--script", script, "--out", tmp / "fit3", "--answer", "nowhere.json")
    check("fit: a missing answer file says where it was looked for", r.returncode == 1 and "looked in the current folder and in" in r.stderr and "Traceback" not in r.stderr, r.stderr[-200:])
    r = run("teardown.py", "missing.mp4", "--out", tmp / "td.json", "--narration"); check("teardown --narration on a missing video gets a plain message", r.returncode != 0 and "Traceback" not in r.stderr, r.stderr[-200:])
    from teardown import measure_narration, read_subtitle_spans
    srt = tmp / "vo.srt"
    srt.write_text("1\n00:00:00,500 --> 00:00:02,500\nThe Moon is leaving us.\n\n2\n00:00:02,600 --> 00:00:04,000\nEvery year it drifts\n\n3\n00:00:04,000 --> 00:00:05,500\nfour centimetres away.\n\n"
                   "4\n00:00:06,500 --> 00:00:09,000\nWhy does that matter?\n\n5\n00:00:09,100 --> 00:00:11,900\nBecause one day eclipses end.\n", encoding="utf-8")
    spans = read_subtitle_spans(srt); n = measure_narration(spans)
    check("teardown --narration: subtitle cues are joined into sentences; rate, sentence length and pauses over 0.5 s are measured",
          spans[0] == (0.5, 2.5, "The Moon is leaving us.") and n["sentence_count"] == 4 and n["pauses"] == [[5.5, 6.5]] and n["language"] == "en"
          and n["rate"] == round(21 / 10.2, 2) and n["average_sentence_seconds"] == round((2 + 2.9 + 2.5 + 2.8) / 4, 2), str(n)[:300])
    zsrt = tmp / "zh.srt"; zsrt.write_bytes("1\n00:00:00,000 --> 00:00:02,000\n月亮正在离开\n\n2\n00:00:02,200 --> 00:00:04,000\n每年远四厘米\n".encode("gbk"))
    n = measure_narration(read_subtitle_spans(zsrt)); check("teardown --narration: Chinese subtitles without full stops count each cue as a sentence, rate in characters", n["language"] == "zh" and n["sentence_count"] == 2 and n["rate"] == round(12 / 3.8, 2), str(n)[:300])
    if HAS_FFMPEG:
        video = tmp / "vo.mp4"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-t", "6", "-i", "testsrc2=s=320x240:r=24", "-f", "lavfi", "-t", "6", "-i", "smptebars=s=320x240:r=24",
                        "-f", "lavfi", "-t", "12", "-i", "sine=frequency=330", "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[v]", "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(video)], capture_output=True)
        td = tmp / "td.json"; r = run("teardown.py", video, "--out", td, "--subs", srt, "--narration")
        prompt = td.with_suffix(".prompt.txt").read_text(encoding="utf-8") if td.with_suffix(".prompt.txt").exists() else ""
        check("teardown --subs --narration: measures the narration, writes it under \"narration\", and asks where questions open and close",
              r.returncode == 0 and read_json(td).get("narration", {}).get("sentence_count") == 4 and '"questions"' in prompt and "4 sentences" in r.stdout, r.stdout[-300:] + r.stderr[-300:])
        ans = tmp / "td_answer.json"
        write_json(ans, {"skeleton": "F7", "why_this_one": "t", "hook": "h", "what_keeps_viewers": "k", "beats": [{"name": F7[0], "start": 0, "end": 6}, {"name": F7[1], "start": 6, "end": 9}, {"name": F7[2], "start": 9, "end": 12}],
                         "questions": [{"opened_at": 6.5, "question": "Why does it matter?", "answered_at": 9.1}]})
        r = run("teardown.py", video, "--out", td, "--subs", srt, "--narration", "--answer", ans); res = read_json(td)
        check("teardown --narration with the answer: sentences per beat and the questions are kept",
              r.returncode == 0 and [x.get("sentence_count") for x in res.get("beats", [])] == [2, 1, 1] and res["narration"]["questions"][0]["answered_at"] == 9.1, r.stdout[-300:] + r.stderr[-300:])
        r = run("teardown.py", video, "--out", tmp / "plain.json", "--subs", srt)
        check("teardown --subs without --narration: no narration keys, the question is unchanged", "narration" not in read_json(tmp / "plain.json") and '"questions"' not in (tmp / "plain.prompt.txt").read_text(encoding="utf-8"), r.stdout[-200:])
    else: print("  skip  teardown --narration on a video (no ffmpeg)")

# ---------- messages, terms, English library ----------
messages = json.loads((HERE / "messages.json").read_text(encoding="utf-8"))
def fields(s): return sorted({f.split(".")[0].split("[")[0] for _, f, _, _ in string.Formatter().parse(s) if f is not None})
bad = [k for k, v in messages.items() if not k.startswith("_") and (not isinstance(v, dict) or not v.get("en") or not v.get("zh"))]
check(f"messages.json: every id has an en and a zh text ({len(messages)} ids)", not bad, ", ".join(bad[:10]))
bad = []
for k, v in messages.items():
    if k.startswith("_") or not isinstance(v, dict) or not v.get("en") or not v.get("zh"): continue
    try:
        if not set(fields(v["zh"])) <= set(fields(v["en"])): bad.append(f"{k}: en {fields(v['en'])} / zh {fields(v['zh'])}")      # zh may leave out what it never showed (it stays word for word as before); it may not ask for more
    except ValueError as e: bad.append(f"{k}: {e}")
check("messages.json: every {placeholder} in zh is also filled in en", not bad, "; ".join(bad[:10]))
prefixes = {p.stem for p in HERE.glob("*.py")} | {"common"}
used = set()
for p in HERE.glob("*.py"):
    if p.name == "selftest.py": continue
    for m in re.finditer(r'"([a-z_]+\.[a-z0-9_]+)"(?!\s*\+)', p.read_text(encoding="utf-8")):
        if m[1].split(".")[0] in prefixes and not re.search(r"\.(py|json|txt|md|jpg|mp4|srt)$", m[1]): used.add(m[1])
missing = sorted(x for x in used if x not in messages)
check(f"every message id used in scripts/*.py exists in messages.json ({len(used)} ids)", bool(used) and not missing, ", ".join(missing[:10]))
han = total = 0
for p in (ROOT / "data" / "structures").glob("*.json"):
    text = re.sub(r"[（(][^）)]*[）)]", "", p.read_text(encoding="utf-8"))
    han += len(re.findall(r"[㐀-鿿]", text)); total += len(text)
check(f"the English library is English: Han characters outside parentheses {han}/{total}", total > 0 and han / total < 0.01)

# ---------- data ----------
from common import load_library
library = load_library(); skeletons = [s for s in library if s["kind"] == "skeleton"]
check(f"data: {len(library)} entries, {len(skeletons)} skeletons, every skeleton has beats, a length range and drivers",
      len(library) >= 151 and all(s.get("beats") and s.get("length_range_seconds") and s.get("drivers") for s in skeletons))
# A machine with its own local/local.json (Chinese key names, as people write them) must still start, and follow its language
with tempfile.TemporaryDirectory() as d:
    d = pathlib.Path(d); shutil.copytree(HERE, d / "scripts", ignore=shutil.ignore_patterns("__pycache__")); shutil.copytree(HERE.parent / "data", d / "data")
    (d / "local").mkdir(); (d / "local" / "local.json").write_text(json.dumps({"语言": "zh", "高危档案": str(d / "nothing.json")}, ensure_ascii=False), encoding="utf-8")
    env = {k: v for k, v in CLEAN_ENV.items() if k != "PLOTREEL_NO_LOCAL"}
    r = subprocess.run([sys.executable, "pick.py", "--seconds", "60", "--type", "no-dialogue", "-n", "1"], capture_output=True, text=True, encoding="utf-8", cwd=d / "scripts", env=env)
    check("a local/local.json with Chinese keys is read at start-up, and its language is used", r.returncode == 0 and "片长" in r.stdout, r.stderr[-300:])
check("selftest never read the local config or carried an outside model command",
      CLEAN_ENV.get("PLOTREEL_NO_LOCAL") == "1" and not any(k.startswith("PLOTREEL_") and k != "PLOTREEL_NO_LOCAL" for k in CLEAN_ENV))

# ---------- editing: transitions, music and voiceover, snapping, timeline export, footage check, blind read of a cut (needs ffmpeg) ----------
def ed_make(path, video, seconds, tone=None, rate=24):
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-t", str(seconds), "-i", video + (":" if "=" in video else "=") + f"s=320x240:r={rate}"]
    if tone: cmd += ["-f", "lavfi", "-t", str(seconds), "-i", f"sine=frequency={tone}"]
    subprocess.run(cmd + ["-c:v", "libx264", "-pix_fmt", "yuv420p"] + (["-c:a", "aac", "-shortest"] if tone else []) + [str(path)], capture_output=True)
def ed_audio(path, expr, seconds):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-t", str(seconds), "-i", f"aevalsrc={expr}:s=44100", str(path)], capture_output=True)
def ed_yavg(video, at):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-ss", str(at), "-i", str(video), "-frames:v", "1", "-vf", "signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.findall(r"YAVG=([\d.]+)", r.stdout); return float(m[0]) if m else -1.0
def ed_power(samples, start, end, freq, rate=8000):
    """Goertzel: how strong one frequency is in a stretch of mono samples, in dB."""
    import math
    x = samples[int(start * rate):int(end * rate)]; k = 2 * math.cos(2 * math.pi * freq / rate); s1 = s2 = 0.0
    for v in x: s1, s2 = v + k * s1 - s2, s1
    return 10 * math.log10((s1 * s1 + s2 * s2 - k * s1 * s2) / max(len(x), 1) ** 2 + 1e-9)
def ed_seconds(tv):
    """FCPXML time ("3/2s", "4s") -> Fraction of a second."""
    from fractions import Fraction
    return Fraction(tv[:-1]) if tv and tv.endswith("s") else Fraction(0)
if HAS_FFMPEG:
    from common import decode_mono, duration as media_seconds
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        ed_make(tmp / "c1.mp4", "testsrc2", 8, 330); ed_make(tmp / "c2.mp4", "smptebars", 8); ed_make(tmp / "c3.mp4", "mandelbrot", 8, 880)
        shots = [{"shot_no": 1, "beat": "Setup", "start": 0, "end": 4, "cut_in": "opening", "footage": "c1.mp4", "in_point": 1},
                 {"shot_no": 2, "beat": "Setup", "start": 4, "end": 8, "cut_in": "dissolve", "footage": "c2.mp4", "in_point": 1},
                 {"shot_no": 3, "beat": "Turn", "start": 8, "end": 11, "cut_in": "black", "footage": "c3.mp4", "in_point": 0},
                 {"shot_no": 4, "beat": "End", "start": 11, "end": 15, "cut_in": "sound-leads", "footage": "c1.mp4", "in_point": 2}]
        ed_plan = {"seconds": 15, "skeleton": "C1", "idea": "A pattern turns into a fractal", "opening_question": "What will the pattern become?", "ending_answer": "It comes back to the start",
                   "shots": shots, "sound": []}
        pf = tmp / "plan.json"; write_json(pf, ed_plan)
        out = tmp / "rough.mp4"; r = run("roughcut.py", pf, "--out", out); length = media_seconds(out)
        check(f"roughcut: a dissolve, a dip to black and a J-cut keep the plan's length ({length:.2f} s of 15)", r.returncode == 0 and abs(length - 15) < 0.1 and "1 dissolve(s)" in r.stdout, r.stdout[-300:] + r.stderr[-300:])
        y_mid, y_left, y_right = ed_yavg(out, 4.0), ed_yavg(out, 3.0), ed_yavg(out, 5.0)
        check(f"roughcut: the dissolve mixes the two shots at the edit (brightness {y_left:.0f} / {y_mid:.0f} / {y_right:.0f})", min(y_left, y_right) - 3 < y_mid < max(y_left, y_right) + 3 and abs(y_mid - y_left) > 2 and abs(y_mid - y_right) > 2)
        y_black, y_after = ed_yavg(out, 8.0), ed_yavg(out, 9.5)
        check(f"roughcut: the dip to black goes dark at the edit (brightness {y_black:.0f}, then {y_after:.0f})", 0 <= y_black < 45 and y_after > 60)
        pcm = decode_mono(out)
        lead, before = ed_power(pcm, 10.6, 10.9, 330) - ed_power(pcm, 10.6, 10.9, 880), ed_power(pcm, 10.0, 10.3, 880) - ed_power(pcm, 10.0, 10.3, 330)
        check(f"roughcut: sound-leads starts the next shot's sound before its picture (330 Hz over 880 Hz at 10.6-10.9 s: {lead:.0f} dB; before: {before:.0f} dB)", lead > 20 and before > 20)
        jp = tmp / "jump.json"; write_json(jp, {"seconds": 8, "skeleton": "C1", "shots": [{"shot_no": 1, "beat": "Setup", "start": 0, "end": 4, "cut_in": "opening", "footage": "c1.mp4", "in_point": 0},
                                                                                     {"shot_no": 2, "beat": "End", "start": 4, "end": 8, "cut_in": "hard-cut", "footage": "c1.mp4", "in_point": 2}]})
        r = run("roughcut.py", jp, "--out", tmp / "jump.mp4", "--lang", "en")
        check("roughcut warns before you watch: two shots reusing the same seconds, and a cut that stays inside one take",
              r.returncode == 0 and "shot 2 uses 2.0–4.0 s of c1.mp4, which shot 1 already uses" in r.stdout and "the cut between shots 1 and 2 stays inside one take" in r.stdout, r.stdout[-500:])
        two = tmp / "two_shots.mp4"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-t", "4", "-i", "testsrc2=s=320x240:r=25", "-f", "lavfi", "-t", "4", "-i", "mandelbrot=s=320x240:r=25",
                        "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[v]", "-map", "[v]", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(two)], capture_output=True)
        sp = tmp / "source_cut.json"; write_json(sp, {"seconds": 8, "skeleton": "C1", "shots": [{"shot_no": 1, "beat": "Setup", "start": 0, "end": 4, "cut_in": "opening", "footage": str(two), "in_point": 2},
                                                                                              {"shot_no": 2, "beat": "End", "start": 4, "end": 8, "cut_in": "hard-cut", "footage": "c2.mp4", "in_point": 0}]})
        run("roughcut.py", sp, "--out", tmp / "source_cut.mp4"); r = run("verify.py", tmp / "source_cut.mp4", sp)
        check("verify on a cut-together film: an unplanned cut that comes from the source footage is named as such, with the shot and the source second",
              "coming from the footage itself" in r.stdout and "shot 1" in r.stdout and "4.0" in r.stdout, r.stdout[-500:])
        late = dict(ed_plan, shots=[dict(m, cut_in=c) for m, c in zip(shots, ["opening", "hard-cut", "dissolve", "hard-cut"])]); lf = tmp / "late.json"; write_json(lf, late)
        r = run("roughcut.py", lf, "--out", tmp / "late.mp4"); y_late = ed_yavg(tmp / "late.mp4", 8.0) if (tmp / "late.mp4").exists() else -1
        check("roughcut: a dissolve after a hard cut works (time bases match after concat) and keeps the length",
              r.returncode == 0 and abs(media_seconds(tmp / "late.mp4") - 15) < 0.1 and min(ed_yavg(tmp / "late.mp4", 7.0), ed_yavg(tmp / "late.mp4", 9.0)) - 3 < y_late < max(ed_yavg(tmp / "late.mp4", 7.0), ed_yavg(tmp / "late.mp4", 9.0)) + 3, r.stdout[-300:] + r.stderr[-400:])
        r = run("roughcut.py", pf, "--out", tmp / "hard.mp4", "--hard-cuts-only")
        check("roughcut --hard-cuts-only: no dip to black, same length", r.returncode == 0 and ed_yavg(tmp / "hard.mp4", 8.0) > 60 and abs(media_seconds(tmp / "hard.mp4") - 15) < 0.1 and "hard cuts only" in r.stdout, r.stdout[-300:])
        hard = dict(ed_plan, shots=[dict(m, cut_in="opening" if i == 0 else "hard-cut") for i, m in enumerate(shots)]); hf = tmp / "hard.json"; write_json(hf, hard)
        r = run("roughcut.py", hf, "--out", tmp / "plain.mp4"); check("roughcut: a plan with only hard cuts prints what it always did", r.returncode == 0 and "hard cuts only)" in r.stdout and "1 dissolve" not in r.stdout, r.stdout[-300:])
        # music bed: 1 kHz under a shot with sound (330 Hz) and a shot without
        ed_audio(tmp / "music.wav", "0.3*sin(2*PI*1000*t)", 10)
        two = dict(ed_plan, shots=[dict(shots[0], end=4), dict(shots[1], start=4, end=8, cut_in="hard-cut")], seconds=8); tf = tmp / "two.json"; write_json(tf, two)
        r = run("roughcut.py", tf, "--out", tmp / "music.mp4", "--music", tmp / "music.wav"); pcm = decode_mono(tmp / "music.mp4")
        under, alone = ed_power(pcm, 1.5, 2.5, 1000), ed_power(pcm, 5.5, 6.5, 1000)
        m = re.search(r"Measured after: (-?[\d.]+) LUFS", r.stdout); lufs = float(m[1]) if m else 0
        # changed on purpose: a steady clip sound (here a constant tone, like wind or traffic) no longer holds the music down
        check(f"roughcut --music: the bed is there, not ducked under steady clip sound ({alone - under:.1f} dB difference), the mix normalised ({lufs} LUFS)",
              r.returncode == 0 and abs(alone - under) <= 2 and alone > ed_power(pcm, 5.5, 6.5, 1700) + 30 and abs(lufs + 16) < 1 and "none found" in r.stdout, r.stdout[-400:] + r.stderr[-300:])
        cued = dict(two, sound=[{"seconds": 0, "music": "none"}, {"seconds": 2, "music": "in"}, {"seconds": 5, "music": "stop"}]); cf = tmp / "cued.json"; write_json(cf, cued)
        r = run("roughcut.py", cf, "--out", tmp / "cued.mp4", "--music", tmp / "music.wav"); pcm = decode_mono(tmp / "cued.mp4")
        check("roughcut --music: follows the plan's cues (silent before in at 2 s, stops at 5 s)",
              r.returncode == 0 and ed_power(pcm, 0.5, 1.5, 1000) < ed_power(pcm, 3.5, 4.0, 1000) - 30 and ed_power(pcm, 6.0, 7.0, 1000) < ed_power(pcm, 3.5, 4.0, 1000) - 30, r.stdout[-300:] + r.stderr[-300:])
        # voiceover and subtitles: the cut at 4 s moves to the sentence boundary at 4.2 s
        ed_audio(tmp / "voice.wav", "0.5*sin(2*PI*500*t)*(between(t\\,1\\,4.2)+between(t\\,6\\,9)+between(t\\,11.4\\,13.5))", 15)
        (tmp / "voice.srt").write_text("1\n00:00:01,000 --> 00:00:02,500\nHere is the first\n\n2\n00:00:02,500 --> 00:00:04,200\nsentence.\n\n3\n00:00:06,000 --> 00:00:09,000\nA second one.\n\n"
                                       "4\n00:00:11,400 --> 00:00:13,500\nAnd the last.\n", encoding="utf-8")
        out = tmp / "voice.mp4"; r = run("roughcut.py", pf, "--out", out, "--voice", tmp / "voice.wav", "--subs", tmp / "voice.srt", "--snap-to-subs"); snapped = read_json(tmp / "voice_plan.json")
        s2 = (snapped.get("shots") or [{}, {}])[1]
        check("roughcut --snap-to-subs: a cut moves to the nearest sentence boundary, is reported, and the moved plan is written",
              r.returncode == 0 and "cut before shot 2: 4.00 s -> 4.20 s" in r.stdout and s2.get("start") == 4.2 and s2.get("in_point") == 1.2 and abs(media_seconds(out) - 15) < 0.1, r.stdout[-400:] + r.stderr[-300:])
        check("roughcut --snap-to-subs: a run-on cue is not a sentence end (2.5 s is not a boundary)", "-> 2.50" not in r.stdout)
        # cut on the beat: clicks at 0.6 + 0.7 k s (85.7 BPM); the cut at 4 s moves to 4.1 s, the one at 11 s to 11.1 s, and (changed on purpose:
        # beats now reach half a beat, 0.35 s) the one at 8 s to 8.3 s
        ed_audio(tmp / "clicks.wav", "0.6*sin(2*PI*1000*t)*lt(mod(t+0.1\\,0.7)\\,0.03)", 16)
        r = run("roughcut.py", hf, "--out", tmp / "beats.mp4", "--music", tmp / "clicks.wav", "--snap-to-beats")
        check("roughcut --snap-to-beats: the tempo is found (85.7 BPM), cuts move onto the clicks of a click track and the limits are stated",
              r.returncode == 0 and "Tempo: 85.7 BPM" in r.stdout and "4.00 s -> 4.10 s" in r.stdout and "11.00 s -> 11.10 s" in r.stdout and "8.00 s -> 8.30 s" in r.stdout
              and "does not know bars" in r.stdout, r.stdout[-400:] + r.stderr[-300:])
        r = run("roughcut.py", hf, "--out", tmp / "x.mp4", "--snap-to-beats"); check("roughcut --snap-to-beats without --music gets a plain message", r.returncode != 0 and "Traceback" not in r.stderr)
        # beat tracking: an odd tempo, beatless sounds, and (only if the machine has a music file) a click under real music
        from common import track_beats
        ed_audio(tmp / "click97.wav", "0.6*sin(2*PI*1000*t)*lt(mod(t-0.23\\,60/97)\\,0.03)*gte(t\\,0.23)", 30)
        bt = track_beats(tmp / "click97.wav"); per = 60 / 97
        off = [abs(b - (0.23 + round((b - 0.23) / per) * per)) for b in bt["beats"] if b > 0.5]
        check(f"beats: a click track at 97 BPM is found ({bt['bpm']} BPM, confidence {bt['confidence']}), every beat within 15 ms of a click",
              abs(bt["bpm"] - 97) < 0.5 and bt["steady"] and len(off) > 40 and max(off) < 0.015, str({k: v for k, v in bt.items() if k != "beats"}) + f" {max(off or [1]):.3f}")
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-t", "20", "-i", "anoisesrc=color=pink:amplitude=0.3:seed=7", str(tmp / "pink.wav")], capture_output=True)
        ed_audio(tmp / "pad.wav", "0.15*sin(2*PI*220*t)+0.12*sin(2*PI*277.2*t)+0.1*sin(2*PI*329.6*t)+0.05*sin(2*PI*440.7*t)", 20)
        pink, pad = track_beats(tmp / "pink.wav"), track_beats(tmp / "pad.wav")
        check(f"beats: pink noise and a sustained chord have no steady pulse (confidence {pink['confidence']} and {pad['confidence']})", not pink["steady"] and not pad["steady"] and not pink["beats"])
        r = run("roughcut.py", hf, "--out", tmp / "noise.mp4", "--music", tmp / "pink.wav", "--snap-to-beats")
        check("roughcut --snap-to-beats on beatless music: says there is no steady pulse and moves nothing",
              r.returncode == 0 and "no steady pulse" in r.stdout and " -> " not in r.stdout and not (tmp / "noise_plan.json").exists(), r.stdout[-400:] + r.stderr[-300:])
        real = os.environ.get("MUSIC_FOR_SELFTEST")      # optional: a real song on this machine; CI has none and skips this check
        if real and pathlib.Path(real).is_file():
            ed_audio(tmp / "click97l.wav", "0.7*sin(2*PI*1000*t)*lt(mod(t-0.23\\,60/97)\\,0.03)*gte(t\\,0.23)", 60)
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-t", "60", "-i", real, "-i", str(tmp / "click97l.wav"), "-filter_complex",
                            "[0:a]aresample=44100,pan=mono|c0=0.5*c0+0.5*c1[m];[m][1:a]amix=inputs=2:normalize=0:duration=first", str(tmp / "under.wav")], capture_output=True)
            bt = track_beats(tmp / "under.wav"); off = [abs(b - (0.23 + round((b - 0.23) / per) * per)) for b in bt["beats"] if 1 < b < 59]
            check(f"beats: a 97 BPM click under real music is recovered ({bt['bpm']} BPM, {sum(x < 0.03 for x in off)}/{len(off)} beats within 30 ms)",
                  abs(bt["bpm"] - 97) < 1 and off and sum(x < 0.03 for x in off) >= 0.9 * len(off), str({k: v for k, v in bt.items() if k != "beats"}))
        else: print("  skip  beats under real music (set MUSIC_FOR_SELFTEST to a song file to run it)")
        # ducking under the voiceover: sidechain compression, depth near --duck-db, a gradual release, nothing before the voice
        ed_make(tmp / "mute.mp4", "smptebars", 8)
        mute = dict(two, shots=[dict(m, footage="mute.mp4") for m in two["shots"]]); mf = tmp / "mute.json"; write_json(mf, mute)
        ed_audio(tmp / "vo500.wav", "0.5*sin(2*PI*500*t)*between(t\\,2\\,4)", 8)      # the music fades in over 0-1 s and out over 6-8 s
        r = run("roughcut.py", mf, "--out", tmp / "duckv.mp4", "--music", tmp / "music.wav", "--voice", tmp / "vo500.wav"); pcm = decode_mono(tmp / "duckv.mp4")
        lv = lambda a, b: ed_power(pcm, a, b, 1000)
        depth, before = lv(5.2, 5.9) - lv(2.6, 3.8), lv(5.2, 5.9) - lv(1.2, 1.8)
        rel = [lv(4.0 + 0.05 * k, 4.05 + 0.05 * k) for k in range(16)]      # the 0.8 s after the voice stops, in 50 ms steps
        steps = max(abs(b - a) for a, b in zip(rel, rel[1:]))
        check(f"roughcut --voice: the music dips {depth:.1f} dB under the voice (sidechain, at most --duck-db 12), {before:.1f} dB before it",
              r.returncode == 0 and 9 <= depth <= 12.5 and abs(before) < 1.5 and "sidechain" in r.stdout, r.stdout[-400:] + r.stderr[-300:])
        check(f"roughcut --voice: the music comes back gradually (largest 50 ms step {steps:.1f} dB of {depth:.1f})", 0 < steps < 0.6 * depth and rel[0] < rel[-1] - 6)
        # ducking under clip sound that stands out: bursts (like lines of dialogue) over a quiet bed are ducked under, with ramps
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-t", "8", "-i", "testsrc2=s=320x240:r=24", "-f", "lavfi", "-t", "8", "-i",
                        "aevalsrc=0.01*sin(2*PI*200*t)+0.5*sin(2*PI*330*t)*lt(mod(t\\,4)\\,1):s=44100", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(tmp / "burst.mp4")], capture_output=True)
        bp = dict(two, shots=[dict(two["shots"][0], footage="burst.mp4"), two["shots"][1]]); bf = tmp / "burst.json"; write_json(bf, bp)
        r = run("roughcut.py", bf, "--out", tmp / "duckc.mp4", "--music", tmp / "music.wav"); pcm = decode_mono(tmp / "duckc.mp4")
        depth = lv(1.2, 2.2) - lv(3.3, 3.8)      # burst in footage 4-5 s = film 3-4 s (in point 1)
        fall = [lv(2.4 + 0.02 * k, 2.42 + 0.02 * k) for k in range(29)]; steps      # stop before 3 s: the 330 Hz burst's overtones blur 1 kHz = max(abs(b - a) for a, b in zip(fall, fall[1:]))
        check(f"roughcut --music: ducked {depth:.1f} dB under clip sound that stands out from its background, with a ramp (largest 20 ms step {steps:.1f} dB)",
              r.returncode == 0 and 9 <= depth <= 13 and steps < 4 and "1 stretch(es)" in r.stdout, r.stdout[-400:] + r.stderr[-300:])
        # timeline export
        r = run("export.py", pf, "--out", tmp / "timeline"); fx, ed = tmp / "timeline.fcpxml", tmp / "timeline.edl"
        try: root = __import__("xml.etree.ElementTree", fromlist=["x"]).parse(fx).getroot()
        except Exception as e: root = None; print("    (FCPXML does not parse:", e, ")")
        ok = root is not None and root.tag == "fcpxml" and root.get("version") == "1.8" and all(root.find(x) is not None for x in ("resources/format", "resources/asset", "resources/effect", "library/event/project/sequence/spine"))
        check("export: the FCPXML parses and has the elements the 1.8 DTD requires", r.returncode == 0 and ok, r.stdout[-300:] + r.stderr[-300:])
        if ok:
            seq = root.find("library/event/project/sequence"); spine = seq.find("spine"); fr = {f.get("id"): f.get("frameDuration") for f in root.iter("format")}
            items = [x for x in spine if x.tag in ("asset-clip", "gap")]
            ends = [ed_seconds(x.get("offset")) + ed_seconds(x.get("duration")) for x in items]
            contiguous = all(ed_seconds(b.get("offset")) == e for b, e in zip(items[1:], ends))
            check("export FCPXML: clips and gaps lie end to end and add up to the sequence (15 s)", contiguous and ends[-1] == ed_seconds(seq.get("duration")) == 15, str([(x.get("offset"), x.get("duration")) for x in items]))
            urls = [a.get("src") for a in root.iter("asset")]; from urllib.parse import urlparse; from urllib.request import url2pathname
            check("export FCPXML: media are absolute file URLs that exist; 3 transitions (1 dissolve, 2 for the dip); a marker per beat; a split edit for sound-leads",
                  all(u.startswith("file:///") and pathlib.Path(url2pathname(urlparse(u).path)).exists() for u in urls) and len(spine.findall("transition")) == 3
                  and [m.get("value") for m in spine.iter("marker")] == ["Setup", "Turn", "End"] and any(x.get("audioStart") for x in spine.findall("asset-clip")), str(urls))
        edl = ed.read_text(encoding="utf-8") if ed.exists() else ""
        events = [l for l in edl.splitlines() if re.match(r"^\d{3}  ", l)]
        cmx = re.compile(r"^\d{3}  [A-Z0-9]{1,8} {0,7} (V|AA|AA/V) {0,4} (C   |D   ) (   |\d{3}) (\d\d:\d\d:\d\d:\d\d ){3}\d\d:\d\d:\d\d:\d\d$")
        check("export EDL: title, FCM, and every event line in CMX3600 columns (event, reel, track, transition, duration, 4 timecodes)",
              edl.startswith("TITLE: ") and "FCM: NON-DROP FRAME" in edl and events and all(cmx.match(l) and len(l) == 76 for l in events), "\n".join(l for l in events if not cmx.match(l) or len(l) != 76)[:300])
        video = [l for l in events if l[14:19].strip() == "V"]
        check("export EDL: a D 012 dissolve, a dip through BL, the last picture event ending at 00:00:15:00, clip names for relinking",
              any(" D    012 " in l for l in video) and any(l[5:13].strip() == "BL" for l in video) and video[-1].endswith("00:00:15:00") and "* FROM CLIP NAME: c1.mp4" in edl, edl[:600])
        # footage check: black 3-4.5 s and a frozen grey 4.5-6.5 s injected into a clip
        fdir = tmp / "clips"; fdir.mkdir()
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-t", "3", "-i", "testsrc2=s=320x240:r=25", "-f", "lavfi", "-t", "1.5", "-i", "color=c=black:s=320x240:r=25",
                        "-f", "lavfi", "-t", "2", "-i", "color=c=gray:s=320x240:r=25", "-f", "lavfi", "-t", "3", "-i", "mandelbrot=s=320x240:r=25",
                        "-filter_complex", "[0:v][1:v][2:v][3:v]concat=n=4:v=1:a=0[v]", "-map", "[v]", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(fdir / "flawed.mp4")], capture_output=True)
        r = run("footage.py", fdir, "--out", tmp / "health", "--exclude-frozen"); fj = read_json(tmp / "health" / "footage.json"); c = (fj.get("footage") or [{}])[0]
        near = lambda ranges, s, e: any(abs(x - s) < 0.3 and abs(y - e) < 0.3 for x, y in ranges or [])
        check("footage --exclude-frozen: finds the injected black and the freeze, and leaves them out of the usable ranges",
              r.returncode == 0 and near(c.get("black_stretches"), 3, 4.5) and near(c.get("frozen_stretches"), 4.5, 6.5) and near(c.get("usable_ranges"), 0, 3) and near(c.get("usable_ranges"), 6.5, 9.5)
              and c.get("has_audio") is False and (tmp / "health" / "footage_report.txt").exists(), r.stdout[-400:] + r.stderr[-300:])
        r = run("footage.py", fdir, "--out", tmp / "health_default"); dc = ((read_json(tmp / "health_default" / "footage.json") or {}).get("footage") or [{}])[0]
        check("footage by default: the freeze is listed but stays usable (a still shot looks the same), with a note; black is still left out",
              r.returncode == 0 and near(dc.get("frozen_stretches"), 4.5, 6.5) and near(dc.get("usable_ranges"), 0, 3) and any(x <= 4.6 and y >= 6.4 for x, y in dc.get("usable_ranges") or []) and "--exclude-frozen" in r.stdout, r.stdout[-400:])
        # fit --health: usable ranges go into the question, and chosen stretches are kept inside them
        fh = tmp / "fit_health"; r = run("fit.py", "--footage", fdir, "--out", fh, "--seconds", "15", "--health", tmp / "health" / "footage.json")
        hp = (fh / "prompt.txt").read_text(encoding="utf-8") if (fh / "prompt.txt").exists() else ""
        check("fit --health: each clip's usable stretches and the extra rule are in the question", r.returncode == 2 and re.search(r"\(usable: 0–3 s, 6\.5\d?–9\.5\d? s\)", hp) and "Extra rule" in hp, hp[:600] + r.stderr[-300:])
        hans = tmp / "health_answer.json"; write_json(hans, {"footage": [{"no": 1, "seen": "pattern", "shot_size": "full"}], "types": ["no-dialogue"], "seconds": 8, "feeling": "x", "story_in_one_line": "one flawed clip",
                            "candidates": [candidate("C1", [{"name": QI, "use": [{"footage": 1, "in": 0, "out": 2}], "content": "a", "origin": "in-footage"},
                                                            {"name": CHENG, "use": [{"footage": 1, "in": 3.2, "out": 5.2}], "content": "b", "origin": "in-footage"},
                                                            {"name": ZHUAN, "use": [{"footage": 1, "in": 5.5, "out": 7.5}], "content": "c", "origin": "in-footage"},
                                                            {"name": HE, "use": [{"footage": 1, "in": 7, "out": 9}], "content": "d", "origin": "in-footage"}])]})
        r = run("fit.py", "--footage", fdir, "--out", fh, "--seconds", "15", "--health", tmp / "health" / "footage.json", "--answer", hans); hplan = read_json(fh / "plan_A.json") or {"shots": []}
        inside = all(any(x - 0.01 <= m["in_point"] and m["out_point"] <= y + 0.01 for x, y in c.get("usable_ranges") or []) for m in hplan["shots"])
        check("fit --health: stretches over black or frozen footage are moved into a usable range, and each move is printed",
              r.returncode == 0 and len(hplan["shots"]) == 4 and inside and r.stdout.count("moved from") == 2, r.stdout[-600:] + r.stderr[-300:])
        r = run("fit.py", "--idea", "x", "--out", fh, "--health", tmp / "health" / "footage.json"); check("fit --health without --footage is refused", r.returncode != 0 and "--footage" in r.stderr, r.stderr[-200:])
        # blind read of the cut
        frames = tmp / "frames"; r = run("verify.py", tmp / "rough.mp4", pf, "--frames", frames)
        prompt = (frames / "prompt.txt").read_text(encoding="utf-8") if (frames / "prompt.txt").exists() else ""
        check("verify --frames: frames at the beats, a question for a reader without the plan's intent, next step said",
              r.returncode == 2 and len(list(frames.glob("*.jpg"))) == 5 and "per_frame" in prompt and "What will the pattern become" not in prompt and "--answer" in r.stdout, r.stdout[-300:] + r.stderr[-300:])
        reader = {"per_frame": [], "first_three_seconds": "colour test pattern", "question_after_three_seconds": "what is this", "turns": "it goes black, then a fractal", "ending": "the pattern again",
                  "story_in_one_sentence": "a test pattern becomes a fractal and back", "feeling_after": "cannot tell", "confusing_parts": []}
        ans = tmp / "reader.json"; write_json(ans, reader)
        r = run("verify.py", tmp / "rough.mp4", pf, "--frames", frames, "--answer", ans)
        check("verify --answer: prints the judge's question with the plan's intent (hook, ending, story: 3 items without a beat sheet)",
              r.returncode == 2 and "What will the pattern become" in r.stdout and "--judge" in r.stderr and len(re.findall(r"^\d+\. ", r.stdout, re.M)) == 3, r.stdout[-300:] + r.stderr[-300:])
        bsheet = tmp / "bsheet.json"; write_json(bsheet, {"beats": [{"name": n, "should_achieve": f"{n} does its job"} for n in ("Setup", "Turn", "End")]})
        r = run("verify.py", tmp / "rough.mp4", pf, "--frames", frames, "--answer", ans, "--sheet", bsheet)
        n_items = len(re.findall(r"^\d+\. ", r.stdout, re.M)); judge = tmp / "verdict.json"
        check("verify --answer --sheet: each beat's should_achieve becomes an item", n_items == 6 and "Turn does its job" in r.stdout, r.stdout[-300:])
        write_json(judge, [{"item": f"item {i}", "matches": True, "difference": ""} for i in range(n_items)])
        r = run("verify.py", tmp / "rough.mp4", pf, "--frames", frames, "--answer", ans, "--sheet", bsheet, "--judge", judge); ok_all = r.returncode == 0 and "matches" in r.stdout
        write_json(judge, [{"item": f"item {i}", "matches": i != 1, "difference": "no" if i == 1 else ""} for i in range(n_items)])
        r = run("verify.py", tmp / "rough.mp4", pf, "--frames", frames, "--answer", ans, "--sheet", bsheet, "--judge", judge)
        check(f"verify --judge: {n_items} items all matching pass, one mismatch fails", ok_all and r.returncode == 1 and "no match" in r.stdout, r.stdout[-300:])
        # Chinese mode
        r = run("roughcut.py", pf, "--out", tmp / "zh.mp4", "--lang", "zh"); check("zh: roughcut with transitions reports in Chinese", r.returncode == 0 and "粗剪已出" in r.stdout and "叠化" in r.stdout, r.stdout[-200:])
        r = run("roughcut.py", tf, "--out", tmp / "zh_music.mp4", "--music", tmp / "music.wav", "--lang", "zh"); check("zh: roughcut --music reports loudness in Chinese", r.returncode == 0 and "响度" in r.stdout, r.stdout[-200:] + r.stderr[-200:])
        r = run("roughcut.py", hf, "--out", tmp / "zh_beats.mp4", "--music", tmp / "clicks.wav", "--snap-to-beats", "--lang", "zh"); check("zh: roughcut --snap-to-beats in Chinese", r.returncode == 0 and "第 2 镜前的切点" in r.stdout, r.stdout[-200:])
        r = run("export.py", pf, "--out", tmp / "zh_tl", "--lang", "zh"); check("zh: export in Chinese", r.returncode == 0 and "时间线已出" in r.stdout and (tmp / "zh_tl.edl").exists(), r.stdout[-200:] + r.stderr[-200:])
        r = run("footage.py", fdir, "--out", tmp / "zh_health", "--lang", "zh"); zj = read_json(tmp / "zh_health" / "素材体检.json")
        check("zh: footage writes Chinese keys and a Chinese report", r.returncode == 0 and "黑屏段" in ((zj.get("素材") or [{}])[0]) and "能用的段" in r.stdout, r.stdout[-200:] + r.stderr[-200:])
        zh_plan = tmp / "zh_plan.json"; write_json(zh_plan, {"秒": 15, "骨架": "C1", "镜头": [{"镜号": m["shot_no"], "拍": m["beat"], "起": m["start"], "止": m["end"], "进切法": {"opening": "开场", "dissolve": "叠化", "black": "黑场", "sound-leads": "声音先入"}[m["cut_in"]],
                                                                                     "素材": m["footage"], "入点": m["in_point"]} for m in shots]})
        r = run("roughcut.py", zh_plan, "--out", tmp / "zh2.mp4"); check("cross-language: a Chinese-keyed plan with 叠化 / 黑场 / 声音先入 gets the same transitions", r.returncode == 0 and "1 dissolve(s)" in r.stdout and "1 J-cut" in r.stdout, r.stdout[-300:] + r.stderr[-200:])
        r = run("verify.py", tmp / "rough.mp4", pf, "--frames", tmp / "zh_frames", "--lang", "zh"); check("zh: verify --frames writes a Chinese question (题.txt)", r.returncode == 2 and (tmp / "zh_frames" / "题.txt").exists() and "每图" in (tmp / "zh_frames" / "题.txt").read_text(encoding="utf-8"), r.stdout[-200:])
else: print("  skip  editing (no ffmpeg)")

# ---------- narration timed from a recording, narration -> plan, teardown --narration without subtitles (synthetic voice: tone bursts) ----------
def tone_voice(path, bursts, length, noise=0.003):
    """A stand-in for a recorded voice: a 330 Hz tone during each (start, end) burst, faint pink noise everywhere."""
    gate = "+".join(f"between(t,{s},{e})" for s, e in bursts)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-t", str(length), "-i", f"aevalsrc='0.4*sin(2*PI*330*t)*({gate})':s=16000",
                    "-f", "lavfi", "-t", str(length), "-i", f"anoisesrc=color=pink:seed=7:amplitude={noise}:r=16000",
                    "-filter_complex", "[0:a][1:a]amix=inputs=2:duration=first:normalize=0", "-c:a", "pcm_s16le", str(path)], capture_output=True)
# five lines, 0.4 s between lines, 0.15 s pauses at the commas inside line 2; (start, end) of each line's speech is the ground truth
VOICE_LINES = [(0.5, 2.9), (3.3, 5.9), (6.3, 7.3), (7.7, 10.3), (10.7, 13.5)]; VOICE_LENGTH = 14.3
VOICE_BURSTS = [(0.5, 2.9), (3.3, 4.3), (4.45, 4.95), (5.1, 5.9), (6.3, 7.3), (7.7, 10.3), (10.7, 13.5)]
def voice_sheet(lang="en"):
    texts = (["Every one of us looks up at night.", "The Moon is leaving, slowly, every year.", "Lasers measure it.", "It drifts four centimetres further away from us.",
              "So go and see an eclipse while you still can."] if lang == "en" else
             ["我们每个人夜里都会抬头看", "月亮在离开，很慢，每年都走", "激光量它", "它每年往外飘四厘米远一点点", "所以趁现在还能看去看一次日食"])
    beats = ["And", "And", "But", "But", "Therefore"]; shows = ["The Moon over a dark field", "", "A laser leaves a dome", "A laser leaves a dome", "An eclipse map"]
    lines = [{"id": f"L{k + 1}", "beat": beats[k], "text": texts[k], "opens": "What is the Moon taking with it?" if k == 0 else "", "answers": "L1" if k == 4 else "", "shows": shows[k], "pause_after": 0}
             for k in range(5)]
    return {"idea": "The Moon is leaving", "seconds": 14, "skeleton": "F7", "skeleton_name": "ABT", "language": lang, "rate": 2.5 if lang == "en" else 5.2, "lines": lines}
def off(d, k): return max(abs(d["lines"][k]["start"] - VOICE_LINES[k][0]), abs(d["lines"][k]["end"] - VOICE_LINES[k][1]))
if HAS_FFMPEG:
    from common import read_srt_cues, probe_media, to_lang
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp); voice = tmp / "voice.wav"; tone_voice(voice, VOICE_BURSTS, VOICE_LENGTH)
        lf = tmp / "lines.json"; write_json(lf, voice_sheet())
        r = run("narrate.py", lf, "--recording", voice); d = read_json(lf); worst = max(off(d, k) for k in range(5)) if all("start" in x for x in d.get("lines", [])) else 99
        check(f"narrate --recording (pauses): five lines cut at the right pauses, the commas inside line 2 skipped (worst boundary {worst:.2f} s < 0.15)",
              r.returncode == 0 and worst < 0.15 and "4 of 4 boundaries are clear" in r.stdout and d["recording"]["timed_by"] == "pauses", r.stdout[-500:] + r.stderr[-300:])
        units = sum(len(x["text"].split()) for x in voice_sheet()["lines"]); want = units / sum(e - s for s, e in VOICE_LINES)
        check(f"narrate --recording: the measured rate ({d.get('recording', {}).get('rate')}) is the words over the speaking time ({want:.2f}), and the --rate to use is printed",
              abs(d.get("recording", {}).get("rate", 0) - want) < 0.05 * want and "--rate " in r.stdout and "spoken_seconds" in d["lines"][0], r.stdout[-300:])
        check("narrate --recording: the check is printed on the recorded timings", "timed from the recording voice.wav" in r.stdout and "Recorded length within 10%" in r.stdout and "All passed" in r.stdout, r.stdout[-400:])
        r = run("narrate.py", lf, "--check"); check("narrate --check after --recording uses the recorded timings", r.returncode == 0 and "L5 10.7–13.5 s" in r.stdout, r.stdout[-400:])
        stale = read_json(lf); stale["lines"][2]["text"] = "Lasers measure it every night."; write_json(tmp / "stale.json", stale)
        r = run("narrate.py", tmp / "stale.json", "--check"); check("narrate --check: text changed after the recording -> says so and goes back to estimates", "Text changed since" in r.stdout and "L5 10.7–13.5 s" not in r.stdout, r.stdout[-300:])
        # a recording with too few pauses for the lines: placed by text length and flagged
        run_on = tmp / "run_on.wav"; tone_voice(run_on, [(0.5, 2.9), (3.3, 7.3), (7.7, 10.3), (10.7, 13.5)], VOICE_LENGTH)
        g = tmp / "run_on.json"; write_json(g, voice_sheet()); r = run("narrate.py", g, "--recording", run_on)
        check("narrate --recording: lines run together with no pause between them are split by text length and listed as uncertain",
              "Fewer pauses (3) than boundaries (4)" in r.stdout and "uncertain: L2 | L3" in r.stdout and "no pause there" in r.stdout, r.stdout[-400:])
        # subtitles: line 2 split over two cues, lines 3 and 4 in one cue, one cue not in the narration
        srt = tmp / "voice.srt"
        srt.write_text("1\n00:00:00,500 --> 00:00:02,900\nEvery one of us looks up at night.\n\n2\n00:00:03,300 --> 00:00:04,300\nThe Moon is leaving,\n\n3\n00:00:04,450 --> 00:00:05,900\nslowly, every year.\n\n"
                       "4\n00:00:06,300 --> 00:00:10,300\nLasers measure it. It drifts four centimetres further away from us.\n\n5\n00:00:10,700 --> 00:00:13,500\nSo go and see an eclipse while you still can.\n\n"
                       "6\n00:00:13,600 --> 00:00:14,200\nThanks for watching\n", encoding="utf-8")
        s = tmp / "subs.json"; write_json(s, voice_sheet()); r = run("narrate.py", s, "--recording", voice, "--subs", srt); d = read_json(s)
        worst = max(off(d, k) for k in range(5)) if all("start" in x for x in d.get("lines", [])) else 99
        check(f"narrate --recording --subs: split and merged cues matched by text, the boundary inside a cue moved to the pause (worst {worst:.2f} s), the extra cue listed",
              r.returncode == 0 and worst < 0.15 and "Thanks for watching" in r.stdout and "L3, L4" in r.stdout and d["recording"]["timed_by"] == "subtitles", r.stdout[-500:] + r.stderr[-200:])
        # keeping a rate and using it again
        env = dict(CLEAN_ENV, PLOTREEL_LOCAL_FILE=str(tmp / "local.json"))
        r = subprocess.run([sys.executable, "narrate.py", str(lf), "--recording", str(voice), "--save-rate", "tone"], capture_output=True, text=True, cwd=HERE, env=env)
        kept = read_json(tmp / "local.json").get("speech_rates", {}).get("tone", {})
        re_t = tmp / "retime.json"; write_json(re_t, voice_sheet())
        r2 = subprocess.run([sys.executable, "narrate.py", str(re_t), "--voice-name", "tone"], capture_output=True, text=True, cwd=HERE, env=env)
        r3 = subprocess.run([sys.executable, "narrate.py", str(re_t), "--voice-name", "nobody"], capture_output=True, text=True, cwd=HERE, env=env)
        check("narrate --save-rate keeps the rate in the local file; --voice-name re-times at it; an unknown name gets a plain message",
              r.returncode == 0 and kept.get("language") == "en" and kept.get("rate") == read_json(lf)["recording"]["rate"] and read_json(re_t).get("rate") == kept.get("rate")
              and r3.returncode != 0 and "tone" in r3.stderr and "Traceback" not in r3.stderr, r.stdout[-200:] + r2.stderr[-200:] + r3.stderr[-200:])
        # narration -> plan, SRT, rough cut, timeline
        clips = tmp / "clips"; clips.mkdir()
        for name, src in (("01.mp4", "testsrc2"), ("L3.mp4", "smptebars"), ("shot3.mp4", "mandelbrot"), ("notes.mp4", "testsrc")):
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-t", "8", "-i", f"{src}=s=320x240:r=24", "-f", "lavfi", "-t", "8", "-i", "sine=frequency=550",
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(clips / name)], capture_output=True)
        plan = tmp / "plan.json"; r = run("narrate.py", lf, "--plan", plan, "--footage", clips); pl = read_json(plan); shots = pl.get("shots") or []
        check("narrate --plan: one shot per run of lines showing the same thing in a beat, cut where its first line starts, timed from the recording",
              r.returncode == 0 and [x["line_ids"] for x in shots] == [["L1", "L2"], ["L3", "L4"], ["L5"]] and abs(shots[1]["start"] - 6.3) < 0.15 and abs(shots[2]["start"] - 10.7) < 0.15
              and shots[0]["start"] == 0 and abs(shots[-1]["end"] - VOICE_LENGTH) < 0.05 and pl["timed_by"] == "recording" and [x["cut_in"] for x in shots] == ["opening", "hard-cut", "hard-cut"], r.stdout[-400:] + r.stderr[-300:])
        check("narrate --plan --footage: clips named after a shot number or a line id are laid in, others listed as unused",
              all(x["footage"] and x["in_point"] == 0 for x in shots) and "notes.mp4" in r.stdout and "roughcut.py" in r.stdout, r.stdout[-400:])
        cues = read_srt_cues(plan.with_suffix(".srt")) if plan.with_suffix(".srt").exists() else []
        check("narrate --plan writes the narration as an SRT, one cue per line at the recorded times", len(cues) == 5 and abs(cues[2][0] - 6.3) < 0.15 and cues[4][2].startswith("So go and see"), str(cues)[:300])
        r = run("roughcut.py", plan, "--out", tmp / "rough.mp4", "--voice", voice, "--subs", plan.with_suffix(".srt"), "--snap-to-subs")
        check("roughcut accepts the narration plan with --voice --subs --snap-to-subs", r.returncode == 0 and (tmp / "rough.mp4").exists() and abs(probe_media(tmp / "rough.mp4")["seconds"] - VOICE_LENGTH) < 0.2, r.stdout[-300:] + r.stderr[-300:])
        r = run("export.py", plan, "--out", tmp / "tl"); check("export accepts the narration plan", r.returncode == 0 and (tmp / "tl.fcpxml").exists() and (tmp / "tl.edl").exists(), r.stdout[-300:] + r.stderr[-300:])
        r = run("verify.py", tmp / "rough.mp4", plan); check("verify reads the narration plan (its beats, from the shots)", "Therefore" in r.stdout and "Traceback" not in r.stderr, r.stdout[-300:] + r.stderr[-300:])
        bare = tmp / "bare.json"; r = run("narrate.py", lf, "--plan", bare); r2 = run("roughcut.py", bare, "--out", tmp / "x.mp4")
        check("narrate --plan without footage: says which shots need it; roughcut then names them plainly",
              r.returncode == 0 and "3 shot(s) still without footage" in r.stdout and r2.returncode != 0 and "Traceback" not in r2.stderr, r.stdout[-300:] + r2.stderr[-200:])
        fmap = tmp / "map.json"; write_json(fmap, {"L3": {"footage": "clips/L3.mp4", "in_point": 1.5}, "an eclipse map": "clips/shot3.mp4"})
        r = run("narrate.py", lf, "--plan", tmp / "mapped.json", "--footage-map", fmap); ms = read_json(tmp / "mapped.json").get("shots") or []
        check("narrate --plan --footage-map: by line id (with an in point) or by \"shows\" text; relative paths from the map's folder",
              r.returncode == 0 and not ms[0]["footage"] and ms[1]["in_point"] == 1.5 and ms[1]["footage"].endswith("L3.mp4") and ms[2]["footage"].endswith("shot3.mp4") and "1 shot(s) still without footage" in r.stdout, r.stdout[-300:])
        est = tmp / "est.json"; write_json(est, voice_sheet()); r = run("narrate.py", est, "--plan", tmp / "est_plan.json")
        check("narrate --plan on a sheet never recorded: estimated timings, with a warning", r.returncode == 0 and "timings are estimates" in r.stdout and read_json(tmp / "est_plan.json").get("timed_by") == "estimate", r.stdout[-300:])
        r = run("narrate.py", lf, "--footage", clips); check("narrate --footage without --plan gets a plain message", r.returncode != 0 and "--plan" in r.stderr and "Traceback" not in r.stderr, r.stderr[-200:])
        # teardown --narration without subtitles
        vid = tmp / "vo.mp4"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-t", str(VOICE_LENGTH), "-i", "testsrc2=s=320x240:r=24", "-i", str(voice), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(vid)], capture_output=True)
        r = run("teardown.py", vid, "--out", tmp / "td.json", "--narration", "--cuts-only"); n = read_json(tmp / "td.json").get("narration") or {}
        check("teardown --narration without --subs: phrases from the sound (the 0.15 s comma pauses do not split one), pauses over 0.5 s, share of time speaking; says phrases are not sentences",
              r.returncode == 0 and n.get("phrase_count") == 5 and n.get("pauses") == [] and 0.7 < n.get("speaking_ratio", 0) < 0.85 and "not sentences" in r.stdout and "needs the text" in r.stdout, r.stdout[-400:] + r.stderr[-200:])
        # Chinese mode
        zf = tmp / "zh_lines.json"; zs = voice_sheet("zh"); write_json(zf, to_lang(zs, "zh"))
        r = run("narrate.py", zf, "--录音", voice, "--lang", "zh"); z = read_json(zf); zl = z.get("口播句") or []
        check("zh: narrate --录音 prints in Chinese, writes 起 / 止 / 实说秒 and 录音, cuts at the right pauses",
              r.returncode == 0 and "按录音 voice.wav 的停顿定时" in r.stdout and "每秒说" in r.stdout and all("实说秒" in x for x in zl) and "录音" in z
              and max(abs(x["起"] - VOICE_LINES[k][0]) for k, x in enumerate(zl)) < 0.15, r.stdout[-400:] + r.stderr[-200:])
        zp = tmp / "zh_plan.json"; r = run("narrate.py", zf, "--出制作单", zp, "--素材", clips, "--lang", "zh"); zpl = read_json(zp)
        check("zh: narrate --出制作单 writes a Chinese-keyed plan and a subtitle file", r.returncode == 0 and "镜头" in zpl and "制作单已写到" in r.stdout and zp.with_suffix(".srt").exists(), r.stdout[-300:] + r.stderr[-200:])
        r = run("roughcut.py", zp, "--out", tmp / "zh_rough.mp4", "--旁白", voice, "--字幕", zp.with_suffix(".srt"), "--对齐句子", "--lang", "zh")
        check("zh: roughcut accepts the Chinese narration plan", r.returncode == 0 and "粗剪" in r.stdout, r.stdout[-300:] + r.stderr[-300:])
        r = run("export.py", zp, "--out", tmp / "zh_tl", "--lang", "zh"); check("zh: export accepts the Chinese narration plan", r.returncode == 0 and (tmp / "zh_tl.edl").exists(), r.stdout[-200:] + r.stderr[-200:])
        zsrt = tmp / "zh.srt"; zsrt.write_bytes("1\n00:00:00,500 --> 00:00:02,900\n我们每个人夜里都会抬头看\n\n2\n00:00:03,300 --> 00:00:05,900\n月亮在离开 很慢 每年都走\n\n3\n00:00:06,300 --> 00:00:10,300\n激光量它 它每年往外飘四厘米远一点点\n\n4\n00:00:10,700 --> 00:00:13,500\n所以趁现在还能看去看一次日食\n".encode("gbk"))
        zf2 = tmp / "zh_subs.json"; write_json(zf2, to_lang(zs, "zh")); r = run("narrate.py", zf2, "--录音", voice, "--字幕", zsrt, "--lang", "zh"); zl = read_json(zf2).get("口播句") or []
        check("zh: --字幕 with GBK subtitles without punctuation, two lines in one cue",
              r.returncode == 0 and "按录音 voice.wav 的字幕" in r.stdout and max(abs(x["起"] - VOICE_LINES[k][0]) for k, x in enumerate(zl)) < 0.15, r.stdout[-400:] + r.stderr[-200:])
        r = run("teardown.py", vid, "--out", tmp / "zh_td.json", "--口播", "--只切", "--lang", "zh")
        check("zh: teardown --口播 without subtitles reports phrases in Chinese", r.returncode == 0 and "5 段" in r.stdout and "不是句子" in r.stdout, r.stdout[-300:] + r.stderr[-200:])
else: print("  skip  narration timed from a recording (no ffmpeg)")

# ---------- regressions: exit codes, hand-written plans, handles, mixed rates, dips to black in verify, EDL details, Chinese numbers ----------
for args in (["pick.py", "--no-such-flag"], ["verify.py"], ["export.py", "plan.json", "--out"], ["roughcut.py", "p.json", "--out", "x.mp4", "--duck-under", "nope"]):
    r = run(*args)
    check(f"usage error exits 1, not 2 (2 means waiting for an answer): {' '.join(args)}", r.returncode == 1 and "usage:" in r.stderr, f"{r.returncode} {r.stderr[-200:]}")
from common import speech_units
zh_counts = {"1000000": 3, "3456": 7, "35": 3, "10005": 4, "2024年": 5, "3.14": 4, "0571": 4, "1" * 40: 20}
got = {k: speech_units(k, "zh") for k in zh_counts}
check("Chinese narration: a number counts the syllables it is read with (一百万 = 3, 三千四百五十六 = 7, a year digit by digit, capped at 20)", got == zh_counts, str(got))
if HAS_FFMPEG:
    import importlib; ex = importlib.import_module("export"); from common import probe_media
    rg_cmx = re.compile(r"^\d{3}  [A-Z0-9]{1,8} {0,7} (V|AA|AA/V) {0,4} (C   |D   ) (   |\d{3}) (\d\d:\d\d:\d\d:\d\d ){3}\d\d:\d\d:\d\d:\d\d$")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp); (tmp / "sub").mkdir()
        rg_make = lambda name, src, seconds, rate, tone: ed_make(tmp / name, src, seconds, tone, rate)
        rg_make("a.mp4", "testsrc2", 6, 25, 330); rg_make("b.mp4", "smptebars", 6, 25, 550); rg_make("c.mp4", "mandelbrot", 6, 25, 880)
        rg_make("n.mp4", "testsrc", 6, "30000/1001", None); rg_make("m.mp4", "rgbtestsrc", 6, 25, None)
        def rg_plan(name, shots, **extra):
            f = tmp / name; write_json(f, dict({"seconds": shots[-1].get("end", 0) if shots else 0, "skeleton": "C1", "shots": shots}, **extra)); return f
        def rg_shot(no, start, end, cut_in, footage, in_point, beat=None):
            return {"shot_no": no, "beat": beat or f"B{no}", "start": start, "end": end, "cut_in": cut_in, "footage": str(tmp / footage), "in_point": in_point}
        def rg_edl_ok(text):
            ev = [l for l in text.splitlines() if re.match(r"^\d{3}  ", l)]
            return bool(ev) and all(rg_cmx.match(l) and len(l) == 76 for l in ev)
        # verify: a dip to black and a dissolve are soft joins, and they end the stretch without a cut
        bp = rg_plan("black.json", [rg_shot(1, 0, 4, "opening", "a.mp4", 1), rg_shot(2, 4, 8, "black", "b.mp4", 1), rg_shot(3, 8, 12, "dissolve", "c.mp4", 1)])
        r = run("roughcut.py", bp, "--out", tmp / "black.mp4"); r2 = run("verify.py", tmp / "black.mp4", bp)
        check("verify: a rough cut with a dip to black and a dissolve matches its plan (no missing cut, the longest stretch is a 4 s shot)",
              r.returncode == 0 and r2.returncode == 0 and "MISMATCH" not in r2.stdout and re.search(r"Longest stretch without a cut: [\d.]+–[\d.]+ s, 4\.0 s in all", r2.stdout), r.stderr[-300:] + r2.stdout[-600:])
        # roughcut: the output frame rate follows the first clip (25 fps), or --fps
        check("roughcut: the rough cut takes the first clip's frame rate, not a fixed 30 fps", probe_media(tmp / "black.mp4")["rate"] == (25, 1), str(probe_media(tmp / "black.mp4")["rate"]))
        r = run("roughcut.py", bp, "--out", tmp / "black30.mp4", "--fps", "30"); check("roughcut --fps 30 overrides it", r.returncode == 0 and probe_media(tmp / "black30.mp4")["rate"] == (30, 1), r.stderr[-300:])
        # export: a dissolve into an in point of 0, or out of a shot that ends at the end of its clip, has no handle: it becomes a cut
        hp = rg_plan("handles.json", [rg_shot(1, 0, 4, "opening", "a.mp4", 1), rg_shot(2, 4, 10, "dissolve", "b.mp4", 0), rg_shot(3, 10, 14, "dissolve", "c.mp4", 2)])
        r = run("export.py", hp, "--out", tmp / "handles"); edl = (tmp / "handles.edl").read_text(encoding="utf-8") if (tmp / "handles.edl").exists() else ""
        fx = (tmp / "handles.fcpxml").read_text(encoding="utf-8") if (tmp / "handles.fcpxml").exists() else ""
        check("export: a dissolve with no footage before the in point (or after the out point) becomes a cut, with a note; no timecode before the clip starts",
              r.returncode == 0 and r.stdout.count("it became a cut") == 2 and " D " not in edl and "-" not in "".join(l[29:] for l in edl.splitlines() if re.match(r"^\d{3}  ", l))
              and "<transition" not in fx and rg_edl_ok(edl), r.stdout[-500:] + edl[:500])
        sp = rg_plan("short_handle.json", [rg_shot(1, 0, 4, "opening", "a.mp4", 1), rg_shot(2, 4, 8, "dissolve", "b.mp4", 0.12)])
        r = run("export.py", sp, "--out", tmp / "short_handle"); edl = (tmp / "short_handle.edl").read_text(encoding="utf-8") if (tmp / "short_handle.edl").exists() else ""
        check("export: a dissolve with a short handle is shortened to it (3 frames each side at 25 fps: D 006) and the source starts at the clip's first frame",
              r.returncode == 0 and "shortened to fit" in r.stdout and re.search(r"D    006 00:00:00:00 ", edl) is not None and rg_edl_ok(edl), r.stdout[-400:] + edl[:600])
        # in and out points outside the footage
        op = rg_plan("outside.json", [rg_shot(1, 0, 4, "opening", "a.mp4", 9)])
        r, r2 = run("export.py", op, "--out", tmp / "outside"), run("roughcut.py", op, "--out", tmp / "outside.mp4")
        check("export and roughcut: an in point past the end of the clip is an error (exit 1) that names the shot, not a silent success",
              r.returncode == 1 and r2.returncode == 1 and "shot(s) 1" in r.stderr and "shot(s) 1" in r2.stderr and "Traceback" not in r.stderr + r2.stderr, r.stderr[-300:] + r2.stderr[-300:])
        lp = rg_plan("long.json", [rg_shot(1, 0, 4, "opening", "a.mp4", 4)])
        r = run("export.py", lp, "--out", tmp / "long"); check("export: an out point past the end of the clip is a warning", r.returncode == 0 and "shorter than the shot" in r.stdout, r.stdout[-300:])
        # mixed frame rates: source timecode at the clip's own rate; clips without sound get no audio in the EDL
        mp = rg_plan("mixed.json", [rg_shot(1, 0, 4, "opening", "a.mp4", 1), rg_shot(2, 4, 8, "hard-cut", "n.mp4", 1.5)])
        r = run("export.py", mp, "--out", tmp / "mixed.mp4"); edl = (tmp / "mixed.edl").read_text(encoding="utf-8") if (tmp / "mixed.edl").exists() else ""
        ev = [l for l in edl.splitlines() if re.match(r"^\d{3}  ", l)]
        check("export: a 29.97 fps clip on a 25 fps timeline gets its source timecode at 29.97 (1.5 s = 00:00:01:15), with a note that FCPXML is the reliable one",
              r.returncode == 0 and len(ev) == 2 and ev[1][29:52] == "00:00:01:15 00:00:05:15" and "FCPXML is the reliable one" in r.stdout and rg_edl_ok(edl), r.stdout[-400:] + edl[:500])
        check("export: a clip without sound is a V event, a clip with sound AA/V", len(ev) == 2 and ev[0][14:19].strip() == "AA/V" and ev[1][14:19].strip() == "V", "\n".join(ev))
        check("export --out cut.mp4 writes cut.fcpxml and cut.edl (any extension is dropped)", (tmp / "mixed.fcpxml").exists() and not (tmp / "mixed.mp4.fcpxml").exists())
        qp = rg_plan("quiet.json", [rg_shot(1, 0, 4, "opening", "m.mp4", 0), rg_shot(2, 4, 8, "sound-leads", "m.mp4", 2)])
        r = run("export.py", qp, "--out", tmp / "quiet"); edl = (tmp / "quiet.edl").read_text(encoding="utf-8") if (tmp / "quiet.edl").exists() else ""
        check("export: a J-cut between clips without sound writes no audio events", r.returncode == 0 and edl and not re.search(r"^\d{3}  \S+\s+AA", edl, re.M) and rg_edl_ok(edl), edl[:500])
        # EDL numbering past 999: three digits, wrapping, audio continuing after the video
        many = [{"no": k + 1, "beat": "", "file": "x", "name": "x.mp4", "rin": 10 * k, "rout": 10 * k + 10, "sin": 100, "sout": 110, "join": "sound-leads" if k == 1 else "cut",
                 "half": 0, "lead": 2 if k == 1 else 0, "has_audio": True, "src_rate": (25, 1)} for k in range(600)]
        text, n = ex.edl(many, ex.Clock((25, 1)), "many", 0); nums = [l[:3] for l in text.splitlines() if re.match(r"^\d{3}  ", l)]
        check("export EDL: 1200 events keep three-digit numbers (1000 -> 001), audio numbered after the video", n == 1200 and len(nums) == 1200 and nums[599] == "600" and nums[600] == "601" and nums[999] == "001"
              and all(re.match(r"^\d{3}  ", l) for l in text.splitlines() if l[:1].isdigit()), f"{n} {nums[598:602]} {nums[998:1001]}")
        # hand-written plans: missing start/end, end before start, missing beat / cut_in / shot_no / seconds
        for label_, shots_, want in (("no start", [{"end": 4, "footage": str(tmp / "a.mp4"), "in_point": 0}], "has no start"),
                                     ("end before start", [{"start": 4, "end": 2, "footage": str(tmp / "a.mp4"), "in_point": 0}], "not after its start")):
            f = tmp / "bad.json"; write_json(f, {"shots": shots_})
            rs = [run("roughcut.py", f, "--out", tmp / "bad.mp4"), run("export.py", f, "--out", tmp / "bad"), run("verify.py", tmp / "black.mp4", f)]
            check(f"roughcut, export and verify on a hand-written plan with {label_}: a plain message, exit 1, no traceback",
                  all(x.returncode == 1 and want in x.stderr and "Traceback" not in x.stderr for x in rs), " | ".join(x.stderr[-150:] for x in rs))
        bare = tmp / "bare.json"; write_json(bare, {"shots": [{"start": 0, "end": 4, "footage": "a.mp4", "in_point": 1}, {"start": 4, "end": 8, "footage": "b.mp4", "in_point": 1}]})
        r = run("roughcut.py", bare, "--out", tmp / "bare.mp4"); r2 = run("verify.py", tmp / "bare.mp4", bare); r3 = run("export.py", bare, "--out", tmp / "bare")
        check("a plan with only start, end, footage and in point: roughcut, verify (length from the last shot) and export all run",
              r.returncode == 0 and r2.returncode == 0 and "(plan: 8 s)" in r2.stdout and r3.returncode == 0 and "Traceback" not in r.stderr + r2.stderr + r3.stderr, r.stderr[-200:] + r2.stdout[-300:] + r2.stderr[-300:])
        # verify finds footage written relative to the plan's folder, whatever the current folder is
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-t", "4", "-i", "testsrc2=s=320x240:r=25", "-f", "lavfi", "-t", "4", "-i", "mandelbrot=s=320x240:r=25",
                        "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[v]", "-map", "[v]", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(tmp / "sub" / "two.mp4")], capture_output=True)
        shutil.copy(tmp / "b.mp4", tmp / "sub" / "b.mp4")
        rel = tmp / "sub" / "rel.json"; write_json(rel, {"seconds": 8, "shots": [{"shot_no": 1, "beat": "Setup", "start": 0, "end": 4, "cut_in": "opening", "footage": "two.mp4", "in_point": 2},
                                                                              {"shot_no": 2, "beat": "End", "start": 4, "end": 8, "cut_in": "hard-cut", "footage": "b.mp4", "in_point": 0}]})
        run("roughcut.py", rel, "--out", tmp / "rel.mp4"); r = run("verify.py", tmp / "rel.mp4", rel)
        check("verify: relative footage paths are read from the plan's folder (the cut inside two.mp4 is recognised)", "coming from the footage itself" in r.stdout, r.stdout[-400:] + r.stderr[-200:])
        # roughcut: three shots reusing the same seconds of one clip give one line, not one per pair
        rp = rg_plan("reuse.json", [rg_shot(1, 0, 2, "opening", "a.mp4", 1), rg_shot(2, 2, 4, "hard-cut", "a.mp4", 1.5), rg_shot(3, 4, 6, "hard-cut", "a.mp4", 2)])
        r = run("roughcut.py", rp, "--out", tmp / "reuse.mp4")
        check("roughcut: shots reusing the same seconds of one clip are named in one line per clip", r.returncode == 0 and r.stdout.count("use some of the same seconds of a.mp4") == 1 and "which shot" not in r.stdout, r.stdout[-500:])
else: print("  skip  regressions needing ffmpeg (no ffmpeg)")
# skill front matter must parse in strict YAML parsers (the Skills CLI rejects an unquoted value containing ": ")
for rel in ("SKILL.md", "zh/SKILL.zh.md", "ja/SKILL.ja.md"):
    head = (ROOT / rel).read_text(encoding="utf-8").split("\n---\n", 1)[0].splitlines()[1:]
    loose = [l for l in head if re.match(r"^[a-z_]+: ", l) and not re.match(r'^[a-z_]+: ["\'|>]', l) and (": " in l.split(": ", 1)[1] or " #" in l)]
    check(f"{rel}: front-matter values with ': ' or ' #' are quoted (strict YAML parsers need it)", not loose, "; ".join(l[:80] for l in loose))
    desc = next((l.split(": ", 1)[1].strip().strip('"') for l in head if l.startswith("description: ")), "")
    check(f"{rel}: description is at most 1024 characters (the Agent Skills limit)", 0 < len(desc) <= 1024, str(len(desc)))
# documents in three languages: same shape, and every reference page linked from the SKILL file of its language
import check_docs
check("check_docs: the documents and reference pages in this repo pass", check_docs.check() == [], "; ".join(check_docs.check())[:300])
with tempfile.TemporaryDirectory() as d:
    docs = pathlib.Path(d)
    for rel in [r for t in check_docs.triples(ROOT) for r in t]:
        (docs / rel).parent.mkdir(parents=True, exist_ok=True); shutil.copy(ROOT / rel, docs / rel)
    zs = docs / "zh/SKILL.zh.md"; zs.write_text(zs.read_text(encoding="utf-8").replace("(references/narration.zh.md)", "(narration)"), encoding="utf-8")
    (docs / "ja/references/plan.ja.md").unlink()
    (docs / "references/fit.md").write_text((ROOT / "references/fit.md").read_text(encoding="utf-8") + "\n[gone](nowhere.md)\n", encoding="utf-8")
    found = check_docs.check(docs)
    check("check_docs catches a reference page its SKILL no longer links, a missing translation and a broken link",
          "not linked from zh/SKILL.zh.md: zh/references/narration.zh.md" in found and "missing: ja/references/plan.ja.md" in found
          and any(x.startswith("broken link in references/fit.md") for x in found), "; ".join(found)[:400])
print(f"\n{'All passed' if not failures else f'{len(failures)} failed'}"); sys.exit(1 if failures else 0)
