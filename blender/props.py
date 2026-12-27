"""Mobilier urbain, arbres, tremplin, débris -> props.glb ; texture de feuillage -> tex/leaf.png"""
import sys; sys.argv=['cars.py','rien']
import runpy, os, math, random
g=runpy.run_path('cars.py',run_name='x'); globals().update({k:g[k] for k in ('bpy','bmesh','box','cyl','from_bm','mat','M','OUT','Vector','Matrix','link','np')})
rnd=random.Random(8); R=[]
mat('poteau',(.035,.045,.042),.45,.6); mat('beton',(.45,.44,.42),.85); mat('bois',(.24,.12,.055),.7); mat('orange',(.85,.16,.02),.55); mat('blanc',(.85,.85,.83),.5); mat('rouge',(.62,.03,.02),.45)
mat('verre',(.3,.36,.36),.05,0,alpha=.25); mat('ecorce',(.12,.09,.065),.95); mat('feuille',(.1,.17,.035),.75); mat('feu_v',(.02,.5,.2),.3,0,emit=(.05,1,.45),es=4); mat('feu_r',(.12,.01,.01),.4); mat('ecran',(.05,.12,.1),.3,0,emit=(.3,.8,.6),es=.8)
def add(n,b,mats,s=35): o=from_bm(b,n,mats,None,s); R.append(o); return o
b=bmesh.new(); cyl(b,(0,0,.35),.12,.7,'Z',0,12,.085); cyl(b,(0,0,3.9),.07,6.4,'Z',0,10,.045)     # lampadaire, crosse vers +X (chaussée)
for i in range(8):
    a0,a1=i/8*math.pi/2,(i+1)/8*math.pi/2; p,q=[Vector((1.5*(1-math.cos(a)),0,7.05+.75*math.sin(a))) for a in (a0,a1)]; m=(p+q)/2; d=q-p; box(b,m,(.06,.06,d.length*1.1),0,0,1,None); vs=b.verts[:] if 0 else None
