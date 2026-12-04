# エントリーを読み、ビートシートを仕上げ、チェックとブラインドリード

[SKILL.ja.md](../SKILL.ja.md) の参照ページです。手順の順序はそちらにあり、そこからここにリンクしています。このページには詳細がすべてあります。コマンドはスキルの `scripts/` フォルダで実行します。

3. **エントリーを読みます**：先に進めるすべての骨格について `data/structures/<id>.json` を読みます。各ビートが何をしなければならないか、映画の例、縮め方、よくある間違い。読まずにビートを並べるのは当て推量です。

4. **ビートシートを仕上げます。** フィットした版では、`link` はまだ空で、`to-add` のビートは決める必要があります。
   - `picture`：観客が実際に見て聞けるもの。「気づく」「成長する」など、カメラで撮れないものは書きません。
   - `link`：`but` か `therefore` だけ。リズムやモチーフで進む骨格では `variation`、`faster`、`slower`、`pause` も使えます。
   - `setups` / `payoffs`：このビートが仕込むもの、以前に仕込んだものから何を使うか。次のエピソードに残すものは `left_for_next_episode` に入れます。
   - 統合または削除したビートは、理由を添えて `merged_or_dropped` に入れます。空のシートの `notes`（「Beats that must not be dropped」、「the seconds below are an equal split」）に従ってください。
   - `idea`、`types`、`feeling`、`opening_question`、`ending_answer`、`departs_from_idea` を埋めます。ブラインドリードはこれらと比較します。

5. **チェックし、それからブラインドリード。** チェックが合格するまで直し、ブラインドリードが項目ごとに一致したら先に進みます（4項目：フック、反転——リズムや雰囲気で進む骨格ではリズム——、結末、物語全体。シートが `feeling` を埋めていれば5項目めの感触）。
   ```
   python3 check.py /somewhere/version_A.json            # AI 生成の映画には --aigc を付ける
   python3 blindread.py /somewhere/version_A.json --question     # 表示された質問を文脈を持たないサブエージェントに渡し、回答を /somewhere/answer.json に保存
   python3 blindread.py /somewhere/version_A.json --answer /somewhere/answer.json       # 判定役への質問を表示。別のサブエージェントに渡し、/somewhere/verdict.json に保存
   python3 blindread.py /somewhere/version_A.json --answer /somewhere/answer.json --judge /somewhere/verdict.json
   ```
   - 読み手と判定役は、意図を知らないサブエージェントでなければなりません。あなた自身はどちらにもなれません。ファイルには JSON だけを書かせてください。
   - 一致しない項目は、読み取れるようになるまで**画**を変えます。意図のフィールドを曲げて合わせないでください。ただし、読み手が受け取ったものこそ本当に作りたい物語である場合や、結末がどうしても冒頭の問いに答えられない場合は、意図またはフックを変えます。
   - 読み手がわかりにくいと感じた点は止める理由になりません。一つずつ読み、本筋に影響するものを直します。最大2回まで。2回でまだ一致しない項目があれば、どれかを正確にユーザーに伝えます。
   - サブエージェントを起動できない場合：表示された質問をユーザーに渡し、新しい会話や別のモデルで答えてもらうか、外部モデルを設定します（README 参照）。どちらもできなければこの工程を飛ばし、納品時に「ブラインドリードなし」と伝えます。自分で答えないでください。
