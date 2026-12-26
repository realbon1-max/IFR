# AIP 更新パイプライン

`run.sh` が AIP Japan の AD 2（飛行場ごとのPDF、`ICAO__YYYYMMDD` フォルダ）から次を作り直し、`index.html` に書き込みます。

- 手順の経路・高度（コーディング表）`PLD`、fix座標 `PCD`
- SIDの滑走路の補完（`DB` のSID）
- チャート画像 `charts/`（AD 2 の日付が変わった飛行場だけ）と索引 `CHX`
- AIRAC の有効日

自動で更新しないもの：飛行場の基本データ（滑走路・周波数・手順一覧・ミニマ）、航空路・fix・管制区、従来型進入の形（`CVD`, `ARCP`）。

AD 2 の MVA チャートが変わった飛行場は、続けて `python3 ../mva/build.py <AD2_Separate> <リポジトリ>` で MVA の画像と重ね表示（`MVAX`）も作り直します（チャート画像の作り直しでは MVA の画像は消さない）。

GitHub Actions の「AIP update」から実行すると、変更点のレポート付きでプルリクエストを作ります。


## LPV の MSAS チャンネルと FAS DATA BLOCK（2026-12-22）
- `python3 fas_extract.py fas.json 新しいzip 古いzip ...`：AD2_Separate の IAC（RNP）の PDF から、チャート上部の「MSAS CHxxxxx」と FAS DATA BLOCK を取り出す。進入ごと・版（効力発生日）ごとに保存し、アプリの進入の版と同じものを FMS が使う。
- 文字が取り出せないページ（RJEO RNP RWY31 の FAS DATA BLOCK）は、チャートの画像を目で読んで fas_extract.py の IMG に書いた。照合ページの「不確定」に入れてある。
- `python3 fas_embed.py`：fas.json を FMS（tools/fms/fms.js の FASD）に埋め込む。そのあと inject.py → build_pwa.py。

## AMDT（改訂版）だけで更新するとき（2026-12-25、AIRAC 2026-12-24 で実施）
AIRAC で変わる内容は、その回の AIRAC AMDT（11月26日発行 → 12月24日有効、のように4週前に出る）にすべて入っている。全国の AD 2 の zip がなくても、前回の AD2_Separate と AMDT の PDF で作れる。
1. `manual/amdt_index_*.py`：前回の AD2_Separate の各 PDF と、AMDT の「EFF:有効日」のページの頁番号（`RJCK AD2.24-STAR-1` など）を調べる。
2. `manual/splice_*.py`：変わった飛行場だけ `ICAO__有効日` のフォルダを作り、PDF の中の変わった頁を AMDT の頁と差し替える。方式の名前が変わったり、頁の番号が付け直されたりした飛行場（今回は RJCK の STAR、RJKB、RJDA）は、頁の組み合わせとファイル名を手で決める。ほかの飛行場は前回のフォルダへのリンク。
3. `run.sh` を通す。PLD・PCD・DB は変わった飛行場の分だけ使い、ほかは前の版に戻す（前回までの手入力の直しを消さないため）。
4. `manual/db_*.py`：DB（SID/STAR/進入の一覧・ミニマ）、NAV（位置通報点・無線施設・直行経路）、CVD、IAP をチャートを見て直す。
5. 地図の線：`tools/proc/conv_*.py` の名前・fix を直し、`build_all.py` を通して、変わった飛行場の分だけ pgeo.js に入れる。MVA チャートが変わった飛行場は `tools/mva/build.py`。
6. LPV のある進入が変わったら `fas_extract.py`（変わった飛行場の zip）→ fas.json → `fas_embed.py`。

## ヘリコプター用計器飛行方式（試行運用、AIP SUP）
- `HTML=… CHARTS=…/charts SUP=…/SUP_YYYYMMDD.pdf python3 tools/aip/manual/sup_copter.py` で DB・NAV・PLD・CHX とチャート画像（charts/<空港>/SUP_*.webp）を入れ直す。何度流しても同じ結果。run.sh で作り直したあとにも流す。
- 線は tools/proc/conv_copter.py（build_all.py が読む）。render_charts.py は SUP_* の画像を消さない。
- SUP が新しくなったら、sup_copter.py の S（SUP 番号・ページ）・APP・SID と conv_copter.py をチャートに合わせて直す。
