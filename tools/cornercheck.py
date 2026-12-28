"""Gaps across corners: two walls that miss each other diagonally. geocheck.py looks only straight along x and y. Usage: cornercheck.py"""
import io,contextlib
import geocheck as G
from geocheck import *
from concurrent.futures import ProcessPoolExecutor
def one(a):
    name,z,h=a; step=4
    xs,ys,g=raster(PARTS,(L.BX-8,L.BY-8,L.BX+L.BW+8,L.BY+L.BL+8),z+h,step)
    out=[]
    for flip in (1,-1):
        a=g[:,::flip]; n=np.full(a.shape,0)
        for k in range(-a.shape[0]+2,a.shape[1]-1):
            d=np.diagonal(a,k); c=np.r_[False,d,False].astype(int); e=np.diff(c)
            ends,st=np.nonzero(e==-1)[0],np.nonzero(e==1)[0]
            for q in ends:
                s=st[st>q]
                if len(s) and s[0]-q<=7:
                    r=np.arange(q,s[0]); i=r+max(-k,0); n[i,i+k]=s[0]-q
        n=n[:,::flip]
        # runs along the diagonal: neighbours sideways
        lab,m=label(n>0,np.ones((3,3)))
        for q in range(1,m+1):
            i,j=np.nonzero(lab==q); v=n[i,j]
            if v.min()>=2: out.append((round(xs[i].mean()-L.BX),round(ys[j].mean()-L.BY),name,h,int(v.min()),len(i)))
    return out
ents=parse(ROOT/"src/maps/wf_falkenstein.map"); PARTS=prepare(ents)
if __name__=="__main__":
    J=[(k,z,h) for k,z in L.Z.items() if k<3 for h in (24,70,130)]
    with ProcessPoolExecutor(6) as ex: res=sum(ex.map(one,J),[])
    seen={}
    for x,y,k,h,v,n in res: seen.setdefault((k,round(x/16),round(y/16)),[]).append((x,y,h,v,n))
    for key,l in sorted(seen.items()): 
        if len(l)>=2: print("level",key[0],"local",l[0][:2],"heights",[q[2] for q in l],"gap",l[0][3]*4,"cells",l[0][4])
    print(len(seen))
