"""Crash-test : écrase la coque d'un véhicule (simulation de tissu raide dans Blender) par l'avant, l'arrière, le côté et le toit.
usage : ecrase.py <véhicule> [av ar co to] -> out/ecrase/<véhicule>_<sens>.npz (points de la coque au repos + déplacements)
Repère Blender : avant = +Y, haut = +Z."""
import bpy, bmesh, sys, os, math, time, numpy as np
ICI=os.path.dirname(os.path.abspath(__file__)); A=os.path.join(ICI,'../web/assets'); OUT=os.path.join(ICI,'../out/ecrase'); os.makedirs(OUT,exist_ok=True)
nom=sys.argv[1]; sens=sys.argv[2:] or ['av','ar','co','to']; GROS=nom in('bus','truck','tanker')
COURSE={'av':.8,'ar':.72,'co':.46,'to':.42}; F=36
def coque():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f'{A}/{nom}.glb'); P=[]; T=[]; n=0; dg=bpy.context.evaluated_depsgraph_get()
    for o in list(bpy.data.objects):
        if o.type!='MESH': continue
        q=o; r=False
        while q: r|=q.name.startswith(('wheel','mirror','taxisign','spoiler')); q=q.parent
        if r: continue
        v=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',v); v=v.reshape(-1,3); m=np.array(o.matrix_world); v=v@m[:3,:3].T+m[:3,3]; P.append(v); T+=[[i+n for i in p.vertices] for p in o.data.polygons]; n+=len(v)
    bpy.ops.wm.read_factory_settings(use_empty=True); me=bpy.data.meshes.new('c'); me.from_pydata(np.concatenate(P).tolist(),[],T); o=bpy.data.objects.new('coque',me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active=o; o.select_set(True)
    vx=.105 if GROS else .058; md=o.modifiers.new('r','REMESH'); md.mode='VOXEL'; md.voxel_size=vx; md.adaptivity=0; bpy.ops.object.modifier_apply(modifier='r')
    # ne garder que la plus grande enveloppe
    bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); seen=set(); best=[]
    for v in bm.verts:
        if v.index in seen: continue
        st=[v]; comp=[]; seen.add(v.index)
        while st:
            a=st.pop(); comp.append(a)
            for e in a.link_edges:
                b=e.other_vert(a)
                if b.index not in seen: seen.add(b.index); st.append(b)
        if len(comp)>len(best): best=comp
    keep=set(best); bmesh.ops.delete(bm,geom=[v for v in bm.verts if v not in keep],context='VERTS'); bm.to_mesh(o.data); bm.free(); return o
def lire(o,dg=None):
    m=o.evaluated_get(dg).data if dg else o.data; v=np.empty(len(m.vertices)*3); m.vertices.foreach_get('co',v); return v.reshape(-1,3)
