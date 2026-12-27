"""Export compact du circuit : circuit.bin + circuit.json, même format que la ville, sols compris (la lumière est portée par les sommets).
sunhc.png : rouge = hauteur d'ombre du soleil, vert = ouverture sur le ciel (0 au fond du tunnel)"""
import re,sys
src=open('export_world.py').read(); src=src[:src.index('for o in [o for o in bpy.data.objects')].replace('city.blend','circuit.blend'); exec(src)
import piste as P_
from mathutils import Vector
FAM+=['route','pave','marque','tache']
def fam(n): return 'route' if n[:3]=='as_' else 'pave' if n[:3]=='pv_' else 'marque' if n=='marque' else 'tache' if n=='tache' else 'plaster' if n[:3]=='pl_' or n=='toit' else 'brick' if n[:3]=='br_' else 'stone' if n[:3]=='pt_' else 'tile' if n[:3]=='tl_' else 'glass' if n[:5]=='verre' else 'plain'
for o in sorted([o for o in bpy.data.objects if o.type=='MESH'],key=lambda o:o.name):
    me=o.data; me.calc_loop_triangles(); co=arr(me.vertices,'co',3); li=arr(me.loops,'vertex_index',1,'i4'); lt=arr(me.polygons,'loop_total',1,'i4'); mi=np.repeat(arr(me.polygons,'material_index',1,'i4'),lt); nr=np.repeat(arr(me.polygons,'normal',3),lt,0)
    P=co[li]; uv=arr(me.uv_layers[0].data,'uv',2) if me.uv_layers else np.zeros((len(li),2),'f4'); L=np.load(f'../out/w_{o.name}.npy'); assert len(L)==len(li),(o.name,len(L),len(li))
    pr=[props(m) for m in me.materials]; alb=np.stack([p[0] for p in pr])[mi].copy(); ro=np.array([p[1] for p in pr])[mi].copy(); mt=np.array([p[2] for p in pr])[mi]; em=np.array([p[3] for p in pr])[mi].copy()
    gi=np.array([int(m.name[5:-1]) if m.name[:5]=='verre' else -1 for m in me.materials])[mi]; gl=np.array([m.name[-1]=='L' for m in me.materials])[mi]; pid=np.repeat(np.arange(len(lt)),lt); mw=np.zeros((len(lt),2)); np.maximum.at(mw,pid,uv); mw=mw[pid]; G_=gi>=0
    alb[G_]=np.c_[mw[:,0]/16,mw[:,1]/8,gi/16+.02][G_]; ro[G_]=np.where(gl,1.,0.)[G_]; em[G_]=0
    # sols : textures répétées, on ramène les coordonnées près de zéro pour garder la précision des demi-flottants
    X=np.c_[P[:,0],P[:,2],-P[:,1]]; Nn=np.c_[nr[:,0],nr[:,2],-nr[:,1]]; lo,hi=X.min(0),X.max(0); s=np.maximum(hi-lo,1e-3); sol=np.array([fam(m.name) in('route','pave','marque','tache') for m in me.materials])[mi]; mn=np.full((len(lt),2),1e9); np.minimum.at(mn,pid,uv); uv=uv.copy(); uv[sol,1]-=(np.floor(mn[pid][:,1]/4)*4)[sol]
    v=np.zeros(len(X),dtype=[('p','<u2',4),('n','i1',4),('u','<f2',2),('l','u1',4),('a','u1',4)])
    v['p'][:,:3]=np.round((X-lo)/s*65535); v['p'][:,3]=mt*65535; v['n'][:,:3]=np.round(Nn*127); v['u']=uv; v['l'][:,:3]=np.round(np.sqrt(np.clip(L/LMAX,0,1))*255); v['l'][:,3]=em*255; v['a'][:,:3]=np.round(np.sqrt(np.clip(alb,0,1))*255); v['a'][:,3]=ro*255
    raw=v.view((np.void,v.dtype.itemsize)).ravel(); u,first,inv=np.unique(raw,return_index=True,return_inverse=True); vv=v[first]; tr=arr(me.loop_triangles,'loops',3,'i4'); tm=arr(me.loop_triangles,'material_index',1,'i4'); f=np.array([FAM.index(fam(m.name)) for m in me.materials])[tm]; gr=[]; I=[]
    for k in range(len(FAM)):
        t=inv.ravel()[tr[f==k]].ravel()
        if len(t): gr.append([sum(map(len,I)),len(t),k]); I.append(t)
    I=np.concatenate(I).astype('<u4'); out['meshes'].append(dict(name=o.name,lo=[round(x,4) for x in lo.tolist()],size=[round(x,4) for x in s.tolist()],vo=len(buf),vn=len(vv),io=len(idx),in_=len(I),groups=gr)); buf+=vv.tobytes(); idx+=I.tobytes()
out['ib']=len(buf); open(A+'/circuit.bin','wb').write(__import__('gzip').compress(bytes(buf)+bytes(idx),9)); out.update(json.load(open('../out/circuit_lv.json')))
# hauteur d'ombre du soleil
S,cy,res=520.,20.,.5; n=int(2*S/res); V=[];F=[]
for o in bpy.data.objects:
    if o.name.startswith('ville_'): k=len(V); V+=[tuple(v.co) for v in o.data.vertices]; F+=[tuple(i+k for i in p.vertices) for p in o.data.polygons]
bvh=BVHTree.FromPolygons(V,F); H=np.zeros((n,n),'f4'); xs=-S+(np.arange(n)+.5)*res; ys=cy-S+(np.arange(n)+.5)*res
from scipy.spatial import cKDTree
GX,GY=np.meshgrid(xs,ys); T=cKDTree(P_.XY); d,i=T.query(np.c_[GX.ravel(),GY.ravel()],workers=-1); d=d.reshape(n,n); s=i.reshape(n,n)*P_.PAS; D=Vector((0,0,-1))
for j,i in zip(*np.nonzero(d<75)): r=bvh.ray_cast(Vector((xs[i],ys[j],90)),D); H[j,i]=max(r[0].z,0) if r[0] else 0
dx,dy=math.sin(az),math.cos(az); h=np.zeros_like(H); J,I2=np.mgrid[:n,:n].astype('f4'); t0,t1=P_.TUNNEL; tun=(d<12.3)&(s>t0)&(s<t1); route=(d<12.4)&~tun
for t in np.arange(.5,80,.5): h=np.maximum(h,map_coordinates(H,[J+dy*t/res,I2+dx*t/res],order=1,mode='nearest')-t*math.tan(el))
h=gaussian_filter(h,.8); sol=(H>1.2)&~route&~tun; k=distance_transform_edt(sol,return_distances=False,return_indices=True); h=h[k[0],k[1]]; h[tun]=32
c=np.where(tun,1-np.clip(np.minimum(s-t0,t1-s)/14,0,1),1.); c=gaussian_filter(c,1.); c=np.where(d<11.9,c,np.where(d<16,c,1))
im=np.dstack([np.round(np.clip(h/32,0,1)*255),np.round(c*255),np.zeros_like(h)]).astype('u1')[::-1]; Image.fromarray(im).save(A+'/tex/sunhc.png',optimize=True); out['sunh']=dict(S=S,cy=cy,max=32); json.dump(out,open(A+'/circuit.json','w'),separators=(',',':')); print('OK',os.path.getsize(A+'/circuit.bin')//1024,'Ko, tris',len(idx)//12,'json',os.path.getsize(A+'/circuit.json')//1024,'sunhc',os.path.getsize(A+'/tex/sunhc.png')//1024)
