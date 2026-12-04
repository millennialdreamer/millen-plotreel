# 参考動画から借りる：分解（ffmpeg が必要）

[SKILL.ja.md](../SKILL.ja.md) の参照ページです。手順の順序はそちらにあり、そこからここにリンクしています。このページには詳細がすべてあります。コマンドはスキルの `scripts/` フォルダで実行します。

```
python3 teardown.py reference.mp4 --out /somewhere/teardown.json
```

カットを測り、時間に沿ってフレームを抽出し、質問を書きます（出力ファイルの隣の `<out>.prompt.txt`）。フレームと質問を画像を見られるサブエージェントに渡し（あなたが画像を見られるなら自分で答えてもかまいません）、回答を出力ファイルの隣の `answer.json` に保存し、`teardown.py reference.mp4 --out /somewhere/teardown.json --answer /somewhere/answer.json` を実行します（`answer.json` とだけ書いて現在のフォルダになければ、出力ファイルのフォルダを探します）。

- まずショット数を確かめます：測定よりも明らかに多いショットがフレームに写っていれば、`--threshold 0.04` で再実行します（暗くコントラストの低い映像はカットを隠します）。多すぎるなら値を上げます。
- セリフで進む映画には `--subs film.srt` を付けます。選ばれた骨格が違っていれば `--skeleton C2` で再実行します。

それから：

```
python3 fit.py --idea "…" --seconds 60 --like /somewhere/teardown.json --out /somewhere/fit
```

`--like` は参考動画の骨格だけに当てはめ、各ビートの比率と各ショットの長さをあなたの尺に縮尺し直します。そうすると計画も同じようにカットされます。借りるのは骨格とリズムで、画と物語はユーザー自身のものでなければなりません。作り手の動画をショット単位で複製するためには使わないでください。
