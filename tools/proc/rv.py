# 確認用：python3 rv.py APT KIND "NAME" out.png  （pgeo.js の内容をチャートと並べる）
import sys, json, re
sys.path.insert(0, '.')
import review
SP = '/tmp/claude-0/-home-claude/03706c30-d071-530a-b0f5-bf060467a6c4/scratchpad/'
js = open(SP + 'pgeo.js').read(); PG = json.loads(js[js.index('=') + 1:].rstrip().rstrip(';'))
D = json.load(open(SP + 'data.json'))
def dec(G):
    L = []
    for s, a in G['L']:
        pts, pa, pb = [], 0, 0
        for i in range(0, len(a), 2):
            pa += a[i]; pb += a[i + 1]; pts.append([pa / 1e5, pb / 1e5])
        L.append([s, pts])
    return {'L': L, 'F': G['F']}
apt, kind, name, out = sys.argv[1:5]
G = dec(PG[apt][kind + '|' + name]); G['k'] = kind; G['n'] = name + ' [' + PG[apt][kind + '|' + name]['q'] + ']'
ch = [c for c in D['CHX'][apt] if c[0] == kind and c[1].replace(' ', '') == name.replace(' ', '')][0][2]
review.side('/home/claude/ifr/charts/%s/%s' % (apt, ch[0]), G, SP + 'rv/' + out)
