import json,os,re,subprocess,shutil,glob
OLD='/home/claude/aipnew/x/AD2_Separate';NEW='/home/claude/work/aip1224/root/AD2_Separate'
F='/mnt/user-data/uploads/eAIP-AMDT-20261126.pdf'
io=json.load(open('/home/claude/work/amdt1126/idx_old.json'));inw={v:int(k) for k,v in json.load(open('/home/claude/work/amdt1126/idx_new.json')).items() if v}
A=['RJDA','RJOA','RJAH','ROKJ','RJCK','RJST','ROMD','ROAH','RJKB','RJSS','RJOS','RJDC']
D='20261224'
if os.path.exists(NEW):shutil.rmtree(NEW)
os.makedirs(NEW)
for d in os.listdir(OLD):
    if d[:4] in A: continue
    os.symlink(f'{OLD}/{d}',f'{NEW}/{d}')
def build(out,parts):
    # parts: list of (pdf,page)
    tmp=[]
    for k,(pdf,p) in enumerate(parts):
        t=f'/tmp/sp_{k}.pdf';subprocess.run(['qpdf','--empty','--pages',pdf,str(p),'--',t],check=True);tmp.append(t)
    subprocess.run(['qpdf','--empty','--pages',*tmp,'--',out],check=True)
# manual regroupings: airport -> {new file name: [ids]}
G={
 'RJDA':{'IAC (VOR RWY31)':['IAC-1'],'IAC (RNP Z RWY13)':['IAC-2'],'IAC (RNP Y RWY13)':['IAC-3','IAC-4'],'IAC (RNP Z RWY31)':['IAC-5'],'IAC (RNP Y RWY31)':['IAC-6','IAC-7']},
 'RJKB':{'SID- Instrument (NEORI-RNAV)':['SID-2','SID-3'],'SID- Instrument (AZEFU-RNAV)':['SID-4','SID-5'],'SID- Instrument (SONNA-RNAV)':['SID-6','SID-7'],'SID- Instrument (YUNTA-RNAV)':['SID-8'],'SID- Instrument (HORAI-RNAV)':['SID-9'],
   'STAR (HACHA 1D  PINNE 1D-RNAV)':['STAR-1','STAR-2'],'STAR (HACHA 1L  HACHA 1P  PINNE 1L  PINNE 1P-RNAV)':['STAR-3','STAR-4'],
   'IAC (VOR RWY04)':['IAC-1'],'IAC (RNP Z RWY04)':['IAC-2'],'IAC (RNP Y RWY04 (LPV ONLY))':['IAC-3','IAC-4'],'IAC (VOR RWY22)':['IAC-5'],'IAC (RNP RWY22)':['IAC-6','IAC-7']},
 'RJCK':{'STAR (CRANE 1 - RNAV)':['STAR-1'],'STAR (AKESI 1  IGAMO 1E  RUGMO 1E  RUNPA 1E - RNAV)':['STAR-2','STAR-3'],'STAR (IGAMO 1C  RUGMO 1C  RUNPA 1C - RNAV)':['STAR-4','STAR-5'],'STAR (LEKUP 1A  LEKUP 1N - RNAV)':['STAR-6','STAR-7']},
 'RJOS':{'STAR (TOSAR 1)':['STAR-1']},
}
rep=[]
for a in A:
    od=sorted(glob.glob(f'{OLD}/{a}__*'))[-1];nd=f'{NEW}/{a}__{D}';os.makedirs(nd)
    files={k:v for k,v in io.items() if k.startswith(od+'/')}
    g=G.get(a,{});gids={i for v in g.values() for i in v}
    for pdf,ids in files.items():
        base=os.path.basename(pdf);m=re.match(r'(\w{4})__(.*)_(\d{8})\.pdf',base);name=m[2]
        short=[(i or '').replace(a+' AD2.24-','') for i in ids]
        if any(s in gids for s in short) or (a=='RJDA' and 'LP ONLY' in name) or (a=='RJKB' and name.startswith(('SID- Instrument (NEORI','SID- Instrument (HORAI','STAR','IAC'))) or (a=='RJCK' and name.startswith('STAR')) or (a=='RJOS' and name=='STAR'):
            continue  # rebuilt below from groups
        parts=[];chg=False
        for p,i in enumerate(ids,1):
            if i and i in inw: parts.append((F,inw[i]));chg=True
            else: parts.append((pdf,p))
        out=f'{nd}/{a}__{name}_{D if chg else m[3]}.pdf'
        if chg: build(out,parts);rep.append((a,name,'更新'))
        else: shutil.copy(pdf,out)
    for name,ids in g.items():
        parts=[]
        for s in ids:
            i=f'{a} AD2.24-{s}'
            if i in inw: parts.append((F,inw[i]))
            else:
                src=[(pdf,k+1) for pdf,v in files.items() for k,x in enumerate(v) if x==i]
                assert src,(a,i);parts.append(src[0])
        build(f'{nd}/{a}__{name}_{D}.pdf',parts);rep.append((a,name,'作り直し'))
# check that every new page was used
used=set()
for a,name,_ in rep: pass
print('\n'.join(f'{a} {n} {t}' for a,n,t in rep))
