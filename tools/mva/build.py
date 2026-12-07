# MVA（最低誘導高度）チャート：AD2の「Other Chart (MVA CHART)」PDFを
#  1) チャート画像（charts/<AP>/MVA_<hash>-<n>.webp）と
#  2) 地図に重ねる透明画像（charts/<AP>/MVAO_<hash>.webp：線と数字を黄色＋黒ふち）にし、
#  位置合わせ情報（中心の緯度経度・1NMあたりの画素・画像の上が向く真方位）を mva.json に書く。
# 使い方: python3 build.py <AD2_Separateのフォルダ> <ifrリポジトリ>
import sys,os,re,glob,json,hashlib,math,io,warnings;warnings.filterwarnings('ignore')
import fitz,numpy as np
from PIL import Image,ImageFilter
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from fit import analyze
from fit2 import analyze2,spans
src,repo=sys.argv[1],sys.argv[2]
latest={}
for f in glob.glob(src+'/*/*.pdf'):
    if not re.search(r'MVA',os.path.basename(f),re.I): continue
    ap=os.path.basename(f)[:4];d=os.path.basename(os.path.dirname(f)).split('__')[-1]
    if ap not in latest or d>latest[ap][0]: latest[ap]=(d,f)
def decide(f,g,doc,ap):
    G=None;how='';b=None
    var0=g.get('var') if 'err' not in g else None
    def plaus(u):  # MVAチャートは真北か磁北が上。そのどちらかに近い向きだけを認める
        cd=lambda x,y:abs((x-y+180)%360-180)
        return cd(u,0)<2.5 or (var0 is not None and cd(u,var0%360)<2.5)
    acc=lambda r,withA:bool(r) and ((r['n']>=5 and r['res']<3) or plaus(r['u'])) and ((r['n']>=3 and r['res']<3) or (r['n']>=5 and r['res']<4 and plaus(r['u'])) or (withA and r['n']>=2 and r['res']<5))
    b=None;bA=False
    for gv in ([g,dict(g,s=g['sR'])] if g.get('sR') and abs(g['sR']-g['s'])>0.03*g['s'] else [g]):
        try: bb_=analyze2(f,(gv['lat'],gv['lon']) if 'lat' in gv else None,gv if 'cx' in gv else None)
        except Exception: bb_=None
        if bb_ and (b is None or (acc(bb_,'cx' in g),bb_['n'],-bb_['res'])>(acc(b,bA),b['n'],-b['res'])): b=bb_;bA='cx' in g
    try:
        b2=analyze2(f,(g['lat'],g['lon']) if 'lat' in g else None,None)
        if b2 and (b is None or (acc(b2,False),b2['n'],-b2['res'])>(acc(b,bA),b['n'],-b['res'])): b=b2;bA=False
    except Exception: pass
    if acc(b,bA):
        # 区域の角の座標（黒丸）で合わせられた
        G={'lat':b['lat'],'lon':b['lon'],'cx':b['cx'],'cy':b['cy'],'s':b['s'],'u':b['u'],'R':max(b['rmax'],g.get('rmax',0) if 'err' not in g else 0)};how='座標点'
    elif 'err' not in g and g['nmatch']>=3 and g['rot'] is not None and g['nb']>=4 and g['var'] is not None and plaus((g['var']-g['rot'])%360):
        G={'lat':g['lat'],'lon':g['lon'],'cx':g['cx'],'cy':g['cy'],'s':g['s'],'u':(g['var']-g['rot'])%360,'R':g['rmax']};how='円と方位'
        # 検算：チャートに座標が書いてある点を置いてみて、近くに線の角があるか
        txt=doc[0].get_text();pts=re.findall(r'(\d{6}(?:\.\d+)?)N?\s*/?\s*\n?\s*(\d{7}(?:\.\d+)?)E?',txt)
        V=np.array([(q.x,q.y) for gg in doc[0].get_drawings() for it in gg['items'] if it[0]=='l' for q in it[1:3]] or [(0,0)])
        ds=[]
        for la,lo in pts:
            la=int(la[:2])+int(la[2:4])/60+float(la[4:])/3600;lo=int(lo[:3])+int(lo[3:5])/60+float(lo[5:])/3600
            p1,l1,p2,l2=map(math.radians,[G['lat'],G['lon'],la,lo])
            dd=math.acos(min(1,math.sin(p1)*math.sin(p2)+math.cos(p1)*math.cos(p2)*math.cos(l2-l1)))*3440.065
            bb=math.degrees(math.atan2(math.sin(l2-l1)*math.cos(p2),math.cos(p1)*math.sin(p2)-math.sin(p1)*math.cos(p2)*math.cos(l2-l1)))
            a=math.radians(bb-G['u']);x=G['cx']+dd*G['s']*math.sin(a);y=G['cy']-dd*G['s']*math.cos(a)
            ds.append(float(np.hypot(V[:,0]-x,V[:,1]-y).min()))
        if len(ds)>=3 and np.median(ds)>8: G=None;print(ap,'検算で不一致',round(float(np.median(ds)),1))
    if not G and 'err' not in g and g.get('s'):
        # 別の円の中心の座標が書いてあるとき（「*：302013N/1302957E RADIUS：10NM」）、その方向から向きを決める
        for m in re.finditer(r'(\d{6})N\s*/?\s*(\d{7})E\s*\)?\s*RADIUS\s*:?\s*(\d+(?:\.\d+)?)\s*NM',g['txt']):
            la=int(m.group(1)[:2])+int(m.group(1)[2:4])/60+int(m.group(1)[4:])/3600;lo=int(m.group(2)[:3])+int(m.group(2)[3:5])/60+int(m.group(2)[5:])/3600
            if abs(la-g['lat'])<1e-3 and abs(lo-g['lon'])<1e-3: continue
            rn=float(m.group(3))
            for ox_,oy_,orr in g['others']:
                if abs(orr/g['s']-rn)<0.08*rn:
                    from fit2 import en
                    ev=en(g['lat'],g['lon'],la,lo);a1=math.atan2(ev[0],ev[1]);a2=math.atan2(ox_-g['cx'],-(oy_-g['cy']))
                    dpx=math.hypot(ox_-g['cx'],oy_-g['cy']);dnm=math.hypot(*ev)
                    if abs(dpx/g['s']-dnm)<max(0.6,0.06*dnm):
                        t=math.degrees(math.atan2(math.sin(a2-a1),math.cos(a2-a1)));G={'lat':g['lat'],'lon':g['lon'],'cx':g['cx'],'cy':g['cy'],'s':g['s'],'u':(-t)%360,'R':g['rmax']};how='別の円の中心'
        if not G:
            # 円だけで区域の線がないチャートは、向きに意味がないので北を上にして重ねる
            pg0=doc[0];lines_in=sum(1 for gg in pg0.get_drawings() for it in gg['items'] if it[0]=='l' and math.hypot((it[1].x+it[2].x)/2-g['cx'],(it[1].y+it[2].y)/2-g['cy'])<g['rmax']*0.98 and math.hypot(it[1].x-it[2].x,it[1].y-it[2].y)>8)
            if lines_in<=2 and not g['others']: G={'lat':g['lat'],'lon':g['lon'],'cx':g['cx'],'cy':g['cy'],'s':g['s'],'u':0.0,'R':g['rmax']};how='円だけ'
    return G,how,b

