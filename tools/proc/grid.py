import sys
from PIL import Image
SP='/tmp/claude-0/-home-claude/03706c30-d071-530a-b0f5-bf060467a6c4/scratchpad/rv/'
fs=sys.argv[1:]
ims=[Image.open(SP+f+'.png').crop((560,0,1170,800)).resize((457,600)) for f in fs]
o=Image.new('RGB',(457*3,600*((len(ims)+2)//3)),'white')
for i,im in enumerate(ims): o.paste(im,(457*(i%3),600*(i//3)))
o.save(SP+'grid.png')
