# 粗編集：音楽、ダッキング、ナレーション、カットの吸着、ラウドネス（roughcut.py、ffmpeg が必要）

[SKILL.ja.md](../SKILL.ja.md) の参照ページです。手順の順序はそちらにあり、そこからここにリンクしています。このページには詳細がすべてあります。コマンドはスキルの `scripts/` フォルダで実行します。

```
python3 roughcut.py /somewhere/fit/plan_A.json --out /somewhere/rough_A.mp4
```

**粗編集**（`roughcut.py`）：各ショットに指定された素材を1本の映画につなぎます。構造とリズムを判断するためのもので、色調整はしません。各ショットは `in_point` から始まり、`start` から `end` までの長さです。`out_point` は記録用にすぎません。つなぎ方は `cut_in` に従います：`hard-cut`、`match-cut`、`jump-cut`、`whip-cut` はカット。`no-cut` もカットです（別々の素材を1テイクにはできないので、そう伝えます）。`dissolve` は編集点を中心にクロスディゾルブします（`--transition-seconds`、既定 0.5）。`black` は編集点の前でフェードアウトし、後でフェードインします。`sound-leads` は次のショットの音を画より 0.5 秒早く始めます（`--lead-seconds`）。トランジションは重ねるので、長さは計画どおりのままです。`--hard-cuts-only` はすべてをカットにします。素材が足りなくなると最後のフレームで止め、注記します。また、2つのショットがクリップの同じ秒を使っているとき、隣り合うショットの間のカットが素材の1テイクの内側にとどまっているとき（ジャンプカットに見えるか、まったく見えません）は、見る前に警告します。
- `--music song.mp3`：音楽ベッド。計画の `sound` の指示（各秒数での `in`、`bed`、`lift`、`stop`、`out`。何も書かれていなければ全編で流れます）に従い、フェードイン・フェードアウトし、ループはしません。`--duck-under` で指定したものの下で、最大 `--duck-db`（既定 12）だけ下げます：
  - `voice`（`--voice` があるときの既定）：ナレーションをキーにした ffmpeg の `sidechaincompress`（アタック 20 ms、リリース 400 ms。最初の言葉の前に音楽が場所を空けるよう、キーを 50 ms 早める。`mix` で下げ幅の上限を `--duck-db` にする）。実際の曲の下で測ると、言葉が話されている間は約 11.5 dB 下がり、文と文の間で約 0.8 秒かけて戻りました。実務では音楽を声より 10〜20 dB 下に置きます（[Syracuse Newhouse, The Art of Sound Mixing](https://nhtraining.syr.edu/the-art-of-sound-mixing/)）。標準はないので、`--duck-db` は耳で決めてください。
  - `clip`（ナレーションがないときの既定）：クリップの音が自分自身の背景より明らかに大きいところだけ。ショットごとに、そのショットの瞬間ラウドネスの 20 パーセンタイルより 8 LU 上。一定の音（風、車の音、変化しない劇伴、トーン）が音楽を下げたままにすることはありません。最初のフレームから最後まで途切れずに話し続けるショットには、より静かな背景がないので下げません。変化は dB で直線的です（0.15 秒で下げ、0.6 秒で戻す）。段差はありません。
  - `both`、または `none`。
- `--voice narration.wav`：0 秒からのナレーション。話している間、クリップの音を `--duck-db` だけ下げます。`--subs narration.srt --snap-to-subs` で、各カットを 0.6 秒以内のいちばん近い文の境界に動かします。
- `--snap-to-beats`（`--music` と併用）：テンポとビートを推定し（ffmpeg による4帯域のスペクトルフラックス、60〜180 BPM の自己相関によるテンポ、[Ellis 2007](https://www.ee.columbia.edu/~dpwe/pubs/Ellis07-beattrack.pdf) に倣った動的計画法によるビート）、BPM と信頼度を表示し、各カットを半拍以内（最大 0.4 秒）のいちばん近いビートに動かします。拍が弱い、または曲の半分でしか保たれない場合（アンビエント、ルバート、自由なテンポ）はそう伝え、何も動かしません。体感テンポの半分や倍に、またスイングする音楽では裏拍にロックすることがあり、小節や強拍はわかりません。結果は聴いて確かめてください。
- 動かしたものはすべて表示され、動かしたカットを反映した計画が映画の隣に書き出されます（`<name>_plan.json`）。`verify.py` と `export.py` にはそちらを渡してください。
- 音楽かナレーションがあるとき、ミックスは統合ラウドネス −16 LUFS、トゥルーピーク −1.5 dBTP に正規化され（ffmpeg の `loudnorm` を2パス。`--lufs`、`--true-peak`）、測定結果が表示されます。−16 は Apple Podcasts の話し言葉の目標値で、大きなファイルを約 −14 まで下げるプラットフォーム（Spotify、YouTube）と、AES による話し言葉の −18 の間にあります。放送用には `--lufs -23`（EBU R128）を使います。出典：[Apple Podcasts audio requirements](https://podcasters.apple.com/support/893-audio-requirements)、[Spotify loudness normalization](https://support.spotify.com/artists/article/loudness-normalization/)、[EBU R128](https://tech.ebu.ch/docs/r/r128-2014.pdf)、[AES TD1008 summary](https://productionadvice.co.uk/td1008/)、[ffmpeg loudnorm](https://ffmpeg.org/ffmpeg-filters.html#loudnorm)。

調整するには、ショットの順序、IN 点、開始・終了の秒数を変え（秒数は途切れずに続けます）、`plan.py --check` に合格させてから、もう一度編集します。
