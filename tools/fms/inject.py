import re,sys
p='/mnt/user-data/outputs/ifr_briefing.html';s=open(p,encoding='utf-8').read()
css=open('/home/claude/work/fms/fms.css').read();js=open('/home/claude/work/fms/fms.js').read()
C0,C1='/*FMSCSS-BEGIN*/','/*FMSCSS-END*/'
if C0 in s: s=re.sub(re.escape(C0)+'.*?'+re.escape(C1),lambda m:C0+css+C1,s,flags=re.S)
else:
  i=s.index('</style>\n</head>');s=s[:i]+C0+css+C1+'\n'+s[i:]
J0='<script id="fmsjs">'
if J0 in s:
  a=s.index(J0);b=s.index('</script>',a)+9;s=s[:a]+J0+js+'</script>'+s[b:]
else:
  i=s.index('<script id="uijs">');s=s[:i]+J0+js+'</script>\n\n'+s[i:]
open(p,'w',encoding='utf-8').write(s);print('ok')
