# FMS エミュレーターで、実機の動きを推定して作った所（実機での確認が必要）

| 機能 | 推定した動き | 根拠 | 日付 |
|---|---|---|---|
| 地点//距離（P//D、*PDxx） | 地点の行に入れると「地点の手前」、地点より後ろの行に入れると「地点の先」に、計画の線（waypoint を直線で結んだ線）に沿って置く。間に別の waypoint があると CHECK *PD PLACEMENT | AW139 FMS（NZ 7.1）7-20「either at or after the place」。手前・先の区別の書き方はマニュアルに記載なし | 2026-12-22 |
| INTERCEPT の HDG SEL | 押した時点の今の航跡を「出ていく方位」とみなして交点を作る（実機は方位で飛びながら会合を見張る） | マニュアル 11-10 の動きを簡略化 | 2026-12-22 |
| LADDER サーチの幅 | 旋回の分の距離を幅に足していない | マニュアル 6-157 は足すと記載 | 2026-12-22 |

## LATERAL OFFSET（2026-12-22 追加・推定あり）
- マニュアル p.462–463：出発地から 10 NM 以内・目的地まで 25 NM 以内・手順（SID/STAR/APP）・パターン中は入力できない。→ 入らないときの表示は「INVALID ENTRY」と推定。
- オフセット経路は各 waypoint で前後の区間の二等分線上にずらす（推定）。
- 「OFFSET CANCEL NEXT WPT」は、オフセットが終わる waypoint の 2 分前に出す（推定）。そこを通過したらオフセットを消す。

## ALTERNATE（2026-12-22 追加・推定あり）
- 進入があるとき：MISSED APPR を有効にした後、FPL の最終ページの 6L に ALTERNATE を出す。進入がないとき：目的地まで 25 NM 以内で出す（推定）。
- 押すと代替飛行場への直行区間を足す。代替までの航空路は未対応。
- 着陸してシミュレーターが止まったら、6R に CLEAR FPL を出す。

## APPROACH MINIMA TYPE（2026-12-22 追加・推定あり）
- 選択肢は進入のミニマ表から作る：LPV/LP の行があれば LPV、LNAV/VNAV か LNAV の行があれば LNAV/VNAV（マニュアル p.379：LNAV の MDA もこの種類で飛ぶ）、RNP AR は「RNP 0.xx」の行ごと。
- 初期値：LPV があれば LPV（p.377）。なければ最も低いミニマの RNP 値（p.389）。DA の比較は H 区分（なければ A 区分）の数値で行う（推定）。
- LPV を選んだときの RNP 値は 0.30 と表示（推定。LPV は角度の偏位で飛ぶので実機の表示は不明）。
- LPV のチャンネル番号（p.378）：AIP の進入チャートの「MSAS CH」と FAS DATA BLOCK の Reference path ID を、ARRIVAL の 5R（LPV CH/REF）と APPROACH MINIMA TYPE に表示（2026-12-22。表示位置は推定）。LP だけの進入（RJDA）は LP と表示。
- 選んだ RNP 値は、進入中の RNP（PROGRESS の RNP=）に使う。
- PREDICT LPV UNAVAIL：LPV 選択中、FAF より手前の進入区間で、5 分先の目的地 RAIM 予測が UNAVAIL なら 1 回だけ出す（p.380 の条件を模擬）。

## 予測 RAIM（2026-12-22 追加・模擬）
- ページ構成・項目の位置・PRN の入力（1〜32、*DELETE* で消去）・着陸で PRN を消す・COMPUTING RAIM・ETA は 10 分以上変わったときだけ更新：マニュアル p.243–248 どおり。
- 予測の結果：衛星の軌道暦を持たないため模擬。除外した衛星が 1 機以下なら AVAIL、2 機以上なら 5 分ごとに一定の割合で UNAVAIL（2 機 20%・3 機 40%・4 機 60%）。実際の衛星配置とは関係ない。
- PREDICTIVE RAIM・GPS STATUS 2/2 の配置と結果の文字（YES／NO）は、実機の画面写真（訓練資料）に合わせた（2026-12-22）。DESTINATION RAIM・PILOT SELECT RAIM の ±5・10・15 分の並べ方は推定。
- COMPUTING RAIM の表示時間は約 2.5 秒（推定）。

