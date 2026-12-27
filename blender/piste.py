"""Tracé du circuit, partagé par Blender (circuit.py) et par le jeu (circuit.json). x = est, y = nord, z = haut.
s = mètres depuis le départ de la boucle, l = mètres à droite de l'axe, dans le sens de la course."""
import numpy as np, math
from scipy.ndimage import gaussian_filter1d
DS=2.0; R=11.0; MER=-2.4
SOMMETS=[(-380,-250,90),(360,-265,110),(470,-30,140),(400,250,110),(60,320,140),(-170,200,100),(-350,285,75),(-470,90,110)]   # virages : x, y, rayon
NOMS='ABCDEFGH'
def _trace():
    P=[]; n=len(SOMMETS)
    for i,(x,y,r) in enumerate(SOMMETS):
        p=np.array([x,y],float); a=np.array(SOMMETS[i-1][:2],float)-p; b=np.array(SOMMETS[(i+1)%n][:2],float)-p; a/=np.linalg.norm(a); b/=np.linalg.norm(b)
        th=math.acos(np.clip(a@b,-1,1)); t=r/math.tan(th/2); c=p+(a+b)/np.linalg.norm(a+b)*r/math.sin(th/2); u,v=p+a*t-c,p+b*t-c; k=max(6,int(r*(math.pi-th)/2)); w=math.pi-th
        for j in range(k+1): f=j/k; P.append(c+(u*math.sin((1-f)*w)+v*math.sin(f*w))/math.sin(w))
    P=np.array(P+[P[0]])
    for it in range(3):                                                  # pas constant, puis raccords progressifs entre droites et arcs
        s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; N=int(round(s[-1]/DS)); q=np.arange(N)*s[-1]/N; X=np.c_[np.interp(q,s,P[:,0]),np.interp(q,s,P[:,1])]
        if it==0: X=gaussian_filter1d(X,9/DS,axis=0,mode='wrap')
        P=np.vstack([X,X[:1]])
    return X,s[-1]
XY,LONG=_trace(); N=len(XY); PAS=LONG/N; S=np.arange(N)*PAS
# départ de la boucle : milieu de la première moitié du boulevard
_d=int(np.argmin(np.hypot(XY[:,0]+150,XY[:,1]+255))); XY=np.roll(XY,-_d,axis=0)
T=np.roll(XY,-1,0)-np.roll(XY,1,0); T/=np.linalg.norm(T,axis=1)[:,None]
CAP=np.unwrap(np.arctan2(T[:,1],T[:,0])); COURBE=gaussian_filter1d((np.roll(CAP,-1)-np.roll(CAP,1)+math.pi)%(2*math.pi)-math.pi,2,mode='wrap')/(2*PAS)   # + = à gauche
ANC={k:float(S[np.argmin(np.hypot(XY[:,0]-x,XY[:,1]-y))]) for k,(x,y,_) in zip(NOMS,SOMMETS)}
A_=ANC
PONT=(A_['D']+92,A_['E']-72); TUNNEL=(A_['G']+58,A_['H']+42)
def _lisse(t): t=np.clip(t,0,1); return t*t*(3-2*t)
HP,LP=7.0,118.0                                                         # hauteur du tablier, longueur des rampes
Z=HP*np.minimum(_lisse((S-(PONT[0]-LP+30))/LP),_lisse(((PONT[1]+LP-30)-S)/LP))
def at(s,l=0.):
    """point du circuit : (x,y,z), tangente (tx,ty)"""
    f=(s%LONG)/PAS; i=int(f)%N; j=(i+1)%N; f-=int(f); x,y=XY[i]*(1-f)+XY[j]*f; t=T[i]*(1-f)+T[j]*f; t=t/np.hypot(*t); return (x+t[1]*l,y-t[0]*l,Z[i]*(1-f)+Z[j]*f),(float(t[0]),float(t[1]))
def courbe(s): return float(np.interp(s%LONG,S,COURBE))
# bords : rue = trottoir puis façades, quai = trottoir puis parapet sur la mer, mur = glissière béton, pont, tunnel
MURS={'rue':15.6,'quai':15.6,'mur':11.35,'pont':11.35,'tunnel':11.8}
def _bords():
    a=A_; L=LONG; t0,t1=TUNNEL; p0,p1=PONT
    g=[(0,a['D']-55,'rue'),(a['D']-55,p0,'mur'),(p0,p1,'pont'),(p1,a['F']-8,'mur'),(a['F']-8,t0,'rue'),(t0,t1,'tunnel'),(t1,L,'rue')]
    d=[(0,a['B']-70,'rue'),(a['B']-70,a['B']+62,'mur'),(a['B']+62,a['D']+20,'quai'),(a['D']+20,p0,'mur'),(p0,p1,'pont'),(p1,a['F']-30,'mur'),(a['F']-30,a['G']-62,'rue'),(a['G']-62,t0,'mur'),(t0,t1,'tunnel'),(t1,a['A']-60,'rue'),(a['A']-60,a['A']+62,'mur'),(a['A']+62,L,'rue')]
    return g,d
GAUCHE,DROITE=_bords()
if __name__=='__main__':
    print('longueur',round(LONG),'points',N,'ancres',{k:round(v) for k,v in ANC.items()},'pont',PONT,'tunnel',TUNNEL,'rayon mini',round(1/np.abs(COURBE).max()),'pente max',round(float(np.abs(np.gradient(Z,PAS)).max()),3))
    from PIL import Image,ImageDraw
    im=Image.new('RGB',(1300,900),'white'); d=ImageDraw.Draw(im); f=lambda p:(650+p[0]*1.1,450-p[1]*1.1); col=dict(rue='#888',quai='#28f',mur='#e80',pont='#c0c',tunnel='#000')
    for i in range(N):
        s=S[i]
        for sg,Lz in ((-1,GAUCHE),(1,DROITE)):
            k=next((z for a,b,z in Lz if a<=s<b),'rue'); p,_=at(s,sg*16); q,_=at(s+PAS*1.2,sg*16); d.line([f(p),f(q)],fill=col[k],width=6)
        d.line([f(at(s)[0]),f(at(s+PAS)[0])],fill='#444',width=20)
    for k,v in ANC.items(): d.text(f(at(v,40)[0]),k+' %d'%v,fill='red')
    d.ellipse([f(at(0)[0])[0]-8,f(at(0)[0])[1]-8,f(at(0)[0])[0]+8,f(at(0)[0])[1]+8],fill='lime'); im.save('../out/piste.png')
