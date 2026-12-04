# 导出时间线（export.py，要 ffmpeg）

这是 [SKILL.zh.md](../SKILL.zh.md) 的分页：步骤的先后看那一页，它链到这里；这一页是全部细节。命令在技能的 `scripts/` 目录下跑，照中文用时每条加 `--lang zh`。

```
python3 export.py /某处/适配/制作单A.json --出 /某处/粗剪A
```

**导出时间线**（`export.py`）：同一份制作单导成能接着剪的时间线。FCPXML 1.8 给 Final Cut Pro（达芬奇也能导入）：素材用绝对的 file 网址，叠化是 Cross Dissolve，黑场是穿过一段空隙的两次叠化，声音先入是分离剪辑，每一拍开头有一个以拍名命名的标记。CMX3600 EDL 给 Premiere、达芬奇、Avid：按片名重新链接（`* FROM CLIP NAME`），叠化是 `D`，黑场穿过 `BL`，拍是 `* LOC:` 注释。帧率和素材时间码由 ffprobe 读（`--帧率` 可改）。FCPXML 开发时对过苹果的 1.8 DTD；自测没有真的在 Final Cut Pro 或达芬奇里打开过。
- CapCut 桌面版：9.9 版界面里有「导入 AAF、XML、FCPXML」，自带 FCPXML 1.8 和 Premiere XML 的转换器，没有 EDL 的；用它自带的 OpenTimelineIO 0.18.1 FCPXML 读取器把一条真片导出的 30 秒、6 镜时间线读回来：长度、每段素材、黑场（读成一段空白）、每拍标记都对；叠化被丢掉了，那几处会变成硬切。它的帮助页仍写着不能导入第三方工程（[CapCut 帮助](https://www.capcut.com/help/how-to-export-pro-project)），以你手上的版本为准。剪映专业版：没查到官方说它能导入 FCPXML、EDL 或 Premiere XML。
