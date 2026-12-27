"""Mobilier urbain, arbres, tremplin, débris -> props.glb ; texture de feuillage -> tex/leaf.png"""
import sys; sys.argv=['cars.py','rien']
import runpy, os, math, random
g=runpy.run_path('cars.py',run_name='x'); globals().update({k:g[k] for k in ('bpy','bmesh','box','cyl','from_bm','mat','M','OUT','Vector','Matrix','link','np')})
rnd=random.Random(8); R=[]
mat('poteau',(.035,.045,.042),.45,.6); mat('beton',(.45,.44,.42),.85); mat('bois',(.24,.12,.055),.7); mat('orange',(.85,.16,.02),.55); mat('vert',(.018,.085,.05),.35,.2); mat('jaune',(.85,.55,.02),.4); mat('toile',(.55,.05,.04),.85); mat('osier',(.42,.27,.12),.7); mat('pot',(.36,.15,.08),.8); mat('plante',(.06,.17,.035),.7); mat('fleur',(.7,.08,.16),.6); mat('af1',(.75,.2,.08),.5); mat('af2',(.06,.25,.5),.5); mat('af3',(.85,.72,.2),.5); mat('papier',(.8,.78,.72),.6); mat('gris',(.38,.4,.39),.5); mat('bleu',(.02,.1,.42),.4); mat('blanc',(.85,.85,.83),.5); mat('rouge',(.62,.03,.02),.45)
mat('verre',(.3,.36,.36),.05,0,alpha=.25); mat('ecorce',(.12,.09,.065),.95); mat('feuille',(.1,.17,.035),.75); mat('feu_v',(.02,.5,.2),.3,0,emit=(.05,1,.45),es=4); mat('feu_r',(.12,.01,.01),.4); mat('ecran',(.05,.12,.1),.3,0,emit=(.3,.8,.6),es=.8)
def add(n,b,mats,s=35): o=from_bm(b,n,mats,None,s); R.append(o); return o
b=bmesh.new(); cyl(b,(0,0,.35),.12,.7,'Z',0,12,.085); cyl(b,(0,0,3.9),.07,6.4,'Z',0,10,.045)     # lampadaire, crosse vers +X (chaussée)
for i in range(8):
    p,q=[Vector((1.5*(1-math.cos(a)),0,7.05+.75*math.sin(a))) for a in (i/8*math.pi/2,(i+1)/8*math.pi/2)]; d=q-p; bmesh.ops.create_cone(b,cap_ends=False,segments=8,radius1=.045,radius2=.045,depth=d.length*1.06,matrix=Matrix.Translation((p+q)/2)@d.to_track_quat('Z','Y').to_matrix().to_4x4())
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
T_=g['text']
def lettres(s_,pos,size,m,nm,**k):
    o=T_(s_,pos,size,None,m,nm,**k); return o
def group(nm,b,mats,extra=(),s=35):
    o=add(nm,b,mats,s)
    for e in extra: e.parent=o
    return o
# terrasse : guéridon, deux chaises bistrot
b=bmesh.new(); cyl(b,(0,0,.73),.33,.025,'Z',0,20); cyl(b,(0,0,.37),.025,.7,'Z',1,8)
for k in range(3): a=k/3*math.tau; box(b,(math.cos(a)*.14,math.sin(a)*.14,.02),(.3,.03,.03),1,0,1,Matrix.Rotation(a,3,'Z'))
cyl(b,(.1,.05,.79),.03,.1,'Z',3,10); cyl(b,(-.12,-.06,.77),.045,.05,'Z',3,10); cyl(b,(-.02,.14,.84),.028,.2,'Z',4,10,.015)
for sd in (1,-1):
    x=sd*.62; box(b,(x,0,.45),(.4,.4,.035),2,.012); box(b,(x+sd*.2,0,.72),(.03,.38,.32),2,.012)
    for p,q in ((-.17,-.17),(-.17,.17),(.17,-.17),(.17,.17)): box(b,(x+p,q,.22 if p*sd<0 else .44),(.025,.025,.44 if p*sd<0 else .88),1)
