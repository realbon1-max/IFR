import json,re,sys
sys.path.insert(0,'/home/claude/work/asp')
from shape import *
B=json.load(open('civ_blocks.json'))
IDS={14:'3',32:'11',62:'4',69:'12',74:'1',77:'3',117:'15',121:'2'}
ALT={25:'3500 --- SFC',27:'3500 --- SFC',28:'3500 --- SFC',30:'5000 --- SFC',31:'5000 --- SFC',33:'4000 --- SFC',35:'4000 --- SFC',
     86:'2500 --- SFC',87:'2500 --- SFC',89:'2500 --- SFC',90:'3000 --- SFC',92:'3000 --- SFC',111:'5000 --- SFC',36:'4000 --- SFC',50:'9000 --- SFC',51:'9000 --- SFC',61:'3000 --- SFC'}
def bands(s):
    tk=[t for t in s.split() if re.match(r'^(FL\d+|\d{3,5}|SFC|GND|-{3,})$',t)]
    out=[];i=0
    while i+2<len(tk):
        if tk[i+1].startswith('-') and not tk[i].startswith('-') and not tk[i+2].startswith('-'): out.append((tk[i],tk[i+2]));i+=3
        else: i+=1
    return out
def hv(a): return int(a[2:])*100 if a.startswith('FL') else (0 if a in('SFC','GND') else int(a))
OUT=[];GEO={};PEND=[]
def reproj(g,rings):
    acc=None
    for r in rings:
        p=Polygon([g.pt(tuple(q)) for q in r]).buffer(0)
        acc=p if acc is None else acc.symmetric_difference(p)
    return acc
for i,b in enumerate(B):
    t=b['t'];reg=b['reg'];ids=[IDS[i]] if i in IDS else b['id']
    if i==61: t=t.replace('Over lake Biwa','')
    name=reg+(ids[0] if len(ids)==1 else ids[0]+'〜'+ids[-1].split('-')[-1] if all(x.rsplit('-',1)[0]==ids[0].rsplit('-',1)[0] for x in ids) else ids[0]+'〜'+ids[-1])
    bd=bands(ALT.get(i,b['alt']))
    assert bd,(i,name,b['alt'])
    note=[]
    P0=points(t);A=arcs(t)
    if i in (119,120,121):
        c=P('244710N/1251804E');A={k:(c,v[1],v[2]) for k,v in A.items()}
    first=list(P0.values())[0] if P0 else None
    if i==12: c=P('431504N/1431753E');g=G(c);geo=g.circ(c,5)
    elif i==28: c=NV('ODE');g=G(c);geo=g.circ(c,14).intersection(g.side(g.pt((c[0]-1,140+29/60+48/3600)),g.pt((c[0]+1,140+29/60+48/3600)),'W'))
    elif i in (30,31): c=NV('HPE');g=G(c);geo=g.circ(c,15).intersection(g.sideB(c,90,'N' if i==30 else 'S'))
    elif i==36:
        c=NV('IXE');g=G(c);geo=g.circ(c,10).intersection(g.sideB(c,20,'W')).difference(g.circ(NV('SDE'),50));note.append('海岸線は直線で近似')
    elif i in (50,51): c=AP('RJAF');g=G(c);geo=g.circ(c,10).intersection(g.sideB(c,83,'N' if i==50 else 'S'))
    elif i==114:
        c=P('314724N/1294712E');g=G(c);geo=g.circ(c,16.2).intersection(g.sideP(P('315946N/1293452E'),P('313503N/1293454E'),'E'))
    else:
        g=G(first);order=None
        geo=ring(g,P0,A)
    if i==52: note.append('4-1〜4-8は道路・新幹線・川で区切られた区域。ここでは(1)〜(4)の外形だけを表示')
    if re.search(r'coastline|River|boundary|Shinkansen|270°T from',t) and i not in(36,52): note.append('川・海岸線・境界に沿う部分は直線で近似')
    # exclusions
    for m in re.finditer(r'[Ee]xcluding the airspace within ([\d.]+)\s*NM radius of ([^.]+?(?:\)|ARP|E))(?=\.|\s+and|\s*$)',t):
        R0=float(m.group(1));ref=m.group(2)
        if re.search(r'below 2000',t[m.end():m.end()+80]): note.append('一部の2NM円内は2000ft(AGL)以下を除く（未表示）');continue
        if 'Maizuru' in ref: c=P('352926N/1352238E')
        else: c=center(ref)
        geo=geo.difference(g.circ(c,R0))
    for m in re.finditer(r'within ([\d.]+)\s*NM radius of ([\dNE/.]+), ([\dNE/.]+)? ?(?:and )?([\dNE/.]+)?',t): pass
    if 'Akita Control Zone' in t: geo=geo.difference(ctr_geom(g,'RJSK'))
    if 'AREA H' in t: note.append('自衛隊訓練空域Hを除く（Hは未表示）')
    m=re.search(r'Excluding (?:the airspace (?:the )?)?((?:HK|TH|KK)\d+-\d+)',t)
    if m:
        if m.group(1) in GEO: geo=geo.difference(reproj(g,GEO[m.group(1)]))
        else: PEND.append((name,m.group(1)))
    GEO[name]=g.out(geo)
    u=max(bd,key=lambda x:hv(x[0]))[0];l=min(bd,key=lambda x:hv(x[1]))[1]
    rings=g.out(geo);assert rings,(i,name)
    o={'k':name,'t':'TRN','u':u,'l':l,'g':rings}
    if len(bd)>1: o['b']=[list(x) for x in bd]
    if note: o['x']='・'.join(dict.fromkeys(note))
    OUT.append(o)
for nm,ex in PEND:
    o=[o for o in OUT if o['k']==nm][0];g=G(tuple(o['g'][0][0]));geo=reproj(g,o['g']).difference(reproj(g,GEO[ex]));o['g']=g.out(geo)
json.dump(OUT,open('civ.json','w'),ensure_ascii=False)
for o in OUT: print(o['k'],o['l'],o['u'],o.get('b',''),o.get('x',''))
