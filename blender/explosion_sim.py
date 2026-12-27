"""Simulation Mantaflow d'une explosion -> planche d'images (flipbook) RGBA."""
import bpy, sys, os, math, time
out=os.path.abspath('../out/explo'); os.makedirs(out,exist_ok=True)
RES=int(os.environ.get('RES',72)); END=int(os.environ.get('END',64)); PX=int(os.environ.get('PX',256)); SPP=int(os.environ.get('SPP',24))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.frame_start=1; sc.frame_end=END
def cube(n,s,l):
    bpy.ops.mesh.primitive_cube_add(size=1,location=l); o=bpy.context.object; o.name=n; o.scale=s; bpy.ops.object.transform_apply(location=False,scale=True); return o
dom=cube('dom',(8,8,8),(0,0,3.6))
m=dom.modifiers.new('f','FLUID'); m.fluid_type='DOMAIN'; d=m.domain_settings
d.domain_type='GAS'; d.resolution_max=RES; d.use_noise=True; d.noise_scale=2; d.noise_strength=1.2
d.cache_directory=os.path.join(out,'cache'); d.cache_type='ALL'; d.cache_frame_start=1; d.cache_frame_end=END
d.vorticity=.35; d.alpha=.6; d.beta=2.2; d.burning_rate=.55; d.flame_smoke=1.6; d.flame_vorticity=.7; d.flame_max_temp=2.2; d.flame_ignition=1.2
d.use_dissolve_smoke=True; d.dissolve_speed=55; d.use_adaptive_domain=False; d.time_scale=1.0
d.flame_smoke_color=(.12,.11,.1)
import random; random.seed(4)
def flow(l,r,v,f0,f1,fuel):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=r,location=l,subdivisions=3); o=bpy.context.object
    m=o.modifiers.new('f','FLUID'); m.fluid_type='FLOW'; s=m.flow_settings
    s.flow_type='BOTH'; s.flow_behavior='INFLOW'; s.fuel_amount=fuel; s.temperature=2.5; s.density=.7
    s.use_initial_velocity=True; s.velocity_factor=0; s.velocity_normal=3.0; s.velocity_coord=v
    s.use_inflow=True; s.keyframe_insert('use_inflow',frame=f0); s.use_inflow=False; s.keyframe_insert('use_inflow',frame=f1)
    o.hide_render=True
flow((0,0,.9),.75,(0,0,3),1,6,2.2)
for i in range(7):
    a=i/7*math.tau+random.random(); r=.55+.4*random.random()
    flow((math.cos(a)*r,math.sin(a)*r,.7+random.random()*.9),.32+.2*random.random(),(math.cos(a)*5,math.sin(a)*5,2+random.random()*5),1,4+i%3,1.8)
# sol = fond du domaine
t=time.time(); bpy.context.view_layer.objects.active=dom
bpy.ops.object.select_all(action='DESELECT'); dom.select_set(True)
print(bpy.ops.fluid.bake_all()); print('bake',time.time()-t,flush=True)
mat=bpy.data.materials.new('v'); mat.use_nodes=True; nt=mat.node_tree; nt.nodes.clear()
o=nt.nodes.new('ShaderNodeOutputMaterial'); p=nt.nodes.new('ShaderNodeVolumePrincipled'); nt.links.new(p.outputs[0],o.inputs['Volume'])
at=nt.nodes.new('ShaderNodeAttribute'); at.attribute_name='density'; mu=nt.nodes.new('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=9
nt.links.new(at.outputs['Fac'],mu.inputs[0]); nt.links.new(mu.outputs[0],p.inputs['Density']); p.inputs['Density Attribute'].default_value=''
p.inputs['Color'].default_value=(.13,.12,.115,1); p.inputs['Anisotropy'].default_value=.2
fl=nt.nodes.new('ShaderNodeAttribute'); fl.attribute_name='flame'
r=nt.nodes.new('ShaderNodeValToRGB'); e=r.color_ramp.elements; e[0].position=.08; e[0].color=(0,0,0,1); e[1].position=1; e[1].color=(1,.62,.2,1)
x=e.new(.3); x.color=(.55,.06,.005,1); x=e.new(.6); x.color=(1,.26,.03,1)
nt.links.new(fl.outputs['Fac'],r.inputs[0]); nt.links.new(r.outputs[0],p.inputs['Emission Color'])
m2=nt.nodes.new('ShaderNodeMath'); m2.operation='MULTIPLY'; m2.inputs[1].default_value=14; nt.links.new(fl.outputs['Fac'],m2.inputs[0]); nt.links.new(m2.outputs[0],p.inputs['Emission Strength'])
dom.data.materials.append(mat)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.55,.68,.9,1); w.node_tree.nodes['Background'].inputs[1].default_value=.55
s=bpy.data.lights.new('s','SUN'); s.energy=4; s.color=(1,.85,.68); so=bpy.data.objects.new('s',s); so.rotation_euler=(math.radians(50),0,math.radians(35)); sc.collection.objects.link(so)
c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=8.2; co=bpy.data.objects.new('c',c); co.location=(0,-20,4.6); co.rotation_euler=(math.radians(88),0,0); sc.collection.objects.link(co); sc.camera=co
import addon_utils; addon_utils.enable('cycles')
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=SPP; sc.cycles.use_denoising=True; sc.cycles.volume_step_rate=1.5; sc.cycles.volume_bounces=2
sc.render.film_transparent=True; sc.render.resolution_x=sc.render.resolution_y=PX; sc.view_settings.view_transform='Standard'
sc.render.image_settings.file_format='OPEN_EXR'; sc.render.image_settings.color_mode='RGBA'
fr=[int(f) for f in os.environ['FR'].split(',')] if 'FR' in os.environ else range(1,END+1)
for f in fr:
    t=time.time(); sc.frame_set(f); sc.render.filepath=f'{out}/f{f:03d}.exr'; bpy.ops.render.render(write_still=True); print('frame',f,time.time()-t,flush=True)
