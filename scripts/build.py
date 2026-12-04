#!/usr/bin/env python3
"""Check that every entry of the structure library is well formed, and generate the documents people read from it. Run it after changing data/.
Checks both libraries, data/structures (English) and data/zh/structures (Chinese), and that they match each other;
writes docs/STRUCTURES.md (English) and docs/STRUCTURES.zh.md (Chinese).
Usage: build.py            check + generate; exit code 0 = everything is valid
       build.py --links    also try every source URL to see whether it still opens (slow, needs the internet)"""
import argparse, json, os, re, shutil, subprocess, sys
from common import ArgumentParser      # usage errors exit 1: exit 2 means "waiting for an answer"
from common import (ROOT, LANG, LANGS, MESSAGES, KEY_TO_ZH, VALUE_TO_ZH, lib_dir, load_library, sort_key, to_en, t, join, labels,
                    KINDS, DRIVERS, TYPES, SHOT_SIZES, CAMERA_MOVES, CUT_INS, MUSIC_CUES, RHYTHM_TRENDS, AI_JOINS, add_lang_arg)
# Fields that are not text: they must hold the same value in both libraries
NON_TEXT = {"id", "kind", "drivers", "type_tags", "rhythm_trend", "conflicts_with", "length_range_seconds", "position", "shot_seconds",
            "first_shot_max_seconds", "pause", "shot_size", "camera", "cut_in", "music", "ai_join", "checked", "types_reviewed",
            "common_uses", "serial", "url", "source_url"}

def rel(path): return path.relative_to(ROOT).as_posix()

def field_name(key): return KEY_TO_ZH.get(key, key) if LANG == "zh" else key

def check_entry(f, errors):
    try: s = json.loads(f.read_text(encoding="utf-8"))
    except ValueError as e: errors.append(t("build.not_json", file=f.name, err=e)); return
    sid = s.get("id", "?")
    def bad(problem): errors.append(t("build.entry_problem", id=sid, name=s.get("name", ""), problem=problem))
    if sid != f.stem: bad(t("build.id_mismatch", file=f.name))
    for k in ("name", "summary"):
        if not s.get(k): bad(t("build.missing_field", field=field_name(k)))
    if s.get("kind") not in KINDS: bad(t("build.bad_kind", allowed=join(labels("kind", KINDS))))
    if not s.get("drivers") or [x for x in s["drivers"] if x not in DRIVERS]: bad(t("build.bad_drivers", allowed=join(labels("drivers", DRIVERS))))
    if [x for x in s.get("type_tags") or [] if x not in TYPES]: bad(t("build.bad_type_tags", allowed=join(labels("types", TYPES))))
    if s.get("rhythm_trend") and s["rhythm_trend"] not in RHYTHM_TRENDS: bad(t("build.bad_trend", allowed=join(labels("rhythm_trend", RHYTHM_TRENDS))))
    for o in (s.get("sources") or []) + (s.get("craft_sources") or []):
        if not o.get("title"): bad(t("build.source_no_title"))
        if o.get("url") and not str(o["url"]).startswith(("http://", "https://")): bad(t("build.source_bad_url", url=str(o["url"])[:30]))
        if "checked" in o and not isinstance(o["checked"], bool): bad(t("build.source_bad_checked"))
    if s.get("kind") != "skeleton": return
    beats = s.get("beats") or []; span = s.get("length_range_seconds")
    if len(beats) < 2: bad(t("build.too_few_beats"))
    if not (isinstance(span, list) and len(span) == 2 and all(isinstance(x, (int, float)) for x in span) and span[0] <= span[1]): bad(t("build.bad_length_range"))
    names = [b.get("name") for b in beats]
    if len(set(names)) != len(names) or not all(names): bad(t("build.bad_beat_names"))
    for n in s.get("must_keep") or []:
        if not any(n in m for m in names if m): bad(t("build.bad_must_keep", name=n))
    if beats and (beats[0].get("craft") or {}).get("music") in ("stop", "out"): bad(t("build.bad_first_music"))
    for b in beats:
        if not b.get("function"): bad(t("build.beat_no_function", beat=b.get("name")))
        pos = b.get("position")
        if pos is not None and not (isinstance(pos, list) and len(pos) == 2 and 0 <= pos[0] < pos[1] <= 100): bad(t("build.beat_bad_position", beat=b.get("name")))
        craft = b.get("craft") or {}
        for k, allowed in (("camera", CAMERA_MOVES), ("cut_in", CUT_INS), ("music", MUSIC_CUES), ("ai_join", AI_JOINS)):
            if k in craft and craft[k] not in allowed: bad(t("build.beat_bad_craft", beat=b.get("name"), field=field_name(k), allowed=join(labels(k, allowed))))
        if [v for v in craft.get("shot_size") or [] if v not in SHOT_SIZES]:
            bad(t("build.beat_bad_craft", beat=b.get("name"), field=field_name("shot_size"), allowed=join(labels("shot_size", SHOT_SIZES))))

