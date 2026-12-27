"""planche 8x8 de l'explosion : explo.webp (RVBA prémultiplié ramené en droit) """
import bpy,numpy as np,os
from PIL import Image
P=256; S=np.zeros((8*P,8*P,4),'f4')
for k in range(64):
    i=bpy.data.images.load(os.path.abspath(f'../out/explo/f{k+1:03d}.exr')); a=np.array(i.pixels[:],'f4').reshape(P,P,4)[::-1]
    y,x=np.mgrid[:P,:P]/(P-1); e=np.clip(np.minimum(np.minimum(x,1-x)*14,y*14),0,1)*np.clip((1-y)*10,0,1); a=a*e[...,None]
    S[k//8*P:(k//8+1)*P,k%8*P:(k%8+1)*P]=a
# rvb = tone-map doux, alpha = opacité réelle ; le feu (alpha faible) reste additif côté shader
al=np.clip(S[...,3],0,1); c=1-np.exp(-np.maximum(S[...,:3],0)*.9); np.set_printoptions(precision=3); print('max',S[...,:3].max(),'alpha feu',al[P//2:P,3*P:4*P].max())
Image.fromarray((np.dstack([np.clip(c,0,1)**(1/2.2),al])*255+.5).astype('u1')).save('../web/assets/tex/explo.webp',quality=90,exact=True); print('OK',os.path.getsize('../web/assets/tex/explo.webp')//1024,'Ko')
