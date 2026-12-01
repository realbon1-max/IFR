import json,sys
sys.path.insert(0,'.')
import os
P=os.environ['HTML']
h=open(P,encoding='utf-8').read()
def load(name):
    i=h.index('const '+name+'=')+len('const '+name+'=')
    o,e=json.JSONDecoder().raw_decode(h[i:]);return o
DB=load('DB');NAV=load('NAV');PLD=load('PLD');IAP=load('IAP');PCD=load('PCD')
def M(l,hf,vf,c): return {"l":l,"hf":hf,"vf":vf,"ok":1,"c":c}
def iac(ap,n): return next(x for x in DB[ap]['iac'] if x['n']==n)
EFF='2026-11-26'
# ---- RJOO
A=DB['RJOO']
A['sid']=[s for s in A['sid'] if s[0] not in ('TIGER','RNAV TRANSITION1','RNAV TRANSITION2')]
dn="DANSU ONE DEPARTURE"
A['sid'].append(["DANSU",0,[
 [["32R","32L"],["DANSU"],500,None,"L",0,None,dn,["L"]],
 [["14R","14L"],["DANSU"],500,None,"R",0,None,dn,["R"]],
 [[],["DANSU","SUMAR","KTE"],None,None,None,1,None,dn],
 [[],["DANSU","ASAGI"],None,None,None,1,None,dn],
 [[],["DANSU","ASAGI","TOZAN"],None,None,None,1,None,dn],
 [[],["DANSU","BUMER"],None,None,None,1,None,dn]],[dn],
 {"DANSU":["+",6000,None],"SUMAR":["+",9000,None]}])
def tr(fx,nm): return [[],fx,None,None,None,1,None,None,[None]*len(fx),[0]*len(fx),nm]
A['sid'].append(["RNAV TRANSITION",1,[
 tr(["PANAS","BYODO","REVOL","KMC"],"KOMAZ"),tr(["MINAC","GUJYO"],"GUJYO"),tr(["ASUKA","SHTLE"],"SHTLE"),
 tr(["DANSU","MAIKO"],"MAIKO"),tr(["DANSU","MAIKO","AWAJI"],"AWAJI"),tr(["DANSU","SUMAR","AYAME"],"AYAME"),
 tr(["DANSU","SUMAR","AYAME","SETOH","SOUJA"],"SOUJA"),tr(["DANSU","SUMAR","AYAME","SETOH","ONOPA","WASYU"],"WASYU")],[],
 {"BYODO":["+",6000,None],"REVOL":["+",11000,None],"GUJYO":["+",20000,None]}])
A['sid'].sort(key=lambda s:s[0])
st=A['star'][0]
for e in st[2]:
    if e[7]=='ROKKO 1 ARRIVAL': fx=["ROKKO","KAMEO","VEGMO","ABENO","IKOMA"]
    elif e[7]=='IZUMI 1R ARRIVAL': fx=["IZUMI","LIKBA","IKOMA"]
    else: continue
    e[1]=fx;e[8]=[None]*len(fx);e[9]=[0]*len(fx)
x=iac('RJOO','ILS RWY32L');x['deg']=[323 if d==322 else d for d in x['deg']];x['eff']=EFF
x=iac('RJOO','LOC RWY32L');x['deg']=[323 if d==322 else d for d in x.get('deg') or []] or x.get('deg');x['eff']=EFF
ren={'KOSAK':'LEDIG','UMEDA':'NILEK','GAMBA':'NUMDA'}
for n in ('RNP RWY32L','RNP RWY32R'):
    x=iac('RJOO',n);s=json.dumps(x)
    for a,b in ren.items(): s=s.replace('"%s"'%a,'"%s"'%b)
    y=json.loads(s);x.clear();x.update(y);x['eff']=EFF
    x['alts']['NUMDA']=3500
    if n=='RNP RWY32L': x['alts']['LEDIG']=3000
    for k in ('IAF','IF','FAF'):
        x['r'][k]=list(dict.fromkeys(x['r'][k]))
