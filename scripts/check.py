#!/usr/bin/env python3
"""Check a filled-in beat sheet. Anything that fails must be fixed before going further; rerun until everything passes.
Usage: check.py beat_sheet.json [--aigc]   exit code 0 = all passed, 1 = something failed"""
import argparse, re, sys
from common import ArgumentParser      # usage errors exit 1: exit 2 means "waiting for an answer"
from common import add_lang_arg, join, label, labels, load_library, load_risks, read_json, rhythm_driven, t, beat_names_other_lang
# Words for what the audience cannot see (thoughts, feelings, abstractions). Both lists apply to every picture, whatever the language.
INVISIBLE_ZH = ["他心里", "她心里", "心里想", "心里明白", "心里五味", "心里很", "心里一", "想起", "觉得", "回忆起", "后悔", "五味杂陈", "点点滴滴", "释然", "顿悟", "下定决心", "成长", "蜕变", "意识到", "感受到", "明白了", "内心", "升华", "命运", "经历了", "陷入沉思", "百感交集", "复杂的情绪", "若有所思"]
INVISIBLE_EN = ["realizes", "realises", "realized", "realised", "remembers", "remembered", "recalls", "feels", "felt", "decides", "decided", "makes up her mind", "makes up his mind",
                "inner", "deep down", "finally understands", "grows", "transformation", "regrets", "epiphany", "lost in thought",
                "mixed feelings", "mixed emotions", "bittersweet memories", "destiny", "fate", "comes to terms"]
# Whole words, any case; letters only count as word characters, so an English word inside Chinese text is still found
INVISIBLE_EN_RE = [(w, re.compile(r"(?<![A-Za-z])" + r"\s+".join(map(re.escape, w.split())) + r"(?![A-Za-z])", re.I)) for w in INVISIBLE_EN]
# The placeholder beats.py leaves in "opening_question" (Chinese and English templates)
OPENING_PLACEHOLDERS = ("前三秒观众欠着", "what question is the audience left with")
HARD_LINKS = {"but", "therefore"}
SOFT_LINKS = HARD_LINKS | {"variation", "faster", "slower", "pause"}
def strip_dialogue(picture): return re.sub(r"[「『“\"][^」』”\"]*[」』”\"]", "", picture)
def invisible_words(picture):
    clean = strip_dialogue(picture)
    return [w for w in INVISIBLE_ZH if w in clean] + [w for w, rx in INVISIBLE_EN_RE if rx.search(clean)]
