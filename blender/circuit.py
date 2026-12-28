"""Carambolage - le circuit : boulevard, quai, pont à haubans, port, vieille ville, tunnel. Réutilise les immeubles et la lumière de city.py.
usage : circuit.py build | bake noms... | preview sortie x,y,z x,y,z"""
import sys; _m=sys.argv[1]; _src=open('city.py').read(); exec(compile(_src[:_src.index("if MODE=='build':")],'city.py','exec'))
import piste as P_; from piste import at,courbe,ANC,PONT,TUNNEL,MURS,GAUCHE,DROITE,LONG,MER
from mathutils.geometry import delaunay_2d_cdt
FICHIER=BL+'/circuit.blend'; PAS=3.0; TR=110.0; NTR=int(round(LONG/TR)); rnd.seed(5)
def construire():
    materials()
    for i,c in enumerate([(.42,.06,.04),(.04,.14,.3),(.05,.22,.2),(.5,.22,.04),(.55,.53,.48),(.2,.21,.22)]): mat(f'cont{i}',c,.55,.1)
    mat('bleu_sig',(.015,.07,.27),.4); mat('grue',(.55,.2,.03),.5,.1); mat('coque',(.04,.05,.09),.4); mat('coque_r',(.32,.04,.03),.5); mat('colline',(.1,.13,.1),.95); mat('noir',(.02,.02,.022),.7); mat('hauban',(.6,.6,.58),.4); mat('st_tube',(.95,.95,.9),.5,0,(1,.9,.72),26)
    ch={}; sol={}; mq=Mesh(); ta=Mesh()
    def C(s,d=None): k='c%02d'%(int((s%LONG)/LONG*NTR)); return (ch if d is None else d).setdefault(k,Mesh())
    def ruban(M,s0,s1,prof,m,sc=3.,absz=False,pas=PAS,uvl=False):
        """extrusion d'un profil (l,z) le long de la piste ; de gauche à droite = face vers le haut"""
        n=max(1,math.ceil((s1-s0)/pas-1e-6)); q=np.linspace(s0,s1,n+1); prev=None; d=np.r_[0,np.cumsum([math.dist(a,b) for a,b in zip(prof,prof[1:])])]
        for s in q:
            row=[]
            for l,z in prof: p,_=at(s,l); row.append((p[0],p[1],(0 if absz else p[2])+z))
            if prev:
                D=M(s-.01) if callable(M) else M
                for i in range(len(prof)-1):
                    u=[(prof[i+k][0]/sc if uvl else d[i+k]/sc) for k in (0,1)]; D.quad(prev[0][i],prev[0][i+1],row[i+1],row[i],m,[(u[0],prev[1]/sc),(u[1],prev[1]/sc),(u[1],s/sc),(u[0],s/sc)])
            prev=(row,s)
    mir=lambda pr:[(-l,z) for l,z in reversed(pr)]
    def pave(M,s,l0,l1,d0,d1,z0,z1,m,rel=True,bas=False,h=0):
        """pavé droit dans le repère de la piste en s : l à droite, d vers l'avant"""
        p,t=at(s); z=p[2] if rel else 0; r=(t[1],-t[0]); Q=lambda l,d,e:(p[0]+r[0]*l+t[0]*d,p[1]+r[1]*l+t[1]*d,z+e); f=lambda a,b:[(0,0),(a/3,0),(a/3,b/3),(0,b/3)]; L,D,H=l1-l0,d1-d0,z1-z0
        M.quad(Q(l0,d0,z0),Q(l1,d0,z0),Q(l1,d0,z1),Q(l0,d0,z1),m,f(L,H)); M.quad(Q(l1,d1,z0),Q(l0,d1,z0),Q(l0,d1,z1),Q(l1,d1,z1),m,f(L,H)); M.quad(Q(l1,d0,z0),Q(l1,d1,z0),Q(l1,d1,z1),Q(l1,d0,z1),m,f(D,H)); M.quad(Q(l0,d1,z0),Q(l0,d0,z0),Q(l0,d0,z1),Q(l0,d1,z1),m,f(D,H)); M.quad(Q(l0,d0,z1),Q(l1,d0,z1),Q(l1,d1,z1),Q(l0,d1,z1),m,f(L,D))
        if bas: M.quad(Q(l0,d1,z0),Q(l1,d1,z0),Q(l1,d0,z0),Q(l0,d0,z0),m,f(L,D))
    def tige(M,a,b,e,m):
        a,b=Vector(a),Vector(b); d=(b-a).normalized(); u=d.cross(Vector((0,0,1)) if abs(d.z)<.95 else Vector((1,0,0))).normalized()*e; v=d.cross(u).normalized()*e; c=[u+v,-u+v,-u-v,u-v]
        for i in range(4): j=(i+1)%4; M.quad(tuple(a+c[i]),tuple(a+c[j]),tuple(b+c[j]),tuple(b+c[i]),m)
    def texte(t,size,s,l,z,d,m,mw,dos=False): p,tg=at(s,l); a=math.atan2(tg[1],tg[0]); TXT.append((t,size,(p[0]+tg[0]*d,p[1]+tg[1]*d,p[2]+z),a-math.pi/2+(math.pi if dos else 0),m,mw))
    # ---------------------------------------------------------------- chaussée et bords
    So=lambda s:C(s,sol); ruban(So,0,LONG,[(x,0) for x in (-11.35,-8.95,-7.2,-5.45,-3.7,-1.9,0,1.9,3.7,5.45,7.2,8.95,11.35)],'as_route',4.,uvl=True)
    JER=[(11.35,0),(11.42,.08),(11.58,.33),(11.66,.95),(11.86,.95),(11.94,.33),(12.08,0)]
    def droite_gauche(sg): return (lambda pr:pr) if sg>0 else mir
    for sg,Z_ in ((1,DROITE),(-1,GAUCHE)):
        f=droite_gauche(sg)
        for s0,s1,k in Z_:
            if k in('rue','quai'):
                ruban(So,s0,s1,f([(11.,0),(11.,.15),(11.18,.15)]),'pl_bordure',1.5); ruban(So,s0,s1,f([(11.18,.15),(13.4,.15),(16.4 if k=='rue' else 15.6,.15)]),'pv_trottoir',2.4)
            if k=='quai': ruban(C,s0,s1,f([(15.6,.15),(15.6,.9),(15.52,.9),(15.52,1.05),(16.2,1.05),(16.2,.9),(16.12,.9)]),'pt_gris'); ruban(C,s0,s1,f([(16.12,.9),(16.12,-1.2),(16.12,MER-2)]),'pt_gris',absz=True)
            if k in('mur','pont'):
                ruban(C,s0,s1,f(JER),'pl_beton'); surel=max(at(s)[0][2] for s in np.linspace(s0,s1,9))
                if k=='mur' and surel<.3: ruban(So,s0,s1,f([(12.0,0),(14.5,0),(19.,0)]),'as_station',4.,uvl=True)
                elif k=='mur':                                              # remblai : mur de soutènement jusqu'au sol ou à l'eau
                    ruban(C,s0,s1,f([(12.05,0),(12.35,0)]),'pl_beton'); n=max(1,int((s1-s0)/PAS)); q=np.linspace(s0,s1,n+1); bas=MER-2 if sg>0 and s1<=PONT[0]+1 else -.05
                    for a,b in zip(q,q[1:]):
                        pa,pb=at(a,sg*12.35)[0],at(b,sg*12.35)[0]; e=[(pa[0],pa[1],bas),(pb[0],pb[1],bas),pb,pa]; e=e if sg>0 else [e[1],e[0],e[3],e[2]]; C(a).quad(*e,'pt_gris',[(a/3,bas/3),(b/3,bas/3),(b/3,pb[2]/3),(a/3,pa[2]/3)] if sg>0 else [(b/3,bas/3),(a/3,bas/3),(a/3,pa[2]/3),(b/3,pb[2]/3)])
                    if s0>PONT[0]: ruban(So,s0,s1,f([(12.3,0),(15.,0),(19.,0)]),'as_station',4.,absz=True,uvl=True)
                    elif sg<0: ruban(So,s0,s1,f([(12.3,0),(15.,0),(19.,0)]),'as_station',4.,absz=True,uvl=True)
                # chevrons rouges et blancs dans l'extérieur des virages
                for s in np.arange(s0+6,s1-3,7.):
                    if courbe(s)*sg>1/160: 
                        for i in range(4): pave(C(s),s,sg*11.76-.03,sg*11.76+.03,-1.2+i*.6,-.6+i*.6,1.0,1.75,'st_rouge' if i%2==0 else 'st_blanc')
                        for d in (-.9,.9): pave(C(s),s,sg*11.76-.02,sg*11.76+.02,d-.03,d+.03,.9,1.05,'metal')
            if k=='pont':
                ruban(C,s0,s1,f([(12.05,0),(12.4,0),(12.4,-1.5),(9.,-2.1),(0,-2.1)]),'pl_beton')
                for z in (1.15,1.4): ruban(C,s0,s1,f([(11.73,z),(11.73,z+.06),(11.79,z+.06),(11.79,z)]),'metal')
                for s in np.arange(s0+1,s1,2.): pave(C(s),s,sg*11.76-.03,sg*11.76+.03,-.03,.03,.95,1.42,'metal')
            if k=='tunnel':
                ruban(So,s0,s1,f([(11.,0),(11.,.15),(11.8,.15)]),'pl_bordure',1.5); ruban(C,s0,s1,f([(11.8,.15),(11.8,1.1)]),'pl_beton'); ruban(C,s0,s1,f([(11.8,1.1),(11.8,1.3)]),'st_rouge'); ruban(C,s0,s1,f([(11.8,1.3),(11.8,3.4)]),'st_blanc'); ruban(C,s0,s1,f([(11.8,3.4),(11.8,4.6),(10.6,5.9),(8.2,6.7),(4.,7.),(0,7.1)]),'pl_beton')
                for s in np.arange(s0+4,s1-2,7.): pave(C(s),s,sg*5.5-.28,sg*5.5+.28,-1.6,1.6,6.62,6.72,'st_tube',True,True); pave(C(s),s,sg*5.5-.36,sg*5.5+.36,-1.4,1.4,6.72,6.95,'metal',True,True)
                for s in np.arange(s0+16,s1-10,42.): pave(C(s),s,sg*11.72-.08,sg*11.72+.08,-1.1,1.1,.15,2.35,'grue')
    # ---------------------------------------------------------------- marquages, taches
    z=.012
    def mk(s0,s1,l0,l1,m='marque',M=mq,e=0):
        n=max(1,math.ceil((s1-s0)/5)); q=np.linspace(s0,s1,n+1)
        for a,b in zip(q,q[1:]): pts=[at(a,l0)[0],at(a,l1)[0],at(b,l1)[0],at(b,l0)[0]]; M.quad(*[(p[0],p[1],p[2]+z+e) for p in pts],m,[(l0/4,a/4),(l1/4,a/4),(l1/4,b/4),(l0/4,b/4)])
    for l in (-.14,.14): mk(0,LONG,l-.07,l+.07)
    for l in (-10.75,10.75): mk(0,LONG,l-.07,l+.07)
    for l in (-7.2,-3.7,3.7,7.2):
        for s in np.arange(0,LONG-3,9.): mk(s,s+3,l-.07,l+.07)
    for i in range(24):
        for j in range(3): (i+j)%2 or mk(2+j*.9,2.9+j*.9,-10.8+i*.9,-9.9+i*.9)
    for s in np.arange(60,LONG,170.):
        for l in LV['lanes']:
            for q,l_ in ((1,l),(-1,-l)):
                p=lambda a,b:(lambda c:(c[0],c[1],c[2]+z))(at(s+q*a,l_+q*b)[0]); mq.quad(p(0,-.08),p(0,.08),p(3,.08),p(3,-.08),'marque'); mq.quad(p(3,-.42),p(3,.42),p(4.6,.02),p(4.6,-.02),'marque')
    for _ in range(330):
        s=rnd.uniform(5,LONG-9); l=rnd.choice(LV['lanes'])*rnd.choice((1,-1))+rnd.uniform(-.5,.5); a=rnd.uniform(.35,1.5); b=a*rnd.uniform(1,3.2); pts=[at(s-b,l-a)[0],at(s-b,l+a)[0],at(s+b,l+a)[0],at(s+b,l-a)[0]]; ta.quad(*[(p[0],p[1],p[2]+.008) for p in pts],'tache')
    # ---------------------------------------------------------------- immeubles
    IMP=[]                                                                  # impasses ouvertes dans les façades : la lumière du soleil traverse la rue
    def rangee(sg,s0,s1,D,etages,imp=(),near=100,prof=(13,16)):
        s=s0; ouv=0
        while s<s1-5:
            j=next((k for k in imp if s<=k<s+24),None); r=abs(courbe(s+8)); lim=24 if r<1/300 else 15 if courbe(s+8)*sg>0 else 12
            w=min(rnd.uniform(14,lim) if lim>14 else lim,s1-s)
            if j is not None: w=max(j-s,0) if j-s>7 else j-s
            elif s1-(s+w)<9: w=s1-s if s1-s<=lim+6 else (s1-s)/2
            apres=j is not None
            if w>5:
                sag=max(0,w*w/8*abs(courbe(s+w/2))) if courbe(s+w/2)*sg>0 else 0
                a,_=at(s,sg*(D+sag)); b,_=at(s+w,sg*(D+sag)); o,e=(b,a) if sg>0 else (a,b); L=math.hypot(e[0]-o[0],e[1]-o[1]); u=((e[0]-o[0])/L,(e[1]-o[1])/L); g0,g1=(1 if apres else 0),(1 if ouv else 0)
                dep=rnd.uniform(*prof) if courbe(s)*sg>=-1/300 else 11.; dep=17 if g0 or g1 else dep
                building(C(s+w/2),o[0],o[1],u[0],u[1],L,dep,rnd.choice(etages),style(),near,(g0,g1) if sg>0 else (g1,g0))
            ouv=0
            if apres: IMP.append((sg,j)); w=j-s+13; ouv=1
            s+=w
    a=ANC; t0,t1=TUNNEL
    rangee(-1,0,a['D']-50,15.75,[3,4,4,5,5,6],imp=(78,236,372,628,884)); rangee(1,0,a['B']-68,15.75,[2,2,3,3,4],imp=(140,300)); rangee(1,a['B']-68,a['B']+60,18.2,[3,4,4,5])
    rangee(-1,a['F']-4,t0,15.75,[3,3,4,4,5],imp=(1700,)); rangee(1,a['F']-28,a['G']-60,15.75,[3,4,4,5]); rangee(1,a['G']-60,t0,18.2,[4,5,5])
    rangee(-1,t1,LONG,15.75,[3,4,4,5],imp=(2190,2480)); rangee(1,t1,a['A']-58,15.75,[2,3,3,4],imp=(2150,2262)); rangee(1,a['A']-58,a['A']+60,18.2,[3,4,5]); rangee(1,a['A']+60,LONG,15.75,[2,3,3,4],imp=(2520,))
    for sg,j in IMP:                                                        # sol, fond et barrage de chaque impasse
        M=C(j+6); g=C(j+6,sol); p,t=at(j+6.5); r=(t[1]*sg,-t[0]*sg); Q=lambda l,d,z:(p[0]+r[0]*l+t[0]*d,p[1]+r[1]*l+t[1]*d,z)
        for l in np.arange(16.3,70,6): e=[Q(l,-9,.13),Q(l+6,-9,.13),Q(l+6,9,.13),Q(l,9,.13)]; g.quad(*(e if sg>0 else e[::-1]),'as_station',[(0,l/4),(0,l/4+1.5),(4.5,l/4+1.5),(4.5,l/4)])
        o=Q(58,14,0) if sg>0 else Q(58,-14,0); u=(-t[0],-t[1]) if sg>0 else t; building(M,o[0],o[1],u[0],u[1],28,12,rnd.choice([3,4,5]),style(),130)
        for k,d in enumerate(np.arange(-5.6,5.7,2.24)): pave(M,j+6.5,min(sg*16.1,sg*16.6),max(sg*16.1,sg*16.6),d-1.08,d+1.08,.12,.98,'st_rouge' if k%2 else 'st_blanc')
        c=Q(24+rnd.uniform(0,8),rnd.choice((-3.4,3.4)),0); LV['props']+= [dict(t='kiosque' if rnd.random()<.3 else 'morris',x=round(c[0],2),y=round(c[1],2),r=0,z=.13)]
    # ---------------------------------------------------------------- tunnel : portails et immeubles au-dessus
    ARC=[(-11.8,4.6),(-10.6,5.9),(-8.2,6.7),(-4.,7.),(0,7.1),(4.,7.),(8.2,6.7),(10.6,5.9),(11.8,4.6)]
    for s,av in ((t0,-1),(t1,1)):
        M=C(s-av*2); p,t=at(s); r=(t[1],-t[0]); Q=lambda l,z,d=0:(p[0]+r[0]*l+t[0]*d*av,p[1]+r[1]*l+t[1]*d*av,z); HH=11.
        def mur(l0,l1,za,zb,z1,m='pt_creme',d=0): e=[Q(l0,za,d),Q(l1,zb,d),Q(l1,z1,d),Q(l0,z1,d)]; uv=[(l0/3,za/3),(l1/3,zb/3),(l1/3,z1/3),(l0/3,z1/3)]; e,uv=(e,uv) if av<0 else ([e[1],e[0],e[3],e[2]],[uv[1],uv[0],uv[3],uv[2]]); M.quad(*e,m,uv)
        for l0,l1 in ((-42,-27),(-27,-11.8),(11.8,27),(27,42)): mur(l0,l1,-.05,-.05,HH)
        for (l0,z0),(l1,z1) in zip(ARC,ARC[1:]): mur(l0,l1,z0,z1,HH); mur(l0*1.055,l1*1.055,z0+.0,z1+.0,max(z0,z1)+.75,'pl_pierre',.12)
        for l in (-13.4,13.4): pave(M,s,l-.9,l+.9,*sorted((0,av*.5)),-.05,HH+.6,'pl_pierre',False)
        pave(M,s,-42,42,*sorted((-av*.3,av*.45)),HH-.3,HH+.05,'pl_pierre',False,True); pave(M,s,-42,42,*sorted((-av*.1,av*.2)),HH+.05,HH+1.05,'pt_gris',False)
        e=[Q(-42,HH,0),Q(42,HH,0),Q(42,HH,-34),Q(-42,HH,-34)]; M.quad(*(e if av<0 else e[::-1]),'pv_trottoir')
        texte('TUNNEL DU FORT',1.0,s,0,8.9,av*.16,'lettre',16,av>0); nt=len(TXT); B_=Mesh(); u=r if av<0 else (-r[0],-r[1]); l=-40
        while l<40: w=min(rnd.uniform(15,21),40-l); w=40-l if 40-l-w<9 else w; o=Q(l if av<0 else -l,0,-7); building(B_,o[0],o[1],u[0],u[1],w,14,rnd.choice([2,3,3,4]),style(),140); l+=w
        TXT[nt:]=[(q[0],q[1],(q[2][0],q[2][1],q[2][2]+HH),*q[3:]) for q in TXT[nt:]]   # les enseignes montent avec les immeubles
        B_.v=[(x,y,z+HH) for x,y,z in B_.v]; i=len(M.v); M.v+=B_.v; M.f+=[tuple(k+i for k in f) for f in B_.f]; M.m+=B_.m; M.uv+=B_.uv
    # ---------------------------------------------------------------- pont à haubans
    H1=46.
    for s in (PONT[0]+36,PONT[1]-36):
        M=C(s); p,t=at(s); zt=p[2]
        for sg in (1,-1):
            for z0,z1,e in ((MER-2-zt,-1,1.5),(-1,22,1.25),(22,H1,1.0)): pave(M,s,sg*13.9-e*.8,sg*13.9+e*.8,-e*1.3,e*1.3,z0,z1,'pl_blanc')
            pave(M,s,sg*13.9-.5,sg*13.9+.5,-.9,.9,H1,H1+.8,'st_rouge')
            for k in range(1,7):
                for q in (-1,1):
                    d=s+q*k*8.; 
                    if not PONT[0]-3<d<PONT[1]+3: continue
                    c=at(d,sg*12.25)[0]; h=at(s,sg*13.9)[0]; tige(M,(h[0],h[1],zt+20+k*3.9),(c[0],c[1],c[2]-.1),.075,'hauban')
        pave(M,s,-13,13,-1.1,1.1,-3.6,-1.9,'pl_blanc',True,True); pave(M,s,-13,13,-.8,.8,26,28.2,'pl_blanc',True,True); pave(M,s,-13,13,-.8,.8,41,42.6,'pl_blanc',True,True)
    # ---------------------------------------------------------------- terre, quais, bassin
    pm=(PONT[0]+PONT[1])/2; pc,tc=at(pm); rc=(tc[1],-tc[0]); demi=(PONT[1]-PONT[0])/2; F_=lambda d,l:(pc[0]+tc[0]*d+rc[0]*l,pc[1]+tc[1]*d+rc[1]*l)
    LB=-128.; q0=a['B']+62; mer=[at(s,14)[0][:2] for s in np.arange(q0,PONT[1],6)]+[at(PONT[1],14)[0][:2]]
    V=[]; Eg=[]
    def ligne(pts): i=len(V); V.extend(Vector(p) for p in pts); Eg.extend((i+k,i+k+1) for k in range(len(pts)-1))
    ligne(mer); ligne([at(q0,14)[0][:2],at(q0,60)[0][:2],at(q0,300)[0][:2],at(q0,700)[0][:2]]); ligne([at(PONT[1],14)[0][:2],at(PONT[1],60)[0][:2],at(PONT[1],300)[0][:2],at(PONT[1],700)[0][:2]])
    bs=[F_(-demi,-12),F_(-demi,-70),F_(-demi,LB),F_(0,LB),F_(demi,LB),F_(demi,-70),F_(demi,-12)]; ligne(bs+[F_(0,-12),bs[0]])
    for x in range(-700,701,28):
        for y in range(-460,561,28): V.append(Vector((x,y)))
    vo,_,fo,*_r=delaunay_2d_cdt(V,Eg,[],0,1e-4); Lx=Mesh(); XY=P_.XY
    def eau(x,y):
        i=int(np.argmin((XY[:,0]-x)**2+(XY[:,1]-y)**2)); s=i*P_.PAS; l=(x-XY[i,0])*P_.T[i,1]-(y-XY[i,1])*P_.T[i,0]; d=(x-pc[0])*tc[0]+(y-pc[1])*tc[1]; e=(x-pc[0])*rc[0]+(y-pc[1])*rc[1]
        return l>0 and q0<s<PONT[1] and math.hypot(x-XY[i,0],y-XY[i,1])>13.9 or abs(d)<demi and LB<e<14
    for f in fo:
        c=sum((vo[i] for i in f),Vector((0,0)))/len(f)
        if eau(c.x,c.y): continue
        q=[(vo[i].x,vo[i].y,-.03) for i in f]; 
        if (q[1][0]-q[0][0])*(q[2][1]-q[0][1])-(q[1][1]-q[0][1])*(q[2][0]-q[0][0])<0: q=q[::-1]
        if len(q)==3: q.append(((q[0][0]+q[2][0])/2,(q[0][1]+q[2][1])/2,-.03))
        Lx.quad(*q[:4],'as_station',[(v[0]/4,v[1]/4) for v in q[:4]])
    def quai(p,q): L=math.dist(p,q); n=max(1,int(L/12)); [Lx.quad((p[0]+(q[0]-p[0])*k/n,p[1]+(q[1]-p[1])*k/n,MER-2),(p[0]+(q[0]-p[0])*(k+1)/n,p[1]+(q[1]-p[1])*(k+1)/n,MER-2),(p[0]+(q[0]-p[0])*(k+1)/n,p[1]+(q[1]-p[1])*(k+1)/n,.0),(p[0]+(q[0]-p[0])*k/n,p[1]+(q[1]-p[1])*k/n,.0),'pt_gris',[(k*4,-1.5),(k*4+4,-1.5),(k*4+4,0),(k*4,0)]) for k in range(n)]
    quai(at(PONT[1],300)[0][:2],at(PONT[1],-12)[0][:2]); quai(F_(demi,-12),F_(demi,LB)); quai(F_(demi,LB),F_(-demi,LB)); quai(F_(-demi,LB),F_(-demi,14)); quai(at(q0,14)[0][:2],at(q0,300)[0][:2])
    sol['terre']=Lx
    # façades autour du bassin et au-delà du port
    def front(p,q,et,near=235,D=0):
        L=math.dist(p,q); u=((q[0]-p[0])/L,(q[1]-p[1])/L); k=0
        while k<L-6: w=min(rnd.uniform(14,22),L-k); w=L-k if L-k-w<9 else w; building(bas,p[0]+u[0]*k,p[1]+u[1]*k,u[0],u[1],w,13,rnd.choice(et),style(),near); k+=w
    bas=ch.setdefault('fond',Mesh()); front(F_(demi,LB-9),F_(-demi,LB-9),[3,4,4,5,5,6]); front(F_(-demi-8,LB),F_(-demi-8,-42),[3,4,4,5]); front(F_(demi+8,-60),F_(demi+8,LB),[3,4,5])
    # ---------------------------------------------------------------- port : conteneurs, navire, grues
    def cont(M,Q,l0,d0,z,m,face,fin=True):
        """conteneur de 12 m ; près de la route : tôle trapézoïdale en retrait du cadre, pièces de coin, portes à barres de verrouillage"""
        L,W,H=12.19,2.44,2.6; l1=l0+W; lf,ex=(l0,-1) if face<0 else (l1,1); g=lambda *e:M.quad(*(e if ex<0 else e[::-1]),m)
        if fin:
            pr=[(d0+.15,0),(d0+.15,.055)]; n=27; q=(L-.3)/n
            for i in range(n): x=d0+.15+q*i; pr+=[(x+q*.32,.055),(x+q*.5,.012),(x+q*.82,.012),(x+q,.055)]
            pr+=[(d0+L-.15,0)]
            for (a,u),(b,v) in zip(pr,pr[1:]): g(Q(lf-ex*u,a,z+.12),Q(lf-ex*u,a,z+H-.12),Q(lf-ex*v,b,z+H-.12),Q(lf-ex*v,b,z+.12))
            for a,b in ((0,.15),(L-.15,L)): g(Q(lf,d0+a,z+.12),Q(lf,d0+a,z+H-.12),Q(lf,d0+b,z+H-.12),Q(lf,d0+b,z+.12))
            for a in (.035,L-.155):
                for h in (.03,H-.11): e=[Q(lf+ex*.024,d0+a,z+h),Q(lf+ex*.024,d0+a,z+h+.08),Q(lf+ex*.024,d0+a+.12,z+h+.08),Q(lf+ex*.024,d0+a+.12,z+h)]; M.quad(*(e if ex<0 else e[::-1]),'noir')
            for x in (.35,.95,1.5,2.1): tige(M,Q(l0+x,d0-.05,z+.08),Q(l0+x,d0-.05,z+H-.08),.018,'metal')
            for x in (.55,1.7): tige(M,Q(l0+x-.22,d0-.07,z+1.05),Q(l0+x+.22,d0-.07,z+1.05),.02,'metal')
            tige(M,Q(l0+1.22,d0-.01,z+.1),Q(l0+1.22,d0-.01,z+H-.1),.012,'noir')
        else: g(Q(lf,d0,z+.12),Q(lf,d0,z+H-.12),Q(lf,d0+L,z+H-.12),Q(lf,d0+L,z+.12))
        for z0,z1 in ((0,.14),(H-.14,H)): e=[Q(lf+ex*.02,d0,z+z0),Q(lf+ex*.02,d0,z+z1),Q(lf+ex*.02,d0+L,z+z1),Q(lf+ex*.02,d0+L,z+z0)]; M.quad(*(e if ex<0 else e[::-1]),m)
        lo=l1 if face<0 else l0; e=[Q(lo,d0,z),Q(lo,d0+L,z),Q(lo,d0+L,z+H),Q(lo,d0,z+H)]; M.quad(*(e if ex<0 else e[::-1]),m)
        M.quad(Q(l0,d0,z),Q(l1,d0,z),Q(l1,d0,z+H),Q(l0,d0,z+H),m); M.quad(Q(l1,d0+L,z),Q(l0,d0+L,z),Q(l0,d0+L,z+H),Q(l1,d0+L,z+H),m); M.quad(Q(l0,d0,z+H),Q(l1,d0,z+H),Q(l1,d0+L,z+H),Q(l0,d0+L,z+H),m)
    rl=random.Random(31)
    def pile(s,sg,l,mx,fin=True):
        p,t=at(s); r=(t[1],-t[0]); Q=lambda l,d,z:(p[0]+r[0]*l+t[0]*d,p[1]+r[1]*l+t[1]*d,z)
        for rg in range(2):
            for k in range(max(1,rnd.randint(1,mx)+rg)):
                d=-6.1+rnd.uniform(-.06,.06); co=rnd.choice((0,0,1,1,2,3,4,5)); cont(C(s),Q,(l+rg*2.55 if sg>0 else -l-2.44-rg*2.55),d,k*2.6,f'cont{co}',-sg,fin and (rg==0 or k>0))
                if fin and rg==0 and rl.random()<.6:                        # armateurs inventés
                    n,h=(('MARELINE',1.15),('NORDVAG',1.2),('OCEANA',1.4),('TRANSGOLFE',1.),('BOREAL',1.4),('SUDMAR',1.4))[co]; u=d+6.1+rl.choice((-2.6,0,2.4)); c=Q(sg*(l-.012),u,k*2.6+1.38); TXT.append((n,h,c,math.atan2(-r[1]*sg,-r[0]*sg)+math.pi/2,'noir' if co==4 else 'st_blanc',6.4))
    for sg,s0,s1 in ((1,PONT[1]+34,a['F']-46),(-1,PONT[1]+20,a['F']-22),(-1,a['D']-40,PONT[0]-14)):
        s=s0
        while s<s1: rnd.random()<.88 and pile(s+6.5,sg,20.2,4); s+=13.2 if abs(courbe(s))<1/300 else 15 if courbe(s)*sg<0 else 13.4
    for sg,s0,s1 in ((1,PONT[1]+40,a['F']-60),(-1,PONT[1]+30,a['F']-40)):
        for s in np.arange(s0,s1,17.): pile(s,sg,33,5,False)
    def grue(l,d,m,fl=1):
        p,t=at(PONT[1]); r=(t[1],-t[0]); M=ch.setdefault('fond',Mesh()); Q=lambda x,y,z:(p[0]+r[0]*(l+x)+t[0]*(d+y),p[1]+r[1]*(l+x)+t[1]*(d+y),z)
        for x in (-8,8):
            for y in (0,15): tige(M,Q(x,y,0),Q(x,y,34),.65,m)
            tige(M,Q(x,0,12),Q(x,15,12),.5,m); tige(M,Q(x,0,33.5),Q(x,15,33.5),.6,m); tige(M,Q(x,0,12),Q(x,15,33),.3,m); tige(M,Q(x*.35,-46,34),Q(x*.35,24,34),.6,m); tige(M,Q(x*.35,4,52),Q(x*.35,-40,34.5),.16,m); tige(M,Q(x*.35,4,52),Q(x*.35,23,34.5),.16,m); tige(M,Q(x,2,34),Q(x*.35,4,52),.45,m)
        for y in (0,15): tige(M,Q(-8,y,33.5),Q(8,y,33.5),.6,m); tige(M,Q(-8,y,12),Q(8,y,12),.45,m)
        for k in range(9): tige(M,Q(-2.8,-44+k*8,34),Q(2.8,-44+k*8,34),.3,m)
        tige(M,Q(0,-22,33),Q(0,-22,31),1.5,'st_blanc'); [tige(M,Q(x,-22,31),Q(x,-22,17),.05,'noir') for x in (-1,1)]; tige(M,Q(0,17,34.6),Q(0,23,34.6),2.6,m)
    grue(52,4,'grue'); grue(92,4,'cont1'); grue(136,4,'grue')
    def navire():
        p,t=at(PONT[1]); r=(t[1],-t[0]); M=ch.setdefault('fond',Mesh()); Q=lambda l,d,z:(p[0]+r[0]*l+t[0]*d,p[1]+r[1]*l+t[1]*d,z); l0,l1,c,w=34,158,-17.,12.
        se=[(l0,0.,.2),(l0+5,.45,.75),(l0+16,.9,1.),(l0+30,1.,1.),(l1-14,1.,1.),(l1-3,.9,.95),(l1,.8,.9)]
        for (a0,b0,h0),(a1,b1,h1) in zip(se,se[1:]):
            for sg in (1,-1):
                for z0,z1,k0,k1,m in ((MER-1,-.6,.72,.9,'coque_r'),(-.6,9.,.9,1.,'coque')):
                    up=lambda a:2.5*max(0,1-(a-l0)/22); e=[Q(a0,c+sg*w*b0*k0,z0),Q(a1,c+sg*w*b1*k0,z0),Q(a1,c+sg*w*b1*k1,z1+(up(a1) if z1>0 else 0)),Q(a0,c+sg*w*b0*k1,z1+(up(a0) if z1>0 else 0))]; M.quad(*(e if sg<0 else e[::-1]),m)
            M.quad(Q(a0,c-w*b0,8.3),Q(a1,c-w*b1,8.3),Q(a1,c+w*b1,8.3),Q(a0,c+w*b0,8.3),'cont5')
        e=[Q(l1,c-w*.8,MER-1),Q(l1,c+w*.8,MER-1),Q(l1,c+w*.8,9),Q(l1,c-w*.8,9)]; M.quad(*e,'coque')
        q=lambda l,d,z:Q(d,l,z)
        for a_ in np.arange(l0+24,l1-26,12.6):
            for j in range(9): [cont(M,q,c-11.1+j*2.47,a_,8.4+k*2.6,f'cont{rnd.choice((0,1,2,3,4,5,1,0))}',-1,False) for k in range(rnd.randint(2,5))]
        def bloc(a0,a1,b0,b1,z0,z1,m):
            for e in ((Q(a0,b0,z0),Q(a0,b1,z0),Q(a0,b1,z1),Q(a0,b0,z1)),(Q(a1,b1,z0),Q(a1,b0,z0),Q(a1,b0,z1),Q(a1,b1,z1)),(Q(a0,b1,z0),Q(a1,b1,z0),Q(a1,b1,z1),Q(a0,b1,z1)),(Q(a1,b0,z0),Q(a0,b0,z0),Q(a0,b0,z1),Q(a1,b0,z1)),(Q(a0,b0,z1),Q(a0,b1,z1),Q(a1,b1,z1),Q(a1,b0,z1))): M.quad(*e[::-1],m)
        bloc(l1-22,l1-9,c-10,c+10,8.3,25,'st_blanc'); bloc(l1-23,l1-11,c-12,c+12,25,28,'st_blanc'); bloc(l1-23.1,l1-22.9,c-11.5,c+11.5,26,27.4,'noir'); bloc(l1-8,l1-4,c-3,c+3,8.3,31,'coque_r')
        for z in np.arange(10,24.5,2.7): bloc(l1-22.1,l1-21.9,c-9,c+9,z,z+.9,'noir')
    navire()
    def voilier(d,l,L,cap):
        M=ch.setdefault('fond',Mesh()); x,y=F_(d,l); ca,sa=math.cos(cap),math.sin(cap); Q=lambda u,v,z:(x+ca*u-sa*v,y+sa*u+ca*v,z); m=rnd.choice(('st_blanc','st_blanc','coque','coque_r')); W=L*.15; se=[(-L*.5,.6),(-L*.25,.95),(0,1.),(L*.25,.78),(L*.42,.35),(L*.5,.02)]; zb,zh=MER-.2,MER+L*.1
        for (u0,b0),(u1,b1) in zip(se,se[1:]):
            for sg in (1,-1): e=[Q(u0,sg*W*b0*.7,zb),Q(u1,sg*W*b1*.7,zb),Q(u1,sg*W*b1,zh),Q(u0,sg*W*b0,zh)]; M.quad(*(e if sg<0 else e[::-1]),m)
            M.quad(Q(u0,-W*b0,zh),Q(u1,-W*b1,zh),Q(u1,W*b1,zh),Q(u0,W*b0,zh),'bois_m')
        M.quad(Q(-L*.5,W*.42,zb),Q(-L*.5,-W*.42,zb),Q(-L*.5,-W*.6,zh),Q(-L*.5,W*.6,zh),m); h=zh+L*.055
        for e in ((Q(-L*.15,-W*.5,zh),Q(L*.18,-W*.4,zh),Q(L*.1,-W*.35,h),Q(-L*.15,-W*.45,h)),(Q(L*.18,W*.4,zh),Q(-L*.15,W*.5,zh),Q(-L*.15,W*.45,h),Q(L*.1,W*.35,h)),(Q(L*.18,-W*.4,zh),Q(L*.18,W*.4,zh),Q(L*.1,W*.35,h),Q(L*.1,-W*.35,h)),(Q(-L*.15,-W*.45,h),Q(L*.1,-W*.35,h),Q(L*.1,W*.35,h),Q(-L*.15,W*.45,h))): M.quad(*e,'st_blanc')
        tige(M,Q(L*.08,0,zh),Q(L*.08,0,zh+L*1.25),.06,'metal'); tige(M,Q(L*.08,0,zh+1.3),Q(-L*.36,0,zh+1.2),.09,'st_blanc'); tige(M,Q(L*.08,0,zh+L*1.22),Q(L*.49,0,zh),.014,'metal'); tige(M,Q(L*.08,0,zh+L*1.22),Q(-L*.49,0,zh),.014,'metal')
    for l in (-52,-86):                                                     # pontons
        A0,A1=F_(-demi+6,l),F_(demi-22,l); n=12
        for k in range(n): x=[(A0[0]+(A1[0]-A0[0])*j/n,A0[1]+(A1[1]-A0[1])*j/n) for j in (k,k+1)]; e=[(x[0][0]+rc[0]*v,x[0][1]+rc[1]*v) for v in (-1.1,1.1)]+[(x[1][0]+rc[0]*v,x[1][1]+rc[1]*v) for v in (1.1,-1.1)]; bas.quad(*[(q[0],q[1],MER+.45) for q in e][::-1],'bois_c')
        for d in np.arange(-demi+14,demi-26,5.6):
            for sg in (1,-1):
                if rnd.random()<.8: voilier(d+rnd.uniform(-.4,.4),l+sg*8.2,rnd.uniform(9,13),math.atan2(rc[1],rc[0])+(0 if sg>0 else math.pi))
    # collines de l'autre rive et phare
    for i in range(46):
        an=lambda k:math.radians(-62+k*3.6); h=lambda k:14+34*abs(math.sin(k*.41+1))*abs(math.sin(k*.17+.4))+9*math.sin(k*1.7); D=820.
        q=lambda k,R_,z:(260+math.cos(an(k))*R_,60+math.sin(an(k))*R_,z); bas.quad(q(i+1,D,MER-1),q(i,D,MER-1),q(i,D+60,h(i)),q(i+1,D+60,h(i+1)),'colline')
    x,y=at(a['C']+30,150)[0][:2]; n=16
    for z0,z1,r0,r1,m in ((MER-2,1.5,9,8,'pt_gris'),(1.5,8,2.6,2.4,'st_blanc'),(8,13,2.4,2.2,'st_rouge'),(13,18,2.2,2.,'st_blanc'),(18,23,2.,1.8,'st_rouge'),(23,23.4,2.7,2.7,'st_blanc'),(23.4,25.6,1.3,1.3,'st_lum'),(25.6,27,1.6,.1,'st_rouge')):
        for i in range(n): c=[(math.cos(2*math.pi*j/n),math.sin(2*math.pi*j/n)) for j in (i,i+1)]; bas.quad((x+c[0][0]*r0,y+c[0][1]*r0,z0),(x+c[1][0]*r0,y+c[1][1]*r0,z0),(x+c[1][0]*r1,y+c[1][1]*r1,z1),(x+c[0][0]*r1,y+c[0][1]*r1,z1),m); m=='pt_gris' and bas.quad((x,y,z1),(x+c[0][0]*r1,y+c[0][1]*r1,z1),(x+c[1][0]*r1,y+c[1][1]*r1,z1),(x,y,z1),m)
    # ---------------------------------------------------------------- portiques au-dessus de la route
    def portique(s,panneaux,depart=False):
        M=C(s); m='st_rouge' if depart else 'metal'; L=12.9
        for l in (-L,L): pave(M,s,l-.22,l+.22,-.22,.22,-.1,7.4,m)
        for z in (6.2,7.2): pave(M,s,-L,L,-.12,.12,z,z+.16,m,True,True)
        p,t=at(s); r=(t[1],-t[0]); Q=lambda l,z:(p[0]+r[0]*l,p[1]+r[1]*l,p[2]+z)
        for i in range(20): x0,x1=-L+i*2*L/20,-L+(i+1)*2*L/20; tige(M,Q(x0,6.3 if i%2 else 7.25),Q(x1,7.25 if i%2 else 6.3),.05,m)
        for l,w,h,tx,fond in panneaux:
            pave(M,s,l-w/2,l+w/2,-.34,-.2,5.55,5.55+h,fond,True,True); pave(M,s,l-w/2+.07,l+w/2-.07,-.345,-.33,5.62,5.48+h,'st_blanc' if not depart else fond,True,True); pave(M,s,l-w/2+.12,l+w/2-.12,-.35,-.335,5.67,5.43+h,fond,True,True)
            for i,x in enumerate(tx): texte(x,.62 if len(tx)>1 else .95,s,l,5.55+h*(1-(i+.5)/len(tx)),-.37,'lettre',w-.7)
    portique(8,[(0,15,1.9,('CARAMBOLAGE',),'st_rouge')],True); portique(395,[(5.4,7.4,1.9,('QUAI EST','PORT'),'bleu_sig')]); portique(905,[(5.4,7.4,1.9,('PONT DU LARGE','TERMINAL'),'bleu_sig')]); portique(1500,[(5.4,7.4,1.9,('VIEILLE VILLE',),'bleu_sig')]); portique(1760,[(5.4,7.4,1.9,('TUNNEL DU FORT','CENTRE'),'bleu_sig')]); portique(2300,[(5.4,7.4,1.9,('GRAND BOULEVARD',),'bleu_sig')])
    # ---------------------------------------------------------------- mobilier
    PO=[]
    def pr(t,s_,l,rot=0,**k): PO.append((s_,l,t)); p,tg=at(s_,l); a_=math.atan2(tg[0],-tg[1]) if l>0 else math.atan2(-tg[0],tg[1]); LV['props'].append(dict(t=t,x=round(p[0],3),y=round(p[1],3),r=round((a_+rot+math.pi)%(2*math.pi)-math.pi,3),z=round(p[2]+k.pop('h',.15),3),**k))
    zone=lambda s,sg:next((k for x,y,k in (DROITE if sg>0 else GAUCHE) if x<=s<y),'rue'); libre=lambda s,sg:not any(g==sg and j-1.5<s<j+14.5 for g,j in IMP)
    for sg in (1,-1):
        for s in np.arange(14 if sg>0 else 28,LONG-8,28.):
            k=zone(s,sg)
            if k in('rue','quai'): pr('lamp',s,sg*11.9)
            elif k in('mur','pont'): pr('lamp',s,sg*(12.6 if k=='mur' else 12.25),h=0. if k=='mur' else -.02,fixe=1)
        for s in np.arange(9,LONG-6,13.):
            if zone(s,sg) in('rue','quai') and libre(s,sg) and not(2060<s<2300 and sg<0) and rnd.random()<(.62 if s<500 or 600<s<1000 or s>2300 else .3): pr('tree',s+rnd.uniform(-1,1),sg*13.1,rnd.uniform(0,6.28),s=round(rnd.uniform(.82,1.2),2))
        for s in np.arange(22,LONG-10,26.):
            if zone(s,sg) in('rue','quai') and libre(s,sg):
                u=rnd.random(); t=rnd.choice(['bench','bench','bin','bin','morris','mailbox','cabinet','bike','bike','panneau']); pr(t,s+rnd.uniform(-3,3),sg*(14.3 if t in('bench','bin') else 12.1 if t in('mailbox','cabinet','panneau') else 12.9))
        for s in np.arange(17,LONG-10,24.):
            pr('plaque',s+rnd.uniform(-7,7),rnd.choice([-5.4,5.6,1.9,-8.6,8.9])+rnd.uniform(-.3,.3),rnd.random()*6,h=.006); zone(s,sg) in('rue','quai') and pr('avaloir',s+3,sg*10.72,h=.006)
    for s in (330,1180+470,2120): pr('shelter',s,13.6,math.pi)
    rg_=random.Random(77)                                                   # voitures garées sur le trottoir, entre les arbres et les lampadaires
    for sg in (1,-1):
        s=12.
        while s<LONG-12:
            if all(zone((s+d)%LONG,sg)=='rue' for d in (-34,-15,-3,3,15,34)) and libre(s-2,sg) and libre(s+3,sg) and all(l*sg<0 or abs(l)>13.5 or abs(l)<11 or abs(q-s)>3. for q,l,_ in PO) and all(abs(q-s)>5. for q,l,t in PO if l*sg>0 and t=='shelter') and rg_.random()<.62:
                pr('gare%d'%rg_.choice((0,0,1,1,2,2,3,3,4,5)),s,sg*(12.42+rg_.uniform(-.06,.06)),(math.pi if rg_.random()<.8 else 0)+rg_.uniform(-.025,.025)); s+=5.6
            else: s+=1.3
    # ----------------------------------------------------------------
    for k,m in ch.items(): m.f and m.make('ville_'+k,MATS)
    for k,m in sol.items(): m.f and m.make('sol_'+k,MATS)
    mq.make('marques',MATS); ta.make('taches',MATS); par={}
    for s,size,c,rz,m,mw in TXT:
        o=text(s,size,c,rz,m,maxw=mw); i=int(np.argmin((XY[:,0]-c[0])**2+(XY[:,1]-c[1])**2)); par.setdefault('t%02d'%(i*P_.PAS/LONG*NTR/2),[]).append(o)
    for k,l in par.items():
        bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in l]; bpy.context.view_layer.objects.active=l[0]; len(l)>1 and bpy.ops.object.join(); bpy.context.object.name='ens_'+k
    LV['props']=[p for p in LV['props'] if p['t']!='parasol']
    json.dump(dict(props=LV['props'],pas=P_.PAS,long=LONG,pts=[[round(float(x),3),round(float(y),3),round(float(h),3)] for (x,y),h in zip(P_.XY,P_.Z)],gauche=[[round(x,1),round(y,1),k] for x,y,k in GAUCHE],droite=[[round(x,1),round(y,1),k] for x,y,k in DROITE],murs=MURS,tunnel=[round(v,1) for v in TUNNEL],pont=[round(v,1) for v in PONT],mer=MER),open('../out/circuit_lv.json','w'))
    os.makedirs(BL,exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=FICHIER,compress=True); n={o.name:sum(len(p.vertices)-2 for p in o.data.polygons) for o in bpy.data.objects if o.type=='MESH'}; import collections
    print('OK',n,'total',sum(n.values()),'textes',len(TXT),collections.Counter(p['t'] for p in LV['props']))
