import re,math,json,sys
sys.path.insert(0,'/home/claude/work/asp')
from geo import *
CTR=json.load(open('/home/claude/work/asp/ctr.json'))
CRE=r'(\d{6}(?:\.\d+)?N\s*/?\s*\d{7}(?:\.\d+)?E)'
def navpt(name):
    m=re.search(r'\((\w{3})\)',name)
    if m and m.group(1) in NAV['F']: return NV(m.group(1))
    raise KeyError(name)
def points(t):
    """ordered numbered points from text"""
    P0={}
    for m in re.finditer(r'\((\d+)\)\s*(?:'+CRE+r'|([A-Z][A-Za-z ]+?(?:VOR/DME|VORTAC|VOR|TACAN)\s*\(\w{3}\)))',t):
        n=int(m.group(1))
        if n in P0: continue
        P0[n]=P(m.group(2).replace(' ','')) if m.group(2) else navpt(m.group(3))
    return P0
def center(s):
    m=re.search(CRE,s)
    if m: return P(m.group(1).replace(' ',''))
    m=re.search(r'\((\w{3})\)',s)
    if m and m.group(1) in NAV['F']: return NV(m.group(1))
    m=re.search(r'(\w+) ARP',s)
    raise KeyError(s)
def arcs(t):
    """{(a,b): (center,R,major)} from sentences"""
    A={}
    for sen in re.split(r'(?<=\.)\s+(?=The|and|the)|, and |, the ',t):
        if 'arc' not in sen: continue
        nums=[int(x) for x in re.findall(r'\((\d+)\)',sen.split('arc')[0])]
        m=re.search(r'radius of\s*([\d.]+)\s*(?:NM|DME|nm)',sen) or re.search(r'([\d.]+)\s*NM radius',sen)
        if not m or len(nums)<2: continue
        R0=float(m.group(1));rest=sen[m.end():]
        try: c=center(rest)
        except KeyError: c=None
        major='major' in sen
        for a,b in zip(nums,nums[1:]): A[(a,b)]=(c,R0,major)
    return A
def ring(g,P0,A,order=None):
    ks=order or sorted(P0)
    pts=[]
    for i,a in enumerate(ks):
        b=ks[(i+1)%len(ks)]
        pa=g.pt(P0[a]);pts.append(pa)
        arc=A.get((a,b)) or A.get((b,a))
        if arc and arc[0] is not None:
            c,R0,major=arc;cx,cy=g.pt(c);pb=g.pt(P0[b])
            a1=math.atan2(pa[1]-cy,pa[0]-cx);a2=math.atan2(pb[1]-cy,pb[0]-cx)
            d=a2-a1
            while d<=-math.pi:d+=2*math.pi
            while d>math.pi:d-=2*math.pi
            if major: d=d-2*math.pi if d>0 else d+2*math.pi
            ra=math.hypot(pa[0]-cx,pa[1]-cy);rb=math.hypot(pb[0]-cx,pb[1]-cy)
            n=max(4,int(abs(d)*30))
            for j in range(1,n):
                f=j/n;r=ra+(rb-ra)*f;an=a1+d*f;pts.append((cx+r*math.cos(an),cy+r*math.sin(an)))
    pg=Polygon(pts)
    if not pg.is_valid: pg=pg.buffer(0)
    return pg
def ctr_geom(g,k):
    from shapely.geometry import Polygon as Pg
    acc=None
    for o in CTR:
        if o['k']!=k: continue
        a=None
        for r in o['g']:
            p=Pg([g.pt(tuple(q)) for q in r]).buffer(0);a=p if a is None else a.symmetric_difference(p)
        acc=a if acc is None else acc.union(a)
    return acc
