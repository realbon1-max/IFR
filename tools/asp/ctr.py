import sys,json;sys.path.insert(0,'/home/claude/work/asp')
from geo import *
OUT=[]
def add(k,t,u,geom,g,l='SFC',note=''):
    for ring in g.out(geom): pass
    rings=g.out(geom)
    assert rings,(k,u)
    OUT.append({'k':k,'t':t,'u':u,'l':l,'g':rings,**({'x':note} if note else {})})
C5=lambda g,k,r=5:g.circ(AP(k),r)
# --- 単純な円（ARP中心・半径5NM）: 管制圏 D
simpleC={'RJAW':'5000','RJCB':'3000','RJCH':'3000','RJCK':'3000','RJCM':'3000','RJCO':'4000','RJDM':'3000','RJFF':'3000','RJFK':'3000','RJFM':'3000','RJFN':'6000','RJFO':'3000','RJFS':'3000','RJFT':'3000','RJFU':'3000','RJGG':'3000','RJNH':'4000','RJNK':'6000','RJNT':'3000','RJOA':'4000','RJOB':'3000','RJOE':'2500','RJOF':'4000','RJOH':'3500','RJOK':'3000','RJOM':'3000','RJOO':'3000','RJOS':'5000','RJOT':'3000','RJOZ':'5000','RJSA':'4000','RJSH':'6000','RJSK':'3000','RJSM':'6000','RJSN':'3000','RJSO':'3000','RJST':'5000','RJTE':'2000','RJTT':'3000','RJTU':'4000','RJBB':'3000','ROIG':'3000','ROMY':'3000'}
for k,u in simpleC.items():
    g=G(AP(k));add(k,'CTR',u,C5(g,k),g)
simpleI={'RJAF':'5000','RJAN':'3000','RJAZ':'3000','RJBD':'3000','RJCN':'3000','RJCW':'3000','RJDB':'3000','RJDC':'3000','RJDT':'3000','RJEB':'3000','RJER':'3000','RJFC':'3000','RJFE':'3000','RJFG':'3000','RJKA':'3000','RJKB':'3000','RJKI':'3000','RJKN':'3000','RJNF':'3000','RJNO':'3000','RJNW':'4000','RJOC':'3000','RJOR':'3000','RJOW':'3000','RJSC':'3000','RJSF':'4000','RJSI':'3000','RJSR':'3000','RJSY':'3000','RJTH':'3000','RJTO':'3000','RJTQ':'3000','RORT':'3000','ROYN':'3000'}
for k,u in simpleI.items():
    g=G(AP(k));add(k,'IZ',u,C5(g,k),g)