## MDA TEMP COMP（2026-12-22 追加）
- TEMP COMP の最後のページ。1L に公示 MDA（ft）、1R に補正後 MDA。0〜9999 以外は INVALID ENTRY（p.439）。
- 補正の式はアプリの TEMP COMP と同じ ICAO の簡易式（飛行場標高からの高さ ×（ISA−気温）／（273＋気温））。実機の計算式は不明（推定）。

## 第3弾（2026-12-22）の推定
- CHANGE ACT LEG：飛行中に TO の waypoint を消すと確認画面（文面は推定）。実行すると次の waypoint へ今の位置から直行。
- DME アーク：進入データの arc（中心・半径・ラジアル）から、アプリの地図と同じ選び方で始点を決め、「D＋ラジアル3桁＋距離の文字（12NM→L）」の名前を付ける（Honeywell の命名に合わせた推定）。始点の選び方はアプリの進入経路の線と同じ（アプリ側の推定を引き継ぐ）。
- アークの INTERCEPT：FROM はアーク始点の 1 つ前の waypoint。HDG SEL は今の位置と航跡から。*INTxx はアーク始点と入れ替わる（マニュアル 11-26）。
- MOT：最終進入の向きは PERF INIT の風に向かう方向。風が入っていないときは今の機首の逆方向（推定）。FHAF の手前に 0.8NM の見えない旋回点を置いて、FHAF で最終進入の向きにそろえる（マニュアルの「最適な旋回経路」の簡略）。HOV・MOTxx の高度は「地面＋50ft」を地面＝0 として 50 と表示（地形データなし）。速度は FHAF 手前で 60kt（MOT SPD は 60＋風速）、FHAF から HOV までは距離に比例して減速して停止（推定）。電波高度・IAS・AHRS の条件は模擬で省略（対地速度 60kt 以上と飛行中であることだけ確認）。
- SPECIAL MISSIONS の初期値：マニュアルは OFF だが、救難仕様機を想定して ON。
- BANK FACTOR：旋回率＝1091×tan(バンク)／対地速度。航路は BANK FACTOR（初期値 15°）、手順は 20°。マニュアルの「変針角の半分」の規則は入れていない。
- 速度コマンド：出発区域は出発地から 4NM 以内で上昇中（高度条件は省略）。進入速度は目的地まで 15NM 以内か、最初の進入 fix まで 5NM 以内（マニュアルの初期値）。LATCHED は最後の降下の高度制限を通過したとき、速度コマンドが今の速度より 5kt 以上大きければ（条件 1 のみ）。
- RETURN TO SERVICE の番号・構成データは表示用のダミー。
- FLIGHT SUMMARY の SAVE はテキストファイルの保存（実機の LAN／PCMCIA の代わり）。

## 地図の無線施設・飛行場の記号（2026-12-22、Primus EPIC パイロットガイド 6-97・6-98）
- 記号の形はガイドの図をもとに描いた近似（DME・VOR・VOR/DME・NDB は緑、飛行場は四方に目盛りの付いたシアンの円、ヘリポートはシアンの丸に H）。
- 種類はアプリの AIP の無線施設データから決める。TACAN は DME の記号、VORTAC は VOR/DME の記号（ガイドに TACAN・VORTAC の記号がないため）。種類のデータがない局は VOR/DME の記号（推定）。NDB はアプリのデータにないので出ない。
- ヘリポートは飛行場名に HELIPORT が入っているもの。
- 近い 10 局・10 か所は自機の位置から（計画中で自機の位置がないときは地図の中心から）。地図の列の MAP ボタンで NAVAIDS・AIRPORTS・IDENTS を入／切できる（実機の Map メニューにならった。IDENTS を切ると waypoint の名前も消える：ガイド 6-96 の「識別符号の表示は Map メニューで入／切」による）。
- ARC 表示でも、FROM の waypoint は黄色で 1 回だけ描く（以前は白と黄色で 2 重に描いていた）。

## オフセット・MOT を入れられる区間（2026-12-22 修正）
- マニュアル 10-7「SID・STAR・進入を飛んでいる間は不可」を、区間（FROM→TO）で判断する。TO が STAR・進入の最初の fix でも、そこへ向かう区間（航路や直行）は手順の外として入れられる（以前は TO の種類だけで判断して拒否していた）。
- その場合、オフセットは手順の最初の fix の手前で「OFFSET CANCEL NEXT WPT」を出し、その fix を過ぎると消える（マニュアル：手順に入るときに自動で解除）。