add('terrace',b,['papier','poteau','osier','blanc','vert'])
b=bmesh.new(); cyl(b,(0,0,1.25),.025,2.5,'Z',0,8); cyl(b,(0,0,.05),.28,.1,'Z',0,16)
n=8; ap=b.verts.new((0,0,2.75)); rg=[b.verts.new((math.cos(k/n*math.tau)*1.35,math.sin(k/n*math.tau)*1.35,2.25)) for k in range(n)]; lw=[b.verts.new((v.co.x,v.co.y,2.08)) for v in rg]
for k in range(n): f=b.faces.new((ap,rg[k],rg[(k+1)%n])); f.material_index=1+k%2; f=b.faces.new((rg[k],lw[k],lw[(k+1)%n],rg[(k+1)%n])); f.material_index=1+k%2
add('parasol',b,['blanc','toile','papier'],20)
# jardinière
b=bmesh.new(); box(b,(0,0,.24),(.5,.42,.48),0,.02); box(b,(0,0,.47),(.44,.36,.02),1)
for _ in range(70): a=rnd.random()*math.tau; q=rnd.uniform(0,.22); h=rnd.uniform(.55,1.05-q); c=Vector((math.cos(a)*q,math.sin(a)*q,h)); box(b,c,(rnd.uniform(.09,.16),rnd.uniform(.05,.09),.012),2 if rnd.random()<.86 else 3,0,1,Matrix.Rotation(rnd.random()*6,3,'Z')@Matrix.Rotation(rnd.gauss(0,.7),3,'X'))
add('planter',b,['pot','inner','plante','fleur'])
# colonne d'affichage
b=bmesh.new(); cyl(b,(0,0,.2),.68,.4,'Z',0,24); cyl(b,(0,0,1.65),.6,2.5,'Z',1,28); cyl(b,(0,0,2.98),.76,.16,'Z',0,24); cyl(b,(0,0,3.3),.7,.5,'Z',0,24,.3); cyl(b,(0,0,3.66),.3,.26,'Z',0,16,.1); cyl(b,(0,0,3.95),.03,.4,'Z',0,8)
ex=[]
for k in range(4):
    a=k*math.pi/2; 
    for i in range(5):
        a0,a1=a-.52+i*.208,a-.52+(i+1)*.208; v=[b.verts.new((math.cos(t)*.608,math.sin(t)*.608,z)) for t,z in ((a0,.65),(a1,.65),(a1,2.6),(a0,2.6))]; b.faces.new(v).material_index=2+k%3
        v=[b.verts.new((math.cos(t)*.612,math.sin(t)*.612,z)) for t,z in ((a0,.8+.2*(k%2)),(a1,.8+.2*(k%2)),(a1,1.35),(a0,1.35))]; b.faces.new(v).material_index=1 if k%2 else 5
for k,(t_,z) in enumerate((('OPÉRA',2.2),('JAZZ',2.25),('CIRQUE',2.2),('EXPO',2.25))):
    a=k*math.pi/2; o=lettres(t_,(0,0,0),.27,'papier',f'mo{k}',back=True); o.data.transform(Matrix.Rotation(a+math.pi/2,4,'Z')@Matrix.Translation((0,-.63,z))); ex.append(o)
group('morris',b,['vert','papier','af1','af2','af3','black'],ex)
# kiosque à journaux
b=bmesh.new(); box(b,(0,0,1.25),(1.9,3.2,2.5),0,.05,2); box(b,(0,0,2.62),(2.5,3.8,.16),0,.04,2); box(b,(0,0,2.85),(1.7,2.9,.34),0,.12,2); box(b,(.96,0,1.35),(.03,2.5,1.5),1)
for i in range(5):
    for j in range(9): box(b,(.985+.012*i,-1.12+.28*j,.72+.32*i),(.015,.22,.28),2+rnd.randrange(4),0)
