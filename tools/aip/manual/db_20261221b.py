# 2026-12-21（その2）新田原 RJFN 10/28 の置き直し
#  これまでの2回は真方位（092.6°/093.0°）が誤りで、帯を斜めに横切っていた。
#  横向きの鮮明な写真で、明るいコンクリートの帯の中心線を10か所測定 → 真方位 101.08°。
#  AIP AD2.19 で検証：ILS-LOC（320512N 1312604E、中心線の延長上・RWY10 THR の手前 330m）は中心線から 13m、
#  ILS-GP（320451N 1312744E、RCL の南 120m・RWY28 THR から 317.5m 内側）は南 120.5m（いずれも秒単位の丸めの範囲）。
#  末端は LOC・GP の距離から求めた中点を中心に AIP の 2700m で置く。推定（x:1）のまま。
import json, os
P = os.environ['HTML']
h = open(P, encoding='utf-8').read()
k = 'const DB='
i = h.index(k) + len(k)
DB, e = json.JSONDecoder().raw_decode(h[i:])
for r in DB['RJFN']['rw']:
    if r['id'] == '10': r['t'], r['b'] = [32.086, 131.43775], 101.08
    if r['id'] == '28': r['t'], r['b'] = [32.08133, 131.46588], 281.08
h = h[:i] + json.dumps(DB, ensure_ascii=False, separators=(',', ':')) + h[i + e:]
open(P, 'w', encoding='utf-8').write(h); print(DB['RJFN']['rw'])
