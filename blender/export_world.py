"""Export compact du niveau : city.bin + city.json, et carte de hauteur d'ombre solaire (sunh.png).
Sommet (24 octets) : pos u16x4 (w=métal) | normale i8x4 | uv f16x2 | lumière u8x4 (rvb racine, a=émission) | albédo u8x4 (rvb racine, a=rugosité)"""
import bpy, os, json, math, numpy as np, sys, re
from mathutils.bvhtree import BVHTree
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates
from PIL import Image
A=os.path.abspath('../web/assets'); bpy.ops.wm.open_mainfile(filepath=os.path.abspath('../out/blend/city.blend'))
src=open('city.py').read(); el,az=[float(v) for v in re.search(r'SUN_EL,SUN_AZ=math.radians\((\d+)\),math.radians\((\d+)\)',src).groups()]; el,az=math.radians(el),math.radians(az)
LMAX=3.0; buf=bytearray(); idx=bytearray(); out={'lmax':LMAX,'meshes':[]}
FAM=['plaster','brick','plain','glass','stone','tile']
def fam(n): return 'plaster' if n[:3]=='pl_' or n in('toit',) else 'brick' if n[:3]=='br_' else 'stone' if n[:3]=='pt_' else 'tile' if n[:3]=='tl_' else 'glass' if n[:5]=='verre' else 'plain'
def props(m):
    b=m.node_tree.nodes['Principled BSDF'].inputs; e=b['Emission Strength'].default_value; return np.array(b['Base Color'].default_value[:3]),b['Roughness'].default_value,b['Metallic'].default_value,min(e/5,1)
def arr(c,k,n,t='f4'): a=np.zeros(len(c)*n,t); c.foreach_get(k,a); return a.reshape(-1,n) if n>1 else a
for o in [o for o in bpy.data.objects if o.name.startswith('ville_') or o.name=='enseignes']:
    me=o.data; me.calc_loop_triangles(); co=arr(me.vertices,'co',3); li=arr(me.loops,'vertex_index',1,'i4'); lt=arr(me.polygons,'loop_total',1,'i4'); mi=np.repeat(arr(me.polygons,'material_index',1,'i4'),lt); nr=np.repeat(arr(me.polygons,'normal',3),lt,0)
    P=co[li]; uv=arr(me.uv_layers[0].data,'uv',2) if me.uv_layers else np.zeros((len(li),2),'f4'); L=np.load(f'../out/w_{o.name}.npy'); assert len(L)==len(li),(o.name,len(L),len(li))
    pr=[props(m) for m in me.materials]; alb=np.stack([p[0] for p in pr])[mi]; ro=np.array([p[1] for p in pr])[mi]; mt=np.array([p[2] for p in pr])[mi]; em=np.array([p[3] for p in pr])[mi]
    # vitrages : l'albédo transporte la taille de la baie, la pièce visible derrière et l'éclairage
    gi=np.array([int(m.name[5:-1]) if m.name[:5]=='verre' else -1 for m in me.materials])[mi]; gl=np.array([m.name[-1]=='L' for m in me.materials])[mi]; pid=np.repeat(np.arange(len(lt)),lt); mw=np.zeros((len(lt),2)); np.maximum.at(mw,pid,uv); mw=mw[pid]; G_=gi>=0
    alb=alb.copy(); ro=ro.copy(); em=em.copy(); alb[G_]=np.c_[mw[:,0]/16,mw[:,1]/8,gi/16+.02][G_]; ro[G_]=np.where(gl,1.,0.)[G_]; em[G_]=0
    X=np.c_[P[:,0],P[:,2],-P[:,1]]; Nn=np.c_[nr[:,0],nr[:,2],-nr[:,1]]; lo,hi=X.min(0),X.max(0); s=np.maximum(hi-lo,1e-3)
    v=np.zeros(len(X),dtype=[('p','<u2',4),('n','i1',4),('u','<f2',2),('l','u1',4),('a','u1',4)])
    v['p'][:,:3]=np.round((X-lo)/s*65535); v['p'][:,3]=mt*65535; v['n'][:,:3]=np.round(Nn*127); v['u']=uv; v['l'][:,:3]=np.round(np.sqrt(np.clip(L/LMAX,0,1))*255); v['l'][:,3]=em*255; v['a'][:,:3]=np.round(np.sqrt(np.clip(alb,0,1))*255); v['a'][:,3]=ro*255
    # soudure des sommets identiques
    raw=v.view((np.void,v.dtype.itemsize)).ravel(); u,first,inv=np.unique(raw,return_index=True,return_inverse=True); vv=v[first]
    tr=arr(me.loop_triangles,'loops',3,'i4'); tm=arr(me.loop_triangles,'material_index',1,'i4'); f=np.array([FAM.index(fam(m.name)) for m in me.materials])[tm]
    gr=[]; I=[]; 
    for k in range(6):
        t=inv.ravel()[tr[f==k]].ravel()
        if len(t): gr.append([sum(map(len,I)),len(t),k]); I.append(t)
    I=np.concatenate(I).astype('<u4'); out['meshes'].append(dict(name=o.name,lo=lo.tolist(),size=s.tolist(),vo=len(buf),vn=len(vv),io=len(idx),in_=len(I),groups=gr)); buf+=vv.tobytes(); idx+=I.tobytes()
