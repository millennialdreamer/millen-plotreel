<p align="center"><img src="docs/img/hero.png" alt="millen-plotreel：从一句想法，到能开拍、能剪、能验的制作单" width="100%"></p>

<p align="center">
<a href="https://github.com/millennialdreamer/millen-plotreel/actions/workflows/selftest.yml"><img src="https://github.com/millennialdreamer/millen-plotreel/actions/workflows/selftest.yml/badge.svg" alt="selftest"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0%20%2B%20CC%20BY%204.0-24292f" alt="Apache-2.0 + CC BY 4.0"></a>
<a href="zh/SKILL.zh.md"><img src="https://img.shields.io/badge/agent%20skill-SKILL.md-d1462f" alt="Agent skill"></a>
<img src="https://img.shields.io/badge/dependencies-none-2f7d4f" alt="no dependencies">
</p>

<p align="center"><a href="README.md">English</a> · <b>中文</b> · <a href="README.ja.md">日本語</a> · <a href="docs/STRUCTURES.zh.md">151 种结构（90 种核心，61 种备用）</a> · <a href="examples/zh/moon-drift">口播示例</a> · <a href="examples/zh/veranda-rain">短片示例</a> · <a href="zh/CONTRIBUTING.zh.md">参与</a></p>

# millen-plotreel

