# 松本（RJAF）HAPPO TWO DEPARTURE の経路 2026-12-22
#  AIP の文：RWY18「Climb RWY HDG to 2700FT, turn left HDG322° to intercept and proceed via MBE R007 to HAPPO」
#            RWY36「Climb via MBE R007 to HAPPO」
#  読み取りで RWY18 の fix が HAPPO→MBE（MBE R007 の MBE を fix と誤読）になり、HAPPO から松本へ戻る線になっていた。
#  RWY18：滑走路方位で 2700FT まで上昇→左旋回して HAPPO へ（R007 への会合を左旋回のあとの HAPPO 直行で近似）
#  RWY36：HAPPO へ直行（MBE R007 上）を追加
import json, os
P = os.environ['HTML']
h = open(P, encoding='utf-8').read()
def load(name):
    i = h.index('const ' + name + '=') + len('const ' + name + '=')
    return json.JSONDecoder().raw_decode(h[i:])[0]
def put(name, obj):
    global h
    i = h.index('const ' + name + '=') + len('const ' + name + '=')
    o, e = json.JSONDecoder().raw_decode(h[i:])
    h = h[:i] + json.dumps(obj, ensure_ascii=False, separators=(',', ':')) + h[i + e:]
DB = load('DB')
sid = next(q for q in DB['RJAF']['sid'] if q[0] == 'HAPPO')
ents = sid[2]
e18 = next(e for e in ents if e[0] == ['18'])
e18[1] = ['HAPPO']; e18[8] = ['L']
if not any(e[0] == ['36'] for e in ents):
    ents.append([['36'], ['HAPPO'], None, None, None, 0, None, 'HAPPO TWO DEPARTURE', [None]])
put('DB', DB)
open(P, 'w', encoding='utf-8').write(h); print('ok', ents)

# 2 回目：チャートの形（RWY18 は南へ上昇→左旋回→北西へ進み MBE R007 に会合）に合わせる
#  会合点として MBE R007 2NM 付近（チャートの線が R007 に入る点 36.1951N 137.919E）を fix に加える
h = open(P, encoding='utf-8').read()
NAV = load('NAV')
NAV['F'].pop('MBE007003', None)
NAV['F']['MBE007002'] = [36.1951, 137.919, 0]
# 左旋回を終えて北西（HDG322°）に向く点（チャートの線から）
NAV['F']['MBE103003'] = [36.152, 137.9742, 0]
NAV['F']['MBE118003'] = [36.1369, 137.9828, 0]  # 左旋回のいちばん東
put('NAV', NAV)
DB = load('DB')
sid = next(q for q in DB['RJAF']['sid'] if q[0] == 'HAPPO')
for e in sid[2]:
    if e[0] == ['18']: e[1] = ['MBE118003', 'MBE103003', 'MBE007002', 'HAPPO']; e[8] = ['L', 'L', 'L', None]
    if e[0] == ['36']: e[1] = ['MBE007002', 'HAPPO']; e[8] = [None, None]
put('DB', DB)
open(P, 'w', encoding='utf-8').write(h); print('ok2', sid[2])
