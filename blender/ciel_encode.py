"""range le ciel rendu (flottant) dans une image légère : hautes lumières comprimées, racine carrée sur 8 bits, léger tramage. ciel_encode.py entree.npy sortie.webp"""
import sys, numpy as np
from PIL import Image
a=np.nan_to_num(np.load(sys.argv[1]).astype('f4')); L=a.max(2,keepdims=True); k=np.where(L>.9,.9+(L-.9)*.42,L)/np.maximum(L,1e-4); a=a*k
g=a@np.array([.3,.59,.11],'f4'); a=np.clip(g[...,None]+(a-g[...,None])*1.12,0,None)
h=a.shape[0]; e=np.random.default_rng(3).random(a.shape)-.5; im=np.clip(np.sqrt(np.clip(a/3,0,1))*255+e,0,255).astype('u1'); Image.fromarray(im).save(sys.argv[2],quality=88,method=6); print(im.shape,im.max())
