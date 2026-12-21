# 2026-12-21
#  ・新田原 RJFN 10/28：前回は滑走路の北の平行誘導路に置いていた。南側の帯（両端の白い標示）に置き直す。
#      ILS-GP（AIP AD2.19：RCL の南 120m）との位置関係もこちらの方が近い（約71m。誘導路側だと約197m）。推定（x:1）のまま。
#  ・奈多ヘリポート RJFH：標点は秒単位（334039N/1302327E）で TLOF から約23m ずれる → 表示位置を TLOF の中心（AD3.12：334039.13N 1302327.91E）に。
#  ・相馬原 RJTS：AD3.12 の FATO（RWY 06/24、500m）は座標 Nil → 地理院の写真から測った値を登録（推定 x:1）。
import json, os
P = os.environ['HTML']
h = open(P, encoding='utf-8').read()
def load(name):
    i = h.index('const ' + name + '=') + len('const ' + name + '=')
    return json.JSONDecoder().raw_decode(h[i:])[0]
def put(name, obj):
    global h
    i = h.index('const ' + name + '=') + len('const ' + name + '=')
    _, e = json.JSONDecoder().raw_decode(h[i:])
    h = h[:i] + json.dumps(obj, ensure_ascii=False, separators=(',', ':')) + h[i + e:]
DB = load('DB'); AX = load('AIPX')
for r in DB['RJFN']['rw']:
    if r['id'] == '10': r['t'], r['b'] = [32.08256, 131.43768], 93.0
    if r['id'] == '28': r['t'], r['b'] = [32.08129, 131.4663], 273.0
AX['db']['RJFH']['p'] = [33.67754, 130.39109]
AX['db']['RJTS']['rw'] = [
    {'id': '06', 'b': 49.41, 'l': 500, 'x': 1, 't': [36.43325, 138.95085]},
    {'id': '24', 'b': 229.41, 'l': 500, 'x': 1, 't': [36.43617, 138.95509]}]
put('DB', DB); put('AIPX', AX)
open(P, 'w', encoding='utf-8').write(h); print('ok')