## BRT／DIM と同心ノブ（2026-12-22、Primus EPIC パイロットガイド 10-14〜10-16）
- BRT／DIM：画面の明るさを 0.3〜1.3 倍で 0.1 ずつ変える（段数・幅は推定）。設定は保存。
- 同心ノブ：RADIO ページで LSK を押すとカーソルの枠がその欄に移り（スクラッチパッドに値があればそれも入る）、ノブで枠の値を変える。外側（大）＝上の桁、内側（小）＝下の桁（ガイドどおり）。
- 刻み（推定）：COM は外側 1MHz・内側 25kHz（118.000〜136.975）、NAV は外側 1MHz・内側 50kHz（108.00〜117.95、周波数から局の識別符号も入れる）、ADF は外側 10kHz・内側 0.5kHz、XPDR は外側で上 2 桁・内側で下 2 桁（8 進）。
- 操作：ノブの周りをなぞって回す（24° で 1 段）、左半分／右半分をタップで 1 段ずつ、マウスホイール、キーボードの矢印キー（上下＝外側、左右＝内側）。
- RADIO 以外のページでは、ノブは回るが何も変えない。

## 文字の大きさ・レイアウトを図に合わせた（2026-12-22）
- 文字の大小は1文字ずつ持つ（put の '~' で小文字を切り替え、行ごとの既定は従来どおり）。単位（KT・NM・z・A/B 等）は小、値は大。図から読めない所は「単位は小・値は大」で推定。
- ARRIVAL：選んだあとはプロンプト（<SURFACE 等）を見出し行に上げ、選んだものを大きい行に（4-42・4-47）。LPV のチャンネルは 3R（7-1）。
- APPROACH MINIMA TYPE：選択肢を 1・3・5 行目に、LPV チャンネルはその下の小さい行（7-2）。
- TEMP COMP：見出し「±nn°C TEMP COMP」、「DB <-ALT-> BARO」で補正後の高度を枠付き（9-20・9-22）。TEMP COMP CONFIG（OFF／COLD／HOT & COLD）を新設（9-18）。HOT & COLD のときは高温側でも補正（推定）。
- FLIGHT CONFIG・FLIGHT SUMMARY OUTPUT・FMS SETUP・MAINT 3/3・RETURN TO SERVICE・ENGINEER DATA・PARALLAX ADJUST・DATA LOAD・NOTAM NAVAIDS を図の並びに変更（6-135〜6-155・14-1）。RTS の ID・ACDB は仮の値。
- NOTAM NAVAIDS の入力は表示と保存のみ。航法局の自動選択から外す処理は未実装（推定で作らない）。
- GPS 1 STATUS 1/2：速度の N/E 成分と FMS 位置との N/E 差は、針路と対地速度からの計算（実機の GPS 速度ベクトルではない）。
- BRT/DIM を押すと、スクラッチパッドに明るさのバーを約2.5秒表示（3-7）。
- メッセージの積み上げ：CLR で今のメッセージを消して次のメッセージを出す。CLR 長押しで全部消す（Primus EPIC 13 章の説明からの推定）。
- 長い見出し（21文字以上）は中央寄せで、ページ数が 1/1 のときは番号を出さない。

## RNP SETTINGS を FMS マニュアル（8-8〜8-10・10-9）どおりに（2026-12-23）
- 1L 手入力：0.30 未満は INVALID ENTRY。今の段階で必要な値より大きいと反転表示にして、CONFIRM ENTRY の 6L NO／6R YES で確かめる。*DELETE* で消す。
- 2L DEPART・1R ARRIVAL・2R APP RNAV/RAD・3L ENRT/REMOTE・3R MISSED APP は操縦士が変えられる（既定は小さい文字、入れた値は大きい文字、*DELETE* で既定に戻す）。「x/y」「/y」の形で2つ目だけも入る。
- 優先順：手入力 → データベースの手順の値（APPROACH MINIMA TYPE で選んだ RNP）→ 操縦士の段階値 → 既定値。
- 保存：段階値は電源を切っても残る。1L の手入力は残さない（マニュアルの「1L を除き不揮発メモリに残る」）。
- 手入力の自動取り消し：次の区間の RNP が手入力より小さいと、TO まで 2 分以内で PILOT RNP CANCEL NEXT WP。その区間に入ると取り消して PILOT RNP CANCELLED（マニュアルの2つのメッセージの説明から、出る時期を推定）。
- REMOTE（遠隔地の洋上など）の段階は、アプリでは使う区間がない（表示と入力のみ）。

