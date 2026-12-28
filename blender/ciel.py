"""Ciel du jeu : de vrais nuages en volume, éclairés par le soleil de la scène, rendus par Cycles dans une demi-sphère.
usage : ciel.py <largeur> <échantillons> <sortie.npy> [seuil] [x0 x1 : bande en fraction de largeur]     1 unité = 1 km"""
import bpy, sys, math, os, numpy as np, addon_utils
from mathutils import Vector
W,SPP,OUT=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]; SEUIL=float(sys.argv[4]) if len(sys.argv)>4 else .618; X0,X1=[float(v) for v in sys.argv[5:7]] if len(sys.argv)>6 else (0,1)
src=open('city.py').read(); import re
el,az=[math.radians(float(v)) for v in re.search(r'SUN_EL,SUN_AZ=math.radians\((\d+)\),math.radians\((\d+)\)',src).groups()]; SUN=Vector((math.sin(az)*math.cos(el),math.cos(az)*math.cos(el),math.sin(el)))
bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable('cycles'); sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.device='CPU'
s=bpy.data.lights.new('sun','SUN'); s.energy=11.5; s.color=(1,.83,.64); s.angle=math.radians(1.2); o=bpy.data.objects.new('sun',s); o.rotation_euler=SUN.to_track_quat('Z','Y').to_euler(); sc.collection.objects.link(o)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; t=nt.nodes.new('ShaderNodeTexSky'); t.sky_type='NISHITA'; t.sun_disc=False; t.sun_elevation=el; t.sun_rotation=az; t.dust_density=1.4; t.air_density=1.05; t.ozone_density=1.9; nt.links.new(t.outputs[0],nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value=.16
m=bpy.data.materials.new('nuage'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); N=nt.nodes.new; L=nt.links.new
def ma(op,a,b=None,c=None,clamp=False):
    n=N('ShaderNodeMath'); n.operation=op; n.use_clamp=clamp
    for i,v in enumerate((a,b,c)):
        if v is None: continue
        if isinstance(v,(int,float)): n.inputs[i].default_value=v
        else: L(v,n.inputs[i])
    return n.outputs[0]
g=N('ShaderNodeNewGeometry'); sp=N('ShaderNodeSeparateXYZ'); L(g.outputs['Position'],sp.inputs[0]); x,y,z=sp.outputs
def noise(sc_,det,off,rough=.55,dis=0.):
    mp=N('ShaderNodeMapping'); mp.inputs['Location'].default_value=off; L(g.outputs['Position'],mp.inputs[0]); n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=sc_; n.inputs['Detail'].default_value=det; n.inputs['Roughness'].default_value=rough; n.inputs['Distortion'].default_value=dis; L(mp.outputs[0],n.inputs[0]); return n.outputs[0]
def step(v,a,b):
    n=N('ShaderNodeMapRange'); n.interpolation_type='SMOOTHSTEP'; L(v,n.inputs[0]); n.inputs[1].default_value=a; n.inputs[2].default_value=b; return n.outputs[0]
# cumulus : base plate à 1,5 km, sommets bourgeonnants ; la couverture varie à grande échelle, le bord est rongé par un bruit fin
GR=tuple(float(v) for v in os.environ.get('GROS','20,15,0').split(',')); Z0,Z1=1.5,3.0; h=ma('DIVIDE',ma('SUBTRACT',z,Z0),Z1-Z0); gros=noise(.16,2,GR); corps=noise(.8,3,(1.2,4.4,.3),.5); fin=noise(2.6,9,(5,2,8),.66,.3)
f=ma('ADD',ma('ADD',ma('MULTIPLY',corps,.72),ma('MULTIPLY',gros,.42)),ma('MULTIPLY',fin,.34)); f=ma('SUBTRACT',f,ma('MULTIPLY',ma('POWER',ma('MAXIMUM',h,0.),1.25),.33)); d=ma('MULTIPLY',step(f,SEUIL+.155,SEUIL+.18),step(h,.0,.06)); d=ma('MULTIPLY',d,ma('MULTIPLY_ADD',fin,44.,10.))
v=N('ShaderNodeVolumeScatter'); v.inputs['Color'].default_value=(.985,.985,.99,1); v.inputs['Anisotropy'].default_value=.55; L(d,v.inputs['Density']); out=N('ShaderNodeOutputMaterial'); L(v.outputs[0],out.inputs['Volume'])
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,0,(Z0+Z1)/2)); c=bpy.context.object; c.scale=(64,64,Z1-Z0); c.data.materials.append(m)
# voile de cirrus, tout en haut : une nappe mince striée par le vent
m2=bpy.data.materials.new('cirrus'); m2.use_nodes=True; nt=m2.node_tree; nt.nodes.clear(); N=nt.nodes.new; L=nt.links.new; g=N('ShaderNodeNewGeometry'); mp=N('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(.035,.16,1); mp.inputs['Rotation'].default_value=(0,0,.5); L(g.outputs['Position'],mp.inputs[0]); n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=1.; n.inputs['Detail'].default_value=9; n.inputs['Roughness'].default_value=.66; n.inputs['Distortion'].default_value=1.1; L(mp.outputs[0],n.inputs[0]); k=step(n.outputs[0],.48,.86); e=N('ShaderNodeEmission'); e.inputs[0].default_value=(1.5,1.42,1.36,1); tr=N('ShaderNodeBsdfTransparent'); mx=N('ShaderNodeMixShader'); L(ma('MULTIPLY',k,.55),mx.inputs[0]); L(tr.outputs[0],mx.inputs[1]); L(e.outputs[0],mx.inputs[2]); out=N('ShaderNodeOutputMaterial'); L(mx.outputs[0],out.inputs['Surface'])
bpy.ops.mesh.primitive_plane_add(size=160,location=(0,0,9)); p=bpy.context.object; p.data.materials.append(m2); p.visible_shadow=False; p.visible_diffuse=False; p.visible_volume_scatter=False
# le sol renvoie la lumière sous les nuages (hors champ : la caméra ne voit que le ciel)
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.05)); q=bpy.context.object; m3=bpy.data.materials.new('sol'); m3.use_nodes=True; m3.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.42,.4,.36,1); q.data.materials.append(m3)
c=bpy.data.cameras.new('c'); c.type='PANO'; c.panorama_type='EQUIRECTANGULAR'; c.latitude_min=0; c.latitude_max=math.pi/2; c.longitude_min=-math.pi+2*math.pi*X0; c.longitude_max=-math.pi+2*math.pi*X1; o=bpy.data.objects.new('c',c); sc.collection.objects.link(o); sc.camera=o; o.location=(0,0,.01); o.rotation_euler=(math.pi/2,0,-math.pi/2)
C=sc.cycles; C.samples=SPP; C.use_adaptive_sampling=True; C.adaptive_threshold=.03; C.use_denoising=True; C.max_bounces=24; C.volume_bounces=24; C.volume_step_rate=.035; C.volume_max_steps=1024; C.sample_clamp_indirect=6; sc.render.resolution_x=round(W*(X1-X0)); sc.render.resolution_y=W//4; sc.render.threads_mode='FIXED'; sc.render.threads=3; sc.render.image_settings.file_format='OPEN_EXR'; sc.render.filepath=OUT+'.exr'; bpy.ops.render.render(write_still=True)
i=bpy.data.images.load(OUT+'.exr'); i.colorspace_settings.name='Non-Color'; w,h=i.size; a=np.zeros(w*h*4,'f4'); i.pixels.foreach_get(a); np.save(OUT,a.reshape(h,w,4)[::-1,:,:3].astype('f2')); print('OK',w,h,a.max(),flush=True)
