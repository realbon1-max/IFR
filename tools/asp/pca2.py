import json,re,sys,math
sys.path.insert(0,'/home/claude/work/asp')
from shape import *
OUT=[];NOTE='図から作図'
def D(s):
    """36°01'17"N 140°08'38"E -> (lat,lon)"""
    a=[float(x) for x in re.findall(r'\d+',s)];return (a[0]+a[1]/60+a[2]/3600,a[3]+a[4]/60+a[5]/3600)
def add(k,u,l,geo,g,b=None,x=NOTE):
    r=g.out(geo);assert r,(k,u,l)
    o={'k':k,'t':'PCA','u':u,'l':l,'g':r,'x':x}
    if b:o['b']=b
    OUT.append(o)
def poly(g,pts): return g.poly(pts).buffer(0)
# ---------- 東京（羽田）
TT=dict((int(a),P(b)) for a,b in re.findall(r'\((\d+)\)\s*(\d{6}N/\d{7}E)',open('/home/claude/work/asp/pcachart/rjtt.txt').read()))
g=G(AP('RJTT'));C=g.circ(AP('RJTT'),5);T=lambda *n:poly(g,[TT[i] for i in n])
add('RJTT','4000','3000(含まず)',C,g,x='')
add('RJTT','4000','700',T(2,1,6,5,4,3).difference(C),g)
add('RJTT','5000','1000',T(1,11,14,13,12,4,5,6),g)
add('RJTT','6000','1500',T(11,17,20,19,18,12,13,14),g)
add('RJTT','6000','2000',T(17,23,26,25,24,18,19,20),g)
add('RJTT','6000','2500',T(23,29,34,33,32,31,30,24,25,26),g)
add('RJTT','6000','3000',T(33,37,41,40,39,38,30,31,32),g)
add('RJTT','6000','3500(含まず)',T(29,44,37,33,34),g)
add('RJTT','4000','700',T(7,10,9,8).difference(C),g)
add('RJTT','5000','1000',T(9,10,16,15),g)
add('RJTT','6000','1500',T(15,16,22,21),g)
add('RJTT','6000','2000',T(21,22,28,27),g)
add('RJTT','6000','2500',T(27,28,36,35),g)
add('RJTT','6000','3000',T(35,36,43,42),g)
n2='東京第二特別管制区（0600〜1000UTC）・図から作図'
add('RJTT','6000(含まず)','2000(含まず)',T(55,56,51,52),g,x=n2)
add('RJTT','4500(含まず)','1500(含まず)',T(52,51,54,49,53),g,x=n2)
add('RJTT','4000(含まず)','1000(含まず)',T(53,49,45,46,50),g,x=n2)
add('RJTT','4000(含まず)','700(含まず)',T(46,45,48,47).difference(C),g,x=n2)
# ---------- 成田
g=G(AP('RJAA'));C=g.circ(AP('RJAA'),5)
TL=D("36°01'17\"N 140°08'38\"E");T1=D("36°03'15\"N 140°12'47\"E");T2=D("36°03'17\"N 140°17'34\"E");TR=D("36°02'26\"N 140°21'13\"E")
E=D("35°57'33\"N 140°24'46\"E");SE=D("35°52'38\"N 140°22'25\"E");Q43=D("35°57'43\"N 140°18'43\"E");Q37=D("35°58'37\"N 140°20'38\"E")
Q50=D("35°59'50\"N 140°19'45\"E");A0=D("36°00'23\"N 140°17'23\"E");A1=D("35°57'05\"N 140°11'41\"E");L04=D("35°55'04\"N 140°13'08\"E")
Q21=D("35°55'21\"N 140°20'26\"E");Q19=D("35°53'19\"N 140°16'11\"E");Q09=D("35°52'09\"N 140°17'02\"E");L30=D("35°51'30\"N 140°15'39\"E");BL=D("35°49'57\"N 140°16'47\"E")
# 弧：T2・A0・A1 を通る円
def circ3(a,b,c):
    (x1,y1),(x2,y2),(x3,y3)=g.pt(a),g.pt(b),g.pt(c);d=2*(x1*(y2-y3)+x2*(y3-y1)+x3*(y1-y2))
    ux=((x1*x1+y1*y1)*(y2-y3)+(x2*x2+y2*y2)*(y3-y1)+(x3*x3+y3*y3)*(y1-y2))/d;uy=((x1*x1+y1*y1)*(x3-x2)+(x2*x2+y2*y2)*(x1-x3)+(x3*x3+y3*y3)*(x2-x1))/d
    return g.pj.i(ux,uy),math.hypot(x1-ux,y1-uy)
