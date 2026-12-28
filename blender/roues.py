"""Roues détaillées des voitures -> roues.glb : pneu à flanc bombé, jante usinée concave, disque ventilé, étrier fixe, voile flou pour la vitesse.
Noms : <véhicule>_R (roue, tournée d'un demi-tour pour la gauche), ..._lo (de loin), ..._e (étrier, ne tourne pas), ..._d (disque flou). Repère : axe X, extérieur vers +X à droite."""
import sys; sys.argv=['cars.py','rien']
import runpy, os, math
g=runpy.run_path('cars.py',run_name='x'); globals().update({k:g[k] for k in ('bpy','bmesh','cyl','box','from_bm','mat','M','OUT','Vector','Matrix','link','np','SPECS','occlusion')})
mat('alu',(.78,.79,.8),.2,1.); mat('alug',(.5,.51,.53),.3,1.); mat('fut',(.045,.046,.05),.42,.7); mat('pneu',(.026,.026,.027),.86); mat('flanc',(.034,.034,.035),.62); mat('disque',(.5,.49,.48),.3,1.); mat('cloche',(.1,.1,.1),.5,.8)
mat('etrier_r',(.62,.02,.012),.28); mat('etrier_g',(.3,.3,.31),.45,.7); mat('voile',(.3,.305,.32),.34,.9)
#          jante : nombre de branches, écart en V, largeur moyeu, largeur jante, creux, usiné, étrier
ST={'coupe':(5,.17,.017,.0125,.55,True,'etrier_r'),'sedan':(5,.3,.02,.016,.3,False,'etrier_g'),'taxi':(12,0,.017,.015,.2,False,'etrier_g'),'hatch':(7,0,.026,.034,.25,False,'etrier_g'),'suv':(6,.2,.024,.02,.35,True,'etrier_g'),'van':(8,0,.034,.05,.15,False,'etrier_g')}
def tour(b,pr,mi,seg,close=False):
    R=[[b.verts.new((x,math.cos(i/seg*math.tau)*q,math.sin(i/seg*math.tau)*q)) for q,x in pr] for i in range(seg)]; F=[]
    for i in range(seg):
        A,B=R[i],R[(i+1)%seg]
        for j in range(len(pr)-1): f=b.faces.new((A[j],A[j+1],B[j+1],B[j])); f.material_index=mi[j] if isinstance(mi,(list,tuple)) else mi; F.append(f)
    return F
