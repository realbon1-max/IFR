# 照合ページの「不確定」リスト（uncertain.js）

アプリが推定・補完・近似した手順は、すべて照合ページ（check.html）の「不確定」に入れる。

- 自動：SID・STAR を手順ごとに分けたときの印（仮称・向きから割り当て・滑走路からの部分を補完）。アプリの DB から読み出す。
- 手作業：manual.json に {a: 飛行場, k: SID|STAR|APP, c: チャート名（check.js の名前）, n: 手順名, why: 理由, t: 日付} を足す。

作り直し：アプリをローカルで開ける状態にして `node build.js http://localhost:8765/`（../../uncertain.js を書く）。
hoistops/ifr にも check.html と uncertain.js をコピーする。
