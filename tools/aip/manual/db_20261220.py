# 滑走路の位置の手直し 2026-12-20
#  ・厚木（RJTA）：AIP AD2.12 の THR 座標の読み取り誤り（RWY01 に 19 の緯度が入っていた）→ AIP の値に
#      01 352637.12N 1392701.09E / 19 352756.25N 1392659.64E
#  ・座間（RJTR）：AD3.12 の FATO（RWY 02/20、457m、GEO 008°）の THR 座標を登録（滑走路データが空だった）
#      02 353042.60N 1392336.00E / 20 353057.00N 1392338.40E
#  ・立川（RJTC）・静浜（RJNY）・浜松（RJNH）・明野（RJOE）：AIP は THR 座標 Nil・真方位 To be issued later。
#      地理院の写真（アプリの背景）で末端標識から測った値（rw_photo_20261220.json）。推定の印（x:1）は残す。
#      立川は RWY19 が移設末端（標識の位置）。明野 04/22 は舗装が写っておらず、両端の「04」「22」の文字の位置から求めた。
import json, os
P = os.environ['HTML']
here = os.path.dirname(os.path.abspath(__file__))
h = open(P, encoding='utf-8').read()
k = 'const DB='
i = h.index(k) + len(k)
DB, e = json.JSONDecoder().raw_decode(h[i:])
def dms(s):
    d = s[:-1]; deg = 2 if s[-1] in 'NS' else 3
    v = int(d[:deg]) + int(d[deg:deg+2]) / 60 + float(d[deg+2:]) / 3600
    return round(v, 5)
for r in DB['RJTA']['rw']:
    if r['id'] == '01': r['t'] = [dms('352637.12N'), dms('1392701.09E')]
    if r['id'] == '19': r['t'] = [dms('352756.25N'), dms('1392659.64E')]
ZR = [
    {'id': '02', 'b': 8.0, 'l': 457, 'x': 0, 't': [dms('353042.60N'), dms('1392336.00E')]},
    {'id': '20', 'b': 188.0, 'l': 457, 'x': 0, 't': [dms('353057.00N'), dms('1392338.40E')]}]
k2 = 'const AIPX='
i2 = h.index(k2) + len(k2)
AX, e2 = json.JSONDecoder().raw_decode(h[i2:])
AX['db']['RJTR']['rw'] = ZR
R = json.load(open(os.path.join(here, 'rw_photo_20261220.json')))
for ap, V in R.items():
    for r in DB[ap]['rw']:
        if r['id'] in V:
            r['t'], r['b'] = V[r['id']]
h = h[:i2] + json.dumps(AX, ensure_ascii=False, separators=(',', ':')) + h[i2 + e2:]
i = h.index(k) + len(k); _, e = json.JSONDecoder().raw_decode(h[i:])
h = h[:i] + json.dumps(DB, ensure_ascii=False, separators=(',', ':')) + h[i + e:]
open(P, 'w', encoding='utf-8').write(h)
print('RJTR', AX['db']['RJTR']['rw'])
for ap in ['RJTA'] + list(R): print(ap, DB[ap]['rw'])