o=lettres('JOURNAUX',(0,0,0),.3,'papier','kj',back=True); o.data.transform(Matrix.Rotation(math.pi/2,4,'Z')@Matrix.Translation((0,-1.27,2.62)))
group('kiosque',b,['vert','inner','papier','af1','af2','af3'],[o])
# boîte aux lettres, armoire électrique
b=bmesh.new(); box(b,(0,0,.85),(.42,.5,.95),0,.05,3); cyl(b,(0,0,.2),.06,.4,'Z',1,10); box(b,(.215,0,1.15),(.015,.34,.05),1); box(b,(.215,0,.85),(.012,.3,.3),2); add('mailbox',b,['jaune','black','blanc'])
b=bmesh.new(); box(b,(0,0,.62),(.42,1.15,1.24),0,.02); box(b,(0,0,1.26),(.47,1.2,.04),0,.01); box(b,(.213,0,.65),(.006,.015,1.05),1); [box(b,(.214,y,.95-.05*k),(.005,.34,.015),1) for y in (-.28,.28) for k in range(6)]; box(b,(.216,.33,.45),(.004,.3,.4),2); box(b,(.216,-.2,.7),(.004,.22,.3),3); add('cabinet',b,['gris','black','af3','papier'])
# vélo
b=bmesh.new()
def tube(p,q,rr,m): p,q=Vector(p),Vector(q); d=q-p; bmesh.ops.create_cone(b,cap_ends=False,segments=6,radius1=rr,radius2=rr,depth=d.length,matrix=Matrix.Translation((p+q)/2)@d.to_track_quat('Z','Y').to_matrix().to_4x4()); [setattr(f,'material_index',m) for f in b.faces if f.index==-1]; b.faces.index_update()
for y in (-.52,.52):
    g['torus'](b,Matrix.Translation((0,y,.34))@Matrix.Rotation(math.pi/2,4,'Y'),.325,.018,0,24,5); b.faces.index_update()
    for k in range(7): a=k/7*math.pi; tube((0,y+math.cos(a)*.31,.34+math.sin(a)*.31),(0,y-math.cos(a)*.31,.34-math.sin(a)*.31),.0025,2)
for p,q in (((0,-.52,.34),(0,-.1,.32)),((0,-.1,.32),(0,-.2,.85)),((0,-.2,.78),(0,.36,.8)),((0,-.1,.32),(0,.38,.72)),((0,-.52,.34),(0,-.2,.76)),((0,.52,.34),(0,.36,.92))): tube(p,q,.016,1)
tube((-.27,.33,.98),(.27,.33,.98),.012,2); tube((0,.36,.9),(0,.33,.98),.012,2); box(b,(0,-.22,.9),(.13,.25,.05),0,.015); tube((-.13,-.1,.32),(.13,-.1,.32),.012,2); box(b,(0,.55,.86),(.3,.24,.2),3,.01); tube((.03,-.2,.0),(.16,-.2,.3),.01,2)
add('bike',b,['rubber','bleu','steel','osier'],50)
# panneau de signalisation
b=bmesh.new(); cyl(b,(0,0,1.35),.03,2.7,'Z',0,8); cyl(b,(0,.035,2.45),.3,.015,'Y',1,28); cyl(b,(0,.045,2.45),.24,.012,'Y',2,28); cyl(b,(0,.028,2.45),.3,.01,'Y',0,28); box(b,(0,.04,1.98),(.5,.012,.22),2)
o=lettres('50',(0,.056,2.45),.27,'black','p50'); group('panneau',b,['gris','rouge','blanc'],[o])
# tampon de regard et grille d'avaloir (posés à plat sur la chaussée)
b=bmesh.new(); cyl(b,(0,0,.004),.42,.012,'Z',0,28); cyl(b,(0,0,.006),.36,.014,'Z',1,28)
for i in range(-3,4):
    for j in range(-3,4):
        if i*i+j*j<9.5: box(b,(i*.095,j*.095,.013),(.055,.055,.006),0)
add('plaque',b,['gris','poteau'])
b=bmesh.new(); box(b,(0,0,.004),(.46,.8,.012),0); box(b,(0,0,.008),(.4,.74,.01),1); [box(b,(0,-.32+.08*k,.012),(.4,.035,.01),0) for k in range(9)]; add('avaloir',b,['gris','black'])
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
    if k<5:
        for i in range(3 if k<2 else 2):
            a=rnd.random()*math.tau; ax=Vector((math.cos(a),math.sin(a),.15)); e=(d*1.0+ax*rnd.uniform(.55,.95)).normalized(); e.z=max(e.z,.05); limb(q,e.normalized(),l*rnd.uniform(.62,.8),r*.62,k+1)
