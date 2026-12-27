import bpy, numpy as np, os
from PIL import Image
A=np.zeros((1024,2048,3),'f4')
for k in range(16):
    i=bpy.data.images.load(os.path.abspath(f'../out/rooms/{k}.hdr')); i.colorspace_settings.name='Non-Color'; a=np.zeros(512*256*4,'f4'); i.pixels.foreach_get(a); a=a.reshape(256,512,4)[::-1,:,:3]; m=np.percentile(a.mean(2),60); a=a*(.32/max(m,1e-3)); y,x=k//4*256,k%4*512; A[y:y+256,x:x+512]=a; print(k,round(float(m),3),end=' ')
A=np.clip(A,0,3)/3; Image.fromarray((np.sqrt(A)*255+.5).astype('u1')).save(os.path.abspath('../web/assets/tex/rooms.jpg'),quality=90); print(os.path.getsize('../web/assets/tex/rooms.jpg')//1024,'Ko')
