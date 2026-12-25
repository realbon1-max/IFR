# AIRAC AMDT NR15/2026（2026-12-24 有効）の手入力分。run.sh のあと、HTML=… python3 db_20261224.py
import json,os
P=os.environ['HTML'];h=open(P,encoding='utf-8').read()
# 名前が変わった VOR の放射方位の点（仙台 VOR/DME の偏差 8°W→9°W。位置は同じ）
for a,b in (('SDE120007','SDE121007'),('SDE120010','SDE121010'),('SDE120/IXE024','SDE121/IXE024')):
    h=h.replace('"%s"'%a,'"%s"'%b)
def load(name):
    i=h.index('const '+name+'=')+len('const '+name+'=');o,e=json.JSONDecoder().raw_decode(h[i:]);return o
DB=load('DB');NAV=load('NAV');PLD=load('PLD');IAP=load('IAP');PCD=load('PCD');CVD=load('CVD')
EFF='2026-12-24'
def M(l,hf,vf,c): return {"l":l,"hf":hf,"vf":vf,"ok":1,"c":c}
def iac(ap,n): return next(x for x in DB[ap]['iac'] if x['n']==n)
def dms(la,lo):
    f=lambda s,n:int(s[:n])+int(s[n:n+2])/60+float(s[n+2:])/3600
    return [round(f(la,2),5),round(f(lo,3),5)]
def ren(o,mp):
    s=json.dumps(o,ensure_ascii=False)
    for a,b in mp.items(): s=s.replace('"%s"'%a,'"%s"'%b)
    return json.loads(s)
def tr(fx,name,tn=None): return [[],fx,None,None,None,1,None,name,[None]*len(fx),[0]*len(fx),tn]

# ---- ENR 4.3 位置通報点・ENR 4.1 無線施設
F=NAV['F']
new={'ANSES':('431412.87','1440523.46'),'DAGAL':('272316.07','1284715.02'),'ENLOL':('430815.43','1435615.92'),
     'MEENA':('430725.63','1435015.57'),'MUKTO':('430206.65','1434904.69'),'OBDAX':('322447.66','1301638.57'),
     'OGANI':('273339.69','1285429.28'),'OKODO':('273437.83','1285035.03'),'SAKAS':('430857.51','1440043.91'),
     'VELGO':('323140.41','1300451.60')}
for k,(la,lo) in new.items(): F[k]=dms(la,lo)+[0]
for k in ('DINGO','KANPO','ONAGA'): F.pop(k,None)
F['CVT']=dms('354335.44','1404758.00')+[F['CVT'][2]]
# ENR 3.5 直行経路の廃止：MVE–TCE、AWE–TCE30DME–KANPO–TCE
NAV['D']=[d for d in NAV['D'] if not (set(d[0])<= {'MVE','TCE'} and len(d[0])==2) and 'KANPO' not in d[0]]

# ---- RJCK 釧路：STAR の名前の変更、KANPO・ONAGA の廃止（ENLOL・ANSES）、進入の高度
A=DB['RJCK']
A['star']=[
 ["AKESI 1  IGAMO 1E  RUGMO 1E  RUNPA 1E - RNAV",1,[tr(["AKESI","ENLOL"],"AKESI 1 ARRIVAL"),tr(["IGAMO","RUNPA","MUKTO","ENLOL"],"IGAMO 1E ARRIVAL"),
   tr(["RUGMO","MEENA","ENLOL"],"RUGMO 1E ARRIVAL"),tr(["RUNPA","MUKTO","ENLOL"],"RUNPA 1E ARRIVAL")],
   ["AKESI 1 ARRIVAL","IGAMO 1E ARRIVAL","RUGMO 1E ARRIVAL","RUNPA 1E ARRIVAL"],
   {"AKESI":["+",10000,None],"RUGMO":["+",9000,None],"MUKTO":["+",7000,None],"MEENA":["+",7000,None],"ENLOL":["+",4500,None]}],
 ["CRANE 1 - RNAV",1,[tr(["CRANE","PIBAM"],"CRANE 1 ARRIVAL")],["CRANE 1 ARRIVAL"],{"PIBAM":["+",3800,None]}],
 ["IGAMO 1C  RUGMO 1C  RUNPA 1C - RNAV",1,[tr(["IGAMO","OBKAL","CRANE"],"IGAMO 1C ARRIVAL"),tr(["RUGMO","RUNPA","BESRU","CRANE"],"RUGMO 1C ARRIVAL"),
   tr(["RUNPA","BESRU","CRANE"],"RUNPA 1C ARRIVAL")],["IGAMO 1C ARRIVAL","RUGMO 1C ARRIVAL","RUNPA 1C ARRIVAL"],
   {"OBKAL":["+",7000,None],"BESRU":["+",7000,None],"RUGMO":["+",9000,None],"CRANE":["+",3600,None]}],
 ["LEKUP 1A  LEKUP 1N - RNAV",1,[tr(["LEKUP","OTGET","ANSES"],"LEKUP 1A ARRIVAL"),tr(["LEKUP","OMDUX","NOKKA"],"LEKUP 1N ARRIVAL")],
   ["LEKUP 1A ARRIVAL","LEKUP 1N ARRIVAL"],{"LEKUP":["+",3200,None],"ANSES":["+",3200,None],"OMDUX":["+",2900,None],"NOKKA":["+",1900,None]}]]
