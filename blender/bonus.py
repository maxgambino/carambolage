"""Bonus à attraper sur le carrefour -> web/assets/bonus.glb
Pièces (bronze, argent, or), multiplicateurs, turbo, détonation, cœur brisé : relief gravé, bords biseautés, or et métal."""
import sys; sys.argv=['cars.py','rien']
import runpy, os, math
g=runpy.run_path('cars.py',run_name='x'); globals().update({k:g[k] for k in ('bpy','bmesh','box','cyl','from_bm','mat','M','OUT','Vector','Matrix','link','torus')})
POLICE=bpy.data.fonts.load('/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf'); R=[]
# l'émission reste faible : elle évite seulement que le bonus disparaisse à l'ombre
def m(n,c,r=.25,me=1.,e=.35): mat(n,c,r,me,emit=c,es=e)
m('bronze',(.62,.24,.07)); m('argent',(.62,.66,.7),.2); m('or',(1.,.58,.09),.2); m('sombre',(.02,.022,.026),.35,.6,0.); m('blanc_b',(.95,.95,.92),.35,0.,.5)
m('ambre',(1.,.4,.015),.3,.2,.8); m('rouge_b',(.95,.035,.012),.28,.2,.8); m('vert_b',(.02,.62,.2),.3,.2,.6); m('rose',(.55,.01,.05),.22,.3,.5)
def relief(txt,size,ep,matn,x=0,z=0,y=0,pench=.16,biseau=.018):
    """texte extrudé, visible des deux côtés (deux exemplaires dos à dos)"""
    out=[]
    for s in (1,-1):
        c=bpy.data.curves.new('t','FONT'); c.body=txt; c.font=POLICE; c.size=size; c.align_x='CENTER'; c.align_y='CENTER'; c.extrude=ep; c.bevel_depth=biseau; c.bevel_resolution=1; c.shear=pench; c.resolution_u=5
        o=bpy.data.objects.new('t',c); link(o); o.data.materials.append(M[matn]); bpy.context.view_layer.update(); me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o)
        o=bpy.data.objects.new('t',me); link(o); o.matrix_world=Matrix.Translation((x*s,-y*s,z))@Matrix.Rotation(0 if s>0 else math.pi,4,'Z')@Matrix.Rotation(math.pi/2,4,'X'); out.append(o)
    return out
def groupe(nom,objs):
    e=bpy.data.objects.new(nom,None); link(e)
    for o in objs: w=o.matrix_world.copy(); o.parent=e; o.matrix_world=w
    R.append(e)
def piece(nom,metal,signe='€'):
    b=bmesh.new(); cyl(b,(0,0,0),.92,.16,'Y',0,56); o=from_bm(b,nom+'_c',[metal],None,35)
    b=bmesh.new(); torus(b,Matrix.Rotation(math.pi/2,4,'X'),.95,.1,0,56,10)
    for k in range(48): a=k/48*math.tau; box(b,(math.cos(a)*1.045,0,math.sin(a)*1.045),(.03,.15,.03),0,0,1,Matrix.Rotation(-a,3,'Y'))
    t=from_bm(b,nom+'_t',[metal],None,40); b=bmesh.new(); cyl(b,(0,0,0),.8,.175,'Y',0,48); f=from_bm(b,nom+'_f',['sombre'],None,30)
    groupe(nom,[o,t,f]+relief(signe,1.35,.04,metal,0,0,.1,0.))
for n,mt_ in (('euro1','bronze'),('euro2','argent'),('euro3','or')): piece(n,mt_)
def plaque(nom,forme,couleur,contenu,ep=.2):
    """plaque biseautée au contour donné, liseré clair, fond sombre"""
    out=[]
    for k,(e,h,mm) in enumerate(((1.,ep,couleur),(.86,ep+.03,'sombre'))):
        b=bmesh.new(); fs=[]
        for y in (-h/2,h/2): fs.append([b.verts.new((x*e,y,z*e)) for x,z in forme])
        b.faces.new(fs[0]); b.faces.new(fs[1][::-1]); n=len(forme)
        for i in range(n): b.faces.new((fs[0][i],fs[1][i],fs[1][(i+1)%n],fs[0][(i+1)%n]))
        bmesh.ops.recalc_face_normals(b,faces=b.faces)
        if k==0: bmesh.ops.bevel(b,geom=[e for e in b.edges if abs(e.verts[0].co.y-e.verts[1].co.y)<1e-5],offset=.05,segments=2,affect='EDGES')
        out.append(from_bm(b,f'{nom}_{k}',[mm],None,35))
    groupe(nom,out+contenu)
