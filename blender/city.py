"""Carambolage - niveau 1 : le carrefour. Géométrie + éclairage global cuit par Cycles.
x = est, y = nord, z = haut (Blender). usage : city.py build | bake-ground | bake-walls | env | sky | preview"""
import bpy, sys, os, math, json, random
import numpy as np
from mathutils import Vector, Matrix
A=os.path.abspath('../web/assets'); BL=os.path.abspath('../out/blend'); MODE=sys.argv[1]
SUN_EL,SUN_AZ=math.radians(37),math.radians(216)     # azimut boussole : sud-ouest, prend l'avenue en enfilade
SUN_DIR=Vector((math.sin(SUN_AZ)*math.cos(SUN_EL),math.cos(SUN_AZ)*math.cos(SUN_EL),math.sin(SUN_EL)))
SUN_COL,SUN_E=(1.0,.83,.64),11.5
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
WALLS={'pl_creme':(.74,.63,.47),'pl_ocre':(.66,.42,.22),'pl_rose':(.66,.41,.33),'pl_blanc':(.78,.75,.69),'pl_gris':(.42,.42,.42),'pl_bleu':(.36,.45,.52),'br_rouge':(.37,.19,.14),'br_brun':(.27,.2,.16),'pt_creme':(.66,.59,.47),'pt_dore':(.63,.52,.37),'pt_gris':(.52,.49,.44),'pl_mitoyen':(.5,.47,.42)}
BOIS=['bois_v','bois_r','bois_b','bois_n','bois_c','bois_m']
def materials():
    for k,c in WALLS.items(): mat(k,c,.85)
    mat('pl_pierre',(.6,.56,.49),.8); mat('pl_beton',(.45,.44,.42),.85); mat('toit',(.13,.13,.135),.9)
    mat('vitrine',(.02,.024,.027),.04)
    for k in range(16):                                                # un vitrage par intérieur (voir interiors.py), allumé ou non
        mat(f'verre{k}L',(.03,.03,.03),.05,0,(1,.76,.5),.55 if k<8 else .35); mat(f'verre{k}N',(.02,.024,.027),.05)
    for n,c in dict(bois_v=(.03,.11,.075),bois_r=(.24,.025,.022),bois_b=(.025,.06,.14),bois_n=(.022,.022,.024),bois_c=(.42,.37,.27),bois_m=(.16,.07,.03)).items(): mat(n,c,.38)
    mat('zinc',(.34,.37,.41),.42,.35); mat('zincf',(.22,.24,.27),.45,.4); mat('ardoise',(.075,.082,.095),.5); mat('tl_tuile',(.4,.165,.085),.8); mat('fer',(.018,.02,.022),.5,.3); mat('laiton',(.6,.42,.16),.3,.9); mat('ombre',(.02,.022,.022),.8); mat('garde',(.16,.2,.21),.12)
    mat('volet_g',(.42,.43,.42),.55); mat('volet_w',(.7,.69,.65),.5)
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
LV=dict(props=[],boxes=[],R=R,SW=SW,sun=list(SUN_DIR),sunColor=SUN_COL,sunE=SUN_E,ramp=None,lanes=[1.95,5.45,8.95])
def prop(t,x,y,rot=0,**k): LV['props'].append(dict(t=t,x=round(x,3),y=round(y,3),r=round(rot,3),**k))
def solid(x0,x1,y0,y1,z0,z1): LV['boxes'].append([round(v,3) for v in (x0,x1,y0,y1,z0,z1)])
KIND={'BOULANGERIE':0,'CAFÉ DE LA GARE':1,'PHARMACIE':2,'TABAC PRESSE':3,'LIBRAIRIE':3,'BRASSERIE LE PHARE':1,'OPTIQUE':2,'PRIMEUR':5,'HÔTEL DU PORT':7,'COIFFURE':6,'PRÊT-À-PORTER':4,'BISTROT DU COIN':1,'FLEURISTE':5,'CHAUSSURES':4,'PIZZERIA ROMA':7,'ÉPICERIE FINE':5,'SALON DE THÉ':7,'BOUTIQUE':4,'BOUQUINISTE':3,'BARBIER':6,'PARFUMERIE':2,'TRAITEUR':0}
SHOPS=list(KIND); rnd.shuffle(SHOPS); shop_i=[0]; TXT=[]
def facade(M,ox,oy,ux,uy,w,floors,S,near,shops=True):
    """façade : origine au pied gauche vu de la rue, u = direction le long de la façade, la normale regarde la rue"""
    nx,ny=uy,-ux; wall,frame,win,shut,typ=S['wall'],S['frame'],S['win'],S['shut'],S['typ']; fh=S['fh']; gh=4.3; H=gh+fh*floors; nb=max(2,round(w/S['bay'])); bw=w/nb; hau=typ=='hau'; lod=near<150; fin=near<75
    P=lambda a,d,z:(ox+ux*a+nx*d,oy+uy*a+ny*d,z); trim=S['trim']; ang=math.atan2(uy,ux)
    def q(a0,a1,z0,z1,d,m,s=None): s=s or (1.92 if m[:3]=='br_' else 3.); M.quad(P(a0,d,z0),P(a1,d,z0),P(a1,d,z1),P(a0,d,z1),m,[(a0/s,z0/s),(a1/s,z0/s),(a1/s,z1/s),(a0/s,z1/s)])
    def bx(a0,a1,d0,d1,z0,z1,m,under=True):
        q(a0,a1,z0,z1,d1,m)
        for a,(e0,e1) in ((a0,(d0,d1)),(a1,(d1,d0))): M.quad(P(a,e0,z0),P(a,e1,z0),P(a,e1,z1),P(a,e0,z1),m,[(e0/3,z0/3),(e1/3,z0/3),(e1/3,z1/3),(e0/3,z1/3)])
        M.quad(P(a0,d1,z1),P(a1,d1,z1),P(a1,d0,z1),P(a0,d0,z1),m)
        if under: M.quad(P(a0,d0,z0),P(a1,d0,z0),P(a1,d1,z0),P(a0,d1,z0),m)
    def hole(a0,a1,z0,z1,h0,h1,y0,y1,m,dp):
        for r in ((a0,a1,z0,y0),(a0,a1,y1,z1),(a0,h0,y0,y1),(h1,a1,y0,y1)):
            if r[1]-r[0]>.01 and r[3]-r[2]>.01: q(*r,0,m)
        M.quad(P(h0,0,y0),P(h0,-dp,y0),P(h0,-dp,y1),P(h0,0,y1),m); M.quad(P(h1,-dp,y0),P(h1,0,y0),P(h1,0,y1),P(h1,-dp,y1),m); M.quad(P(h0,-dp,y1),P(h1,-dp,y1),P(h1,0,y1),P(h0,0,y1),m); M.quad(P(h0,0,y0),P(h1,0,y0),P(h1,-dp,y0),P(h0,-dp,y0),m)
    def glass(a0,a1,z0,z1,d,m,fr,mull,trans,t=.06):
        j=[rnd.uniform(-.008,.008) for _ in range(3)]; j.append(j[0]+j[2]-j[1]); L=a1-a0; Z=z1-z0; M.quad(P(a0,d+j[0],z0),P(a1,d+j[1],z0),P(a1,d+j[2],z1),P(a0,d+j[3],z1),m,[(0,0),(L,0),(L,Z),(0,Z)])
        e=d+.05
        for r in ((a0,a1,z0,z0+t*1.3),(a0,a1,z1-t,z1),(a0,a0+t,z0,z1),(a1-t,a1,z0,z1)): q(*r,e,fr)
        for k in range(1,mull+1): x=a0+L*k/(mull+1); q(x-t*.55,x+t*.55,z0,z1,e+.01,fr)
        for z in trans: q(a0,a1,z-t*.4,z+t*.4,e,fr)
    def rail(a0,a1,d,z,h=.95,step=.13):
        """garde-corps en fer forgé"""
        bx(a0,a1,d-.03,d+.02,z+h-.05,z+h,'fer',False); bx(a0,a1,d-.015,d+.01,z+.06,z+.1,'fer',False); q(a0,a1,z+h*.72,z+h*.75,d,'fer')
        for i in range(int((a1-a0)/step)+1):
            x=a0+i*step; q(x-.009,x+.009,z,z+h,d,'fer')
            if fin and i%2==0 and x+step<a1: q(x+step*.25,x+step*.75,z+h*.38,z+h*.5,d,'fer')
    # --- rez-de-chaussée
    k=0; first=True; gm=trim if hau or typ=='bri' else wall
    while k<nb:
        n=min(nb-k,rnd.choice((2,2,3))); n=nb-k if nb-k-n==1 else n; a0,a1=k*bw,(k+n)*bw; col=rnd.choice(BOIS); door=(first and w>11) or not shops; first=False
        if door:                                                       # porte d'immeuble et fenêtres de part et d'autre
            for b in range(n):
                c=a0+(b+.5)*bw
                if b==(n-1)//2 and (shops or k==0):
                    hole(c-bw/2,c+bw/2,0,gh,c-.85,c+.85,.0,3.05,gm,.34); bx(c-1.05,c-.85,0,.07,0,3.05,'pl_pierre',False); bx(c+.85,c+1.05,0,.07,0,3.05,'pl_pierre',False); bx(c-1.12,c+1.12,0,.16,3.05,3.35,'pl_pierre')
                    q(c-.85,c+.85,.0,2.35,-.3,col); glass(c-.85,c+.85,2.35,3.05,-.3,f'verre{8+rnd.randrange(8)}L','cadre_n',1,())
                    for s0 in (c-.8,c+.05):
                        for z0,z1 in ((.15,.75),(.85,1.25),(1.35,2.25)): bx(s0+.1,s0+.65,-.3,-.265,z0,z1,col,False)
                    q(c-.02,c+.02,0,2.35,-.285,'cadre_n'); bx(c+.1,c+.14,-.3,-.22,1.0,1.25,'laiton'); bx(c-1.02,c-.9,.07,.1,1.35,1.6,'laiton',False); bx(c-1,c+1,0,.3,0,.14,'pl_pierre',False)
                else:
                    ww=min(1.5,bw*.5); hole(c-bw/2,c+bw/2,0,gh,c-ww/2,c+ww/2,1.0,3.05,gm,.3); glass(c-ww/2,c+ww/2,1.0,3.05,-.27,f'verre{8+rnd.randrange(8)}N',frame,1,(2.5,)); bx(c-ww/2-.12,c+ww/2+.12,0,.12,.88,1.0,'pl_pierre')
                    if lod: [q(x-.012,x+.012,1.0,3.05,-.03,'fer') for x in np.arange(c-ww/2+.12,c+ww/2,.14)]
        else:
            s=SHOPS[shop_i[0]%len(SHOPS)]; shop_i[0]+=1; kd=KIND[s]; clos=rnd.random()<.07; h0,h1=a0+.42,a1-.42
            hole(a0,a1,0,gh,a0+.12,a1-.12,.0,3.75,gm,.42)
            for x0,x1 in ((a0+.12,h0),(h1,a1-.12)):                    # pilastres de devanture
                bx(x0,x1,-.42,.06,0,3.1,col,False); bx(x0+.06,x1-.06,.06,.08,.6,2.9,col,False); bx(x0-.03,x1+.03,-.42,.1,0,.42,col,False); bx(x0-.02,x1+.02,-.42,.13,2.98,3.1,col)
            bx(a0+.12,a1-.12,-.42,.1,3.1,3.66,col); bx(a0+.06,a1-.06,-.1,.24,3.66,3.76,col); dw=1.0; dx=rnd.choice((h0,(h0+h1)/2-dw/2,h1-dw)) if h1-h0>4 else h0
            if clos:
                q(h0,h1,0,3.1,-.24,'metal')
                for z in np.arange(.1,3.1,.11): q(h0,h1,z,z+.018,-.225,'cadre_n')
            else:
                for x0,x1 in ((h0,dx),(dx+dw,h1)):
                    if x1-x0<.4: continue
                    bx(x0,x1,-.4,-.12,0,.5,col,False); np_=max(1,round((x1-x0)/1.5))
                    for p_ in range(np_): e0,e1=x0+(x1-x0)*p_/np_+.04,x0+(x1-x0)*(p_+1)/np_-.04; bx(e0+.06,e1-.06,-.12,-.1,.1,.42,col,False)
                    q(x0,x1,.5,.52,-.12,'cadre_n')
                M.quad(P(h0,-.27,.02),P(h1,-.27,.02),P(h1,-.27,3.1),P(h0,-.27,3.1),f'verre{kd}L',[(0,0),(h1-h0,0),(h1-h0,3.08),(0,3.08)]); nv=max(2,round((h1-h0)/1.5))
                for i in range(nv+1): x=h0+(h1-h0)*i/nv; q(max(h0,x-.035),min(h1,x+.035),.5,3.1,-.21,col)
                q(h0,h1,2.5,2.57,-.21,col); q(h0,h1,3.03,3.1,-.21,col)
                for x in (dx,dx+dw): q(x-.05,x+.05,0,3.1,-.2,col)
                q(dx,dx+dw,0,.28,-.2,col); bx(dx+.12,dx+.15,-.2,-.13,.9,1.5,'laiton'); bx(dx-.05,dx+dw+.05,-.2,.12,-.02,.03+.0,'pl_pierre',False)
            if lod:
                c=P((a0+a1)/2,.125,3.38); TXT.append((s,.4,c,ang,'lettre',(a1-a0)*.72))
                if s=='PHARMACIE':
                    for (w2,h2) in ((.8,.27),(.27,.8)): bx(a0+.1,a0+.16,.52-w2/2,.52+w2/2,4.3-h2/2,4.3+h2/2,'neon_v')
                elif rnd.random()<.4: bx(a1-.3,a1-.24,.1,.8,3.9,4.5,col); bx(a1-.32,a1-.22,.1,.14,3.85,4.55,'fer')
            if rnd.random()<.55 and not clos:                          # store banne
                a,b,d=a0+.25,a1-.25,1.5; c2=f'ens{rnd.randrange(6)}'; ray=rnd.random()<.5; st=max(2,int((b-a)/.3)) if ray else 1
                for i in range(st):
                    x0,x1=a+(b-a)*i/st,a+(b-a)*(i+1)/st; mm=c2 if not ray or i%2 else 'st_blanc'; M.quad(P(x0,d,2.62),P(x1,d,2.62),P(x1,.1,3.2),P(x0,.1,3.2),mm); M.quad(P(x0,.1,3.19),P(x1,.1,3.19),P(x1,d,2.61),P(x0,d,2.61),mm); q(x0,x1,2.42,2.62,d,mm); M.quad(P(x1,d-.01,2.42),P(x0,d-.01,2.42),P(x0,d-.01,2.62),P(x1,d-.01,2.62),mm)
            if near<130 and not clos:
                if kd in (1,7):
                    for x in np.arange(a0+1,a1-.6,2.0): p=P(x,1.25,0); prop('terrace',p[0],p[1],ang+rnd.uniform(-.2,.2))
                elif rnd.random()<.5:
                    for x in (h0-.05,h1+.05): p=P(x,.5,0); prop('planter',p[0],p[1],ang)
        k+=n
    bx(0,w,0,.16,gh-.36,gh-.22,'pl_pierre'); bx(0,w,0,.24,gh-.22,gh-.08,'pl_pierre'); ww,wh=win
    if hau:                                                            # chaînes d'angle
        for e0,e1 in ((0,.42),(w-.42,w)): 
            for i in range(int((H-gh)/.75)): bx(e0,e1,0,.05,gh+i*.75+.03,gh+i*.75+.7,trim,False)
    for f in range(floors):
        z=gh+f*fh; filant=hau and f in (1,floors-1) and near<200; z_b=z+.18
        for b in range(nb):
            a=b*bw; c=a+bw/2; h0,h1=c-ww/2,c+ww/2; y0=z+(.95 if wh<2 else .3); y1=min(y0+wh,z+fh-.25); r=rnd.random(); g=f'verre{8+rnd.randrange(8)}'+('L' if r<.16 else 'N')
            if near>=230: q(a,a+bw,z,z+fh,0,wall); L=h1-h0; M.quad(P(h0,.03,y0),P(h1,.03,y0),P(h1,.03,y1),P(h0,.03,y1),g,[(0,0),(L,0),(L,y1-y0),(0,y1-y0)]); continue
            hole(a,a+bw,z,z+fh,h0,h1,y0,y1,wall,.26); glass(h0,h1,y0,y1,-.22,g,frame,1 if ww<2 else 2,(y1-.55,) if wh>=2 else ())
            if not lod: continue
            bx(h0-.14,h1+.14,0,.14,y0-.12,y0,'pl_pierre')
            if typ!='mod':                                             # encadrement mouluré, clé
                e=.13; bx(h0-e,h0,0,.05,y0,y1+e,trim,False); bx(h1,h1+e,0,.05,y0,y1+e,trim,False); bx(h0,h1,0,.05,y1,y1+e,trim)
                if hau: bx(c-.1,c+.1,0,.11,y1-.02,y1+.26,trim); 
                if hau and f%2==1: bx(h0-.24,h1+.24,0,.2,y1+.3,y1+.4,trim)
            if shut and rnd.random()<.88:
                sw=ww*.5; fold=rnd.random()<.2
                for s0,s1 in (((h0,h0+sw*.98),(h1-sw*.98,h1)) if fold else ((h0-sw-.03,h0-.03),(h1+.03,h1+sw+.03))):
                    bx(s0,s1,.05,.095,y0+.02,y1-.02,shut,False)
                    if fin:
                        for zz in np.arange(y0+.14,y1-.14,.17): q(s0+.06,s1-.06,zz,zz+.05,.0965,'ombre')
            if wh>=2 and not filant:
                if hau and f==0 or rnd.random()<.12: bx(h0-.35,h1+.35,0,.7,y0-.22,y0-.06,'pl_pierre'); rail(h0-.32,h1+.32,.66,y0-.06); [bx(x,x+.02,0,.66,y0+.84,y0+.89,'fer') for x in (h0-.32,h1+.3)]
                else: rail(h0,h1,.03,y0,.85)
            if typ=='mod' and b%2==0: bx(h0-.5,h1+.5,0,1.1,y0-.35,y0-.15,'pl_beton'); bx(h0-.5,h1+.5,1.04,1.08,y0-.15,y0+.85,'garde')
            elif rnd.random()<.05 and not hau: bx(c-.4,c+.4,0,.34,y0-.85,y0-.25,'st_blanc'); q(c-.33,c+.13,y0-.8,y0-.3,.345,'cadre_n')
        if filant:
            bx(.05,w-.05,0,.8,z_b-.12,z_b+.04,'pl_pierre'); rail(.08,w-.08,.76,z_b+.04)
            if fin:
                for x in np.arange(bw/2,w,bw): [bx(x+s-.09,x+s+.09,0,.55,z_b-.5,z_b-.12,trim) for s in (-ww/2-.1,ww/2+.1)]
        elif lod and f: bx(0,w,0,.08,z-.1,z+.05,'pl_pierre')
    bx(-.03,w+.03,0,.16,H-.4,H-.2,trim); bx(-.05,w+.05,0,.5,H-.05,H+.2,'pl_pierre')
    if lod:
        for x in np.arange(.15,w-.2,.42 if fin else .84): bx(x,x+.18,0,.38,H-.2,H-.05,trim)
        bx(w-.2,w-.09,0,.11,.15,H-.05,'zincf',False)
    return H
