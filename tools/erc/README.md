# エンルートチャートのタイル（飛行モードの「ENRC重ね」「ARC重ね」）

AIPのENRC1〜4・ARC（6地域）のPDFを、地図と同じタイル（256px、webp）に変換する。

1. PDF を `<AIRAC>` 付きの名前（例 `ENRC1_20261126.pdf`）で作業フォルダに置き、`nav.json`（アプリの NAV）を用意する
2. `python3 snap.py *.pdf` … PDF上の地点名と記号の位置を NAV の座標と照らし、ランベルト図法（標準緯線30°・43°）からの変換を求めて `geo.json` に書く（ずれの中央値は約0.7pt＝0.3km）
3. `python3 gen.py out` … タイルを作る（ENRC：z5–6はENRC4、z7–10はENRC1–3／ARC：z8–11）。枠の外とENRC3・ENRC4の差し込み図は透明にする
4. `out/*` を `erc/<AIRAC>/` に置き、アプリの `ERCB` の日付を変える
