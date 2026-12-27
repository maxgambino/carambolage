"""Carambolage - niveau 1 : le carrefour. Géométrie + éclairage global cuit par Cycles.
x = est, y = nord, z = haut (Blender). usage : city.py build | bake-ground | bake-walls | env | sky | preview"""
import bpy, sys, os, math, json, random
import numpy as np
from mathutils import Vector, Matrix
A=os.path.abspath('../web/assets'); BL=os.path.abspath('../out/blend'); MODE=sys.argv[1]
SUN_EL,SUN_AZ=math.radians(26),math.radians(263)     # azimut boussole : ouest-sud-ouest
SUN_DIR=Vector((math.sin(SUN_AZ)*math.cos(SUN_EL),math.cos(SUN_AZ)*math.cos(SUN_EL),math.sin(SUN_EL)))
SUN_COL,SUN_E=(1.0,.76,.50),10.5
R,SW=11.0,4.6; B=R+SW                                 # demi-chaussée, trottoir, alignement des façades
Y0,Y1,X0,X1=-330.,250.,-270.,270.
KERB=.15
import addon_utils
def setup_light(clouds=True):
    sc=bpy.context.scene; addon_utils.enable('cycles'); sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.use_denoising=True
    s=bpy.data.lights.new('sun','SUN'); s.energy=SUN_E; s.color=SUN_COL; s.angle=math.radians(.7); o=bpy.data.objects.new('sun',s); o.rotation_euler=SUN_DIR.to_track_quat('Z','Y').to_euler(); sc.collection.objects.link(o)
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; N=nt.nodes.new; L=nt.links.new; bg=nt.nodes['Background']
    t=N('ShaderNodeTexSky'); t.sky_type='NISHITA'; t.sun_disc=False; t.sun_elevation=SUN_EL; t.sun_rotation=SUN_AZ; t.dust_density=2.2; t.air_density=1.1; t.ozone_density=1.5
    tc=N('ShaderNodeTexCoord'); sp=N('ShaderNodeSeparateXYZ'); L(tc.outputs['Generated'],sp.inputs[0])
    def m(op,a,b=None,c=None):
        n=N('ShaderNodeMath'); n.operation=op
        for i,v in enumerate((a,b,c)):
            if v is None: continue
            if isinstance(v,(int,float)): n.inputs[i].default_value=v
            else: L(v,n.inputs[i])
        return n.outputs[0]
    zc=m('ADD',m('MAXIMUM',sp.outputs[2],0.),.09); cb=N('ShaderNodeCombineXYZ'); L(m('DIVIDE',sp.outputs[0],zc),cb.inputs[0]); L(m('DIVIDE',sp.outputs[1],zc),cb.inputs[1])
    def cloud(scale,det,lo,hi,off,dis=.6,st=(1,1,1)):
        mp=N('ShaderNodeMapping'); mp.inputs['Location'].default_value=off; mp.inputs['Scale'].default_value=st; L(cb.outputs[0],mp.inputs[0])
        n=N('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=det; n.inputs['Roughness'].default_value=.58; n.inputs['Distortion'].default_value=dis; L(mp.outputs[0],n.inputs[0])
        r=N('ShaderNodeMapRange'); r.interpolation_type='SMOOTHSTEP'; L(n.outputs[0],r.inputs[0]); r.inputs[1].default_value=lo; r.inputs[2].default_value=hi; return r.outputs[0]
    fade=N('ShaderNodeMapRange'); L(sp.outputs[2],fade.inputs[0]); fade.inputs[1].default_value=.02; fade.inputs[2].default_value=.16
    cu=cloud(.62,9,.49,.66,(3.1,1.2,0)); ci=cloud(.9,7,.5,.95,(7,2,0),1.4,(.35,1.3,1)); dens=m('MULTIPLY',m('MINIMUM',m('ADD',m('MULTIPLY',cu,.9),m('MULTIPLY',ci,.4)),1.),fade.outputs[0])
    # éclairage des nuages : bord côté soleil doré, base bleutée
    dt=N('ShaderNodeVectorMath'); dt.operation='DOT_PRODUCT'; L(tc.outputs['Generated'],dt.inputs[0]); dt.inputs[1].default_value=SUN_DIR
    g=m('POWER',m('MAXIMUM',m('MULTIPLY_ADD',dt.outputs['Value'],.5,.5),0.),3.)
    mx=N('ShaderNodeMix'); mx.data_type='RGBA'; L(g,mx.inputs[0]); mx.inputs[6].default_value=(2.6,2.7,3.1,1); mx.inputs[7].default_value=(9.5,7.2,5.0,1)
    dk=cloud(.62,9,.56,.86,(3.02,1.27,0)); mm=N('ShaderNodeMix'); mm.data_type='RGBA'; L(m('MULTIPLY',dk,.6),mm.inputs[0]); L(mx.outputs[2],mm.inputs[6]); mm.inputs[7].default_value=(1.7,1.75,2.1,1)
    f=N('ShaderNodeMix'); f.data_type='RGBA'; L(dens if clouds else m('MULTIPLY',dens,0),f.inputs[0]); L(t.outputs[0],f.inputs[6]); L(mm.outputs[2],f.inputs[7]); L(f.outputs[2],bg.inputs[0]); bg.inputs[1].default_value=.17
    return o
# ================================================================ construction
class Mesh:
    def __init__(s): s.v=[]; s.f=[]; s.m=[]; s.uv=[]
    def quad(s,a,b,c,d,m,uv=None):
        i=len(s.v); s.v+=[a,b,c,d]; s.f.append((i,i+1,i+2,i+3)); s.m.append(m); s.uv+=uv or [(0,0),(1,0),(1,1),(0,1)]
    def box(s,x0,x1,y0,y1,z0,z1,m,sc=3.,bottom=False):
        U=lambda a,b:(a/sc,b/sc)
        for (a,b,c,d,p) in (((x0,y0,z0),(x1,y0,z0),(x1,y0,z1),(x0,y0,z1),(0,2)),((x1,y0,z0),(x1,y1,z0),(x1,y1,z1),(x1,y0,z1),(1,2)),((x1,y1,z0),(x0,y1,z0),(x0,y1,z1),(x1,y1,z1),(0,2)),((x0,y1,z0),(x0,y0,z0),(x0,y0,z1),(x0,y1,z1),(1,2)),((x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1),(0,1))): s.quad(a,b,c,d,m,[U(q[p[0]],q[p[1]]) for q in (a,b,c,d)])
        if bottom: a,b,c,d=(x0,y1,z0),(x1,y1,z0),(x1,y0,z0),(x0,y0,z0); s.quad(a,b,c,d,m,[U(q[0],q[1]) for q in (a,b,c,d)])
    def make(s,name,mats):
        me=bpy.data.meshes.new(name); me.from_pydata(s.v,[],s.f); used=sorted(set(s.m)); mp={k:i for i,k in enumerate(used)}
        for k in used: me.materials.append(mats[k])
        me.polygons.foreach_set('material_index',[mp[k] for k in s.m]); u=me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv',np.array(s.uv,'f4').ravel()); me.update()
        o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o
MATS={}
def mat(n,c,r=.8,me=0,em=None,es=0,tex=None):
    m=bpy.data.materials.new(n); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; b.inputs['Metallic'].default_value=me
    if em: b.inputs['Emission Color'].default_value=(*em,1); b.inputs['Emission Strength'].default_value=es
    MATS[n]=m
# préfixe = texture côté jeu : pl_ enduit, br_ brique, pv_ pavés, as_ asphalte
WALLS={'pl_creme':(.74,.63,.47),'pl_ocre':(.66,.42,.22),'pl_rose':(.66,.41,.33),'pl_blanc':(.78,.75,.69),'pl_gris':(.42,.42,.42),'pl_bleu':(.36,.45,.52),'br_rouge':(.37,.19,.14),'br_brun':(.27,.2,.16)}
def materials():
    for k,c in WALLS.items(): mat(k,c,.85)
    mat('pl_pierre',(.6,.56,.49),.8); mat('pl_beton',(.45,.44,.42),.85); mat('toit',(.13,.13,.135),.9)
    mat('vitre',(.02,.028,.032),.05); mat('vitre_store',(.55,.52,.46),.25); mat('vitre_lum',(.5,.3,.14),.2,0,(1,.55,.22),1.1); mat('vitrine',(.02,.024,.027),.04)
    mat('cadre_b',(.72,.71,.68),.5); mat('cadre_n',(.035,.037,.04),.4); mat('metal',(.32,.33,.34),.42,.9); mat('volet_v',(.08,.2,.16),.6); mat('volet_b',(.13,.22,.33),.6)
    for i,c in enumerate([(.42,.035,.03),(.03,.13,.2),(.05,.17,.1),(.55,.33,.05),(.05,.05,.055),(.3,.06,.16)]): mat(f'ens{i}',c,.45)
    mat('lettre',(.9,.88,.82),.4,0,(1,.93,.8),.9); mat('neon_v',(.05,.6,.2),.4,0,(.08,1,.35),3.5)
    mat('as_route',(.036,.035,.034),.82); mat('pv_trottoir',(.2,.19,.175),.8); mat('pl_bordure',(.36,.35,.33),.8); mat('as_station',(.075,.073,.07),.8)
    mat('marque',(.62,.61,.58),.6); mat('marque_j',(.7,.45,.05),.6); mat('tache',(.012,.012,.012),.6)
    mat('st_blanc',(.8,.8,.79),.35); mat('st_rouge',(.6,.025,.02),.35); mat('st_lum',(.95,.95,.9),.5,0,(1,.97,.9),4.5)
rnd=random.Random(11)
def text(s,size,loc,rotz,m,ext=0,align='CENTER',maxw=None):
    c=bpy.data.curves.new('t','FONT'); c.body=s; c.size=size; c.extrude=ext; c.align_x=align; c.align_y='CENTER'; c.resolution_u=3; o=bpy.data.objects.new('txt',c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update()
    if maxw and o.dimensions.x>maxw: c.size=size*maxw/o.dimensions.x
    o.rotation_euler=(math.pi/2,0,rotz); o.location=loc; c.materials.append(MATS[m]); dg=bpy.context.evaluated_depsgraph_get(); dg.update()
    me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); bpy.data.objects.remove(o); q=bpy.data.objects.new('txt',me); bpy.context.scene.collection.objects.link(q); return q
SHOPS=['BOULANGERIE','CAFÉ DE LA GARE','PHARMACIE','TABAC PRESSE','LIBRAIRIE','BRASSERIE LE PHARE','OPTIQUE','PRIMEUR','HÔTEL DU PORT','COIFFURE','GARAGE MODERNE','CINÉMA REX','FLEURISTE','QUINCAILLERIE','PIZZERIA ROMA','LAVERIE','ASSURANCES','AUTO-ÉCOLE']
rnd.shuffle(SHOPS); shop_i=[0]; TXT=[]; NEAR=lambda x,y: max(0,min(abs(x),abs(y))-30)+max(0,max(abs(x),abs(y))-30) 
def building(M,ox,oy,ux,uy,w,depth,floors,style,near):
    """façade : origine (ox,oy) au pied gauche vu de la rue, u = direction le long de la façade, la normale regarde la rue"""
    nx,ny=uy,-ux; wall,frame,win,shut=style; fh=3.25; gh=4.2; H=gh+fh*floors; nb=max(2,round(w/3.1)); bw=w/nb
    P=lambda a,d,z:(ox+ux*a+nx*d,oy+uy*a+ny*d,z)
    def q(a0,a1,z0,z1,d,m,s=3.): M.quad(P(a0,d,z0),P(a1,d,z0),P(a1,d,z1),P(a0,d,z1),m,[(a0/s,z0/s),(a1/s,z0/s),(a1/s,z1/s),(a0/s,z1/s)])
    def bx(a0,a1,d0,d1,z0,z1,m):
        q(a0,a1,z0,z1,d1,m)
        for a,(e0,e1) in ((a0,(d0,d1)),(a1,(d1,d0))): M.quad(P(a,e0,z0),P(a,e1,z0),P(a,e1,z1),P(a,e0,z1),m,[(e0/3,z0/3),(e1/3,z0/3),(e1/3,z1/3),(e0/3,z1/3)])
        M.quad(P(a0,d1,z1),P(a1,d1,z1),P(a1,d0,z1),P(a0,d0,z1),m); M.quad(P(a0,d0,z0),P(a1,d0,z0),P(a1,d1,z0),P(a0,d1,z0),m)
    def hole(a0,a1,z0,z1,h0,h1,y0,y1,m,dp):
        for r in ((a0,a1,z0,y0),(a0,a1,y1,z1),(a0,h0,y0,y1),(h1,a1,y0,y1)):
            if r[1]-r[0]>.01 and r[3]-r[2]>.01: q(*r,0,m)
        M.quad(P(h0,0,y0),P(h0,-dp,y0),P(h0,-dp,y1),P(h0,0,y1),m); M.quad(P(h1,-dp,y0),P(h1,0,y0),P(h1,0,y1),P(h1,-dp,y1),m); M.quad(P(h0,-dp,y1),P(h1,-dp,y1),P(h1,0,y1),P(h0,0,y1),m); M.quad(P(h0,0,y0),P(h1,0,y0),P(h1,-dp,y0),P(h0,-dp,y0),m)
    def glass(a0,a1,z0,z1,d,m,fr,mull,trans):
        j=[rnd.uniform(-.02,.02) for _ in range(4)]; M.quad(P(a0,d+j[0],z0),P(a1,d+j[1],z0),P(a1,d+j[2],z1),P(a0,d+j[3],z1),m)
        t=.06; e=d+.05
        for r in ((a0,a1,z0,z0+t),(a0,a1,z1-t,z1),(a0,a0+t,z0,z1),(a1-t,a1,z0,z1)): q(*r,e,fr)
        for k in range(1,mull+1): x=a0+(a1-a0)*k/(mull+1); q(x-.03,x+.03,z0,z1,e,fr)
        for z in trans: q(a0,a1,z-.025,z+.025,e,fr)
    lod=near<150
    # rez-de-chaussée commerçant
    k=0
    while k<nb:
        n=min(nb-k,rnd.choice((2,2,3))); n=nb-k if nb-k-n==1 else n; a0,a1=k*bw,(k+n)*bw; col=f'ens{rnd.randrange(6)}'; door=rnd.random()<.18
        if door: hole(a0,a1,0,gh,(a0+a1)/2-.9,(a0+a1)/2+.9,.05,3.0,wall,.3); glass((a0+a1)/2-.9,(a0+a1)/2+.9,.05,3.0,-.28,'volet_b' if rnd.random()<.5 else 'ens4','cadre_n',1,(2.4,))
        else:
            hole(a0,a1,0,gh,a0+.3,a1-.3,.45,3.05,'pl_pierre' if wall[:2]=='br' else wall,.35); glass(a0+.3,a1-.3,.45,3.05,-.33,'vitrine' if rnd.random()<.75 else 'vitre_lum','cadre_n',n*2-1,(2.55,)); bx(a0+.2,a1-.2,0,.09,3.08,3.72,col)
            if lod and shop_i[0]<60:
                s=SHOPS[shop_i[0]%len(SHOPS)]; shop_i[0]+=1; c=P((a0+a1)/2,.12,3.4); TXT.append((s,.46,c,math.atan2(uy,ux),'lettre',(a1-a0)*.8))
                if s=='PHARMACIE':
                    for (w2,h2) in ((.9,.3),(.3,.9)): bx(a0+.1,a0+.16,.1,.1+w2+.3*(w2<.5) if w2>.5 else .7,4.3-h2/2,4.3+h2/2,'neon_v')
            if rnd.random()<.45:
                a,b,d=a0+.25,a1-.25,1.35; c2=f'ens{rnd.randrange(6)}'; st=max(2,int((b-a)/.55))
                for i in range(st):
                    x0,x1=a+(b-a)*i/st,a+(b-a)*(i+1)/st; mm=c2 if i%2 else 'st_blanc'; M.quad(P(x0,d,2.75),P(x1,d,2.75),P(x1,.1,3.25),P(x0,.1,3.25),mm); M.quad(P(x0,.1,3.24),P(x1,.1,3.24),P(x1,d,2.74),P(x0,d,2.74),mm); q(x0,x1,2.53,2.75,d,mm)
        k+=n
    bx(0,w,0,.14,gh-.32,gh-.06,'pl_pierre')
    ww,wh=win; balc=rnd.random()<.45 and near<200
    for f in range(floors):
        z=gh+f*fh
        for b in range(nb):
            a=b*bw; c=a+bw/2; h0,h1=c-ww/2,c+ww/2; y0=z+(.95 if wh<2 else .3); y1=y0+wh; r=rnd.random(); g='vitre_lum' if r<.09 else ('vitre_store' if r<.3 else 'vitre')
            if near<230:
                hole(a,a+bw,z,z+fh,h0,h1,y0,y1,wall,.24); glass(h0,h1,y0,y1,-.22,g,frame,1 if ww<2 else 2,() if wh<2 else (y1-.5,))
                if lod:
                    bx(h0-.1,h1+.1,0,.1,y0-.12,y0,'pl_pierre')
                    if shut and rnd.random()<.85:
                        for s0 in (h0-ww*.5-.03,h1+.03): bx(s0,s0+ww*.5,.01,.06,y0+.02,y1-.02,shut)
                if balc and wh>=2 and b%2==0 and near<120:
                    bx(h0-.3,h1+.3,0,.75,y0-.2,y0-.06,'pl_pierre')
                    for i in range(int((ww+.6)/.16)+1): x=h0-.3+i*.16; q(x-.012,x+.012,y0-.06,y0+.95,.72,'cadre_n')
                    bx(h0-.32,h1+.32,.69,.75,y0+.93,y0+.98,'cadre_n')
            else: q(a,a+bw,z,z+fh,0,wall); q(h0,h1,y0,y1,.03,g)
        if lod and f and f%2==0: bx(0,w,0,.07,z-.1,z+.06,'pl_pierre')
    bx(-.05,w+.05,0,.42,H-.05,H+.28,'pl_pierre'); bx(-.02,w+.02,-.3,.1,H+.28,H+.95,wall)
    # pignons, arrière, toit
    for a,s in ((0,-1),(w,1)):
        e=[P(a,-depth,0),P(a,0,0),P(a,0,H),P(a,-depth,H)] if s<0 else [P(a,0,0),P(a,-depth,0),P(a,-depth,H),P(a,0,H)]
        n=4
        for i in range(n):
            z0,z1=H*i/n,H*(i+1)/n; l=[e[0][:2]+(z0,),e[1][:2]+(z0,),e[1][:2]+(z1,),e[0][:2]+(z1,)]; M.quad(*l,wall,[(0,z0/3),(depth/3,z0/3),(depth/3,z1/3),(0,z1/3)])
    M.quad(P(0,0,H+.02),P(w,0,H+.02),P(w,-depth,H+.02),P(0,-depth,H+.02),'toit'); M.quad(P(w,-depth,0),P(0,-depth,0),P(0,-depth,H),P(w,-depth,H),wall)
    for _ in range(rnd.randrange(1,4)):
        a=rnd.uniform(1.5,max(2,w-3)); d=-rnd.uniform(3,max(3.5,depth-3)); c=P(a,d,0); s=rnd.uniform(.6,1.4); h=rnd.uniform(.9,2.6); M.box(c[0]-s,c[0]+s,c[1]-s,c[1]+s,H,H+h,rnd.choice(['metal','pl_beton',wall]))
    return H
def style():
    w=rnd.choice(list(WALLS)); fr=rnd.choice(['cadre_b','cadre_b','cadre_n']); win=rnd.choice([(1.15,1.75),(1.35,2.45),(1.25,2.4),(2.1,1.7),(1.5,1.7)]); sh=rnd.choice([None,'volet_v','volet_b','cadre_b',None]) if win[0]<1.4 else None; return (w,fr,win,sh)
LV=dict(props=[],boxes=[],R=R,SW=SW,sun=list(SUN_DIR),sunColor=SUN_COL,sunE=SUN_E,ramp=None,lanes=[1.95,5.45,8.95])
def prop(t,x,y,rot=0,**k): LV['props'].append(dict(t=t,x=round(x,3),y=round(y,3),r=round(rot,3),**k))
def solid(x0,x1,y0,y1,z0,z1): LV['boxes'].append([round(v,3) for v in (x0,x1,y0,y1,z0,z1)])
def build():
    materials(); chunks={}
    def ck(x,y):
        k=('s' if y<-150 else 'n' if y>90 else 'o' if x<-60 else 'e' if x>60 else ('c' if y>-60 else 'm')); return chunks.setdefault(k,Mesh())
    def row(axis,side,a,b,corner_a=False,skip=()):
        """rangée d'immeubles le long d'une rue ; axis 'y' = boulevard, 'x' = avenue"""
        p=a
        while p<b-9:
            w=min(rnd.uniform(14,25),b-p); 
            if b-(p+w)<12: w=b-p
            mid=p+w/2
            if any(s0<mid<s1 for s0,s1 in skip): p+=w; continue
            d=rnd.uniform(13,17); fl=rnd.choice([3,4,4,5,5,6,7]) if abs(mid)>40 else rnd.choice([4,5,6])
            if axis=='y':
                x=side*B; near=max(0,abs(mid)-20)
                if side>0: building(ck(x,mid),x,p+w,0,-1,w,d,fl,style(),near); solid(x,x+d,p,p+w,0,30)
                else: building(ck(x,mid),x,p,0,1,w,d,fl,style(),near); solid(x-d,x,p,p+w,0,30)
            else:
                y=side*B; near=max(0,abs(mid)-20)
                if side>0: building(ck(mid,y),p,y,1,0,w,d,fl,style(),near); solid(p,p+w,y,y+d,0,30)
                else: building(ck(mid,y),p+w,y,-1,0,w,d,fl,style(),near); solid(p,p+w,y-d,y,0,30)
            p+=w
    ST=50.   # la station occupe l'angle nord-est jusqu'à 50 m
    row('y',-1,Y0,-B-.0); row('y',1,Y0,-B); row('y',-1,B,88); row('y',1,ST,88); row('y',-1,108,Y1); row('y',1,108,Y1)
    row('x',-1,X0,-B-17.2); row('x',-1,B+17.2,X1); row('x',1,X0,-B-17.2); row('x',1,ST,X1)
    # fermeture des perspectives
    E=Mesh(); chunks['f']=E
    for (ox,oy,ux,uy) in ((-34,Y1+4,1,0),(X0-4,-34,0,1),(X1+4,34,0,-1),(34,Y0-4,-1,0)):
        a=0
        while a<68: w=rnd.uniform(15,22); building(E,ox+ux*a,oy+uy*a,ux,uy,w,14,rnd.choice([5,6,7]),style(),180); a+=w
    solid(-40,40,Y1+4,Y1+18,0,30); solid(X0-18,X0-4,-40,40,0,30); solid(X1+4,X1+18,-40,40,0,30); solid(-40,40,Y0-18,Y0-4,0,30)
    # mur d'enceinte derrière la station
    c=ck(20,20); c.box(ST-.4,ST,B,ST,0,3.2,'br_rouge'); c.box(B,ST,ST-.4,ST,0,3.2,'br_rouge'); solid(ST-.4,ST+1,B,ST,0,4); solid(B,ST,ST-.4,ST+1,0,4)
    # viaduc
    v=chunks.setdefault('n',Mesh()); v.box(-90,90,90,106,6.4,7.7,'pl_beton',4,True); v.box(-90,90,89.6,90,6.3,8.7,'pl_beton',4,True); v.box(-90,90,106,106.4,6.3,8.7,'pl_beton',4,True)
    for x in (-13.2,0,13.2):
        for y in (93,103): v.box(x-.6,x+.6,y-.6,y+.6,0,6.4,'pl_beton'); solid(x-.6,x+.6,y-.6,y+.6,0,6.4)
        v.box(x-.75,x+.75,91.2,104.8,5.7,6.4,'pl_beton',3,True)
    solid(-90,90,89.6,106.4,6.3,8.7)
    for x in range(-84,90,12): v.box(x-.05,x+.05,89.7,89.8,8.7,9.6,'metal')
    # station-service
    s=chunks.setdefault('g',Mesh()); cx,cy=31,31
    s.box(cx-9,cx+9,cy-6,cy+6,4.9,5.7,'st_blanc',3,True); s.box(cx-9.05,cx+9.05,cy-6.05,cy+6.05,5.1,5.45,'st_rouge')
    for x in (cx-5.5,cx+5.5):
        for y in (cy-2.6,cy+2.6): s.box(x-.2,x+.2,y-.2,y+.2,.0,4.9,'st_blanc'); solid(x-.2,x+.2,y-.2,y+.2,0,5)
        s.box(x-.7,x+.7,cy-4,cy+4,.0,.2,'pl_bordure')
        for y in (cy-1.3,cy+1.3): prop('pump',x,y,math.pi/2,z=.2)
    solid(cx-9,cx+9,cy-6,cy+6,4.9,5.7)
    for x in (-6,-2,2,6):
        for y in (-3.4,0,3.4): s.box(cx+x-.6,cx+x+.6,cy+y-.35,cy+y+.35,4.86,4.9,'st_lum',3,True)
    s.box(39.5,48,18.5,29,0,3.6,'st_blanc'); s.box(39.4,48.1,18.4,29.1,3.2,3.75,'st_rouge'); solid(39.5,48,18.5,29,0,3.7)
    s.quad((39.46,28.4,.3),(39.46,19.1,.3),(39.46,19.1,2.9),(39.46,28.4,2.9),'vitrine')
    for y in np.linspace(19.1,28.4,6): s.box(39.4,39.47,y-.04,y+.04,.2,3.0,'cadre_n')
    s.box(18.2,18.6,18.2,18.6,0,7.2,'metal'); s.box(17.2,19.6,18.1,18.7,4.4,7.4,'st_rouge'); solid(18.1,18.7,18.1,18.7,0,7)
    TXT.append(('ORAGE',.8,(18.4,18.08,6.8),0,'lettre',2.1)); TXT.append(('SP95 1,89',.42,(18.4,18.08,5.9),0,'lettre',2.1)); TXT.append(('GAZOLE 1,74',.42,(18.4,18.08,5.2),0,'lettre',2.1)); TXT.append(('ORAGE CARBURANTS',.36,(cx,cy-6.07,5.27),0,'lettre',9)); TXT.append(('BOUTIQUE',.42,(39.36,23.7,3.47),-math.pi/2,'lettre',5))
    # sols -----------------------------------------------------------------
    G=Mesh(); lm=[]
    def LMUV(x,y):
        """coordonnées dans la carte de lumière 4096x1024 (px)"""
        return None
    def ground(x0,x1,y0,y1,z,m,sc=4.,step=20.):
        nx=max(1,math.ceil((x1-x0)/step)); ny=max(1,math.ceil((y1-y0)/step)); xs=np.linspace(x0,x1,nx+1); ys=np.linspace(y0,y1,ny+1)
        for a,b in zip(xs,xs[1:]):
            for c,d in zip(ys,ys[1:]): G.quad((a,c,z),(b,c,z),(b,d,z),(a,d,z),m,[(a/sc,c/sc),(b/sc,c/sc),(b/sc,d/sc),(a/sc,d/sc)])
    ground(-R,R,Y0-4,-R,0,'as_route'); ground(-R,R,-R,R,0,'as_route',4,11); ground(-R,R,R,Y1+4,0,'as_route'); ground(X0-4,-R,-R,R,0,'as_route'); ground(R,X1+4,-R,R,0,'as_route')
    k=.18
    def walk(x0,x1,y0,y1,edges):
        """trottoir : dalle pavée, bordure granit sur les côtés indiqués"""
        a,b,c,d=x0+k*('w' in edges),x1-k*('e' in edges),y0+k*('s' in edges),y1-k*('n' in edges)
        ground(a,b,c,d,KERB,'pv_trottoir',2.4); e=[]
        if 'w' in edges: ground(x0,a,y0,y1,KERB,'pl_bordure',1.5); G.quad((x0,y1,0),(x0,y0,0),(x0,y0,KERB),(x0,y1,KERB),'pl_bordure')
        if 'e' in edges: ground(b,x1,y0,y1,KERB,'pl_bordure',1.5); G.quad((x1,y0,0),(x1,y1,0),(x1,y1,KERB),(x1,y0,KERB),'pl_bordure')
        if 's' in edges: ground(a,b,y0,c,KERB,'pl_bordure',1.5); G.quad((x0,y0,0),(x1,y0,0),(x1,y0,KERB),(x0,y0,KERB),'pl_bordure')
        if 'n' in edges: ground(a,b,d,y1,KERB,'pl_bordure',1.5); G.quad((x1,y1,0),(x0,y1,0),(x0,y1,KERB),(x1,y1,KERB),'pl_bordure')
        solid(x0,x1,y0,y1,-.5,KERB)
    walk(-B-.4,-R,Y0-4,-R,'en'); walk(R,B+.4,Y0-4,-R,'wn'); walk(-B-.4,-R,R,Y1+4,'es'); walk(R,B+.4,R,Y1+4,'ws')
    walk(X0-4,-B-.4,-B-.4,-R,'n'); walk(X0-4,-B-.4,R,B+.4,'s'); walk(B+.4,X1+4,-B-.4,-R,'n'); walk(B+.4,X1+4,R,B+.4,'s')
    ground(B+.4,ST,B+.4,ST,.1,'as_station',4,9); solid(B+.4,ST,B+.4,ST,-.5,.1)
    # marquages -------------------------------------------------------------
    K=Mesh(); z=.012
    def mk(x0,x1,y0,y1,m='marque'): K.quad((x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z),m,[(x0/4,y0/4),(x1/4,y0/4),(x1/4,y1/4),(x0/4,y1/4)])
    zs=R+4.2                                                                 # retrait des passages piétons
    for a,b in ((Y0,-zs-2.2),(zs+2.2,Y1)):
        for x in (-.14,.14): 
            for q in np.arange(a,b,20): mk(x-.07,x+.07,q,min(q+20,b))
        for lx in (3.7,7.2):
            for s in (1,-1):
                for q in np.arange(a,b-3,9): mk(s*lx-.07,s*lx+.07,q,q+3)
    for a,b in ((X0,-zs-2.2),(zs+2.2,X1)):
        for y in (-.14,.14):
            for q in np.arange(a,b,20): mk(q,min(q+20,b),y-.07,y+.07)
        for ly in (3.7,7.2):
            for s in (1,-1):
                for q in np.arange(a,b-3,9): mk(q,q+3,s*ly-.07,s*ly+.07)
    for i in range(14):
        x=-R+.9+i*(2*R-1.3)/14
        for s in (1,-1): c=s*(R+2.0); mk(x,x+.62,c-1.5,c+1.5); mk(c-1.5,c+1.5,x,x+.62)
    mk(.4,R-.3,-zs-.75,-zs-.25); mk(-R+.3,-.4,zs+.25,zs+.75); mk(zs+.25,zs+.75,.4,R-.3); mk(-zs-.75,-zs-.25,-R+.3,-.4)
    for y in (-34,-120,-200,-280): 
        for x in LV['lanes']:
            K.quad((x-.08,y,z),(x+.08,y,z),(x+.08,y+3,z),(x-.08,y+3,z),'marque'); K.quad((x-.42,y+3,z),(x+.42,y+3,z),(x+.02,y+4.6,z),(x-.02,y+4.6,z),'marque')
    T=Mesh()
    for _ in range(130):
        if rnd.random()<.6: x=rnd.choice(LV['lanes'])*rnd.choice((1,-1))+rnd.uniform(-.5,.5); y=rnd.uniform(-300,220)
        else: x=rnd.uniform(-240,240); y=rnd.choice(LV['lanes'])*rnd.choice((1,-1))+rnd.uniform(-.5,.5)
        a=rnd.uniform(.35,1.5); b=a*rnd.uniform(1,3.2); 
        if abs(x)>R: a,b=b,a
        T.quad((x-a,y-b,.008),(x+a,y-b,.008),(x+a,y+b,.008),(x-a,y+b,.008),'tache')
    # objets posés ------------------------------------------------------------
    for y in range(-320,250,28):
        if abs(y)<18 or 84<y<112: continue
        for s in (1,-1): prop('lamp',s*(R+.9),y+(14 if s<0 else 0),0 if s<0 else math.pi)
    for x in range(-260,261,28):
        if abs(x)<18: continue
        for s in (1,-1): prop('lamp',x+(10 if s<0 else 0),s*(R+.9),math.pi/2 if s<0 else -math.pi/2)
    for y in range(-306,240,14):
        if abs(y)<24 or 80<y<116: continue
        for s in (1,-1):
            if s>0 and 12<y<54: continue
            if rnd.random()<.62: prop('tree',s*(R+2.0),y+7,rnd.uniform(0,6.28),s=round(rnd.uniform(.82,1.2),2))
    for x in range(-250,250,14):
        if abs(x)<30: continue
        for s in (1,-1):
            if s>0 and 12<x<54: continue
            if rnd.random()<.5: prop('tree',x+3,s*(R+2.0),rnd.uniform(0,6.28),s=round(rnd.uniform(.82,1.15),2))
    for sx,sy,r in ((1,-1,0),(-1,1,math.pi),(1,1,math.pi/2),(-1,-1,-math.pi/2)): prop('signal',sx*(R+.7),sy*(R+4.6) if r in (0,math.pi) else sy*(R+.7) ,r) if r in (0,math.pi) else prop('signal',sx*(R+4.6),sy*(R+.7),r)
    for y in (-290,-236,-178,-141,-96,-58,40,66,130,180):
        for s in (1,-1):
            u=rnd.random(); x=s*(R+3.3); rr=0 if s<0 else math.pi
            if s>0 and 12<y<54: continue
            prop('bench' if u<.5 else 'bin',x,y+rnd.uniform(-3,3),rr)
    for x in (-120,-90,-60,60,95,130):
        for s in (1,-1): prop(rnd.choice(['bench','bin']),x+rnd.uniform(-3,3),s*(R+3.3),math.pi/2 if s<0 else -math.pi/2)
    for q in np.arange(-R-3.6,-R-.5,1.5): prop('bollard',q,-R-.45); prop('bollard',q,R+.45); prop('bollard',-q,-R-.45)
    # chantier + tremplin
    LV['ramp']=dict(x=5.45,y0=-74.,y1=-61.5,w=4.6,h=1.75)
    for i in range(6): prop('cone',3.0-.12*i,-98+i*4.4); prop('cone',7.95+.12*i,-98+i*4.4)
    prop('barrier',1.9,-60,.1); prop('barrier',9.3,-60,-.1); prop('shelter',R+2.6,-128,math.pi); prop('shelter',-R-2.6,-44,0)
    for n,o in ((n,m) for n,m in chunks.items()): o.make('ville_'+n,MATS)
    g=G.make('sol',MATS); K.make('marques',MATS); T.make('taches',MATS)
    for s,size,c,rz,m,mw in TXT: text(s,size,c,rz,m,maxw=mw)
    tx=[o for o in bpy.data.objects if o.name.startswith('txt')]; bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in tx]; bpy.context.view_layer.objects.active=tx[0]; bpy.ops.object.join(); bpy.context.object.name='enseignes'
    # uv de lumière : bandes boulevard / avenue / station dans 4096x1024
    for nm in ('sol','marques','taches'):
        me=bpy.data.objects[nm].data; u=me.uv_layers.new(name='LM'); co=np.zeros(len(me.vertices)*3,'f4'); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); li=np.zeros(len(me.loops),'i4'); me.loops.foreach_get('vertex_index',li); uv=np.zeros((len(li),2),'f4')
        for p in me.polygons:
            c=p.center; a=slice(p.loop_start,p.loop_start+p.loop_total); q=co[li[a]]
            if nm=='sol' and c.z==0.1 or (c.x>B+.4 and c.y>B+.4): uv[a,0]=(q[:,0]-B+6)*7/4096; uv[a,1]=(620+(q[:,1]-B+4)*7)/1024
            elif abs(c.x)<=B+.4: uv[a,0]=((q[:,1]-Y0+6)*6.9+4)/4096; uv[a,1]=(8+(q[:,0]+20)*7)/1024
            else: uv[a,0]=((q[:,0]-X0+6)*6.9+4)/4096; uv[a,1]=(310+(q[:,1]+20)*7)/1024
        u.data.foreach_set('uv',uv.ravel())
    json.dump(LV,open(A+'/level.json','w'),separators=(',',':')); os.makedirs(BL,exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=BL+'/city.blend')
    print('OK faces',{o.name:len(o.data.polygons) for o in bpy.data.objects if o.type=='MESH'},'props',len(LV['props']),'boxes',len(LV['boxes']))
