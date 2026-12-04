"""Shared code: language, the structure library, vocabularies, local config, the risk list, calling an outside model, measuring video.
Standard library only; measuring video needs ffmpeg and ffprobe.

Language: English by default. Chinese with `--lang zh`, the environment variable PLOTREEL_LANG=zh, or "language": "zh" in local/local.json.
Inside the programs every field name and fixed value is English (scripts/terms.json). Files people write may use the
English or the Chinese names; `to_en` turns them into English on the way in, `to_lang` turns them back on the way out in
Chinese mode. Every sentence the programs print lives in scripts/messages.json in both languages."""
import argparse, json, os, pathlib, re, subprocess, sys
for _stream in (sys.stdout, sys.stderr):      # Windows consoles are not UTF-8 by default; printing Chinese would crash
    try: _stream.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError): pass
ROOT = pathlib.Path(__file__).resolve().parent.parent
HERE = pathlib.Path(__file__).resolve().parent
LANGS = ("en", "zh")
TERMS = json.loads((HERE / "terms.json").read_text(encoding="utf-8"))
MESSAGES = json.loads((HERE / "messages.json").read_text(encoding="utf-8"))
KEY_TO_EN = TERMS["keys"]
KEY_TO_ZH = {}
for _zh, _en in KEY_TO_EN.items(): KEY_TO_ZH.setdefault(_en, _zh)
VALUE_TO_EN = TERMS["values"]
VALUE_TO_ZH = {v: {en: zh for zh, en in m.items()} for v, m in VALUE_TO_EN.items()}
# Which vocabulary the value of a field comes from. A field not listed here holds free text and is never translated.
VOCAB_OF = {"types": "types", "type_tags": "types", "limits": "limits", "conflicts_with": "limits", "drivers": "drivers", "kind": "kind",
            "shot_size": "shot_size", "camera": "camera", "cut_in": "cut_in", "music": "music", "rhythm_trend": "rhythm_trend",
            "first_frame": "first_frame", "method": "method", "ai_join": "ai_join", "join": "ai_join", "link": "link", "origin": "origin"}
# Fields whose value is a dict keyed by beat names or other free text: their keys are data, not field names.
FREE_KEYS = {"reference_shots"}
TYPES, LIMITS, DRIVERS, KINDS = (list(VALUE_TO_EN[v].values()) for v in ("types", "limits", "drivers", "kind"))
SHOT_SIZES, CAMERA_MOVES, CUT_INS, MUSIC_CUES = (list(VALUE_TO_EN[v].values()) for v in ("shot_size", "camera", "cut_in", "music"))
RHYTHM_TRENDS, FIRST_FRAMES, AI_JOINS, LINKS = (list(VALUE_TO_EN[v].values()) for v in ("rhythm_trend", "first_frame", "ai_join", "link"))

def local_config():
    """This machine's private config (not published): local/local.json, overridden by environment variables.
    PLOTREEL_LOCAL_FILE names another file (handy when the skill folder is replaced on update).
    Keys: model_command (PLOTREEL_LLM_CMD), risk_file (PLOTREEL_RISKS), language (PLOTREEL_LANG). Chinese key names work too."""
    f = pathlib.Path(os.environ.get("PLOTREEL_LOCAL_FILE") or ROOT / "local" / "local.json"); conf = {}
    if f.exists() and not os.environ.get("PLOTREEL_NO_LOCAL"):
        try: conf = {KEY_TO_EN.get(k, k): v for k, v in json.loads(f.read_text(encoding="utf-8")).items()}      # runs before to_en exists: top-level names only
        except ValueError: print(f"{f} is not valid JSON; ignoring it", file=sys.stderr)
    if os.environ.get("PLOTREEL_LLM_CMD"): conf["model_command"] = os.environ["PLOTREEL_LLM_CMD"]
    if os.environ.get("PLOTREEL_RISKS"): conf["risk_file"] = os.environ["PLOTREEL_RISKS"]
    return conf

def _pick_lang():
    a = sys.argv
    for i, x in enumerate(a):
        if x == "--lang" and i + 1 < len(a): return a[i + 1]
        if x.startswith("--lang="): return x.split("=", 1)[1]
    return os.environ.get("PLOTREEL_LANG") or local_config().get("language") or "en"
LANG = _pick_lang()
if LANG not in LANGS: LANG = "en"

def add_lang_arg(parser):
    parser.add_argument("--lang", choices=LANGS, default=LANG, help="language of messages and of the files written (default: en; or set PLOTREEL_LANG)")

class ArgumentParser(argparse.ArgumentParser):
    """argparse, but a usage error exits 1 like any other error: exit 2 is reserved for "waiting for an answer"."""
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(1, f"{self.prog}: error: {message}\n")

def t(msg_id, **kw):
    """A sentence in the current language, with {placeholders} filled in."""
    m = MESSAGES.get(msg_id)
    if m is None: raise KeyError(f"message id not in scripts/messages.json: {msg_id}")
    s = m.get(LANG) or m["en"]
    return _runnable(s.format(**kw) if kw else s)

_HERE = pathlib.Path(__file__).resolve().parent
def _runnable(s):
    """'python3 fit.py ...' in a message works only inside scripts/: outside it, print the script's full path instead."""
    if pathlib.Path.cwd().resolve() == _HERE or "python3 " not in s: return s
    def full(m):
        f = _HERE / m.group(1)
        if not f.exists(): return m.group(0)
        path = str(f); path = f'"{path}"' if " " in path else path
        return "python3 " + path
    return re.sub(r"python3 ([A-Za-z_]+\.py)\b", full, s)

def join(items, sep=None):
    """Join a list the way the current language does: 、 in Chinese, a comma in English."""
    return (sep if sep is not None else ("、" if LANG == "zh" else ", ")).join(str(x) for x in items)

