# 飛行場標高の抜け（10 空港）と、滑走路の末端の標高（rw[].te）を DB に入れる。HTML=… python3 db_20261226.py
# - e：AD 2.2 の Elevation（AIP AD2 の PDF）。抜けていた RJAA RJCH RJDT RJFF RJFK RJFU RJFZ RJNG RJSN RJTE。
# - te：進入チャートのミニマの欄の「THR elev.」（thr_elev_20261224.json：AIP 2026-12-24 の IAC から抜いた）。
#   滑走路ごとに、その滑走路の進入チャートの値（チャートで違えば一番多い値）。FMS の LANDING の ELEV と TEMP COMP の基準に使う。
import json, os, re, collections
P = os.environ['HTML']; h = open(P, encoding='utf-8').read()
D = os.path.dirname(os.path.abspath(__file__))
T = json.load(open(os.path.join(D, 'thr_elev_20261224.json'), encoding='utf-8'))
i = h.index('const DB=') + len('const DB='); DB, e = json.JSONDecoder().raw_decode(h[i:])
AD = {'RJAA': 135, 'RJCH': 112, 'RJDT': 207, 'RJFF': 30, 'RJFK': 891, 'RJFU': 8, 'RJFZ': 55, 'RJNG': 128, 'RJSN': 5, 'RJTE': 10}
ne = 0
for k, v in AD.items():
    if k in DB and DB[k].get('e') in (None, ''): DB[k]['e'] = float(v); ne += 1
nt = 0
for ap, A in DB.items():
    for r in A.get('rw', []):
        vals = collections.Counter()
        for key, (th, ad) in T.items():
            a, n = key.split('|', 1)
            if a != ap or th is None: continue
            m = re.search(r'RWY\s*(\d{2}[LRC]?)', n)
            if m and m.group(1) == r['id']: vals[th] += 1
        if vals: r['te'] = vals.most_common(1)[0][0]; nt += 1
h = h[:i] + json.dumps(DB, ensure_ascii=False, separators=(',', ':')) + h[i + e:]
open(P, 'w', encoding='utf-8').write(h); print('elev filled', ne, 'runway THR elev', nt)

# ---- 進入の fix 高度：DB の x.alts（文字から拾った値）をチャートで確かめた値（falt_20261225.json）にそろえる
#  文字抽出の x.alts には標高・障害物・TAA の数字が混じっていた（例 RJSK BRIKO 1392、IKESO 5900、RJCH ESASI 2762）。
#  チャートで数字のない fix（falt_none_20261226.json）は x.alts から消し、falt に '-'（高度なし）を入れる。
import re
i=h.index('const DB=')+len('const DB=');DB,e=json.JSONDecoder().raw_decode(h[i:])
FA=json.load(open(os.path.join(D,'falt_20261225.json'),encoding='utf-8'))
NO=json.load(open(os.path.join(D,'falt_none_20261226.json'),encoding='utf-8'))
def iac(k):
    ap,nm=k.split('|',1);return next((q for q in DB.get(ap,{}).get('iac',[]) if q['n']==nm),None)
nf=nr=0
for k,v in FA.items():
    x=iac(k)
    if not x or 'alts' not in x: continue
    for f,a in v.items():
        if f in x['alts']:
            n=int(re.sub(r'\D','',a))
            if int(x['alts'][f])!=n: x['alts'][f]=n;nf+=1
for k,fs in NO.items():
    x=iac(k)
    if not x: continue
    for f in fs:
        if f in x.get('alts',{}): del x['alts'][f];nr+=1
        x.setdefault('falt',{})[f]='-'
h=h[:i]+json.dumps(DB,ensure_ascii=False,separators=(',',':'))+h[i+e:]
open(P,'w',encoding='utf-8').write(h);print('x.alts fixed',nf,'removed',nr)
