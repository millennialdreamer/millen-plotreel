# タイムラインの書き出し（export.py、ffmpeg が必要）

[SKILL.ja.md](../SKILL.ja.md) の参照ページです。手順の順序はそちらにあり、そこからここにリンクしています。このページには詳細がすべてあります。コマンドはスキルの `scripts/` フォルダで実行します。

```
python3 export.py /somewhere/fit/plan_A.json --out /somewhere/rough_A
```

**タイムラインの書き出し**（`export.py`）：同じ計画を、編集できるタイムラインとして。Final Cut Pro 用の FCPXML 1.8（DaVinci Resolve でも読み込めます）：メディアは絶対パスのファイル URL、ディゾルブはクロスディゾルブ、黒へのフェードはギャップをはさんだ2つのディゾルブ、sound-leads はスプリット編集、各ビートの始まりにビート名のマーカー。Premiere、Resolve、Avid 用の CMX3600 EDL：クリップは名前で再リンク（`* FROM CLIP NAME`）、ディゾルブは `D` イベント、黒は `BL` を経由、ビートは `* LOC:` コメント。フレームレートと素材のタイムコードは ffprobe から取ります（上書きは `--fps`）。FCPXML は開発中に Apple の 1.8 DTD と照合していますが、テストスイートで Final Cut Pro や Resolve で開いてはいません。
- CapCut デスクトップ版：バージョン 9.9 は画面に「Import AAF, XML, and FCPXML files」を挙げ、FCPXML 1.8 と Premiere XML の変換器を同梱しています。EDL の読み込み機能はありません。CapCut が同梱する OpenTimelineIO 0.18.1 の FCPXML アダプターで読み戻すと、実際の 30 秒・6 ショットの書き出しは、正しい長さ、クリップ、ギャップとしての黒へのフェード、すべてのビートマーカーを保っていました。ディゾルブは落ちたので、そこはハードカットになると考えてください。CapCut 自身のヘルプページには今も他社のプロジェクトは読み込めないと書かれているので（[CapCut help](https://www.capcut.com/help/how-to-export-pro-project)）、手元のバージョンで確かめてください。JianYing Pro（剪映专业版）：FCPXML、EDL、Premiere XML を読み込めるという公式の記述は見つかりませんでした。
