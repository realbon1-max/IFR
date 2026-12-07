import fitz,glob,re,math,json,sys,os,numpy as np,warnings;warnings.filterwarnings('ignore')
def bez_pts(it):
    if it[0]=='c': return [it[1],it[2],it[3],it[4]]
    if it[0]=='l': return [it[1],it[2]]
    return []
def cfit(P):
    P=np.array(P);A=np.c_[2*P[:,0],2*P[:,1],np.ones(len(P))];b=(P**2).sum(1)
    try: c=np.linalg.lstsq(A,b,rcond=None)[0]
    except: return None
    r=math.sqrt(max(c[2]+c[0]**2+c[1]**2,0));res=np.abs(np.hypot(P[:,0]-c[0],P[:,1]-c[1])-r)
    return c[0],c[1],r,float(res.max())
def dms(s,neg):
    s=s.strip();m=re.match(r'(\d+?)(\d{2})(\d{2}(?:\.\d+)?)$',s)
    d,mi,se=m.groups();return int(d)+int(mi)/60+float(se)/3600
def dec(t):
    t=t.replace('&(17(5','CENTER').replace('5$\'$5','RADAR')
    # 丸数字が「䷵䢢」のような字になっているPDFがある（䷵=①, ䷶=②…）
    t=''.join(chr(0x2460+ord(c)-0x4DF5) if 0x4DF5<=ord(c)<=0x4E08 else c for c in t).replace('䢢','')
    # 一部のPDFは数字や記号がずれた文字コードで入っている（'0'が\x13、'°'がÛ など）。元に戻す
    if not any(ord(c)<0x20 and c not in '\n\t' for c in t) and 'Û' not in t: return t
    return ''.join('°' if c=='Û' else (chr(ord(c)+29) if ord(c)<=0x5d and c not in '\n' else c) for c in t)
def centers_in(txt):
    # 「CENTER」「RADAR SITE」「ARP」の行に書かれた座標を、中心の候補として全部拾う
    out=[]
    for ln in txt.split(' | '):
        if not re.search(r'CENTER|RADAR|ARP',ln): continue
        for m in re.finditer(r'(\d{6}(?:\.\d+)?)\s*N\s*/?\s*(\d{7}(?:\.\d+)?)\s*E',ln):
            c=(dms(m.group(1),0),dms(m.group(2),0))
            if c not in out: out.append(c)
    # 見つからないときは、書いてある座標を全部候補にする
    for m in re.finditer(r'(\d{6}(?:\.\d+)?)\s*N\s*/\s*(\d{7}(?:\.\d+)?)\s*E',txt):
        c=(dms(m.group(1),0),dms(m.group(2),0))
        if c not in out: out.append(c)
    return out
