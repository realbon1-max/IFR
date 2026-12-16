import json,math,sys,os
from PIL import Image,ImageDraw,ImageFont
T='/home/claude/ifr/erc/20261126-2/'
def wx(lon,z): return (lon+180)/360*256*2**z
def wy(lat,z): s=math.sin(lat*math.pi/180);return (0.5-math.log((1+s)/(1-s))/(4*math.pi))*256*2**z
def render(lat0,lon0,lat1,lon1,z,out,layers,kind='arc'):
    x0,x1=wx(lon0,z),wx(lon1,z);y0,y1=wy(lat1,z),wy(lat0,z)
    W,H=int(x1-x0),int(y1-y0);im=Image.new('RGB',(W,H),'white')
    for tx in range(int(x0//256),int(x1//256)+1):
        for ty in range(int(y0//256),int(y1//256)+1):
            f=f'{T}{kind}/{z}/{tx}/{ty}.png'
            if not os.path.exists(f): f=f'{T}{kind}/{z}/{tx}/{ty}.webp'
            if os.path.exists(f):
                t=Image.open(f).convert('RGB');im.paste(t,(int(tx*256-x0),int(ty*256-y0)))
    ov=Image.new('RGBA',(W,H),(0,0,0,0));d=ImageDraw.Draw(ov)
    col={'CTR':(0,90,255),'IZ':(200,0,200),'PCA':(255,0,0),'TRN':(255,140,0),'R':(200,0,0),'MIL':(0,150,0)}
    try: fnt=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc',12)
    except: fnt=None
    for o in layers:
        c=col.get(o['t'],(0,0,0))
        for r in o['g']:
            pts=[(wx(p[1],z)-x0,wy(p[0],z)-y0) for p in r]
            d.line(pts+[pts[0]],fill=c+(255,),width=2)
        r=o['g'][0];cx=sum(wx(p[1],z)-x0 for p in r)/len(r);cy=sum(wy(p[0],z)-y0 for p in r)/len(r)
        d.text((cx,cy),f"{o['k']} {o['u']}/{o['l']}",fill=c+(255,),font=fnt)
    im=Image.alpha_composite(im.convert('RGBA'),ov).convert('RGB');im.save(out)
if __name__=='__main__':
    L=[]
    for f in ['ctr.json','civ.json','r51.json','r52.json','pca.json']: L+=json.load(open(f))
    a=sys.argv;render(float(a[1]),float(a[2]),float(a[3]),float(a[4]),int(a[5]),a[6],L,a[7] if len(a)>7 else 'arc')
