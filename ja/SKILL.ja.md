---
name: "millen-plotreel"
description: "ナレーション解説動画（コードアニメーション解説や画面録画の解説を含む）と実写素材の編集、次いで短編映画のための物語構造の方法。手作業でもどのツールでも使え、同梱のスクリプトは任意の自動チェック。一行のアイデア、台本、素材のフォルダから、最も近い構造（ライブラリに 151）を当てはめ、内容をすべてのビートに割り振る。そのうえで、話す速さに合わせてナレーションを一文ずつ書き、いつも問いが開いたままかを確かめる。あるいは素材の使える区間を見つけて粗編集し、Final Cut Pro、Resolve、Premiere 用のタイムラインを書き出す。あるいはショットと AI クリップを計画する。ユーザーがアイデア・台本・解説動画の構成のしかた、ナレーションの書き方や尺、素材から何が作れるか、粗編集や編集できるタイムライン、ビートシートやショットリストを求めたとき、または「話が平板」と言ったときに使う。日本語：ナレーション原稿を書いて、コードアニメーション解説、画面録画の解説、この素材をどう編集する、編集プロジェクトを書き出して、このアイデアをどう構成する、ビートを組んで、絵コンテを作って、話が平板。中国語：代码动画讲解、录屏讲解、vibecoding 讲解片。動画は生成しない。"
license: "Apache-2.0"
compatibility: "Python 3.9 以上（標準ライブラリのみ）が必要。素材のフィット、素材チェック、粗編集、タイムラインの書き出し、検証、分解には ffmpeg と ffprobe が必要。ユーザーが設定しない限り、ネットワークも外部モデルも使わない。"
---

# millen-plotreel：物語構造、方法が先

一行のアイデアから、撮影・編集・検証まで使える計画へ。下の方法は手作業でもどのツールでも使えます。構造、尺、規則はプログラムが確かめます。書いたものが意図どおりに読めるかは、意図を知らない読み手が確かめます。画面に何を映すかを書くのはあなたです。

言語：この日本語版は、正本である英語版 [`SKILL.md`](../SKILL.md) と同じ内容です。中国語版は [`zh/SKILL.zh.md`](../zh/SKILL.zh.md) です。プログラムは既定で英語を出力します。ユーザーが中国語で作業する場合は、すべてのコマンドに `--lang zh` を付けます（または `PLOTREEL_LANG=zh` を設定します）。そうするとメッセージ、サブエージェントへの質問、書き出すファイルが中国語になります。フィールド名と固定値は、入力ではどちらの言語でも受け付けます。それ以外の言語（日本語を含む）では、英語で実行し、結果をユーザーの言語で伝えてください。

プログラムはスキルの `scripts/` フォルダにあります。まずそこに `cd` してください。ビートシートと計画は、ユーザー自身のプロジェクトフォルダか一時フォルダに置き、スキルのフォルダの中には決して置かないでください。どのプログラムにも `-h` があります。

このページには、手順の順序と、いつどのプログラムを実行するかを書いています。各工程のフラグ、上限、規則はすべて `references/` のそれぞれのページにあり、下からリンクしています。その工程を実行する前に、そのページを読んでください。

## 方法（手作業でも、どのツールでも）

この規則がスキルそのものです。プログラムはそれを自動化するだけです。

1. **内容を既知の骨格に当てはめ**、埋める前に各ビートが何をすべきかを読みます。
2. **各ビートの画は、カメラ、画面、マイクがとらえられるもの**：心の中や「私たちは気づく」は書きません。
3. **ビートは「しかし」か「だから」でつなぎ**、「そして」ではつなぎません。リズムやモチーフで進む骨格は変奏、加速、減速、間でつなぎます。
4. **仕込みは必ず回収し**、結末は冒頭が約束したものに答えます。
5. **ナレーションの単位は話される文**で、話す速さで計時します。問いはいつも一つ開いたままにし、最後に閉じます。
6. **ブラインドリード**：意図を知らない人が、シートや編集を意図どおりに読めなければなりません。意図ではなく画を変えます。
7. **完成した編集を計画と照らし合わせます**：カット、つなぎ目、無音、長さ。それから通して観ます。

`data/structures/*.json` のライブラリはふつうの JSON で、手で読めます。スクリプトは下書きとチェックを担い、どれも任意です。

## 流れ