ac,ar=circ3(T2,A0,A1)
inner=ring(g,{1:A1,2:A0,3:Q50,4:Q37,5:L04},{(1,2):(ac,ar,False)})   # 2000の区域
add('RJAA','6000','2000',inner,g)
outer=ring(g,{1:TL,2:T1,3:T2,4:TR,5:E,6:SE,7:Q21,8:Q43,9:Q37,10:Q50,11:A0,12:A1},{(11,12):(ac,ar,False)})
add('RJAA','6000','3000',outer,g)
add('RJAA','6000','1500',poly(g,[L04,Q43,Q21,Q19,Q09,L30]),g)
add('RJAA','6000','700',poly(g,[Q19,Q21,SE,BL,L30,Q09]),g)
P1=D("35°40'55\"N 140°23'15\"E");P2=D("35°43'52\"N 140°28'45\"E");P3=D("35°37'24\"N 140°25'45\"E");P4=D("35°40'08\"N 140°31'28\"E")
P5=D("35°35'07\"N 140°27'23\"E");P6=D("35°37'51\"N 140°33'08\"E");P7=D("35°32'55\"N 140°28'58\"E");P8=D("35°35'39\"N 140°34'43\"E")
P9=D("35°28'49\"N 140°31'55\"E");P10=D("35°31'34\"N 140°37'39\"E")
add('RJAA','4000','700',poly(g,[P1,P2,P4,P3]).difference(C),g)
add('RJAA','5000','1500',poly(g,[P3,P4,P6,P5]),g)
add('RJAA','6000','2000',poly(g,[P5,P6,P8,P7]),g)
add('RJAA','6000','3000',poly(g,[P7,P8,P10,P9]),g)
# ---------- 千歳（ZYTを中心とする半径18NMの円を、AIPの点を結ぶ線で区切る）
z=NV('ZYT');g=G(z);C18=g.circ(z,18)
N1,N2,N3=P('430325N/1413459E'),P('430351N/1414107E'),P('430257N/1414810E');M1,M2=P('425635N/1413558E'),P('425708N/1414218E')
S1,S2=P('423442N/1413906E'),P('423519N/1414609E');S3,S4,S5=P('422752N/1414005E'),P('422836N/1414719E'),P('423048N/1415347E')
L1=g.sideP(N1,S3,'E');L2=g.sideP(N2,S4,'E');L3=g.sideP(N3,S5,'E')
strip=C18.intersection(L1).difference(L2)
add('RJCC','8000','4000',C18.intersection(L3),g)
add('RJCC','8000','1500',C18.intersection(L2).difference(L3),g,b=[['2000','1500'],['8000','3000']])
add('RJCC','8000','1000',strip.intersection(g.sideP(M1,M2,'N')),g)
add('RJCC','8000','1000',strip.intersection(g.sideP(S1,S2,'S')),g)
mid=strip.intersection(g.sideP(M1,M2,'S')).intersection(g.sideP(S1,S2,'N')).difference(g.circ(AP('RJCJ'),5)).difference(g.circ(AP('RJCC'),5))
add('RJCC','6000','700',mid,g,b=[['2000','700'],['6000','3000']])
# ---------- 仙台
s=NV('SDE');g=G(s)
add('RJSS','4000','700',ring(g,{1:P('381052N/1410032E'),2:P('381116N/1410422E'),3:P('380918N/1411013E'),4:P('375701N/1405954E'),5:P('380324N/1405541E')},{(3,4):(s,12,False),(5,1):(s,5,False)}),g)
# ---------- 三沢
p=[P(x) for x in '405910N/1410717E 405910N/1412047E 405310N/1412947E 405115N/1412947E 404910N/1412447E 404910N/1410717E'.split()];g=G(p[0])
add('RJSM','FL230','2000',poly(g,p),g,b=[['FL200','2000'],['FL230','FL200']],x='第二特別管制区（2000〜FL200）と第一特別管制区（FL200〜FL230）')
# ---------- 横田（クラスC・0600〜1000UTC）
p=[P(x) for x in '354743N/1394014E 354717N/1394047E 353945N/1393938E 354542N/1393523E 354728N/1393906E'.split()];g=G(p[0])
add('RJTY','5000','3000',poly(g,p),g,x='横田クラスC空域（0600〜1000UTC）')
# ---------- 福岡
a=AP('RJFF');g=G(a);F=lambda s:D(s)
p1=D("33°46'20\"N130°22'11\"E");p2=D("33°44'17\"N130°17'52\"E");p3=D("33°42'02\"N130°25'07\"E");p4=D("33°39'59\"N130°20'49\"E")
p5=D("33°41'04\"N130°25'46\"E");p6=D("33°39'02\"N130°21'29\"E");p7=D("33°40'03\"N130°26'28\"E");p8=D("33°37'57\"N130°22'13\"E")
add('RJFF','5000','900',poly(g,[p2,p1,p3,p4]),g)
add('RJFF','5000','800',ring(g,{1:p4,2:p3,3:p5,4:p6},{(3,4):(a,6,False)}),g)
add('RJFF','5000','700',ring(g,{1:p6,2:p5,3:p7,4:p8},{(1,2):(a,6,False),(3,4):(a,5,False)}),g)
# ---------- 鹿児島
a=AP('RJFK');g=G(a)
add('RJFK','5000','1500',ring(g,{1:P('314313N/1304349E'),2:P('314513N/1304753E'),3:P('314322N/1304908E'),4:P('314122N/1304504E')},{(1,2):(a,5,False)}),g)
add('RJFK','5000','1800',poly(g,[P('314122N/1304504E'),P('314322N/1304908E'),P('314138N/1305018E'),P('313938N/1304615E')]),g)
add('RJFK','5000','2300',poly(g,[P('313938N/1304615E'),P('314138N/1305018E'),P('313902N/1305204E'),P('313702N/1304800E')]),g)
# ---------- 宮崎
a=AP('RJFM');g=G(a)
add('RJFM','2700','700',poly(g,[D("31°56'04\"N131°31'12\"E"),D("31°57'06\"N131°43'52\"E"),D("31°51'06\"N131°44'30\"E"),D("31°50'04\"N131°31'58\"E")]).difference(g.circ(a,5)),g)
# ---------- 高松
a=AP('RJOT');g=G(a)
add('RJOT','4500','1000',ring(g,{1:P('341217N/1340657E'),2:P('341607N/1340531E'),3:P('341742N/1341147E'),4:P('341352N/1341313E')},{(1,2):(a,5,False)}),g)
add('RJOT','4500','2500',poly(g,[P('341742N/1341147E'),P('341911N/1341734E'),P('341521N/1341900E'),P('341352N/1341313E')]),g)
# ---------- 那覇（クラスB）：NHC中心。方位は磁方位（偏差5°W）
c=NV('NHC');g=G(c);mv=-5
def sector(b1,b2,r0,r1):
    pts=[g.ray(c,b,r1) for b in range(int(b1),int(b2)+1)]+[g.ray(c,b2,r1)]
    q=Polygon([g.pt(c)]+[g.ray(c,b1,r1)]+pts).buffer(0)
    return q.difference(g.circ(c,r0)) if r0 else q