NO=['pneu','flanc','alu','fut','disque','cloche','black','alug']
def roue(nm,r,w,st):
    n,ec,w0,w1,creux,usine,_=st; b=bmesh.new(); k=r/.33; ri=.735*r; seg=48
    # pneu : talon, flanc bombé avec deux filets en relief, épaule, bande de roulement à quatre rainures
    fl=[(ri-.004,.40),(ri+.006,.455),(ri+.14*(r-ri),.50),(ri+.18*(r-ri),.512),(ri+.24*(r-ri),.512),(ri+.28*(r-ri),.505),(ri+.5*(r-ri),.522),(ri+.68*(r-ri),.512),(ri+.71*(r-ri),.519),(ri+.76*(r-ri),.517),(ri+.79*(r-ri),.503),(r-.018*k,.475),(r-.006*k,.44)]
    ba=[(r-.001,.4)]; 
    for c in (.27,.09): ba+=[(r,c+.022),(r-.008,c+.018),(r-.008,c-.018),(r,c-.022)]
    pr=[(q,x*w) for q,x in fl+ba]; di=[(ri-.004,.4),(ri+.2*(r-ri),.505),(ri+.7*(r-ri),.512),(r-.012*k,.46)]; pr=pr+[(q,-x*w) for q,x in reversed(ba)]+[(q,-x*w) for q,x in reversed(di)]; mi=[1]*(len(fl)-1)+[0]*(len(pr)-len(fl)); tour(b,pr,mi,seg)
    J=[(ri*1.004,.405),(ri*1.018,.45),(ri*1.012,.468),(ri*.985,.468),(ri*.968,.452),(ri*.955,.41),(ri*.945,.3),(ri*.925,.1),(ri*.93,-.42)]
    tour(b,[(q,x*w) for q,x in J],[2 if usine else 7]*4+[3]*4,seg)
    cyl(b,(-w*.32,0,0),ri*.93,.008,'X',6,30)
    # disque percé et sa cloche
    rd=ri*.86; tour(b,[(rd*.56,.012),(rd,.012),(rd,-.012),(rd*.56,-.012)],4,36); cyl(b,(.004,0,0),rd*.57,.034,'X',5,28); cyl(b,(w*.12,0,0),ri*.2,w*.16,'X',5,18)
    for i in range(18):
        for q,o in ((.68,0),(.8,.5),(.92,1)): a=(i+o*.6)/18*math.tau; cyl(b,(.0125,math.cos(a)*rd*q,math.sin(a)*rd*q),.0042*k,.0012,'X',6,5)
    # branches concaves à arêtes chanfreinées
    want=[]; xj=w*.44; xm=xj-creux*w*.42; ff=2 if usine else 7; fs=3 if usine else 7
    def branche(a0,a1):
        rows=[]; m=8
        for i in range(m):
            t=i/(m-1); q=ri*(.17+.79*t); a=a0+(a1-a0)*min(1,t*1.15)**.8; ww=(w0+(w1-w0)*t)*k*(1+.55*max(0,t-.82)/.18+.5*max(0,.15-t)/.15); x=xm+(xj-.006-xm)*t**1.9; c,s=math.cos(a),math.sin(a); d=.03*k*(1-.25*t)
            rows.append([b.verts.new((px,c*q-s*h,s*q+c*h)) for h,px in ((-ww*1.12,x-d),(-ww,x-.006),(-ww*.66,x),(ww*.66,x),(ww,x-.006),(ww*1.12,x-d))])
        for A,B in zip(rows,rows[1:]):
            for j in range(5): f=b.faces.new((A[j],A[j+1],B[j+1],B[j])); f.material_index=ff if j==2 else fs; am=(a0+a1)/2; h=(-1,-.4,0,.4,1)[j]; want.append((f,Vector((1-abs(h),-math.sin(am)*h,math.cos(am)*h))))
    for i in range(n):
        a=i/n*math.tau; 
        for s in ((-1,1) if ec else (0,)): branche(a+s*ec*.35,a+s*ec*(1.25 if n<6 else 1.1))
    tour(b,[(ri*.235,xm-.034),(ri*.23,xm+.002),(ri*.2,xm+.005),(ri*.12,xm+.003),(ri*.112,xm-.008),(0.001,xm-.008)],[fs,ff,ff,6,3],24)
    tour(b,[(ri*.1,xm-.008),(ri*.092,xm+.006),(ri*.07,xm+.008),(.001,xm+.0085)],[7,7,3],18)
    for i in range(5): a=(i+.5)/5*math.tau; cyl(b,(xm+.002,math.cos(a)*ri*.162,math.sin(a)*ri*.162),.0088*k,.02,'X',7,6)
    # valve
    cyl(b,(w*.36,ri*.93*math.cos(.4),ri*.93*math.sin(.4)),.005,.03,'X',6,5)
    bmesh.ops.recalc_face_normals(b,faces=b.faces)
    for f,d in want:
        f.normal_update()
        if f.normal.dot(d)<0: f.normal_flip()
    return b
def etrier(r,w,st):
    b=bmesh.new(); ri=.735*r; rd=ri*.86; k=r/.33; A=[]; n=9
    for i in range(n):
        t=i/(n-1); a=-.62+1.24*t; e=min(1,min(t,1-t)*6+.35); c,s=math.sin(a),math.cos(a); A.append([b.verts.new((x*w,c*q,s*q)) for q,x in ((rd*(.64+.05*(1-e)),.075*e),(rd*.7,.135*e),(rd*.92,.14*e),(rd*1.035,.09*e),(rd*1.045,-.12),(rd*.64,-.12))])
    for P,Q in zip(A,A[1:]):
        for j in range(5): b.faces.new((P[j],P[j+1],Q[j+1],Q[j]))
    for P in (A[0],A[-1]): b.faces.new(P)
    for a in (-.28,.28): cyl(b,(w*.14,math.sin(a)*rd*.81,math.cos(a)*rd*.81),rd*.1,.008,'X',0,14)
    bmesh.ops.recalc_face_normals(b,faces=b.faces); return b
