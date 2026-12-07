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
src,repo=sys.argv[1],sys.argv[2]
latest={}
for f in glob.glob(src+'/*/*.pdf'):
    if not re.search(r'MVA',os.path.basename(f),re.I): continue
    ap=os.path.basename(f)[:4];d=os.path.basename(os.path.dirname(f)).split('__')[-1]
    if ap not in latest or d>latest[ap][0]: latest[ap]=(d,f)
out={}
for ap,(d,f) in sorted(latest.items()):
    doc=fitz.open(f);h=hashlib.md5(open(f,'rb').read()).hexdigest()[:4];files=[]
    os.makedirs(f'{repo}/charts/{ap}',exist_ok=True)
    for i,pg in enumerate(doc):
        pm=pg.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False);im=Image.frombytes('RGB',(pm.width,pm.height),pm.samples)
        fn=f'MVA_{h}-{i+1}.webp';im.save(f'{repo}/charts/{ap}/{fn}','WEBP',quality=82);files.append(fn)
    e={'f':files}
    try:
        g=analyze(f)
        good='err' not in g and g['nmatch']>=3 and g['rot'] is not None and g['nb']>=4 and g['var'] is not None
    except Exception as ex: good=False
    if good:
        # 検算：チャートに座標が書いてある点を、求めた位置合わせで置いてみて、近くに線の角があるか
        txt=doc[0].get_text();pts=re.findall(r'(\d{6}(?:\.\d+)?)N?\s*/?\s*\n?\s*(\d{7}(?:\.\d+)?)E?',txt)
        V=np.array([(q.x,q.y) for gg in doc[0].get_drawings() for it in gg['items'] if it[0]=='l' for q in it[1:3]] or [(0,0)])
        U=g['var']-g['rot'];ds=[]
        for la,lo in pts:
            la=int(la[:2])+int(la[2:4])/60+float(la[4:])/3600;lo=int(lo[:3])+int(lo[3:5])/60+float(lo[5:])/3600
            p1,l1,p2,l2=map(math.radians,[g['lat'],g['lon'],la,lo])
            dd=math.acos(min(1,math.sin(p1)*math.sin(p2)+math.cos(p1)*math.cos(p2)*math.cos(l2-l1)))*3440.065
            b=math.degrees(math.atan2(math.sin(l2-l1)*math.cos(p2),math.cos(p1)*math.sin(p2)-math.sin(p1)*math.cos(p2)*math.cos(l2-l1)))
            a=math.radians(b-U);x=g['cx']+dd*g['s']*math.sin(a);y=g['cy']-dd*g['s']*math.cos(a)
            ds.append(float(np.hypot(V[:,0]-x,V[:,1]-y).min()))
        if len(ds)>=3 and np.median(ds)>8: good=False;print(ap,'検算で不一致',round(float(np.median(ds)),1))
    if good:
        K=3;R=g['rmax']*1.08;cx,cy=g['cx'],g['cy']
        clip=fitz.Rect(cx-R,cy-R,cx+R,cy+R)&doc[0].rect
        pm=doc[0].get_pixmap(matrix=fitz.Matrix(K,K),clip=clip,alpha=False)
        gray=np.asarray(Image.frombytes('RGB',(pm.width,pm.height),pm.samples).convert('L'),dtype=np.float32)
        a=np.clip((235-gray)/180,0,1)  # 黒い線・文字ほど不透明
        # 円の外（凡例など）は消す
        yy,xx=np.mgrid[0:a.shape[0],0:a.shape[1]];ox=(cx-clip.x0)*K;oy=(cy-clip.y0)*K
        a[np.hypot(xx-ox,yy-oy)>R*K]=0
        A=Image.fromarray((a*255).astype(np.uint8));halo=A.filter(ImageFilter.MaxFilter(5))
        img=Image.new('RGBA',A.size,(0,0,0,0));img.paste(Image.new('RGBA',A.size,(0,0,0,200)),(0,0),halo)
        img.paste(Image.new('RGBA',A.size,(255,224,74,255)),(0,0),A)
        on=f'MVAO_{h}.webp';img.save(f'{repo}/charts/{ap}/{on}','WEBP',quality=85)
        e['o']={'f':on,'c':[round(g['lat'],6),round(g['lon'],6)],'x':round(ox,1),'y':round(oy,1),'s':round(g['s']*K,4),'u':round((g['var']-g['rot'])%360,2),'w':img.width,'h':img.height}
    out[ap]=e;print(ap,d,'overlay' if 'o' in e else '-',flush=True)
json.dump(out,open(f'{repo}/tools/mva/mva.json','w'),separators=(',',':'))
