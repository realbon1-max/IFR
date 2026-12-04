import fitz,json,sys,numpy as np
from pyproj import Proj
N=json.load(open('nav.json'));F=N['F']
def fit(pdf,cm,show=False):
    p=fitz.open(pdf)[0];W=p.get_text("words")
    P=Proj(proj='lcc',lat_1=30,lat_2=43,lat_0=36,lon_0=cm,ellps='WGS84')
    pts=[]
    seen={}
    for w in W:
        t=w[4].strip()
        if t in F and len(t)>=3: seen.setdefault(t,[]).append(((w[0]+w[2])/2,(w[1]+w[3])/2))
    for t,L in seen.items():
        if len(L)!=1: continue  # ambiguous (label repeated)
        la,lo,_=F[t];x,y=P(lo,la);pts.append((t,x,y,L[0][0],L[0][1]))
    def solve(pts):
        A=[];b=[]
        for t,x,y,u,v in pts:
            # u = a x - b y + c ; v = -(b x + a y) + d  (pdf y down)
            A.append([x,-y,1,0]);b.append(u);A.append([-y,-x,0,1]);b.append(v)
        s,res,_,_=np.linalg.lstsq(np.array(A),np.array(b),rcond=None)
        r=np.array(A)@s-np.array(b);r=r.reshape(-1,2);d=np.hypot(r[:,0],r[:,1]);return s,d
    s,d=solve(pts)
    for it in range(3):
        keep=d<max(3*np.median(d),3);pts=[q for q,k in zip(pts,keep) if k];s,d=solve(pts)
    return s,d,pts,p.rect
if __name__=='__main__':
    pdf=sys.argv[1]
    for cm in [125,130,135,137,140,145]:
        s,d,pts,r=fit(pdf,cm);print(pdf,cm,len(pts),'med',round(float(np.median(d)),2),'p90',round(float(np.percentile(d,90)),2),'scale pt/km',round(float(np.hypot(s[0],s[1]))*1000,3))
