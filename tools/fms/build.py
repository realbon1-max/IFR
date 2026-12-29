# 作り直したビルド：ckpit・fms をマスターと index.html の両方に入れ、版を上げる
import re,sys,time,json,shutil
W='/home/claude/work';R='/home/claude/ifr'
ck=open(W+'/ckpit/ckpit.html').read();js=open(W+'/fms/fms.js').read();css=open(W+'/fms/fms.css').read()
assert ck.startswith('<!--CKPIT-->') and ck.rstrip().endswith('<!--/CKPIT-->')
V=time.strftime('%Y%m%d%H%M%S',time.gmtime())
def inj(s):
    a=s.index('<!--CKPIT-->');b=s.index('<!--/CKPIT-->')+len('<!--/CKPIT-->');s=s[:a]+ck.rstrip()+s[b:]
    C0,C1='/*FMSCSS-BEGIN*/','/*FMSCSS-END*/';a=s.index(C0)+len(C0);b=s.index(C1);s=s[:a]+css+s[b:]
    J0='<script id="fmsjs">';a=s.index(J0)+len(J0);b=s.index('</script>',a);s=s[:a]+js+s[b:]
    s=re.sub(r"const PGV='\d{14}'","const PGV='"+V+"'",s);s=re.sub(r"window\.APPV='\d{14}'","window.APPV='"+V+"'",s);return s
for p in ['/mnt/user-data/outputs/ifr_briefing.html',R+'/index.html']:
    s=open(p,encoding='utf-8').read();open(p,'w',encoding='utf-8').write(inj(s))
sw=open(R+'/sw.js').read();sw=re.sub(r"ifr-\d{14}","ifr-"+V,sw);open(R+'/sw.js','w').write(sw)
open(R+'/version.json','w').write(json.dumps({"v":V},separators=(',',':')))
for f in ['fms.js','fms.css']:shutil.copy(W+'/fms/'+f,R+'/tools/fms/'+f)
shutil.copy(W+'/ckpit/ckpit.html',R+'/tools/fms/ckpit.html')
print('built',V)
