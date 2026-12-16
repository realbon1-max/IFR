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
    """{(a,b): (center,R,major)} from sentences like 'The line connecting point (2) and (3), (7) and (1) are minor arc with a radius of 10NM from X'"""
    A={}
    for m in re.finditer(r'connecting\s+((?:(?:point\s*)?\(\d+\)\s*(?:,|and|to)?\s*)+)(?:is|are)?\s*(?:the\s+)?(minor|major)?\s*arc',t):
        seg=m.group(1);major=m.group(2)=='major'
        rest=t[m.end():m.end()+160]
        r=re.search(r'radius of\s*([\d.]+)\s*(?:NM|DME|nm)',rest) or re.search(r'([\d.]+)\s*NM radius',rest)
        if not r: continue
        R0=float(r.group(1))
        try: c=center(rest[r.end():])
        except KeyError: c=None
        # pairs: '(a) and (b)' / '(a) to (b)' ; chains '(11), (12) to (13)'
        nums=[int(x) for x in re.findall(r'\((\d+)\)',seg)]
        seps=re.findall(r'\(\d+\)\s*(,|and|to)?',seg)
        i=0
        while i+1<len(nums):
            sep=seps[i]
            if sep in('and','to') or (sep==',' and i+2<len(nums) and seps[i+1]=='to'):
                A[(nums[i],nums[i+1])]=(c,R0,major)
                i+=1 if sep==',' else 2
            else: i+=1
    for m in re.finditer(r'arc connecting\s+(?:point\s*)?\((\d+)\)\s*and\s*\((\d+)\)\s*is\s*(?:a\s*)?([\d.]+)\s*NM radius',t):
        A[(int(m.group(1)),int(m.group(2)))]=(None,float(m.group(3)),False)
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