mp={'KANPO':'ENLOL','ONAGA':'ANSES'}
A['iac']=ren(A['iac'],mp);IAP['RJCK']=ren(IAP.get('RJCK',{}),mp)
# 従来型進入の図（CVD）：ONAGA は ANSES と同じ位置、KANPO は ENLOL（約0.4NM ずれる）
CVD['RJCK']=json.loads(json.dumps(CVD['RJCK']).replace('"ONAGA"','"ANSES"').replace('["KANPO", 43.13408, 143.93716','["ENLOL", 43.13762, 143.93776').replace('"KANPO"','"ENLOL"').replace('43.13408, 143.93716','43.13762, 143.93776'))
for q in CVD['RJCK'].values():
    for f in (q[0] or []):
        if isinstance(f,list) and f and f[0]=='ENLOL' and f[5]==7000: f[5]=4500   # KANPO の 7000 を引き継がない（ENLOL は 4500）
for x in A['iac']:
    if x.get('no'): x['no']=x['no'].replace('EGNAHC','').strip()
circ={"A":["730 (419)","1600"],"B":["770 (459)","1600"],"C":["770 (459)","2400"],"D":["870 (559)","3200"]}
x=iac('RJCK','ILS Z or LOC Z RWY17 (CAT III)')
x.update(eff=EFF,st='ok',r={"IAF":["ENLOL"],"IF":["ANSES"],"FAF":["AKANN"],"MAHF":["LEKUP"]},
 m=[M("CAT III","RVR","RVR",{k:["-","100"] for k in "ABCD"}),M("CAT I","DA(H)","RVR/CMV",{k:["523 (200)","550"] for k in "ABCD"}),
    M("LOC","MDA(H)","RVR/CMV",{"A":["590 (279)","800"],"B":["590 (279)","800"],"C":["590 (279)","800"],"D":["590 (279)","1200"]}),
    M("CIRCLING","MDA(H)","VIS",circ)],
 ma=["CK763","CK767","LEKUP"],mat=[None,"L",None],alts={"AKANN":2500,"ENLOL":4500,"ANSES":3200},maalt=3200,mha=[3200,4500],
 cp=["ENLOL","ANLAP","ANSES","LEKUP"],no="MINIMA with Missed APCH climb gradient of 2.5% are not established. Circling to EAST side of RWY only.")
x=iac('RJCK','ILS X RWY17 (CAT III)')
x.update(eff=EFF,st='ok',r={"IAF":["AKESI","ENLOL"],"IF":["CK765"],"FAF":["PONAP"],"MAHF":["LEKUP"]},
 m=[M("CAT III","RVR","RVR",{k:["-","100"] for k in "ABCD"}),M("CAT I","DA(H)","RVR/CMV",{k:["523 (200)","550"] for k in "ABCD"}),M("CIRCLING","MDA(H)","VIS",circ)],
 ma=["CK763","CK767","LEKUP"],mat=[None,"L",None],alts={"AKESI":10000,"VAVLO":4500,"ENLOL":4500,"SAKAS":3000,"CK765":2500,"PONAP":1600},maalt=3200,mha=[4500,4500,3200],
 cp=["AKESI","VAVLO","CK764","ENLOL","SAKAS","CK765","CK766","PONAP","LEKUP"],no="MINIMA with Missed APCH climb gradient of 2.5% are not established. Circling to EAST side of RWY only.")
