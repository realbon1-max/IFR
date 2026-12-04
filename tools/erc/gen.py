import fitz,json,math,os,sys,numpy as np,cv2,warnings;warnings.filterwarnings('ignore')
from pyproj import Proj
from PIL import Image
G=json.load(open('geo.json'))
P=Proj(proj='lcc',lat_1=30,lat_2=43,lat_0=36,lon_0=135,ellps='WGS84')
def frame(pg):
    best=None
    for g in pg.get_drawings():
        r=g['rect'];w=g.get('width') or 0
        if abs(w-2.97)<0.05 and r.width>500 and (best is None or r.width*r.height>best.width*best.height): best=r
    return best
INSET={'ENRC3':[(44,1021,465,1511)],'ENRC4':[(1641,703,1886,1298)]}
class Chart:
    def __init__(s,name):
        s.name=name;s.f=name+'_20261126.pdf';s.doc=fitz.open(s.f);s.pg=s.doc[0]
        g=G[s.f]['s'];s.s=g;s.fr=frame(s.pg);s.ins=INSET.get(name,[]);s.cache={}
        # bbox in lat/lon
        a,b,c,d=g;M=np.array([[a,-b],[-b,-a]]);s.Mi=np.linalg.inv(M);s.c=np.array([c,d])
        pts=[]
        for u in np.linspace(s.fr.x0,s.fr.x1,20):
            for v in np.linspace(s.fr.y0,s.fr.y1,20):
                x,y=s.Mi@(np.array([u,v])-s.c);lo,la=P(x,y,inverse=True);pts.append((la,lo))
        pts=np.array(pts);s.bb=(pts[:,0].min(),pts[:,0].max(),pts[:,1].min(),pts[:,1].max())
    def img(s,k):
        if k not in s.cache:
            s.cache.clear()
            pm=s.pg.get_pixmap(matrix=fitz.Matrix(k,k),alpha=False)
            im=np.frombuffer(pm.samples,np.uint8).reshape(pm.h,pm.w,pm.n)[:,:,:3].copy()
            m=np.zeros((pm.h,pm.w),np.uint8);fr=s.fr
            m[int(fr.y0*k)+2:int(fr.y1*k)-2,int(fr.x0*k)+2:int(fr.x1*k)-2]=255
            for x0,y0,x1,y1 in s.ins: m[int(y0*k)-2:int(y1*k)+3,int(x0*k)-2:int(x1*k)+3]=0
            s.cache[k]=np.dstack([im,m])
        return s.cache[k]
def tile_ll(z,x,y):
    n=2**z;px=(np.arange(256)+0.5)/256
    X,Y=np.meshgrid(x+px,y+px)
    lon=X/n*360-180;lat=np.degrees(np.arctan(np.sinh(np.pi*(1-2*Y/n))));return lat,lon
def render(charts,z,x,y,kz):
    lat,lon=tile_ll(z,x,y);out=np.zeros((256,256,4),np.float32);filled=np.zeros((256,256),bool)
    for ch in charts:
        la0,la1,lo0,lo1=ch.bb
        if lat.max()<la0 or lat.min()>la1 or lon.max()<lo0 or lon.min()>lo1: continue
        X,Yp=P(lon,lat);a,b,c,d=ch.s;u=a*X-b*Yp+c;v=-b*X-a*Yp+d
        if u.max()<ch.fr.x0 or u.min()>ch.fr.x1 or v.max()<ch.fr.y0 or v.min()>ch.fr.y1: continue
        k=round(2**(round(math.log2(kz(ch,lat.mean()))*24)/24),4);src=ch.img(k)
        r=cv2.remap(src,(u*k-0.5).astype(np.float32),(v*k-0.5).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=(0,0,0,0)).astype(np.float32)
        take=(~filled)&(r[:,:,3]>250)
        out[take]=r[take];filled|=take
        # soft edge pixels
    if not filled.any(): return None
    return out.astype(np.uint8)
def run(layer,names,zooms,outdir):
    charts=[Chart(n) for n in names]
    def kz(ch,lat):
        mpp=156543.03392*math.cos(math.radians(lat))/2**Z
        ptkm=math.hypot(ch.s[0],ch.s[1])*1000
        return max(0.1,1000/(ptkm*mpp))  # px per pt so that 1 tile px = 1 chart px
    idx=[];seen=set()
    for Z in zooms:
        la0=min(c.bb[0] for c in charts);la1=max(c.bb[1] for c in charts);lo0=min(c.bb[2] for c in charts);lo1=max(c.bb[3] for c in charts)
        n=2**Z;tx=lambda lo:int((lo+180)/360*n);ty=lambda la:int((1-math.log(math.tan(math.radians(la))+1/math.cos(math.radians(la)))/math.pi)/2*n)
        # process per chart order to keep render cache warm: iterate tiles sorted
        cnt=0
        for ch in charts:
            a0,a1,o0,o1=ch.bb
            for y in range(ty(a1),ty(a0)+1):
                for x in range(tx(o0),tx(o1)+1):
                    key=f'{Z}/{x}/{y}'
                    if key in seen: continue
                    t=render([ch]+[c for c in charts if c is not ch],Z,x,y,kz)
                    if t is None: continue
                    p=f'{outdir}/{layer}/{Z}/{x}';os.makedirs(p,exist_ok=True)
                    Image.fromarray(t,'RGBA').save(f'{p}/{y}.webp','WEBP',quality=72,method=4)
                    idx.append(key);seen.add(key);cnt+=1
        print(layer,Z,cnt,flush=True)
    return idx
if __name__=='__main__':
    out=sys.argv[1]
    I={}
    I['enrc']=run('enrc',['ENRC4'],[5,6],out)
    I['enrc']+=run('enrc',['ENRC1','ENRC2','ENRC3'],[7,8,9,10],out)
    I['arc']=run('arc',['ARC_HOKKAIDO','ARC_TOHOKU','ARC_KANTO','ARC_TOKAI','ARC_SETOUCHI','ARC_KYUSHU'],[8,9,10,11],out)
    json.dump({k:sorted(v) for k,v in I.items()},open(out+'/index.json','w'),separators=(',',':'))
