# 示例：月亮正在离开（60 秒口播科普）

想法：*月亮每年离地球远 3.8 厘米；总有一天它会小到挡不住太阳，日全食就没了，所以去看 2027 年那一场。* 60 秒，一个旁白，画面用代码动画做。骨架：F7 并且—但是—因此。

这里的 `.txt` 都是程序在中文模式下真跑出来的，没有改动。读者和判官是两个没有上下文的独立模型会话，答案在 [`answers/`](answers)。英文版（多了一轮初稿和两轮盲读）在 [`../../moon-drift`](../../moon-drift)。

| 步骤 | 文件 | 看什么 |
|---|---|---|
| 1 节拍稿、体检 | [`beats.json`](beats.json)、[`1_check.txt`](1_check.txt) | 三拍：怎么知道月亮在飘远（并且）、为什么这会让我们失去日全食（但是）、你还赶得上的那一场（因此） |
| 2 口播句位 | [`lines_draft.json`](lines_draft.json)、[`2_narrate_draft.txt`](2_narrate_draft.txt) | 15 句空位，每句约 4 秒、21 字；开头欠着的问题已经放在第一句，最后一句标好回答它 |
| 3 写好、检查 | [`lines.json`](lines.json)、[`4_narrate_check.txt`](4_narrate_check.txt) | 全过。写的时候第一句先写成 16 个字（3.1 秒）被拦下，删两个字后过了 |
| 4 盲读 | [`5_blindread.txt`](5_blindread.txt) | 钩子、结尾、整个故事、感觉对得上；翻转对不上：读者觉得最要紧的转折是「你我都看不到了 → 2027 年你可以去埃及」，落在「因此」，不在骨架的关键一拍「但是」上。英文版第二轮也是这样 |
| 5 按录音定时 | [`lines_recorded.json`](lines_recorded.json)、[`6_narrate_recording.txt`](6_narrate_recording.txt) | 用 macOS 声音 Tingting 一口气念完（`say`，句间 `[[slnc 300]]`；录音不放进仓库），不给字幕、按停顿切：15 个分界全清楚。这个声音每秒只说 3.98 字，不是 5.2：说话 75.2 秒（估计 57.6），全长 81.8 秒。按真实时间再查就有 3 项不过：总长超 36%、第一句 3.4 秒、L3 和 L11 超过 6 秒。用这个声音就得删字，或者换快一点的声音 |
| 6 制作单 | [`plan.json`](plan.json)、[`plan.srt`](plan.srt)、[`7_plan.txt`](7_plan.txt) | 一句一个镜头，每刀切在这句开口处，旁白另写成字幕。素材这里空着；测试时用素材表填进 *Caminandes 2*（Blender 基金会，CC BY 3.0，不在仓库里）的 16 段，`roughcut.py --旁白 --字幕 --对齐句子` 粗剪后 `verify.py` 对得上，计划的切点都找到了（平均差 0.05 秒，最多 0.3 秒） |

关于第 4 步：对一条最后落到「观众能去做什么」的口播科普，观众最有感觉的转折往往是转向他自己的那一下。作者可以接受（写明），或者让「但是」那一拍的意外更尖。按规矩最多两轮，这里如实留着。

程序只查形式和时长：问题有没有意思、事实准不准，它判断不了；所以下面列了出处，也所以要盲读。第 5 步之前，秒数按每秒 5.2 字估；第 5 步换成录音里的真实时间。

## 旁白里事实的出处

- 月亮每年远离地球约 3.8 厘米，是用激光打阿波罗 11 号 1969 年放在月面的反射器量出来的：NASA JPL，[Apollo 11 Experiment Continues to Return Valuable Data](https://www.jpl.nasa.gov/news/apollo-11-experiment-continues-to-return-valuable-data/)（1999）。「两米多」是 3.8 厘米 × 57 年。
- 地球上的潮汐跑在月亮前面，把它往更大的轨道上拉：[Tidal acceleration](https://en.wikipedia.org/wiki/Tidal_acceleration)（维基百科）。
- 大约 6.2 亿年后日全食开始消失，只剩环食：D. Benningfield，[The End of the Eclipse](https://eos.org/features/the-end-of-the-eclipse)，*Eos*，2024 年 3 月 26 日。这是按现在的速度推的估计。
- 2027 年 8 月 2 日，卢克索附近全食 6 分 22 秒，是到 2114 年为止最长的一次日全食：[Plan for the 2027 "Eclipse of the Century"](https://skyandtelescope.org/astronomy-news/plan-for-the-2027-eclipse-of-the-century-one-year-from-now/)，*Sky & Telescope*。

## 命令（在 `scripts/` 下）

```
python3 check.py ../examples/zh/moon-drift/beats.json --lang zh
python3 narrate.py ../examples/zh/moon-drift/beats.json --出 ../examples/zh/moon-drift/lines_draft.json --lang zh
python3 narrate.py ../examples/zh/moon-drift/lines.json --lang zh            # 写好字后重新估时
python3 narrate.py ../examples/zh/moon-drift/lines.json --查 --lang zh
python3 blindread.py ../examples/zh/moon-drift/lines.json --题 --lang zh
# 第 5、6 步：旁白.wav 是自己的录音（这里用 macOS say -v Tingting），不放进仓库
python3 narrate.py ../examples/zh/moon-drift/lines_recorded.json --录音 旁白.wav --lang zh
python3 narrate.py ../examples/zh/moon-drift/lines_recorded.json --出制作单 ../examples/zh/moon-drift/plan.json --lang zh
```
