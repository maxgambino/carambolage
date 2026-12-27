"""Rendu Cycles des volumes. usage: explosion_render.py i n (part i sur n)"""
import bpy, sys, os, math, time, glob
i,n=int(sys.argv[1]),int(sys.argv[2]); PX=int(os.environ.get('PX',256)); SPP=int(os.environ.get('SPP',24))
V=os.path.abspath('../out/vdb'); out=os.path.abspath('../out/explo'); os.makedirs(out,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
import addon_utils; addon_utils.enable('cycles')
mat=bpy.data.materials.new('v'); mat.use_nodes=True; nt=mat.node_tree; nt.nodes.clear(); N=nt.nodes.new; Lk=nt.links.new
o=N('ShaderNodeOutputMaterial'); p=N('ShaderNodeVolumePrincipled'); Lk(p.outputs[0],o.inputs['Volume'])
def at(nm): a=N('ShaderNodeAttribute'); a.attribute_name=nm; return a.outputs['Fac']
def ma(op,a,b): m=N('ShaderNodeMath'); m.operation=op; Lk(a,m.inputs[0]); m.inputs[1].default_value=b; return m.outputs[0]
Lk(ma('MULTIPLY',ma('POWER',at('density'),1.3),16),p.inputs['Density']); p.inputs['Density Attribute'].default_value=''
p.inputs['Color'].default_value=(.3,.28,.265,1); p.inputs['Anisotropy'].default_value=.15
T=at('temperature'); r=N('ShaderNodeValToRGB'); e=r.color_ramp.elements
e[0].position=.2; e[0].color=(0,0,0,1); e[1].position=1; e[1].color=(1,.6,.2,1); x=e.new(.42); x.color=(.5,.05,.004,1); x=e.new(.72); x.color=(1,.24,.03,1)
Lk(ma('MULTIPLY',T,.95),r.inputs[0]); Lk(r.outputs[0],p.inputs['Emission Color']); Lk(ma('MULTIPLY',ma('POWER',T,3.2),30),p.inputs['Emission Strength'])
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; b=w.node_tree.nodes['Background']; b.inputs[0].default_value=(.6,.7,.9,1); b.inputs[1].default_value=.7
s=bpy.data.lights.new('s','SUN'); s.energy=5; s.color=(1,.84,.66); so=bpy.data.objects.new('s',s); so.rotation_euler=(math.radians(48),0,math.radians(40)); sc.collection.objects.link(so)
c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=8.4; co=bpy.data.objects.new('c',c); co.location=(4,-20,4.7); co.rotation_euler=(math.radians(89),0,0); sc.collection.objects.link(co); sc.camera=co
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=SPP; sc.cycles.use_denoising=True; sc.cycles.volume_step_rate=2; sc.cycles.volume_bounces=1; sc.render.threads_mode='FIXED'; sc.render.threads=max(1,4//n)
sc.render.film_transparent=True; sc.render.resolution_x=sc.render.resolution_y=PX
sc.render.image_settings.file_format='OPEN_EXR'; sc.render.image_settings.color_mode='RGBA'
fr=[int(f) for f in os.environ['FR'].split(',')] if 'FR' in os.environ else range(1,65)
for f in list(fr)[i::n]:
    t=time.time(); v=bpy.data.volumes.new('v'); v.filepath=f'{V}/e{f:03d}.vdb'; vo=bpy.data.objects.new('v',v); vo.location=(0,0,0); sc.collection.objects.link(vo); v.materials.append(mat)
    sc.render.filepath=f'{out}/f{f:03d}.exr'; bpy.ops.render.render(write_still=True); bpy.data.objects.remove(vo); print('frame',f,round(time.time()-t,1),flush=True)