def analyze(f,cen=None):
    pg=fitz.open(f)[0]
    # 語ごとに取ると制御文字（ずれた数字）が落ちるので、文字の塊（span）単位で取る
    W=[];LN=[]
    for b in pg.get_text('dict')['blocks']:
        for l in b.get('lines',[]):
            for sp in l['spans']:
                t=dec(sp['text']).strip()
                if t:
                    for tok in t.split(): W.append(list(sp['bbox'])+[tok])
            LN.append(''.join(dec(sp['text']) for sp in l['spans']))
    # 行ごとにつなげた文（斜体で数字が分かれていることがある）
    txt=' | '.join(LN)
    m=re.search(r'CENTER\D{0,40}?(\d{6}(?:\.\d+)?)\s*N\s*/?\s*(\d{7}(?:\.\d+)?)\s*E',txt,re.S) or (re.search(r'CENTER',txt) and re.search(r'(\d{6}(?:\.\d+)?)\s*N\s*/\s*(\d{7}(?:\.\d+)?)\s*E',txt))
    if cen: lat,lon=cen
    elif m: lat=dms(m.group(1),0);lon=dms(m.group(2),0)
    else:
        # 「Centered on NEU (Iwakuni TACAN)」のように無線施設が中心のとき
        m2=re.search(r'[Cc]entered\s+on\s+([A-Z]{2,5})',txt)
        NAVF=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'nav.json')))['F']
        if not (m2 and m2.group(1) in NAVF): return {'err':'no center text'}
        lat,lon=NAVF[m2.group(1)][:2]
    v=re.search(r'AR\s*(\d+(?:\.\d+)?)\D{0,3}?([EW])',txt);var=(float(v.group(1))*(-1 if v.group(2)=='W' else 1)) if v else None
    if var is None:  # チャートに偏差がないときは、飛行場の磁気偏差（AD2）を使う
        MV=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'mv.json')));var=MV.get(os.path.basename(f)[:4])
    # circles / arcs made of bezier curves
    fits=[]
    def c3(a,b,c):
        ax,ay=a;bx,by=b;cx,cy=c;d=2*(ax*(by-cy)+bx*(cy-ay)+cx*(ay-by))
        if abs(d)<1e-6: return None
        ux=((ax*ax+ay*ay)*(by-cy)+(bx*bx+by*by)*(cy-ay)+(cx*cx+cy*cy)*(ay-by))/d
        uy=((ax*ax+ay*ay)*(cx-bx)+(bx*bx+by*by)*(ax-cx)+(cx*cx+cy*cy)*(bx-ax))/d
        return ux,uy,math.hypot(ax-ux,ay-uy)
    for g in pg.get_drawings():
        for it in g['items']:
            if it[0]!='c': continue
            p0,p1,p2,p3=[(q.x,q.y) for q in it[1:5]]
            mid=tuple(0.125*p0[i]+0.375*p1[i]+0.375*p2[i]+0.125*p3[i] for i in (0,1))
            c=c3(p0,mid,p3)
            if c and 15<c[2]<2000 and math.hypot(p0[0]-p3[0],p0[1]-p3[1])>3:
                # check a quarter point too
                q=tuple(0.421875*p0[i]+0.421875*p1[i]+0.140625*p2[i]+0.015625*p3[i] for i in (0,1))
                if abs(math.hypot(q[0]-c[0],q[1]-c[1])-c[2])<0.6: fits.append((c[0],c[1],c[2],0))
    if not fits: return {'err':'no arcs','lat':lat,'lon':lon}
    # cluster centers
    best=None
    for c in fits:
        grp=[d for d in fits if math.hypot(d[0]-c[0],d[1]-c[1])<1.5]
        # 同心円の数（半径の種類）が多く、大きい円を持つ中心を選ぶ
        inside=40<c[0]<pg.rect.width-40 and 60<c[1]<pg.rect.height-60  # 中心がページの外（遠くの基準点）の円は除く
        sc=(inside,len(set(round(d[2]/6) for d in grp)),max(d[2] for d in grp))
        if best is None or sc>bsc: best=grp;bsc=sc
    cx=np.median([d[0] for d in best]);cy=np.median([d[1] for d in best]);radii=sorted(set(round(d[2]) for d in best))
    # 中心以外の円（「*: 座標 RADIUS 10NM」のような別の円）の中心
    others=[]
    for c in fits:
        if math.hypot(c[0]-cx,c[1]-cy)<3: continue
        if any(math.hypot(c[0]-o[0],c[1]-o[1])<2 for o in others): continue
        grp=[d for d in fits if math.hypot(d[0]-c[0],d[1]-c[1])<1.5]
        if len(grp)>=2: others.append((float(np.median([d[0] for d in grp])),float(np.median([d[1] for d in grp])),float(np.median([d[2] for d in grp]))))
    labs=sorted(set(float(w[4][:-2]) for w in W if re.fullmatch(r'\d+(\.\d+)?NM',w[4]) and float(w[4][:-2])>=3))
    # 「30NM」などの文字は、その円の線の上に置いてある。文字の中心からの距離と円の半径が近い組だけを使う
    LD=[(float(w[4][:-2]),math.hypot((w[0]+w[2])/2-cx,(w[1]+w[3])/2-cy)) for w in W if re.fullmatch(r'\d+(\.\d+)?NM',w[4]) and float(w[4][:-2])>=3]
    cs=[rr/L for L,dl in LD for rr in radii if abs(dl-rr)<max(14,0.1*rr)]
    bestS=None
    sR=None
    for r in radii:
        for L in labs:
            s_=r/L;n=sum(1 for rr in radii if any(abs(rr/s_-LL)<0.03*LL for LL in labs))
            if sR is None or (n,r)>(sR[0],sR[2]): sR=(n,s_,r)
    if cs:
        for c0 in cs:
            n=sum(1 for c1 in cs if abs(c1-c0)<0.03*c0)
            if bestS is None or n>bestS[0]: bestS=(n,c0,0,0)
        bestS=(sum(1 for rr in radii if any(abs(rr/bestS[1]-LL)<0.03*LL for LL in labs)),float(np.median([c1 for c1 in cs if abs(c1-bestS[1])<0.03*bestS[1]])),0,0)
    else:
        for r in radii:
            for L in labs:
                s_=r/L;n=sum(1 for rr in radii if any(abs(rr/s_-LL)<0.03*LL for LL in labs))
                if bestS is None or (n,r,L)>(bestS[0],bestS[2],bestS[3]): bestS=(n,s_,r,L)
    # rotation from bearing labels
    offs=[]
    for w in W:
        mm=re.fullmatch(r'(\d{3})[^\d\s]?',w[4]) or re.fullmatch(r'R-(\d{3})',w[4])
        if mm and int(mm.group(1))>360: mm=None
        if not mm: continue
        x=(w[0]+w[2])/2-cx;y=(w[1]+w[3])/2-cy
        if math.hypot(x,y)<0.3*max(radii): continue
        ang=math.degrees(math.atan2(x,-y))%360;offs.append(((ang-int(mm.group(1))+180)%360)-180)
    rot=float(np.median(offs)) if offs else None
    return {'lat':lat,'lon':lon,'var':var,'cx':float(cx),'cy':float(cy),'s':bestS[1],'sR':sR[1] if sR else None,'nmatch':bestS[0],'others':others,'txt':txt,'cands':centers_in(txt),'nr':len(radii),'rmax':max(radii),'rot':rot,'nb':len(offs),'spread':float(np.std(offs)) if offs else None,'w':pg.rect.width,'h':pg.rect.height}
if __name__=='__main__':
    R={}
    for f in sorted(glob.glob('/home/claude/aipnew/x/AD2_Separate/*/*') ):
        if not re.search(r'MVA',f,re.I) or not f.endswith('.pdf'): continue
        ap=f.split('/')[-1][:4]
        try: R[ap]=analyze(f);R[ap]['f']=f
        except Exception as e: R[ap]={'err':repr(e),'f':f}
        r=R[ap];print(ap,{k:(round(v,2) if isinstance(v,float) else v) for k,v in r.items() if k!='f'})
    json.dump(R,open('fit.json','w'),indent=1)