if _m=='build': bpy.ops.wm.read_factory_settings(use_empty=True); construire()
else:
    bpy.ops.wm.open_mainfile(filepath=FICHIER); sc=bpy.context.scene
if _m=='preview':
    setup_light(); w=bpy.data.meshes.new('eau'); w.from_pydata([(-3000,-3000,MER),(3000,-3000,MER),(3000,3000,MER),(-3000,3000,MER)],[],[(0,1,2,3)]); wm=bpy.data.materials.new('eau'); wm.use_nodes=True; b=wm.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(.02,.06,.07,1); b.inputs['Roughness'].default_value=.12; w.materials.append(wm); sc.collection.objects.link(bpy.data.objects.new('eau',w))
    sc.cycles.samples=12; sc.render.resolution_x=int(os.environ.get('W',960)); sc.render.resolution_y=int(os.environ.get('W',960))*9//16; sc.view_settings.view_transform='AgX'
    for q in sys.argv[2:]:                                                  # sortie:s,l,h:s,l,h (repère de la piste) ou @x,y,z
        out,a_,b_=q.split(':'); pt=lambda v:(lambda w:Vector(w) if v[0]=='@' else Vector(at(w[0],w[1])[0])+Vector((0,0,w[2])))([float(k) for k in v.strip('@').split(',')]); c=bpy.data.cameras.new('c'); c.lens=24; c.clip_end=3000; o=bpy.data.objects.new('c',c); sc.collection.objects.link(o); sc.camera=o; o.location=pt(a_); o.rotation_euler=(pt(b_)-pt(a_)).to_track_quat('-Z','Y').to_euler(); sc.render.filepath=os.path.abspath(f'../out/{out}.png'); bpy.ops.render.render(write_still=True)

