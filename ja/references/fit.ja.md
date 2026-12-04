# フィット：アイデア・台本・素材からビートシートへ

[SKILL.ja.md](../SKILL.ja.md) の参照ページです。手順の順序はそちらにあり、そこからここにリンクしています。このページには詳細がすべてあります。コマンドはスキルの `scripts/` フォルダで実行します。

```
python3 fit.py --idea "Summer. A girl waits out a thunderstorm on her grandmother's porch." --seconds 60 --out /somewhere/fit
python3 fit.py --script /somewhere/script.txt --out /somewhere/fit
python3 fit.py --footage /somewhere/clips --out /somewhere/fit          # ffmpeg が必要。先に footage.py を実行して --health を付ける（footage.ja.md を参照）
```

外部モデルを設定していなければ、出力フォルダに `prompt.txt` を書き（素材の場合は `frames/` にフレームも抽出し）、終了コード 2 で終わります。その質問を文脈を持たないサブエージェント（素材の場合は画像を見られるもの）に渡し、JSON だけを出力フォルダの `answer.json` として保存させ、同じコマンドを `--answer /somewhere/fit/answer.json` 付きで再実行します。コマンド全体が表示されます。プログラムはスキルの `scripts/` フォルダで実行されるので、`answer.json` とだけ書くとスキルの中に置かれてしまいます。そのため、ファイル名だけで現在のフォルダにない場合は出力フォルダを探します。
すると、各骨格がどれだけ合うか、いくつのビートが一致したか、素材に欠けているビートはどれか、素材のうち使われなかったものは何かを報告し、`version_A.json`、`version_B.json` … を書き出します。

- **アイデア**：各ビートの画は提案であって、決定ではありません。ユーザーの意図に合わせて変えてください。
- **台本**：`to-add` と印の付いたビートは原文にありません。肝心のビートそのものを足さなければならないなら、その骨格は実は合っていません。次の版に移ってください。
- **素材**：`plan_A.json` も書き出し、各ショットに使うクリップと秒数を記します。どの素材も当てはまらないビートは、撮り直すか、別の骨格にします。
- 参考動画の分解結果があるときは `--like teardown.json` を付けます。その骨格だけに当てはめ、ビートの比率とショットのリズムを参考動画から取ります。アイデアと台本専用で、`--footage` とは併用できません。
- 一度に扱えるのはクリップ最大 40 本、一般的な動画形式のみ（mp4、mov、mkv、webm …）。台本は最大 30,000 文字。それより長いものはエピソードやシーンごとに分けてください。