| 問い | プログラム | 入力 | 出力 |
|---|---|---|---|
| 手元のものに合う構造はどれか？ | `fit.py` | アイデア、台本、または素材のフォルダ | 最も近い骨格を2つか3つ、内容をすでに各ビートに割り振った状態で。素材の場合は IN 点と OUT 点付きの計画も |
| ビートシートは規則に沿っているか？ | `check.py` | ビートシート | 尺、欠けたビート、目に見えない書き方、「そして」でつないだだけの箇所、回収されない伏線 |
| 意図どおりに読めるか？ | `blindread.py` | チェックに合格したビートシート | 文脈を持たない読み手が受け取ったもの。意図と項目ごとに比較 |
| ナレーターは一文ずつ何を言うか？（ナレーション） | `narrate.py` | チェックに合格したビートシート | ナレーションシート：各行を話す速さで計時し、何を開いたままにし、何に答え、画面に何が映るか。`--check` で長さ、最初の一文、未回答の問い、息継ぎを確認。`--recording` で声から計時し直し、`--plan` で編集計画にする |
| どう撮り、どう編集し、AI でどう作るか？ | `plan.py` | チェックに合格したビートシート | 計画：ショットリスト、カットとリズム、音と音楽、AI クリップとそのつなぎ方 |
| 素材のどの区間が使えるか？ | `footage.py` | クリップのフォルダ | クリップごとに：サイズ、フレームレート、音。黒、静止、とても暗い・明るい区間、無音、シーンの切れ目。使える範囲 |
| 素材を編集するとどう見えるか？ | `roughcut.py` | 素材の IN 点を含む計画 | 計画どおりのトランジションでつないだ粗編集。音楽ベッド、ナレーション、文やビートに合わせたカットは任意 |
| 編集ソフトでどう仕上げるか？ | `export.py` | 同じ計画 | FCPXML（Final Cut Pro、Resolve）と CMX3600 EDL（Premiere、Resolve、Avid） |
| 編集は計画と合っているか？ | `verify.py` | 編集済みまたは粗編集の動画と、その計画 | 実際のカットと無音。抜けたカット、見えたつなぎ目、音の途切れ。`--frames` で編集のブラインドリード |
| あの動画はなぜうまくいっているのか、借りられるか？ | `teardown.py` | 参考動画 | その骨格、ビートの時間配分、ショットの長さ、フック |

ほかに手動で使うものが2つあります：`pick.py`（尺とタイプだけで、まだ内容がないとき：どの骨格が合うかを見る）と `beats.py`（名前を指定した骨格1つ → 尺付きの空のビートシート）。

ライブラリは `data/structures/` で、1エントリー1ファイルです（中国語は `data/zh/structures/`）。全 151 エントリーのうち、中核の 90（`A`–`H`、`X`）は確認済みのセットで、自動フィットはその中の 52 の骨格から選びます。61 の `N…` は手動で選ぶ追加分です。1つを見るには `data/structures/<id>.json` を読みます。`docs/STRUCTURES.md` を丸ごと読まないでください（人が眺めるためのもので、数千行あります）。種類は3つ：**骨格**（映画を始めから終わりまで運ぶ）、**追加技法**（骨格の上に重ねる技法）、**原型**（方向を選ぶためのもの）。1つの版 = 骨格1つ + 追加技法0〜2つ（推奨であり、強制はされません）。

固定値（タイプ、ビート間のつながり、カットイン、音楽、AI クリップの最初のフレーム）は英語のコードです（中国語の語も受け付けます）。一覧：[references/values.ja.md](references/values.ja.md)。

## ユーザーの手元にあるものから始める

3つの道があり、得意なものから順に：ナレーションやコードアニメーションの解説動画、実写素材の編集、短編映画や AI クリップ。どれもここから始めます。

1. **ユーザーが何を渡したかを見ます**。会話にすでにあるものを尋ねないでください：
   - 台本、シーンリスト、ナレーション原稿（どれほど粗くても）→ テキストファイルに保存して `--script`
   - 撮影または生成したクリップ → 1つのフォルダにまとめて `--footage`
   - アイデアだけ → `--idea`

   ユーザーが尺とタイプを言っていれば渡します（`--seconds`、`--type`）。言っていなければ省き、内容に決めさせます。

2. **フィット**（[references/fit.ja.md](references/fit.ja.md)）
   ```
   python3 fit.py --script /somewhere/script.txt --out /somewhere/fit
   python3 fit.py --footage /somewhere/clips --health /somewhere/health/footage.json --out /somewhere/fit    # ffmpeg が必要。先に footage.py を実行する
   python3 fit.py --idea "Summer. A girl waits out a thunderstorm on her grandmother's porch." --seconds 60 --out /somewhere/fit
   ```
   終了コード 2 は質問が待っているという意味です：`prompt.txt` を文脈を持たないサブエージェントに渡し、JSON だけを `--out` フォルダの `answer.json` として保存させ、同じコマンドを `--answer /somewhere/fit/answer.json` 付きで再実行します（コマンド全体が表示されます。`answer.json` とだけ書いて現在のフォルダになければ、`--out` フォルダを探します）。各骨格がどれだけ合うかを報告し、`version_A.json`、`version_B.json` … を書き出します（素材の場合は `plan_A.json` も）。入力の種類ごとの扱い、`--like`、量の上限は参照ページにあります。

