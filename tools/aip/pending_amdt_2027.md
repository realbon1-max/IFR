# 予告済みの AIP 改訂（AIRAC AMDT NR16〜17/2026、2026-12-24 発行）

アプリにはまだ入れていない。有効日になったら入れる。元資料：eAIP-AMDT-20261224.pdf（AIRAC AMDT NR16〜17/2026 と AMDT NR27/2026 の合本）。

## NR16/2026（有効 2027-01-21）
| 対象 | 内容 | アプリで直す所 |
|---|---|---|
| RJFA 芦屋 | 滑走路 12/30 が 1640m → 1836m×45m、着陸帯 2109×300、PAPI 2.5°（RWY12 は THR から 228.6m・MEHT 42.8ft）。THR 座標・真方位は「後日公示」 | DB の rw の l（1836）。THR 位置は写真で測った値のまま（座標の公示がない） |
| RJFA AD2.24-OTHER-1 | 磁気偏差、滑走路の寸法・表面 | チャート画像 |
| RJFF 福岡 | 16R/34L に簡易式進入灯（SALS）を設置。滑走路末端識別灯（RTHL ID）は廃止 | ADC・IAC の画像、ミニマ（下） |
| RJFF LOC RWY34L | CMV：A 1400・B 1500・C 1600・D 1800 | iac の m |
| RJFF RNP RWY34L | LNAV/VNAV・LNAV の CMV：A/B 1500・C 1800（今は 2000）・D 2000 | iac の m |
| RJFF LOC RWY16R | CMV：A 1200・B 1300・C 1400・D 1600 | iac の m |
| RJFF RNP RWY16R | LNAV/VNAV・LNAV の CMV：A 1400・B 1500・C 1600・D 1800（今は 1500/1500/2000/2000） | iac の m |
| RJSR・RJTT MVA | 誤記の訂正（RJSR 401116N、RJTT 1390102.43）、磁気偏差の記述 | MVA の画像。MVA 重ね表示の座標に同じ誤りがないか確かめる |
| RJNS MVA | 更新 | MVA の画像と重ね表示 |

## NR17/2026（有効 2027-02-18）
| 対象 | 内容 | アプリで直す所 |
|---|---|---|
| 関西ターミナル統合 | 広島の進入管制を関西に統合。APP「Kansai Approach」124.05/119.9、ASR「Kansai Radar」119.9/124.05/125.15、DEP「Kansai Departure」119.9（周波数は同じ、呼出名が変わる） | RJOA の fq の呼出名。IAC 1・2・4〜7・9 の画像（「Contact KANSAI APP」） |
| RJBB AD2-18〜20 | 関西 PCA などの改正 | 空域（asp.js）の確認 |
| Y202 | KAMMY–LALAH–BRITE–**EMRUR**–AMURO（EMRUR を追加）。MEA 11000・11000・8000・8000。BRITE–EMRUR 9.5NM、EMRUR–AMURO 33.7NM（263°） | NAV.R の Y202、区間の方位・距離 |
| EMRUR（新しい位置通報点） | 34°50′25.29″N 134°00′00.23″E、Y202 | NAV.F に追加 |
| ENR 1.6 | SSR コードの割り当て | アプリへの影響なし |
| ENR 5.3-18 | 訓練空域の改正 | asp.js の訓練空域を確かめる |