> millen-plotreel 是 [millen-reels](https://github.com/millennialdreamer/millen-reels) 三个技能之一，另外两个是 [millen-vfreel](https://github.com/millennialdreamer/millen-vfreel) 和 [millen-tunereel](https://github.com/millennialdreamer/millen-tunereel)。每个都能单独用。

给 AI 代理（Claude Code 等）用的故事结构技能。一条链子管三件事：

- **口播讲解片**（新闻解读、代码动画科普，30–90 秒）：挑结构，按语速一句一句写旁白，查每段时间里有没有悬着的问题、开头的问题结尾有没有答上。
- **剪真素材**：先体检素材哪几段能用，再对结构、排镜头，粗剪带叠化、配乐和旁白，导出成 Final Cut Pro、达芬奇、Premiere 能打开的时间线接着精剪。
- **短片**（实拍或 AI 生成）：从一句想法做到镜头表和分条计划。

多数「故事结构」工具停在一张节拍表。可真正费工夫的在节拍表之后：一句句旁白、一个个镜头、怎么剪，以及成片说的还是不是当初想说的。这个技能把这几段接了起来。形式和数字由程序查；写出来的东西读不读得出你的意思，由一个不知道你想法的读者把关。这些规矩手做或在任何工具里都能用；脚本是可选的检查（见 [zh/SKILL.zh.md](zh/SKILL.zh.md) 的「方法」）。

> **语言。** 英文和中文。结构库、程序的提示、给子代理的题、字段名、写出来的文件，全都有两种语言；默认英文，加 `--lang zh`（或设 `PLOTREEL_LANG=zh`）就换成中文，两种语言写的文件两边都认。参数名也有中英文两种写法（`--秒` / `--seconds`）。用别的语言的人，可以让代理把结果转述成他的语言。

<p align="center"><img src="docs/img/pipeline.png" alt="从想法、剧本或素材，到对片" width="100%"></p>

## 它能回答什么

| 你的问题 | 它给的 |
|---|---|
| 我手里这点东西，最贴哪个结构？ | **适配**（`fit.py`）：给一句想法、一份剧本，或一堆拍好的素材，它对出最贴的两三个骨架，把内容排进每一拍，告诉你哪几拍还缺 |
| 节拍稿排得对不对？ | **体检**（`check.py`）：查秒数、缺拍、镜头拍不出来的空话、「然后」式的连接、埋下的东西用没用上 |
| 写出来的是我想拍的吗？ | **盲读**（`blindread.py`）：让不知情的读者只看画面（口播片只看旁白）说读到了什么；再由判官逐项对你写下的意图 |
| 旁白一句一句说什么？ | **口播稿**（`narrate.py`）：每句按语速估秒数（中、英、日），标出它留下的问题和回答了哪一句；第一句太慢、有一段什么问题都没悬着、开头的问题没答、一句长得一口气说不完，都判不过 |
| 素材哪几段能用？ | **素材体检**（`footage.py`）：黑屏、定格、太暗太亮、静音、片段里的切点，算出能用的段；适配时入出点只落在这些段里 |
| 这堆素材能剪成什么？ | 适配直接给出每个镜头用哪条素材的第几秒到第几秒；**粗剪**（`roughcut.py`）照制作单剪：叠化、黑场、声音先入，可垫音乐、铺旁白，切点可对齐句子或节拍，响度统一 |
| 能接着在剪辑软件里精剪吗？ | **导出时间线**（`export.py`）：同一份制作单导成 FCPXML（Final Cut Pro、达芬奇）和 CMX3600 EDL（Premiere、达芬奇、Avid），每拍开头打一个标记 |
| 怎么拍？ | **制作单**（`plan.py`）：镜头表，景别、运镜、几秒、怎么切进来，音乐在哪进、在哪停；用 AI 生成时，还有分条、每条首帧从哪来、落幅、最容易错在哪 |
| 剪出来对不对？ | **对片**（`verify.py`）：量成片的真实切点和静音——该切没切、接头露了一刀、声音断了；加 `--抽帧` 还能对成片做盲读 |
| 那条片好在哪，能借吗？ | **拆片**（`teardown.py`）：拆出它的骨架、每拍秒数、镜头长短、钩子，按比例套到你的片长上；给字幕还能量旁白节奏 |

## 例子：60 秒口播讲解片

想法：*月亮每年远离地球 3.8 厘米，总有一天日全食会消失，所以去看 2027 年那一场。* 骨架 F7「并且—但是—因此」。常见的第一稿开头先报幕、中间一大段没有悬着的问题，检查判不过（英文示例的第一稿就是这样，见 [`examples/moon-drift`](examples/moon-drift)）。改好后中文版的检查（节选）：

```
  L1 0.0–2.7 秒【并且】月亮正在离开，还要带走一样东西。  ？它要带走什么？
  L2 2.7–6.4 秒【并且】它每年都往外飘一点，大约 3.8 厘米，一年不落。  ？隔着几十万公里，几厘米怎么量得出来？
  …
  L16 54.3–57.6 秒【因此】月亮走得很慢，可那场黑暗只等你六分钟。  → 回答 L1

  过　第一句 3 秒内说完，并且留下了问题或摆出了事实
  过　一直有问题悬着（没有超过 8 秒的空当），开头的问题有回答
```

开头是 *「月亮正在离开，还要带走一样东西。」*，每隔几句留一个新问题，最后一句回答第一句的问题；检查全过。只看旁白的读者，钩子、结尾、整个故事、感觉都读对了；「翻转」没对上——读者觉得最要紧的转折是「但 2027 年 8 月 2 日这一天，你可以去埃及」，不是作者定的那一拍，照实留着。全部文件、盲读、每个事实的出处：[`examples/zh/moon-drift`](examples/zh/moon-drift)。

## 例子：60 秒无台词短片

想法：*夏天，小女孩在外婆家的檐廊等雷阵雨过去。60 秒，无台词，AI 生成。*

先看一份**画面写偏了**的稿：作者想讲「女孩想捉蜻蜓，蜻蜓自己飞到身边，她不捉了」，可画面写成了等雨、吃西瓜。形式体检全过——秒数、节拍、格式都没毛病。只拿到画面的盲读读者，却读出了另一条片：

```
一句话讲这个故事：一个女孩在檐廊等雨、看蜻蜓，暴雨中外婆收被单，随后两人一起在雨里吃西瓜。

  对不上　开头的钩子：读者没有读到女孩想捉蜻蜓、雨会不会阻碍她捉成这件事。
  对不上　翻转：读者认为最要紧的翻转是暴雨落下，不是外婆端出西瓜。
  对不上　结尾：读者读到雨仍在下、两人留在檐廊吃西瓜；作者要还的是雨停后女孩不再捉蜻蜓。
  对不上　整个故事：读者没有读到蜻蜓飞到女孩身边、女孩因此放弃捕捉的核心变化。
```

改好画面的那一份，中文这一遍第一轮就五项全对（英文那一遍第一轮还漏了一样：最后一幅画面只拍到她看着蜻蜓，作者要的结尾不在画面上；改了这一幅，换新的读者和判官，第二轮才全对）：

```
一句话讲这个故事：一个原本想抓红蜻蜓的女孩，在雨里有机会抓住它时选择放过了它。
  对得上　开头的钩子　翻转　结尾　整个故事　感觉
```

落成制作单后，每条要生成的片长这样：

```
条4｜25–39 秒｜分镜 镜[6, 7]｜首帧：从上一条真帧派生，和第 2 条同一个机位
   ｜落幅：蜻蜓在竹竿上停稳，翅膀平展，女孩虚在后面
   ｜易错：蜻蜓落下时多出一只，或落到别处｜绕法：只拍从画左飞进、落定两步
```

片子剪出来以后，对片量它真实的切点和静音。下面是拿一条故意做错的测试视频跑的（这条故事没有真的生成出来）：

```
  对不上　最长一段不切：31.0–45.0 秒，共 14.0 秒，比计划里最长的镜头（8 秒）长出不少
  对不上　50.02–51.01 秒没有声音，计划里这儿没安排停：多半是两条之间环境声断了
  · 片里多出来、计划里没有的切点：56.0 秒（生成片中段自己切了一刀也会出现在这里）
```

这一遍的每个文件，连同子代理的回答，都在 [`examples/zh/veranda-rain`](examples/zh/veranda-rain)；上面的输出略有删节（标了 …）。读者是模型：它说对不上值得回头看，它说对得上不能证明观众一定看得懂。

## 安装

**Claude Code，当插件装**：

```text
/plugin marketplace add millennialdreamer/millen-plotreel
/plugin install millen-plotreel@millen-plotreel
```

**Skills 命令行支持的代理**（Claude Code、Codex、Cursor、Gemini CLI 等）：

```bash
npx skills add millennialdreamer/millen-plotreel
```

**手动**：把整个仓库克隆进代理读技能的目录（Claude Code 是 `~/.claude/skills/`，Codex 是 `~/.agents/skills/`）：

```bash
git clone https://github.com/millennialdreamer/millen-plotreel ~/.claude/skills/millen-plotreel
```

只要 Python 3.9 以上，没有第三方依赖。素材体检、素材适配、`roughcut`、`export`、`verify` 和 `teardown` 要 `ffmpeg` 和 `ffprobe`。装好后在技能目录里跑 `python3 scripts/selftest.py` 检查：不联网、不调模型，最后一行是 `All passed` 就说明装好了。

**30 秒试一下**：在仓库根目录直接跑，什么都不用配。两条命令检查上面口播示例的节拍稿和口播稿，最后都是「全过」。

```bash
python3 scripts/check.py examples/zh/moon-drift/beats.json --lang zh
python3 scripts/narrate.py examples/zh/moon-drift/lines.json --check --lang zh
```

然后直接跟代理说话：*「做一条 60 秒的科普口播，讲月亮为什么在远离地球，排结构、写旁白」*，或者 *「这个文件夹里是我旅行拍的素材，能剪成什么？」* 命令见 [zh/SKILL.zh.md](zh/SKILL.zh.md)。

## 一次运行怎么走

程序自己不需要模型。需要「读」的那几步（把想法对到结构上、盲读、拆片），程序把题写进文件（`题.txt`），打印下一条命令，以退出码 `2` 退出。你的代理把题交给一个没有上下文的子代理，存下它的 JSON 回答，再把同一条命令加上 `--答` 和这份答案的路径重跑：路径程序会打印出来，答案放在这次的输出目录里，不放进技能目录。完整的步骤顺序见 [zh/SKILL.zh.md](zh/SKILL.zh.md)，完整跑一遍的每个文件见 [`examples/zh/veranda-rain`](examples/zh/veranda-rain)。

想让程序自己调模型，就配一条命令：提示从标准输入进，答案打到标准输出：

```bash
export PLOTREEL_LLM_CMD="你的命令"              # 有图片时，图片路径在 PLOTREEL_IMAGES 里，一行一个
export PLOTREEL_RISKS=/路径/我的高危.json      # 可选：你自己攒的「AI 视频容易拍错的画面」，格式同 data/risks.json
```

同样的设置也可以写进 `local/local.json`（`{"model_command": "…", "risk_file": "…", "language": "zh"}`，键名也认中文：`模型命令`、`高危档案`、`语言`）。`local/` 不进 git，放你自己机器上的东西。用插件市场或 `npx` 装的，更新时技能文件夹会整个换掉：设 `PLOTREEL_LOCAL_FILE=~/.config/plotreel.json`（路径随意），这份设置和里面存的语速就放在外面，不会丢。

## 和 millen-vfreel、millen-tunereel 一起用

millen-plotreel 单独就能用；这里没有哪样要靠另外两个。

- **[millen-vfreel](https://github.com/millennialdreamer/millen-vfreel)** 做代码动画讲解片。和 millen-plotreel 装在一起时，millen-vfreel 写稿前会调它：`fit.py` 给题目挑骨架（加 `--type voiceover`，讲解片骨架排在前面），`check.py` 体检节拍稿，`narrate.py --check` 查旁白，`blindread.py` 做盲读。骨架记在稿子里，写成 `plotreel:<编号> <名字>`。没有 millen-plotreel，millen-vfreel 照旧出片。
- **[millen-tunereel](https://github.com/millennialdreamer/millen-tunereel)** 负责选歌、铺音乐。这里的 `roughcut.py --music` 只是给粗剪垫一段音乐，好判断节奏；选哪首、音量多大、最后的混音，是 millen-tunereel 的事。

millen-vfreel 调用的这几个程序，参数和退出码（0 过、1 不过、2 等回答）保持稳定；要改会先公告。

## 库里有什么

151 条，一条一个文件，中文在 [`data/zh/structures/`](data/zh/structures)，英文在 [`data/structures/`](data/structures)：66 个骨架（三幕式、故事圈、七点结构、起承转合、序破急、短剧爽点循环、母题变奏、罗生门式、预告片三段式，以及讲解片的倒金字塔、SCQA、悬案式讲解、从常见误解讲起、跟着一件东西走……），54 种加料手法（戏剧反讽、契诃夫的枪、But / Therefore、付费卡点、J cut / L cut……），31 个原型。每一拍都带着它起什么作用（讲解片：观众学到什么、埋下或回答哪个问题）、真片里是哪场戏、通行的镜头和剪法、AI 生成最容易栽在哪；每一条另有压到 60 秒和 15 秒怎么压、常见用错。自动适配（`fit.py`、`teardown.py`）从 90 条核心条目（`A`–`H`、`X`）里的 52 个骨架中挑；61 条 `N…` 是备用的，手动挑（`beats.py <编号>`）。

## 哪些核对过，哪些没有

这个库是 AI 查资料、人抽查做出来的。147 条有出处（其中 15 条的出处调研时没打开核对过，`docs/STRUCTURES.md` 里标着），4 条按通行说法写、没有出处。编号 `N…` 的条目是后补的，类型标签没人校过，所以 `fit.py` 和 `teardown.py` 不会自己选它们；要用就点名。388 拍里 374 拍带真片例子（讲解类骨架 `X1`–`X13` 的例子是真实的报道、演讲或视频，对着原文或字幕核过，标了段落或时间点；68 拍里有 5 拍原作没有对应部分，空着）；另一轮核对改正了 37 个，但**没有人逐条看过片**。默认的镜头和切法建议是通行做法，多数标的是「经验」。口播稿的秒数是按字数估的，不是录音。对齐鼓点用的是简单的响度起音检测。导出的时间线按格式规范核过，但测试里没有真在 Final Cut Pro、达芬奇、Premiere 里打开过。找切点会漏叠化，偏暗、低反差的片也可能漏硬切，所以先对着抽出来的画面核一下镜头数。盲读的读者和判官都是模型，会看走眼。程序只查形式和数字。**片子好不好，它判断不了。**

## 参与

纠正一条、补一个真片例子、加一个结构，见 [zh/CONTRIBUTING.zh.md](zh/CONTRIBUTING.zh.md)。每一条都有英文（`data/structures/`）和中文（`data/zh/structures/`）两份，`build.py` 查两份对不对得上。改完跑：

```bash
python3 scripts/build.py && python3 scripts/selftest.py
```

## 它不是什么

不是剧本生成器，不生成图片和视频，不是让所有片子长成一个样的模板（每条规矩都能写理由越过去），也不是逐镜复刻别人视频的工具。

## 许可

代码用 [Apache-2.0](LICENSE)；`data/`、`docs/`、`examples/` 里的内容用 [CC BY 4.0](LICENSE-DATA)。这里提到的结构方法（包括带商标的名称）归各自的作者和权利人。本项目与他们没有关联，只是用自己的话转述并链接原作。想真正学会某个方法，请读原书。

<!-- more-from-author:start -->

## 觉得有用

给 [millen-plotreel](https://github.com/millennialdreamer/millen-plotreel) 点个 ⭐，别人才搜得到它。有问题、想法，或者用它做了什么，欢迎[发个讨论](https://github.com/millennialdreamer/millen-plotreel/discussions)。

同一作者的其他项目：

- [millen-prism](https://github.com/millennialdreamer/millen-prism): 按收藏率而不是点赞给小红书、B站、抖音内容排序
- [millen-cheaplane](https://github.com/millennialdreamer/millen-cheaplane): MCP 服务：把杂活交给便宜模型，省下主力模型的额度
- [millen-reels](https://github.com/millennialdreamer/millen-reels): 三个技能合起来做一条解说短片：结构、画面、配乐
- [millen-vfreel](https://github.com/millennialdreamer/millen-vfreel): 给一个话题，出一条每句都有出处的竖屏解说片（Remotion）
- [millen-tunereel](https://github.com/millennialdreamer/millen-tunereel): 给视频挑一首现成的配乐并铺好
- [millen-mirage](https://github.com/millennialdreamer/millen-mirage): 浏览器自动化被限流时提前知道，别等到封号
- [millen-projtree](https://github.com/millennialdreamer/millen-projtree): 把团队、目标、项目拆成树，每个节点回答同样几个问题

<!-- more-from-author:end -->