3. **エントリーを読みます**：先に進めるすべての骨格について `data/structures/<id>.json` を読みます。読まずにビートを並べるのは当て推量です。

4. **ビートシートを仕上げます**：`picture` には見て聞けるものだけ。`link` は `but` か `therefore` だけ（リズムやモチーフで進む骨格では `variation`、`faster`、`slower`、`pause` も）。仕込みと回収。統合または削除したビートは理由を添えて。ブラインドリードが比較する意図のフィールド。各フィールドの詳細：[references/beat-sheet.ja.md](references/beat-sheet.ja.md)。

5. **チェックし、それからブラインドリード**（[references/beat-sheet.ja.md](references/beat-sheet.ja.md)）
   ```
   python3 check.py /somewhere/version_A.json            # AI 生成の映画には --aigc を付ける
   python3 blindread.py /somewhere/version_A.json --question     # 表示された質問を文脈を持たないサブエージェントに渡し、回答を /somewhere/answer.json に保存
   python3 blindread.py /somewhere/version_A.json --answer /somewhere/answer.json       # 判定役への質問を表示。別のサブエージェントに渡し、/somewhere/verdict.json に保存
   python3 blindread.py /somewhere/version_A.json --answer /somewhere/answer.json --judge /somewhere/verdict.json
   ```
   チェックが合格するまで直し、ブラインドリードが項目ごとに一致したら先に進みます。読み手と判定役は意図を知らないサブエージェントで、あなたではありません。意図ではなく画を変えます。最大2回まで。サブエージェントを起動できない場合の対処は参照ページにあります。自分で答えないでください。

6. **ユーザーに選んでもらいます。** 各版について4つのことを伝えます：いちばん引き込まれるビート、いちばん崩れやすいビート、この骨格がこのアイデアに合う理由、アイデアから外れているかどうか。理由を添えて1つを勧めます。版は混ぜてもかまいません。何を借りたかを伝えてください。

## ナレーション動画：ナレーションシート

1人のナレーターが運ぶ映画（解説動画、ニュース解説、30〜90秒のコードアニメーション動画）では、単位はショットではなく話される文です。ビートシートがチェックに合格したら、ナレーションを起こし、書き、チェックします。声を録音したら、録音から計時し、編集計画にします。各フィールド、上限、フラグ：[references/narration.ja.md](references/narration.ja.md)。

```
python3 narrate.py /somewhere/version_A.json --out /somewhere/lines.json     # --speech en|zh|ja（テキストから推定）、速さを変えるには --rate
python3 narrate.py /somewhere/lines.json --check
python3 blindread.py /somewhere/lines.json --question                       # ナレーションだけでのブラインドリード。その後は上と同じく --answer / --judge
python3 narrate.py /somewhere/lines.json --recording /somewhere/voice.wav [--subs /somewhere/voice.srt] [--save-rate NAME]
python3 narrate.py /somewhere/lines.json --plan /somewhere/plan.json [--footage-map /somewhere/map.json | --footage /somewhere/clips]
```

## 素材がある場合：確かめ、編集し、編集ソフトへ（ffmpeg が必要）

```
python3 footage.py /somewhere/clips --out /somewhere/health
python3 roughcut.py /somewhere/fit/plan_A.json --out /somewhere/rough_A.mp4
python3 export.py /somewhere/fit/plan_A.json --out /somewhere/rough_A
```

- **素材チェック**（`footage.py`）：黒・静止・露出の悪い区間、無音、シーンの切れ目、使える範囲。フィットの前に実行します。[references/footage.ja.md](references/footage.ja.md)
- **粗編集**（`roughcut.py`）：計画をトランジション付きで1本の映画につなぎます。ダッキング付きの音楽ベッド、ナレーション、文やビートへのカットの吸着、ラウドネスの正規化は任意。映画の隣に書き出される計画（`<name>_plan.json`）を `verify.py` と `export.py` に渡します。[references/roughcut.ja.md](references/roughcut.ja.md)
- **タイムラインの書き出し**（`export.py`）：FCPXML 1.8 と CMX3600 EDL、そして各編集ソフトがそこから何を保つか。[references/export.ja.md](references/export.ja.md)

## 選んだ後：計画

```
python3 plan.py /somewhere/version_A.json --out /somewhere/plan.json     # AI 生成の映画には --aigc。1回の生成が 5〜15 秒でなければ --clip-seconds 4,10
python3 plan.py /somewhere/plan.json --resplit                            # --aigc の計画：ショットを変えた後に実行
python3 plan.py /somewhere/plan.json --check                             # こちらにも --aigc を付ける
```