def check_library(d):
    errors = []
    for f in sorted(d.glob("*.json")):
        try: check_entry(f, errors)
        except Exception as e: errors.append(t("build.check_crashed", file=f.name, kind=type(e).__name__, err=e))
    return errors

def check_risks(f):
    try:
        for x in to_en(json.loads(f.read_text(encoding="utf-8"))): re.compile(x["pattern_match"]); x["category"]; x["note"]
    except Exception as e: return [t("build.risks_bad", file=rel(f), err=e)]
    return []

def compare(loc, en, zh, path, out, dirs):
    """Walk an English entry and its Chinese twin side by side: same keys, same list lengths, same non-text values."""
    where = f"{loc} {path}" if path else loc
    if isinstance(en, dict) and isinstance(zh, dict):
        only_en = [k for k in en if k not in zh]; only_zh = [k for k in zh if k not in en]
        if only_en or only_zh: out.append(t("build.parity_keys", loc=where, only_en=join(only_en) or "—", only_zh=join(only_zh) or "—", **dirs))
        for k in en:
            if k not in zh: continue
            sub = f"{path}.{k}" if path else k
            if k in NON_TEXT:
                a, b = (json.dumps(v, ensure_ascii=False, sort_keys=True) for v in (en[k], zh[k]))
                if a != b: out.append(t("build.parity_value", loc=f"{loc} {sub}", en=a, zh=b, **dirs))
            else: compare(loc, en[k], zh[k], sub, out, dirs)
    elif isinstance(en, list) and isinstance(zh, list):
        if len(en) != len(zh): out.append(t("build.parity_length", loc=where, n_en=len(en), n_zh=len(zh), **dirs)); return
        for i, (a, b) in enumerate(zip(en, zh)): compare(loc, a, b, f"{path}[{i}]", out, dirs)
    elif isinstance(en, (dict, list)) or isinstance(zh, (dict, list)): out.append(t("build.parity_shape", loc=where, **dirs))

def check_parity():
    """Both libraries must hold the same entries with the same shape; only the text differs."""
    en_dir, zh_dir = lib_dir("en"), lib_dir("zh"); dirs = {"en_dir": rel(en_dir), "zh_dir": rel(zh_dir)}
    en_ids, zh_ids = ({f.stem for f in d.glob("*.json")} for d in (en_dir, zh_dir))
    out = []
    for have, lack, ids in ((zh_dir, en_dir, zh_ids - en_ids), (en_dir, zh_dir, en_ids - zh_ids)):
        if ids: out.append(t("build.parity_missing_ids", dir=rel(lack), other=rel(have), ids=join(sorted(ids, key=sort_key))))
    for sid in sorted(en_ids & zh_ids, key=sort_key):
        try: en, zh = (json.loads((d / f"{sid}.json").read_text(encoding="utf-8")) for d in (en_dir, zh_dir))
        except ValueError: continue      # already reported as not valid JSON
        compare(sid, en, zh, "", out, dirs)
    return out

def tl(lang, msg_id, **kw):
    """A message in the given language: each document is written in its own language, whatever LANG is."""
    return MESSAGES[msg_id][lang].format(**kw)

