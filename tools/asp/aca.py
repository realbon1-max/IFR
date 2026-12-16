import json,re,sys,math
sys.path.insert(0,'/home/claude/work/asp')
from shape import *
PT=json.load(open('/home/claude/work/asp/aca/pts.json'))
OUT=[]
def D(s):
    a=[float(x) for x in re.findall(r'\d+(?:\.\d+)?',s)];return (a[0]+a[1]/60+a[2]/3600,a[3]+a[4]/60+a[5]/3600)
def seq(g,items):
    """items: point (lat,lon) or ('a',center,R) placed between two points -> polygon"""
    P0={};A={};i=0
    for it in items:
        if isinstance(it,tuple) and it and it[0]=='a': A[(i,i+1)]=(it[1],it[2],it[3] if len(it)>3 else False)
        else: i+=1;P0[i]=it
    if (i,i+1) in A: A[(i,1)]=A.pop((i,i+1))
    return ring(g,P0,A)
def add(k,name,u,geo,g,x='外周のみ（内部の高度区分は省略）・図から作図'):
    r=g.out(geo);assert r,k
    OUT.append({'k':name,'t':'ACA','u':u,'l':'','g':r,'x':x,'ap':k})
def pp(k,*ns): return [P(PT[k][str(n)]) for n in ns]
a=lambda c,r,maj=False:('a',c,r,maj)
# 百里
p=lambda *n:pp('RJAH',*n);g=G(AP('RJAH'))
add('RJAH','百里ACA','FL230',seq(g,p(11,10,23,36,35)+[a(AP('RJAH'),80)]+p(39)+[a(AP('RJAH'),80)]+p(41,40,30,31,19,17,15,5,3,2,1)+[a(AP('RJAK'),5)]),g)
# 関西
p=lambda *n:pp('RJBB',*n);g=G(AP('RJBB'))
add('RJBB','関西ACA','FL230',seq(g,p(1)+[a(P(PT['RJBB']['71']),23)]+p(8,11,10,14)+[a(NV('CBE'),50)]+p(13,56,55,54,53)+[a(P(PT['RJBB']['70']),48)]+p(52,51,41,40,36,35,34,33,32,31,30,18,16,15,9,3,2)+[a(NV('OYE'),20)]),g)
# 千歳
p=lambda *n:pp('RJCJ',*n);z=P(PT['RJCJ']['6']);g=G(z)
add('RJCC','千歳ACA','FL200',seq(g,p(18,21,20,7,1,5,4)+[a(z,52)]+p(12,11)+[a(z,49)]+p(10,15,14,19)),g)
# 札幌
g=G(AP('RJCO'));SPE=NV('SPE')
pts=[P(x) for x in '435029N/1411646E 434819N/1413604E 433624N/1415958E 432608N/1420835E 432200N/1415958E 431055N/1413659E 430911N/1413325E 425916N/1412018E 424739N/1411616E 424936N/1404824E 424829N/1403130E 431009N/1403947E'.split()]
add('RJCO','札幌ACA','11000',seq(g,[pts[0],a(SPE,40),pts[1],a(SPE,40),pts[2],a(SPE,40),pts[3]]+pts[4:7]+[a(AP('RJCO'),8)]+pts[7:]),g)
# 日高
p=lambda *n:pp('RJEC',*n);g=G(AP('RJEC'))
add('RJEC','日高ACA','FL180',seq(g,p(4,12,11,24)+[a(NV('TBE'),25.5)]+p(23,22,21,20,19,18,17,16,15,14)+[a(P(PT['RJEC']['13']),52)]+p(10,3,2)+[a(NV('SPE'),40)]+p(6,5)+[a(NV('AWE'),30)]),g)
# 福岡
p=lambda *n:pp('RJFF',*n);g=G(AP('RJFF'));P25=P(PT['RJFF']['25'])
add('RJFF','福岡ACA','FL180',seq(g,p(59)+[a(NV('DGC'),45)]+p(58,67,68,51,7,6,32,24,34,33,23,22)+[a(P25,25)]+p(21,20)+[a(P25,29)]+p(19,45,44,43,42,4)+[a(NV('AKE'),9.5)]+p(3)+[a(NV('AKE'),9.5)]+p(2,31,30,29,53,52,62,61)+[a(P(PT['RJFF']['69']),15)]+p(60)),g,x='外周のみ（内部の高度区分は省略）・図から作図（北東部の境界は目安）')
# 築城
p=lambda *n:pp('RJFZ',*n);g=G(AP('RJFZ'))
add('RJFZ','築城ACA','FL160',seq(g,p(12,11,19,24,15,18,17,36,35,34,27,23,22,10,9,8,26,31,30,5,3,13)),g)
# 鹿屋
C0=P('312121N/1305056E');E1=P('313317N/1315147E');g=G(C0);KGE=NV('KGE');MZE=NV('MZE')
lat=lambda d,m:g.side(g.pt((d+m/60,C0[1]-1)),g.pt((d+m/60,C0[1]+1)),'N')
def lonW(lon): return g.side(g.pt((C0[0]-1,lon)),g.pt((C0[0]+1,lon)),'W')
x20=g.pj.i(g.pt(KGE)[0]+20,0)[1];x5=g.pj.i(g.pt(MZE)[0]+5,0)[1]
kl=g.side(g.pt(KGE),g.pt(C0),'E')
left=g.circ(C0,50).intersection(g.sideP(C0,E1,'S',8,'N')).intersection(lat(30,50)).intersection(lonW(x20))
left=left.difference(kl.difference(lat(31,0)).buffer(0).intersection(g.side(g.pt((30,130.84)),g.pt((32,130.84)),'E')))
right=g.sideP(C0,E1,'S',5,'N').intersection(lat(31,0)).intersection(kl).intersection(lonW(x5))
add('RJFY','鹿屋ACA','6000',left.union(right),g)
# 中部
p=lambda *n:pp('RJGG',*n) if False else None
g=G(NV('KCC'));KCC=NV('KCC');CBE=NV('CBE');LHT=NV('LHT')
c1=D("35 29 55 136 08 56");c4=D("35 07 11 135 50 15");c10=D("34 56 33 135 47 35");c9=D("34 31 00 136 19 05");c8=D("34 14 57 136 06 47");c7=D("34 01 50 136 40 59");c6=D("34 23 33 137 09 30");c2=D("34 50 22 137 32 30")
poly=seq(g,[c1,c4,c10,c9,c8,a(CBE,50),c7,c6,c2,KCC])
add('RJGG','中部ACA','FL150',g.circ(KCC,40).union(poly).difference(g.circ(LHT,20)),g)
# 浜松
g=G(LHT)
def dest(c,b,d): return g.pj.i(*g.ray(c,b,d))
south=seq(g,[D("34 38 36 137 25 08"),D("34 38 46 137 46 14"),dest(LHT,95,30),a(LHT,30),D("34 30 35 138 14 35"),D("34 07 52 137 58 51"),D("33 53 49 137 04 26"),D("34 06 16 136 46 56"),D("34 23 33 137 09 30")])
add('RJNH','浜松ACA','',g.circ(LHT,20).union(south).difference(g.circ(KCC,40)).difference(g.circ(CBE,33)),g)
# ---- 図上の位置から作図するもの：図に書かれた点・無線施設で位置合わせ（相似変換）
import numpy as np
def pxmap(ctrl,scale=None):
    """ctrl: [((px,py),(lat,lon))] -> f(px,py)->(lat,lon). similarity fit (scale+rotation) in a local nm frame; 1 point needs scale px/NM (north up)"""
    c0=ctrl[0][1];gg=G(c0)
    if len(ctrl)==1:
        (px,py),ll=ctrl[0];x0,y0=gg.pt(ll);k=1/scale
        return lambda X,Y:gg.pj.i(x0+(X-px)*k,y0-(Y-py)*k)
    A=[];B=[]
    for (px,py),ll in ctrl:
        x,y=gg.pt(ll);u,v=px,-py
        A.append([u,-v,1,0]);B.append(x);A.append([v,u,0,1]);B.append(y)
    a_,b_,tx,ty=np.linalg.lstsq(np.array(A,float),np.array(B,float),rcond=None)[0]
    def f(X,Y):
        u,v=X,-Y;return gg.pj.i(a_*u-b_*v+tx,b_*u+a_*v+ty)
    f.err=[math.hypot(*(np.array(gg.pt(f(*p)))-np.array(gg.pt(ll)))) for p,ll in ctrl]
    return f
