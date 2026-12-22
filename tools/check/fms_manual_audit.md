# FMS エミュレーター：マニュアル（Honeywell FMS for AW139, REV 0 Nov 2012）との照合

状態：◎＝マニュアルどおり　○＝あるが一部簡略　△＝画面だけ・動きなし　×＝ない
（2026-12-22 第3弾まで反映。直したら更新する）

## 3 章 操作の基本
| 機能 | 状態 | メモ |
|---|---|---|
| MCDU の画面・LSK・キー・スクラッチパッド・色分け | ◎ | |
| BRT/DIM（明るさ） | × | 画面の明るさ（実機のつまみ。エミュレーターでは端末側で調整） |
| CLR 長押し・DEL | ◎ | |

## 4 章 運用例（出発前〜着陸）
| 機能 | 状態 | メモ |
|---|---|---|
| NAV IDENT → POS INIT → FPL → PERF INIT → DEPARTURE → ARRIVAL の流れ | ○ | |
| ALTERNATE FPL（代替飛行計画）・ALTERNATE プロンプト | ◎ | ALTERNATE（6L）で代替へ向かう区間を足す。代替までの経路を VIA.TO で入れ、代替飛行場を VIA.TO に入れて閉じる |
| MISSED APRCH ページ・MISSED APPR プロンプト | ◎ | |
| 着陸後の CLEAR FPL | ◎ | 2026-12-22 追加 |

## 5 章 PERFORMANCE
| 機能 | 状態 | メモ |
|---|---|---|
| PERF INDEX・PERF INIT 1〜3・PERF MODE | ○ | |
| APPROACH SPEED・GO-AROUND SPEEDS | ○ | APP/GA SPD |
| PERF DATA 1〜4・PERF PLAN・WIND/TEMP | ○ | 風の混合（ブレンド）は簡略 |
| TAKEOFF・LANDING・FUEL MGT | ○ | |

## 6 章 NAVIGATION
| 機能 | 状態 | メモ |
|---|---|---|
| NAV INDEX 1/2・2/2 | ◎ | |
| FLIGHT PLAN LIST・FLT PLAN SELECT・SHOW FPL | ○ | |
| PILOT WPT LIST・PILOT WAYPOINT・DATA BASE WPT | ○ | |
| DEPARTURE・ARRIVAL（滑走路・SID・STAR・進入・トランジション・REVIEW） | ◎ | |
| POS SENSORS・GPS STATUS・VOR/DME・FMS UPDATE・NOTAM | ○ | センサーはエミュレーター |
| NAV 無線の選局（自動・識別符号・周波数・近い 10 局） | ○ | 周波数は AIP の飛行場の無線施設のみ |
| CONVERSION 1〜4 | ○ | |
| PATTERNS：HOLD・PROCEDURE TURN・FLYOVER・ORBIT・RADIAL・SUSPEND | ○ | |
| SEARCH：SQUARE・SECTOR・LADDER・PARALLEL | ○ | LADDER の幅に旋回分を足していない |
| SPECIAL MISSIONS（ORBIT・RADIAL の可否） | ◎ | FLIGHT CONFIG 4R。初期値は ON（マニュアルは OFF、救難仕様として ON：推定） |
| MOT（Mark on Target） | ○ | FHAF・HOV・MOTxx・DISCONTINUITY・SUSxx、MOT MODE、CANCEL→SUSPEND→RESUME、TU、飛行番号と文字、PILOT WPT に保存、RNP 表示を消す。電波高度・AHRS の条件は模擬なし。旋回経路は簡略 |
| NAV IDENT・MAINTENANCE・OPERATING MODE | ○ | |
| FAILED SENSORS・TRUE/MAG 切替・HIGH LATITUDE | ○ | TRUE/MAG（MAINTENANCE 3/3 の 2R、表示に T）。極地の出入りメッセージとオフセット解除。FAILED SENSORS は常に NONE |
| FMS SETUP・FLIGHT CONFIG・ENGINEER DATA・RETURN TO SERVICE | ○ | BANK FACTOR（旋回に反映）・FPL AUTO PAGE・ORG/DEST DISPLAY・FUNCTION KEY PAGING・TEMP COMP CONFIG。ENGINEER DATA は NT DATA・FPL WPTS・VN DATA・CLEAR CDB・DB VERIFY が動く。DEBUG・DB HELP・RM・QUERY は NOT AVAILABLE |
| POSITION INIT | ◎ | |
| CROSSING POINTS（PPOS DIR・PT ABEAM・CROSS RADIAL・LAT/LON） | ◎ | |
| DATA LOAD（クロスロード）・CONFIRM YES/NO | ○ | CUSTOM DB・AIRCRAFT DB の TO/FROM FMS 2 と確認。SINGLE のときは FMS 2 NOT AVAILABLE |
| FLIGHT SUMMARY・FLIGHT SUMMARY OUTPUT | ◎ | MCDU ON で着陸 15 秒後に自動表示、STORAGE ON で SAVE（テキストを保存）、PRINTER ON で PRINT |

