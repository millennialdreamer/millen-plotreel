#!/usr/bin/env python3
"""Do the English, Chinese and Japanese documents still have the same shape?

Usage: check_docs.py        exit code 1 if a file is missing or the three differ

For every English document it compares the Chinese and Japanese copies section by section: the same number of headings,
at the same levels, and the same number of table rows in each section. It cannot tell whether the words mean the same thing;
it catches the common accident: one language was edited and the others were not. English is authoritative: change it first,
then the other two."""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TRIPLES = [
    ("SKILL.md", "zh/SKILL.zh.md", "ja/SKILL.ja.md"),
    ("README.md", "README.zh.md", "README.ja.md"),
    ("CONTRIBUTING.md", "zh/CONTRIBUTING.zh.md", "ja/CONTRIBUTING.ja.md"),
]

def shape(rel):
    """[(heading level, table rows)] per section, in order; None if the file is missing."""
    try: text = (ROOT / rel).read_text(encoding="utf-8")
    except FileNotFoundError: return None
    text = re.sub(r"\A---\n[\s\S]*?\n---\n", "", text)          # skill front matter
    text = re.sub(r"(?ms)^```.*?^```", "", text)                 # code blocks may hold '#' and '|'
    out = [[0, 0]]
    for line in text.splitlines():
        m = re.match(r"(#{1,6}) ", line)
        if m: out.append([len(m[1]), 0])
        elif line.lstrip().startswith("|"): out[-1][1] += 1
    return [tuple(x) for x in out]

def check():
    problems = []
    for triple in TRIPLES:
        shapes = [shape(rel) for rel in triple]
        problems += [f"missing: {rel}" for rel, s in zip(triple, shapes) if s is None]
        if None in shapes or shapes[0] == shapes[1] == shapes[2]: continue
        i = next(i for i in range(max(map(len, shapes))) if len({tuple(s[i:i + 1]) for s in shapes}) > 1)
        detail = " / ".join(f"{rel}: {len(s) - 1} sections, from section {i}: {s[i:i + 2]}" for rel, s in zip(triple, shapes))
        problems.append(f"differ at section {i} (heading level, table rows): {detail}")
    return problems

if __name__ == "__main__":
    found = check()
    for x in found: print("  " + x)
    print(f"ok: {len(TRIPLES)} documents in three languages have the same sections and tables" if not found else f"{len(found)} problem(s)")
    sys.exit(1 if found else 0)
