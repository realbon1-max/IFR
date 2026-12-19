# 霞目（RJSU）2026-12-19
# AIP AD2.12 は THR 座標「Nil」、TRUE BRG「To be issued later」。ARP は滑走路の中心線から北東へ約30mずれている。
# 地理院の写真（アプリの背景）で、両端の末端標識と中心線の破線から測った値を入れる。
# 長さは測定 709m／AIP 708m。推定の印（x:1）は残す。
import json, os
P = os.environ['HTML']
h = open(P, encoding='utf-8').read()
k = 'const DB='
i = h.index(k) + len(k)
DB, e = json.JSONDecoder().raw_decode(h[i:])
rw = DB['RJSU']['rw']
for r in rw:
    if r['id'] == '14':
        r['t'] = [38.23761, 140.91993]; r['b'] = 134.6
    if r['id'] == '32':
        r['t'] = [38.23313, 140.92571]; r['b'] = 314.6
h = h[:i] + json.dumps(DB, ensure_ascii=False, separators=(',', ':')) + h[i + e:]
open(P, 'w', encoding='utf-8').write(h); print('ok', rw)