def label(vocab, code):
    """How a fixed value is shown in the current language."""
    if LANG == "zh": return VALUE_TO_ZH.get(vocab, {}).get(code, code)
    return code

def labels(vocab, codes): return [label(vocab, c) for c in codes or []]

def to_code(vocab, word):
    """A fixed value written in either language -> its English code. Unknown words come back unchanged."""
    if word in VALUE_TO_EN.get(vocab, {}): return VALUE_TO_EN[vocab][word]
    return word

def to_en(obj, _parent=None):
    """Field names and fixed values written in Chinese -> English. Anything already English, or unknown, is kept."""
    if isinstance(obj, list): return [to_en(x, _parent) for x in obj]
    if not isinstance(obj, dict): return _value_en(_parent, obj)
    out = {}
    for k, v in obj.items():
        ek = KEY_TO_EN.get(k, k)
        if ek in FREE_KEYS: out[ek] = {kk: vv for kk, vv in v.items()} if isinstance(v, dict) else v
        else: out[ek] = to_en(v, ek)
    return out

def _value_en(field, v):
    vocab = VOCAB_OF.get(field)
    if vocab and isinstance(v, str): return to_code(vocab, v)
    return v

def to_lang(obj, lang=None, _parent=None):
    """English field names and codes -> the language files are written in (unchanged in English mode)."""
    if (lang or LANG) != "zh": return obj
    if isinstance(obj, list): return [to_lang(x, "zh", _parent) for x in obj]
    if not isinstance(obj, dict):
        vocab = VOCAB_OF.get(_parent)
        return VALUE_TO_ZH[vocab].get(obj, obj) if vocab and isinstance(obj, str) else obj
    out = {}
    for k, v in obj.items():
        zk = KEY_TO_ZH.get(k, k)
        out[zk] = v if k in FREE_KEYS else to_lang(v, "zh", k)
    return out

def dump_json(obj, **kw):
    """JSON text of an object, in the language files are written in."""
    return json.dumps(to_lang(obj), ensure_ascii=False, **kw)

def lib_dir(lang=None):
    return ROOT / "data" / "structures" if (lang or LANG) == "en" else ROOT / "data" / "zh" / "structures"

def sort_key(sid): return (sid[0], int("".join(c for c in sid if c.isdigit()) or 0))

def load_library(lang=None):
    d = lib_dir(lang)
    entries = [json.loads(f.read_text(encoding="utf-8")) for f in d.glob("*.json")]
    if not entries: sys.exit(t("common.library_empty", dir=d))
    return sorted(entries, key=lambda s: sort_key(s["id"]))

def beat_names_other_lang(sid):
    """The same skeleton's beat names in the other language, in order (so a beat sheet written in one language can be checked in the other)."""
    other = "zh" if LANG == "en" else "en"
    f = lib_dir(other) / f"{sid}.json"
    try: return [b["name"] for b in json.loads(f.read_text(encoding="utf-8")).get("beats") or []]
    except (OSError, ValueError): return []

def main_driver(s): return (s.get("drivers") or ["?"])[0]

def rhythm_driven(s):
    """Skeletons driven by rhythm and mood, or by a motif: no but/therefore, no reversal required, the opening may be slow."""
    return main_driver(s) in ("rhythm-mood", "motif")

def short_name(name): return re.split(r"[（(]", name)[0].strip()

def split_list(items):
    """--type drama voiceover / drama,voiceover / repeated flags: all accepted."""
    return [y for x in items or [] for y in re.split(r"[,，、\s]+", x) if y]

def parse_vocab(vocab, words, msg_id="common.unknown_type"):
    """Words from the command line, in either language -> codes; exits with the allowed list if one is unknown."""
    codes = [to_code(vocab, w) for w in split_list(words)]
    bad = [w for w, c in zip(split_list(words), codes) if c not in VALUE_TO_EN[vocab].values()]
    if bad: sys.exit(t(msg_id, bad=join(bad), allowed=join(labels(vocab, VALUE_TO_EN[vocab].values()))))
    return codes

def load_risks():
    """Shots AI video tends to get wrong: data/risks.json (data/zh/risks.json in Chinese), plus this machine's own list (risk_file, same format or {"items": […]}). Returns [(regex, note)]."""
    f = ROOT / "data" / ("risks.json" if LANG == "en" else "zh/risks.json")
    out = [(x["pattern_match"], t("common.risk_line", category=x["category"], note=x["note"])) for x in to_en(json.loads(f.read_text(encoding="utf-8")))]
    extra = local_config().get("risk_file")
    if extra:
        try:
            d = to_en(json.loads(pathlib.Path(extra).expanduser().read_text(encoding="utf-8")))
            d = (d.get("items") or d.get("clip") or []) if isinstance(d, dict) else d
            out += [(x.get("pattern_match") or x.get("pattern"), t("common.risk_line_local", category=x.get("category", ""), note=x.get("note", "")))
                    for x in d if (x.get("pattern_match") or x.get("pattern")) and x.get("note")]
        except (OSError, ValueError) as e: print(t("common.risk_file_unreadable", err=e), file=sys.stderr)
    return out

def extract_json(text, kind=None):
    """Pull the JSON out of a model's answer: code fences, words before and after, and stray brackets are all tolerated.
    kind = dict or list to accept only that; otherwise an object is looked for first, then an array."""
    text = re.sub(r"```(?:json)?", "", text or "")
    try:
        d = json.loads(text)
        if kind is None or isinstance(d, kind): return d
    except ValueError: pass
    dec = json.JSONDecoder()
    for k in ([kind] if kind else [dict, list]):
        opener = "{" if k is dict else "["
        for m in re.finditer(re.escape(opener), text):
            try: d, _ = dec.raw_decode(text, m.start())
            except ValueError: continue
            if isinstance(d, k): return d
    return None

