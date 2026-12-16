import json,re,sys,math
sys.path.insert(0,'/home/claude/work/asp')
from shape import *
from r51 import pts
OUT=[]
def cfrom(a,b,r,near):
    """center of radius-r circle through a,b nearest to 'near' (lat/lon)"""
    g=G(a);A=g.pt(a);B=g.pt(b);N=g.pt(near)
    mx,my=(A[0]+B[0])/2,(A[1]+B[1])/2;d=math.hypot(B[0]-A[0],B[1]-A[1]);h=math.sqrt(max(r*r-(d/2)**2,0))
    ux,uy=-(B[1]-A[1])/d,(B[0]-A[0])/d
    c1=(mx+ux*h,my+uy*h);c2=(mx-ux*h,my-uy*h)
    c=min((c1,c2),key=lambda c:math.hypot(c[0]-N[0],c[1]-N[1]));return g.pj.i(*c)
def area(k,u,l,s,arcs={},sub=None,x=''):
    p=pts(s);P0={i+1:q for i,q in enumerate(p)};g=G(p[0]);geo=ring(g,P0,arcs)
    if sub: geo=geo.difference(ctr_geom(g,sub))
    o={'k':k,'t':'MIL','u':u,'l':l,'g':g.out(geo)}
    if x:o['x']=x
    OUT.append(o)
KCC=NV('KCC');LHT=NV('LHT')
area('自衛隊 Area 1','5000','SFC','364011N/1403548E 364011N/1410448E 370211N/1410848E')
area('自衛隊 Area 2','8000','SFC','375911N/1400748E 371211N/1400848E 375111N/1392748E')
area('自衛隊 Area 3','10000','SFC','371911N/1392948E 365611N/1395348E 364111N/1395148E 360911N/1384549E 362011N/1382449E',sub='RJTS')
area('自衛隊 Area 3','8000','SFC','364111N/1395148E 365611N/1395348E 364711N/1400348E')
# Area 4（番号は文中の点番号。順に結ぶ）
def a4(k,u,s,arcs,sub=None):
    area(k,u,'SFC',s,arcs,sub)
a4('自衛隊 Area 4','11000','350812N/1383449E 350620N/1374225E 350302N/1374113E 345612N/1374649E',{(2,3):(KCC,40,False)})
a4('自衛隊 Area 4','7000','345835N/1373858E 345519N/1374320E 345612N/1374649E 350302N/1374113E',{(4,1):(KCC,40,False)})
a4('自衛隊 Area 4','6000','350449N/1374155E 350354N/1373516E 345852N/1373908E',{(1,2):(LHT,20,False),(3,1):(KCC,40,False)})
a4('自衛隊 Area 4','6000','350912N/1385949E 350812N/1383449E 345612N/1374649E 345519N/1374320E 345412N/1374449E 345212N/1385949E',{},sub='RJNY')
a4('自衛隊 Area 4','4000','350354N/1373516E 350310N/1373250E 345835N/1373858E 345852N/1373908E',{(1,2):(LHT,20,False),(3,4):(KCC,40,False)})
area('自衛隊 Area 5','10000','SFC','355645N/1360614E 354308N/1361854E 353513N/1361154E 353611N/1353750E',{(2,3):(KCC,40,False)},x='一部の2NM円内は2000ft(AGL)以下を除く（未表示）')
area('自衛隊 Area 6','FL150','SFC','362011N/1350450E 360436N/1350258E 355511N/1343313E 355511N/1333950E 363156N/1333950E 362536N/1335148E 362011N/1335950E')
iw=cfrom(P('343256N/1315235E'),P('343615N/1315624E'),9,AP('RJOW'))
area('自衛隊 Area 7','11000','SFC','350611N/1323551E 342412N/1320751E 343256N/1315235E 343615N/1315624E 345722N/1321031E',{(3,4):(iw,9,False)})
area('自衛隊 Area 8','11000','SFC','340812N/1303951E 342011N/1303951E 344111N/1305251E 342112N/1312851E')
area('自衛隊 Area 8','3000','SFC','340612N/1303951E 340812N/1303951E 342112N/1312851E 342012N/1312951E 341512N/1312551E')
area('自衛隊 Area 9-1','9000','SFC','344322N/1312157E 343510N/1312844E 343455N/1312954E 342511N/1312142E 344111N/1305251E',{(1,2):(P('344352N/1313131E'),9,False)})
iw2=cfrom(P('343152N/1314401E'),P('343256N/1315235E'),9,AP('RJOW'))
area('自衛隊 Area 9-2','11000','SFC','343455N/1312954E 343152N/1314401E 343256N/1315235E 342412N/1320751E 341512N/1312551E 342012N/1312951E 342112N/1312851E 342511N/1312142E',{(2,3):(iw2,9,False)})
json.dump(OUT,open('r52.json','w'),ensure_ascii=False)
print(len(OUT),iw,iw2)