x=iac('RJOO','RNP RWY32L');x['alts']['NILEK']=x['alts'].pop('NILEK',1678)
s=json.dumps(IAP['RJOO']['RNP RWY32L']).replace('"UMEDA"','"NILEK"').replace('"KOSAK"','"LEDIG"');IAP['RJOO']['RNP RWY32L']=json.loads(s)
# ---- RJSR
A=DB['RJSR']
A['sid']=[s for s in A['sid'] if s[0]!='LAGOON']
x=iac('RJSR','ILS Y or LOC Y RWY11');x['n']='ILS Y or LOC RWY11';x['eff']=EFF
x=iac('RJSR','ILS Z or LOC Z RWY11');x['n']='ILS Z RWY11';x['t']=['ILS'];x['m']=[m for m in x['m'] if m['l']!='LOC'];x['eff']=EFF
I=IAP['RJSR'];I['ILS Y or LOC RWY11']=I.pop('ILS Y or LOC Y RWY11');I['ILS Z RWY11']=I.pop('ILS Z or LOC Z RWY11')
fx=["BONJI","TEBAR","NOSSY"]
A['star']=[["BONJI-RNAV",1,[[[],fx,None,None,None,1,None,"BONJI 1 ARRIVAL",[None]*3,[0]*3,None]],["BONJI 1 ARRIVAL"],{"BONJI":["+",6000,None],"NOSSY":["+",4000,None]}]]
for e in PLD['RJSR']:
    if e[0]=='STAR' and e[1]=='': e[1]='BONJI-RNAV'
# ---- ROMD
A=DB['ROMD']
A['sid']=[s for s in A['sid'] if s[0]!='TOPAT  MINAMIDAITO']
pn="POKOL ONE DEPARTURE"
A['sid'].append(["POKOL",0,[[["02"],["POKOL"],600,None,"L",0,None,pn,["L"]],[["20"],["POKOL"],600,None,"R",0,None,pn,["R"]]],[pn],{"POKOL":["+",3000,None]}])
for e in PLD['ROMD']:
    pass
for x in A['iac']+DB['RORK']['iac']:
    s=json.dumps(x).replace('"WHALE"','"POKOL"');y=json.loads(s);x.clear();x.update(y)
for ap in ('ROMD',):
    for k,v in IAP.get(ap,{}).items():
        IAP[ap][k]=json.loads(json.dumps(v).replace('"WHALE"','"POKOL"'))
circ={"A":["600 (442)","1600"],"B":["610 (452)","1600"],"C":["620 (462)","2400"],"D":["-","-"]}
x=iac('ROMD','RNP Y RWY02');x.update(eff=EFF,st='ok',r={"IAF":["POKOL","SHIGE"],"IF":["KOHJO"],"FAF":["JYUGO"],"MAPt":["RW02"],"MAHF":["MDE"]},
 m=[M("LNAV/VNAV","DA(H)","CMV",{"A":["550 (383)","1500"],"B":["550 (383)","1500"],"C":["550 (383)","1800"],"D":["-","-"]}),
    M("LNAV","MDA(H)","CMV",{"A":["550 (392)","1500"],"B":["550 (392)","1500"],"C":["550 (392)","1800"],"D":["-","-"]}),
    M("CIRCLING","MDA(H)","VIS",circ)],ma=["MD251","MDE"],mat=[None,"L"],maalt=2000)
x['cp']=["POKOL","SHIGE","KOHJO","JYUGO","MDE"]
x=iac('ROMD','RNP Y RWY20');x.update(eff=EFF,st='ok',r={"IAF":["POKOL","MD055"],"IF":["GATAN"],"FAF":["GOTON"],"MAPt":["RW20"],"MAHF":["MDE"]},
 m=[M("LNAV/VNAV","DA(H)","CMV",{"A":["550 (401)","1500"],"B":["550 (401)","1500"],"C":["550 (401)","1800"],"D":["-","-"]}),
    M("LNAV","MDA(H)","CMV",{"A":["550 (401)","1500"],"B":["550 (401)","1500"],"C":["550 (401)","1800"],"D":["-","-"]}),
    M("CIRCLING","MDA(H)","VIS",circ)],ma=["MD051","MDE"],mat=[None,"R"],maalt=2000)
x['cp']=["POKOL","MD055","GATAN","GOTON","MDE"]
# ---- RORK
A=DB['RORK']
x=iac('RORK','RNP RWY03');x.update(n='RNP Y RWY03',eff=EFF,st='ok',r={"IAF":["POKOL"],"IF":["EZAKI"],"FAF":["AKIBA"],"MAPt":["RW03"],"MAHF":["MDE"]},
 m=[M("LNAV/VNAV","DA(H)","CMV",{"A":["440 (366)","1500"],"B":["440 (366)","1500"],"C":["440 (366)","1800"],"D":["-","-"]}),
    M("LNAV","MDA(H)","CMV",{"A":["440 (369)","1500"],"B":["440 (369)","1500"],"C":["440 (369)","1800"],"D":["-","-"]}),
    M("CIRCLING","MDA(H)","VIS",{"A":["560 (489)","1600"],"B":["560 (489)","1600"],"C":["630 (559)","2400"],"D":["-","-"]})],ma=["MDE"],mat=["L"],maalt=2000)
