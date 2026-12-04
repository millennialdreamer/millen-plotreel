# 粗剪：配乐、让路、旁白、对齐、响度（roughcut.py，要 ffmpeg）

这是 [SKILL.zh.md](../SKILL.zh.md) 的分页：步骤的先后看那一页，它链到这里；这一页是全部细节。命令在技能的 `scripts/` 目录下跑，照中文用时每条加 `--lang zh`。

```
python3 roughcut.py /某处/适配/制作单A.json --出 /某处/粗剪A.mp4
```

**粗剪**（`roughcut.py`）：照制作单里每个镜头的素材和入出点剪成一条片，用来看结构和节奏（不调色）。每个镜头从「入点」开始，剪多长看「起」「止」；「出点」只是记录。接法照「进切法」：硬切、匹配剪辑、跳切、甩切都是切；不切也只能切（分开的素材连不成一镜，会提醒）；叠化以切点为中心交叉叠化（`--转场秒`，默认 0.5）；黑场在切点前淡出、切点后淡入；声音先入让下一镜的声音比画面早 0.5 秒（`--声音先入秒`）。转场是叠出来的，总长不变。`--只硬切` 全部硬切。素材从入点往后不够长时用最后一帧定格补齐，并提醒。出片前还会提醒：两镜用了同一条素材里重叠的秒数，或者相邻两镜之间这一刀切在素材的同一个镜头里（看起来是跳切，甚至看不出切了）。
- `--音乐 歌.mp3`：铺一条配乐。照制作单「声音」里的提示走（进、铺、推高、骤停、收，在各自的秒数上；没写就从头放到尾），淡入淡出，不循环。`--压低于` 决定在哪儿让路，最多压低 `--压低` dB（默认 12）：
  - `voice`（有旁白时默认）：用旁白触发 ffmpeg `sidechaincompress` 侧链压缩（起压 20 毫秒、恢复 400 毫秒，触发信号提前 50 毫秒，第一个字之前就让开；用 `mix` 把压低封顶在 `--压低`）。真歌实测：说话时低约 11.5 dB，句子之间约 0.8 秒回来。行内做法是音乐比人声低 10–20 dB（[Syracuse Newhouse, The Art of Sound Mixing](https://nhtraining.syr.edu/the-art-of-sound-mixing/)），没有统一标准，`--压低` 凭耳朵调。
  - `clip`（没旁白时默认）：只在片段原声明显高出它自己的底噪时压：每个镜头里，比该镜瞬时响度的第 20 百分位高 8 LU。持续不变的声音（风、车流、一直在的配乐、单音）不会让音乐一直压着。一个镜头从头说到尾、中间不停，就没有更安静的底可比，不会压。过渡按 dB 直线走（0.15 秒压下、0.6 秒回来），没有台阶。
  - `both` 两样都压，`none` 不压。
- `--旁白 旁白.wav`：从 0 秒铺旁白，说话时片段原声压低 `--压低` dB。加 `--字幕 旁白.srt --对齐句子`，每个切点挪到 ±0.6 秒内最近的句子边界。
- `--对齐节拍`（要配 `--音乐`）：先估速度再跟拍（ffmpeg 分四个频带算频谱通量，自相关估 60–180 BPM，按 [Ellis 2007](https://www.ee.columbia.edu/~dpwe/pubs/Ellis07-beattrack.pdf) 的动态规划跟拍），打印 BPM 和可信度，每个切点挪到半拍以内（最多 0.4 秒）最近的拍点。节拍弱、或只有半首稳（氛围、自由节奏、速度时快时慢），就照实说、一个也不挪。可能锁在听感速度的一半或两倍上，摇摆节奏里可能落在反拍，也不懂小节和强拍。出来要自己听。
- 挪了哪些切点都会打印，挪过的制作单写在片子旁边（`<名>_plan.json`）：对片和导出用这一份。
- 有配乐或旁白时，混音按两遍 ffmpeg `loudnorm` 拉到整体 −16 LUFS、真峰值 −1.5 dBTP（`--响度`、`--峰值`），并打印出片后实测的数。−16 是 Apple 播客对语音节目的要求，夹在把过响的片压到 −14 左右的平台（Spotify、YouTube）和 AES 给语音的 −18 之间；电视播出用 `--响度 -23`（EBU R128）。出处：[Apple Podcasts audio requirements](https://podcasters.apple.com/support/893-audio-requirements)、[Spotify loudness normalization](https://support.spotify.com/artists/article/loudness-normalization/)、[EBU R128](https://tech.ebu.ch/docs/r/r128-2014.pdf)、[AES TD1008 摘要](https://productionadvice.co.uk/td1008/)、[ffmpeg loudnorm](https://ffmpeg.org/ffmpeg-filters.html#loudnorm)。

想调就改镜头的顺序、入点和起止秒（秒数要连着），`plan.py --查` 过了再剪。
