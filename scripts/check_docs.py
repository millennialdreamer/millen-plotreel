#!/usr/bin/env python3
"""Do the English, Chinese and Japanese documents still have the same shape?

Usage: check_docs.py        exit code 1 if a file is missing or the three differ

For every English document it compares the Chinese and Japanese copies section by section: the same number of headings,
at the same levels, and the same number of table rows in each section. It cannot tell whether the words mean the same thing;
it catches the common accident: one language was edited and the others were not. English is authoritative: change it first,
then the other two.

The reference pages (references/<name>.md, zh/references/<name>.zh.md, ja/references/<name>.ja.md) are compared the same
way, and each must be linked from the SKILL file of its language: SKILL.md stays short and points to them, so a page it
does not link is a rule the agent never reads. Relative links in the SKILL files and reference pages must point to a file."""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TRIPLES = [
    ("SKILL.md", "zh/SKILL.zh.md", "ja/SKILL.ja.md"),
    ("README.md", "README.zh.md", "README.ja.md"),
    ("CONTRIBUTING.md", "zh/CONTRIBUTING.zh.md", "ja/CONTRIBUTING.ja.md"),
]
SKILLS = {"en": ("SKILL.md", "references", ".md"), "zh": ("zh/SKILL.zh.md", "zh/references", ".zh.md"), "ja": ("ja/SKILL.ja.md", "ja/references", ".ja.md")}

def reference_names(root, lang):
    _, folder, suffix = SKILLS[lang]
    return sorted(p.name[:-len(suffix)] for p in (root / folder).glob("*" + suffix) if lang != "en" or p.name.count(".") == 1)

def triples(root):
    return TRIPLES + [(f"references/{n}.md", f"zh/references/{n}.zh.md", f"ja/references/{n}.ja.md") for n in reference_names(root, "en")]

def shape(root, rel):
    """[(heading level, table rows)] per section, in order; None if the file is missing."""
    try: text = (root / rel).read_text(encoding="utf-8")
    except FileNotFoundError: return None
    text = re.sub(r"\A---\n[\s\S]*?\n---\n", "", text)          # skill front matter
    text = re.sub(r"(?ms)^```.*?^```", "", text)                 # code blocks may hold '#' and '|'
    out = [[0, 0]]
    for line in text.splitlines():
        m = re.match(r"(#{1,6}) ", line)
        if m: out.append([len(m[1]), 0])
        elif line.lstrip().startswith("|"): out[-1][1] += 1
    return [tuple(x) for x in out]

def links(root, rel):
    """Relative link targets in a document (no web links, no anchors), outside code blocks."""
    try: text = (root / rel).read_text(encoding="utf-8")
    except FileNotFoundError: return []
    text = re.sub(r"(?ms)^```.*?^```", "", text)
    return [t.split("#")[0] for t in re.findall(r"\]\(([^)\s]+)\)", text) if not re.match(r"[a-z]+:|#", t)]

def check(root=ROOT):
    problems = []
    for triple in triples(root):
        shapes = [shape(root, rel) for rel in triple]
        problems += [f"missing: {rel}" for rel, s in zip(triple, shapes) if s is None]
        if None in shapes or shapes[0] == shapes[1] == shapes[2]: continue
        i = next(i for i in range(max(map(len, shapes))) if len({tuple(s[i:i + 1]) for s in shapes}) > 1)
        detail = " / ".join(f"{rel}: {len(s) - 1} sections, from section {i}: {s[i:i + 2]}" for rel, s in zip(triple, shapes))
        problems.append(f"differ at section {i} (heading level, table rows): {detail}")
    english = set(reference_names(root, "en"))
    for lang, (skill, folder, suffix) in SKILLS.items():
        problems += [f"no English original: {folder}/{n}{suffix}" for n in reference_names(root, lang) if n not in english]
        linked = {(root / skill).parent.joinpath(t).resolve() for t in links(root, skill)}
        problems += [f"not linked from {skill}: {folder}/{n}{suffix}" for n in reference_names(root, lang)
                     if (root / folder / f"{n}{suffix}").resolve() not in linked]
        for rel in [skill] + [f"{folder}/{n}{suffix}" for n in reference_names(root, lang)]:
            problems += [f"broken link in {rel}: {t}" for t in links(root, rel) if not (root / rel).parent.joinpath(t).exists()]
    return problems

if __name__ == "__main__":
    found = check()
    for x in found: print("  " + x)
    print(f"ok: {len(triples(ROOT))} documents in three languages have the same sections and tables; every reference page is linked from its SKILL" if not found else f"{len(found)} problem(s)")
    sys.exit(1 if found else 0)
