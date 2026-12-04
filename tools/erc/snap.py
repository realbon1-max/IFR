import fitz,json,sys,numpy as np,warnings;warnings.filterwarnings('ignore')
from pyproj import Proj
from fit import fit,N
F=N['F']
def snap(pdf):
    s,d,pts,rect=fit(pdf,135)
    P=Proj(proj='lcc',lat_1=30,lat_2=43,lat_0=36,lon_0=135,ellps='WGS84')
    pg=fitz.open(pdf)[0];D=pg.get_drawings()
    C=[]
    for g in D:
        r=g['rect']
        if 2.5<=r.width<=14 and 2.5<=r.height<=14: C.append(((r.x0+r.x1)/2,(r.y0+r.y1)/2,r.width,r.height))
    C=np.array(C)
    fwd=lambda s,x,y:(s[0]*x-s[1]*y+s[2],-s[1]*x-s[0]*y+s[3])
    allpts=[]
    words=pg.get_text("words");cnt={}
    for w in words:
        t=w[4].strip()
        if t in F and len(t)>=3: cnt[t]=cnt.get(t,0)+1
    for t in cnt:
        la,lo,_=F[t];x,y=P(lo,la);allpts.append((t,x,y))
    for it in range(4):
        rad=[25,12,8,6][it]
        A=[];b=[];used=[]
        for t,x,y in allpts:
            u,v=fwd(s,x,y)
            if not (0<=u<=rect.width and 0<=v<=rect.height): continue
            dd=np.hypot(C[:,0]-u,C[:,1]-v);i=dd.argmin()
            if dd[i]<rad:
                A.append([x,-y,1,0]);b.append(C[i,0]);A.append([-y,-x,0,1]);b.append(C[i,1]);used.append(t)
        A=np.array(A);b=np.array(b)
        s,_,_,_=np.linalg.lstsq(A,b,rcond=None)
        r=(A@s-b).reshape(-1,2);dd=np.hypot(r[:,0],r[:,1])
        # robust: refit w/o outliers
        k=np.repeat(dd<np.percentile(dd,80)*2,2);s,_,_,_=np.linalg.lstsq(A[k],b[k],rcond=None)
        r=(A@s-b).reshape(-1,2);dd=np.hypot(r[:,0],r[:,1])
        print(pdf,it,len(used),'med',round(float(np.median(dd)),2),'p75',round(float(np.percentile(dd,75)),2))
    return s,rect
if __name__=='__main__':
    out={}
    for f in sys.argv[1:]:
        s,r=snap(f);out[f]={'s':list(map(float,s)),'w':r.width,'h':r.height}
    json.dump(out,open('geo.json','w'),indent=1)