def write_doc(lang, entries):
    def m(msg_id, **kw): return tl(lang, "build.doc_" + msg_id, **kw)
    def lab(vocab, code): return VALUE_TO_ZH.get(vocab, {}).get(code, code) if lang == "zh" else code
    def jn(items): return ("、" if lang == "zh" else ", ").join(str(x) for x in items)
    def count(kind): return sum(s["kind"] == kind for s in entries)
    out = [m("title"), "", m("intro", n=len(entries), skeletons=count("skeleton"), addons=count("addon"), archetypes=count("archetype")), "",
           m("about_skeleton"), m("about_addon"), m("about_archetype"), "", m("contents"), "", m("table_head"), "|---|---|---|---|"]
    out += [f"| [{s['id']}](#{s['id'].lower()}) | {s['name']} | {lab('kind', s['kind'])} | {s.get('summary', '')} |" for s in entries]
    for s in entries:
        tags = s.get("type_tags"); types = [lab("types", x) for x in tags] if tags else (s.get("suits") or [])
        out += ["", f"## {s['id']}", "", m("heading", name=s["name"], kind=lab("kind", s["kind"])), "",
                m("drivers_line", drivers=jn(lab("drivers", x) for x in s.get("drivers") or []), length=s.get("length_range_seconds", "—"), types=jn(types) or "—"),
                m("originator", text=s.get("originator", "")), m("what", text=s.get("summary", ""))]
        if s.get("not_for"): out.append(m("not_for", text=s["not_for"]))
        if s.get("rhythm_trend"):
            out.append(m("rhythm", trend=lab("rhythm_trend", s["rhythm_trend"])) + (m("first_shot", n=s["first_shot_max_seconds"]) if s.get("first_shot_max_seconds") else ""))
        if s.get("beats"):
            out.append(m("beats_estimated" if s.get("position_source") or s.get("beats_source") else "beats"))
            for b in s["beats"]:
                pos = f"{b['position'][0]}–{b['position'][1]}%" if b.get("position") else m("no_position")
                ex = b.get("example")
                out.append(m("beat", name=b["name"], pos=pos, function=b.get("function", "")) + (m("example", film=ex["film"], what=ex["what_happens"]) if ex else ""))
                craft = b.get("craft")
                if craft:
                    out.append(m("craft", sizes=jn(lab("shot_size", x) for x in craft.get("shot_size") or []), camera=lab("camera", craft.get("camera", "")),
                                 seconds=craft.get("shot_seconds"), cut_in=lab("cut_in", craft.get("cut_in", "")), pause=m("pause") if craft.get("pause") else "",
                                 music=lab("music", craft.get("music", "")), why=craft.get("why", ""), ai_join=lab("ai_join", craft.get("ai_join", "")),
                                 failure=craft.get("ai_failure", ""), workaround=craft.get("ai_workaround", ""), basis=craft.get("basis", m("basis_default"))))
        for key in ("how_to_compress", "full_length_layout", "ai_video_notes", "related"):
            if s.get(key): out.append(m("extra", key=m("key_" + key), text=s[key]))
        if s.get("common_mistakes"): out.append(m("mistakes", items=m("mistakes_sep").join(s["common_mistakes"])))
        for o in (s.get("sources") or []) + (s.get("craft_sources") or []):
            out.append(m("source", title=o.get("title", ""), url=o.get("url", "")) + ("" if o.get("checked", True) else m("unchecked")))
        if not s.get("sources"): out.append(m("no_source"))
    f = ROOT / "docs" / ("STRUCTURES.md" if lang == "en" else "STRUCTURES.zh.md"); new = "\n".join(out) + "\n"
    if not f.exists() or f.read_text(encoding="utf-8") != new:      # leave the file alone if nothing changed
        with open(f, "w", encoding="utf-8", newline="\n") as h: h.write(new)

def main():
    p = ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--links", action="store_true", help=t("build.help_links"))
    add_lang_arg(p)
    a, _ = p.parse_known_args()      # the old program ignored arguments it did not know
    other = "zh" if LANG == "en" else "en"
    errors = check_library(lib_dir())
    errors += [t("build.in_other_library", dir=rel(lib_dir(other)), problem=x) for x in check_library(lib_dir(other))]
    for lang in (LANG, other): errors += check_risks(ROOT / "data" / ("risks.json" if lang == "en" else "zh/risks.json"))
    errors += check_parity()
    if errors:      # report what is wrong first and generate nothing (bad data cannot be turned into a document anyway)
        for x in errors: print(t("build.problem", problem=x))
        print(t("build.failed_not_updated", n=len(errors))); sys.exit(1)
    libs = {lang: load_library(lang) for lang in LANGS}
    for lang in LANGS: write_doc(lang, libs[lang])
    entries = libs[LANG]; skeletons = [s for s in entries if s["kind"] == "skeleton"]; beats = [b for s in skeletons for b in s["beats"]]
    print(t("build.summary_entries", n=len(entries), skeletons=len(skeletons), addons=sum(s["kind"] == "addon" for s in entries),
            archetypes=sum(s["kind"] == "archetype" for s in entries), sourced=sum(bool(s.get("sources")) for s in entries)))
    print(t("build.summary_beats", n=len(beats), examples=sum(bool(b.get("example")) for b in beats), positions=sum(bool(b.get("position")) for b in beats),
            crafts=sum(bool(b.get("craft")) for b in beats)))
    if a.links and not shutil.which("curl"): print(t("build.no_curl"))
    elif a.links:      # the URLs are the same in both libraries, so check them once
        urls = sorted({o["url"] for s in entries for o in (s.get("sources") or []) + (s.get("craft_sources") or []) if str(o.get("url", "")).startswith("http")}
                      | {b["example"]["source_url"] for b in beats if b.get("example") and str(b["example"].get("source_url", "")).startswith("http")})
        dead = [u for u in urls if subprocess.run(["curl", "-sL", "-o", os.devnull, "-m", "15", "-A", "Mozilla/5.0", "-w", "%{http_code}", u], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout not in ("200", "403", "429")]
        print(t("build.links_dead" if dead else "build.links", n=len(urls), dead=len(dead)))
        for u in dead: print("  " + u)
    for x in errors: print(t("build.problem", problem=x))
    print(t("build.all_ok") if not errors else t("build.n_problems", n=len(errors)))
    sys.exit(1 if errors else 0)

if __name__ == "__main__": main()
