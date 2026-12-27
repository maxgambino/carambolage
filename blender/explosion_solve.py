"""Solveur de fluide (combustion + flottabilité) -> fichiers OpenVDB lus ensuite par Cycles.
Variables : NOM (dossier out/vdb_<NOM>), MODE boule | rase | feu, N (résolution), END (images), SEED"""
import numpy as np, scipy.fft as F, os, time, math
from scipy.ndimage import map_coordinates, gaussian_filter
import bpy
import sys; sys.path.append('/home/user/carambolage/.venv/lib/python3.11/site-packages/bpy/4.5/python/lib/python3.11/site-packages')
import openvdb as vdb
from concurrent.futures import ThreadPoolExecutor
N=int(os.environ.get('N',88)); MODE=os.environ.get('MODE','boule'); FEU=MODE=='feu'; NZ=int(N*(1.5 if FEU else 1.1)); END=int(os.environ.get('END',64)); SUB=2; KN=N/88; WK=int(os.environ.get('WK',2))
out=os.path.abspath('../out/vdb_'+os.environ.get('NOM','a')); os.makedirs(out,exist_ok=True)
S=(N,N,NZ); L=3.0 if FEU else 8.0; h=L/N; dt=1/24/SUB
rng=np.random.default_rng(int(os.environ.get('SEED',5))); ex=ThreadPoolExecutor(WK)
def noise(sig): 
    a=gaussian_filter(rng.standard_normal(S).astype('f4'),sig*KN,mode='wrap'); return a/a.std()
I=np.indices(S,dtype='f4'); X=(I[0]+.5)*h-L/2; Y=(I[1]+.5)*h-L/2; Z=(I[2]+.5)*h
u=np.zeros((3,)+S,'f4'); T=np.zeros(S,'f4'); D=np.zeros(S,'f4'); Q=np.zeros(S,'f4')
k=[2-2*np.cos(math.pi*np.arange(n)/n) for n in S]; K=(k[0][:,None,None]+k[1][None,:,None]+k[2][None,None,:]).astype('f4'); K[0,0,0]=1
def interp(a,p): return map_coordinates(a,p,order=1,mode='nearest',prefilter=False)
def adv(fields):
    c=dt/h; p=I-u*c; p2=I+u*c
    def one(a):
        b=interp(a,p); e=interp(b,p2); r=b+.5*(a-e)
        lo=b-.12*np.abs(b)-.02; hi=b+.12*np.abs(b)+.02   # MacCormack borné
        return np.clip(r,lo,hi)
    return list(ex.map(one,fields))
def grad(a): return np.stack(np.gradient(a))
def project(div):
    global u
    d=np.gradient(u[0],axis=0)+np.gradient(u[1],axis=1)+np.gradient(u[2],axis=2)-div*h
    p=F.dctn(d,type=2,workers=WK); p/=-K; p[0,0,0]=0; p=F.idctn(p,type=2,workers=WK).astype('f4'); u-=grad(p)
    u[0][[0,-1]]=0; u[1][:,[0,-1]]=0; u[2][:,:,0]=0
def vort(eps):
    global u
    g=[np.gradient(u[i]) for i in range(3)]
    w=np.stack([g[2][1]-g[1][2],g[0][2]-g[2][0],g[1][0]-g[0][1]])/h; m=np.sqrt((w**2).sum(0)); n=grad(m); n/=np.sqrt((n**2).sum(0))+1e-4
    u+=dt*eps*h*np.stack([n[1]*w[2]-n[2]*w[1],n[2]*w[0]-n[0]*w[2],n[0]*w[1]-n[1]*w[0]])*3
# amorce : boules de carburant projetées
blobs=[((0,0,.55),.85,(0,0,5))] if MODE!='rase' else [((-.5,.1,.5),.7,(-3,0,4)),((.6,-.1,.5),.65,(4,0,3))]
for i in range(0 if FEU else 9 if MODE!='rase' else 14):
    a=i/9*math.tau+rng.random()*.6; r=.5+.5*rng.random(); up=rng.random()*(1 if MODE!='rase' else .75)
    blobs.append(((math.cos(a)*r,math.sin(a)*r,.45+up*1.2),.3+.25*rng.random(),(math.cos(a)*(5-3*up),math.sin(a)*(5-3*up),2+up*7)))
coolN=np.clip(noise(3)*.6+.5,0,2); n1=noise(2.2); n2=noise(5)
if FEU: blobs=[]
for (c,r,v) in blobs:
    d=np.sqrt((X-c[0])**2+(Y-c[1])**2+(Z-c[2])**2)/r+n1*.24+n2*.2
    m=np.clip((1.1-d)*4,0,1); Q=np.maximum(Q,m*1.0); T=np.maximum(T,m); 
    for i in range(3): u[i]=u[i]*(1-m)+v[i]*m
t0=time.time()
for f in range(1,END+1):
    for s in range(SUB):
        if FEU:                               # lit de flammes : le carburant monte par bouffées
            if s==0: src=np.clip((1.05-np.sqrt(X**2+Y**2)/.5+noise(5)*.34)*3,0,1)*np.exp(-(Z/.13)**2)
            Q=np.maximum(Q,src*.95); T=np.maximum(T,src*.75); u[2]+=src*dt*14
        burn=np.minimum(Q,dt*np.where(T>.15,2.6 if FEU else 3.4,0)*(.35+Q)); Q-=burn; T+=burn*1.5; D+=burn*(.3 if FEU else 1.5)
        div=burn/dt*(.5 if FEU else 2.0)                       # dilatation des gaz
        coolN=interp(coolN,I-u*(dt/h)) if not FEU else 1.; T*=1-dt*((1.0+.9*T*T+1.6*coolN) if not FEU else 2.6+1.2*T); D*=1-dt*(2.2 if FEU else .42)
        u[2]+=dt*(T*10-D*.9); u*=1-dt*.35
        if f<30 or FEU: am=np.minimum(T+D*.4,1); u+=dt*np.stack(list(ex.map(lambda sg:gaussian_filter(np.random.default_rng(int(sg[1])).standard_normal(S).astype('f4'),sg[0])*sg[0]**1.5,[(1.6*KN**.5,rng.integers(1<<30)) for _ in range(3)])))*am*(60 if FEU else 165)
        vort((5.5 if f<40 or FEU else 3)*KN); project(div)
        r=adv([u[0],u[1],u[2],T,D,Q]); u=np.stack(r[:3]); T,D,Q=[np.clip(a,0,None) for a in r[3:]]
    gs=[]
    for nme,a in (('density',D),('temperature',T)):
        g=vdb.FloatGrid(); g.copyFromArray(a.astype('f4'),tolerance=.004); g.name=nme; g.transform=vdb.createLinearTransform(voxelSize=h); g.gridClass=vdb.GridClass.FOG_VOLUME; gs.append(g)
    vdb.write(f'{out}/e{f:03d}.vdb',grids=gs)
    if f%8==0: print(f,round(time.time()-t0,1),'Tmax',T.max().round(2),'Dmax',D.max().round(2),'umax',np.abs(u).max().round(1),'topD',(D.max((0,1))>.05).nonzero()[0].max()/NZ,flush=True)
