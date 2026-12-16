import math,re,json
from shapely.geometry import Point,Polygon,MultiPolygon,LineString,box
from shapely.ops import unary_union
DB=json.load(open('/home/claude/work/asp/db.json'));NAV=json.load(open('/home/claude/work/asp/nav.json'))
R=math.pi/180
def P(s):
    """'354826N1401749E' '361553N/1402433E' '3546N14023E' '354700.91N/1401546.75E' "34°46'02\"N138°19'46\"E" -> (lat,lon)"""
    s=s.replace(' ','').replace('/','')
    m=re.match(r"(\d+)°(\d+)'(\d+(?:\.\d+)?)?(?:\"|'')?N(\d+)°(\d+)'(\d+(?:\.\d+)?)?(?:\"|'')?E",s)
    if m:
        a=[float(x or 0) for x in m.groups()];return (a[0]+a[1]/60+a[2]/3600,a[3]+a[4]/60+a[5]/3600)
    m=re.match(r'(\d+(?:\.\d+)?)N(\d+(?:\.\d+)?)E',s);la,lo=m.groups()
    def f(x,dd):
        i=x.split('.')[0];fr='.'+x.split('.')[1] if '.' in x else ''
        if len(i)==dd+4: return int(i[:dd])+int(i[dd:dd+2])/60+float(i[dd+2:]+fr)/3600
        if len(i)==dd+2: return int(i[:dd])+float(i[dd:]+fr)/60
        raise ValueError(x)
    return (f(la,2),f(lo,3))
def AP(k): return tuple(DB[k]['p'])
def NV(k): v=NAV['F'][k];return (v[0],v[1])
class Proj:
    def __init__(s,c): s.c=c;s.k=math.cos(c[0]*R)
    def f(s,p): return ((p[1]-s.c[1])*60*s.k,(p[0]-s.c[0])*60)
    def i(s,x,y): return (s.c[0]+y/60,s.c[1]+x/60/s.k)
class G:
    """geometry builder in a local nm plane"""
    def __init__(s,c): s.pj=Proj(c)
    def pt(s,p): return s.pj.f(p)
    def circ(s,p,r): return Point(*s.pt(p)).buffer(r,quad_segs=48)
    def poly(s,pts): return Polygon([s.pt(p) for p in pts])
    def ray(s,p,brg,L=80):
        x,y=s.pt(p);return (x+L*math.sin(brg*R),y+L*math.cos(brg*R))
    def side(s,a,b,d,off=0,sh=None):
        """half-plane on side d ('N','S','E','W') of the infinite line a-b (local xy); the line is first moved off nm toward sh (default d)"""
        (ax,ay),(bx,by)=a,b;ux,uy=bx-ax,by-ay;L=math.hypot(ux,uy);ux/=L;uy/=L
        nx,ny=-uy,ux  # left normal
        dv={'N':(0,1),'S':(0,-1),'E':(1,0),'W':(-1,0)}[d]
        if nx*dv[0]+ny*dv[1]<0: nx,ny=-nx,-ny
        if off:
            sv={'N':(0,1),'S':(0,-1),'E':(1,0),'W':(-1,0)}[sh or d];sg=1 if nx*sv[0]+ny*sv[1]>0 else -1
            ax+=nx*off*sg;ay+=ny*off*sg
        B=400;p1=(ax-ux*B,ay-uy*B);p2=(ax+ux*B,ay+uy*B)
        return Polygon([p1,p2,(p2[0]+nx*B,p2[1]+ny*B),(p1[0]+nx*B,p1[1]+ny*B)])
    def sideP(s,pa,pb,d,off=0,sh=None): return s.side(s.pt(pa),s.pt(pb),d,off,sh)
    def sideB(s,p,brg,d,off=0,sh=None): return s.side(s.pt(p),s.ray(p,brg),d,off,sh)
    def bent(s,p,b1,b2,d):
        """side d of a polyline made of two rays from p (bearings b1,b2)"""
        a=s.ray(p,b1,300);c=s.ray(p,b2,300);o=s.pt(p)
        dv={'N':(0,1),'S':(0,-1),'E':(1,0),'W':(-1,0)}[d]
        far=(o[0]+dv[0]*600,o[1]+dv[1]*600)
        g=Polygon([a,o,c,(c[0]+dv[0]*600,c[1]+dv[1]*600),(a[0]+dv[0]*600,a[1]+dv[1]*600)])
        if not g.is_valid: g=g.buffer(0)
        return g
    def radical(s,k1,k2,r=5):
        """half plane on k1's side of the line through the intersections of r-nm circles round k1,k2"""
        a=s.circ(AP(k1),r).exterior.intersection(s.circ(AP(k2),r).exterior)
        pts=list(a.geoms) if hasattr(a,'geoms') else []
        p1,p2=[(q.x,q.y) for q in pts[:2]]
        c1=s.pt(AP(k1));(ax,ay),(bx,by)=p1,p2;ux,uy=bx-ax,by-ay;L=math.hypot(ux,uy);ux/=L;uy/=L;nx,ny=-uy,ux
        if (c1[0]-ax)*nx+(c1[1]-ay)*ny<0:nx,ny=-nx,-ny
        B=400;q1=(ax-ux*B,ay-uy*B);q2=(ax+ux*B,ay+uy*B)
        return Polygon([q1,q2,(q2[0]+nx*B,q2[1]+ny*B),(q1[0]+nx*B,q1[1]+ny*B)]),p1,p2
    def out(s,g):
        polys=[g] if g.geom_type=='Polygon' else [x for x in getattr(g,'geoms',[]) if x.geom_type=='Polygon']
        res=[]
        for pg in polys:
            if pg.area<0.01: continue
            pg=pg.simplify(0.02)
            for rg in [pg.exterior]+[r for r in pg.interiors if Polygon(r).area>0.01]:
                ring=[s.pj.i(x,y) for x,y in rg.coords][:-1]
                res.append([[round(a,4),round(b,4)] for a,b in ring])
        return res
