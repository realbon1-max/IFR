import os,re,subprocess,json,glob
R='/home/claude/aipnew/x/AD2_Separate'
A=['RJDA','RJOA','RJAH','ROKJ','RJCK','RJST','ROMD','ROAH','RJKB','RJSS','RJOS','RJDC']
pat=re.compile(r'(R[JO][A-Z][A-Z]) *AD *(2\.24-[A-Z]+-\d+[A-Z]?|2-\d+)')
def pid(pdf,p):
    t=subprocess.run(['pdftotext','-layout','-f',str(p),'-l',str(p),pdf,'-'],capture_output=True,text=True).stdout
    m=pat.findall(t);return (m[0][0]+' AD'+m[0][1]).replace('AD2-','AD2-') if m else None
out={}
for a in A:
    d=sorted(glob.glob(f'{R}/{a}__*'))[-1]
    for f in sorted(os.listdir(d)):
        pdf=f'{d}/{f}';n=int(subprocess.run(['pdfinfo',pdf],capture_output=True,text=True).stdout.split('Pages:')[1].split()[0])
        out[pdf]=[pid(pdf,p) for p in range(1,n+1)]
json.dump(out,open('idx_old.json','w'),ensure_ascii=False,indent=0)
F='/mnt/user-data/uploads/eAIP-AMDT-20261126.pdf';new={}
for l in open('pages.txt'):
    p,i,e=l.strip().split('|')
    if e!='EFF:24 DEC 2026':continue
    x=pid(F,int(p));new[int(p)]=x
json.dump(new,open('idx_new.json','w'),ensure_ascii=False,indent=0)
print(len(out),len(new))
