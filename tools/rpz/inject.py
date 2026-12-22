import re
p='/mnt/user-data/outputs/ifr_briefing.html';s=open(p,encoding='utf-8').read()
css=open('/home/claude/work/rpz/rpz.css').read();js=open('/home/claude/work/rpz/rpz.js').read()
C0,C1='/*RPZCSS-BEGIN*/','/*RPZCSS-END*/'
if C0 in s: s=re.sub(re.escape(C0)+'.*?'+re.escape(C1),lambda m:C0+css+C1,s,flags=re.S)
else:
  i=s.index('</style>\n</head>');s=s[:i]+C0+css+C1+'\n'+s[i:]
J0='<script id="rpzjs">'
if J0 in s:
  a=s.index(J0);b=s.index('</script>',a)+9;s=s[:a]+J0+js+'</script>'+s[b:]
else:
  i=s.rindex('</body>');s=s[:i]+J0+js+'</script>\n'+s[i:]
open(p,'w',encoding='utf-8').write(s);print('ok')
