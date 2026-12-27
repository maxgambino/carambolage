"""Textures répétables (numpy) : asphalte, enduit, brique, pavés, usure de peinture, taches."""
import numpy as np, os
from PIL import Image
OUT=os.path.abspath('../web/assets/tex'); os.makedirs(OUT,exist_ok=True); rng=np.random.default_rng(3)
def spec(n,beta,lo=1,hi=1e9):
    f=np.hypot(*np.meshgrid(np.fft.fftfreq(n)*n,np.fft.fftfreq(n)*n)); a=np.where((f>=lo)&(f<=hi),1/np.maximum(f,1)**beta,0)
    x=np.fft.ifft2(np.fft.fft2(rng.standard_normal((n,n)))*a).real; return (x-x.mean())/x.std()
def normal(h,s):
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*s; dy=(np.roll(h,-1,0)-np.roll(h,1,0))*s; n=np.dstack([-dx,dy,np.ones_like(h)]); n/=np.linalg.norm(n,axis=2,keepdims=True); return n*.5+.5
def save(a,n,q=88): Image.fromarray((np.clip(a,0,1)*255).astype('u1')).save(f'{OUT}/{n}',quality=q)
def rgb(v,c): return np.clip(v[...,None]*np.array(c),0,1)
N=1024
def worley(n,k,seed=0):
    r=np.random.default_rng(seed); p=r.random((k,2))*n; from scipy.spatial import cKDTree
    q=np.vstack([p+[a*n,b*n] for a in(-1,0,1) for b in(-1,0,1)]); y,x=np.mgrid[:n,:n]; d,i=cKDTree(q).query(np.c_[y.ravel(),x.ravel()],k=2,workers=4); return d.reshape(n,n,2),(i[:,0]%k).reshape(n,n),r
# asphalte : granulats + usure + micro-fissures. 1 dalle = 4 m
d,i,r=worley(N,26000,1); stone=np.clip(1-d[...,0]/3.4,0,1); tone=r.random(26000)[i]
big=spec(N,1.6,1,12); mid=spec(N,1.1,6,80)
dc,_,_=worley(N,26,7); warp=spec(N,1.5,3,60)*5; crack=np.clip(1-np.abs(dc[...,1]-dc[...,0]+warp*.35)/1.6,0,1)*(spec(N,1.8,1,6)>.55)
h=stone*(.5+.6*tone)+mid*.06-crack*1.2
v=.205+stone*(tone-.42)*.17+big*.012+mid*.012-crack*.1; save(rgb(v,(1,.985,.96)),'asphalt_c.jpg'); save(normal(h,1.1),'asphalt_n.jpg')
save(np.clip(.8-stone*tone*.16+big*.03-mid*.02,0,1),'asphalt_r.jpg')
# enduit / béton. 1 dalle = 3 m
g=spec(N,.8,14,400); b=spec(N,1.9,1,10); s=spec(N,.4,60,500); v=.86+b*.009+g*.016+s*.012; save(rgb(v,(1,.99,.97)),'plaster_c.jpg'); save(normal(g*.5+s*.35,.55),'plaster_n.jpg')
# brique. 1 dalle = 1.92 m : 8 x 24 rangs
def bricks(n,cols,rows,gap,off=.5):
    y,x=np.mgrid[:n,:n]/n; ry=y*rows; row=np.floor(ry); cx=x*cols+(row%2)*off; c=np.floor(cx)%cols; fx=cx%1; fy=ry%1; bw,bh=n/cols,n/rows
    e=np.minimum(np.minimum(fx,1-fx)*bw,np.minimum(fy,1-fy)*bh); return e,(row*cols+c).astype(int)
