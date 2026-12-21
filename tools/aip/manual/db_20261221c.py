# 仙台（RJSS）RNP Z RWY09（LNAV/VNAV only）の高度 2026-12-21
#  チャート RJSS AD2.24-IAC-7（EFF 9 JUL 2026）の断面図：ALDOG 4000・TILES 2500・SUGOH 1700（いずれも下線＝以上）
#  ・TILES（IF）の高度が抜けていた（CVD）／alts の TILES 4000 を 2500 に
#  ・pgeo.js のラベルを「以上」（≥）付きにする
import json, os, re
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
N = 'RNP Z RWY09 (LNAV_VNAV only)'
DB = load('DB'); CVD = load('CVD')
x = next(q for q in DB['RJSS']['iac'] if q['n'] == N)
x['alts'] = dict(x.get('alts') or {}, TILES=2500)
for f in CVD['RJSS'][N][0]:
    if f[0] == 'TILES': f[5] = 2500
put('DB', DB); put('CVD', CVD)
open(P, 'w', encoding='utf-8').write(h)
G = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'pgeo.js')
g = open(G, encoding='utf-8').read()
k = g.index('"APP|' + N + '"'); e = g.index(']]}', k)
seg = g[k:e]
for a, b in (('"IAF 4000"', '"IAF ≥4000"'), ('"IF "', '"IF ≥2500"'), ('"FAF 1700"', '"FAF ≥1700"')):
    assert seg.count(a) == 1, a; seg = seg.replace(a, b)
g = g[:k] + seg + g[e:]
open(G, 'w', encoding='utf-8').write(g); print('ok')
