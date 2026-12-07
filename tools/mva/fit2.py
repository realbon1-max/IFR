# 座標の書いてある点（区域の角）から位置合わせする方法。
# 角の座標ラベルはその近くの黒丸を指しているので、ラベル位置で大まかに合わせてから黒丸に吸着させ、
# 相似変換（拡大・回転・平行移動）を求める。
import fitz,re,math,numpy as np
from fit import dec
def spans(pg):
    W=[]
    for b in pg.get_text('dict')['blocks']:
        for l in b.get('lines',[]):
            for sp in l['spans']:
                t=dec(sp['text']).strip()
                if t: W.append((sp['bbox'],t))
    return W
def dmsv(s):
    s=s.rstrip('NE');d=3 if len(s.split('.')[0])==7 else 2
    return int(s[:d])+int(s[d:d+2])/60+float(s[d+2:])/3600
def coords(W):
    out=[]
    for i,(bb,t) in enumerate(W):
        m=re.search(r'(\d{6}(?:\.\d+)?)N\s*/\s*(\d{7}(?:\.\d+)?)E',t)
        # 「CENTER : …」の座標は中心の説明なので点としては使わない
        if m and ('CENTER' in t or any('CENTER' in t2 and abs(b2[1]-bb[1])<8 and -320<bb[0]-b2[0]<320 for b2,t2 in W)): continue
        if m: out.append((dmsv(m.group(1)),dmsv(m.group(2)),((bb[0]+bb[2])/2,(bb[1]+bb[3])/2)));continue
        m=re.fullmatch(r'(\d{6}(?:\.\d+)?)N?',t)
        if not m: continue
        for bb2,t2 in W:
            m2=re.fullmatch(r'(\d{7}(?:\.\d+)?)E?',t2)
            if m2 and abs((bb2[0]+bb2[2])/2-(bb[0]+bb[2])/2)<30 and 0<bb2[1]-bb[1]<16:
                out.append((dmsv(m.group(1)),dmsv(m2.group(1)),((bb[0]+bb2[2])/2,(bb[1]+bb2[3])/2)));break
    return out
def legend_coords(W):
    # 欄外の一覧「(1) 343821N/1371935E」「①260545N/1253603E」と、図の中の「(1)」「①」の印を結び付ける
    out=[]
    MK=r'(\(\d{1,2}\)|[\u2460-\u2473])'
    for bb,t in W:
        m=re.match(MK+r'\s*(\d{6}(?:\.\d+)?)N\s*/\s*(\d{7}(?:\.\d+)?)E',t)
        mk=None
        if m: mk,la,lo=m.group(1),m.group(2),m.group(3)
        else:
            m2=re.fullmatch(r'(\d{6}(?:\.\d+)?)N\s*/\s*(\d{7}(?:\.\d+)?)E',t)
            if not m2: continue
            left=[(bb[0]-b2[2],t2) for b2,t2 in W if re.fullmatch(MK,t2) and abs((b2[1]+b2[3])/2-(bb[1]+bb[3])/2)<4 and -2<=bb[0]-b2[2]<14]
            if not left: continue
            mk=min(left)[1];la,lo=m2.group(1),m2.group(2)
        others=[b2 for b2,t2 in W if t2==mk and abs((b2[1]+b2[3])/2-(bb[1]+bb[3])/2)>4]
        if len(others)==1:
            o=others[0];out.append((dmsv(la),dmsv(lo),((o[0]+o[2])/2,(o[1]+o[3])/2)))
    return out
def en(lat0,lon0,la,lo):
    p1,l1,p2,l2=map(math.radians,[lat0,lon0,la,lo])
    d=math.acos(max(-1,min(1,math.sin(p1)*math.sin(p2)+math.cos(p1)*math.cos(p2)*math.cos(l2-l1))))*3440.065
    b=math.atan2(math.sin(l2-l1)*math.cos(p2),math.cos(p1)*math.sin(p2)-math.sin(p1)*math.cos(p2)*math.cos(l2-l1))
    return d*math.sin(b),d*math.cos(b)
def solve(E,P):
    A=[];B=[]
    for (x,y),(u,v) in zip(E,P):
        A.append([x,y,1,0]);B.append(u);A.append([-y,x,0,1]);B.append(v)
    s=np.linalg.lstsq(np.array(A),np.array(B),rcond=None)[0];return s