def read_json(path, what_id="common.what_file"):
    """Read a beat sheet, plan or teardown a person gave: say in plain words if it is missing or broken, no stack trace. Returns it with English names."""
    what = t(what_id)
    try: d = json.loads(pathlib.Path(path).read_text(encoding="utf-8-sig"))
    except OSError: sys.exit(t("common.cannot_read", what=what, path=path))
    except ValueError as e: sys.exit(t("common.bad_json", what=what, path=path, line=getattr(e, "lineno", "?")))
    if not isinstance(d, dict): sys.exit(t("common.not_object", what=what, path=path, kind=type(d).__name__))
    return to_en(d)

def find_answer(path, look_in=()):
    """Where an answer file given on the command line is: as given if it exists there (or is absolute); a relative path that is not in the current folder
    is looked for next in each folder of look_in (the run's output folder), so answers can sit with the rest of the run instead of inside the skill folder."""
    p = pathlib.Path(path)
    if p.is_absolute() or p.exists(): return p
    for d in look_in:
        if d and (pathlib.Path(d) / p).exists(): return pathlib.Path(d) / p
    return p

def answer_path(folder, name_id="common.answer_file"):
    """The answer (or verdict) file to name in a printed next command: inside the run's folder, never a bare name that would land in the skill's scripts/ folder. Shell-quoted."""
    import shlex
    return shlex.quote(str(pathlib.Path(folder) / t(name_id))) if folder else t(name_id)

def read_answer(path, kind, required=(), look_in=()):
    """Read the answer file a sub-agent saved: code fences and chatter around it are fine; say what is wrong if not. Returns it with English names.
    A relative path not found in the current folder is looked for in the folders of look_in (see find_answer)."""
    path = find_answer(path, look_in)
    try: text = path.read_text(encoding="utf-8")
    except OSError:
        dirs = [str(d) for d in look_in if d]
        sys.exit(t("common.cannot_read_answer_in", path=path, dirs=join(dirs)) if dirs and not path.is_absolute() else t("common.cannot_read_answer", path=path))
    d = extract_json(text, kind)
    if not isinstance(d, kind): sys.exit(t("common.answer_no_object" if kind is dict else "common.answer_no_array", path=path))
    d = to_en(d)
    missing = [k for k in required if k not in d]
    if missing: sys.exit(t("common.answer_missing", path=path, missing=join([KEY_TO_ZH.get(k, k) for k in missing] if LANG == "zh" else missing)))
    return d

def ask_model(prompt, images=()):
    """If a model command is configured, run it: the prompt goes in on standard input, image paths in PLOTREEL_IMAGES (one per line), the answer comes from standard output. Returns None if none is configured."""
    cmd = local_config().get("model_command")
    if not cmd: return None
    try:
        r = subprocess.run(cmd, shell=True, input=prompt, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1500, env={**os.environ, "PLOTREEL_IMAGES": "\n".join(map(str, images))})
        if r.returncode != 0: print(t("common.model_failed", err=r.stderr[-300:]), file=sys.stderr); return None
        return r.stdout
    except Exception as e:
        print(t("common.model_wont_run", kind=type(e).__name__, err=e), file=sys.stderr); return None

# ---- measuring video (needs ffmpeg) ----
def require_ffmpeg():
    import shutil
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"): sys.exit(t("common.need_ffmpeg"))

