# fas.json を FMS（fms.js）の FASD に埋め込む（/*FASD-BEGIN*/ 〜 /*FASD-END*/ の間を置き換える）
import json,sys,re
src=sys.argv[1] if len(sys.argv)>1 else '/home/claude/work/fms/fms.js'
d=json.load(open('/home/claude/ifr/tools/aip/fas.json'))
keep=['chart','eff','ch','rpi','rwy','route','gpa','tch','cw','ltpLat','ltpLon','fpapLat','fpapLon','hal','val','crc','ellh','orth','img']
o={a:{k:{f:x[f] for f in keep if f in x} for k,x in v.items()} for a,v in d.items()}
js='/*FASD-BEGIN*/const FASD='+json.dumps(o,ensure_ascii=False,separators=(',',':'))+';/*FASD-END*/'
s=open(src).read()
if '/*FASD-BEGIN*/' in s: s=re.sub(r'/\*FASD-BEGIN\*/.*?/\*FASD-END\*/',lambda m:js,s,flags=re.S)
else:
  a='/* --- APPROACH MINIMA TYPE'
  i=s.index(a);s=s[:i]+'// LPV の MSAS チャンネルと FAS DATA BLOCK（AIP の進入チャートから。tools/aip/fas_extract.py → fas_embed.py）\n'+js+'\n'+s[i:]
open(src,'w').write(s);print('embedded',len(js))
