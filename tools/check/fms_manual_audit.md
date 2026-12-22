# FMS エミュレーター：マニュアル（Honeywell FMS for AW139, REV 0 Nov 2012）との照合

状態：◎＝マニュアルどおり　○＝あるが一部簡略　△＝画面だけ・動きなし　×＝ない
（2026-12-22 時点。直したら更新する）

## 3 章 操作の基本
| 機能 | 状態 | メモ |
|---|---|---|
| MCDU の画面・LSK・キー・スクラッチパッド・色分け | ◎ | |
| BRT/DIM（明るさ） | × | 画面の明るさ調整 |
| CLR 長押し・DEL | ◎ | |

## 4 章 運用例（出発前〜着陸）
| 機能 | 状態 | メモ |
|---|---|---|
| NAV IDENT → POS INIT → FPL → PERF INIT → DEPARTURE → ARRIVAL の流れ | ○ | |
| ALTERNATE FPL（代替飛行計画）・ALTERNATE プロンプト | ○ | 2026-12-22：ALTERNATE（6L）で代替へ向かう区間を足すようにした。代替までの経路（VIA.TO）は未対応 |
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
| MOT（Mark on Target） | × | |
| NAV IDENT・MAINTENANCE・OPERATING MODE | ○ | |
| FAILED SENSORS・TRUE/MAG 切替・HIGH LATITUDE | × | |
| FMS SETUP・FLIGHT CONFIG・ENGINEER DATA・RETURN TO SERVICE | △/× | FMS SETUP のみ |
| POSITION INIT | ◎ | |
| CROSSING POINTS（PPOS DIR・PT ABEAM・CROSS RADIAL・LAT/LON） | ◎ | |
| DATA LOAD（クロスロード） | △ | |
| FLIGHT SUMMARY・FLIGHT SUMMARY OUTPUT | ○/× | OUTPUT なし |

## 7 章 SBAS（LPV）
| APPROACH MINIMA TYPE・LPV/LNAV/VNAV の選択・LPV の警報 | ○ | 2026-12-22：ARRIVAL 2R の RNAV MIN、選択ページ、RNP AR の RNP 値選択、PREDICT LPV UNAVAIL。LPV のチャンネル番号はデータがないため出さない |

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
| CHANGE ACT LEG・CONFIRM | × | |
| SPEED COMMAND（速度の自動・制限・手動・保護） | × | |

## 10 章 PROGRESS
| PROGRESS 1〜3・VNAV DATA・AIR DATA | ○ | |
| LATERAL OFFSET | ◎ | 2026-12-22：入れられない場面・自動で消える条件・地図の点線まで |

## 11 章 DIRECT/INTERCEPT
| DIRECT-TO・PATTERN | ◎ | |
| INTERCEPT（ラジアル／コース） | ◎ | |
| INTERCEPT（HDG SEL） | ○ | 今の航跡で交点を作る簡略 |
| INTERCEPT（DME アーク） | × | |

## 12〜14 章
| MCDU の入力形式 | ○ | |
| メッセージ一覧 | ○ | 一部のみ |
| PARALLAX ADJUST | × | |