def duration(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    try: return float(r.stdout.strip())
    except ValueError: return 0.0

def frame_diffs(video):
    """How much each frame differs from the one before (ffmpeg's scene score): [(seconds, score)]."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video), "-vf", "scale=320:-2,select='gte(scene,0)',metadata=print:file=-", "-an", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0: sys.exit(t("common.ffmpeg_cannot_read", video=video, err=r.stderr.strip()[-300:]))
    out, stamp = [], None      # pair frame by frame: the frame's time comes first, then its score (times can be negative)
    for line in r.stdout.splitlines():
        m = re.search(r"pts_time:(-?[\d.]+)", line)
        if m: stamp = float(m[1]); continue
        m = re.search(r"lavfi\.scene_score=(-?[\d.]+)", line)
        if m and stamp is not None: out.append((stamp, float(m[1]))); stamp = None
    return out

def find_cuts(video, threshold=0.08, min_gap=0.4, factor=3.0):
    """Hard cuts, in seconds (not counting 0 and the end).
    No fixed threshold (in dark or low-contrast footage a hard cut barely changes the frame): a frame is a cut when its score is
    at least `threshold`, at least `factor` times the usual level in the half second around it, and the largest within `min_gap`
    seconds. Slow transitions such as dissolves are still missed."""
    diffs = frame_diffs(video); out = []; last = diffs[-1][0] if diffs else 0
    for i, (ts, s) in enumerate(diffs):
        if s < threshold or ts <= min_gap or ts >= last - min_gap - 0.3: continue      # fades at the head and tail are not cuts
        around = [v for u, v in diffs[max(0, i - 40):i + 41] if u != ts and abs(u - ts) <= 0.5]
        near = [v for u, v in diffs[max(0, i - 60):i + 61] if abs(u - ts) <= min_gap]
        usual = sorted(around)[len(around) // 2] if around else 0      # the median: another cut nearby does not raise it
        if s >= factor * max(usual, 0.01) and s >= max(near): out.append(round(ts, 2))
    kept = []
    for ts in out:
        if not kept or ts - kept[-1] >= min_gap: kept.append(ts)
    return kept

def find_silences(video, db=-45, min_len=0.4):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video), "-af", f"silencedetect=noise={db}dB:d={min_len}", "-vn", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if "Audio:" not in r.stderr: return None
    out, start = [], None      # pair them up: each silence reports its start, then its end (the start can be negative)
    for line in r.stderr.splitlines():
        m = re.search(r"silence_start: (-?[\d.]+)", line)
        if m: start = max(0.0, float(m[1])); continue
        m = re.search(r"silence_end: (-?[\d.]+)", line)
        if m and start is not None: out.append((round(start, 2), round(float(m[1]), 2))); start = None
    return out

def trend_ok(avgs, trend):
    """avgs: the average shot length of each beat, in order. Returns (ok, explanation)."""
    x = [v for v in avgs if v]
    if len(x) < 2 or trend in (None, "free"): return True, ""
    ok = {"shortening": x[-1] < x[0], "lengthening": x[-1] > x[0], "long-then-short": x[0] > x[-1], "short-then-long": x[0] < x[-1],
          "shortest-in-middle": len(x) >= 3 and min(x[1:-1]) <= min(x[0], x[-1]), "even": max(x) / min(x) <= 2}.get(trend, True)
    return ok, t("common.trend_explain", trend=label("rhythm_trend", trend), lengths=join((f"{v:.1f}" for v in x)))

# ---- narration: how fast one narrator speaks, and how long a sentence takes to say (data/narration.json) ----
_HAN = "㐀-鿿豈-﫿"; _KANA = "぀-ヿ"
def narration_data():
    """Speech rates per language and the words that announce slides: data/narration.json."""
    return json.loads((ROOT / "data" / "narration.json").read_text(encoding="utf-8"))

def speech_language(text):
    """The language narration text is spoken in: "ja" if it has kana, "zh" if it has Han characters, otherwise "en"."""
    text = str(text or "")
    if re.search(f"[{_KANA}]", text): return "ja"
    if re.search(f"[{_HAN}]", text): return "zh"
    return "en"

def _zh_int_syllables(s):
    """Syllables of a whole number read the Chinese way: 35 三十五 = 3, 3456 三千四百五十六 = 7, 1000000 一百万 = 3, 10005 一万零五 = 4."""
    s = s.lstrip("0") or "0"
    if s == "0": return 1
    groups = []
    while s: groups.insert(0, s[-4:]); s = s[:-4]
    n, zero = 0, False
    for gi, g in enumerate(groups):
        if int(g) == 0: zero = n > 0; continue
        for k, ch in enumerate(g):
            pos = len(g) - 1 - k      # 3 千, 2 百, 1 十, 0 units
            if ch == "0": zero = n > 0; continue
            if zero: n += 1; zero = False      # 零
            n += (0 if n == 0 and pos == 1 and ch == "1" else 1) + (1 if pos else 0)      # 十五: the leading 一 is not said
        if gi < len(groups) - 1: n += 1; zero = False      # 万 / 亿
    return n

def _zh_number_units(run):
    """How long a number takes to say in Chinese, in syllables. A year (19xx, 20xx), a number with a leading zero (a code, a phone number)
    and a very long run are read digit by digit; other whole numbers as quantities; decimals add 点 and one syllable per decimal digit.
    Capped at 20 so a pasted ID does not swamp the line's timing."""
    run = run.translate({0xFF10 + k: 0x30 + k for k in range(10)}).replace(",", "").replace("，", "")
    whole, _, frac = run.partition(".")
    frac = re.sub(r"\D", "", frac); whole = re.sub(r"\D", "", whole)
    if not whole: return min(len(frac), 20)
    if (len(whole) == 4 and whole[:2] in ("19", "20") and not frac) or (len(whole) > 1 and whole[0] == "0") or len(whole) > 12: n = len(whole)
    else: n = _zh_int_syllables(whole)
    return min(n + (1 + len(frac) if frac else 0), 20)

def speech_units(text, language):
    """How much there is to say. English: words (a number counts one word per two digits). Chinese and Japanese: every Han
    character and kana is one unit, a Latin word is one unit. A number in Chinese counts the syllables it is read with
    (_zh_number_units); in Japanese one unit per digit."""
    text = str(text or "")
    words = len(re.findall(r"[A-Za-z]+(?:['’][A-Za-z]+)*", text))
    runs = re.findall(r"[0-9０-９][0-9０-９.,]*", text)
    digit_runs = [re.sub(r"[^0-9０-９]", "", m) for m in runs]
    if language == "en": return words + sum((len(d) + 1) // 2 for d in digit_runs if d)
    numbers = sum(_zh_number_units(m.rstrip(".,")) for m in runs) if language == "zh" else sum(len(d) for d in digit_runs)
    return len(re.findall(f"[{_HAN}{_KANA}]", text)) + words + numbers

# ---- editing: probing media, the joins of a plan, subtitles, onsets, loudness (rough cut, timeline export, footage check) ----
STANDARD_RATES = [(24000, 1001), (24, 1), (25, 1), (30000, 1001), (30, 1), (48, 1), (50, 1), (60000, 1001), (60, 1)]

def standard_rate(num, den):
    """A frame rate as a fraction; snapped to the usual rates when within 0.05 % (29.97 -> 30000/1001)."""
    if not num or not den: return (30, 1)
    x = num / den
    for n, d in STANDARD_RATES:
        if abs(x - n / d) <= n / d * 0.0005: return (n, d)
    return (int(round(x)), 1) if abs(x - round(x)) < 0.01 else (num, den)

def _ratio(s):
    try: n, d = (int(v) for v in str(s).split("/")); return (n, d) if n > 0 and d > 0 else None
    except ValueError: return None

def tc_to_seconds(tc, rate):
    """'01:00:00:00' (';' for drop frame) -> seconds at the (num, den) rate. Drop-frame counting is applied for 29.97 and 59.94."""
    m = re.match(r"^(\d+):(\d+):(\d+)[:;.](\d+)$", str(tc or "").strip())
    if not m: return 0.0
    h, mi, s, f = map(int, m.groups()); fps = round(rate[0] / rate[1])
    frames = (h * 3600 + mi * 60 + s) * fps + f
    if ";" in tc and rate[1] == 1001:      # drop frame: 2 (4 at 59.94) frame numbers skipped every minute except every tenth
        minutes = h * 60 + mi; frames -= (fps // 15) * (minutes - minutes // 10)
    return frames * rate[1] / rate[0]

def probe_media(path):
    """What ffprobe says about a media file: seconds, width, height, rate (num, den), fps, has_video, has_audio, audio_rate, audio_channels, timecode, timecode_seconds."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:format_tags=timecode:stream=codec_type,width,height,r_frame_rate,avg_frame_rate,sample_rate,channels:stream_tags=timecode",
                        "-of", "json", str(path)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    try: d = json.loads(r.stdout or "{}")
    except ValueError: d = {}
    streams = d.get("streams") or []; fmt = d.get("format") or {}
    v = next((s for s in streams if s.get("codec_type") == "video"), None); a = next((s for s in streams if s.get("codec_type") == "audio"), None)
    rate = None
    if v:
        avg, real = _ratio(v.get("avg_frame_rate")), _ratio(v.get("r_frame_rate"))
        rate = avg if avg and (not real or real[0] / real[1] <= 2 * avg[0] / avg[1]) else real      # phones: r_frame_rate can be a timebase, not the rate
    rate = standard_rate(*rate) if rate else (30, 1)
    tc = (fmt.get("tags") or {}).get("timecode") or next(((s.get("tags") or {}).get("timecode") for s in streams if (s.get("tags") or {}).get("timecode")), None)
    try: seconds = float(fmt.get("duration"))
    except (TypeError, ValueError): seconds = 0.0
    return {"seconds": seconds, "width": (v or {}).get("width"), "height": (v or {}).get("height"), "rate": rate, "fps": round(rate[0] / rate[1], 3),
            "has_video": v is not None, "has_audio": a is not None, "audio_rate": int((a or {}).get("sample_rate") or 48000), "audio_channels": int((a or {}).get("channels") or 2),
            "timecode": tc, "timecode_seconds": tc_to_seconds(tc, rate) if tc else 0.0}

def edit_joins(shots, transition_seconds=0.5, lead_seconds=0.5, hard_cuts_only=False):
    """How each shot joins the one before it, from its cut_in: [{"kind": cut|dissolve|black|sound-leads, "seconds": d, "cut_in": code}], one per shot (the first is a cut).
    hard-cut, match-cut, jump-cut, whip-cut and no-cut are cuts. A dissolve is centred on the edit and at most half of either shot; a dip to black
    fades out over d before the edit and in over d after it; sound-leads starts the next shot's sound `lead_seconds` before its picture.
    Nothing changes length: transitions overlap, they add no time."""
    out = []
    for i, m in enumerate(shots):
        how = m.get("cut_in") or "hard-cut"; kind, d = "cut", 0.0
        if i and not hard_cuts_only and how in ("dissolve", "black", "sound-leads"):
            a, b = shots[i - 1]["end"] - shots[i - 1]["start"], m["end"] - m["start"]
            d = round(min(transition_seconds, a / 2, b / 2) if how != "sound-leads" else min(lead_seconds, max(0.0, a - 0.2)), 3)
            kind = how if d > 0 else "cut"
        out.append({"kind": kind, "seconds": d if kind != "cut" else 0.0, "cut_in": how})
    return out

def resolve_footage_paths(shots, plan_path):
    """Relative footage paths written by hand are looked up from the plan's folder (as roughcut does). Returns the files that do not exist."""
    base = pathlib.Path(plan_path).resolve().parent
    for m in shots:
        if m.get("footage") and not pathlib.Path(m["footage"]).is_absolute() and (base / m["footage"]).exists(): m["footage"] = str((base / m["footage"]).resolve())
    return [m["footage"] for m in shots if m.get("footage") and not pathlib.Path(m["footage"]).exists()]

def _number(x): return isinstance(x, (int, float)) and not isinstance(x, bool)

def validate_shots(shots, path):
    """A plan's shots, written by a program or by hand, checked before they are cut, exported or verified: every shot is an object with a
    numeric start and end, end after start. Exits 1 with a plain message naming the shot otherwise."""
    if not isinstance(shots, list): sys.exit(t("common.shots_not_list", path=path))
    for i, m in enumerate(shots):
        if not isinstance(m, dict): sys.exit(t("common.shot_not_object", path=path, no=i + 1))
        no = m.get("shot_no", i + 1)
        for k in ("start", "end"):
            if not _number(m.get(k)): sys.exit(t("common.shot_missing_time", path=path, no=no, field=KEY_TO_ZH.get(k, k) if LANG == "zh" else k))
        if m["end"] <= m["start"]: sys.exit(t("common.shot_end_not_after_start", path=path, no=no, start=m["start"], end=m["end"]))
    return shots

def probe_footage(shots):
    """probe_media once per distinct footage file of the shots: {path: info}."""
    media = {}
    for m in shots:
        if m.get("footage") and m["footage"] not in media: media[m["footage"]] = probe_media(m["footage"])
    return media

def footage_range_problems(shots, media, slack=0.05):
    """In and out points that fall outside the footage: (shot_nos whose in point is negative or at/after the clip's end, shot_nos whose
    out point runs past the clip's end). A clip whose length cannot be measured is not judged."""
    outside, short = [], []
    for i, m in enumerate(shots):
        secs = (media.get(m.get("footage")) or {}).get("seconds") or 0.0; no = m.get("shot_no", i + 1)
        if m["in_point"] < 0 or (secs and m["in_point"] >= secs - slack): outside.append(no)
        elif secs and m["in_point"] + (m["end"] - m["start"]) > secs + slack: short.append(no)
    return outside, short

def parse_rate(text):
    """'25', '29.97', '30000/1001' -> (num, den)."""
    try:
        if "/" in text: n, d = (int(x) for x in text.split("/"))
        else: n, d = int(round(float(text) * 1000)), 1000
        if n > 0 and d > 0: return standard_rate(n, d)
    except (ValueError, OverflowError): pass
    sys.exit(t("export.bad_fps", fps=text))

def read_srt_cues(path):
    """Subtitle cues as [(start, end, text)] in seconds (UTF-8, UTF-16 with a BOM, or GBK). None if the file cannot be read."""
    try: raw = pathlib.Path(path).read_bytes()
    except OSError: return None
    text = None
    for enc in (["utf-16"] if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else ["utf-8-sig", "gb18030"]):
        try: text = raw.decode(enc); break
        except UnicodeDecodeError: continue
    if text is None: text = raw.decode("utf-8", errors="replace")
    out = []
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n")):
        m = re.search(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", block)
        if not m: continue
        g = [int(x) for x in m.groups()]
        start = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 10 ** len(m[4]); end = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 10 ** len(m[8])
        lines = block.split("\n"); words = " ".join(l.strip() for l in lines[next(i for i, l in enumerate(lines) if "-->" in l) + 1:] if l.strip())
        out.append((round(start, 3), round(end, 3), words))
    return sorted(out)

SENTENCE_END = tuple(".!?。！？…\"'”」")      # . ! ? and their full-width forms, an ellipsis, closing quotes

def sentence_boundaries(cues):
    """Where sentences start and end in a narration's subtitles. A cue whose text does not end a sentence runs on into the next one.
    If no cue ends with sentence punctuation (common in Chinese subtitles), every cue counts as a sentence."""
    if not cues: return []
    ends = [w.rstrip().endswith(SENTENCE_END) for _, _, w in cues]
    if not any(ends): ends = [True] * len(cues)
    points = [cues[0][0]]
    for i, (_, e, _) in enumerate(cues):
        if ends[i]:
            points.append(e)
            if i + 1 < len(cues): points.append(cues[i + 1][0])
    return sorted(set(round(p, 3) for p in points))

def snap_cuts(shots, targets, tolerance, min_shot=0.5):
    """Move each cut between shots to the nearest target time within `tolerance` seconds. The shot after the cut keeps its picture in step
    with its footage (its in_point moves with the cut), so the total length never changes; no shot gets shorter than `min_shot`.
    Changes `shots` in place; returns [(shot_no, old, new)] for the cuts that moved."""
    moved = []
    targets = sorted(targets)
    for i in range(1, len(shots)):
        prev, cur = shots[i - 1], shots[i]; at = cur["start"]
        near = [x for x in targets if abs(x - at) <= tolerance + 1e-9]
        if not near: continue
        new = round(min(near, key=lambda x: abs(x - at)), 3); delta = round(new - at, 3)
        if abs(delta) < 0.01 or new - prev["start"] < min_shot or cur["end"] - new < min_shot: continue
        if isinstance(cur.get("in_point"), (int, float)):
            if cur["in_point"] + delta < 0: continue
            cur["in_point"] = round(cur["in_point"] + delta, 3)
        prev["end"] = new; cur["start"] = new
        if isinstance(prev.get("in_point"), (int, float)) and "out_point" in prev: prev["out_point"] = round(prev["in_point"] + new - prev["start"], 3)
        moved.append((cur.get("shot_no", i + 1), at, new))
    return moved

def decode_mono(path, rate=8000):
    """A media file's sound as mono 16-bit samples at `rate` Hz, read through an ffmpeg pipe."""
    import array
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(rate), "-f", "s16le", "-"], capture_output=True)
    samples = array.array("h"); samples.frombytes(r.stdout[: len(r.stdout) // 2 * 2])
    if sys.byteorder == "big": samples.byteswap()
    return samples

def audio_onsets(path, hop=0.01, rate=8000, min_gap=0.1):
    """Onsets (sudden rises in loudness) in a piece of music, in seconds. A plain energy detector: loudness every 10 ms in dB, the rise from
    one step to the next, kept where it is a local peak standing well above the local median rise. It finds drum hits, plucks and clicks;
    it misses soft entries (pads, strings, slow fades) and knows nothing of tempo, bars or downbeats."""
    import math
    x = decode_mono(path, rate); n = max(1, int(hop * rate)); energy = []
    for k in range(0, len(x) - n + 1, n):
        energy.append(10 * math.log10(sum(v * v for v in x[k:k + n]) / n + 1.0))
    if len(energy) < 3: return []
    top = max(energy); rise = [0.0] + [max(0.0, energy[k] - energy[k - 1]) for k in range(1, len(energy))]
    out, w = [], 50
    for k in range(1, len(rise) - 1):
        r = rise[k]
        if r < 3 or energy[k] < top - 45 or r < rise[k - 1] or r < rise[k + 1]: continue
        local = sorted(rise[max(0, k - w):k + w]); med = local[len(local) // 2]
        if r >= med + 6 and (not out or k * hop - out[-1] >= min_gap): out.append(round(k * hop, 3))
    return out

def measure_loudness(path, chain=""):
    """Integrated loudness and true peak of a file's sound (ffmpeg loudnorm, first pass): a dict with input_i, input_tp, input_lra, input_thresh, target_offset; or None."""
    af = (chain + "," if chain else "") + "loudnorm=print_format=json"
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af", af, "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr)
    try: return json.loads(m[-1]) if m else None
    except ValueError: return None

def gain_expr(points):
    """A volume over time as an ffmpeg expression in t: [(seconds, gain)] joined by straight lines, flat before the first and after the last.
    Written as a sum of pieces, not nested ifs, so long envelopes stay parseable."""
    pts = sorted(points, key=lambda p: p[0])      # by time only: two points at the same second keep their order (a step)
    if not pts: return "1"
    terms = [f"lt(t,{pts[0][0]:.3f})*{pts[0][1]:.4f}"]
    for (t0, g0), (t1, g1) in zip(pts, pts[1:]):
        if t1 <= t0: continue
        seg = f"{g0:.4f}" if abs(g1 - g0) < 1e-6 else f"({g0:.4f}+({g1 - g0:.4f})*(t-{t0:.3f})/{t1 - t0:.3f})"
        terms.append(f"gte(t,{t0:.3f})*lt(t,{t1:.3f})*{seg}")
    terms.append(f"gte(t,{pts[-1][0]:.3f})*{pts[-1][1]:.4f}")
    return "+".join(terms)

def merge_ranges(ranges, gap=0.0):
    """[(start, end)] sorted and merged; ranges closer than `gap` seconds become one."""
    out = []
    for s, e in sorted(ranges):
        if out and s <= out[-1][1] + gap: out[-1] = (out[-1][0], max(out[-1][1], e))
        else: out.append((s, e))
    return out

def subtract_ranges(whole, bad):
    """The parts of the ranges `whole` not covered by any range in `bad`."""
    out, bad = [], merge_ranges(bad)
    for s, e in whole:
        cur = s
        for bs, be in bad:
            if be <= cur or bs >= e: continue
            if bs > cur: out.append((cur, bs))
            cur = max(cur, be)
        if cur < e: out.append((cur, e))
    return out

def speech_activity(path, min_pause=0.15, hop=0.01, rate=8000):
    """Where a recording is speaking and where it pauses, from its loudness every 10 ms (one voice, nothing under it).
    The threshold sits a quarter of the way from the quiet floor (3rd percentile) to the loud level (95th percentile), so it follows the
    recording's own noise. Returns {"seconds", "speech": [(start, end)], "pauses": [(start, end)] between speech runs, at least `min_pause`
    long, "floor_db", "peak_db", "threshold_db"}; None if there is no sound. Music or room noise under the voice hides the pauses."""
    import math
    x = decode_mono(path, rate); n = max(1, int(hop * rate))
    if len(x) < n * 3: return None
    db = []
    for k in range(0, len(x) - n + 1, n):
        seg = x[k:k + n]; db.append(10 * math.log10(sum(v * v for v in seg) / n + 1.0))
    order = sorted(db); floor = order[len(order) * 3 // 100]; peak = order[min(len(order) - 1, len(order) * 95 // 100)]
    if peak - floor < 6: return None
    thr = floor + 0.25 * (peak - floor); loud = [v >= thr for v in db]
    runs, k = [], 0      # loud runs, dropping clicks shorter than 30 ms
    while k < len(loud):
        if loud[k]:
            j = k
            while j < len(loud) and loud[j]: j += 1
            if (j - k) * hop >= 0.03: runs.append((k * hop, j * hop))
            k = j
        else: k += 1
    if not runs: return None
    merged = [runs[0]]
    for s, e in runs[1:]:
        if s - merged[-1][1] < min_pause: merged[-1] = (merged[-1][0], e)
        else: merged.append((s, e))
    return {"seconds": round(len(x) / rate, 3), "speech": [(round(s, 2), round(e, 2)) for s, e in merged],
            "pauses": [(round(a[1], 2), round(b[0], 2)) for a, b in zip(merged, merged[1:])],
            "floor_db": round(floor, 1), "peak_db": round(peak, 1), "threshold_db": round(thr, 1)}

# ---- Beat tracking (roughcut --snap-to-beats). Standard library + ffmpeg; about 1-3 s for a 3-minute song. ----
BEAT_FPS = 100                         # onset envelope frames per second (10 ms)
BEAT_MIN_CONFIDENCE, BEAT_MIN_HALF = 0.2, 0.1     # below these there is no steady pulse to cut to (calibrated on real music: see CHANGELOG)

def band_envelopes(path, fps=BEAT_FPS):
    """Energy over time in four bands (below 150 Hz, around 400 Hz, around 1.6 kHz, above 3.5 kHz) at `fps` frames a second.
    ffmpeg does the work: squares each band, smooths it below 20 Hz and resamples, so Python only sees a few thousand numbers a minute."""
    import array
    sq = "aeval=val(0)*val(0),lowpass=f=20,lowpass=f=20"
    fc = (f"[0:a]aresample=11025,pan=mono|c0=0.5*c0+0.5*c1,asplit=4[a][b][c][d];[a]lowpass=f=150,{sq}[A];[b]bandpass=f=400:width_type=q:w=1,{sq}[B];"
          f"[c]bandpass=f=1600:width_type=q:w=1,{sq}[C];[d]highpass=f=3500,{sq}[D];[A][B][C][D]amerge=inputs=4,aresample={fps}[o]")
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-filter_complex_threads", "4", "-i", str(path), "-vn", "-filter_complex", fc, "-map", "[o]", "-f", "f32le", "-"], capture_output=True)
    x = array.array("f"); x.frombytes(r.stdout[: len(r.stdout) // 16 * 16])
    if sys.byteorder == "big": x.byteswap()
    return [list(x[b::4]) for b in range(4)]

def onset_envelope(bands, fps=BEAT_FPS, dead_zone=1.0):
    """Spectral flux in four bands: per band the rise in dB over 20 ms, less a 1 dB dead zone (so the slow ripple of a sustained sound counts
    for nothing), summed; then a 1 s moving average is taken off and the result scaled to unit spread. All zeros if nothing rises."""
    import math
    n = len(bands[0]) if bands else 0; o = [0.0] * n
    for e in bands:
        eps = 1e-3 * sum(e) / max(n, 1) + 1e-12
        L = [10 * math.log10(max(v, 0.0) + eps) for v in e]
        for k in range(2, n):
            d = L[k] - L[k - 2] - dead_zone
            if d > 0: o[k] += d
    w, cs = fps // 2, [0.0]
    for v in o: cs.append(cs[-1] + v)
    h = [o[k] - (cs[min(n, k + w)] - cs[max(0, k - w)]) / (min(n, k + w) - max(0, k - w)) for k in range(n)]
    sd = math.sqrt(sum(v * v for v in h) / max(n, 1))
    return [v / sd for v in h] if sd > 1e-9 else [0.0] * n

def _autocorr(o, lags):
    return {l: sum(a * b for a, b in zip(o, o[l:])) / max(len(o) - l, 1) for l in lags}

def estimate_tempo(o, fps=BEAT_FPS, lo=60, hi=180):
    """Tempo from the autocorrelation of an onset envelope, between lo and hi BPM. Each lag is weighted by a log-normal preference
    around 120 BPM (one octave wide) and helped by its double, which steers away from half- or two-thirds-tempo answers.
    Returns (bpm, confidence, lag in frames); confidence is the autocorrelation at that lag over the one at 0 (1 = a metronome, ~0 = no pulse)."""
    import math
    lmin, lmax = int(60 * fps / hi), int(math.ceil(60 * fps / lo))
    if len(o) < 4 * lmax: return 0.0, 0.0, 0.0
    r = _autocorr(o, [0] + list(range(lmin - 1, 2 * lmax + 3)))
    if r[0] <= 0: return 0.0, 0.0, 0.0
    def score(l): return (r[l] + 0.5 * r[2 * l] + 0.25 * (r[2 * l - 1] + r[2 * l + 1])) * math.exp(-0.5 * math.log2(60 * fps / l / 120) ** 2)
    best = max(range(lmin, lmax + 1), key=score)
    a, b, c = r[best - 1], r[best], r[best + 1]; den = a - 2 * b + c
    lag = best + (max(-0.5, min(0.5, 0.5 * (a - c) / den)) if den < 0 else 0.0)
    return 60 * fps / lag, r[best] / r[0], lag

def _dp_beats(o, period, tightness=100.0):
    """Beat times (frames) by dynamic programming (Ellis 2007): each beat is an onset peak, and the gap to the previous beat is pulled
    towards `period` by a log-squared penalty, so the beats follow small tempo drift without jumping to every loud note."""
    import math
    n, P = len(o), period; sd = max(1.0, P / 32); half = int(3 * sd)
    if not n: return []
    win = [math.exp(-0.5 * (k / sd) ** 2) for k in range(-half, half + 1)]
    loc = [sum(o[k + j - half] * win[j] for j in range(len(win)) if 0 <= k + j - half < n) for k in range(n)]
    dmin, dmax = max(1, int(round(P / 2))), int(round(2 * P))
    pen = {d: tightness * math.log(d / P) ** 2 for d in range(dmin, dmax + 1)}
    C, back = loc[:], [-1] * n
    for t in range(dmin, n):
        best, bd = -1e18, -1
        for d in range(dmin, min(dmax, t) + 1):
            v = C[t - d] - pen[d]
            if v > best: best, bd = v, d
        if best > 0: C[t] = loc[t] + best; back[t] = t - bd
    t = max(range(max(0, n - int(P) - 1), n), key=lambda k: C[k]); beats = []
    while t >= 0: beats.append(t); t = back[t]
    return beats[::-1]

def track_beats(path, fps=BEAT_FPS):
    """Tempo and beats of a piece of music: {"bpm", "confidence", "half_confidence", "steady", "beats": [seconds]}.
    Onset envelope from four-band spectral flux (ffmpeg does the filtering), tempo by autocorrelation (60-180 BPM), beats by dynamic
    programming. `half_confidence` is the weaker of the two halves' autocorrelation at that same tempo, so a pulse that holds in only
    part of the song does not count. `steady` is False when there is no pulse worth cutting to (ambient, rubato, free time): then do not snap."""
    o = onset_envelope(band_envelopes(path, fps), fps)
    bpm, conf, lag = estimate_tempo(o, fps)
    if not bpm: return {"bpm": 0.0, "confidence": 0.0, "half_confidence": 0.0, "steady": False, "beats": []}
    L, h, halves = int(round(lag)), len(o) // 2, []
    for part in (o[:h], o[h:]):
        r = _autocorr(part, [0, L - 1, L, L + 1]); halves.append(max(r[L - 1], r[L], r[L + 1]) / r[0] if r[0] > 0 else 0.0)
    steady = conf >= BEAT_MIN_CONFIDENCE and min(halves) >= BEAT_MIN_HALF
    beats = [round(max(0.0, b / fps - 0.007), 3) for b in _dp_beats(o, lag)] if steady else []      # 7 ms: the smoothing filters' delay, measured on click tracks
    return {"bpm": round(bpm, 1), "confidence": round(conf, 2), "half_confidence": round(min(halves), 2), "steady": steady, "beats": beats}

def momentary_loudness(path):
    """EBU R128 momentary loudness (400 ms window) every 0.1 s of a file's sound: [(seconds, LUFS)], from ffmpeg ebur128. [] without sound."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af", "ebur128=metadata=1,ametadata=mode=print:key=lavfi.r128.M:file=-", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    out, at = [], None
    for line in r.stdout.splitlines():
        m = re.search(r"pts_time:([\d.]+)", line)
        if m: at = float(m[1]); continue
        m = re.search(r"lavfi\.r128\.M=(-?[\d.]+|-inf|nan)", line)
        if m and at is not None:
            try: v = float(m[1])
            except ValueError: v = -120.0
            out.append((round(at, 2), max(v, -120.0) if v == v else -120.0)); at = None
    return out
