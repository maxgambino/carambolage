"""16 intérieurs (8 commerces, 8 logements) rendus par Cycles -> tex/rooms.jpg (4 x 4 vues de 512 x 256).
Chaque vue cadre exactement l'ouverture de la pièce : le jeu retrouve la profondeur en projetant le rayon de vue dans la boîte."""
import bpy, os, sys, math, random, numpy as np, addon_utils
from mathutils import Vector
SHOP=(6.,3.1,5.,4.); FLAT=(3.6,2.8,4.,3.)          # largeur, hauteur, profondeur, recul de la caméra
OUT=os.path.abspath('../web/assets/tex'); T=os.path.abspath('../out/rooms'); os.makedirs(T,exist_ok=True); ids=[int(a) for a in sys.argv[1:]] or range(16)
bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable('cycles'); sc=bpy.context.scene; mats={}
def M(c,r=.7,me=0,e=0):
    k=(tuple(round(v,3) for v in c),r,me,e)
    if k not in mats:
        m=bpy.data.materials.new('m'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF'].inputs; b['Base Color'].default_value=(*c,1); b['Roughness'].default_value=r; b['Metallic'].default_value=me
        if e: b['Emission Color'].default_value=(*c,1); b['Emission Strength'].default_value=e
        mats[k]=m
    return mats[k]
def add(me,m,loc=(0,0,0),rot=0):
    o=bpy.data.objects.new('o',me); o.location=loc; o.rotation_euler=(0,0,rot); me.materials.append(m); sc.collection.objects.link(o); return o
def box(x0,x1,y0,y1,z0,z1,m):
    v=[(x,y,z) for x in (x0,x1) for y in (y0,y1) for z in (z0,z1)]; me=bpy.data.meshes.new('b'); me.from_pydata(v,[],[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]); return add(me,m)
def cyl(x,y,z0,z1,r,m,r2=None,n=16):
    r2=r if r2 is None else r2; v=[(x+math.cos(i/n*math.tau)*q,y+math.sin(i/n*math.tau)*q,z) for z,q in ((z0,r),(z1,r2)) for i in range(n)]; me=bpy.data.meshes.new('c'); me.from_pydata(v,[],[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]+[tuple(range(n))[::-1],tuple(range(n,2*n))]); return add(me,m)
def build(k):
    r=random.Random(40+k); shop=k<8; W,H,D,_=SHOP if shop else FLAT; w=W/2; C=lambda s=.6,v=.6: __import__('colorsys').hsv_to_rgb(r.random(),r.uniform(.2,s),r.uniform(.15,v))
    wood=M((.3,.17,.085),.45); dark=M((.09,.05,.03),.4); white=M((.75,.74,.7)); steel=M((.5,.5,.52),.3,.9); blk=M((.02,.02,.022),.4)
    wall={0:(.72,.6,.42),1:(.24,.13,.08),2:(.8,.84,.82),3:(.45,.38,.28),4:(.7,.66,.62),5:(.55,.62,.45),6:(.62,.6,.64),7:(.5,.12,.08),8:(.7,.62,.5),9:(.3,.4,.42),10:(.75,.75,.7),11:(.55,.45,.5),12:(.62,.6,.55),13:(.66,.5,.36),14:(.6,.62,.66),15:(.7,.68,.6)}[k]
    wm=M(wall,.85); fl=M((.33,.2,.11) if k not in (2,4,6,10) else (.5,.49,.46),.3); t=.1
    box(-w,w,D,D+t,0,H,wm); box(-w-t,-w,0,D,0,H,wm); box(w,w+t,0,D,0,H,wm); box(-w-t,w+t,0,D,-t,0,fl); box(-w-t,w+t,0,D,H,H+t,white); box(-w,w,D-.02,D,0,.1,white)
    for i in range(int(D/.5)): box(-w,w,i*.5,i*.5+.008,0,.002,dark)
    def shelf(x0,x1,y0,y1,z0,z1,n,fn,m=wood):
        """rayonnage garni ; fn(x, étage) -> (largeur, hauteur, matière)"""
        side=x1-x0<y1-y0; a0,a1=(y0,y1) if side else (x0,x1); box(x0,x1,y1-.02 if not side else y0,y1,z0,z1,m) if not side else None
        for i in range(n+1): z=z0+(z1-z0)*i/n; box(x0,x1,y0,y1,z-.015,z+.015,m)
        for a in np.linspace(a0,a1,max(2,int((a1-a0)/1.1)+1)): box(*((x0,x1,a-.015,a+.015) if side else (a-.015,a+.015,y0,y1)),z0,z1,m)
        for i in range(n):
            z=z0+(z1-z0)*i/n+.016; h=(z1-z0)/n-.05; a=a0+.04
            while a<a1-.06:
                ww,hh,mm=fn(a,i); ww=min(ww,a1-a-.03); hh=min(hh,h)
                if mm: box(*((x0+.04,x1-.04,a,a+ww*.93) if side else (a,a+ww*.93,y0+.03,y1-.05)),z,z+hh,mm)
                a+=ww
    book=lambda a,i:(r.uniform(.03,.07),r.uniform(.2,.32),M(C(.8,.5),.6) if r.random()<.93 else None); goods=lambda a,i:(r.uniform(.07,.16),r.uniform(.1,.3),M(C(.9,.8),.4) if r.random()<.92 else None)
    def table(x,y,cloth=None,z=.75,s=.38):
        cyl(x,y,z-.03,z,s,cloth or wood); cyl(x,y,0,z,.03,blk); cyl(x,y,0,.03,.2,blk); cyl(x+.1,y,z,z+.12,.035,white); cyl(x-.12,y+.08,z,z+.2,.03,M((.05,.2,.1),.2))
        for q in (-1,1): X=x+q*(s+.24); box(X-.19,X+.19,y-.19,y+.19,.44,.47,dark); box(X+q*.17,X+q*.2,y-.19,y+.19,.47,.88,dark); [box(X+a-.015,X+a+.015,y+b-.015,y+b+.015,0,.44,dark) for a in (-.17,.17) for b in (-.17,.17)]
    def lamps(n,y,z,c=(1,.72,.42),e=14,s=.13):
        for i in range(n): x=-w+W*(i+.5)/n; cyl(x,y,z,z+.18,s,blk,s*.35); cyl(x,y,z-.02,z,s*.85,M(c,.5,0,e)); cyl(x,y,z+.18,H,.008,blk)
    def spots(c,e,n=3,m=2,s=.3):
        for i in range(n):
            for j in range(m): x=-w+W*(i+.5)/n; y=D*(j+.5)/m; box(x-s,x+s,y-s*.35,y+s*.35,H-.03,H-.01,M(c,.5,0,e))
    if k==0:
        bread=[M(c,.7) for c in ((.5,.25,.08),(.6,.34,.13),(.42,.19,.06))]; shelf(-w+.1,w-.1,D-.5,D-.05,1.0,2.5,3,lambda a,i:(r.uniform(.16,.34),r.uniform(.1,.24),r.choice(bread)))
        box(-w+.5,w-1.4,2.3,3,0,.95,M((.35,.05,.05),.4)); box(-w+.5,w-1.4,2.25,3.05,.95,.98,white); box(-w+.55,w-1.45,2.3,2.32,.98,1.35,M((.5,.6,.6),.05)); shelf(-w+.6,w-1.5,2.36,2.9,.98,1.3,1,lambda a,i:(.16,r.uniform(.06,.14),M(r.choice(((.7,.3,.3),(.8,.6,.3),(.35,.18,.1),(.85,.8,.7))),.5)),white); box(-1.6,1.6,D-.04,D-.02,2.62,2.95,M((.9,.7,.35),.5,0,1.6)); lamps(5,2.6,2.2); spots((1,.8,.55),7)
    if k==1:
        shelf(-w+.4,w-2.2,D-.35,D-.05,1.1,2.5,3,lambda a,i:(.09,r.uniform(.22,.32),M(r.choice(((.03,.2,.08),(.35,.15,.03),(.5,.45,.35),(.25,.02,.02))),.15)),dark); box(-w+.3,w-2.1,3.4,3.95,0,1.08,dark); box(-w+.25,w-2.05,3.35,4,1.08,1.13,M((.5,.48,.44),.2))
        for x in np.arange(-w+.8,w-2.3,.65): cyl(x,3.05,.7,.76,.16,M((.4,.04,.03),.5)); cyl(x,3.05,0,.7,.025,steel)
        for x,y in ((-2,.9),(-.3,1.1),(1.5,.85),(2.2,2.3),(-1.2,2.1),(.7,2.2)): table(x,y)
        lamps(6,3.3,1.95); lamps(3,1.4,2.1,s=.2); box(w-.05,w-.02,1.5,3.5,1.1,2.2,M((.6,.62,.62),.05,.9))
    if k==2:
        box(-w,w,D-.03,D-.01,2.55,2.95,M((.1,.9,.4),.5,0,2.2)); shelf(-w+.1,w-.1,D-.4,D-.04,.3,2.5,6,goods,white); shelf(-w+.02,-w+.4,.6,D-.6,.3,2.3,6,goods,white); shelf(w-.4,w-.02,.6,D-.6,.3,2.3,6,goods,white); box(-1.6,1.6,3,3.6,0,1,white); box(-1.6,1.6,2.98,3,.35,.7,M((.08,.55,.25),.4)); cyl(1,3.3,1,1.35,.02,blk); box(.8,1.2,3.25,3.28,1.2,1.5,blk); spots((.92,1,1),10,4,3,.4)
        shelf(-.9,.9,1.2,1.6,0,1.25,4,goods,white)
    if k==3:
        shelf(-w+.05,w-.05,D-.35,D-.04,0,2.7,8,book); shelf(-w+.02,-w+.33,.4,D-.4,0,2.7,8,book); shelf(w-.33,w-.02,.4,D-.4,0,2.7,8,book)
        for x in (-1.5,1.3):
            box(x-.9,x+.9,1.5,2.5,.72,.78,wood); [box(x+a-.03,x+a+.03,1.55+b,1.6+b,0,.72,wood) for a in (-.8,.8) for b in (0,.8)]
            for _ in range(26): X=x+r.uniform(-.8,.7);Y=1.55+r.uniform(0,.75); box(X,X+.15,Y,Y+.2,.78,.78+r.uniform(.03,.22),M(C(.8,.7),.5))
        lamps(4,2,2.3,s=.18); spots((1,.8,.58),6)
    if k==4:
        for y in (1.2,3.2):
            for x0 in (-2.6,.5):
                box(x0,x0+2,y-.015,y+.015,1.5,1.53,steel); [box(x-.015,x+.015,y-.2,y+.2,0,.03,steel) or box(x-.012,x+.012,y-.012,y+.012,0,1.5,steel) for x in (x0+.05,x0+1.95)]; a=x0+.1
                pal=[C(.5,.7) for _ in range(4)]
                while a<x0+1.9: h=r.uniform(.6,1.1); box(a,a+.035,y-.22,y+.22,1.48-h,1.47,M(r.choice(pal),.9)); a+=r.uniform(.045,.09)
        for x in (-1.9,-.9,2.2): c=M(C(.6,.6),.85); cyl(x,.55,0,.02,.2,steel); cyl(x,.55,.0,.85,.09,M((.05,.06,.1),.8),.12); cyl(x,.55,.85,1.45,.15,c,.17); cyl(x,.55,1.45,1.55,.05,white); cyl(x,.55,1.55,1.78,.08,white,.07)
        box(1.4,2.8,4.2,4.7,0,1,white); box(-2.6,-1.2,D-.03,D,0.2,2.3,M((.6,.62,.62),.05,.9)); spots((1,.93,.82),9,4,3)
    if k==5:
        fr=[M(c,.5) for c in ((.8,.08,.03),(.9,.4,.02),(.35,.6,.05),(.85,.7,.05),(.3,.03,.1),(.1,.35,.05))]
        for y,z in ((.5,.45),(1.0,.75),(1.5,1.05)):
            x=-w+.2
            while x<w-.6:
                c=r.choice(fr); box(x,x+.52,y,y+.45,z,z+.12,wood)
                for _ in range(16): X=x+r.uniform(.06,.46);Y=y+r.uniform(.05,.4); cyl(X,Y,z+.1,z+.2,.045,c,.02,8)
                x+=.56
            box(-w+.15,w-.15,y+.1,y+.4,0,z,dark)
        shelf(-w+.1,w-.1,D-.45,D-.04,.2,2.5,5,goods); shelf(-w+.02,-w+.35,2.2,D-.5,.2,2.4,5,goods); shelf(w-.35,w-.02,2.2,D-.5,.2,2.4,5,goods); spots((1,.92,.75),10,4,2)
    if k==6:
        for x in (-2.1,-.7,.7,2.1):
            box(x-.4,x+.4,D-.04,D-.01,.95,2.1,M((.65,.68,.7),.03,1)); box(x-.45,x+.45,D-.3,D-.03,.82,.88,wood); box(x-.4,x+.4,D-.035,D-.03,2.12,2.18,M((1,.9,.75),.5,0,14)); box(x-.28,x+.28,D-1.5,D-.95,.45,.58,blk); box(x-.28,x+.28,D-1.55,D-1.45,.58,1.15,blk); cyl(x,D-1.2,0,.45,.04,steel); cyl(x,D-1.2,0,.03,.26,steel); [cyl(x+q,D-.18,.88,1.08,.03,M(C(.8,.8),.3)) for q in (-.25,-.1,.2)]
        box(-w+.1,-w+.7,.7,2.4,.0,.45,M((.3,.05,.12),.8)); box(1.6,2.7,.9,1.4,0,1,white); spots((1,.95,.9),8,3,2)
    if k==7:
        cl=M((.8,.78,.72),.9)
        for x,y in ((-2.2,.8),(-.6,.9),(1.1,.8),(2.3,1.9),(-1.6,2.2),(.3,2.3),(1.9,3.2),(-2.3,3.5),(-.4,3.7)): table(x,y,cl,s=.42)
        shelf(-1.4,1.4,D-.3,D-.03,1,2.4,3,lambda a,i:(.09,.3,M((.12,.02,.02),.2)),dark); lamps(4,1.2,2.0,s=.16); lamps(4,3.2,2.0,s=.16); [box(x,x+.8,D-.03,D-.01,1.3,1.9,M(C(.6,.5),.6)) for x in (-2.7,1.8)]
    if not shop:
        q=k-8; cur=M([(.6,.55,.45),(.35,.1,.08),(.7,.7,.68),(.3,.35,.45),(.55,.5,.4),(.5,.3,.12),(.62,.62,.6),(.25,.3,.22)][q],.95); cw=[.35,.42,.3,.5,.9,.4,1.35,.35][q]
        for s in (-1,1):
            n=int(cw/.05)
            for i in range(n): x=s*(w-.75-i*.05) if q!=6 else s*(w-.4-i*.05); y=.14+.03*math.sin(i*1.9); cyl(x,y,.05,H-.12,.03,cur,.028,8)
        box(-w+.2,w-.2,.12,.14,H-.12,H-.1,blk); rug=M(C(.7,.4),.95); box(-1.1,1.1,1.2,2.8,.0,.015,rug)
        if q in (0,1,5,7): c=M(C(.4,.5),.9); box(-1.1,.9,2.9,3.7,.15,.45,c); box(-1.1,.9,3.55,3.85,.45,.9,c); box(-1.3,-1.1,2.9,3.8,.15,.65,c); box(.9,1.1,2.9,3.8,.15,.65,c); box(-.5,.4,1.7,2.2,.36,.4,wood)
        if q in (1,3,7): shelf(w-.34,w-.02,1.4,3.6,0,2.2,6,book)
        if q==2: shelf(-w+.1,w-.1,D-.4,D-.04,1.45,2.2,1,goods,white); box(-w+.1,w-.1,D-.65,D-.04,0,.9,white); box(-w+.1,w-.1,D-.67,D-.04,.9,.94,dark); table(.2,1.7); 
        if q==3: box(-1.2,.9,2.2,3.9,.2,.5,wood); box(-1.15,.85,2.2,3.85,.5,.68,M((.7,.7,.72),.9)); box(-1.3,1,3.88,3.95,.2,1.15,wood)
        for i in range(2): x=r.uniform(-1.2,.6); box(x,x+r.uniform(.4,.8),D-.03,D-.01,1.3,1.3+r.uniform(.4,.8),M(C(.7,.6),.5))
        cyl(1.25,3.3,0,1.45,.015,blk); cyl(1.25,3.3,1.4,1.7,.2,M((1,.7,.4),.8,0,5 if q!=2 else 0),.13); cyl(0,2,H-.5,H-.3,.2,M((1,.78,.5),.8,0,9),.12)
        if q in (0,4,6): cyl(-1.35,.8,0,.35,.14,M((.4,.15,.08),.8),.18); [cyl(-1.35+r.gauss(0,.12),.8+r.gauss(0,.1),.35,r.uniform(.8,1.3),.02,M((.05,.2,.05),.7),.09,6) for _ in range(9)]
    l=bpy.data.lights.new('jour','AREA'); l.energy=60 if shop else 26; l.size=W*.9; l.size_y=H*.8; l.shape='RECTANGLE'; l.color=(.8,.9,1); o=bpy.data.objects.new('jour',l); o.location=(0,-.6,H*.6); o.rotation_euler=(math.radians(75),0,0); o.visible_camera=False; sc.collection.objects.link(o)
c=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',c); w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=.02
sc.render.engine='CYCLES'; sc.cycles.samples=40; sc.cycles.use_denoising=True; sc.cycles.max_bounces=5; sc.render.resolution_x=512; sc.render.resolution_y=256; sc.render.threads_mode='FIXED'; sc.render.threads=1; sc.render.image_settings.file_format='HDR'; sc.view_settings.view_transform='Raw'
for k in ids:
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    build(k); W,H,D,d=SHOP if k<8 else FLAT; cam=bpy.data.objects.new('c',c); sc.collection.objects.link(cam); sc.camera=cam; cam.location=(0,-d,H/2); cam.rotation_euler=(math.pi/2,0,0); c.sensor_fit='HORIZONTAL'; c.angle=2*math.atan(W/2/d); sc.render.pixel_aspect_x=1; sc.render.pixel_aspect_y=H/(W*.5)
    if sc.render.pixel_aspect_y<1: sc.render.pixel_aspect_x=1/sc.render.pixel_aspect_y; sc.render.pixel_aspect_y=1
    sc.render.filepath=f'{T}/{k}.hdr'; bpy.ops.render.render(write_still=True); print('OK pièce',k,flush=True)
