#!/usr/bin/env python3
"""Pick skeletons from the structure library by length, type and limits: three skeletons that drive the story differently, plus add-ons to layer on.
Usage: pick.py --seconds 60 --type no-dialogue [--type stream] [--limit realistic] [--need-mood] [--count 3] [--json]"""
import argparse, math, sys
from common import ArgumentParser      # usage errors exit 1: exit 2 means "waiting for an answer"
from common import (load_library, TYPES, LIMITS, split_list, main_driver, rhythm_driven, t, join, labels, to_code,
                    parse_vocab, dump_json, add_lang_arg)

def length_score(seconds, span):
    """Score how well the length suits a skeleton's range; returns (score, reason). Score 0 means it does not suit at all."""
    if not span or span[0] is None or span[1] is None: return 1, t("pick.length_missing")
    lo, hi = span
    if lo <= seconds <= hi:
        mid = math.sqrt(max(lo, 1) * hi); width = math.log(max(hi, 2) / max(lo, 1)) or 1
        return 3 + max(0, 1 - abs(math.log(seconds / mid)) / width), t("pick.length_fits", lo=lo, hi=hi)
    if lo / 2 <= seconds <= hi * 2: return 1, t("pick.length_edge", lo=lo, hi=hi)
    return 0, ""

def main():
    p = ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--seconds", "--秒", dest="seconds", type=int, required=True)
    p.add_argument("--type", "--类型", dest="types", action="extend", nargs="+", default=[], help=t("pick.help_types", allowed=join(labels("types", TYPES))))
    p.add_argument("--limit", "--限制", dest="limits", action="extend", nargs="+", default=[], help=t("pick.help_limits", allowed=join(labels("limits", LIMITS))))
    p.add_argument("--need-mood", "--want-stream", "--要意识流", dest="need_mood", action="store_true", help=t("pick.help_need_mood"))
    p.add_argument("--count", "-n", "--几个", dest="count", type=int, default=3)
    p.add_argument("--json", action="store_true")
    add_lang_arg(p)
    a = p.parse_args()
    a.types = parse_vocab("types", a.types)
    a.limits = [to_code("limits", x) for x in split_list(a.limits)]
    for x in a.limits:
        if x not in LIMITS: print(t("pick.limit_unknown", limit=x, allowed=join(labels("limits", LIMITS))), file=sys.stderr)
    library = load_library()
    candidates, fillers = [], []
    for s in library:
        if s.get("kind") != "skeleton": continue
        score, length_reason = length_score(a.seconds, s.get("length_range_seconds"))
        if score == 0: continue
        if any(x in (s.get("conflicts_with") or []) for x in a.limits): continue
        if "one-location" in a.limits and s["id"] in ("D3", "D9", "A3", "C8"): continue      # these need a change of place by nature
        if "one-person" in a.limits and s["id"] in ("D4", "G4", "F2"): continue
        matched = [x for x in a.types if x in (s.get("type_tags") or [])]
        reasons = [length_reason] + ([t("pick.type_matches", types=join(labels("types", matched)))] if matched else [t("pick.type_unmarked")])
        if s["id"].startswith("N") or not s.get("types_reviewed"): score -= 1.5; reasons.append(t("pick.niche"))
        per_beat = a.seconds / max(len(s.get("beats") or [1]), 1)
        if per_beat < 2: continue
        if per_beat < 4: score -= 1.5; reasons.append(t("pick.many_beats", n=len(s["beats"])))
        (candidates if matched or not a.types else fillers).append((score + (2 + (1.5 if set(s.get("type_tags") or ["?"]) <= set(a.types) else 0.8 * len(matched)) + (1 if (s.get("type_tags") or [""])[0] == a.types[0] else 0) + (1 if s.get("common_uses") else 0) if matched else 0) + (0.3 if s.get("sources") else 0), s, reasons))
    candidates.sort(key=lambda x: -x[0]); fillers.sort(key=lambda x: -x[0])
    if len(candidates) < a.count: candidates += fillers      # only when too few fit the type, add those that fit the length alone
    chosen, used = [], set()
    if a.need_mood:
        for item in candidates:
            if rhythm_driven(item[1]):
                chosen.append(item); used.add(main_driver(item[1])); break
        else:
            print(t("pick.no_mood_skeleton"), file=sys.stderr)
    for item in candidates:                      # first take skeletons that drive the story differently
        if len(chosen) >= a.count: break
        dedicated = bool(a.types) and set(item[1].get("type_tags") or ["?"]) <= set(a.types)      # made for this type of film: not skipped for repeating a driver
        if item in chosen or (main_driver(item[1]) in used and not dedicated): continue
        chosen.append(item); used.add(main_driver(item[1]))
    for item in candidates:                      # not enough yet: fill up
        if len(chosen) >= a.count: break
        if item not in chosen: chosen.append(item)
    def addon_score(s):
        span = s.get("length_range_seconds"); fits = bool(span and span[0] <= a.seconds <= span[1])
        return (fits, not s["id"].startswith("N"), len(set(a.types) & set(s.get("type_tags") or [])))
    addons = [s for s in library if s.get("kind") == "addon" and s["id"] not in ("A15", "A13") and (not a.types or set(a.types) & set(s.get("type_tags") or []))]
    addons = sorted([s for s in addons if addon_score(s)[0]], key=addon_score, reverse=True)[:6]
    if a.json:
        print(dump_json({"skeleton": [dict(id=s["id"], name=s["name"], drivers=s.get("drivers"), reason=r) for _, s, r in chosen],
                         "addons": [dict(id=s["id"], name=s["name"]) for s in addons]}, indent=1)); return
    if not chosen: sys.exit(t("pick.none_found"))
    print(t("pick.header", seconds=a.seconds, types=join(labels("types", a.types)) or t("pick.not_said"), limits=join(labels("limits", a.limits)) or t("pick.no_limits")) + "\n")
    for i, (score, s, reasons) in enumerate(chosen, 1):
        print(t("pick.item_title", i=i, id=s["id"], name=s["name"], drivers=join(labels("drivers", s.get("drivers") or ["?"]))))
        print(t("pick.item_what", summary=s.get("summary", "")))
        print(t("pick.item_why", reasons=join(reasons, t("pick.reason_sep"))))
        if s.get("not_for"): print(t("pick.item_not_for", text=s["not_for"]))
        if s.get("ai_video_notes"): print(t("pick.item_ai_notes", text=s["ai_video_notes"]))
        print(t("pick.item_next", id=s["id"], seconds=a.seconds) + "\n")
    if len({main_driver(s) for _, s, _ in chosen}) < len(chosen):
        print(t("pick.same_driver") + "\n")
    if addons:
        print(t("pick.addons", list=join(f"{s['id']} {s['name']}" for s in addons)))
if __name__ == "__main__": main()
