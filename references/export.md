# Timeline export (export.py, needs ffmpeg)

A reference page of [SKILL.md](../SKILL.md): that page gives the order of the steps and links here; this one holds the full detail. Run the commands in the skill's `scripts/` folder.

```
python3 export.py /somewhere/fit/plan_A.json --out /somewhere/rough_A
```

**Timeline export** (`export.py`): the same plan as an editable timeline. FCPXML 1.8 for Final Cut Pro (DaVinci Resolve imports it too): media by absolute file URL, dissolves as Cross Dissolve, a dip to black as two dissolves through a gap, sound-leads as a split edit, a marker at every beat start named after the beat. CMX3600 EDL for Premiere, Resolve and Avid: clips relink by name (`* FROM CLIP NAME`), dissolves are `D` events, black goes through `BL`, beats are `* LOC:` comments. Frame rate and source timecode come from ffprobe (`--fps` to override). The FCPXML is checked against Apple's 1.8 DTD during development; it has not been opened in Final Cut Pro or Resolve by the test suite.
- CapCut desktop: version 9.9 lists "Import AAF, XML, and FCPXML files" in its interface and bundles converters for FCPXML 1.8 and Premiere XML; it has no EDL importer. Read back with the OpenTimelineIO 0.18.1 FCPXML adapter that CapCut bundles, a real 30 s, six-shot export came through with the right length, clips, the dip to black as a gap and every beat marker; the dissolves were dropped, so expect hard cuts there. Its own help page still says third-party projects cannot be imported ([CapCut help](https://www.capcut.com/help/how-to-export-pro-project)), so check your version. JianYing Pro (剪映专业版): no official statement found that it imports FCPXML, EDL or Premiere XML.
