"""Feuille de tôle froissée (simulation de tissu dans Blender) -> web/assets/tex/tole.jpg : R,G = pente, B = arêtes vives. Texture raccordable."""
import bpy, bmesh, numpy as np, os, math, time
from scipy.interpolate import LinearNDInterpolator
from scipy.ndimage import gaussian_filter
ICI=os.path.dirname(os.path.abspath(__file__)); t0=time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); N=150; F=40
b=bmesh.new(); bmesh.ops.create_grid(b,x_segments=N,y_segments=N,size=.5); rng=np.random.default_rng(3); ph=rng.random((14,3))*6.28; fr=rng.normal(0,14,(14,2))
for v in b.verts: v.co.z=sum(math.sin(v.co.x*f[0]+v.co.y*f[1]+p[0]) for f,p in zip(fr,ph))*.0011
me=bpy.data.meshes.new('f'); b.to_mesh(me); b.free(); o=bpy.data.objects.new('f',me); sc=bpy.context.scene; sc.collection.objects.link(o)
g=o.vertex_groups.new(name='p'); X=np.array([v.co[:] for v in me.vertices]); bord=np.abs(X[:,:2]).max(1)>.4985
for i in np.where(bord)[0]: g.add([int(i)],1,'REPLACE')
o.shape_key_add(name='a'); k=o.shape_key_add(name='b')
for i in np.where(bord)[0]: k.data[i].co=(X[i,0]*.87,X[i,1]*.88,0)
k.value=0; k.keyframe_insert('value',frame=1); k.value=1; k.keyframe_insert('value',frame=F)
for z in (-1,1):
    b=bmesh.new(); bmesh.ops.create_grid(b,x_segments=1,y_segments=1,size=.9); m2=bpy.data.meshes.new('p'); b.to_mesh(m2); b.free(); q=bpy.data.objects.new('p',m2); q.location=(0,0,z*.055); q.rotation_euler=(math.pi if z>0 else 0,0,0); sc.collection.objects.link(q); q.modifiers.new('c','COLLISION'); q.collision.thickness_outer=.004; q.collision.thickness_inner=.05; q.collision.cloth_friction=5
m=o.modifiers.new('t','CLOTH'); S=m.settings; S.quality=8; S.mass=.3; S.air_damping=8; S.tension_stiffness=S.compression_stiffness=300; S.shear_stiffness=160; S.bending_model='ANGULAR'; S.bending_stiffness=.9; S.bending_damping=.5; S.tension_damping=S.compression_damping=25; S.vertex_group_mass='p'; S.pin_stiffness=50; S.effector_weights.gravity=0; m.collision_settings.distance_min=.004; m.collision_settings.collision_quality=3; m.point_cache.frame_end=F+4; sc.frame_end=F+4
for f in range(1,F+5): sc.frame_set(f)
e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; V=np.empty(len(e.vertices)*3); e.vertices.foreach_get('co',V); V=V.reshape(-1,3); print('hauteur',V[:,2].min(),V[:,2].max(),time.time()-t0)
R=640; l=.385; u=np.linspace(-l,l,R); gx,gy=np.meshgrid(u,u); H=LinearNDInterpolator(V[:,:2],V[:,2])(gx,gy); H=gaussian_filter(np.nan_to_num(H),1.1)
# raccord : fondu des bords
T=512; w=R-T; H-=gaussian_filter(H,120)
def bou(H):
    a=np.linspace(0,1,w)[None,:]; Y=H[:,:T].copy(); Y[:,:w]=H[:,:w]*a+H[:,T:T+w]*(1-a); return Y
H=bou(bou(H).T).T; px=2*l/R; dx=(np.roll(H,-1,1)-np.roll(H,1,1))/(2*px); dy=(np.roll(H,-1,0)-np.roll(H,1,0))/(2*px); f=lambda a,s: gaussian_filter(a,s,mode='wrap')
c=np.abs(f(H,1.2)*2-f(H,3.2)*2)/px; c=np.clip(c/np.percentile(c,99),0,1); I=np.stack([.5+.5*np.clip(dx/1.6,-1,1),.5-.5*np.clip(dy/1.6,-1,1),c],-1); print('pente',np.percentile(np.abs(dx),[50,90,99]))
im=bpy.data.images.new('t',T,T); im.colorspace_settings.name='Non-Color'; a=np.ones((T,T,4),'f4'); a[...,:3]=I; im.pixels.foreach_set(a.ravel()); sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=90; sc.view_settings.view_transform='Raw'; im.save_render(f'{ICI}/../web/assets/tex/tole.jpg',scene=sc); print('OK',time.time()-t0)
