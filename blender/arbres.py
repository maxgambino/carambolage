"""Arbres -> arbres.glb : platane de rue (charpente obtenue par colonisation de l'espace) et palmier du quai.
Textures rendues par Cycles : tex/feuille.webp (rameaux de platane, 2 x 2) et tex/palme.webp (une palme)."""
import sys; quoi=sys.argv[1:] or ['mailles','feuille','palme']; sys.argv=['cars.py','rien']
import runpy, os, math, random
g=runpy.run_path('cars.py',run_name='x'); globals().update({k:g[k] for k in ('bpy','bmesh','cyl','box','from_bm','mat','M','OUT','Vector','Matrix','link','np')})
from scipy.spatial import cKDTree
rnd=random.Random(21); rg=np.random.default_rng(21)
mat('ecorce',(.3,.27,.2),.9); mat('feuille',(1,1,1),.6)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
def cartes(nm,V,F,UV,NO,CO):
    me=bpy.data.meshes.new(nm); me.from_pydata(V,[],F); me.attributes.new('_AO','FLOAT','POINT').data.foreach_set('value',np.array(CO,'f4')); u=me.uv_layers.new(name='UVMap'); li=np.empty(len(me.loops),'i4'); me.loops.foreach_get('vertex_index',li); u.data.foreach_set('uv',np.array(UV,'f4')[li].ravel()); me.materials.append(M['feuille']); [setattr(p,'use_smooth',True) for p in me.polygons]; me.normals_split_custom_set_from_vertices([tuple(Vector(n).normalized()) for n in NO]); return link(bpy.data.objects.new(nm,me))
def ombre_tronc(o,f):
    o.data.attributes.new('_AO','FLOAT','POINT').data.foreach_set('value',np.array([f(v.co) for v in o.data.vertices],'f4'))
