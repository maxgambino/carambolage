"""Usure de la chaussée -> tex/usure.png, raccordable, 24 m de côté. R : joints de bitume coulé, G : faïençage, B : reprises d'enrobé et taches."""
import numpy as np, random, math, os
from PIL import Image, ImageDraw, ImageFilter
N=2048; S=2; P=N*S; m=P/24; rnd=random.Random(5); rg=np.random.default_rng(5)
def toile(): i=Image.new('L',(P,P)); return i,ImageDraw.Draw(i)
def bouc(f):
    for dx in (-P,0,P):
        for dy in (-P,0,P): f(dx,dy)
def ligne(d,pts,w,c=255):
    def g(dx,dy):
        q=[(x+dx,y+dy) for x,y in pts]
        if max(x for x,_ in q)<-40 or min(x for x,_ in q)>P+40 or max(y for _,y in q)<-40 or min(y for _,y in q)>P+40: return
        for k,((a,b),(e,f)) in enumerate(zip(q,q[1:])): l=w[k] if isinstance(w,list) else w; d.line((a,b,e,f),fill=c,width=max(1,int(l))); r=l/2; d.ellipse((a-r,b-r,a+r,b+r),fill=c)
    bouc(g)
def erre(x,y,a,n,pas,j):
    L=[(x,y)]; b=a
    for _ in range(n): b+=rnd.gauss(0,j); b+=(a-b)*.25; x+=math.cos(b)*pas; y+=math.sin(b)*pas; L.append((x,y))
    return L
jo,dj=toile(); fa,df=toile(); re_,dr=toile()
# reprises rectangulaires, cernées d'un joint
for _ in range(7):
    x,y=rnd.random()*P,rnd.random()*P; w,h=rnd.uniform(.7,2.4)*m,rnd.uniform(1.2,6)*m; c=rnd.randint(110,235)
    def g(dx,dy): dr.rectangle((x+dx,y+dy,x+w+dx,y+h+dy),fill=c)
    bouc(g); co=[(x,y),(x+w,y),(x+w,y+h),(x,y+h),(x,y)]; pts=[]
    for (a,b),(e,f) in zip(co,co[1:]): n=max(2,int(math.dist((a,b),(e,f))/(.12*m))); pts+=[(a+(e-a)*i/n+rnd.gauss(0,.006)*m,b+(f-b)*i/n+rnd.gauss(0,.006)*m) for i in range(n)]
    ligne(dj,pts+pts[:1],[rnd.uniform(.025,.055)*m for _ in range(len(pts)+1)])
# serpents de bitume : longs en travers et en long, avec branches
for _ in range(11):
    a=rnd.choice((0,math.pi/2,math.pi/2))+rnd.gauss(0,.16); n=rnd.randint(18,60); L=erre(rnd.random()*P,rnd.random()*P,a,n,.13*m,.32); ligne(dj,L,[rnd.uniform(.03,.07)*m for _ in L])
    for _ in range(rnd.randint(0,3)): p=rnd.choice(L); B=erre(*p,a+rnd.choice((-1,1))*rnd.uniform(.7,1.5),rnd.randint(4,14),.11*m,.35); ligne(dj,B,[rnd.uniform(.025,.05)*m for _ in B])
# fissures fines non colmatées
for _ in range(26):
    a=rnd.random()*6.28; L=erre(rnd.random()*P,rnd.random()*P,a,rnd.randint(14,50),.07*m,.5); ligne(df,L,[max(1,rnd.uniform(.004,.012)*m) for _ in L],230)
    for _ in range(3): p=rnd.choice(L); B=erre(*p,a+rnd.uniform(-1.3,1.3),rnd.randint(4,16),.05*m,.5); ligne(df,B,1.5,190)
# faïençage : cellules de Voronoï par plaques
from scipy.spatial import cKDTree
n=N; pt=rg.random((9000,2))*24; q=np.concatenate([pt+[i*24,j*24] for i in(-1,0,1) for j in(-1,0,1)]); q=q[((q>-1)&(q<25)).all(1)]; yy,xx=np.mgrid[0:n,0:n]*24/n; xy=np.stack([xx,yy],-1).reshape(-1,2)
wb=np.stack([np.sin(xy[:,1]*3.1*2*math.pi/24*4),np.sin(xy[:,0]*2*math.pi/24*13)],-1)*.02; d,_=cKDTree(q).query(xy+wb,k=2,workers=-1); vo=np.clip(1-(d[:,1]-d[:,0])/.022,0,1).reshape(n,n)
def nappe(f,s):
    r=np.random.default_rng(s); z=np.fft.rfft2(r.standard_normal((n,n))); fx=np.fft.fftfreq(n)[:,None]*n; fy=np.fft.rfftfreq(n)[None]*n; k=np.hypot(fx,fy); z*=np.exp(-(k/f)**2); a=np.fft.irfft2(z,(n,n)); return (a-a.mean())/a.std()
ma=np.clip((nappe(5,1)-1.05)*2.2,0,1); red=lambda i,b=0: np.asarray((i.filter(ImageFilter.GaussianBlur(b)) if b else i).resize((N,N),Image.LANCZOS),float)/255
R=red(jo,1.2)*(.82+.18*np.clip(nappe(90,2)*.5+.5,0,1)); G=np.maximum(red(fa),vo*ma); B=red(re_,1)
# gouttes d'huile au milieu des voies
o,do=toile()
for _ in range(240):
    x,y,r=rnd.random()*P,rnd.random()*P,abs(rnd.gauss(0,.05))*m+.012*m
    def g(dx,dy): do.ellipse((x-r+dx,y-r*rnd.uniform(.8,1.5)+dy,x+r+dx,y+r+dy),fill=rnd.randint(60,150))
    bouc(g)
A=red(o,6); out=np.dstack([R,G,np.clip(B*.75*(1-A)+0,0,1)]); out[...,1]=np.maximum(out[...,1],0); 
Image.fromarray((out.clip(0,1)*255).astype('u1')).save('../web/assets/tex/usure.webp',quality=88,method=6); print('OK usure',os.path.getsize('../web/assets/tex/usure.webp')//1024,'Ko')
