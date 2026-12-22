# AIP 更新パイプライン

`run.sh` が AIP Japan の AD 2（飛行場ごとのPDF、`ICAO__YYYYMMDD` フォルダ）から次を作り直し、`index.html` に書き込みます。

- 手順の経路・高度（コーディング表）`PLD`、fix座標 `PCD`
- SIDの滑走路の補完（`DB` のSID）
- チャート画像 `charts/`（AD 2 の日付が変わった飛行場だけ）と索引 `CHX`
- AIRAC の有効日

自動で更新しないもの：飛行場の基本データ（滑走路・周波数・手順一覧・ミニマ）、航空路・fix・管制区、従来型進入の形（`CVD`, `ARCP`）。

GitHub Actions の「AIP update」から実行すると、変更点のレポート付きでプルリクエストを作ります。


## LPV の MSAS チャンネルと FAS DATA BLOCK（2026-12-22）
- `python3 fas_extract.py fas.json 新しいzip 古いzip ...`：AD2_Separate の IAC（RNP）の PDF から、チャート上部の「MSAS CHxxxxx」と FAS DATA BLOCK を取り出す。進入ごと・版（効力発生日）ごとに保存し、アプリの進入の版と同じものを FMS が使う。
- 文字が取り出せないページ（RJEO RNP RWY31 の FAS DATA BLOCK）は、チャートの画像を目で読んで fas_extract.py の IMG に書いた。照合ページの「不確定」に入れてある。
- `python3 fas_embed.py`：fas.json を FMS（tools/fms/fms.js の FASD）に埋め込む。そのあと inject.py → build_pwa.py。