# --- 形に条件があるもの
g=G(AP('RJAA'));add('RJAA','CTR','3000',C5(g,'RJAA').union(g.poly([P('354826N1401749E'),P('355054N1402341E'),P('355238N1402225E'),P('354957N1401647E')])),g)
g=G(AP('RJAH'));A,B=P('361553N/1402433E'),P('360600N/1402339E');Cc,D=P('360957N/1402401E'),P('360739N/1402935E');c=C5(g,'RJAH')
add('RJAH','CTR','3000',c.intersection(g.sideP(A,B,'W')),g)
add('RJAH','CTR','6000未満',c.intersection(g.sideP(A,B,'E')).intersection(g.sideP(Cc,D,'S')),g)
add('RJAH','CTR','6000',c.intersection(g.sideP(A,B,'E')).intersection(g.sideP(Cc,D,'N')),g)
g=G(AP('RJAK'));add('RJAK','CTR','3000未満',C5(g,'RJAK'),g)
# 神戸：弦(1)-(2)で分け、小さい側(minor arc側)が2000、大きい側が2500
g=G(AP('RJBE'));c=C5(g,'RJBE');a,b=P('344120N/1351756E'),P('344035N/1350815E');h1=c.intersection(g.sideP(a,b,'N'));h2=c.intersection(g.sideP(a,b,'S'))
sm,lg=(h1,h2) if h1.area<h2.area else (h2,h1);add('RJBE','CTR','2000',sm,g);add('RJBE','CTR','2500',lg,g)
# 旭川／大雪：両ARPの5NM円の交点を結ぶ線
g=G(AP('RJCA'));hp,_,_=g.radical('RJCA','RJEC');ca=C5(g,'RJCA').intersection(hp);add('RJCA','CTR','3000',ca,g)
add('RJEC','CTR','4000',C5(g,'RJEC').difference(ca),g)
# 千歳（RJCJ）と新千歳（RJCC）
g=G(AP('RJCC'));cj=C5(g,'RJCJ');add('RJCJ','CTR','6000',cj,g);add('RJCC','CTR','3000',C5(g,'RJCC').difference(cj),g)
g=G(AP('RJCT'));add('RJCT','CTR','1500',C5(g,'RJCT').difference(C5(g,'RJCB')),g)
# 芦屋：DGC–SUOH(SWE)を結ぶ線の北4NMの平行線
g=G(AP('RJFA'));c=C5(g,'RJFA');a,b=NV('DGC'),NV('SWE')
add('RJFA','CTR','6000',c.intersection(g.sideP(a,b,'N',4,'N')),g);add('RJFA','CTR','2000',c.intersection(g.sideP(a,b,'S',4,'N')),g)
# 築城：DGC–340446N/1320850Eを結ぶ線の南4NMの平行線
g=G(AP('RJFZ'));c=C5(g,'RJFZ');a,b=NV('DGC'),P('340446N/1320850E')
fzN=c.intersection(g.sideP(a,b,'N',4,'S'));fzS=c.intersection(g.sideP(a,b,'S',4,'S'))
add('RJFZ','CTR','4000',fzN,g);add('RJFZ','CTR','6000',fzS,g)
g=G(AP('RJFR'));add('RJFR','CTR','3000',C5(g,'RJFR').difference(C5(g,'RJFZ')),g)
# 鹿屋
g=G(AP('RJFY'));c=C5(g,'RJFY');sub=c.intersection(g.sideB(P('312121N/1305056E'),77,'S',5,'N')).intersection(g.sideP(NV('HKC'),NV('TGE'),'E',4,'E'))
add('RJFY','CTR','6000',sub,g);add('RJFY','CTR','5000',c.difference(sub),g)
# 名古屋・岐阜
g=G(AP('RJNA'));na=C5(g,'RJNA').union(g.poly([P('3515N13659E'),P('3511N13701E'),P('3509N13657E'),P('3513N13654E')]));add('RJNA','CTR','3000',na,g)
add('RJNG','CTR','6000',C5(g,'RJNG').difference(C5(g,'RJNA')),g)
# 静岡（情報圏）・静浜：34°46'02"N138°19'46"E を通る 104°/292° の線
g=G(AP('RJNY'));q=P("34°46'02\"N138°19'46\"E")
add('RJNY','CTR','6000',C5(g,'RJNY').intersection(g.sideB(q,292,'N')),g)
add('RJNS','IZ','3000',C5(g,'RJNS').intersection(g.sideB(q,292,'S')),g,note='浜松ACAを除く（ACAは表示していません）')
g=G(AP('RJOI'));add('RJOI','CTR','3000AGL未満',g.circ(P('340842N/1321449E'),5),g)
# 八尾
g=G(AP('RJOY'));c=C5(g,'RJOY');c45=g.circ(P('344112N1353304E'),4.5)
add('RJOY','CTR','1300',c.intersection(c45),g);add('RJOY','CTR','2000',c.difference(c45),g)
# 仙台・霞目
g=G(AP('RJSS'));su=C5(g,'RJSU').intersection(g.sideB(AP('RJSU'),92+10/60,'N',1.7,'S'))
add('RJSU','CTR','5000',su,g);add('RJSS','CTR','3000',C5(g,'RJSS').difference(su),g)
# 厚木
g=G(AP('RJTA'));c=C5(g,'RJTA');w=c.intersection(g.sideB(AP('RJTA'),0,'W',1.7,'W')).intersection(g.sideB(AP('RJTA'),40,'W',3.6,'W'))
add('RJTA','CTR','6000',w,g,l='1700');add('RJTA','CTR','6000',c.difference(w),g)
# 立川・入間・横田
g=G(AP('RJTY'));hpJ,i1,i2=g.radical('RJTJ','RJTC');hpC,_,_=g.radical('RJTC','RJTJ')
yE=g.sideB(AP('RJTY'),171,'E',1,'E')
tj=C5(g,'RJTJ').intersection(yE).intersection(hpJ)
east=i1 if i1[0]>i2[0] else i2
tc=C5(g,'RJTC').intersection(yE).intersection(hpC).intersection(g.side(east,g.pt(P("35°38'N139°28'E")),'W'))
add('RJTJ','CTR','6000',tj,g);add('RJTC','CTR','3000',tc,g)
add('RJTY','CTR','3000AGL未満',C5(g,'RJTY').difference(tj).difference(tc),g)
# 木更津：054°10'／261°09'の折れ線の南側（北側の線ほど低い）
g=G(AP('RJTK'));c=C5(g,'RJTK')
s1=g.bent(P("35°25'47\"N139°49'29\"E"),54+10/60,261+9/60,'S');s2=g.bent(P("35°23'45\"N139°51'16\"E"),54+10/60,261+9/60,'S');s3=g.bent(P("35°22'32\"N139°52'21\"E"),54+10/60,261+9/60,'S')
add('RJTK','CTR','1000未満',c.intersection(s1).difference(s2),g);add('RJTK','CTR','1500未満',c.intersection(s2).difference(s3),g);add('RJTK','CTR','2000未満',c.intersection(s3),g)
# 下総
g=G(AP('RJTL'));c=C5(g,'RJTL');n=c.intersection(g.sideB(P('354700.91N/1401546.75E'),254,'N',3,'N'))
add('RJTL','CTR','3500',n,g);add('RJTL','CTR','2000',c.difference(n),g)
# 那覇・嘉手納・普天間
g=G(AP('ROAH'));fut=g.poly([P('261429N/1274125E'),P('261708N/1274519E'),P('261717N/1274551E'),P('261905N/1274912E'),P('261904N/1275047E'),P('261206N/1274508E')])
a1=C5(g,'ROAH').intersection(g.bent(P('261429N1274125E'),52+56/60,125+31/60,'W'))
mv=DB['ROAH']['mv'] or -5;nhc=NV('NHC')
a2=g.circ(nhc,19).intersection(g.sideB(nhc,15+mv,'W')).intersection(g.sideB(nhc,315+mv,'N')).difference(a1).difference(C5(g,'RODN'))
add('ROAH','CTR','2000未満',a1,g);add('ROAH','CTR','700未満',a2,g)
add('ROTM','CTR','2246未満',fut,g);add('RODN','CTR','3143未満',C5(g,'RODN').difference(fut),g)
g=G(AP('ROKJ'));add('ROKJ','IZ','3000',C5(g,'ROKJ').intersection(g.sideP(P('262714N1264754E'),P('261214N1264754E'),'W')),g)
g=G(AP('ROMD'));hp,_,_=g.radical('ROMD','RORK');add('ROMD','IZ','3000',C5(g,'ROMD').intersection(hp),g)
hp2,_,_=g.radical('RORK','ROMD');add('RORK','IZ','3000',C5(g,'RORK').intersection(hp2),g)
g=G(AP('RORS'));add('RORS','CTR','3000',C5(g,'RORS').difference(C5(g,'ROMY')),g)
g=G(AP('RORY'));add('RORY','IZ','3000',C5(g,'RORY').difference(g.circ(NV('NHC'),60)),g)
# --- ヘリポート（AD 3.16）
q=P('362605N/1385711E');g=G(q);c=g.circ(q,5);cut=g.sideB(q,350,'W').intersection(g.sideB(q,270,'N')).difference(g.circ(q,3))
add('RJTS','CTR','4000',c.difference(cut),g)
q=P('340019N1343735E');g=G(q);add('RJOP','CTR','3000',g.circ(q,5).difference(C5(g,'RJOS')),g)
q=P('353049N/1392337E');g=G(q);add('RJTR','CTR','1700AGL未満',g.circ(q,3).intersection(g.bent(P("35°30'N139°25'E"),360,220,'W')),g)
q=P('352926N/1352238E');g=G(q);add('RJBM','CTR','4000',g.circ(q,4),g)
json.dump(OUT,open('ctr.json','w'),ensure_ascii=False)
ks=sorted(set(o['k'] for o in OUT));print(len(OUT),'areas',len(ks),'aerodromes')
