# 滑走路の位置の手直し 2026-12-20（その2）
#  AIP AD2.12 の THR 座標の読み取り誤り・抜け：
#   神津島 RJAZ  11 341125.37N 1390745.48E / 29 341118.61N 1390815.65E（11 に 29 の緯度が入り、29 が空だった）
#   出雲 RJOC    07 352432.83N 1325249.80E / 25 352505.82N 1325358.07E（同上。TRUE BRG は To be issued later → 座標から 059.34°）
#   慶良間 ROKR  20 261018.54N 1271740.31E（空だった）
#   伊江島 RORE  22 264340.00N 1274729.50E（空だった）
#  AIP は THR 座標 Nil：地理院の写真（アプリの背景）で測った値（rw_photo_20261220b.json）。推定の印（x:1）をつける。
#   木更津・下総・防府・小月・芦屋・新田原・鹿屋 08L/26R・目達原・喜界・普天間・波照間
#   喜界・波照間・鹿屋 08L/26R は AIP の真方位を使い、位置だけ写真から。
import json, os
P = os.environ['HTML']
here = os.path.dirname(os.path.abspath(__file__))
h = open(P, encoding='utf-8').read()
def dms(s):
    d = s[:-1]; deg = 2 if s[-1] in 'NS' else 3
    return round(int(d[:deg]) + int(d[deg:deg+2]) / 60 + float(d[deg+2:]) / 3600, 5)
def load(name):
    i = h.index('const ' + name + '=') + len('const ' + name + '=')
    return json.JSONDecoder().raw_decode(h[i:])[0]
def put(name, obj):
    global h
    i = h.index('const ' + name + '=') + len('const ' + name + '=')
    _, e = json.JSONDecoder().raw_decode(h[i:])
    h = h[:i] + json.dumps(obj, ensure_ascii=False, separators=(',', ':')) + h[i + e:]
DB = load('DB'); AX = load('AIPX')
def A(ap): return DB.get(ap) or AX['db'][ap]
AIP = {'RJAZ': {'11': ('341125.37N', '1390745.48E'), '29': ('341118.61N', '1390815.65E')},
       'RJOC': {'07': ('352432.83N', '1325249.80E', 59.34), '25': ('352505.82N', '1325358.07E', 239.34)},
       'ROKR': {'20': ('261018.54N', '1271740.31E')},
       'RORE': {'22': ('264340.00N', '1274729.50E')}}
for ap, V in AIP.items():
    for r in A(ap)['rw']:
        if r['id'] in V:
            v = V[r['id']]; r['t'] = [dms(v[0]), dms(v[1])]; r['x'] = 0
            if len(v) > 2: r['b'] = v[2]
R = json.load(open(os.path.join(here, 'rw_photo_20261220b.json')))
for ap, V in R.items():
    for r in A(ap)['rw']:
        if r['id'] in V:
            r['t'], r['b'] = V[r['id']]; r['x'] = 1
put('DB', DB); put('AIPX', AX)
open(P, 'w', encoding='utf-8').write(h)
for ap in list(AIP) + list(R): print(ap, [(r['id'], r['b'], r.get('t'), r['x']) for r in A(ap)['rw']])
