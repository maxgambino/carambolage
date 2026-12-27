import bpy,sys,numpy as np
from PIL import Image
fs=sys.argv[2:]; ims=[]
for f in fs:
    i=bpy.data.images.load(f); w,h=i.size; a=np.array(i.pixels[:],'f4').reshape(h,w,4)[::-1]; bg=np.array([.35,.45,.6])
    c=a[...,:3]+bg*(1-a[...,3:]); c=1-np.exp(-c*1.1); ims.append((np.clip(c,0,1)**(1/2.2)*255).astype('u1'))
Image.fromarray(np.hstack(ims)).save(sys.argv[1])