e,idb=bricks(N,8,24,2); t=rng.random(8*24+9)[idb]; t2=rng.random(8*24+9)[idb]; m=np.clip((e-2.2)/1.8,0,1); n1=spec(N,1.0,10,300)
col=np.array([.47,.27,.205])*(.82+.3*t[...,None])*(1+n1[...,None]*.05)+np.array([.05,.03,.0])*t2[...,None]; mort=np.array([.55,.52,.48])*(1+n1[...,None]*.04)
save(col*m[...,None]+mort*(1-m[...,None]),'brick_c.jpg'); save(normal(m*1.6+n1*.16+t*.3*m,1.),'brick_n.jpg')
# pavés / dalles de trottoir. 1 dalle = 2.4 m
e,idb=bricks(N,4,4,2,.5); t=rng.random(40)[idb]; m=np.clip((e-1.5)/2.2,0,1); n1=spec(N,1.0,10,400); b=spec(N,1.8,1,8)
v=(.47+.07*t+n1*.02+b*.02)*(.5+.5*m); save(rgb(v,(1,.975,.93)),'paving_c.jpg'); save(normal(m*1.5+n1*.12+t*.4*m,1.),'paving_n.jpg')
# peinture routière usée (alpha). 1 dalle = 4 m
w=spec(N,1.2,2,200)*.55+stone*(tone-.3)*1.1; a=np.clip((1.35-w-crack*2)*1.5,0,1); a=np.clip(a,.12,.97); im=np.dstack([np.full((N,N,3),.8)*(1+spec(N,1.4,2,40)[...,None]*.03),a]); Image.fromarray((np.clip(im,0,1)*255).astype('u1')).resize((512,512)).save(f'{OUT}/paint.png')
# tache d'huile / trace douce
n=256; y,x=np.mgrid[:n,:n]/n*2-1; rr=np.hypot(x,y)+spec(n,1.7,2,30)*.09; a=np.clip((.8-rr)*2.2,0,1)*(.6+.25*spec(n,1.3,3,50)); Image.fromarray((np.dstack([np.zeros((n,n,3))+.02,np.clip(a,0,1)*.85])*255).astype('u1')).save(f'{OUT}/stain.png')
# pierre de taille : assises de 75 cm, joints creux, coulures. 1 dalle = 3 m
def masked(e,g,s_): return np.clip((e-g)/s_,0,1)
e,idb=bricks(N,3,4,2,.5); t=rng.random(40)[idb]; t2=rng.random(40)[idb]; m=masked(e,2.,5.); n1=spec(N,1.1,8,400); b=spec(N,1.8,1,8); pit=np.clip(spec(N,.7,60,400)-1.7,0,1); f=np.hypot(*np.meshgrid(np.fft.fftfreq(N)*N*.12,np.fft.fftfreq(N)*N*2.2)); st=np.fft.ifft2(np.fft.fft2(rng.standard_normal((N,N)))/np.maximum(f,3)**1.3).real; st=(st-st.mean())/st.std()
v=(.8+.09*(t-.5)+n1*.018+b*.025+st*.016-pit*.12)*(.62+.38*m); c=np.dstack([v*(1+.03*(t2-.5)),v*.985,v*(.955-.04*(t2-.5))]); save(np.clip(c,0,1),'stone_c.jpg'); save(normal(m*2.2+n1*.16+t*.25*m-pit*1.2,1.),'stone_n.jpg')
# tuiles canal. 1 dalle = 3 m : 14 colonnes x 9 rangs
y,x=np.mgrid[:N,:N]/N; cx=x*14; col_=np.floor(cx); ry=y*9+(col_%2)*.06; row=np.floor(ry); fy=ry%1; hx=np.abs(np.sin(cx*np.pi)); t=rng.random(9*16+40)[((row%9)*14+col_%14).astype(int)]; n1=spec(N,1.2,6,300); h=hx**.7*(1.6-.5*fy)
v=(.6+.4*hx)*(.7+.3*np.clip(fy*9,0,1))*(.72+.3*t)*(1+n1*.06); c=np.dstack([v,v*(.97+.05*t),v*(.95+.08*t)]); save(np.clip(c*.86,0,1),'tile_c.jpg'); save(normal(h*3+n1*.12,1.6),'tile_n.jpg')
# usure à grande échelle, 1 dalle = 19 m : R fissures et joints de bitume, G auréoles, B rustines
def bands(k,seed,w,amp): d_,_,_=worley(N,k,seed); return np.clip(1-(d_[...,1]-d_[...,0]+spec(N,1.6,3,120)*amp*.35)/w,0,1)
g1=bands(9,31,2.6,5)*(spec(N,1.9,1,5)>-.1); g2=bands(70,32,1.5,3)*np.clip(spec(N,1.9,1,6)*2-1.2,0,1); alli=bands(420,33,1.6,1.5)*np.clip(spec(N,1.9,2,8)*2.5-3.2,0,1); R_=np.clip(g1*.9+g2*.9+alli,0,1); G_=np.clip(.5+spec(N,1.7,1,40)*.17,0,1); B_=np.clip(.5+spec(N,.9,20,400)*.16,0,1)
save(np.dstack([R_,G_,B_]),'grunge.jpg',90)
print({f:os.path.getsize(f'{OUT}/{f}')//1024 for f in sorted(os.listdir(OUT))})