if MODE=='build':
    bpy.ops.wm.read_factory_settings(use_empty=True); build()
else:
    bpy.ops.wm.open_mainfile(filepath=BL+'/city.blend')
sc=bpy.context.scene
if MODE=='preview':
    setup_light(); c=bpy.data.cameras.new('c'); c.lens=26; o=bpy.data.objects.new('c',c); sc.collection.objects.link(o); sc.camera=o
    p=[float(v) for v in sys.argv[3].split(',')]; t=[float(v) for v in sys.argv[4].split(',')]; o.location=p; o.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    sc.cycles.samples=16; sc.render.resolution_x=960; sc.render.resolution_y=540; sc.view_settings.view_transform='AgX'; sc.render.filepath=os.path.abspath(sys.argv[2]); bpy.ops.render.render(write_still=True)
def bake_setup(spp):
    sun=setup_light(); sc.cycles.samples=spp; sc.cycles.use_denoising=False; sc.cycles.diffuse_bounces=4; sc.cycles.max_bounces=4; sc.cycles.caustics_reflective=False; sc.render.bake.use_pass_color=False; sc.render.bake.margin=3
    return sun
def bake(direct,indirect,target):
    b=sc.render.bake; b.use_pass_direct=direct; b.use_pass_indirect=indirect; b.target=target
    f={'DIFFUSE'}; bpy.ops.object.bake(type='DIFFUSE',pass_filter=set((['DIRECT'] if direct else [])+(['INDIRECT'] if indirect else [])),target=target,use_clear=True)
