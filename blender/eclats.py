"""Débris de carrosserie (plastique, tôle, optiques, visserie) -> web/assets/eclats.glb ; fissures de vitrage -> web/assets/tex/fissures.jpg"""
import bpy, bmesh, math, os, numpy as np
from mathutils import Vector, noise
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
ICI=os.path.dirname(os.path.abspath(__file__)); bpy.ops.wm.read_factory_settings(use_empty=True); rng=np.random.default_rng(12); sc=bpy.context.scene
def plaque(nom,L,l,ep,courbe,plis,dents,n=9):
    """éclat au contour déchiqueté, cintré et plié"""
    a=np.sort(rng.random(dents))*6.283; r=1+rng.uniform(-.42,.18,dents); b=bmesh.new(); pts=[Vector((math.cos(t)*L/2*k,math.sin(t)*l/2*k,0)) for t,k in zip(a,r)]; f=b.faces.new([b.verts.new(p) for p in pts]); bmesh.ops.triangulate(b,faces=[f]); bmesh.ops.subdivide_edges(b,edges=b.edges[:],cuts=2,use_grid_fill=True)
    g=bmesh.ops.solidify(b,geom=b.faces[:],thickness=ep); axe=rng.uniform(-1,1,2); axe/=np.hypot(*axe); s=rng.uniform(0,50)
    for v in b.verts:
        u=v.co.x/L; w=v.co.x*axe[0]+v.co.y*axe[1]; v.co.z+=courbe*(u*u*4-.3)*L*.25+plis*max(0,w-.01)*1.1+noise.noise(Vector((v.co.x*9,v.co.y*9,s)))*plis*L*.25
    me=bpy.data.meshes.new(nom); b.to_mesh(me); b.free(); o=bpy.data.objects.new(nom,me); sc.collection.objects.link(o); me.shade_auto_smooth if 0 else None
    c=sum((Vector(p.co) for p in me.vertices),Vector())/len(me.vertices)
    for p in me.vertices: p.co-=c
    print(nom,len(me.polygons)); return o
plaque('plast0',.46,.15,.005,.35,.18,11); plaque('plast1',.28,.17,.005,.2,.5,9); plaque('plast2',.17,.09,.004,.1,.3,8)
plaque('tole0',.42,.26,.003,.25,.75,12); plaque('tole1',.24,.14,.003,.1,.9,9)
plaque('optique0',.12,.08,.008,.3,.1,7); plaque('optique1',.06,.045,.007,.1,.1,6)
b=bmesh.new(); bmesh.ops.create_cone(b,cap_ends=True,segments=8,radius1=.012,radius2=.012,depth=.24)
for v in b.verts: v.co.x+=(v.co.z*4)**2*.05
bmesh.ops.create_cone(b,cap_ends=True,segments=6,radius1=.028,radius2=.028,depth=.02); me=bpy.data.meshes.new('barre'); b.to_mesh(me); b.free(); o=bpy.data.objects.new('barre',me); o.rotation_euler=(math.pi/2,0,0); sc.collection.objects.link(o)
bpy.ops.export_scene.gltf(filepath=f'{ICI}/../web/assets/eclats.glb',export_format='GLB',export_apply=True,export_texcoords=False,export_animations=False,export_yup=True,export_materials='NONE')
# fissures : R = étoile d'impact (rayons + cercles brisés), G = verre granité raccordable
T=512; y,x=np.mgrid[0:T,0:T]/T-.5; ang=np.arctan2(y,x); d=np.hypot(x,y); R=np.zeros((T,T)); n=26; rays=np.sort(rng.random(n)*6.283-3.1416); jit=gaussian_filter(rng.normal(size=(T,T)),5); jit/=jit.std(); a2=ang+jit*.035
for r in rays:
    da=np.abs((a2-r+math.pi)%(2*math.pi)-math.pi)*d; lg=rng.uniform(.22,.52); R=np.maximum(R,np.exp(-(da/.0016)**2)*np.clip((lg-d)/.08,0,1))
sect=np.searchsorted(rays,a2.ravel()).reshape(T,T)%n; rr=rng.random((n,40))
for k in range(1,15):
    rad=.012*k**1.35*(1+(rr[sect,k]-.5)*.22); on=rr[sect,k+15]>.12+k*.045; R=np.maximum(R,np.exp(-((d-rad)/.0017)**2)*on)
R=np.maximum(R,np.exp(-(d/.022)**2)); P=rng.random((900,2)); Q=np.concatenate([P+[i,j] for i in(-1,0,1) for j in(-1,0,1)]); dd,_=cKDTree(Q).query(np.c_[(x+.5).ravel(),(y+.5).ravel()],k=2); G=np.exp(-((dd[:,1]-dd[:,0])/.0045)**2).reshape(T,T)
im=bpy.data.images.new('f',T,T); im.colorspace_settings.name='Non-Color'; A=np.ones((T,T,4),'f4'); A[...,0]=R; A[...,1]=G; A[...,2]=0; im.pixels.foreach_set(A.ravel()); sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=88; sc.view_settings.view_transform='Raw'; im.save_render(f'{ICI}/../web/assets/tex/fissures.jpg',scene=sc); print('OK')