## POSITION INIT をしていないとき（2026-12-25）
- POSITION INIT で位置を LOAD するまで、今の位置が要る操作は NO PRESENT POSITION（マニュアル 13-10 のメッセージ）：DIR（直行）、今の位置からの SUSPEND、ACT VECTORS、INTERCEPT の PPOS、模擬飛行の開始。PROGRESS 1/3 の距離・ETE・燃料と PPOS DIRECT の方位・距離は出さない。
- 実機で GPS が有効なときに、初期化しなくても FMS が GPS の位置を自動で取り込むかはマニュアルに書かれていない。アプリでは取り込まない（推定）。
- 初期化の状態は保存しない（アプリを開き直すと電源を入れ直したのと同じで、もう一度 LOAD する）。
- POSITION INIT の 2L（REF WPT）には、識別符号（fix・空港）、緯度経度、P/B/D を入れられる（マニュアル 6-195「操縦士はいつでも入力できる」）。緯度経度はマニュアル 12-1 の書き方（N3757.3E13906.7、N50W50 など、桁は左から度・分）。アプリ全体の緯度経度の入力も同じ書き方に合わせた（以前は度・分を全部の桁で入れないと受け付けなかった）。

## RADIO の周波数の入力（2026-12-25）
- COM・NAV は小数点なしでも入る：1187→118.700、11872→118.720、118725→118.725、1117→111.70。ユーザーの実機での経験による。マニュアル（Primus EPIC 10-52）には HF の「XXYYYZ（小数点なし）」の書き方だけが載っていて、VHF の書き方は載っていない。
- COM は 118.000〜136.99x の範囲外を INVALID ENTRY（以前は 110〜139 を受け付けていた）。

## 進入の fix の高度と、足りない IF・FAF（2026-12-25）
- FMS の進入の fix の並びは地図の線の元データ（PGEO）から作っていて、高度の書いていない fix や、IF・FAF が抜けている進入があった（例：新潟 RNP Z RWY10 は KODOH・FOIRU がなく、ベクター進入で IAF が3つ並んでいた）。
- 足りない IF・FAF は進入のデータの役割（IF・FAF）と、チャートから読んだ fix の座標（CVD）で、MAPt（FAF）の手前に入れる。名前の読み違い（CAT・ARP など）や、空港から 30NM より遠い同じ名前の fix は入れない。
- 高度のない fix には、チャートから読んだ fix の高度（CVD）→ 進入のデータの高度（alts）の順に補う。どちらにもない fix は空欄のまま（推定で作らない）。
- 釧路 ENLOL の高度が、廃止された KANPO の 7000 のままになっていたのを 4500 に直した（地図の線の元データ）。
- TEMP COMP は、LANDING ページ 2L に OAT がない（METAR もない）と補正値を出さず、BARO の欄は ----- にして「ENTER OAT ON LANDING」を出す（以前は DB と同じ値を出していて、補正したように見えた）。

## 進入の fix の高度をチャートから1枚ずつ読んだ（2026-12-25）
- IAF・IF・FAF の高度が空いていた 208 方式のチャートを1枚ずつ目で読み、205 方式・551 か所の fix 高度を DB の iac の falt に入れた（tools/aip/manual/db_20261225.py・falt_20261225.json）。
- 読み方：下線＝以上（≥）、上線＝以下（≤）、上下線の幅は下限の ≥、FAF の斜体（パス高度）はそのまま。プロファイル図で fix の縦線の「その fix に着く手前の側」にある数字を、その fix の高度とした（読み手の判断）。米軍式のチャート（RJOI・RODN・RJSM など）は区間の下の数字を区間の最低高度として、その区間の終わりの fix の下限にした。
- 待機（MHA）や MSA、灰色の障害物の箱（例：1700 (1693)）は fix の高度として使わない。チャートに数字のない fix は空欄のまま（27 方式・29 か所。チャートで確かめた）。
- FMS（appFill）では falt を最優先にする。地図の線の元データ（PGEO）の高度と違うときも falt を使う（PGEO に、障害物の箱の数字や LNAV の段階の数字を読んでいた fix があった：RJOF VETOS 1700→≥1900、RJTT RNP RWY16R RIPOD 2561→3800、RJSN MOKBA 1350→≥4000 など）。
- 「IAF/MAHF 3000」のように役割が2つある fix の高度が読めていなかった（IAF/ のあとを数字と見なさなかった）のを直した。
- 廃止・改名された fix の名前が CVD に残っていた RJOO RNP RWY32L/32R・ROMD RNP Y RWY02/20 を直した（座標は同じ）。全チャートの CHANGE 欄の「abolished」と PGEO の fix 名を突き合わせ、ほかにはないことを確かめた（HLDG・ALT restriction の廃止は fix の廃止ではない）。