x=iac('RJCK','RNP X RWY17');x.update(eff=EFF,alts={"ENLOL":4500,"ANSES":3200,"RIRMU":2000},mha=[3200,4500])
x=iac('RJCK','RNP RWY35');x.update(eff=EFF,alts={"CRANE":3600,"NOKKA":1900,"NONNO":1900})
for n in ('VOR RWY35','RNP Y RWY17(AR)','RNP Z RWY17(AR)'): iac('RJCK',n)['eff']=EFF
PCD['RJCK'].pop('EGNAHC',None)

# ---- RJKB 沖永良部：SID を1枚ずつに、STAR の名前の変更（DINGO・GOMES → OKODO・OGANI・DAGAL）、RNP Z／Y RWY04
A=DB['RJKB']
old=next(s for s in A['sid'] if s[0]=='NEORI  AZEFU  SONNA  YUNTA-RNAV')
A['sid']=[s for s in A['sid'] if s is not old]
for key,nm in (('NEORI-RNAV','NEORI TWO DEPARTURE'),('AZEFU-RNAV','AZEFU FOUR DEPARTURE'),('SONNA-RNAV','SONNA TWO DEPARTURE'),('YUNTA-RNAV','YUNTA TWO DEPARTURE')):
    A['sid'].append([key,1,[e for e in old[2] if e[7]==nm],[nm],{}])
A['sid'].sort(key=lambda s:s[0])
A['star']=[
 ["HACHA 1D  PINNE 1D-RNAV",1,[tr(["HACHA","OKODO","DAGAL"],"HACHA 1D ARRIVAL"),tr(["PINNE","OGANI","DAGAL"],"PINNE 1D ARRIVAL")],
   ["HACHA 1D ARRIVAL","PINNE 1D ARRIVAL"],{"OKODO":["+",3000,None],"OGANI":["+",3000,None],"DAGAL":["+",2000,None]}],
 ["HACHA 1L  HACHA 1P  PINNE 1L  PINNE 1P-RNAV",1,[tr(["HACHA","LILLY"],"HACHA 1L ARRIVAL"),tr(["HACHA","WOODS","PAULO"],"HACHA 1P ARRIVAL"),
   tr(["PINNE","LILLY"],"PINNE 1L ARRIVAL"),tr(["PINNE","WOODS","PAULO"],"PINNE 1P ARRIVAL")],
   ["HACHA 1L ARRIVAL","HACHA 1P ARRIVAL","PINNE 1L ARRIVAL","PINNE 1P ARRIVAL"],{"LILLY":["+",3000,None],"WOODS":["+",3300,None],"PAULO":["+",2000,None]}]]
x=iac('RJKB','RNP RWY04');z=json.loads(json.dumps(x))
x.update(n='RNP Z RWY04',eff=EFF,m=[m for m in x['m'] if m['l']!='LPV'],mha=[2000,3000],cp=["REKIT","GOMES","UJIJI","KEVUB","DAGAL"],
 r={"IAF":["UJIJI","KEVUB","DAGAL"],"IF":["KB452"],"FAF":["REKIT"],"MAPt":["RW04"],"MAHF":["DAGAL"]},alts={"REKIT":1200,"KB452":1800,"UJIJI":3000,"KEVUB":3000,"DAGAL":2000},
 ma=["KB453","DAGAL"],mat=[None,"R"],maalt=2000,mapl=[[27.42658,128.7017],[27.46808,128.73329],[27.38781,128.7875]])
y=dict(n='RNP Y RWY04 (LPV ONLY)',t=["RNP"],rw="04",ar=0,c2=0,hi=0,st='ok',eff=EFF,
 m=[M("LPV","DA(H)","CMV",{"A":["366(267)","1500"],"B":["376(277)","1500"],"C":["386(287)","1600"],"D":["-","-"]}),
    M("CIRCLING","MDA(H)","VIS",{"A":["500(412)","1600"],"B":["540(452)","1600"],"C":["540(452)","2400"],"D":["-","-"]})],
 fl=None,r={"IAF":["DAGAL"],"IF":["KB455"],"FAF":["REKIT"],"MAPt":["RW04"],"MAHF":["DAGAL"]},alts={"DAGAL":2000,"KB455":1200,"KB454":1200,"REKIT":1200},
 ma=["KB453","DAGAL"],mat=[None,"R"],maalt=2000,mha=[2000],cp=["DAGAL","KB455","KB454","REKIT"],mapl=[[27.42658,128.7017],[27.46808,128.73329],[27.38781,128.7875]],
 no="RF required. MINIMA with Missed APCH climb gradient of 2.5% are not established. Circling to EAST side of RWY only.")