草稿のショットサイズ、動き、長さ、カット、音楽は出発点です。物語に合わないものは変えてください。秒数は途切れずに続け、意図的に規則を破るときはその理由のフィールドを埋めます。AI 生成の映画では、さらにキー画像、位置関係、各クリップが前のクリップにどうつながるかが必要です（ないと `--check --aigc` が止めます）。計画は計画であって、プロンプトではありません。ショットごとのあなたの役割と AI のフィールド：[references/plan.ja.md](references/plan.ja.md)。

## 編集の後：検証（ffmpeg が必要）

```
python3 verify.py /somewhere/final.mp4 /somewhere/plan.json
```

編集が計画からずれている所（抜けたカット、見えたつなぎ目、計画にない無音、長さ）を報告します。`--frames` で編集のブラインドリードを加えます。測るだけで、映画全体はやはり人が観る必要があります。[references/verify.ja.md](references/verify.ja.md)

## 参考動画から借りる：分解（ffmpeg が必要）

```
python3 teardown.py /somewhere/reference.mp4 --out /somewhere/teardown.json
python3 fit.py --idea "…" --seconds 60 --like /somewhere/teardown.json --out /somewhere/fit
```

`teardown.py` は参考動画の骨格、ビートの時間配分、ショットのリズムを測り、`fit.py --like` がそれを借ります。借りるのは骨格とリズムで、画と物語はユーザー自身のものでなければなりません。作り手の動画をショット単位で複製するためには使わないでください。[references/teardown.ja.md](references/teardown.ja.md)

## 物語がすでにある、または平板に感じる

最も近い骨格にビートシートとして当てはめ、チェックとブラインドリードを行います。それから3つの問いを立てます：一文で言えるか。中盤に状況が反転するビートがあるか。主人公はどん底から自分の行動で抜け出すか。雰囲気で進む映画では代わりに：感情は上がり下がりしているか。繰り返し現れるものは、戻ってくるたびに違う意味を持っているか。

平板さへの3つの処方：「そして」をすべて「しかし」か「だから」に置き換える（F3）。観客は知っていて登場人物は知らないことを加える（E6）。いちばんよい画を冒頭に移し、残りをフラッシュバックで語る（D1）。

## millen-vfreel・millen-tunereel との連携

このスキルは単独で動きます。millen-reels の3つのうちの1つでもあります：
- millen-vfreel（コードアニメーションの解説動画）は、台本を書く前に、自分のエピソードフォルダから `fit.py --type voiceover`、`check.py`、`narrate.py --check`、`blindread.py` を呼び出し、骨格を `plotreel:<id> <name>` として記録します。これらのスクリプトの引数と終了コード（0 合格、1 不合格、2 回答待ち）はそのまま保ってください。
- millen-tunereel は音楽を選び、敷き込みます。ユーザーが映画に合う曲を選んでほしいなら、それは millen-tunereel の仕事です。`roughcut.py --music` は粗編集の下にベッドを敷くだけです。

## 自分用に変える

- 固定値とその中国語：`scripts/terms.json`。
- しきい値はフラグで変えます（例：`footage.py --dark --min-usable`、`verify.py --threshold`、`roughcut.py --duck-db`）。各プログラムの `-h` に一覧があります。
- 話す速さと出典：`data/narration.json`。実行ごとには `narrate.py --rate`。測った声は `--save-rate NAME` で保存し、`--voice-name NAME` で使います。
- 自分の構造：既存のエントリーと同じ形で `data/structures/<id>.json` を加え、中国語版を `data/zh/structures/` に置き、`python3 build.py` を実行します（両方を確かめ、`docs/` を作り直します）。
- AI 動画が失敗しやすいショットの自分用リスト：`PLOTREEL_RISKS=/path/risks.json`。形式は `data/risks.json` と同じ。
- 終了コード 2 で待つ代わりに外部モデルを使う：`PLOTREEL_LLM_CMD="command"`（プロンプトは標準入力、回答は標準出力、画像のパスは `PLOTREEL_IMAGES`）。`model_command`、`risk_file`、`language` を `local/local.json`（git の対象外）に書いても同じです。

## 限界を正直に

プログラムが確かめられるのは、形式、意図が読み取れるか、計画が規則に沿っているか、カット・長さ・無音だけです。映画がよいかどうかはわからないので、人が観る必要があります。どの不合格も理由を書けば通せます。規則は注意喚起であって、鋳型ではありません。カット検出、ブラインドリードの読み手、ライブラリにはそれぞれ限界があり、`N…` で始まるエントリーは自動では選ばれません：[references/limits.ja.md](references/limits.ja.md)。

プログラムやデータを変えた後は、`python3 selftest.py` と `python3 build.py` を実行してください。