box(b,(1.75,0,7.83),(.62,.2,.1),0,.03,2); box(b,(1.8,0,7.77),(.46,.15,.02),1); add('lamp',b,['poteau','lamp'])
b=bmesh.new(); cyl(b,(0,0,1.75),.06,3.5,'Z',0,10); box(b,(0,-.02,3.05),(.3,.26,.95),1,.04,2)
for i,z in enumerate((3.35,3.05,2.75)): cyl(b,(0,-.16,z),.095,.04,'Y',(3,3,2)[i],16); box(b,(0,-.22,z+.1),(.22,.14,.015),1)
add('signal',b,['poteau','black','feu_v','feu_r'])
b=bmesh.new(); cyl(b,(0,0,.45),.055,.9,'Z',0,12); cyl(b,(0,0,.93),.075,.08,'Z',0,12,.04); box(b,(0,0,.78),(.13,.13,.07),1,.02); add('bollard',b,['poteau','blanc'])
b=bmesh.new(); cyl(b,(0,0,.5),.24,.86,'Z',0,16,.27); cyl(b,(0,0,.96),.29,.07,'Z',1,16); add('bin',b,['poteau','trim'])
b=bmesh.new()
for k in range(3): box(b,(-.12+.14*k,0,.46),(.11,1.7,.04),0,.008)
for k in range(2): box(b,(-.24-.03*k,0,.65+.15*k),(.035,1.7,.11),0,.008)
for y in (-.65,.65): box(b,(0,y,.23),(.4,.05,.44),1); box(b,(-.24,y,.6),(.04,.05,.5),1)
add('bench',b,['bois','poteau'])
b=bmesh.new(); box(b,(0,0,.02),(.38,.38,.04),0,.01)
for k,(z0,z1,m) in enumerate(((.04,.24,0),(.24,.36,1),(.36,.5,0),(.5,.6,1),(.6,.72,0))): cyl(b,(0,0,(z0+z1)/2),.145-.16*z0,z1-z0,'Z',m,16,.145-.16*z1)
add('cone',b,['orange','blanc'])
b=bmesh.new()
for k in range(6): box(b,(-.75+.3*k,0,.85),(.3,.035,.24),k%2)
for k in range(6): box(b,(-.75+.3*k,0,.45),(.3,.035,.16),(k+1)%2)
for x in (-.75,.75): box(b,(x,0,.5),(.06,.06,1),2); box(b,(x,0,.03),(.08,.6,.06),2)
cyl(b,(.75,0,1.08),.07,.12,'Z',3,12); add('barrier',b,['rouge','blanc','steel','amber'])
b=bmesh.new()
for y in (-1.9,1.9): box(b,(.6,y,1.2),(.07,.07,2.4),0); box(b,(-.7,y,1.2),(.07,.07,2.4),0)
box(b,(0,0,2.45),(1.7,4.2,.1),0,.03,2); box(b,(-.7,0,1.25),(.02,3.7,1.9),1); box(b,(0,1.9,1.25),(1.1,.02,1.9),1); box(b,(-.4,-.3,.48),(.4,2.4,.05),2); box(b,(0,-1.95,1.25),(1.15,.12,1.9),0,.02); box(b,(0,-2.02,1.3),(1.0,.01,1.6),3); box(b,(0,-1.88,1.3),(1.0,.01,1.6),3)
add('shelter',b,['poteau','verre','bois','ecran'])
b=bmesh.new(); box(b,(0,0,.85),(.95,.5,1.7),0,.05,2); box(b,(0,0,1.85),(1.0,.52,.32),1,.04,2)
for s in (1,-1): box(b,(0,s*.255,1.3),(.6,.02,.36),2); box(b,(0,s*.255,.65),(.8,.015,.5),1); [cyl(b,(x,s*.3,.98),.035,.2,'Z',3,8) for x in (-.36,.36)]
add('pump',b,['blanc','rouge','ecran','black'])
# tremplin : plateau de chantier, entrée en y=0, monte vers +Y (12,5 m x 4,6 m, h 1,75)
b=bmesh.new(); L,W,H,n=12.5,4.6,1.75,10
prof=lambda t:H*(t**1.25)
for i in range(n):
    t0,t1=i/n,(i+1)/n; p=[(-W/2,t0),(W/2,t0),(W/2,t1),(-W/2,t1)]; v=[b.verts.new((x,t*L,prof(t)+.03)) for x,t in p]; b.faces.new(v).material_index=0
    for s in (1,-1): 
        v=[b.verts.new(c) for c in ((s*W/2,t0*L,0),(s*W/2,t1*L,0),(s*W/2,t1*L,prof(t1)+.03),(s*W/2,t0*L,prof(t0)+.03))]; b.faces.new(v if s>0 else v[::-1]).material_index=1+(i%2)
    for s in (1,-1):
        for k in (0,1):   # chevrons
            c=(t0+.05)*L; z=prof(t0+.05)+.045; dz=(prof(t1)-prof(t0))/L*n; q=[(s*(.1+k*1.05),c-.15),(s*(1.1+k*1.05),c-.75),(s*(1.1+k*1.05),c-.4),(s*(.1+k*1.05),c+.2)]
            if i<1: continue
            v=[b.verts.new((x,y,prof(max(0,y/L))+.045)) for x,y in q]; f=b.faces.new(v); f.normal_update(); f.material_index=3
            if f.normal.z<0: f.normal_flip()
v=[b.verts.new(c) for c in ((W/2,L,0),(-W/2,L,0),(-W/2,L,H+.03),(W/2,L,H+.03))]; b.faces.new(v).material_index=4
for x in (-1.5,0,1.5): box(b,(x,L+.02,H/2),(.12,.06,H),4)
add('ramp',b,['steel','orange','blanc','amber','trim'],30)
# débris génériques
for i in range(4):
    b=bmesh.new(); n=6; pts=[b.verts.new((math.cos(a)*rnd.uniform(.12,.3),math.sin(a)*rnd.uniform(.12,.3),rnd.uniform(-.05,.05))) for a in [k/n*math.tau for k in range(n)]]; c=b.verts.new((0,0,.05))
    for k in range(n): b.faces.new((c,pts[k],pts[(k+1)%n]))
    r=bmesh.ops.solidify(b,geom=b.faces[:],thickness=.02); add(f'debris{i}',b,['paint'],20)
# arbre : tronc + branches récursives, puis cartes de feuillage orientées
b=bmesh.new(); tips=[]
def limb(p,d,l,r,k):
    q=p+d*l; m=Matrix.Translation((p+q)/2)@d.to_track_quat('Z','Y').to_matrix().to_4x4(); bmesh.ops.create_cone(b,cap_ends=False,segments=7 if k<2 else 5,radius1=r,radius2=r*.68,depth=l*1.04,matrix=m)
    if k>=2: tips.append((q,d)); tips.append((p+d*l*.55,d))
    if k<4:
        for i in range(3 if k<2 else 2):
            a=rnd.random()*math.tau; ax=Vector((math.cos(a),math.sin(a),.15)); e=(d*1.0+ax*rnd.uniform(.55,.95)).normalized(); e.z=max(e.z,.05); limb(q,e.normalized(),l*rnd.uniform(.62,.8),r*.62,k+1)
