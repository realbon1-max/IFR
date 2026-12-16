import re,json,math
from shapely.geometry import Polygon,Point,LineString,box
from shapely.ops import unary_union
t=open('cta.txt').read()
R=math.pi/180
def ll(s):
    m=re.match(r'(\d\d)(\d\d)N(\d\d\d)(\d\d)E',s);a=list(map(int,m.groups()));return (a[0]+a[1]/60,a[2]+a[3]/60)
# A: table rows (English side = second occurrence on each line)
A={}
for ln in t.split('\n'):
    m=re.findall(r'(\d{4}N\d{5}E)',ln)
    if len(m)>=2:
        if 'FUKUOKA ARP' in ln: A['Fukuoka A']=ll(m[-1]);continue
        if 'NATA' in ln: A['Fukuoka B']=ll(m[-1]);continue
        eng=re.search(r'\d{4}N\d{5}E\s+([A-Z][A-Za-z .\-]+?)\s{2,}\d{4}N\d{5}E',ln)
        if eng: A[eng.group(1).strip()]=ll(m[-1])
print(len(A))
Bnames="Sapporo, Chitose, New Chitose, Hakodate, Misawa, Matsushima, Sendai, Niigata, Utsunomiya, Komatsu, Hyakuri, Narita INTL, Tokyo INTL, Miho, Atsugi, Chubu centrair INTL, Hamamatsu, Akeno, Hiroshima, Kansai INTL, Takamatsu, Tokushima, Tsuiki, Fukuoka A, Kochi, Oita, Nagasaki, Kumamoto, Miyazaki, Kagoshima, Kanoya, Naha, Shimojishima, Iwoto, Ishigaki".split(', ')
miss=[n for n in Bnames if n not in A];print('missing',miss)
def circ(c,nm,n=96):
    d=nm/60*R;la,lo=c[0]*R,c[1]*R;pts=[]
    for i in range(n):
        b=2*math.pi*i/n;la2=math.asin(math.sin(la)*math.cos(d)+math.cos(la)*math.sin(d)*math.cos(b))
        lo2=lo+math.atan2(math.sin(b)*math.sin(d)*math.cos(la),math.cos(d)-math.sin(la)*math.sin(la2));pts.append((lo2/R,la2/R))
    return Polygon(pts)
EXC=unary_union([box(140,45.75,150,50),box(100,0,124,50),
   Polygon([(145+40/60,44.5),(145+50/60,43+20/60),(150,43.33),(150,44.5)]),
   Polygon([(129+10/60,34+40/60),(127.5,32.5),(100,32.5),(100,34.67)])])
a=unary_union([circ(c,20) for c in A.values()]).difference(EXC)
b=unary_union([circ(A[n],40) for n in Bnames if n in A]).difference(EXC).difference(a)
C1=[ll(x) for x in "4320N14550E 4300N14545E 4200N14410E 4033N14356E 3914N14232E 3819N14228E 3725N14216E 3655N14229E 3549N14234E 3414N14126E 3320N14006E 3307N13947E 3310N13857E 3253N13810E 3322N13743E 3343N13748E 3300N13550E 3000N13130E 2946N13153E 2752N13031E 2550N13115E 2537N13058E 2506N13035E 2452N13022E 2435N12944E 2419N12932E 2407N12642E 2300N12358E 2330N12400E 2456N12400E 2619N12500E 2901N12809E 3000N12930E 3230N12730E 3440N12910E 3730N13300E 3800N13550E 3914N13745E 4000N13900E 4330N13930E 4545N14100E 4545N14200E 4430N14540E".split()]
c=Polygon([(x[1],x[0]) for x in C1]).buffer(0).union(circ((24+47/60,141+19/60),55)).difference(a).difference(b)
def rings(g,tol=0.004):
    g=g.simplify(tol);out=[]
    for pg in ([g] if g.geom_type=='Polygon' else g.geoms):
        if pg.area<1e-5: continue
        for rg in [pg.exterior]+list(pg.interiors):
            out.append([[round(y,4),round(x,4)] for x,y in list(rg.coords)[:-1]])
    return out
def labels(g):
    out=[]
    for pg in ([g] if g.geom_type=='Polygon' else g.geoms):
        if pg.area<0.02: continue
        p=pg.representative_point();out.append([round(p.y,3),round(p.x,3)])
    return out
OUT=[{'k':'管制区','t':'CTA','u':'','l':'700ft AGL','g':rings(a),'lp':labels(a)},
     {'k':'管制区','t':'CTA','u':'','l':'1000ft AGL','g':rings(b),'lp':labels(b)},
     {'k':'管制区','t':'CTA','u':'','l':'2000ft AGL','g':rings(c),'lp':labels(c)}]
for o in OUT: print(o['l'],len(o['g']),sum(len(r) for r in o['g']),len(o['lp']))
json.dump(OUT,open('cta.json','w'),ensure_ascii=False)
