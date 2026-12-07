# 検算：チャートに書かれた座標を、地図に重ねる画像の上に置いて、そこに線（不透明な画素）があるかを数える
import json,glob,re,math,sys,numpy as np
from PIL import Image
from fit import analyze
sys.path.insert(0,'.')
from fit2 import spans,coords,en
import fitz
j=json.load(open('mva.json'));repo='/home/claude/ifr'
def proj(o,la,lo):
    e,n=en(o['c'][0],o['c'][1],la,lo);ur=math.radians(o['u'])
    dx=e*math.cos(ur)-n*math.sin(ur);dy=e*math.sin(ur)+n*math.cos(ur)
    return o['x']+dx*o['s'],o['y']-dy*o['s']
bad=[]
for ap,v in sorted(j.items()):
    o=v.get('o')
    if not o: continue
    f=sorted(glob.glob(f'/home/claude/aipnew/x/AD2_Separate/{ap}__*/*MVA*'))[-1]
    C=coords(spans(fitz.open(f)[0]))
    a=np.asarray(Image.open(f'{repo}/charts/{ap}/{o["f"]}'))[:,:,3]
    hit=0;tot=0
    for la,lo,_ in C:
        x,y=proj(o,la,lo)
        if not(0<=x<a.shape[1] and 0<=y<a.shape[0]): continue
        tot+=1;x0,y0=int(x),int(y);win=a[max(0,y0-9):y0+10,max(0,x0-9):x0+10]
        if (win>150).any(): hit+=1
    print(ap,o['m'],'points',len(C),'in-image',tot,'on-line',hit, '' if tot==0 or hit/tot>=0.7 else '  <<<< 要確認')
