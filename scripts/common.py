"""Shared code: language, the structure library, vocabularies, local config, the risk list, calling an outside model, measuring video.
Standard library only; measuring video needs ffmpeg and ffprobe.

Language: English by default. Chinese with `--lang zh`, the environment variable PLOTREEL_LANG=zh, or "language": "zh" in local/local.json.
Inside the programs every field name and fixed value is English (scripts/terms.json). Files people write may use the
English or the Chinese names; `to_en` turns them into English on the way in, `to_lang` turns them back on the way out in
Chinese mode. Every sentence the programs print lives in scripts/messages.json in both languages."""
import json, os, pathlib, re, subprocess, sys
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
    Keys: model_command (PLOTREEL_LLM_CMD), risk_file (PLOTREEL_RISKS), language (PLOTREEL_LANG). Chinese key names work too."""
    f = ROOT / "local" / "local.json"; conf = {}
    if f.exists() and not os.environ.get("PLOTREEL_NO_LOCAL"):
        try: conf = {KEY_TO_EN.get(k, k): v for k, v in json.loads(f.read_text(encoding="utf-8")).items()}      # runs before to_en exists: top-level names only
        except ValueError: print("local/local.json is not valid JSON; ignoring it", file=sys.stderr)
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

def t(msg_id, **kw):
    """A sentence in the current language, with {placeholders} filled in."""
    m = MESSAGES.get(msg_id)
    if m is None: raise KeyError(f"message id not in scripts/messages.json: {msg_id}")
    s = m.get(LANG) or m["en"]
    return s.format(**kw) if kw else s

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

def read_answer(path, kind, required=()):
    """Read the answer file a sub-agent saved: code fences and chatter around it are fine; say what is wrong if not. Returns it with English names."""
    try: text = pathlib.Path(path).read_text(encoding="utf-8")
    except OSError: sys.exit(t("common.cannot_read_answer", path=path))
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

def speech_units(text, language):
    """How much there is to say. English: words (a number counts one word per two digits). Chinese and Japanese: every Han
    character and kana is one unit, a Latin word is one unit, a number is one unit per digit."""
    text = str(text or "")
    words = len(re.findall(r"[A-Za-z]+(?:['’][A-Za-z]+)*", text))
    digit_runs = [re.sub(r"[^0-9０-９]", "", m) for m in re.findall(r"[0-9０-９][0-9０-９.,]*", text)]
    if language == "en": return words + sum((len(d) + 1) // 2 for d in digit_runs if d)
    return len(re.findall(f"[{_HAN}{_KANA}]", text)) + words + sum(len(d) for d in digit_runs)
