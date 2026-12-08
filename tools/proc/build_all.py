# 地図に重ねる手順の線（PGEO）を作り、pgeo.js に書き出す
#  c: AIPのコーディング表から（waypointは座標どおり。旋回・機首方位区間は描き方の目安）
#  r: RNP進入のチャートのwaypoint座標から（直線の区間は座標どおり。進入復行は目安）
#  v: チャートを1枚ずつ読んで描いたもの（tools/proc/conv_*.py）
import sys, json, re, glob, importlib.util, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coded
from geo import dest, brg, gc

data = coded.load(sys.argv[1])
out_path = sys.argv[2]
PG = {}


def put(apt, kind, name, G, q):
    G = dict(G); G['q'] = q
    PG.setdefault(apt, {})[kind + '|' + name] = G


def rnp_from_cvd(apt, name, V):
    Q = V[6]
    mi = next((i for i, x in enumerate(Q) if x[3] == 'MAPt'), None)
    if mi is None:
        return None
    P = lambda x: [x[1], x[2]]
    L, F = [], []
    main = [x for x in Q[:mi + 1] if x[3] != 'IAF']
    if len(main) > 1:
        L.append(['m', [P(x) for x in main]])
    for i, x in enumerate(Q[:mi + 1]):
        if x[3] != 'IAF':
            continue
        nx = next((y for y in Q[i + 1:mi + 1] if y[3] != 'IAF'), None)
        if nx:
            L.append(['m', [P(x), P(nx)]])
    ma = V[1] if V[1] and len(V[1]) > 1 else [P(Q[mi])] + [P(y) for y in Q[mi + 1:]]
    if len(ma) > 1:
        L.append(['x', ma])
    alt = {f[0]: f[5] for f in V[0] if f[5]}
    for x in Q:
        F.append([x[0], round(x[1], 5), round(x[2], 5), ((x[3] + ' ') if x[3] else '') + (str(alt[x[0]]) if x[0] in alt else ''), 0])
    return {'k': 'APP', 'n': name, 'L': [[s, [[round(a, 5), round(b, 5)] for a, b in pts]] for s, pts in L], 'F': F}


n = {'c': 0, 'r': 0, 'v': 0}
for apt, Ls in data['PLD'].items():
    for E in Ls:
        if any(s[2] for s in E[2]):
            try:
                G = coded.build(apt, E)
            except Exception as e:
                print('ERR', apt, E[0], E[1], e); continue
            if G['L']:
                put(apt, E[0], E[1], G, 'c'); n['c'] += 1
for apt, Vs in (data['CVD'] or {}).items():
    for name, V in Vs.items():
        if not re.search(r'RNP|RNAV', name):
            continue
        if (PG.get(apt) or {}).get('APP|' + name):
            continue
        if V[6] and len(V[6]) >= 3:
            G = rnp_from_cvd(apt, name, V)
            if G:
                put(apt, 'APP', name, G, 'r'); n['r'] += 1
# チャートを読んで描いた方式（地方ごとのファイル）
here = os.path.dirname(os.path.abspath(__file__))
for f in sorted(glob.glob(os.path.join(here, 'conv_*.py'))):
    spec = importlib.util.spec_from_file_location(os.path.basename(f)[:-3], f)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    for apt, kind, name, G in m.build(data):
        put(apt, kind, name, G, 'v'); n['v'] += 1


def enc(G):
    # 座標は 1e-5 度の整数の差分で詰める
    def pts(L):
        o, pa, pb = [], 0, 0
        for a, b in L:
            ia, ib = int(round(a * 1e5)), int(round(b * 1e5))
            o += [ia - pa, ib - pb]; pa, pb = ia, ib
        return o
    return {'q': G['q'], 'L': [[s, pts(L)] for s, L in G['L']], 'F': G['F']}


js = '/* 地図に重ねる手順の線（tools/proc/build_all.py が作る） */\nwindow.PGEO=' + json.dumps({a: {k: enc(G) for k, G in d.items()} for a, d in PG.items()}, ensure_ascii=False, separators=(',', ':')) + ';\n'
open(out_path, 'w').write(js)
print(n, len(js))