R51=json.load(open('/home/claude/work/asp/r51.json'))
def rgeo(name):
    acc=None
    for o in R51:
        if o['k'].startswith(name):
            for r in o['g']:
                p=Polygon([g.pt(tuple(q)) for q in r]).buffer(0);acc=p if acc is None else acc.union(p)
    return acc
C30=g.circ(c,30).difference(rgeo('W-174 ')).difference(g.circ(P('262316N/1270613E'),2)).difference(rgeo('W-178 ')).difference(rgeo('W-178A'))
kad=ctr_geom(g,'RODN');fut=ctr_geom(g,'ROTM')
b50=50+mv;sw=0.8
strip=Polygon([g.ray(c,b50,0)]).buffer(0) if False else None
from shapely.geometry import LineString as LS
strip=LS([g.pt(c),g.ray(c,b50,31)]).buffer(sw,cap_style=2).difference(g.circ(c,0)).difference(kad).intersection(C30)
strip=strip.difference(g.circ(c,10))
sfc=sector(315+mv,375+mv,5,19)
s700=sector(175+mv,200+mv,5,20)
in1000=g.circ(c,5).union(sector(15+mv,175+mv,0,10)).difference(kad).difference(fut).difference(strip)
in1000=in1000.difference(sfc)
east=sector(b50,175+mv,0,31).intersection(C30).difference(g.circ(c,10)).difference(strip).difference(kad)
west=C30.difference(sfc).difference(s700).difference(in1000).difference(east).difference(strip).difference(kad).difference(fut)
nb='那覇特別管制区（クラスB）・図から作図'
add('ROAH','10000','SFC',sfc,g,x=nb);add('ROAH','10000','1000(含まず)',in1000,g,x=nb);add('ROAH','10000','700',s700,g,x=nb)
add('ROAH','10000','3143',kad.intersection(C30),g,x=nb);add('ROAH','10000','2246',fut,g,x=nb)
add('ROAH','10000','3000(含まず)',strip,g,x=nb+'（R050沿いの帯の幅は図からの目安）')
add('ROAH','10000','4000',east,g,x=nb);add('ROAH','10000','2000',west,g,x=nb)
json.dump(OUT,open('pca2.json','w'),ensure_ascii=False);print(len(OUT))