out={}
for ap,(d,f) in sorted(latest.items()):
    doc=fitz.open(f);h=hashlib.md5(open(f,'rb').read()).hexdigest()[:4];files=[]
    os.makedirs(f'{repo}/charts/{ap}',exist_ok=True)
    for i,pg in enumerate(doc):
        pm=pg.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False);im=Image.frombytes('RGB',(pm.width,pm.height),pm.samples)
        fn=f'MVA_{h}-{i+1}.webp';im.save(f'{repo}/charts/{ap}/{fn}','WEBP',quality=82);files.append(fn)
    e={'f':files}
    try: g=analyze(f)
    except Exception: g={'err':'x'}
    G,how,b=decide(f,g,doc,ap)
    if not G:
        # 中心の候補（ARP・レーダーサイトなど）が複数書いてあるときは、ほかの候補でも試す
        for cen in (g.get('cands') or []):
            if 'lat' in g and abs(cen[0]-g['lat'])<1e-4 and abs(cen[1]-g['lon'])<1e-4: continue
            try: g2=analyze(f,cen)
            except Exception: continue
            G,how,b=decide(f,g2,doc,ap)
            if G: g=g2;print(ap,'中心を',cen,'にして合った');break
    if G and how=='座標点':
        # 座標点で合わせたときは、中心がページの外（遠くの基準点）のこともあるので、図の円の中心（なければ点の重心）に置き直す
        P0=(g['cx'],g['cy']) if ('cx' in g and 30<g['cx']<doc[0].rect.width-30 and 30<g['cy']<doc[0].rect.height-30) else None
        if P0 is None and b: P0=(b['pcx'],b['pcy'])
        if P0 and math.hypot(P0[0]-G['cx'],P0[1]-G['cy'])>1:
            dx=(P0[0]-G['cx'])/G['s'];dy=-(P0[1]-G['cy'])/G['s']   # 画面上の右・上（NM）
            ur=math.radians(G['u']);E_=dx*math.cos(ur)+dy*math.sin(ur);N_=-dx*math.sin(ur)+dy*math.cos(ur)
            la=G['lat']+N_/60;lo=G['lon']+E_/60/math.cos(math.radians(G['lat']))
            G.update(lat=la,lon=lo,cx=P0[0],cy=P0[1])
        G['R']=max(G['R'],b['pr'] if b else 0)
    if G:
        K=3;R=G['R']*1.08+6;cx,cy=G['cx'],G['cy']
        clip=fitz.Rect(cx-R,cy-R,cx+R,cy+R)&doc[0].rect
        pm=doc[0].get_pixmap(matrix=fitz.Matrix(K,K),clip=clip,alpha=False)
        gray=np.asarray(Image.frombytes('RGB',(pm.width,pm.height),pm.samples).convert('L'),dtype=np.float32)
        a=np.clip((235-gray)/180,0,1)  # 黒い線・文字ほど不透明
        yy,xx=np.mgrid[0:a.shape[0],0:a.shape[1]];ox=(cx-clip.x0)*K;oy=(cy-clip.y0)*K
        a[np.hypot(xx-ox,yy-oy)>R*K]=0  # 円の外（凡例など）は消す
        A_=Image.fromarray((a*255).astype(np.uint8))
        # 欄外の注記（「① 10000」など）を、区域の中の①の横に書き足す
        W=spans(doc[0]);notes={}
        for bb,t in W:
            m=re.match(r'^([\u2460-\u2473])\s*(\d{3,5})?$',t)
            if not m or math.hypot((bb[0]+bb[2])/2-cx,(bb[1]+bb[3])/2-cy)<=R: continue
            v=m.group(2)
            if not v:  # 「①」と「10000」が別の塊のとき：同じ行の右にある数字
                cand=[(b2[0]-bb[2],t2) for b2,t2 in W if re.fullmatch(r'\d{3,5}',t2) and abs((b2[1]+b2[3])/2-(bb[1]+bb[3])/2)<5 and 0<=b2[0]-bb[2]<60]
                if cand: v=min(cand)[1]
            if v: notes[m.group(1)]=v
        for k,(bb,t) in enumerate(W):
            if t in notes or (len(t)==1 and t in notes):
                pass
        from PIL import ImageDraw,ImageFont
        try: font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',int(11*K))
        except Exception: font=ImageFont.load_default()
        dA=ImageDraw.Draw(A_)
        for bb,t in W:
            c=t[:1]
            if c in notes and len(t)<=2:
                x=(bb[2]-clip.x0)*K+4;y=(bb[1]-clip.y0)*K-2
                if math.hypot((bb[0]+bb[2])/2-cx,(bb[1]+bb[3])/2-cy)<=R: dA.text((x,y),notes[c],fill=255,font=font)
        halo=A_.filter(ImageFilter.MaxFilter(5))
        img=Image.new('RGBA',A_.size,(0,0,0,0));img.paste(Image.new('RGBA',A_.size,(0,0,0,200)),(0,0),halo)
        img.paste(Image.new('RGBA',A_.size,(255,224,74,255)),(0,0),A_)
        on=f'MVAO_{h}.webp';img.save(f'{repo}/charts/{ap}/{on}','WEBP',quality=85)
        e['o']={'f':on,'c':[round(G['lat'],6),round(G['lon'],6)],'x':round(ox,1),'y':round(oy,1),'s':round(G['s']*K,4),'u':round(G['u'],2),'w':img.width,'h':img.height,'m':how,'r':round(float(b['res']),2) if how=='座標点' else None,'k':int(b['n']) if how=='座標点' else None}
        if notes: e['o']['n']=notes
    out[ap]=e;print(ap,d,('overlay:'+e['o']['m']+(' 注記'+str(e['o'].get('n')) if e['o'].get('n') else '')) if 'o' in e else '-',flush=True)
json.dump(out,open(f'{repo}/tools/mva/mva.json','w'),separators=(',',':'))