def pseq(f,g,items):
    out=[]
    for it in items:
        if isinstance(it,tuple) and it and it[0]=='a': out.append(it)
        else: out.append(f(*it))
    return seq(g,out)
# 明野
f=pxmap([((373,518),D("34 31 40 136 41 48")),((430,463),D("34 37 22 136 51 40")),((488,410),D("34 42 17 136 57 29")),((422,333),NV('CBE'))]);print('RJOE',[round(e,2) for e in f.err])
AKT=D("34 31 40 136 41 48");g=G(AKT)
add('RJOE','明野ACA','5000',pseq(f,g,[(290,345),a(AKT,20),(265,665),(405,745),(515,645),(565,597),a(LHT,20),(683,483),(660,445),(445,450),a(CBE,14)]),g)
# 岩国
c15=D("34 08 27 132 13 57");f=pxmap([((705,190),D("34 54 37 132 35 42")),((683,235),D("34 50 26 132 32 23")),((655,285),D("34 46 04 132 30 06")),((540,578),c15),((333,1000),D("33 13 13 131 42 12")),((378,335),NV('IME'))]);print('RJOI',[round(e,2) for e in f.err])
g=G(c15);MIT=f(133,280);C50=D("33 13 13 131 42 12")
add('RJOI','岩国ACA','FL230',pseq(f,g,[(225,308),(245,285),a(MIT,55),(540,160),a(MIT,55),(705,190),(683,235),(655,285),(580,415),(598,475),a(c15,15),(655,610),(665,610),(925,578),a(C50,50),(790,870),(505,925),(470,858),(495,745),(525,695),a(c15,15),(465,497),(368,507),(240,415)]),g)
# 三沢
f=pxmap([((215,445),NV('MRE')),((405,458),NV('MIS')),((425,512),NV('HVT')),((322,272),NV('OMT')),((553,745),NV('MQE')),((341,905),NV('HPE'))]);print('RJSM',[round(e,2) for e in f.err])
MIS=NV('MIS');MRE=NV('MRE');g=G(MIS)
add('RJSM','三沢ACA','FL200',pseq(f,g,[(318,210),(597,203),a(MIS,55),(670,622),(620,685),(595,685),(495,760),a(MIS,55),(232,720),(222,625),(237,447),(290,425),(300,415),a(MRE,18),(272,353)]),g)
# 新潟
GTC=NV('GTC');f=pxmap([((568,512),GTC)],scale=6.95);g=G(GTC)
add('RJSN','新潟ACA','FL140',pseq(f,g,[(372,252),a(GTC,50),(453,815),(548,672),(565,707),a(GTC,30),(755,605),(695,545),(780,522),a(GTC,30),(460,352)]),g)
# 松島
f=pxmap([((217,393),NV('YTE')),((483,380),NV('MXT')),((391,475),NV('SDE')),((395,440),AP('RJSU'))]);print('RJST',[round(e,2) for e in f.err])
MXT=NV('MXT');YTE=NV('YTE');g=G(MXT)
add('RJST','松島ACA','FL140',pseq(f,g,[(397,140),(750,140),a(MXT,55),(833,343),(655,560),(428,452),(360,450),(358,430),(315,405),a(YTE,15),(290,323)]),g)
# 小松
KMC=NV('KMC');f=pxmap([((503,650),KMC)],scale=7.58);g=G(KMC)
add('RJNK','小松ACA','FL230',pseq(f,g,[(600,300),(712,450),(650,500),('a',KMC,30,True),(325,775),(200,890),a(KMC,50)]),g)
# 仙台
g=G(NV('SDE'));SDE=NV('SDE');FKE=NV('FKE')
add('RJSS','仙台ACA','',seq(g,[D("38 19 23 140 39 55"),D("38 16 11 140 49 35"),a(AP('RJSU'),5),D("38 12 36 140 49 20"),D("38 12 16 141 01 20"),D("37 55 55 141 49 37"),D("37 47 15 141 40 05"),D("37 18 49 141 03 52"),a(SDE,50),D("37 19 27 140 42 07"),a(FKE,14),D("37 20 47 140 41 13"),D("37 27 37 140 43 58"),a(FKE,20),D("37 33 24 140 27 51"),D("38 09 11 140 27 51"),a(YTE,15)]),g)
# 宇都宮
uc=D("36 29 23 139 51 48");g=G(uc)
add('RJTU','宇都宮ACA','7000',seq(g,[D("36 57 25 139 39 00"),a(uc,30),D("36 58 35 139 59 31"),a(uc,30),D("36 41 05 140 26 05"),D("36 32 44 140 09 56"),a(uc,15),D("36 25 13 139 33 50"),D("36 28 09 139 39 00")]),g)
# 東京
p=lambda *n:pp('RJTT',*n);g=G(AP('RJTT'))
add('RJTT','東京ACA','FL240',seq(g,p(7)+[a(uc,15)]+p(6,42,47,55,54,48,20,19,17,16,5,4,3,2,15,14,58,57,56,59,8)),g)
# 横田
p=lambda *n:pp('RJTY',*n);g=G(AP('RJTY'))
add('RJTY','横田ACA','FL230',seq(g,p(1,6,9,22,21,20,19,17,12,11,10,5,4,3,2)),g)
# 徳島
p=lambda *n:pp('RJOS',*n);TSC=NV('TSC');g=G(TSC)
add('RJOS','徳島ACA','6000',seq(g,p(8,1,7,6,5,12,11,10,9)+[a(TSC,15)]),g)
# 美保
p=lambda *n:pp('RJOH',*n);YGE=NV('YGE');g=G(YGE)
add('RJOH','美保ACA','FL150',seq(g,p(7)+[a(YGE,34)]+p(6)+[a(YGE,34)]+p(12)+[a(NV('OIE'),15)]+p(10,11,9)+[a(YGE,25)]+p(5)+[a(YGE,25)]+p(1)+[a(YGE,25)]+p(2)),g)
# 広島
g=G(AP('RJOA'))
add('RJOA','広島ACA','FL150',seq(g,[P(x) for x in '345337N/1324559E 345336N/1330806E 344020N/1333422E 344000N/1333500E 342147N/1332738E 341050N/1332313E 340427N/1323503E 340638N/1323021E 341500N/1322300E 341727N/1322225E 342039N/1322429E 344255N/1323854E 344620N/1324137E 344924N/1324314E'.split()]),g)
# 白神
p=lambda *n:pp('RJSK',*n);HWE=NV('HWE');g=G(AP('RJSK'))
add('RJSK','白神ACA','FL180',seq(g,p(2)+[a(HWE,45)]+p(1,16,15,18,17,12,11,10,9,30,29,28,7,6,5,27,26)+[a(MIS,55)]+p(25,24,23,22,21,20,19,4,3)),g)
# 鹿児島
p=lambda *n:pp('RJFK',*n);g=G(AP('RJFK'))
add('RJFK','鹿児島ACA','FL200',seq(g,p(9)+[a(MZE,50)]+p(1)+[a(MZE,50)]+p(2,4,18,17)+[a(KGE,40)]+p(13,8,7,6,5,12,11,10)),g)
# 那覇
p=lambda *n:pp('ROAH',*n);NHC=NV('NHC');g=G(NHC)
add('ROAH','那覇ACA','FL250',seq(g,p(1,9,8,7,6,5)+[('a',NHC,60,True)]+p(13,12)+[a(NHC,50)]+p(11)+[('a',NV('KXC'),30,True)]+p(10)+[a(NHC,60)]+p(4,3,2)+[('a',NV('AME'),55,True)]),g,x='外周のみ（奄美側は上限FL200）・図から作図')
# 硫黄島
g=G(NV('IJT'));add('RJAW','硫黄島ACA','FL200',g.circ(NV('IJT'),55),g,x='')
json.dump(OUT,open('aca.json','w'),ensure_ascii=False);print(len(OUT))
