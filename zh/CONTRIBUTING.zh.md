# 参与

最有用的三种贡献：**纠正一条**、**补一个真片例子**、**加一个结构**。

## 纠正或补充

英文版在 [CONTRIBUTING.md](../CONTRIBUTING.md)，以英文为准。

每个结构有两份：英文 `data/structures/<编号>.json`，中文 `data/zh/structures/<编号>.json`。两份的字段名和取值代号一样（都是英文，对照见 `scripts/terms.json`），只有文字不同。先改英文，再改中文；不会写英文的在 PR 里说一声，会有人补。`build.py` 会查两份对不对得上：编号、字段、拍数和条数、取值、数字、网址都要一样。改完：

```bash
python3 scripts/build.py      # 检查两份库和它们是否一致，重新生成 docs/STRUCTURES.md 和 docs/STRUCTURES.zh.md
python3 scripts/selftest.py   # 确认没改坏
```

- 改节拍名、顺序、位置：请在 PR 里给出处（原书章节或原作者的文章）。
- 真片例子：写清这一拍在那部片里具体是哪场戏，附一个能查到剧情的网址（`source_url`）。拿不准就不要写，空着比编的好。
- 「通行做法」（`craft` 那一格）是经验，不是定论。你有不同的做法欢迎改，写上 `basis`。

## 加一个结构

1. 先确认它不是库里某一条换了个名字（搜 `docs/STRUCTURES.zh.md`）。
2. 复制一条种类相同的文件当模板，编号用 `N` 加下一个数字。
3. `build.py` 会拦的：缺 `id`（要和文件名一样）、`name`、`summary`，`kind` 不是 skeleton / addon / archetype，`drivers` 不在词表里；骨架缺 `length_range_seconds` 或少于两拍 `beats`、拍名空或重复；出处的 `url` 不是 http(s) 链接（书名章节写进 `title`）。
   审 PR 时还要的：`sources`（没有就说明是通行说法）；骨架的 `type_tags`，每拍的 `function`。
4. 取值只能用 `scripts/terms.json` 里 `values` 列的代号。
5. 用自己的话写，不要大段照搬原书。

## 改程序

- 零依赖是硬规矩：只用 Python 标准库，量视频只用 ffmpeg。
- 每个新检查都要在 `scripts/selftest.py` 里有一条「拦得住」的测试。
- 程序打印的每一句话都进 `scripts/messages.json`，中英文各一份、`{占位}` 一样；代码里用 `t("<程序>.<编号>")`，代码里不放中文和全角标点。
- 程序内部的字段名和取值一律英文；读文件用 `read_json`/`read_answer`（两种语言都认），写文件用 `dump_json`（按用户的语言写）。
- 报错和提示用大白话，告诉人下一步怎么办。
- 任何「不过」都要留一个写理由就能越过去的口子：这个工具是提醒，不是把片子做成一个样。

## 不收的

- 只在某一家平台、某一个模型上才成立的规矩（放你自己的 `local/` 里）。
- 逐镜复刻某条具体视频的数据。
- 没有出处、又不是通行说法的「独家公式」。