limb(Vector((0,0,0)),Vector((.02,.01,1)).normalized(),2.5,.15,0); t=from_bm(b,'tree_trunk',['ecorce'],None,60); R.append(t)
me=bpy.data.meshes.new('tree_leaves'); V=[];F=[];UV=[];NO=[]; ctr=sum((p for p,_ in tips),Vector())/len(tips); rnd.shuffle(tips); 
RAD=max((p-ctr).length for p,_ in tips); CO=[]
for p,d in tips[:620]:
    for _ in range(2):
        s=rnd.uniform(.34,.62); n=((p-ctr).normalized()*.7+Vector([rnd.gauss(0,.7) for _ in range(3)])).normalized(); u=n.orthogonal().normalized(); u=Matrix.Rotation(rnd.random()*6.3,3,n)@u; w=n.cross(u); c=p+Vector([rnd.gauss(0,.24) for _ in range(3)]); i=len(V); t=min(1,(c-ctr).length/RAD); sh=(.3+.7*t**1.4)*(.72+.28*max(0,min(1,.5+(c.z-ctr.z)/3)))*rnd.uniform(.82,1.12)
        for a,bb in ((-1,-1),(1,-1),(1,1),(-1,1)): q=c+u*a*s+w*bb*s-n*.12*(a*a+bb*bb-1); V.append(q); NO.append(((q-ctr).normalized()*1.1+n*.35*(1 if n.dot(q-ctr)>0 else -1)+Vector((0,0,.3))).normalized()); CO.append(sh)
        F.append((i,i+1,i+2,i+3)); UV+=[(0,0),(1,0),(1,1),(0,1)]
me.from_pydata(V,[],F); me.attributes.new('_AO','FLOAT','POINT').data.foreach_set('value',CO); ul=me.uv_layers.new(name='UVMap'); ul.data.foreach_set('uv',np.array(UV,'f4').ravel()); me.materials.append(M['feuille']); [setattr(p,'use_smooth',True) for p in me.polygons]; me.normals_split_custom_set_from_vertices(NO); R.append(link(bpy.data.objects.new('tree_leaves',me)))
print('tips',len(tips),'hauteur',max(p.z for p,_ in tips))
g['occlusion_props'](R)
bpy.ops.export_scene.gltf(filepath=OUT+'/props.glb',export_format='GLB',export_yup=True,export_apply=True,export_animations=False,export_attributes=True); print('OK props',os.path.getsize(OUT+'/props.glb')//1024,'Ko',[o.name for o in R])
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
for k in range(210):
    a=rnd.random()*math.tau; r=.82*math.sqrt(rnd.random()); leaf(Vector((math.cos(a)*r*.86,math.sin(a)*r*.86,rnd.uniform(-.3,.3))),a-math.pi/2+rnd.gauss(0,.8),rnd.uniform(.13,.22),rnd.gauss(0,.45))
for i,c in enumerate([(.1,.2,.035),(.17,.27,.05),(.065,.14,.03)]): mat(f'lf{i}',c,.6)
from_bm(b,'f',['lf0','lf1','lf2'],None,0)
c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=2.1; o=bpy.data.objects.new('c',c); o.location=(0,0,5); link(o); sc.camera=o
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=1.6
sc.render.engine='CYCLES'; sc.cycles.samples=48; sc.render.film_transparent=True; sc.render.resolution_x=sc.render.resolution_y=512; sc.view_settings.view_transform='Standard'; sc.render.image_settings.color_mode='RGBA'; sc.render.filepath=os.path.abspath('../out/leaf.png'); bpy.ops.render.render(write_still=True)
from PIL import Image, ImageFilter
im=Image.open('../out/leaf.png'); a=np.array(im).astype('f4'); al=a[...,3]/255; from scipy.ndimage import gaussian_filter as gf
bl=np.dstack([gf(a[...,i]*al,14)/np.maximum(gf(al,14),1e-3) for i in range(3)]); rgb=a[...,:3]*al[...,None]+bl*(1-al[...,None]); Image.fromarray(np.dstack([rgb,a[...,3]]).clip(0,255).astype('u1')).save(OUT+'/tex/leaf.png'); print('OK leaf')
