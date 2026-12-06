<p align="center"><img src="docs/img/hero.en.png" alt="millen-plotreel：一行のアイデアから、撮影・編集・検証まで使える計画へ" width="100%"></p>

<p align="center">
<a href="https://github.com/millennialdreamer/millen-plotreel/actions/workflows/selftest.yml"><img src="https://github.com/millennialdreamer/millen-plotreel/actions/workflows/selftest.yml/badge.svg" alt="selftest"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0%20%2B%20CC%20BY%204.0-24292f" alt="Apache-2.0 + CC BY 4.0"></a>
<a href="ja/SKILL.ja.md"><img src="https://img.shields.io/badge/agent%20skill-SKILL.md-d1462f" alt="Agent skill"></a>
<img src="https://img.shields.io/badge/dependencies-none-2f7d4f" alt="no dependencies">
</p>

<p align="center"><a href="README.md">English</a> · <a href="README.zh.md">中文</a> · <b>日本語</b> · <a href="docs/STRUCTURES.md">151 の構造（中核 90、追加 61）</a> · <a href="examples/moon-drift">ナレーションの例</a> · <a href="examples/veranda-rain">短編の例</a> · <a href="ja/CONTRIBUTING.ja.md">貢献</a></p>

# millen-plotreel

> millen-plotreel は [millen-reels](https://github.com/millennialdreamer/millen-reels) を構成する3つのスキルの1つで、ほかの2つは [millen-vfreel](https://github.com/millennialdreamer/millen-vfreel) と [millen-tunereel](https://github.com/millennialdreamer/millen-tunereel) です。どれも単独で使えます。

AI エージェント（Claude Code など）向けの、物語構造のスキルです。3つの仕事を1本の流れでこなします：

- **ナレーション解説動画**（ニュース解説、コードアニメーション動画、30〜90秒）：構造を選び、話す速さに合わせてナレーションを一文ずつ書き、いつも何かの問いが開いたままになっていること、冒頭の問いに答えが出ることを確かめます。
- **実写素材の編集**：クリップのどの区間が使えるかを確かめ、構造に当てはめ、ディゾルブ・音楽・ナレーション付きで粗編集し、結果を Final Cut Pro、DaVinci Resolve、Premiere のタイムラインとして開けるようにします。
- **短編映画**（実写または AI 動画）：一行のアイデアから、ショットリストとクリップの計画まで。

物語構造のツールの多くは、ビートシートで止まります。本当の作業はその後にあります：文、ショット、編集、そして完成した映像がまだ意図どおりのことを言っているかの確認です。このスキルはそれらの工程をつなぎます。形式と数値はプログラムが確かめます。書いたものが本当に意図どおりに読めるかどうかは、あなたの意図をまったく知らない読み手が確かめます。規則は手作業でもどのツールでも使えます。スクリプトは任意のチェックです（[ja/SKILL.ja.md](ja/SKILL.ja.md) の「方法」を参照）。

> **言語について。** 英語と中国語に対応しています。構造ライブラリ、プログラムのメッセージ、サブエージェントへの質問、フィールド名、書き出すファイルのすべてが両方の言語にあります。既定は英語で、`--lang zh`（または `PLOTREEL_LANG=zh`）で中国語に切り替わり、どちらの言語で書いたファイルも両方で読めます。プログラムは日本語を出力しません。日本語で使う場合は、エージェントに結果を日本語で伝えてもらってください。下のコードブロックに引用しているのは、英語モードでの実際の出力です。

<p align="center"><img src="docs/img/pipeline.en.png" alt="アイデア、台本、素材から、検証済みの編集まで" width="100%"></p>

## 答えられること

| あなたの問い | 得られるもの |
|---|---|
| 手元のものに合う構造はどれか？ | **フィット**（`fit.py`）：一行のアイデア、台本、または素材のフォルダを渡すと、最も合う骨格を2つか3つ選び、内容をすべてのビートに割り振り、まだ足りないビートを教えます |
| ビートシートは筋が通っているか？ | **チェック**（`check.py`）：尺、欠けたビート、カメラでは撮れない書き方、「そして」でつないだだけの箇所、回収されない伏線を確かめます |
| 意図したとおりに書けているか？ | **ブラインドリード**（`blindread.py`）：文脈を持たない読み手が、画（ナレーション動画ならナレーション）だけから何を受け取ったかを述べ、判定役がそれをあなたの書いた意図と比べます |
| ナレーターは一文ずつ何を言うか？ | **ナレーション**（`narrate.py`）：すべての文を話す速さで計時し（英語・中国語・日本語）、その文が残す問いと答える問いを付けます。最初の一文が遅い、何の問いも開いていない区間がある、冒頭の問いに答えがない、一息で言えないほど長い文がある、のいずれかがあれば不合格にします |
| 素材のどの区間が使えるか？ | **素材チェック**（`footage.py`）：黒、静止、暗すぎ・明るすぎの区間、無音、シーンの切れ目、そして使える範囲。フィットは IN 点と OUT 点をその範囲の中に収めます |
| この素材から何が作れるか？ | フィットが各ショットに IN 点・OUT 点付きの素材を割り当て、**粗編集**（`roughcut.py`）が計画どおりのディゾルブ、黒へのフェード、J カットでつなぎます。音楽ベッドとナレーションも任意で入れられ、カット点を文やビートに合わせ、ラウドネスをそろえます |
| 編集ソフトで仕上げられるか？ | **書き出し**（`export.py`）：同じ計画を FCPXML（Final Cut Pro、Resolve）と CMX3600 EDL（Premiere、Resolve、Avid）で。ビートごとにマーカーを打ちます |
| どう撮るか？ | **計画**（`plan.py`）：ショットサイズ、カメラの動き、尺、各ショットへのカットのしかた、音楽の入りと止めを書いたショットリスト。AI 動画では、クリップ、各クリップの最初のフレームの出どころ、終わりのフレーム、起こりがちな失敗も |
| 完成した編集は計画と合っているか？ | **検証**（`verify.py`）：実際のカットと無音を測ります（抜けたカット、見えてしまったつなぎ目、途切れた音）。`--frames` を付けると完成版のブラインドリードも |
| あの動画はなぜうまくいっているのか？借りられるか？ | **分解**（`teardown.py`）：その骨格、ビートの時間配分、ショットの長さ、フックを取り出し、自分の尺に縮尺し直します。字幕があればナレーションのリズムも |

## 例：60秒のナレーション解説動画

アイデア：*月は毎年 3.8 cm ずつ地球から遠ざかっている。いつか小さくなりすぎて皆既日食が起きなくなるので、2027年の皆既日食を見に行こう。* 骨格は F7「And–But–Therefore」。よくあるナレーションの第一稿（プログラムは英語か中国語で出力し、日本語は出力しないので、以下は英語モードでの実際の出力のままです）：

```
  L1 0.0–6.0 s [And] Scientists have discovered something surprising about the Moon that most people have never heard of.  ? What did they discover?
  L2 6.0–10.4 s [And] In this video, let's take a look at how we know.
  L3 10.4–15.2 s [And] Every year the Moon drifts about 3.8 centimetres further away from Earth.  -> answers L1
  …
  FAIL  The first line is said within 3 s and opens a question or states a fact: the first line takes about 6.0 s to say (15 words); keep it within 3 s
  FAIL  A question is always open (no stretch over 8 s without one), and the first question is answered: from 15.2 s to 69.2 s (54.0 s, lines L4, L5, L6, L7, L8, L9, L10, L11, L12, L13, L14) no question is open; leave something unanswered there
  · L2 announces instead of telling (in this video, let's take a look); say the thing itself
```

書き直した稿は *"The Moon is leaving. It's taking something."*（月が去っていく。何かを持ち去りながら）で始まり、数行ごとに新しい問いを開き、最初の問いに最後の一文で答えます。チェックは合格し、ナレーションだけを読んだ読み手は、フック、結末、物語全体、感触のすべてを受け取りました。すべてのファイル、2回のブラインドリード、各事実の出典は [`examples/moon-drift`](examples/moon-drift) にあります。

## 例：60秒のセリフなし短編

アイデア：*夏。祖母の家の縁側で、小さな女の子が雷雨が過ぎるのを待つ。60秒、セリフなし、AI 動画。*

まず、**画がずれてしまった**ビートシート。作者が言いたいのは「トンボを捕まえたい女の子のところに、トンボが自分からやって来る。彼女は捕まえずにそっとしておく」ですが、画は雨待ちとスイカを食べる場面になってしまいました。形式のチェックはすべて合格します：尺、ビート、書式。画だけを渡されたブラインドリードの読み手は、別の映画を読み取ります：

```
  The story in one sentence: A girl on a porch is caught by a sudden thunderstorm, and her grandmother turns the scare into a quiet shared moment over watermelon while the rain keeps falling.

  no match  hook: The author wants the audience left asking whether she will catch the dragonfly (net in hand, reaching for it); the reader only asked whether a storm is coming and what the girl is waiting for or worried about.
  no match  ending: … The rain has not stopped, there is no run after the dragonfly, and the dragonfly question is left unresolved.
  no match  whole story: … the dragonfly arc and her letting it go are missing.
```

書き直したシートも、1回目ではまだ1つ外していました：最後の画が、彼女がトンボを見ているところだけで、作者が意図した結末が画面に出ていなかったのです。画を1つ変え、新しい読み手と新しい判定役で2回目：

```
  The story in one sentence: A girl out to net a red dragonfly is driven indoors by a sudden storm, and when the soaked dragonfly lands on her net she chooses to let it be, then chases it barefoot after the rain with the net left behind.
  matches   hook · reversal · ending · whole story · feeling
```

計画では、生成する各クリップは次のようになります：

```
  clip 4 | 25–39 s | multi-shot, shots [6, 7] | first frame: from-previous-real-frame, Same camera position as clip 2: derive from its medium real frame
         | end frame: The dragonfly settled on the pole, wings flat, the girl out of focus behind it
         | likely failure: An extra dragonfly appears as it lands, or it lands somewhere else | workaround: Show the dragonfly only flying in from the left and settling, two steps
```

編集の後、検証が実際のカットと無音を測ります。この実行は、わざと壊したテスト動画で行ったものです（物語そのものは生成していません）：

```
  MISMATCH  Longest stretch without a cut: 31.0–45.0 s, 14.0 s in all, well over the longest shot in the plan (8 s)
  MISMATCH  No sound from 50.02 to 51.01 s; the plan does not stop the sound here: most likely the ambience dropped out between two clips
  · Cuts in the video that the plan does not have: 56.0 s (a generated clip that cut by itself midway also shows up here; check each one)
```

この実行のすべてのファイルは、サブエージェントの回答も含めて [`examples/veranda-rain`](examples/veranda-rain) にあります。出力は少し削って引用しています（… の箇所）。読み手はモデルです。不一致は見直す価値がありますが、一致したからといって観客に伝わる証明にはなりません。

## インストール

**Claude Code** のプラグインとして：

```text
/plugin marketplace add millennialdreamer/millen-plotreel
/plugin install millen-plotreel@millen-plotreel
```

**Skills CLI が対応するエージェント**（Claude Code、Codex、Cursor、Gemini CLI など）：

```bash
npx skills add millennialdreamer/millen-plotreel
```

**手動で**：リポジトリ全体を、エージェントがスキルを読み込むフォルダにクローンします（Claude Code は `~/.claude/skills/`、Codex は `~/.agents/skills/`）：

```bash
git clone https://github.com/millennialdreamer/millen-plotreel ~/.claude/skills/millen-plotreel
```

Python 3.9 以上が必要で、サードパーティのパッケージは不要です。素材チェック、素材のフィット、`roughcut`、`export`、`verify`、`teardown` には `ffmpeg` と `ffprobe` が必要です。インストールを確かめるには、スキルのフォルダで `python3 scripts/selftest.py` を実行します。ネットワークもモデルも不要で、最後の行が `All passed` なら大丈夫です。

**30秒で試す**：リポジトリのルートから、準備なしで実行できます。どちらも上のナレーションの例のファイルを確かめ、`All passed` と出ます。

```bash
python3 scripts/check.py examples/moon-drift/beats.json
python3 scripts/narrate.py examples/moon-drift/lines.json --check
```

あとはエージェントに話しかけるだけです：*「月が遠ざかっている理由を60秒で解説する動画。構造を決めてナレーションを書いて」*、*「旅行で撮ったクリップのフォルダです。何が作れる？」* コマンドは [ja/SKILL.ja.md](ja/SKILL.ja.md) を参照してください。

## 実行の流れ

プログラム自体はモデルを必要としません。読むことが必要な工程（アイデアを構造に当てはめる、ブラインドリード、分解）では、プログラムが質問をファイル（`prompt.txt`）に書き、次のコマンドを表示して、終了コード `2` で終わります。エージェントはその質問を文脈を持たないサブエージェントに渡し、JSON の回答を保存し、同じコマンドを `--answer` とその回答ファイルのパス付きで再実行します。パスはプログラムが表示し、回答ファイルはスキルのフォルダではなく、その回の出力フォルダに置きます。手順の全体は [ja/SKILL.ja.md](ja/SKILL.ja.md) に、通しで実行したときのすべてのファイルは [`examples/veranda-rain`](examples/veranda-rain) にあります。

プログラムに自分でモデルを呼ばせたい場合は、標準入力でプロンプトを読み、回答を出力するコマンドを設定します：

```bash
export PLOTREEL_LLM_CMD="your-command"        # 画像があれば、そのパスが PLOTREEL_IMAGES に1行に1つずつ入る
export PLOTREEL_RISKS=/path/to/my-risks.json  # 任意：AI 動画が失敗しやすいショットの自分用リスト。形式は data/risks.json と同じ
```

同じ設定は `local/local.json` にも書けます（`{"model_command": "…", "risk_file": "…", "language": "zh"}`）。`local/` は git の対象外で、自分のマシン用です。プラグインマーケットや `npx` で入れた場合、更新でスキルのフォルダーごと置き換わります。`PLOTREEL_LOCAL_FILE=~/.config/plotreel.json`（パスは任意）を設定すると、この設定と保存した話速を外に置けます。

## millen-vfreel・millen-tunereel と一緒に使う

millen-plotreel は単独で動きます。ほかの2つは必要ありません。

- **[millen-vfreel](https://github.com/millennialdreamer/millen-vfreel)** はコードアニメーションの解説動画を作ります。millen-plotreel が隣にインストールされていると、millen-vfreel は台本を書く前にそれを呼び出します：`fit.py` が題材に合う骨格を選び（`--type voiceover` を付けると解説用の骨格が先に来ます）、`check.py` がビートシートを、`narrate.py --check` がナレーションを確かめ、`blindread.py` がブラインドリードを行います。骨格は台本に `plotreel:<id> <name>` として記録されます。millen-plotreel がなくても、millen-vfreel はこれまでどおり動画を作ります。
- **[millen-tunereel](https://github.com/millennialdreamer/millen-tunereel)** は音楽を選び、敷き込みます。ここでの `roughcut.py --music` は、リズムを判断できるように粗編集の下に音楽ベッドを敷くだけです。曲選び、音量、最終ミックスは millen-tunereel の仕事です。

millen-vfreel が呼び出すスクリプト、その引数と終了コード（0 合格、1 不合格、2 回答待ち）は安定させています。変更する場合は事前に告知します。

## ライブラリの中身

151 のエントリーが、1つ1ファイルで [`data/structures/`](data/structures) にあります：66 の骨格（三幕構成、ストーリーサークル、セブンポイント、起承転結、序破急、ショートドラマの爽快ループ、モチーフ変奏、羅生門型、予告編の三部構成、そして逆ピラミッド、SCQA、謎から入る型、よくある誤解から入る型、モノを追う型などの解説用構造 …）、54 の追加技法（ドラマティック・アイロニー、チェーホフの銃、But/Therefore、課金ポイントのクリフハンガー、J カットと L カット …）、31 の原型。各ビートには、その機能（解説動画では、視聴者が何を知るか、どの問いを開くか・答えるか）、実在の映画の場面、慣例的なショットとカットの選び方、AI 動画が失敗しやすい点が付いています。各エントリーには、60秒や15秒に縮める方法とよくある間違いも添えています。自動フィット（`fit.py`、`teardown.py`）が選ぶのは中核の 90 エントリー（`A`–`H`、`X`）のうち 52 の骨格で、61 の `N…` は手で選ぶ追加分です（`beats.py <id>`）。

## 検証したこと、していないこと

ライブラリは AI が調べ、人が抜き取りで確認したものです。147 のエントリーに出典があり（うち 15 は調査中に出典を開いて確認していません。`docs/STRUCTURES.md` に印があります）、4 は出典なしの通説に従っています。`N…` で始まる番号のエントリーは後から加えたもので、タイプタグが未確認のため、`fit.py` と `teardown.py` は自分からは選びません。使うには名指ししてください。388 のビートのうち 374 に映画の例があります（解説用の骨格 `X1`–`X13` では、例は実在の記事、講演、動画で、本文や書き起こしと照らし合わせ、段落やタイムスタンプを付けています。68 のビートのうち 5 は、その作品に該当する部分がなかったため空欄です）。2回目の確認で 37 を修正しましたが、**すべての映画を誰かが観たわけではありません**。ショットとカットの既定の提案は慣例で、ほとんどは経験則と明記しています。ナレーションシートの話す時間は語数からの推定で、録音ではありません。音楽にカットを合わせるビート検出は、単純な音量の立ち上がり検出です。書き出したタイムラインはフォーマット仕様と照合しましたが、テストスイートで Final Cut Pro、Resolve、Premiere で開いてはいません。カット検出はディゾルブを見逃し、暗くコントラストの低い映像ではハードカットも見逃すことがあるので、ショット数は抽出したフレームと照らし合わせてください。ブラインドリードの読み手と判定役はモデルで、間違えることがあります。プログラムが確かめるのは形式と数値です。**映画がよいかどうかは判断できません。**

## 貢献

エントリーを直す、映画の例を足す、構造を追加する：[ja/CONTRIBUTING.ja.md](ja/CONTRIBUTING.ja.md) を参照してください。どのエントリーも英語（`data/structures/`）と中国語（`data/zh/structures/`）の両方にあり、`build.py` が両者の一致を確かめます。変更した後は：

```bash
python3 scripts/build.py && python3 scripts/selftest.py
```

## これは何でないか

台本ジェネレーターではありません。画像や動画のジェネレーターでもありません。どの映画も同じに見えてしまうテンプレートでもなく（どの規則も、理由を書けば上書きできます）、他人の動画をショット単位で複製するツールでもありません。

## ライセンス

コード：[Apache-2.0](LICENSE)。`data/`、`docs/`、`examples/` の内容：[CC BY 4.0](LICENSE-DATA)。ここで触れている構造の手法（商標登録された名称を含む）は、それぞれの著者と権利者に帰属します。本プロジェクトは彼らと関係がなく、言い換えて紹介し、原典にリンクしています。手法を本当に身につけるには、原著を読んでください。

<!-- more-from-author:start -->

## 役に立ったら

[millen-plotreel](https://github.com/millennialdreamer/millen-plotreel) に ⭐ を付けてもらえると、ほかの人が見つけやすくなります。質問・アイデア・作ったものは [Discussions](https://github.com/millennialdreamer/millen-plotreel/discussions) へどうぞ。

同じ作者のほかのプロジェクト：

- [millen-prism](https://github.com/millennialdreamer/millen-prism): いいね数ではなく保存率で SNS 投稿を分析（小紅書・ビリビリ・抖音）
- [millen-cheaplane](https://github.com/millennialdreamer/millen-cheaplane): 雑務を安いモデルに回してメインモデルの枠を節約する MCP サーバー
- [millen-reels](https://github.com/millennialdreamer/millen-reels): 構成・映像・音楽の 3 スキルで短い解説動画を作る
- [millen-vfreel](https://github.com/millennialdreamer/millen-vfreel): 話題を入れると出典付きの縦型解説動画が出る（Remotion）
- [millen-tunereel](https://github.com/millennialdreamer/millen-tunereel): 既存の曲で動画に BGM を付ける
- [millen-mirage](https://github.com/millennialdreamer/millen-mirage): ブラウザ自動化が絞られ始めたら BAN の前に気づく
- [millen-projtree](https://github.com/millennialdreamer/millen-projtree): チーム・目標・プロジェクトを、全ノードが同じ問いに答えるツリーに分解

<!-- more-from-author:end -->