A['iac'].append(y);A['iac'].sort(key=lambda q:q['n'])
for n in ('RNP RWY22','VOR RWY04','VOR RWY22'): iac('RJKB',n)['eff']=EFF
for e in PLD['RJKB']:
    if e[0]=='STAR' and e[1].startswith('HACHA 1D'):
        for s in e[2]:
            if s[2] and s[2][0][1]=='PINNE': s[0]='PINNE 1D ARRIVAL'
    if e[0]=='SID' and e[1]=='YUNTA-RNAV':
        for s in e[2]:
            if s[1]=='' and s[2] and s[2][0][0]=='VA': s[1]='RWY22'

# ---- RJDA 天草：RNP X（LP のみ）を廃止し、RNP Y RWY13／31 を設定
A=DB['RJDA']
A['iac']=[q for q in A['iac'] if 'LP ONLY' not in q['n']]
for k in list(IAP.get('RJDA',{})):
    if 'LP ONLY' in k: IAP['RJDA'].pop(k)
ao="APPROVED OPERATORS ONLY. MINIMA with Missed APCH climb gradient of 2.5% are not established. Circling to NORTH side of RWY only."
na={"C":["-","-"],"D":["-","-"]}
A['iac'].append(dict(n='RNP Y RWY13',t=["RNP"],rw="13",ar=0,c2=0,hi=0,st='ok',eff=EFF,
 m=[M("LPV","DA(H)","CMV",{"A":["863(533)","1500"],"B":["863(533)","1500"],**na}),M("LNAV","MDA(H)","CMV",{"A":["1240(910)","1500"],"B":["1240(910)","1500"],**na}),
    M("CIRCLING","MDA(H)","VIS",{"A":["1240(900)","1600"],"B":["1240(900)","1600"],**na})],
 fl=None,r={"IAF":["TSUJI"],"IF":["SAKIZ"],"FAF":["VELGO"],"MAPt":["RW13"],"MAHF":["FUGEN"]},alts={"TSUJI":2400,"SAKIZ":1800,"VELGO":1800},
 ma=["DZ350","FUGEN"],mat=[None,"L"],maalt=4000,mha=[4000],cp=["TSUJI","ITUWA","SAKIZ","VELGO","FUGEN"],no=ao))
A['iac'].append(dict(n='RNP Y RWY31',t=["RNP"],rw="31",ar=0,c2=0,hi=0,st='ok',eff=EFF,
 m=[M("LPV","DA(H)","CMV",{"A":["697(367)","1500"],"B":["697(367)","1500"],**na}),M("LNAV","MDA(H)","CMV",{"A":["1180(850)","1500"],"B":["1180(850)","1500"],**na}),
    M("CIRCLING","MDA(H)","VIS",{"A":["1180(840)","1600"],"B":["1180(840)","1600"],**na})],
 fl=10.3,r={"IAF":["IRUKA"],"IF":["DATEK"],"FAF":["OBDAX"],"MAPt":["DZ152"],"MAHF":["IRUKA"]},alts={"IRUKA":4000,"DATEK":3100,"OBDAX":2600},
 ma=["DZ153","IRUKA"],mat=[None,"R"],maalt=4000,mha=[4000],cp=["IRUKA","DATEK","OBDAX","DZ150"],no=ao))
A['iac'].sort(key=lambda q:q['n'])
for n in ('RNP Z RWY13','RNP Z RWY31','VOR RWY31'): iac('RJDA',n)['eff']=EFF

