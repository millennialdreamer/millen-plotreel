# 示例：月亮正在离开（60 秒口播科普）

想法：*月亮每年离地球远 3.8 厘米；总有一天它会小到挡不住太阳，日全食就没了，所以去看 2027 年那一场。* 60 秒，一个旁白，画面用代码动画做。骨架：F7 并且—但是—因此。

这里的 `.txt` 都是程序在中文模式下真跑出来的，没有改动。读者和判官是两个没有上下文的独立模型会话，答案在 [`answers/`](answers)。英文版（多了一轮初稿和两轮盲读）在 [`../../moon-drift`](../../moon-drift)。

| 步骤 | 文件 | 看什么 |
|---|---|---|
| 1 节拍稿、体检 | [`beats.json`](beats.json)、[`1_check.txt`](1_check.txt) | 三拍：怎么知道月亮在飘远（并且）、为什么这会让我们失去日全食（但是）、你还赶得上的那一场（因此） |
| 2 口播句位 | [`lines_draft.json`](lines_draft.json)、[`2_narrate_draft.txt`](2_narrate_draft.txt) | 15 句空位，每句约 4 秒、21 字；开头欠着的问题已经放在第一句，最后一句标好回答它 |
| 3 写好、检查 | [`lines.json`](lines.json)、[`4_narrate_check.txt`](4_narrate_check.txt) | 全过。写的时候第一句先写成 16 个字（3.1 秒）被拦下，删两个字后过了 |
| 4 盲读 | [`5_blindread.txt`](5_blindread.txt) | 钩子、结尾、整个故事、感觉对得上；翻转对不上：读者觉得最要紧的转折是「你我都看不到了 → 2027 年你可以去埃及」，落在「因此」，不在骨架的关键一拍「但是」上。英文版第二轮也是这样 |

关于第 4 步：对一条最后落到「观众能去做什么」的口播科普，观众最有感觉的转折往往是转向他自己的那一下。作者可以接受（写明），或者让「但是」那一拍的意外更尖。按规矩最多两轮，这里如实留着。

程序只查形式和时长：问题有没有意思、事实准不准，它判断不了；所以下面列了出处，也所以要盲读。秒数按每秒 5.2 字估，念一遍再信。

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
```