def building(M,ox,oy,ux,uy,w,depth,floors,S,near,gabs=(0,0)):
    """immeuble complet : façade sur rue, façades latérales visibles, arrière, toiture"""
    nx,ny=uy,-ux; P=lambda a,d,z:(ox+ux*a+nx*d,oy+uy*a+ny*d,z); wall=S['wall']; H=facade(M,ox,oy,ux,uy,w,floors,S,near)
    for i,(a,s) in enumerate(((0,-1),(w,1))):
        if gabs[i]:
            p=P(0,-depth,0) if i==0 else P(w,0,0); e=(nx,ny) if i==0 else (-nx,-ny); facade(M,p[0],p[1],e[0],e[1],depth,floors,S,near,gabs[i]>1); continue
        e=[P(a,-depth,0),P(a,0,0)] if s<0 else [P(a,0,0),P(a,-depth,0)]
        for k in range(4): z0,z1=H*k/4,H*(k+1)/4; M.quad(e[0][:2]+(z0,),e[1][:2]+(z0,),e[1][:2]+(z1,),e[0][:2]+(z1,),wall if S['typ']!='hau' else 'pl_mitoyen',[(0,z0/3),(depth/3,z0/3),(depth/3,z1/3),(0,z1/3)])
    M.quad(P(w,-depth,0),P(0,-depth,0),P(0,-depth,H),P(w,-depth,H),wall)
    def Q(pts,m): M.quad(*[P(*p) for p in pts],m,[(p[0]/3,(p[2]-H)/3-p[1]/3) for p in pts])
    roof=S['roof']; z0=H+.2; nb=max(2,round(w/S['bay'])); bw=w/nb; g0,g1=bool(gabs[0]),bool(gabs[1])
    def bx(a0,a1,d0,d1,z0,z1,m):
        for p in (((a0,d1,z0),(a1,d1,z0),(a1,d1,z1),(a0,d1,z1)),((a0,d0,z0),(a0,d1,z0),(a0,d1,z1),(a0,d0,z1)),((a1,d1,z0),(a1,d0,z0),(a1,d0,z1),(a1,d1,z1)),((a1,d0,z0),(a0,d0,z0),(a0,d0,z1),(a1,d0,z1)),((a0,d1,z1),(a1,d1,z1),(a1,d0,z1),(a0,d0,z1))): Q(p,m)
    if roof in ('zinc','ardoise'):
        h,s=2.7,1.15; zt=z0+h; A0,A1=(s if g0 else 0),(w-s if g1 else w)
        Q(((0,0,z0),(w,0,z0),(A1,-s,zt),(A0,-s,zt)),roof); Q(((w,-depth,z0),(0,-depth,z0),(A0,-depth+s,zt),(A1,-depth+s,zt)),roof)
        Q(((0,-depth,z0),(0,0,z0),(A0,-s,zt),(A0,-depth+s,zt)),roof if g0 else 'pl_mitoyen'); Q(((w,0,z0),(w,-depth,z0),(A1,-depth+s,zt),(A1,-s,zt)),roof if g1 else 'pl_mitoyen')
        Q(((A0,-s,zt),(A1,-s,zt),(A1,-depth/2,zt+1),(A0,-depth/2,zt+1)),'zinc'); Q(((A1,-depth+s,zt),(A0,-depth+s,zt),(A0,-depth/2,zt+1),(A1,-depth/2,zt+1)),'zinc'); bx(A0,A1,-s-.06,-s+.06,zt-.06,zt+.08,'zincf')
        Q(((A0,-depth+s,zt),(A0,-s,zt),(A0,-depth/2,zt+1),(A0,-depth/2,zt+1)),'zinc'); Q(((A1,-s,zt),(A1,-depth+s,zt),(A1,-depth/2,zt+1),(A1,-depth/2,zt+1)),'zinc')
        if near<160:
            if roof=='zinc':
                for x in np.arange(.4,w-.2,.62): Q(((x,.035,z0),(x+.05,.035,z0),(x+.05,-s+.035,zt),(x,-s+.035,zt)),'zincf')
            sides=[(lambda a,d:(a,d),nb,bw)]+([(lambda a,d:(w+d,-a),max(2,round(depth/S['bay'])),depth/max(2,round(depth/S['bay'])))] if g1 else [])+([(lambda a,d:(-d,-depth+a),max(2,round(depth/S['bay'])),depth/max(2,round(depth/S['bay'])))] if g0 else [])
            for mp,n_,b_ in sides:
                for b in range(n_):                                    # lucarnes
                    c=(b+.5)*b_; d0,d1=-.22,-1.15; y0,y1=z0+.45,z0+2.05
                    if c<1.3 or c>n_*b_-1.3: continue
                    def R(pts,m,uv=None):
                        t=[mp(p[0],p[1])+(p[2],) for p in pts]; M.quad(*[P(*p) for p in t],m,uv)
                    R(((c-.7,d0,y0-.2),(c+.7,d0,y0-.2),(c+.7,d0,y0),(c-.7,d0,y0)),'zincf')
                    for e0,e1 in ((c-.7,c-.5),(c+.5,c+.7)): R(((e0,d0,y0),(e1,d0,y0),(e1,d0,y1),(e0,d0,y1)),S['trim'])
                    R(((c-.7,d0,y1),(c+.7,d0,y1),(c+.7,d0,y1+.22),(c-.7,d0,y1+.22)),S['trim']); R(((c-.5,d0-.1,y0),(c+.5,d0-.1,y0),(c+.5,d0-.1,y1),(c-.5,d0-.1,y1)),f'verre{8+rnd.randrange(8)}'+('L' if rnd.random()<.2 else 'N'),[(0,0),(1,0),(1,1.6),(0,1.6)])
                    for e0,e1 in ((c-.5,c-.45),(c-.025,c+.025),(c+.45,c+.5)): R(((e0,d0-.06,y0),(e1,d0-.06,y0),(e1,d0-.06,y1),(e0,d0-.06,y1)),'cadre_b')
                    R(((c-.7,d1,y0-.2),(c-.7,d0,y0-.2),(c-.7,d0,y1+.22),(c-.7,d1,y1+.22)),'zinc'); R(((c+.7,d0,y0-.2),(c+.7,d1,y0-.2),(c+.7,d1,y1+.22),(c+.7,d0,y1+.22)),'zinc')
                    R(((c-.8,d0+.1,y1+.22),(c,d0+.1,y1+.5),(c,d1,y1+.5),(c-.8,d1,y1+.22)),'zinc'); R(((c,d0+.1,y1+.5),(c+.8,d0+.1,y1+.22),(c+.8,d1,y1+.22),(c,d1,y1+.5)),'zinc'); R(((c-.8,d0+.1,y1+.2),(c+.8,d0+.1,y1+.2),(c,d0+.1,y1+.5),(c,d0+.1,y1+.5)),'zincf')
        top=zt+1
    elif roof=='tuile':
        top=z0+2.6; e=.45; Q(((-.05,e,z0-.1),(w+.05,e,z0-.1),(w+.05,-depth/2,top),(-.05,-depth/2,top)),'tl_tuile'); Q(((w+.05,-depth-e,z0-.1),(-.05,-depth-e,z0-.1),(-.05,-depth/2,top),(w+.05,-depth/2,top)),'tl_tuile'); Q(((0,-depth,z0-.2),(0,0,z0-.2),(0,-depth/2,top-.05),(0,-depth/2,top-.05)),wall); Q(((w,0,z0-.2),(w,-depth,z0-.2),(w,-depth/2,top-.05),(w,-depth/2,top-.05)),wall); bx(-.05,w+.05,e-.02,e+.1,z0-.18,z0-.04,'zincf')
    else:
        top=z0+1; Q(((0,-.3,z0+.1),(w,-.3,z0+.1),(w,-depth,z0+.1),(0,-depth,z0+.1)),'toit'); bx(0,w,-.3,.06,z0,z0+.75,wall); bx(0,.3,-depth,-.3,z0,z0+.75,wall); bx(w-.3,w,-depth,-.3,z0,z0+.75,wall)
        for _ in range(3): a=rnd.uniform(1.5,max(2,w-3)); d=-rnd.uniform(3,depth-2); bx(a,a+rnd.uniform(.8,2),d-1,d,z0,z0+rnd.uniform(1,2.4),rnd.choice(['metal','pl_beton','zincf']))
    if roof!='plat':                                                   # souches de cheminées, mitrons, antennes
        for a in ((.05,w-.6) if near<200 else (.05,)):
            if (a<1 and g0) or (a>1 and g1): a+=2 if a<1 else -2
            d=-depth*rnd.uniform(.28,.42); L=rnd.uniform(1.4,2.6); t=top+rnd.uniform(.5,1.3); bx(a,a+.55,d-L,d,z0+1,t,rnd.choice(['pl_mitoyen','br_rouge'])); bx(a-.05,a+.6,d-L-.05,d+.05,t-.18,t,'pl_pierre')
            for k in range(int(L/.42)): y=d-.25-k*.42; bx(a+.16,a+.4,y-.12,y+.12,t,t+.42,'tl_tuile')
        if rnd.random()<.6 and near<150:
            a=rnd.uniform(2,w-2); d=-depth/2; bx(a-.02,a+.02,d-.02,d+.02,top-.2,top+2.2,'metal'); [bx(a-.45+.05*k,a+.45-.05*k,d-.012,d+.012,top+1.3+.2*k,top+1.32+.2*k,'metal') for k in range(4)]
    return H