if 'mailles' in quoi:
    # ------------------------------------------------ platane
    C0=np.array([0,0,5.9]); RA=np.array([2.5,2.5,3.]); A=rg.normal(size=(2600,3)); A/=np.linalg.norm(A,axis=1)[:,None]; A*=rg.random((2600,1))**.38
    A=A[A[:,2]>-.8]; b=rg.normal(size=(9,3)); b/=np.linalg.norm(b,axis=1)[:,None]; A*=(.72+.42*np.clip((A@b.T).max(1)/np.linalg.norm(A,axis=1),0,1)[:,None]**3); A=C0+A*RA
    P=[np.array([0,0,z+0.]) for z in np.arange(0,3.01,.25)]; P=[p+np.array([.05*math.sin(p[2]*1.3),.04*math.sin(p[2]*2+1),0]) for p in P]; PA=[i-1 for i in range(len(P))]; pas=.27; Q=A.copy()
    for it in range(70):
        if not len(Q): break
        d,i=cKDTree(np.array(P)).query(Q); dq=(Q-np.array(P)[i])/np.maximum(d,1e-6)[:,None]; ok=d<4.; neuf=[]
        for k in np.unique(i[ok]):
            v=dq[(i==k)&ok].sum(0); n=np.linalg.norm(v)
            if n<1e-3: continue
            v=v/n+rg.normal(size=3)*.12+np.array([0,0,.12]); v/=np.linalg.norm(v); q=P[k]+v*pas
            if min(np.linalg.norm(q-P[c]) for c in range(len(P)) if PA[c]==k) <.1 if any(x==k for x in PA) else False: continue
            neuf.append((q,k))
        if not neuf: break
        for q,k in neuf: P.append(q); PA.append(int(k))
        d,_=cKDTree(np.array([q for q,_ in neuf])).query(Q); Q=Q[d>.44]
    P=np.array(P); n=len(P); E=[[] for _ in range(n)]
    for i in range(1,n): E[PA[i]].append(i)
    R=np.zeros(n); ex=math.log(sum(not e for e in E))/math.log(16)
    for i in range(n-1,-1,-1): R[i]=(sum(R[c]**ex for c in E[i]))**(1/ex) if E[i] else .0103
    R*=.165/R[0]; R[0]*=1.35; R[1]*=1.12
    b=bmesh.new()
    def tube(ch):
        s=9 if R[ch[1]]>.07 else 6 if R[ch[1]]>.028 else 4; u=None; prev=None
        for j,i in enumerate(ch):
            d=Vector(P[ch[min(j+1,len(ch)-1)]]-P[ch[max(j-1,0)]]).normalized(); u=(d.orthogonal() if u is None else (u-d*u.dot(d))).normalized(); w=d.cross(u); r=R[ch[1]]*1.05 if j==0 and i else R[i]
            ring=[b.verts.new(Vector(P[i])+(u*math.cos(a)+w*math.sin(a))*r*(1+.07*math.sin(3*a+i))) for a in (k/s*math.tau for k in range(s))]
            if prev:
                for k in range(s): b.faces.new((prev[k],prev[(k+1)%s],ring[(k+1)%s],ring[k]))
            prev=ring
    def suit(i0,i):
        ch=[i0,i]
        while E[i]:
            f=sorted(E[i],key=lambda c:-R[c]); [suit(i,c) for c in f[1:] if R[c]>.0145]; i=f[0]; ch.append(i)
            if R[i]<.0125: break
        tube(ch[:2]+ch[3:-1:2]+ch[-1:] if len(ch)>5 and R[ch[1]]<.05 else ch)
    sys.setrecursionlimit(9000); suit(0,1); t=from_bm(b,'platane_tronc',['ecorce'],None,60); ombre_tronc(t,lambda c:max(.3,1-max(0,(c.z-3)/3.2)*.75))
    # rameaux feuillus : une carte pliée par bout de branche
    bouts=[i for i in range(n) if R[i]<.022 and P[i][2]>3.1]; rnd.shuffle(bouts); V=[];F=[];UV=[];NO=[];CO=[]; fait=[]
    def pose(c,d,s):
        out=Vector((c-C0)/RA); l=out.length; o=out.normalized(); d=(d*.8+o*.6+Vector([rnd.gauss(0,.35) for _ in range(3)])+Vector((0,0,-.12))).normalized(); no=(o*.8+Vector((0,0,.75))+Vector([rnd.gauss(0,.45) for _ in range(3)])); no=(no-d*no.dot(d)).normalized(); w=d.cross(no); i=len(V); e=rnd.randrange(4); u0,v0=(e%2)*.5,(e//2)*.5; fl=rnd.random()<.5
        ao=(.32+.68*min(1,l)**1.8)*(.62+.38*max(0,min(1,.55+out.z*.6)))*rnd.uniform(.84,1.12)
        for a in (-1,0,1):
            for q in (0,1):
                p=Vector(c)+d*s*(q*1.02-.3)+w*a*s*.5-no*(abs(a)*.13+q*q*.12)*s; V.append(p); UV.append((u0+.5*(.5+(-a if fl else a)*.5),v0+.5*q)); NO.append(Vector((p-Vector(C0)).to_tuple()).normalized()*.75+no*.65+w*a*.3); CO.append(min(1,ao*(.8+.25*q)))
        for a in (0,2): F.append((i+a,i+a+1,i+a+3,i+a+2))
    for i in bouts:
        if any(np.linalg.norm(P[i]-q)<.3 for q in fait[-160:]): continue
        if len(fait)>=430: break
        fait.append(P[i]); d=Vector(P[i]-P[PA[i]]).normalized(); pose(P[i],d,rnd.uniform(.85,1.25)); rnd.random()<.75 and pose(P[i]+rg.normal(size=3)*.22,d,rnd.uniform(.75,1.05))
    cartes('platane_feuilles',V,F,UV,NO,CO); print('OK platane noeuds',n,'tronc',sum(len(p.vertices)-2 for p in t.data.polygons),'cartes',len(F)*2,'haut',round(max(v.z for v in V),1))
    # ------------------------------------------------ palmier : stipe annelé, couronne de palmes arquées
    b=bmesh.new(); H=6.6; s=12; prev=None; ax=lambda z: Vector((.35*(z/H)**2,.1*math.sin(z*.5),z)); zs=[0,.12,.3]+[.3+k*.2 for k in range(1,32)]
    for j,z in enumerate(zs):
        r=(.2+.12*math.exp(-z*2.4)+.05*math.exp(-((z-H)/.5)**2))*(1+(.045 if j%2 else -.02)); ring=[b.verts.new(ax(min(z,H))+Vector((math.cos(a),math.sin(a),0))*r) for a in (k/s*math.tau for k in range(s))]
        if prev:
            for k in range(s): b.faces.new((prev[k],prev[(k+1)%s],ring[(k+1)%s],ring[k]))
        prev=ring
    T=ax(H); b.faces.new(prev)
    V=[];F=[];UV=[];NO=[];CO=[]; NP=44
    for k in range(NP):
        t=(k+.5)/NP; az=k*2.39996+rnd.gauss(0,.12); el=math.radians(82-118*t**.85+rnd.gauss(0,4)); L=rnd.uniform(2.5,3.05)*(1-.25*(1-t)**3); wd=.5; p=T+Vector((math.cos(az)*.1,math.sin(az)*.1,.05-.3*t)); h=Vector((math.cos(az),math.sin(az),0)); si=Vector((-math.sin(az),math.cos(az),0)); m=8; i=len(V); vr=rnd.uniform(-.25,.25)
        for j in range(m+1):
            u=j/m; e=el-u*u*(1.25+.35*t); d=h*math.cos(e)+Vector((0,0,1))*math.sin(e); up=si.cross(d)*-1; up=up if up.z>0 or t>.8 else -up; w=si*math.cos(vr)+up*math.sin(vr)
            for a in (-1,0,1): V.append(p+w*a*wd*(1 if u<.92 else .8)-up*abs(a)*(.2+.1*u)+up*0); UV.append(((a+1)/2,u)); NO.append(up*.8+w*a*.5+Vector((0,0,.45))+h*.25); CO.append((.42+.58*min(1,u*1.7))*(.55+.45*(1-t)**.6)*rnd.uniform(.95,1.05))
            p=p+d*L/m
        for j in range(m):
            for a in (0,1): F.append((i+j*3+a,i+j*3+a+1,i+j*3+a+4,i+j*3+a+3))
    t=from_bm(b,'palmier_tronc',['ecorce'],None,70); ombre_tronc(t,lambda c:max(.35,1-max(0,(c.z-5.4)/1.2)*.6)); cartes('palmier_feuilles',V,F,UV,NO,CO); print('OK palmier',len(F)*2)
    bpy.ops.export_scene.gltf(filepath=OUT+'/arbres.glb',export_format='GLB',export_yup=True,export_apply=True,export_animations=False,export_attributes=True); print('OK arbres',os.path.getsize(OUT+'/arbres.glb')//1024,'Ko')
import addon_utils; addon_utils.enable('cycles'); sc=bpy.context.scene
def rendu(nom,rx,ry,ech,cx,cy):
    c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=ech; o=link(bpy.data.objects.new('c',c)); o.location=(cx,cy,5); sc.camera=o
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=.75
    l=bpy.data.lights.new('l','SUN'); l.energy=2.1; l.angle=.3; o=link(bpy.data.objects.new('l',l)); o.rotation_euler=(.5,.35,0)
    sc.render.engine='CYCLES'; sc.cycles.samples=40; sc.render.film_transparent=True; sc.render.resolution_x=rx; sc.render.resolution_y=ry; sc.view_settings.view_transform='Standard'; sc.render.image_settings.color_mode='RGBA'; sc.render.filepath=os.path.abspath(f'../out/{nom}.png'); bpy.ops.render.render(write_still=True)
    from PIL import Image; from scipy.ndimage import gaussian_filter as gf
    a=np.array(Image.open(f'../out/{nom}.png')).astype('f4'); al=a[...,3]/255; bl=np.dstack([gf(a[...,i]*al,12)/np.maximum(gf(al,12),2e-3) for i in range(3)]); moy=(a[...,:3]*al[...,None]).sum((0,1))/al.sum(); f=np.clip(gf(al,12)*40,0,1)[...,None]; bl=bl*f+moy*(1-f); rgb=a[...,:3]*al[...,None]+bl*(1-al[...,None]); Image.fromarray(np.dstack([rgb,a[...,3]]).clip(0,255).astype('u1')).save(OUT+f'/tex/{nom}.webp',quality=86,method=6,exact=True); print('OK',nom,round(float(al.mean()),2),os.path.getsize(OUT+f'/tex/{nom}.webp')//1024,'Ko')
def vide():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
if 'feuille' in quoi:
    vide(); b=bmesh.new(); T=[(.06,.17,.025),(.09,.22,.035),(.13,.27,.045),(.2,.3,.05),(.05,.13,.025)]
    for i,c in enumerate(T): mat(f'lf{i}',c,.55)
    mat('tige',(.13,.09,.05),.8); CT=[(0,0),(.1,.02),(.3,-.04),(.27,.1),(.5,.12),(.38,.27),(.55,.46),(.33,.45),(.27,.6),(.16,.62),(.1,.8),(0,1.)]; CT=CT+[(-x,y) for x,y in reversed(CT[1:-1])]
    def feuille(p,a,s):
        X=Matrix.Translation(p)@Matrix.Rotation(a-math.pi/2,4,'Z')@Matrix.Rotation(rnd.gauss(.1,.4),4,'X')@Matrix.Rotation(rnd.gauss(0,.45),4,'Y')@Matrix.Scale(s,4); mi=rnd.choice((0,0,1,1,1,2,2,3,4)); c=b.verts.new(X@Vector((0,.36,-.05))); v=[b.verts.new(X@Vector((x,y,.09*abs(x)-.1*y*y))) for x,y in CT]
        for i in range(len(v)): f=b.faces.new((c,v[i],v[(i+1)%len(v)])); f.material_index=mi
    def tige(p,q,r): bmesh.ops.create_cone(b,cap_ends=False,segments=6,radius1=r,radius2=r*.7,depth=(q-p).length,matrix=Matrix.Translation((p+q)/2)@(q-p).to_track_quat('Z','Y').to_matrix().to_4x4())
    for e in range(4):
        o=Vector((e%2+.5,e//2+.02,0)); k0=len(b.faces); 
        L=[o+Vector((.05*math.sin(t*4+e),t*.8,-.02)) for t in np.linspace(0,1,9)]
        for p,q in zip(L,L[1:]): tige(p,q,.007)
        for j in range(1,9):
            for sg in (-1,1):
                a=math.pi/2-sg*rnd.uniform(.55,1.05); l=.34*math.sin(math.pi*(j+1.2)/10.5)*rnd.uniform(.75,1.08); d=Vector((math.cos(a),math.sin(a),0)); q=L[j]+d*l; tige(L[j],q,.004)
                for t in (.35,.65,1.): 
                    for z in (0,1):
                        if rnd.random()<.88: w=a+rnd.gauss(0,.75); s=rnd.uniform(.1,.155); c=L[j]+d*l*t*rnd.uniform(.85,1); c.z=rnd.uniform(-.08,.12); x=c+Vector((math.cos(w),math.sin(w),0))*s; 
                        else: continue
                        if e%2+.02<min(x.x,c.x)-s*.5 and max(x.x,c.x)+s*.5<e%2+.98 and e//2+.02<min(x.y,c.y)-s*.3 and max(x.y,c.y)+s*.3<e//2+.985: feuille(c,w,s)
        feuille(L[-1],math.pi/2,.13)
    for f in b.faces:
        if len(f.verts)==4: f.material_index=5
    from_bm(b,'f',['lf0','lf1','lf2','lf3','lf4','tige'],None,0); rendu('feuille',1024,1024,2,1,1)
if 'palme' in quoi:
    vide(); b=bmesh.new()
    for i,c in enumerate([(.07,.15,.03),(.1,.2,.04),(.16,.23,.06)]): mat(f'pa{i}',c,.4)
    mat('rachis',(.3,.32,.1),.5)
    for sg in (-1,1):
        n=74
        for k in range(n):
            t=(k+.5)/n; y=.12+3.8*t; l=.47*min(1,(t+.05)*7)**.6*(1-.75*max(0,t-.72)/.28); a=math.radians(38+30*t+rnd.gauss(0,3)); d=Vector((sg*math.cos(a),math.sin(a),0)); w=Vector((-d.y,d.x,0))*.021; p=Vector((0,y,0)); z=rnd.uniform(0,.05); mi=rnd.choice((0,1,1,2)); r=[]
            l=min(l,.485/math.cos(a)); l=min(l,(3.98-y)/math.sin(a))
            for u in (0,.3,.7,1): c=p+d*l*u+Vector((0,-.05*u*u,z*u-.03*u*u)); e=(.55,1,.75,.03)[(0,.3,.7,1).index(u)]; r.append((b.verts.new(c-w*e),b.verts.new(c+Vector((0,0,-.012))),b.verts.new(c+w*e)))
            for A,B in zip(r,r[1:]):
                for j in (0,1): f=b.faces.new((A[j],A[j+1],B[j+1],B[j])); f.material_index=mi
    box(b,(0,1.95,.012),(.022,3.9,.02),3); from_bm(b,'f',['pa0','pa1','pa2','rachis'],None,0); rendu('palme',256,1024,4,0,2)

if 'vue' in quoi:
    vide(); bpy.ops.import_scene.gltf(filepath=OUT+'/arbres.glb'); 
    def img(m,f):
        m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); t=nt.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(OUT+f'/tex/{f}.webp'); b=nt.nodes.new('ShaderNodeBsdfPrincipled'); o=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(t.outputs[0],b.inputs['Base Color']); nt.links.new(t.outputs[1],b.inputs['Alpha']); nt.links.new(b.outputs[0],o.inputs[0]); b.inputs['Roughness'].default_value=.6
    for o in bpy.data.objects:
        if 'feuilles' in o.name: m=bpy.data.materials.new(o.name); o.data.materials.clear(); o.data.materials.append(m); img(m,'feuille' if 'plat' in o.name else 'palme')
        if 'palmier' in o.name: o.location.x=7
    c=bpy.data.cameras.new('c'); c.lens=40; q=link(bpy.data.objects.new('c',c)); q.location=(3.4,-17,2); q.rotation_euler=(Vector((3.4,0,4.6))-q.location).to_track_quat('-Z','Y').to_euler(); sc.camera=q
    l=bpy.data.lights.new('l','SUN'); l.energy=3.5; q=link(bpy.data.objects.new('l',l)); q.rotation_euler=(.8,.5,0); w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.6,.72,.9,1)
    sc.render.engine='CYCLES'; sc.cycles.samples=16; sc.cycles.transparent_max_bounces=24; sc.render.resolution_x=1200; sc.render.resolution_y=850; sc.render.filepath=os.path.abspath('../out/arbres.png'); bpy.ops.render.render(write_still=True)
