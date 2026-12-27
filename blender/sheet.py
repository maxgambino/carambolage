"""planche d'images d'une simulation : sheet.py nom pixels colonnes lignes [première image] [fondu de boucle]
R, V, B = flamme, cœur chaud, fumée éclairée (compression douce), A = opacité"""
import bpy,numpy as np,os,sys
from PIL import Image
nom,P,C,R=sys.argv[1],*map(int,sys.argv[2:5]); f0=int(sys.argv[5]) if len(sys.argv)>5 else 1; bo=int(sys.argv[6]) if len(sys.argv)>6 else 0; n=C*R
def lire(k):
    i=bpy.data.images.load(os.path.abspath(f'../out/ex_{nom}/f{k:03d}.exr')); a=np.zeros(P*P*4,'f4'); i.pixels.foreach_get(a); a=a.reshape(P,P,4)[::-1]; bpy.data.images.remove(i); return a
y,x=np.mgrid[:P,:P]/(P-1); e=(np.clip(np.minimum(x,1-x)*14,0,1)*np.clip((1-y)*(10 if not bo else 30),0,1)*np.clip(y*10,0,1))[...,None]; S=np.zeros((R*P,C*P,4),'f4')
for k in range(n):
    a=lire(f0+k)
    if bo and k<bo: w=(k+.5)/bo; a=a*w+lire(f0+n+k)*(1-w)          # la fin rejoint le début
    S[k//C*P:(k//C+1)*P,k%C*P:(k%C+1)*P]=a*e
al=np.clip(S[...,3],0,1); print('max',S.reshape(-1,4).max(0).round(2),'p99.5',np.percentile(S.reshape(-1,4),99.5,axis=0).round(2)); c=1-np.exp(-np.maximum(S[...,:3],0)*np.array([.5,.35,.9])); f=f'../web/assets/tex/feu_{nom}.webp'
Image.fromarray((np.dstack([np.clip(c,0,1)**(1/2.2),al])*255+.5).astype('u1')).save(f,quality=86,exact=True,method=5); print('OK',nom,os.path.getsize(f)//1024,'Ko')