# ---- 地図の線の元（CVD）：天草 RNP Y、沖永良部 RNP Z／Y RWY04
C=CVD['RJDA']
y13=json.loads(json.dumps(C.pop('RNP X RWY13 (LP ONLY)')).replace('["MIZKA", "FAF", 32.52758, 130.08153','["VELGO", "FAF", 32.52789, 130.081').replace('["MIZKA", 32.52758, 130.08153','["VELGO", 32.52789, 130.081'))
C['RNP Y RWY13']=y13
y31=C.pop('RNP X RWY31 (LP ONLY)')
P_=lambda n,la,lo:dms(la,lo)
iru=dms('322736.48','1302715.00');dat=dms('322256.04','1301949.13');obd=dms('322447.66','1301638.57');d150=dms('322653.19','1301303.94');d152=dms('322817.10','1301040.29');d153=dms('323106.88','1300549.18')
C['RNP Y RWY31']=[[["IRUKA","IAF"]+iru+["",4000],["DATEK","IF"]+dat+["",3100],["OBDAX","FAF"]+obd+["",2600],["DZ152","MAPt"]+d152+["",None]],
  [d152,d153,iru],["IRUKA",y31[2][1],"R"],312,None,[],
  [["IRUKA"]+iru+["IAF"],["DATEK"]+dat+["IF"],["OBDAX"]+obd+["FAF"],["DZ150"]+d150+[""],["DZ152"]+d152+["MAPt"],["DZ153"]+d153+[""]]]
C=CVD['RJKB']
z=C.pop('RNP RWY04');dag=[27.38781,128.7875]
z[0]=z[0]+[["DAGAL","IAF"]+dag+["",2000]];z[1]=[[27.42658,128.7017],[27.46808,128.73329],dag];z[2]=["DAGAL",244,"L"];z[6]=z[6]+[["DAGAL"]+dag+["IAF"]]
C['RNP Z RWY04']=z
k455=dms('271907.18','1284405.57') if False else [27.31866,128.73488];k454=[27.36649,128.65599];rek=[27.3809,128.66696];rw=[27.42658,128.7017];k453=[27.46808,128.73329]
C['RNP Y RWY04 (LPV ONLY)']=[[["DAGAL","IAF"]+dag+["",2000],["KB455","IF"]+k455+["",1200],["REKIT","FAF"]+rek+["",1200],["RW04","MAPt"]+rw+["",None]],
  [rw,k453,dag],["DAGAL",244,"L"],40,None,[],
  [["DAGAL"]+dag+["IAF"],["KB455"]+k455+["IF"],["KB454"]+k454+[""],["REKIT"]+rek+["FAF"],["RW04"]+rw+["MAPt"],["KB453"]+k453+[""]]]

# ---- RJSS 仙台：VOR/DME の偏差 9°W に伴う方位（SID の名前、待機・放射方位）
A=DB['RJSS']
A['sid']=ren(A['sid'],{'IWAKI EIGHT DEPARTURE':'IWAKI NINE DEPARTURE','SENDAI REVERSAL SIX DEPARTURE':'SENDAI REVERSAL SEVEN DEPARTURE'})
x=iac('RJSS','VOR RWY27');x.update(eff=EFF,deg=[180,124,108,304,266,270,90,360],btc=[108,266])
x=iac('RJSS','VOR RWY30');x.update(eff=EFF,deg=[180,270,124,304,90,360,311],btc=[154,311])
x=iac('RJSS','ILS Y or LOC Y RWY27');x.update(eff=EFF,deg=[d for d in x['deg'] if d!=140]+[124,304])

# ---- RJST 松島：SENDAI TRANSITION（SDE R358）、RJAH 百里：CHOSHI TRANSITION の方位（データの変更なし）

# 全空港：回転した「CHANGE」の文字が逆さに読まれて備考に入っていたもの（EGNAHC）を消す
import re
for ap,A_ in DB.items():
    for q in A_.get('iac',[]):
        if q.get('no') and 'EGNAHC' in q['no']:
            t=re.sub(r'\s*EGNAHC\s*',' ',q['no']).strip()
            if t: q['no']=t
            else: q.pop('no')
for ap in PCD: PCD[ap].pop('EGNAHC',None)
def dropE(o):
    if isinstance(o,list): return [dropE(v) for v in o if not (isinstance(v,list) and v and v[0]=='EGNAHC')]
    if isinstance(o,dict): return {k:dropE(v) for k,v in o.items()}
    return o
CVD=dropE(CVD)
def put(name,obj):
    global h
    i=h.index('const '+name+'=')+len('const '+name+'=');o,e=json.JSONDecoder().raw_decode(h[i:])
    h=h[:i]+json.dumps(obj,ensure_ascii=False,separators=(',',':'))+h[i+e:]
for n,o in (('DB',DB),('NAV',NAV),('PLD',PLD),('IAP',IAP),('PCD',PCD),('CVD',CVD)): put(n,o)
open(P,'w',encoding='utf-8').write(h);print('ok')
