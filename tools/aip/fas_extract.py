# AIP の進入チャート（IAC）の PDF から、LPV の MSAS チャンネルと FAS DATA BLOCK を取り出す
# 使い方: python3 fas_extract.py 出力.json zip1 zip2 ...（新しい zip から順に。同じ進入はチャートの日付が新しいものを使う）
import sys,re,json,zipfile,subprocess,tempfile,os
out=sys.argv[1];zips=sys.argv[2:]
best={}
for z in zips:
  Z=zipfile.ZipFile(z)
  for n in Z.namelist():
    m=re.search(r'/(R[JO][A-Z]{2})__IAC\s*\((.*)\)_(\d{8})\.pdf$',n)
    if not m or 'RNP' not in m.group(2): continue
    apt,name,eff=m.groups();key=(apt,re.sub(r'[\s()]','',name).upper())
    folder=re.search(r'__(\d{8})/',n);fd=folder.group(1) if folder else '0'
    kk=key+(eff,)
    if kk in best and best[kk][1]>=fd: continue
    best[kk]=(eff,fd,z,n,name)
res={}
for (apt,k,_e),(eff,fd,z,n,name) in sorted(best.items()):
  with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
    f.write(zipfile.ZipFile(z).read(n));f.flush()
    t=subprocess.run(['pdftotext','-layout',f.name,'-'],capture_output=True,text=True).stdout
  m=re.search(r'(?:MSAS|SBAS)\s*CH\s*(\d{5})',t)
  if 'FAS DATA BLOCK' not in t and not m: continue
  d={'chart':name,'eff':eff}
  if m:d['ch']=m.group(1)
  if 'FAS DATA BLOCK' not in t:d['nofas']=1
  def sp_(lbl):  # 文字の間に空白が入る PDF（"rem a inder" など）にも合わせる
    out='';i=0
    while i<len(lbl):
      if lbl.startswith(r'\s+',i) or lbl.startswith(r'\s*',i):out+=r'\s*';i+=3;continue
      c=lbl[i];out+=(re.escape(c) if c not in '()?:|' else c)+(r'[ ]?' if c.isalpha() else '');i+=1
    return out
  def g(lbl,pat):
    mm=re.search(sp_(lbl)+r'[ \t]+'+pat,t,re.I)
    if mm:return mm.group(1)
    if 'CRC' in lbl:  # 値が次の行にあるとき
      mm=re.search(sp_(lbl)+r'[^\n]*\n(?:[^\n]*\n){0,1}?[^\n]*?\b([0-9A-F]{8})\b',t);return mm.group(1) if mm else None
    return None
  F=[('rpi',r'Reference\s+path\s+ID',r'(M\d{2}[A-Z])'),('rwy',r'Runway',r'(\d{2,3})\b'),('route',r'Route\s+indicator',r'([A-Z])\b(?!\w)'),('gpa',r'Glide\s*path\s+angle',r'(\d{2}\.\d{2})'),
     ('tch',r'Threshold\s+crossing\s+height',r'(\d{4,5}\.\d)'),('cw',r'Course\s+width\s+at\s+threshold',r'(\d{3}\.\d{2})'),('ltpLat',r'LTP/FTP\s+latitude',r'(\d{6}\.\d{2,4}[NS])'),('ltpLon',r'LTP/FTP\s+longitude',r'(\d{7}\.\d{2,4}[EW])'),
     ('fpapLat',r'FPAP\s+latitude',r'(\d{6}\.\d{2,4}[NS])'),('fpapLon',r'FPAP\s+longitude',r'(\d{7}\.\d{2,4}[EW])'),('hal',r'HAL',r'(\d+\.\d+)'),('val',r'VAL',r'(\d+\.\d+)'),('crc',r'CRC\s+re(?:main|min)der',r'([0-9A-F]{8})\b'),
     ('ellh',r'LTP/FTP\s+ellipsoidal\s+height',r'([+-]\d{4,5})'),('orth',r'LTP/FTP\s+orthometric\s+height',r'(-?\d+\.\d)'),('sp',r'SBAS\s+service\s+provider\s+identifier',r'(\d+)\b'),('opt',r'Operation\s+type',r'(\d)\b'),('apd',r'Approach\s+performance\s+designator',r'(\d)\b')]
  for key,lbl,pat in F:
    v=g(lbl,pat)
    if v:d[key]=v
  if d.get('rwy') and len(d['rwy'])==3:d['rwy']=d['rwy'][:2]+{'1':'R','2':'C','3':'L'}.get(d['rwy'][2],'')
  R=res.setdefault(apt,{});R[k+'@'+eff]=d
  if k not in R or R[k]['eff']<=eff:R[k]=d
# 文字が取り出せないページ（フォントが特殊で画像として読んだもの）。照合ページの「不確定」にも入れる
IMG={('RJEO','RNPRWY31','20260319'):dict(rpi='M31A',rwy='31',gpa='03.00',tch='00015.0',cw='105.00',ltpLat='420405.4465N',ltpLon='1392627.1545E',fpapLat='420433.0405N',fpapLon='1392523.3970E',hal='40.0',val='50.0',crc='D0B5F768',ellh='+00760',orth='42.8',opt='0',sp='2',apd='0',tchu='1',img=1)}
for (a,k,e),v in IMG.items():
  for kk in (k+'@'+e,k):
    if a in res and kk in res[a] and res[a][kk].get('nofas') and res[a][kk]['eff']==e:
      res[a][kk].update(v);res[a][kk].pop('nofas',None)
json.dump(res,open(out,'w'),ensure_ascii=False,indent=0)
n=sum(1 for v in res.values() for k in v if '@' not in k);nc=sum(1 for v in res.values() for k,x in v.items() if '@' not in k and 'ch' in x)
print('approaches with FAS:',n,'with CH:',nc)