if MODE=='bake-ground':
    # irradiance ciel + rebonds, sans le soleil direct (géré en temps réel) : total - soleil seul
    from PIL import Image
    from scipy.ndimage import gaussian_filter
    sun=bake_setup(int(os.environ.get('SPP',96))); o=bpy.data.objects['sol']; W,H=4096,1024
    for n in ('marques','taches'): bpy.data.objects[n].hide_render=True
    im=bpy.data.images.new('lm',W,H,float_buffer=True,alpha=False); im.colorspace_settings.name='Non-Color'
    for m in o.data.materials: n=m.node_tree.nodes.new('ShaderNodeTexImage'); n.image=im; m.node_tree.nodes.active=n; n.select=True
    o.data.uv_layers.active=o.data.uv_layers['LM']; o.data.uv_layers['LM'].active_render=True
    bpy.context.view_layer.objects.active=o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True)
    def get(): a=np.zeros(W*H*4,'f4'); im.pixels.foreach_get(a); return a.reshape(H,W,4)[...,:3].copy()
    bake(True,True,'IMAGE_TEXTURES'); tot=get(); sc.world.node_tree.nodes['Background'].inputs[1].default_value=0
    for m in bpy.data.materials:
        if m.use_nodes: m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=0
    sc.cycles.samples=24; bake(True,False,'IMAGE_TEXTURES'); s=get(); a=np.clip(tot-s,0,None); ok=(tot.sum(2)>0).astype('f4')
    a=np.minimum(a,np.percentile(a[ok>0],99.7)); k=np.dstack([gaussian_filter(a[...,i]*ok,1.6) for i in range(3)])/np.maximum(gaussian_filter(ok,1.6),1e-3)[...,None]
    mx=float(k.max()); print('OK sol max',mx,'moy',k[ok>0].mean(0)); np.save('../out/lm.npy',k)
    Image.fromarray((np.clip(k/mx,0,1)**(1/2.2)*255+.5).astype('u1')[::-1]).save(A+'/tex/lm.jpg',quality=93)
    json.dump({'lmMax':mx},open('../out/lm.json','w'))