def style():
    t=rnd.choices(['hau','enduit','bri','mod'],[46,32,15,7])[0]; pick=rnd.choice
    if t=='hau': return dict(typ=t,wall=(w:=pick(['pt_creme','pt_dore','pt_gris','pt_creme'])),trim=w,frame='cadre_b',win=(1.2,2.35),shut=pick([None,None,'volet_g']),fh=3.3,bay=2.75,roof=pick(['zinc','zinc','ardoise']))
    if t=='enduit': return dict(typ=t,wall=pick(['pl_creme','pl_ocre','pl_rose','pl_blanc','pl_bleu','pl_gris']),trim='pl_pierre',frame='cadre_b',win=pick([(1.1,1.7),(1.1,2.2),(1.2,1.75)]),shut=pick(['volet_v','volet_b','volet_g','volet_w',None]),fh=3.05,bay=3.0,roof=pick(['tuile','zinc','tuile']))
    if t=='bri': return dict(typ=t,wall=pick(['br_rouge','br_brun']),trim='pl_pierre',frame=pick(['cadre_b','cadre_n']),win=pick([(1.3,1.9),(1.6,1.8)]),shut=None,fh=3.2,bay=3.0,roof=pick(['zinc','plat']))
    return dict(typ=t,wall=pick(['pl_beton','pl_blanc']),trim='pl_beton',frame='cadre_n',win=(2.1,2.2),shut=None,fh=3.0,bay=3.6,roof='plat')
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
            ca=p==a and (a in (B,ST,108)); cb_=abs(p+w-b)<.1 and (b in (-B,88)); d=17.2 if (p==a and a==B) or (cb_ and b==-B) else rnd.uniform(13,17); ga=2*(p==a and a==B)+1*(p==a and a in (ST,108)) if axis=='y' else 0; gb=2*(cb_ and b==-B)+1*(cb_ and b==88) if axis=='y' else 0
            if axis=='x' and p==a and a==ST: ga=1
            fl=rnd.choice([3,4,4,5,5,6,7]) if abs(mid)>40 else rnd.choice([4,5,6])
            if axis=='y':
                x=side*B; near=max(0,abs(mid)-20)
                if side>0: building(ck(x,mid),x,p+w,0,-1,w,d,fl,style(),near,(gb,ga)); solid(x,x+d,p,p+w,0,30)
                else: building(ck(x,mid),x,p,0,1,w,d,fl,style(),near,(ga,gb)); solid(x-d,x,p,p+w,0,30)
            else:
                y=side*B; near=max(0,abs(mid)-20)
                if side>0: building(ck(mid,y),p,y,1,0,w,d,fl,style(),near,(ga,0)); solid(p,p+w,y,y+d,0,30)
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
    for y in (-262,-205,-150,-84,-30,60,140,200):
        for s in (1,-1):
            if s>0 and 12<y<54: continue
            t=rnd.choice(['morris','mailbox','cabinet','bike','bike','panneau']); prop(t,s*(R+(1.0 if t in ('mailbox','cabinet','panneau') else 1.6)),y+rnd.uniform(-4,4)+7,0 if s<0 else math.pi)
    for x in (-150,-105,-72,-40,40,76,112,150):
        for s in (1,-1):
            if s>0 and 12<x<54: continue
            t=rnd.choice(['morris','mailbox','cabinet','bike','bike','panneau']); prop(t,x+rnd.uniform(-3,3),s*(R+(1.0 if t in ('mailbox','cabinet','panneau') else 1.6)),math.pi/2 if s<0 else -math.pi/2)
    prop('morris',-R-2.4,-R-9,0); prop('kiosque',-R-2.7,R+11,0); prop('bike',R+1.4,-R-8,math.pi); prop('bike',R+1.4,-R-9.2,math.pi); prop('bike',-R-1.4,R+17,0)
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
    # compléments sans influence sur la géométrie cuite : parasols, tampons, avaloirs, scooters garés
    r2=random.Random(77); T_=[p for p in LV['props'] if p['t']=='terrace']; cl=lambda x,y,d: all(math.hypot(p['x']-x,p['y']-y)>d for p in LV['props'] if p['t'] not in ('plaque','avaloir'))
    for i,p in enumerate(T_):
        if i%2==0:
            a=p['r']; u=(math.cos(round(a/(math.pi/2))*math.pi/2),math.sin(round(a/(math.pi/2))*math.pi/2)); x,y=p['x']+u[0],p['y']+u[1]
            if cl(x,y,.75): prop('parasol',x,y,r2.random()*3)
    for y in range(-300,300,24):
        if abs(y)<16: continue
        prop('plaque',r2.choice([-5.4,5.6,1.9,-8.6,8.9])+r2.uniform(-.3,.3),y+r2.uniform(-7,7),r2.random()*6)
        for s in (1,-1):
            if s<0 or not 14<y<52: prop('avaloir',s*(R-.28),y+3,0)
    for x in range(-280,281,24):
        if abs(x)<16: continue
        prop('plaque',x+r2.uniform(-7,7),r2.choice([-5.4,5.6,2,-8.7])+r2.uniform(-.3,.3),r2.random()*6)
        for s in (1,-1):
            if s<0 or not 12<x<54: prop('avaloir',x+3,s*(R-.28),math.pi/2)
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
