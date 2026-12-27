"""aperçu Cycles : view.py out.png nom [angle_deg] ..."""
import bpy,sys,os,math
from mathutils import Vector
import addon_utils
out=sys.argv[1]; a=sys.argv[2:]
bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable('cycles'); sc=bpy.context.scene
names=a[0].split(','); ang=float(a[1]) if len(a)>1 else 35; el=float(a[2]) if len(a)>2 else 14
x=0; L=0
for n in names:
    with bpy.data.libraries.load(os.path.abspath(f'../out/blend/{n}.blend')) as (s,d): d.objects=s.objects
    for o in d.objects:
        sc.collection.objects.link(o)
        if not o.parent: o.location.x=x; w=o['dims']; L=max(L,w[1])
    x+=3.1
bpy.ops.mesh.primitive_plane_add(size=80); g=bpy.context.object; m=bpy.data.materials.new('g'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(.13,.13,.135,1); b.inputs['Roughness'].default_value=.6; g.data.materials.append(m)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; t=w.node_tree.nodes.new('ShaderNodeTexSky'); t.sky_type='NISHITA'; t.sun_elevation=math.radians(22); t.sun_rotation=math.radians(150); t.sun_intensity=.4; w.node_tree.links.new(t.outputs[0],w.node_tree.nodes['Background'].inputs[0]); w.node_tree.nodes['Background'].inputs[1].default_value=.22
c=bpy.data.cameras.new('c'); c.lens=50; o=bpy.data.objects.new('c',c); sc.collection.objects.link(o); sc.camera=o
ctr=Vector(((x-3.1)/2,0,.75 if L<6 else 1.5)); r=max(L*1.75,x*1.9); A=math.radians(ang); E=math.radians(el)
o.location=ctr+Vector((math.sin(A)*math.cos(E),math.cos(A)*math.cos(E),math.sin(E)))*r; o.rotation_euler=(ctr-o.location).to_track_quat('-Z','Y').to_euler()
sc.render.engine='CYCLES'; sc.cycles.samples=20; sc.cycles.use_denoising=True; sc.render.resolution_x=int(os.environ.get('W',900)); sc.render.resolution_y=int(os.environ.get('H',500)); sc.view_settings.view_transform='AgX'
sc.render.filepath=os.path.abspath(out); bpy.ops.render.render(write_still=True)
