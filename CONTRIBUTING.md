# Contributing

The three most useful contributions: **correct an entry**, **add a real film example**, **add a structure**. Chinese version: [zh/CONTRIBUTING.zh.md](zh/CONTRIBUTING.zh.md); Japanese version: [ja/CONTRIBUTING.ja.md](ja/CONTRIBUTING.ja.md).

The documents (README, SKILL and its reference pages in `references/`, CONTRIBUTING) exist in English, Chinese and Japanese. Change the English first, then the other two; `python3 scripts/check_docs.py` checks that all three still have the same sections and tables.

## Every entry exists twice

Each structure is one file in English, `data/structures/<id>.json`, and one in Chinese, `data/zh/structures/<id>.json`. Both use the same English field names and the same codes for fixed values (`kind`, `drivers`, `type_tags`, `shot_size`, `cut_in`, `music` …; the full list is `scripts/terms.json`). Only the text differs. Change the English file first, then the Chinese one; if you cannot write Chinese, say so in the pull request and someone will do it. `build.py` checks that the two agree: same ids, same fields, same number of beats and list items, identical codes, numbers and URLs.

```bash
python3 scripts/build.py      # checks both libraries and their parity; regenerates docs/STRUCTURES.md and docs/STRUCTURES.zh.md
python3 scripts/selftest.py   # makes sure nothing broke
```

## Correcting or adding

- Changing beat names, order or positions: cite a source in the pull request (a chapter of the original book or the author's own article).
- Film examples: say exactly which scene of that film this beat is, with a URL where the plot can be checked (`source_url`). If you are not sure, leave it out: empty is better than invented.
- The usual practice (`craft`) is a rule of thumb, not a ruling. If you work differently, change it and fill in `basis`.

## Adding a structure

1. Check that it is not an entry already in the library under another name (search `docs/STRUCTURES.md`).
2. Copy an entry of the same kind as a template; number it `N` plus the next free number.
3. `build.py` rejects: a missing `id` (must equal the file name), `name` or `summary`; a `kind` other than skeleton / addon / archetype; `drivers` outside the vocabulary; a skeleton without `length_range_seconds` or with fewer than two `beats`, or with empty or duplicate beat names; a source `url` that is not an http(s) link (put book chapters in `title`).
   Reviewers also want: `sources` (or a note that it is common usage); a skeleton's `type_tags`; each beat's `function`.
4. Fixed values come from the vocabularies in `scripts/terms.json` (`values`); use only those codes.
5. Write in your own words; do not copy long passages from the book.

## Changing the programs

- Zero dependencies is a hard rule: Python standard library only, video through ffmpeg and ffprobe only.
- Every sentence a program prints goes in `scripts/messages.json`, in English and Chinese, with the same `{placeholders}`; code uses `t("<program>.<id>")`. No Chinese text or full-width punctuation in the code.
- Inside the programs, field names and fixed values are English (`scripts/terms.json`). Read files with `read_json`/`read_answer` (they accept either language) and write them with `dump_json` (it writes the user's language).
- Every new check needs a test in `scripts/selftest.py` showing that it catches the problem.
- Messages use plain words and tell the user what to do next.
- Every check that can fail must leave a way past it with a written reason. The tool reminds; it does not force every film into one shape.

## Not accepted

- Rules that only hold on one platform or one model (keep those in your own `local/`).
- Data for copying a specific video shot by shot.
- "Secret formulas" with no source that are not common practice either.