limb(Vector((0,0,0)),Vector((.02,.01,1)).normalized(),2.5,.15,0); t=from_bm(b,'tree_trunk',['ecorce'],None,60); R.append(t)
me=bpy.data.meshes.new('tree_leaves'); V=[];F=[];UV=[];NO=[]; ctr=sum((p for p,_ in tips),Vector())/len(tips); rnd.shuffle(tips); 
for p,d in tips[:190]:
    for _ in range(2):
        s=rnd.uniform(.62,1.05); n=((p-ctr).normalized()*.8+Vector([rnd.gauss(0,.6) for _ in range(3)])).normalized(); u=n.orthogonal().normalized(); u=Matrix.Rotation(rnd.random()*6.3,3,n)@u; w=n.cross(u); c=p+Vector([rnd.gauss(0,.18) for _ in range(3)]); i=len(V)
        for a,bb in ((-1,-1),(1,-1),(1,1),(-1,1)): q=c+u*a*s*.75+w*bb*s*.75-n*.12*(a*a+bb*bb-1); V.append(q); NO.append(((q-ctr).normalized()+Vector((0,0,.35))).normalized())
        F.append((i,i+1,i+2,i+3)); UV+=[(0,0),(1,0),(1,1),(0,1)]
me.from_pydata(V,[],F); ul=me.uv_layers.new(name='UVMap'); ul.data.foreach_set('uv',np.array(UV,'f4').ravel()); me.materials.append(M['feuille']); [setattr(p,'use_smooth',True) for p in me.polygons]; me.normals_split_custom_set_from_vertices(NO); R.append(link(bpy.data.objects.new('tree_leaves',me)))
print('tips',len(tips),'hauteur',max(p.z for p,_ in tips))
bpy.ops.export_scene.gltf(filepath=OUT+'/props.glb',export_format='GLB',export_yup=True,export_apply=True,export_animations=False); print('OK props',os.path.getsize(OUT+'/props.glb')//1024,'Ko',[o.name for o in R])
# ---- texture de feuillage rendue par Cycles
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
import addon_utils; addon_utils.enable('cycles'); sc=bpy.context.scene; b=bmesh.new()
def leaf(p,a,s,t):
    n=7; L=[];Rr=[];Mi=[]
    for i in range(n):
        u=i/(n-1); w=.27*math.sin(math.pi*u**.75)*(1+.12*(i%2)); L.append((-w,u,.06*u*u));Rr.append((w,u,.06*u*u));Mi.append((0,u,-.03+.06*u*u))
    X=Matrix.Translation(p)@Matrix.Rotation(a,4,'Z')@Matrix.Rotation(t,4,'X')@Matrix.Rotation(rnd.gauss(0,.5),4,'Y')@Matrix.Scale(s,4); mi=rnd.randrange(3)
    v=[[b.verts.new(X@Vector(c)) for c in r] for r in (L,Mi,Rr)]
    for i in range(n-1):
        for r in (0,1):
            f=b.faces.new((v[r][i],v[r+1][i],v[r+1][i+1],v[r][i+1])); f.material_index=mi
for k in range(130):
    a=rnd.random()*math.tau; r=.82*math.sqrt(rnd.random()); leaf(Vector((math.cos(a)*r*.86,math.sin(a)*r*.86,rnd.uniform(-.3,.3))),a-math.pi/2+rnd.gauss(0,.8),rnd.uniform(.2,.32),rnd.gauss(0,.35))
for i,c in enumerate([(.11,.19,.035),(.16,.24,.05),(.075,.14,.03)]): mat(f'lf{i}',c,.6)
from_bm(b,'f',['lf0','lf1','lf2'],None,0)
c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=2.1; o=bpy.data.objects.new('c',c); o.location=(0,0,5); link(o); sc.camera=o
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=1.6
sc.render.engine='CYCLES'; sc.cycles.samples=48; sc.render.film_transparent=True; sc.render.resolution_x=sc.render.resolution_y=512; sc.view_settings.view_transform='Standard'; sc.render.image_settings.color_mode='RGBA'; sc.render.filepath='/tmp/leaf.png'; bpy.ops.render.render(write_still=True)
from PIL import Image, ImageFilter
im=Image.open('/tmp/leaf.png'); a=np.array(im).astype('f4'); al=a[...,3]/255; from scipy.ndimage import gaussian_filter as gf
bl=np.dstack([gf(a[...,i]*al,14)/np.maximum(gf(al,14),1e-3) for i in range(3)]); rgb=a[...,:3]*al[...,None]+bl*(1-al[...,None]); Image.fromarray(np.dstack([rgb,a[...,3]]).clip(0,255).astype('u1')).save(OUT+'/tex/leaf.png'); print('OK leaf')