x['cp']=["POKOL","EZAKI","AKIBA","MDE"]
def ar(n,rw,fafn,faf_alt,c,deg):
    return {"n":n,"t":["RNP"],"rw":rw,"ar":1,"c2":0,"hi":0,"st":"ok","eff":EFF,
     "m":[M("RNP 0.30","DA(H)","CMV",{"A":["-","-"],"B":["-","-"],"C":[c,"1600"],"D":["-","-"]})],
     "fl":None,"r":{"IF":["POKOL"],"FAF":[fafn],"MAHF":["POKOL"]},"ma":["POKOL"],"mat":["L" if rw=='03' else "R"],
     "alts":{"POKOL":3000,fafn:faf_alt},"deg":deg,"maalt":3000,"mha":[3000]}
A['iac'].append(ar("RNP Z RWY03 (AR)","03","RK350",1500,"368 (294)",[31,85]))
A['iac'].append(ar("RNP RWY21 (AR)","21","RK150",2300,"368 (288)",[211,61]))
x=iac('RORK','VOR Z RWY03')
x.update(eff=EFF,m=[M("STRAIGHT-IN","MDA(H)","CMV",{"A":["480 (409)","1500"],"B":["480 (409)","1500"],"C":["490 (419)","1800"],"D":["–","–"]}),
  M("CIRCLING","MDA(H)","VIS",{"A":["560 (489)","1600"],"B":["560 (489)","1600"],"C":["630 (559)","2400"],"D":["–","–"]})])
A['iac'].sort(key=lambda q:q['n'])
for e in PLD['RORK']:
    if e[1]=='RNP RWY21(AR)': e[1]='RNP RWY21 (AR)'
    if e[1]=='RNP Z RWY03(AR)': e[1]='RNP Z RWY03 (AR)'
# ---- RJKB
x=iac('RJKB','RNP RWY04');x.update(eff='2026-12-01',st='ok',
 m=[M("LPV","DA(H)","CMV",{"A":["366 (267)","1500"],"B":["376 (277)","1500"],"C":["386 (287)","1600"],"D":["–","–"]}),
    M("LNAV/VNAV","DA(H)","CMV",{"A":["404 (305)","1500"],"B":["404 (305)","1500"],"C":["404 (305)","1800"],"D":["–","–"]}),
    M("LNAV","MDA(H)","CMV",{"A":["500 (412)","1500"],"B":["500 (412)","1500"],"C":["500 (412)","1800"],"D":["–","–"]}),
    M("CIRCLING","MDA(H)","VIS",{"A":["500 (412)","1600"],"B":["540 (452)","1600"],"C":["540 (452)","2400"],"D":["–","–"]})])
x['no']=((x.get('no') or '')+' Circling to EAST side of RWY only.').strip()
# ---- RJOY
for r in DB['RJOY']['rw']:
    if r['id']=='31': r['b']=307.34
# ---- NAV.F
for k,v in {"DANSU":[34.68067,135.17131],"VEGMO":[34.65803,135.76106],"LIKBA":[34.54633,135.65394],"POKOL":[25.86757,131.07962],
 "MD055":[25.99413,131.23246],"RK150":[25.98997,131.27783],"RK350":[25.89916,131.26489],"LEDIG":[34.65405,135.59459],
 "NILEK":[34.7131,135.52334],"NUMDA":[34.71494,135.6687]}.items():
    NAV['F'].setdefault(k,v+[0])
# ---- PLD dedupe (keep last)
for ap,L in PLD.items():
    seen={};[seen.__setitem__((e[0],e[1]),e) for e in L]
    out=[];done=set()
    for e in L:
        k=(e[0],e[1])
        if k in done: continue
        done.add(k);out.append(seen[k])
    PLD[ap]=out
def put(name,obj):
    global h
    i=h.index('const '+name+'=')+len('const '+name+'=')
    o,e=json.JSONDecoder().raw_decode(h[i:])
    h=h[:i]+json.dumps(obj,ensure_ascii=False,separators=(',',':'))+h[i+e:]
for n,o in (('DB',DB),('NAV',NAV),('PLD',PLD),('IAP',IAP)): put(n,o)
open(P,'w',encoding='utf-8').write(h);print('ok')
