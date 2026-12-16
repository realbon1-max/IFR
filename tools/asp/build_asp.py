import json,sys
sys.path.insert(0,'/home/claude/work/asp')
from shapely.geometry import Polygon
A=[]
for f in ['ctr.json','pca.json','pca2.json','r51.json','r52.json','civ.json']: A+=json.load(open(f))
NM={'RJTS':'相馬原','RJOP':'小松島','RJTR':'キャンプ座間','RJBM':'舞鶴'}
out=[]
for o in A:
    rings=o['g'];big=max(rings,key=len)
    # label point: representative point of the largest outer ring (lon/lat plane is fine for this)
    pg=Polygon([(p[1],p[0]) for p in big]).buffer(0)
    rp=pg.representative_point();lp=[round(rp.y,4),round(rp.x,4)]
    la=[min(p[0] for r in rings for p in r),max(p[0] for r in rings for p in r)];lo=[min(p[1] for r in rings for p in r),max(p[1] for r in rings for p in r)]
    enc=[]
    for r in rings:
        a=[];pl=0;pn=0
        for la_,lo_ in r:
            x=round(la_*1e4);y=round(lo_*1e4);a+= [x-pl,y-pn];pl,pn=x,y
        enc.append(a)
    e={'k':o['k'],'t':o['t'],'u':o['u'],'l':o['l'],'p':lp,'bb':[la[0],lo[0],la[1],lo[1]],'g':enc}
    for f in ('x','b'):
        if f in o:e[f]=o[f]
    out.append(e)
js='window.ASP='+json.dumps({'v':'ENR 2026-12-01 / AD 2.17','a':out},ensure_ascii=False,separators=(',',':'))+';\n'
open('asp.js','w',encoding='utf-8').write(js);print(len(js),len(out))