## 7 章 SBAS（LPV）
| APPROACH MINIMA TYPE・LPV/LNAV/VNAV の選択・LPV の警報 | ○ | 2026-12-22：ARRIVAL 2R の RNAV MIN、選択ページ、RNP AR の RNP 値選択、PREDICT LPV UNAVAIL。LPV のチャンネル番号と Reference path ID（AIP の FAS データ、51 進入すべて）を表示 |

## 8 章 RNP
| RNP SETTINGS・RNP 表示・EPU・RNP のメッセージ | ○ | |
| PREDICTIVE RAIM・DESTINATION RAIM・PILOT SELECT RAIM | ○ | 2026-12-22：ページ構成・PRN 除外・COMPUTING RAIM・着陸で PRN 消去はマニュアルどおり。予測の結果は模擬 |

## 9 章 FLIGHT PLAN
| 機能 | 状態 | メモ |
|---|---|---|
| 計画の作成・保存・呼び出し・航空路の入力 | ◎ | |
| 手順の中への waypoint の挿入 | ◎ | 2026-12-22 |
| 一時 waypoint：*LL・*PBD・*RR・*PD | ◎ | *PD の手前・先の区別は推定 |
| LNAV・VNAV（VPATH・VFLCH・VGP）・TEMP COMP・MDA TEMP COMP | ○ | 2026-12-22：MDA TEMP COMP（TEMP COMP の最終ページ、0〜9999 以外は INVALID ENTRY） |
| CHANGE ACT LEG・CONFIRM | ○ | 飛行中に TO を消すと確認画面、実行で次の waypoint へ直行（画面の文面は推定） |
| SPEED COMMAND（速度の自動・制限・手動・保護） | ○ | 自動（出発・上昇・巡航・降下・進入・復行）、地点の速度制限、手動速度（エミュレーター欄）、LATCHED（1R に *DELETE* で解除）。VMO などの保護は模擬なし |

## 10 章 PROGRESS
| PROGRESS 1〜3・VNAV DATA・AIR DATA | ○ | |
| LATERAL OFFSET | ◎ | 2026-12-22：入れられない場面・自動で消える条件・地図の点線まで |

## 11 章 DIRECT/INTERCEPT
| DIRECT-TO・PATTERN | ◎ | |
| INTERCEPT（ラジアル／コース） | ◎ | |
| INTERCEPT（HDG SEL） | ○ | 今の航跡で交点を作る簡略 |
| INTERCEPT（DME アーク） | ◎ | 進入のアークを区間として飛ぶ。アーク終点に *INTERCEPT* → ラジアルか HDG SEL → *INTxx。交わらないと NO CRS TO ARC INTERCEPT |

## 12〜14 章
| MCDU の入力形式 | ○ | |
| メッセージ一覧 | ○ | 一部のみ |
| PARALLAX ADJUST | ◎ | MCDU MENU → MCDU MAINTENANCE → PARALLAX。UP/DOWN/LEFT/RIGHT、RETURN で保存 |

## 2026-12-22 全ページの文字の大きさ・配置の点検（Primus EPIC の図・約250枚と照合）
- 直した：見出し（常に n/n）、FPL（ETA・予測速度高度は小）、NAV IDENT、PROGRESS 1/3・3/3、APPROACH SPEED／GO-AROUND SPEEDS（2ページに分割）、AIR DATA 1、VOR/DME、ARRIVAL、APPROACH MINIMA TYPE、PERF INIT 3/3（CONFIRM INIT 枠付き）、FLT PLAN SELECT、NOTAM NAVAIDS、GPS 1 STATUS 1/2、FLIGHT SUMMARY、DATA LOAD（転送の確認ページを含む）、FMS SETUP、FLIGHT CONFIG 1/2・2/2、FLIGHT SUMMARY OUTPUT、TEMP COMP CONFIG（新設）、TEMP COMP、MAINT 3/3、ENGINEER DATA、RETURN TO SERVICE、PARALLAX ADJUST。
- 機能を足した：BRT/DIM の明るさバー、メッセージの積み上げ（CLR で次へ）。
- 確認：fms_keys 5状態すべて pageErr 0・ex 0、fms_buttons・fms_offset・fas_check（51件 NG 0）・f7（390px で全キーが画面内）OK。
