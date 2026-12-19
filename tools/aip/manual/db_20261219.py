# 仙台（RJSS）の手直し 2026-12-19
#  ・ILS Z or LOC Z RWY27：チャートの経路 SNOOK → PULOM → OVRID の PULOM が、経路を組むfixの一覧（cp）に抜けていた
#  ・ILS Y／Z RWY27 の MAPt（D0.6 ISD）：LOC の線上、RWY27 末端の手前 0.4NM（ISD の DME は末端から 0.2NM 内側）に置き直す
import json, os, math
P = os.environ['HTML']
h = open(P, encoding='utf-8').read()


def load(name):
    i = h.index('const ' + name + '=') + len('const ' + name + '=')
    o, e = json.JSONDecoder().raw_decode(h[i:]); return o


def put(name, obj):
    global h
    i = h.index('const ' + name + '=') + len('const ' + name + '=')
    o, e = json.JSONDecoder().raw_decode(h[i:])
    h = h[:i] + json.dumps(obj, ensure_ascii=False, separators=(',', ':')) + h[i + e:]


def dest(p, brg, nm):
    R = math.pi / 180; d = nm / 3440.065; b = brg * R; la = p[0] * R; lo = p[1] * R
    la2 = math.asin(math.sin(la) * math.cos(d) + math.cos(la) * math.sin(d) * math.cos(b))
    lo2 = lo + math.atan2(math.sin(b) * math.sin(d) * math.cos(la), math.cos(d) - math.sin(la) * math.sin(la2))
    return [round(la2 / R, 5), round(lo2 / R, 5)]


DB = load('DB'); CVD = load('CVD')
A = DB['RJSS']
x = next(q for q in A['iac'] if q['n'] == 'ILS Z or LOC Z RWY27')
cp = x.get('cp') or []
if 'PULOM' not in cp:
    i = cp.index('OVRID') if 'OVRID' in cp else len(cp)
    cp.insert(i, 'PULOM')
x['cp'] = cp
rw = next(r for r in A['rw'] if r['id'] == '27')
mapt = dest(rw['t'], (rw['b'] + 180) % 360, 0.4)
for n in ('ILS Y or LOC Y RWY27', 'ILS Z or LOC Z RWY27'):
    C = CVD['RJSS'][n]
    old = None
    for f in C[0]:
        if f[0] == 'MAPt':
            old = [f[2], f[3]]; f[2], f[3] = mapt
    if C[1] and old and abs(C[1][0][0] - old[0]) < 1e-4 and abs(C[1][0][1] - old[1]) < 1e-4:
        C[1][0] = list(mapt)
    if n.startswith('ILS Z') and not any(f[0] == 'PULOM' for f in C[0]):
        C[0].append(['PULOM', '', 38.07966, 141.1438, '', None])
put('DB', DB); put('CVD', CVD)
open(P, 'w', encoding='utf-8').write(h); print('ok', mapt, cp)