if MODE=='bake-walls':
    names=sys.argv[2].split(','); sun=bake_setup(int(os.environ.get('SPP',64)))
    for nm in names:
        o=bpy.data.objects[nm]; bpy.context.view_layer.objects.active=o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); me=o.data
        ca=me.color_attributes.new('L','FLOAT_COLOR','CORNER'); me.color_attributes.active_color=ca; n=len(me.loops)
        def get(): a=np.zeros(n*4,'f4'); ca.data.foreach_get('color',a); return a.reshape(-1,4)[:,:3].copy()
        bgs=sc.world.node_tree.nodes['Background'].inputs[1]; em={m:m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value for m in bpy.data.materials if m.use_nodes}
        bake(True,True,'VERTEX_COLORS'); t=get(); v=bgs.default_value; bgs.default_value=0; [setattr(m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'],'default_value',0) for m in em]
        bake(True,False,'VERTEX_COLORS'); s=get(); bgs.default_value=v; [setattr(m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'],'default_value',e) for m,e in em.items()]
        a=np.clip(t-s,0,3)
        # moyenne des coins confondus de même orientation : réduit le bruit
        co=np.zeros(len(me.vertices)*3,'f4'); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); li=np.zeros(n,'i4'); me.loops.foreach_get('vertex_index',li); nr=np.zeros(len(me.polygons)*3,'f4'); me.polygons.foreach_get('normal',nr); nr=nr.reshape(-1,3); lt=np.zeros(len(me.polygons),'i4'); me.polygons.foreach_get('loop_total',lt); pn=np.repeat(nr,lt,0)
        key=np.round(np.hstack([co[li]*20,pn*4])).astype('i4'); _,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.ravel(); cnt=np.bincount(inv); a=np.stack([np.bincount(inv,a[:,i])/cnt for i in range(3)],1)[inv]
        np.save(f'../out/w_{nm}.npy',a.astype('f4')); print('OK',nm,n,'moy',a.mean(0).round(3),'max',a.max().round(2),flush=True)
def pano(out,w,spp,loc,hide):
    c=bpy.data.cameras.new('c'); c.type='PANO'; c.panorama_type='EQUIRECTANGULAR'; o=bpy.data.objects.new('c',c); sc.collection.objects.link(o); sc.camera=o; o.location=loc; o.rotation_euler=(math.pi/2,0,-math.pi/2)
    if hide:
        for q in bpy.data.objects:
            if q.type=='MESH': q.hide_render=True
    sc.cycles.samples=spp; sc.cycles.use_denoising=not hide; sc.render.resolution_x=w; sc.render.resolution_y=w//2; sc.render.image_settings.file_format='HDR'; sc.render.filepath=out; bpy.ops.render.render(write_still=True); print('OK pano',os.path.getsize(out)//1024,'Ko')
if MODE=='env': setup_light(); pano(A+'/tex/env.hdr',1024,48,(0,0,2.2),False)
if MODE=='sky': setup_light(); pano(A+'/tex/sky.hdr',2048,4,(0,0,2),True)
