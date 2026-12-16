import re,json,sys
sys.path.insert(0,'/home/claude/work/asp')
from shape import *
L=open('acc.txt').read().split('\n')
secs=[];cur=None;part=None
for ln in L:
    m=re.match(r'^\s{0,3}([TFNA]\d\d)\b',ln)
    if m and not re.search(r'MHz.*MHz',ln[:20]):
        cur={'n':m.group(1),'parts':[],'f':[],'unit':''};secs.append(cur);part=None
    if cur is None: continue
    pm=re.match(r'^\s*(\d)\)\s',ln)
    if pm or (part is None and re.search(r'\d{6}N\d{7}E',ln)):
        part={'pts':[],'notes':[]};cur['parts'].append(part)
    for c in re.finditer(r'(\d{6}N\d{7}E)(\*\d)?',ln):
        part['pts'].append((c.group(1),c.group(2)))
    for f in re.finditer(r'(1[1-3]\d\.\d+)MHz(?!/)',ln): cur['f'].append(f.group(1))
    for u in ('Tokyo','Fukuoka','Kobe'):
        if re.search(u+r' Control',ln) and not cur['unit']: cur['unit']=u
    for nt in re.findall(r'\*((?:Below|At or above|At or below|Above) FL\d+|\d-\*\d:\s*[\d.]+NM radius of \w+)',ln):
        if part: part['notes'].append(nt)
print(len(secs));
for s in secs: print(s['n'],s['unit'],s['f'],[(len(p['pts']),p['notes']) for p in s['parts']])
json.dump(secs,open('acc_raw.json','w'))
OUT=[]
UN={'Tokyo':'東京コントロール','Fukuoka':'福岡コントロール','Kobe':'神戸コントロール'}
for s in secs:
    if not s['unit']: continue
    for pi,p in enumerate(s['parts']):
        if any(re.match(r'(At or above|Above) FL',n) for n in p['notes']): continue
        pts=[P(c) for c,_ in p['pts']]
        g=G(pts[0]);P0={i+1:q for i,q in enumerate(pts)};A={}
        for n in p['notes']:
            m=re.match(r'\d-\*\d:\s*([\d.]+)NM radius of (\w+)',n)
            if m:
                c=NV(m.group(2)) if m.group(2) in NAV['F'] else P(m.group(2))
                i1=[i+1 for i,(_,mk) in enumerate(p['pts']) if mk=='*1'];i2=[i+1 for i,(_,mk) in enumerate(p['pts']) if mk=='*2']
                if i1 and i2: A[(i1[0],i2[0])]=(c,float(m.group(1)),False)
        geo=ring(g,P0,A)
        ceil=[n for n in p['notes'] if re.match(r'(Below|At or below) FL',n)]
        u=(ceil[0].replace('At or below ','')+'以下' if ceil[0].startswith('At or below') else ceil[0].replace('Below ','')+'未満') if ceil else ''
        x=('（'+ceil[0].replace('At or below','以下').replace('Below','未満')+'）') if ceil else ''
        OUT.append({'k':s['n'],'t':'ACC','u':u,'l':'','f':s['f'][0] if s['f'] else '','unit':UN[s['unit']],'g':g.out(geo)})
json.dump(OUT,open('acc.json','w'),ensure_ascii=False);print('low parts',len(OUT),sorted(set(o['k'] for o in OUT)))