def main():
    p = ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("beat_sheet"); p.add_argument("--aigc", action="store_true")
    add_lang_arg(p)
    a = p.parse_args()
    sheet = read_json(a.beat_sheet, "check.what_beat_sheet")
    lib = {x["id"]: x for x in load_library()}
    s = lib.get(sheet.get("skeleton"))
    failed, notes, passed = [], [], []
    sep = t("check.sep")
    def record(ok, name, detail=""):
        (passed if ok else failed).append(name if ok else t("check.fail_detail", name=name, detail=detail))
    if not s: sys.exit(t("check.no_skeleton", sid=sheet.get("skeleton")))
    beats = sheet.get("beats") or []
    total = sheet.get("seconds")
    # 1 seconds
    bad = []
    if not beats: bad.append(t("check.no_beats"))
    else:
        if beats[0].get("start") != 0: bad.append(t("check.first_not_zero"))
        if beats[-1].get("end") != total: bad.append(t("check.last_end", end=beats[-1].get("end"), total=total))
        for x, y in zip(beats, beats[1:]):
            if x.get("end") != y.get("start"): bad.append(t("check.gap", a=x["name"], b=y["name"]))
        for x in beats:
            if not isinstance(x.get("start"), int) or not isinstance(x.get("end"), int) or x["end"] <= x["start"]: bad.append(t("check.bad_seconds", name=x["name"]))
    record(not bad, t("check.seconds_ok"), sep.join(bad))
    # 2 every beat of the skeleton is there
    dropped = {(d.get("beat") or ""): (d.get("reason") or "") for d in sheet.get("merged_or_dropped") or []}
    def in_dropped(name): return any(name in k or k in name for k in dropped if k)
    sheet_names = [(x.get("name") or "") for x in beats]
    lib_names = [b["name"] for b in s.get("beats") or []]
    def short(name): return re.split(r"[（(]", name)[0].strip()
    # A sheet written in the other language: match it against the same beats' names in that language (same order)
    ref_names = lib_names
    other = beat_names_other_lang(s["id"])
    if (len(other) == len(lib_names) and not any(short(n) in m for n in lib_names for m in sheet_names)
            and any(short(n) and short(n) in m for n in other for m in sheet_names)):
        ref_names = other
    missing = [n for n, r in zip(lib_names, ref_names) if not any(short(r) in m for m in sheet_names) and not in_dropped(short(r)) and not in_dropped(r)]
    merged = [m for m in sheet_names if sum(short(r) in m for r in ref_names) > 1 and not any(in_dropped(short(r)) for r in ref_names if short(r) in m)]
    no_reason = [k for k, v in dropped.items() if len(v) < 6]
    def keep_ref(n):
        """A must-keep beat's name as it is written in the language being matched."""
        if ref_names is lib_names: return n
        i = next((i for i, b in enumerate(lib_names) if n == short(b) or n in b), None)
        return short(ref_names[i]) if i is not None else n
    gone = [n for n in s.get("must_keep") or [] if in_dropped(keep_ref(n)) or not any(keep_ref(n) in m for m in sheet_names)]
    said = []
    if missing: said.append(t("check.missing", names=join(missing)))
    if merged: said.append(t("check.merged", names=join(merged)))
    if no_reason: said.append(t("check.no_reason", names=join(no_reason)))
    if gone: said.append(t("check.must_keep_gone", names=join(gone)))
    record(not said, t("check.beats_ok"), sep.join(said))
    # 3 pictures are concrete
    bad = []
    for x in beats:
        if len((x.get("picture") or "")) < 12: bad.append(t("check.short_picture", name=x["name"]))
        hits = invisible_words((x.get("picture") or ""))
        if hits: bad.append(t("check.invisible", name=x["name"], words=join(hits)))
    record(not bad, t("check.pictures_ok"), sep.join(bad))
    # 4 opening hook
    bad = []
    owed = (sheet.get("opening_question") or "")
    if len(owed) < 6 or any(ph in (owed.lower() if isinstance(owed, str) else owed) for ph in OPENING_PLACEHOLDERS): bad.append(t("check.no_hook"))
    if beats and isinstance(beats[0].get("end"), int) and total and total <= 180 and beats[0]["end"] > max(10, total * 0.25):
        notes.append(t("check.first_beat_long", sec=beats[0]["end"]))
    record(not bad, t("check.hook_ok"), sep.join(bad))
    # 5 between beats
    by_rhythm = rhythm_driven(s)
    allowed = SOFT_LINKS if by_rhythm else HARD_LINKS
    def shown(v): return label("link", v) if isinstance(v, str) else v
    bad = [t("check.link_bad", name=x["name"], value=shown(x.get("link", ""))) for x in beats[1:] if x.get("link") not in allowed]
    record(not bad, t("check.links_ok_rhythm" if by_rhythm else "check.links_ok"),
           t("check.links_allowed", bad=sep.join(bad), allowed=join(sorted(labels("link", allowed)))))
    # 6 setups and payoffs
    for x in beats:
        for k in ("setups", "payoffs"):
            if isinstance(x.get(k), str): x[k] = [x[k]] if x[k].strip() else []      # written as one string: one thing, do not split it into characters
    planted, bad = [], []
    for x in beats:
        for item in x.get("payoffs") or []:
            if item not in planted: bad.append(t("check.payoff_unplanted", name=x["name"], item=item))
        planted += x.get("setups") or []
    paid = [item for x in beats for item in x.get("payoffs") or []]
    left = sheet.get("left_for_next_episode") or []
    unpaid = [item for item in planted if item not in paid and item not in left]
    if left and not s.get("serial") and "short-drama" not in (sheet.get("types") or []): notes.append(t("check.not_serial", items=join(left)))
    if unpaid: bad.append(t("check.unpaid", items=join(unpaid)))
    record(not bad, t("check.setups_ok"), sep.join(bad))
    # 7 ending
    record(len((sheet.get("ending_answer") or "")) >= 6, t("check.ending_ok"), t("check.ending_missing"))
    # addons
    addons = [k for k in sheet.get("addons") or [] if lib.get(k, {}).get("kind") != "addon"]
    if addons: failed.append(t("check.bad_addons", ids=join(addons)))
    # 8 departure from the idea
    record(bool(sheet.get("departs_from_idea")), t("check.departs_ok"), t("check.departs_missing"))
    # AIGC
    if a.aigc:
        risks = load_risks()
        for x in beats:
            if isinstance(x.get("end"), int) and x["end"] - x["start"] > 15:
                notes.append(t("check.ai_long_beat", name=x["name"], sec=x["end"] - x["start"]))
            for pattern, note in risks:
                if re.search(pattern, (x.get("picture") or "")): notes.append(t("check.ai_risk", name=x["name"], note=note))
        if s.get("ai_video_notes"): notes.append(t("check.ai_skeleton_notes", notes=s["ai_video_notes"]))
    print(t("check.header", sid=s["id"], name=s["name"], total=total)); print()
    for x in passed: print(t("check.pass_line", item=x))
    for x in failed: print(t("check.fail_line", item=x))
    if notes:
        print("\n" + t("check.notes_head"))
        for x in notes: print(f"  · {x}")
    print("\n" + t("check.footer", verdict=t("check.all_passed") if not failed else t("check.some_failed", n=len(failed))))
    sys.exit(1 if failed else 0)
if __name__ == "__main__": main()
