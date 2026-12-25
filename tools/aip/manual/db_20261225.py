# 進入チャートを1枚ずつ目で読んだ fix 高度（falt）を DB の iac に入れる。HTML=… python3 db_20261225.py
# falt_20261225.json：{"APT|方式名": {"FIX": "≥4000" | "2000" | "≤…"}}
#   下線=以上(≥)、上線=以下(≤)、上下線（幅）=下限の ≥、FAF のイタリック（パス高度）=そのまま。
#   FMS（fms.js appFill）は PGEO に高度のない fix にだけ、これを最優先で使う。
import json,os
P=os.environ['HTML'];h=open(P,encoding='utf-8').read()
D=os.path.dirname(os.path.abspath(__file__))
R=json.load(open(os.path.join(D,'falt_20261225.json'),encoding='utf-8'))
i=h.index('const DB=')+len('const DB=');DB,e=json.JSONDecoder().raw_decode(h[i:])
n=0;bad=[]
for k,v in R.items():
    ap,nm=k.split('|',1)
    x=next((q for q in DB.get(ap,{}).get('iac',[]) if q['n']==nm),None)
    if x is None: bad.append(k);continue
    if v: x['falt']=v;n+=1
    else: x.pop('falt',None)
h=h[:i]+json.dumps(DB,ensure_ascii=False,separators=(',',':'))+h[i+e:]
open(P,'w',encoding='utf-8').write(h);print('falt',n,'approaches; not found:',bad)

# ---- チャートで廃止・改名された fix が CVD（RNP 進入の座標）に残っていた分（チャートの座標は同じ。改名だけ）
#  RJOO RNP RWY32L/32R（2026-11-26 版）：GAMBA→NUMDA、KOSAK→LEDIG、UMEDA→NILEK
#  ROMD RNP Y RWY02/20（2026-11-26 版）：WHALE→POKOL、KISHA→MD055。RWY02 は IF の KOHJO を足す（チャートの座標）
i=h.index('const CVD=')+len('const CVD=');CVD,e=json.JSONDecoder().raw_decode(h[i:])
def ren(o,mp):
    t=json.dumps(o,ensure_ascii=False)
    for a,b in mp.items(): t=t.replace('"%s"'%a,'"%s"'%b)
    return json.loads(t)
for n in ('RNP RWY32L','RNP RWY32R'):
    if n in CVD.get('RJOO',{}): CVD['RJOO'][n]=ren(CVD['RJOO'][n],{'GAMBA':'NUMDA','KOSAK':'LEDIG','UMEDA':'NILEK'})
for n in list(CVD.get('ROMD',{})):
    CVD['ROMD'][n]=ren(CVD['ROMD'][n],{'WHALE':'POKOL','KISHA':'MD055'})
V=CVD['ROMD'].get('RNP Y RWY02')
if V and not any(q[0]=='KOHJO' for q in V[6]):
    k=next(j for j,q in enumerate(V[6]) if q[0]=='JYUGO')
    V[6].insert(k,['KOHJO',25.71783,131.22366,'IF'])
    V[0].append(['KOHJO','IF',25.71783,131.22366,'',1200])
    V[6].append(['MD251',25.90556,131.28179,''])
h=h[:i]+json.dumps(CVD,ensure_ascii=False,separators=(',',':'))+h[i+e:]
open(P,'w',encoding='utf-8').write(h);print('CVD renamed: RJOO 32L/32R, ROMD')
