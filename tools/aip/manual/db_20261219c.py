# 松島（RJST）2026-12-19
# AIP AD2.12 は THR 座標「Nil」、TRUE BRG「To be issued later」。ARP は 07/25 の中心線から北へ約160m、15/33 からは約650m 離れている。
# 地理院の写真（アプリの背景）で、末端標識・滑走路の帯の中心から測った値（縮尺は描画した滑走路の長さで校正）。推定の印（x:1）は残す。
import json, os
P = os.environ['HTML']
h = open(P, encoding='utf-8').read()
k = 'const DB='
i = h.index(k) + len(k)
DB, e = json.JSONDecoder().raw_decode(h[i:])
V = {'07': ([38.39527, 141.19821], 58.4), '25': ([38.408, 141.2246], 238.4),
     '15': ([38.41362, 141.20972], 139.3), '33': ([38.40339, 141.22094], 319.3)}
for r in DB['RJST']['rw']:
    if r['id'] in V:
        r['t'], r['b'] = V[r['id']]
h = h[:i] + json.dumps(DB, ensure_ascii=False, separators=(',', ':')) + h[i + e:]
open(P, 'w', encoding='utf-8').write(h); print('ok', DB['RJST']['rw'])