def miroir(b):
    for v in b.verts: v.co.x*=-1
    bmesh.ops.reverse_faces(b,faces=b.faces); return b
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
root=link(bpy.data.objects.new('roues',None)); L=[]
for nm,st in ST.items():
    r,w=SPECS[nm]['wr'],SPECS[nm]['ww']
    for sd,sg in (('R',1),):
        f=(lambda b:b) if sg>0 else miroir
        L.append((from_bm(f(roue(nm,r,w,st)),f'wheel{nm}_{sd}',NO,root,34),f'{nm}_{sd}')); L.append((from_bm(f(etrier(r,w,st)),f'wheel{nm}_{sd}_e',[st[6]],root,40),f'{nm}_{sd}_e'))
        b=bmesh.new(); ri=.735*r; tour(b,[(ri*.24,w*(.44-st[4]*.42)+.006),(ri*.6,w*(.44-st[4]*.3)+.006),(ri*.95,w*.43)],0,36); bmesh.ops.recalc_face_normals(b,faces=b.faces)
        if sum(q.normal.x for q in b.faces)<0: bmesh.ops.reverse_faces(b,faces=b.faces)
        L.append((from_bm(f(b),f'wheel{nm}_{sd}_d',['voile'],root,60),f'{nm}_{sd}_d'))
occlusion(root)
for o,n in list(L):
    o.name=n; o.parent=None
    if n[-2:] in ('_L','_R'):
        q=o.copy(); q.data=o.data.copy(); q.name=n+'_lo'; link(q); d=q.modifiers.new('d','DECIMATE'); d.ratio=.12
bpy.data.objects.remove(root)
bpy.ops.export_scene.gltf(filepath=OUT+'/roues.glb',export_format='GLB',export_yup=True,export_apply=True,export_texcoords=False,export_animations=False,export_attributes=True)
print('OK roues',os.path.getsize(OUT+'/roues.glb')//1024,'Ko',{n:sum(len(p.vertices)-2 for p in o.data.polygons) for o,n in L if n.endswith(('_R','_R_e'))})
# aperçu
if os.environ.get('VUE'):
    import addon_utils; addon_utils.enable('cycles'); sc=bpy.context.scene; k=0
    for o in list(bpy.data.objects):
        n=o.name
        if n.endswith('_R') or n.endswith('_R_e'): i=list(ST).index(n.split('_')[0]); o.location=(0,(i%3)*.85,-(i//3)*.85)
        else: o.hide_render=True
    c=bpy.data.cameras.new('c'); c.lens=60; q=link(bpy.data.objects.new('c',c)); q.location=(4.2,-.6,.3); q.rotation_euler=(Vector((0,.85,-.42))-q.location).to_track_quat('-Z','Y').to_euler(); sc.camera=q
    l=bpy.data.lights.new('l','AREA'); l.size=3; l.energy=260; q=link(bpy.data.objects.new('l',l)); q.location=(3,-2,3); q.rotation_euler=(Vector((0,.8,-.4))-q.location).to_track_quat('-Z','Y').to_euler()
    wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; wd.node_tree.nodes['Background'].inputs[0].default_value=(.6,.7,.85,1); wd.node_tree.nodes['Background'].inputs[1].default_value=.6
    sc.render.engine='CYCLES'; sc.cycles.samples=32; sc.render.resolution_x=1200; sc.render.resolution_y=820; sc.render.filepath=os.path.abspath('../out/roues.png'); bpy.ops.render.render(write_still=True)