# sols : flottants, deux jeux d'uv
G=[]
for nm in ('sol','marques','taches'):
    me=bpy.data.objects[nm].data; me.calc_loop_triangles(); co=arr(me.vertices,'co',3); li=arr(me.loops,'vertex_index',1,'i4'); nr=np.repeat(arr(me.polygons,'normal',3),arr(me.polygons,'loop_total',1,'i4'),0); u0=arr(me.uv_layers['UVMap'].data,'uv',2); u1=arr(me.uv_layers['LM'].data,'uv',2); tr=arr(me.loop_triangles,'loops',3,'i4'); tm=arr(me.loop_triangles,'material_index',1,'i4'); P=co[li]
    V=np.c_[P[:,0],P[:,2],-P[:,1],nr[:,0],nr[:,2],-nr[:,1],u0,u1].astype('<f4')
    for i,m in enumerate(me.materials):
        t=tr[tm==i].ravel(); 
        if not len(t): continue
        q,inv=np.unique(t,return_inverse=True); G.append(dict(name=m.name,vo=len(buf),vn=len(q),io=len(idx),in_=len(t))); buf+=V[q].tobytes(); idx+=inv.astype('<u4').tobytes()
out['ground']=G; out['ib']=len(buf); open(A+'/city.bin','wb').write(__import__('gzip').compress(bytes(buf)+bytes(idx),9)); out['lmGround']=json.load(open('../out/lm.json'))['lmMax']
# hauteur d'ombre : au-dessus de h(x,y) le soleil est visible
S=300.; res=.25; n=int(2*S/res); V=[];F=[]
for o in bpy.data.objects:
    if o.name.startswith('ville_'): k=len(V); V+=[tuple(v.co) for v in o.data.vertices]; F+=[tuple(i+k for i in p.vertices) for p in o.data.polygons]
cy=-40.; bvh=BVHTree.FromPolygons(V,F); H=np.zeros((n,n),'f4'); xs=-S+(np.arange(n)+.5)*res; ys=cy-S+(np.arange(n)+.5)*res
from mathutils import Vector
D=Vector((0,0,-1))
for j,y in enumerate(ys):
    for i,x in enumerate(xs):
        r=bvh.ray_cast(Vector((x,y,60)),D); H[j,i]=r[0].z if r[0] else 0
dx,dy=math.sin(az),math.cos(az); h=np.zeros_like(H); J,I2=np.mgrid[:n,:n].astype('f4')
for t in np.arange(.5,72,.5): h=np.maximum(h,map_coordinates(H,[J+dy*t/res,I2+dx*t/res],order=1,mode='nearest')-t*math.tan(el))
h=gaussian_filter(h,1.3); sol=H>1.2; i=distance_transform_edt(sol,return_distances=False,return_indices=True); h=h[i[0],i[1]]
Image.fromarray(np.round(np.clip(h/32,0,1)*255).astype('u1')[::-1]).save(A+'/tex/sunh.png'); out['sunh']=dict(S=S,cy=cy,max=32)
json.dump(out,open(A+'/city.json','w'),separators=(',',':')); print('OK',os.path.getsize(A+'/city.bin')//1024,'Ko', 'tris',len(idx)//12)
