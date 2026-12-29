# 照合ページの「不確定」リスト（uncertain.js）

アプリが推定・補完・近似した手順は、すべて照合ページ（check.html）の「不確定」に入れる。

- 自動：SID・STAR を手順ごとに分けたときの印（仮称・向きから割り当て・滑走路からの部分を補完）。アプリの DB から読み出す。
- 手作業：manual.json に {a: 飛行場, k: SID|STAR|APP, c: チャート名（check.js の名前）, n: 手順名, why: 理由, t: 日付} を足す。

作り直し：アプリをローカルで開ける状態にして `node build.js http://localhost:8765/`（../../uncertain.js を書く）。
hoistops/ifr にも check.html と uncertain.js をコピーする。

# 回帰テスト（変更のたびに必ず通す。配信の前に fms_keys.js の 5 状態をすべて通すこと）

- `node fms_vs_app.js http://localhost:8765/`：全飛行場・全進入・全 STAR で、FMS の進入の fix の並びがアプリの経路図の線と同じかを確かめる。
  違いが残る進入は fms_mismatch.json に書き出し、build.js で照合ページの「不確定」に入る。NG の数が増えたら配信しない。
- `node fas_check.js http://localhost:8765/`：LPV/LP のミニマがある進入すべてに、同じ版のチャートの MSAS チャンネルと FAS データがあるかを確かめる（NG が 1 つでもあれば配信しない）。

- `node fms_buttons.js`：FMS の地図の列で ▶・×n を押しても縮尺が変わらず、−／＋は効くこと（2026-12-22 の不具合の再発防止）。
- `node fms_offset.js`：STAR の最初の fix へ向かう直行区間でオフセットが入り、手前で OFFSET CANCEL NEXT WPT が出て、通過で消え、STAR の中では INVALID ENTRY になること。
- `node fms_keys.js empty|ground|enr|app|mot`：状態ごとに全ページを開き、全 LSK を 8 種類の入力で押す。例外・PAGE ERROR が 0 であること（a1_*.json に結果）。
- `node fms_posinit.js`：POSITION INIT で LOAD するまでは DIR・模擬飛行の開始が NO PRESENT POSITION、PROGRESS に距離が出ず、LOAD したあとは使えること。
- `node fms_radio.js`：RADIO の周波数が小数点なしでも入り（1187→118.700 など）、範囲外は INVALID ENTRY になること。
- `node fms_fly_all.js`：全飛行場の全進入・STAR・SID を模擬飛行で最後まで飛ばす。止まる・回り続ける・位置が壊れる・例外が 0 であること。「区間が作れない」はアプリの手順データに fix がないもの（2026-12-22 時点で 29 件：RJTY・RODN の SID、REVERSAL など、RJTF の「IAC」）。
- `node fms_procdel.js`：手順（STAR・進入）の waypoint を DEL で消せる、MAPt・滑走路は INVALID DELETE、選び直すと戻る。
- `node alt_survey.js http://localhost:8765/`：全進入で FMS の進入の fix に高度が入っているかを調べる（IAF・IF・FAF の空きを一覧。alt_survey.json）。2026-12-25 時点で IAF・IF・FAF の空きは 27 方式・29 か所で、すべてチャートに数字がない fix。増えたら配信しない。
- `node fms_gpsd.js`：GPS 1 STATUS の MODE と PROGRESS 1/3 の GPS-D の表示がそろっている（SBAS ON／OFF）。
- `node fms_tcomp.js`：TEMP COMP の計算が実機の写真と合う（新潟 RNP Z RWY10、OAT -11°C：4000→4400、1700→1870、RW10→0090、MDA 580→640）。
- `node fms_origin.js`：ORIGIN の行は空港だけ（RJSF）。アプリが風から自動で選んだ滑走路は入らず、滑走路を選ぶと「RW01 RJSF」になる。
- `node fms_cockpit.js`：飛行モードのコックピット表示と AFCS パネル・DC・RIC（PRV で ILS、NAV・LNAV のソース切り替えと色、ALT SEL・DH・BARO・HDG つまみ、WX/TERR）、下のバーの PFD・FMS（押すとその画面、もう一度で地図。FMS もバーの上に開く）（ALT 保持・VS＋ALTA 捕捉・HDG 旋回・NAV 復帰・VNAV 上昇・APP で VGP 捕捉→FAF 1700→降下・SAR モードは未対応）。シミュレーターの高度（上昇→ステップダウン→FAF 手前 ALT・VGP ARM→VGP で降下）、TEMP COMP で FAF 1870、「飛行モードで見る」でシミュレーターが止まらない、PFD と地図の切り替え、GPS だけのときは ATT の旗。
- `node fms_simctl.js`：エミュレーター操作の倍速（×1〜×256）、「◀ 前の地点」「次の地点 ▶」、地図の MAP（入／切）。
- `node fm_relief.js`：飛行モードの背景に「色別標高」（地理院タイル relief、ズーム 15 より上は 15 を拡大）を選べること。
- `node fms_lpv.js`：LP/LPV の PFD 表示（ARMED→ACTIVE→使えない、FMA の NGS/NLOC、針の L、LPV の枠）。
- `node input_fit.js`：入力欄の例（placeholder）と ICAO 4 文字がスマホ幅（360・390・412px）で欄に収まるか。