if _m=='bake':
    # lumière par sommet : ciel, rebonds et lampes ; le soleil direct est retiré, le jeu le calcule en temps réel
    sc.cycles.samples=int(os.environ.get('SPP',24)); setup_light(); sc.cycles.use_denoising=False; sc.cycles.diffuse_bounces=4; sc.cycles.max_bounces=4; sc.cycles.caustics_reflective=False; sc.render.bake.use_pass_color=False; sc.render.bake.target='VERTEX_COLORS'
    noms=[o.name for o in bpy.data.objects if o.type=='MESH' and any(o.name.startswith(q) for q in sys.argv[2].split(','))]; bgs=sc.world.node_tree.nodes['Background'].inputs[1]; em={m:m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'] for m in bpy.data.materials if m.use_nodes}; val={m:v.default_value for m,v in em.items()}; ciel=bgs.default_value
    if len(sys.argv)>3: i,k=[int(v) for v in sys.argv[3].split('/')]; noms=sorted(noms,key=lambda n:-len(bpy.data.objects[n].data.loops))[i::k]
    def cuit(direct,ind): bpy.ops.object.bake(type='DIFFUSE',pass_filter=set((['DIRECT'] if direct else [])+(['INDIRECT'] if ind else [])),target='VERTEX_COLORS',use_clear=True)
    for nm in noms:
        o=bpy.data.objects[nm]
        for q in ('marques','taches'): bpy.data.objects[q].hide_render=q!=nm
        bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active=o; o.select_set(True); me=o.data; ca=me.color_attributes.new('L','FLOAT_COLOR','CORNER'); me.color_attributes.active_color=ca; n=len(me.loops)
        def lire(): a=np.zeros(n*4,'f4'); ca.data.foreach_get('color',a); return a.reshape(-1,4)[:,:3].copy()
        cuit(True,True); t=lire(); bgs.default_value=0; [setattr(v,'default_value',0) for v in em.values()]; cuit(True,False); q=lire(); bgs.default_value=ciel; [setattr(v,'default_value',val[m]) for m,v in em.items()]; a=np.clip(t-q,0,3)
        co=np.zeros(len(me.vertices)*3,'f4'); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); li=np.zeros(n,'i4'); me.loops.foreach_get('vertex_index',li); nr=np.zeros(len(me.polygons)*3,'f4'); me.polygons.foreach_get('normal',nr); nr=nr.reshape(-1,3); lt=np.zeros(len(me.polygons),'i4'); me.polygons.foreach_get('loop_total',lt); pn=np.repeat(nr,lt,0)
        key=np.round(np.hstack([co[li]*20,pn*4])).astype('i4'); _,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.ravel(); cnt=np.bincount(inv); a=np.stack([np.bincount(inv,a[:,i])/cnt for i in range(3)],1)[inv]
        np.save(f'../out/w_{nm}.npy',a.astype('f4')); print('OK',nm,n,'moy',a.mean(0).round(3),flush=True)