hexa=[(math.cos(a)*1.08,math.sin(a)*1.08) for a in (math.pi/6+k*math.pi/3 for k in range(6))]
plaque('x2',hexa,'ambre',relief('×2',1.0,.05,'ambre',0,.02,.12)); plaque('x4',hexa,'rouge_b',relief('×4',1.0,.05,'rouge_b',0,.02,.12))
los=[(0,1.2),(1.2,0),(0,-1.2),(-1.2,0)]; b=bmesh.new(); S=[]
for s in (1,-1):
    pts=[(math.cos(k/20*math.tau+.1)*(.62 if k%2 else .27)*(1+.16*math.sin(k*2.7)),math.sin(k/20*math.tau+.1)*(.62 if k%2 else .27)*(1+.16*math.sin(k*2.7))) for k in range(20)]
    c=b.verts.new((0,-s*.21,0)); v=[b.verts.new((x,-s*.12,z)) for x,z in pts]
    for i in range(20): b.faces.new((c,v[i],v[(i+1)%20]) if s<0 else (c,v[(i+1)%20],v[i]))
bmesh.ops.recalc_face_normals(b,faces=b.faces); plaque('boum',los,'ambre',[from_bm(b,'eclat',['ambre'],None,10)])
b=bmesh.new()
for s in (1,-1):
    for k in range(3):
        z=-.5+k*.42; p=[(-.55,z-.12),(0,z+.3),(.55,z-.12),(.55,z+.12),(0,z+.54),(-.55,z+.12)]; A=[b.verts.new((x,-s*.11,q)) for x,q in p]; B=[b.verts.new((x*.96,-s*.19,q)) for x,q in p]
        for q in ((0,1,4,5),(1,2,3,4)): b.faces.new([B[i] for i in q])
        for i in range(6): b.faces.new((A[i],B[i],B[(i+1)%6],A[(i+1)%6]))
bmesh.ops.recalc_face_normals(b,faces=b.faces)
rond=[(math.cos(k/36*math.tau)*1.08,math.sin(k/36*math.tau)*1.08) for k in range(36)]; plaque('turbo',rond,'vert_b',[from_bm(b,'chevrons',['vert_b'],None,10)])
# cœur en deux moitiés écartées, cassure en zigzag, volume bombé
def coeur(cote):
    b=bmesh.new(); n=26; zig=[(0,.62),(.17,.36),(-.13,.12),(.14,-.18),(-.09,-.46),(0,-.98)]; q=[]
    for i in range(n+1):
        t=i/n*math.pi; q.append((cote*(16*math.sin(t)**3)/16*1.02,(13*math.cos(t)-5*math.cos(2*t)-2*math.cos(3*t)-math.cos(4*t))/16+.02))
    bord=q+[(x,z) for x,z in zig[::-1]][1:-1]; m_=len(bord); an=[]
    for y,e in ((-.24,.62),(-.17,.88),(0,1.),(.17,.88),(.24,.62)):
        cx,cz=cote*.42,.08; an.append([b.verts.new((cx+(x-cx)*e,y,cz+(z-cz)*e)) for x,z in bord])
    for a_,c_ in zip(an,an[1:]):
        for i in range(m_): b.faces.new((a_[i],a_[(i+1)%m_],c_[(i+1)%m_],c_[i]))
    b.faces.new(an[0]); b.faces.new(an[-1][::-1]); bmesh.ops.remove_doubles(b,verts=b.verts,dist=.004); bmesh.ops.recalc_face_normals(b,faces=b.faces); o=from_bm(b,'c',['rose'],None,45); o.matrix_world=Matrix.Translation((cote*.09,0,0))@Matrix.Rotation(cote*.13,4,'Y'); return o
groupe('coeur',[coeur(1),coeur(-1)])
for o in bpy.data.objects:
    if o.type=='MESH': bm=bmesh.new(); bm.from_mesh(o.data); bmesh.ops.triangulate(bm,faces=bm.faces); bm.to_mesh(o.data); bm.free()
for o in bpy.data.objects: o.select_set(False)
for e in R:
    e.select_set(True); [c.select_set(True) for c in e.children]
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,'bonus.glb'),export_format='GLB',use_selection=True,export_apply=True,export_texcoords=False,export_animations=False,export_yup=True)
print('OK bonus',{e.name:sum(len(c.data.polygons) for c in e.children) for e in R})
# icônes de l'interface : les mêmes modèles, de face, sur fond transparent -> tex/bonus.webp (8 cases de 128)
sc=bpy.context.scene; n=len(R)
for i,e in enumerate(R): e.location=((i-(n-1)/2)*2.6,0,0); e.rotation_euler=(0,0,.12)
c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=2.6*n; o=bpy.data.objects.new('c',c); o.location=(0,-12,0); o.rotation_euler=(math.pi/2,0,0); link(o); sc.camera=o
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.75,.8,.9,1); l=bpy.data.lights.new('l','SUN'); l.energy=5; o=bpy.data.objects.new('l',l); o.rotation_euler=(.9,.2,.4); link(o)
sc.render.engine='CYCLES'; sc.cycles.samples=48; sc.render.film_transparent=True; sc.view_settings.view_transform='Standard'; sc.render.resolution_x=128*n; sc.render.resolution_y=128; sc.render.image_settings.color_mode='RGBA'; sc.render.filepath=os.path.abspath('../out/bonus.png'); bpy.ops.render.render(write_still=True)
from PIL import Image
Image.open('../out/bonus.png').save(os.path.join(OUT,'tex','bonus.webp'),quality=88); print('OK icones',[e.name for e in R])