def fwd(s,x,y): return s[0]*x+s[1]*y+s[2], s[1]*x-s[0]*y+s[3]
def analyze2(f,center=None,A=None):
    best=None
    for mode in ('dots','lines','both'):
        try: r=_an2(f,center,A,mode)
        except Exception: r=None
        if r and (best is None or (r['n'],-r['res'])>(best['n'],-best['res'])): best=r
    return best
def _an2(f,center,A,mode):
    pg=fitz.open(f)[0];W=spans(pg);C=coords(W)
    L_=legend_coords(W)
    if len(L_)>=3: C=L_  # 一覧と印で結び付いた点があれば、そちらを使う
    if len(C)<(2 if (A and A.get('cx') is not None and center) else 3): return None
    lat0,lon0=center if center else (np.mean([c[0] for c in C]),np.mean([c[1] for c in C]))
    E=[en(lat0,lon0,c[0],c[1]) for c in C]
    dots=[];V=[]
    for g in pg.get_drawings():
        r=g['rect']
        if g.get('fill') is not None and 1.2<r.width<8 and abs(r.width-r.height)<1.5: dots.append(((r.x0+r.x1)/2,(r.y0+r.y1)/2))
        for it in g['items']:
            if it[0]=='l': V+=[(it[1].x,it[1].y),(it[2].x,it[2].y)]
    T=np.array(dots if mode=='dots' else V if mode=='lines' else dots+V)
    if len(T)<2: return None
    s=solve(E,[c[2] for c in C])
    if A and A.get('s') and A.get('cx') is not None and center:
        # 円の中心と目盛り（NM）が分かっているときは、回転だけを探す（チャートはほぼ北が上）
        best=None
        for th in np.arange(-25,25.01,0.1):
            t=math.radians(th);a=A['s']*math.cos(t);b=-A['s']*math.sin(t)
            cand=[a,b,A['cx'],A['cy']];tot=0
            for e in E:
                u,v=fwd(cand,*e);tot+=min(np.hypot(T[:,0]-u,T[:,1]-v).min(),10)
            if best is None or tot<best[0]: best=(tot,cand)
        s=best[1]
    for rad in (40,15,6,3):
        P=[];EE=[];pairs=[]
        for k,e in enumerate(E):
            u,v=fwd(s,*e);d=np.hypot(T[:,0]-u,T[:,1]-v)
            for i in np.argsort(d)[:5]:
                if d[i]<rad: pairs.append((d[i],k,i))
        ue=set();ut=set()
        for d,k,i in sorted(pairs):
            if k in ue or i in ut: continue
            ue.add(k);ut.add(i);P.append(tuple(T[i]));EE.append(E[k])
        if len(P)<2 or (len(P)<3 and not (A and center)):
            if rad==40: return None
            P,EE,s=lastP,lastE,lasts;break
        if len(P)<4 and A and center and A.get('cx') is not None:
            # 点が少ないときは、円から求めた中心と縮尺はそのままにして、向きだけを合わせる
            ang=[]
            for e,p in zip(EE,P):
                a1=math.atan2(e[0],e[1]);a2=math.atan2(p[0]-A['cx'],-(p[1]-A['cy']));ang.append(math.atan2(math.sin(a2-a1),math.cos(a2-a1)))
            t=float(np.mean(ang));s=[A['s']*math.cos(t),A['s']*math.sin(t),A['cx'],A['cy']]
        else: s=solve(EE,P)
        lastP,lastE,lasts=P,EE,s
    res=[math.hypot(*(np.array(fwd(s,*e))-np.array(p))) for e,p in zip(EE,P)]
    sc=math.hypot(s[0],s[1])
    # 画像の上（-v方向）が向く真方位
    M=np.array([[s[0],s[1]],[s[1],-s[0]]]);x,y=np.linalg.solve(M,[0,-1]);U=math.degrees(math.atan2(x,y))%360
    cx,cy=fwd(s,0,0)
    pc=np.mean(np.array(P),0)
    return {'pcx':float(pc[0]),'pcy':float(pc[1]),'pr':float(max(math.hypot(p[0]-pc[0],p[1]-pc[1]) for p in P)),'lat':lat0,'lon':lon0,'cx':cx,'cy':cy,'s':sc,'u':U,'n':len(P),'nc':len(C),'res':float(np.median(res)),'resmax':float(max(res)),
            'rmax':max(math.hypot(*e) for e in E)*sc}