## 手順の waypoint の削除（2026-12-25）
- SID・STAR・進入・復行の waypoint も DEL＋LSK で消せるようにした（以前は航空路の waypoint だけで、手順の waypoint は INVALID DELETE だった）。マニュアル 4 章「Flight plans are also cleared one waypoint at a time using the DEL key」。
- 消したあとは前後の waypoint を直接つなぐ（discontinuity は作らない。推定）。
- 滑走路の waypoint と MAPt は INVALID DELETE（進入の誘導の基準になるため。推定）。
- 飛行中に TO の waypoint を消すと、航空路と同じく CHANGE ACT LEG の確認を出してから次へ直行。
- 消した記録は手順（出発地・目的地・SID・STAR・進入）が変わると捨てる。手順を選び直すと元に戻る（挿入した fix と同じ扱い）。
- マニュアルの「重なった重複 waypoint の片方を消さない」の注意は、アプリでは確かめていない。

## 画面の文字のレイアウト・大きさ（AW139 実機の画面の写真に合わせた。2026-12-26）
- メニューのプロンプト（◀DEPARTURE・PERF INIT▶ など）は大きい文字。行の両端の < > は塗りつぶしの三角で表示（中の文字は < > のまま）。以前はマニュアルの図に合わせて小さい文字にしていた。
- 小さい文字の見出し行も、大きい文字の行と同じ 24 文字の升目に並べる。ページ番号（1/2 など）は小さい文字。字は少し太め。
- FMS SETUP：1R を「FLT CONFIG▶」に。FLIGHT CONFIG：BANK FACTOR の範囲を (1-15)（0 は INVALID ENTRY）。2/2 に SBAS の ON／OFF を追加（表示と切り替えだけで、LPV などの動きには効かせていない）。
- LANDING 1/2：OAT は「---°C/---°F」（入ると °F も出す）。◀TEMP COMP は OAT（入力か METAR）があるときだけ出す。◀DESCENT は写真にないので外した。
- DESTINATION／PILOT SELECT RAIM 1/2：PLACE と RAIM°TIME。予定時刻の前 15・10・5 分を左、後 5・10・15 分を右に「YES 0525Z」の形で出す。6R は PRED RAIM▶。PREDICTIVE RAIM の <-TIME-> などは小さい文字。

## ヘリコプター用計器飛行方式（試行運用、AIP SUP。2026-12-26）
- AIP SUP（2026-12-24 版のまとめ）の 11 空港のヘリコプター用の方式を足した：進入 19（ILS/LOC 11、LOC 1、VOR 7）と SID 6。名前は SUP どおり「COPTER …」。
- 実機の航法データベースに入っているかは確かめていないので、FMS の一覧（APPROACH・SIDs）と ARRIVAL の選んだ進入は灰色で出す（選んで飛ぶことはできる）。表示名は COPTER を H- に（例：H-ILSX、H-KOMACHI）。
- 進入の waypoint は IAF（VOR）→ 旋回開始の DME の点 →（ローカライザー／インバウンドに乗る）→ FAF → MAPt。SDF は入れていない。
- SUP で一時設定された位置通報点（FAF）は NAV に足した（17 点）。
- ミニマは CAT H だけ。アプリは計画の CAT にミニマがないとき CAT H を使う。
- 一覧の右の列で、名前を 10 文字に切ったあとの空白が残って三角にならないことがあったので、空白を落とすようにした（STAR・STAR TRANS も同じ）。

## GPS のモードと GPS-D（2026-12-26）
- GPS 1 STATUS 2/2 の MODE と PROGRESS 1/3 の GPS-D の表示を同じ判定にした：位置が取れていて SBAS（FLIGHT CONFIG 2/2）が ON なら MODE=DIFFERENTIAL・GPS-D、OFF なら MODE=NAVIGATION・GPS、位置が取れていなければ ACQUISITION。
- 以前は MODE だけ DIFFERENTIAL で、PROGRESS は常に GPS だった。SBAS OFF のときの MODE の名前（NAVIGATION）は推定。