for s in sens:
    t0=time.time(); o=coque(); R=lire(o); lo,hi=R.min(0),R.max(0); L=hi[1]-lo[1]; c=COURSE[s]*(1.25 if GROS and s in('av','ar') else 1)
    if s=='to' and nom in('truck','tanker'): c=.5
    # rigidité : l'habitacle résiste, les zones de choc se plissent
    y=R[:,1]; z=R[:,2]; x=R[:,0]
    k={'av':np.clip((hi[1]-1.25*(1.3 if GROS else 1)-y)/.5,0,1),'ar':np.clip((y-(lo[1]+1.05*(1.3 if GROS else 1)))/.5,0,1),'co':np.clip((.1-x)/.5+.0,0,1),'to':np.clip((hi[2]-c-.25-z)/.3,0,1)}[s]
    g=o.vertex_groups.new(name='fixe')
    for i,w in enumerate(k):
        if w>.001: g.add([i],float(w)**2,'REPLACE')
    # bélier : une face légèrement irrégulière, comme l'avant d'une autre voiture
    b=bmesh.new(); dx,dy=(hi-lo)[[0,1]]+.6; bmesh.ops.create_grid(b,x_segments=26,y_segments=26,size=.5); rng=np.random.default_rng(7)
    ax={'av':1,'ar':1,'co':0,'to':2}[s]; sg={'av':1,'ar':-1,'co':1,'to':1}[s]; ex=[(hi-lo)[i]+.7 for i in range(3)]
    for v in b.verts:
        u,w=v.co.x,v.co.y; bosse=.07*math.sin(u*9+1)*math.sin(w*7+2)+.05*math.sin(u*21)*math.cos(w*17); a=[0,0,0]; o1,o2=[i for i in range(3) if i!=ax]; a[o1]=u*ex[o1]; a[o2]=w*ex[o2]; a[ax]=bosse*sg; v.co=a
    me=bpy.data.meshes.new('b'); b.to_mesh(me); b.free(); B=bpy.data.objects.new('belier',me); bpy.context.scene.collection.objects.link(B)
    mid=(lo+hi)/2; d=mid.copy(); d[ax]=(hi if sg>0 else lo)[ax]+sg*.14; B.location=d; B.keyframe_insert('location',frame=1); d=d.copy(); d[ax]-=sg*(c+.14); B.location=d; B.keyframe_insert('location',frame=F)
    for fc in B.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation='LINEAR'
    cm=B.modifiers.new('col','COLLISION'); B.collision.thickness_outer=.02; B.collision.thickness_inner=.25; B.collision.cloth_friction=12; B.collision.use_culling=False
    m=o.modifiers.new('tissu','CLOTH'); S=m.settings; S.quality=9; S.mass=.35; S.air_damping=6; S.tension_stiffness=S.compression_stiffness=260; S.shear_stiffness=140; S.bending_stiffness=22; S.bending_model='ANGULAR'; S.tension_damping=S.compression_damping=30; S.shear_damping=20; S.bending_damping=4
    S.vertex_group_mass='fixe'; S.pin_stiffness=6; S.effector_weights.gravity=0; C=m.collision_settings; C.collision_quality=3; C.distance_min=.012; C.use_self_collision=not GROS; C.self_distance_min=.012; C.self_friction=8
    m.point_cache.frame_start=1; m.point_cache.frame_end=F+4; sc=bpy.context.scene; sc.frame_start=1; sc.frame_end=F+4; pas=[]
    for f in range(1,F+5):
        sc.frame_set(f)
        if f in(F//2,F+4): pas.append(lire(o,bpy.context.evaluated_depsgraph_get()).copy())
    D=pas[1]-R; print(nom,s,len(R),'pts',round(time.time()-t0,1),'s  max',np.abs(D).max(0).round(2),'nan',int(np.isnan(D).sum())); np.savez(f'{OUT}/{nom}_{s}.npz',R=R.astype('f4'),D=D.astype('f4'),M=(pas[0]-R).astype('f4'),c=c)
    if os.environ.get('VOIR'):
        o.modifiers.remove(m); o.data.vertices.foreach_set('co',pas[1].ravel()); o.data.update(); B.hide_render=True; w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.5,.6,.75,1)
        l=bpy.data.lights.new('s','SUN'); l.energy=3; lo_=bpy.data.objects.new('s',l); lo_.rotation_euler=(.8,.3,.6); sc.collection.objects.link(lo_); ca=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',ca); sc.collection.objects.link(co); sc.camera=co
        from mathutils import Vector
        p=Vector({'av':(3.6,4.6,2.2),'ar':(3.6,-4.6,2.2),'co':(4.8,2.4,2.2),'to':(4.2,2.8,3)}[s])*(L/4.7); co.location=p; co.rotation_euler=(Vector((0,(hi[1]-1)*(1 if s=='av' else -1 if s=='ar' else 0)*.6,.6))-p).to_track_quat('-Z','Y').to_euler(); mt=bpy.data.materials.new('m'); mt.use_nodes=True; bs=mt.node_tree.nodes['Principled BSDF']; bs.inputs['Base Color'].default_value=(.5,.05,.03,1); bs.inputs['Metallic'].default_value=.4; bs.inputs['Roughness'].default_value=.3; o.data.materials.append(mt); o.data.shade_smooth()
        sc.render.engine='CYCLES'; sc.cycles.samples=16; sc.render.resolution_x=640; sc.render.resolution_y=400; sc.render.filepath=os.path.join(ICI,f'../out/ecr_{nom}_{s}.png'); bpy.ops.render.render(write_still=True)
