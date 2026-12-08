# コーディング表の針路・距離と、waypoint座標から計算した値を突き合わせる（読み取りの誤りを見つける）
import sys, json, re
sys.path.insert(0, '.')
import coded
from geo import gc, brg, adiff
D = coded.load(sys.argv[1])
bad, n = [], 0
for apt, L in D['PLD'].items():
    for E in L:
        for seg in E[2]:
            legs = seg[2]
            for i in range(1, len(legs)):
                g = (legs[i] + [''] * 12)[:12]
                if g[0] not in ('TF',) or not g[4] or not g[11]:
                    continue
                a = coded.pos(apt, legs[i - 1][1]); b = coded.pos(apt, g[1])
                if not a or not b:
                    bad.append((apt, E[0], E[1], seg[1], 'fixなし', legs[i - 1][1], g[1])); continue
                n += 1
                d, c = gc(a, b), brg(a, b)
                dd, dc = d - float(g[4]), adiff(float(g[11]), c)
                if abs(dd) > 0.25 or abs(dc) > 1.5:
                    bad.append((apt, E[0], E[1], seg[1], legs[i - 1][1] + '→' + g[1], 'dist %.1f/%s' % (d, g[4]), 'crs %.1f/%s' % (c, g[11])))
print('checked', n, 'TF legs; problems', len(bad))
for b in bad: print(b)
