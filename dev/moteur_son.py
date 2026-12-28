"""Sons du moteur de course -> web/assets/son/{moteur,lache,rapport,petard,decharge}*.mp3
usage : moteur_son.py <dossier des sources> ; il contient gear/ (Some sounds, Ziph, CC0), ir/ (engine-sim, MIT), esc/ (clips CC0) et fx/ (Gunshots, Steam release, CC0)
Chaque boucle superpose deux couches au même régime :
 1. les explosions d'un V8 : une bouffée d'échappement par cylindre, jamais deux fois la même, passée dans une réponse d'échappement réelle ;
 2. un vrai moteur enregistré, ramené à la hauteur voulue."""
import numpy as np, sys, os, subprocess, json
from scipy.signal import butter, sosfilt, sosfiltfilt, resample, fftconvolve
SR=44100; SRC=sys.argv[1]; OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../web/assets/son'); rng=np.random.default_rng(8)
def lire(n,a=0,b=None): return (x:=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f'{SRC}/{n}','-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout,'<f4').astype('f8'))[int(a*SR):int(b*SR) if b else None]
def filtre(x,lo=None,hi=None,o=2):
    if lo: x=sosfilt(butter(o,lo,'hp',fs=SR,output='sos'),x)
    if hi: x=sosfilt(butter(o,hi,'lp',fs=SR,output='sos'),x)
    return x
def tour(X,f):   # filtre circulaire, pour rester parfaitement périodique
    F=np.fft.rfft(X); return np.fft.irfft(F*f(np.fft.rfftfreq(len(X),1/SR)),len(X))
norme=lambda x: x/np.sqrt((x*x).mean())
def oreille(x):  # niveau perçu (pondération A)
    F=abs(np.fft.rfft(x))**2; f=np.fft.rfftfreq(len(x),1/SR)+1e-9; A=(12194**2*f**4)/((f*f+20.6**2)*np.sqrt((f*f+107.7**2)*(f*f+737.9**2))*(f*f+12194**2)); return np.sqrt((F*A*A).sum()/len(x))/np.sqrt(len(x))
def ecrire(n,x,k): p=f'{OUT}/{n}.mp3'; subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar',str(SR),'-ac','1','-i','-','-b:a',f'{k}k',p],input=(np.clip(x,-1,1)*32767).astype('<i2').tobytes(),check=True); return os.path.getsize(p)//1024
IR=[lire('ir/'+n) for n in ('smooth_39.wav','minimal_muffling_02.wav','mild_exhaust.wav')]; IR=[x/np.sqrt((x*x).sum()) for x in IR]
# ordre d'allumage d'un V8 à vilebrequin croisé : les deux rangées ne respirent pas au même rythme, d'où le grondement
BANC=[0,1,1,0,1,0,0,1]; FORCE=np.array([1,.86,.97,.82,1.04,.9,.84,.98])
def v8(tr,L,charge):
    n=L*2; cyc=L/round(L/SR*tr/120); nb=round(L/cyc)*8; b=[np.zeros(L),np.zeros(L)]; T=np.arange(int(.03*SR))/SR; dur=.0105*(2600/(tr+1200))**.55+.0011
    for i in range(nb):
        g=FORCE[i%8]*(1+rng.normal(0,.05 if charge else .16)); t=(i+rng.normal(0,.012 if charge else .03))*cyc/8; t0=int(np.floor(t)); fr=(t-t0)/SR
        u=np.maximum(T-fr,0); p=(1-np.exp(-u/.00022))*np.exp(-u/(dur*.34))+.34*np.exp(-((u-dur*1.5)/(dur*.5))**2); br=rng.normal(0,1,len(T))*p**1.5*(.34 if charge else .16)
        np.add.at(b[BANC[i%8]],(t0+np.arange(len(T)))%L,g*(p+br))
    y=np.zeros(L)
    for k,(x,r) in enumerate(zip(b,(1.,.93))):
        d=np.gradient(x-x.mean())*7+.25*(x-x.mean()); ir=resample(IR[0],int(len(IR[0])*r)); a=np.fft.rfft(d); h=lambda q: np.fft.rfft(np.bincount(np.arange(len(q))%L,q,minlength=L)); y+=np.fft.irfft(a*(h(ir)*.8+h(IR[1])*.55*(1 if charge else .5)+h(IR[2])*.5),L)*(1 if k==0 else .9)
    return norme(y)
# vrai moteur enregistré : (fichier, fréquence d'allumage mesurée)
VRAI=[('gear/motor12.wav',57.3),('gear/motor09.wav',80.),('gear/motor11.wav',102.5),('gear/motor13.wav',131.),('gear/motor13.wav',131.),('gear/motor13.wav',131.)]
def vrai(i,tr,L):
    n,f=VRAI[i]; x=lire(n); feu=tr/15; r=feu/f; r=r/2 if r>2.4 else r; x=resample(x,int(len(x)/r)); m=int(.12*SR); x=np.tile(x,int(np.ceil((L+m)/len(x)))+1)[:L+m]; w=np.linspace(0,1,m); y=x[:L].copy(); y[:m]=y[:m]*np.sqrt(w)+x[L:L+m]*np.sqrt(1-w); return norme(y)
R=[1000,2100,3400,4800,6300,7900]; J={}; marge=int(.12*SR)
def boucle(nom,x,cible,k=80):
    x=x/oreille(x)*cible; c=.96/abs(x).max(); x=np.tanh(x*1.25)/np.tanh(1.25) if c>=1 else np.tanh(x*1.25)/1.02; q=ecrire(nom,np.r_[x[-marge:],x,x[:marge]],k); J[nom]=round(len(x)/SR,5); F=abs(np.fft.rfft(x))**2; f=np.fft.rfftfreq(len(x),1/SR); print(nom,J[nom],'s',q,'Ko niveau',round(oreille(x),3),'crête',round(abs(x).max(),2),'centre',int((F*f).sum()/F.sum()),'Hz, part >500 Hz',round(F[f>500].sum()/F.sum(),2))
for i,tr in enumerate(R):
    L=int(round(round(1.7*tr/120)*120/tr*SR)); y=v8(tr,L,True)+.62*vrai(i,tr,L); a=1800+tr*.75; boucle(f'moteur{i}',tour(y,lambda f:(f>38)*np.where(f<130,.35+.65*f/130,1)*(1+1.3*np.exp(-((f-a)/900)**2))/np.sqrt(1+(f/9500)**6)),.115+.012*i)
for i,(j,tr) in enumerate([(1,2100),(3,4400),(4,6900)]):
    L=int(round(round(1.7*tr/120)*120/tr*SR)); y=.8*v8(tr,L,False)+.8*vrai(j,tr,L); boucle(f'lache{i}',tour(y,lambda f:(f>38)*np.where(f<130,.35+.65*f/130,1)/np.sqrt(1+(f/2600)**4)),.075+.01*i,72)
# passages de rapport : le vrai levier, découpé sur son claquement, plus un coup sec dans la transmission
def coup(n,t,av=.03,ap=.26,r=1.,lo=90):
    x=lire(f'gear/gear{n}.wav',max(0,t-av),t+ap); x=resample(x,int(len(x)/r)) if r!=1 else x; x=filtre(x,lo); m=int(.006*SR); x[:m]*=np.linspace(0,1,m); q=int(.09*SR); x[-q:]*=np.linspace(1,0,q)**2; return x/abs(x).max()
def mix(d,*L):
    y=np.zeros(int(d*SR))
    for t,x,g in L: i=int(t*SR); n=min(len(x),len(y)-i); y[i:i+n]+=x[:n]*g
    return y
def net(n,y,k=80): y=y+1.5*filtre(y,1400,6500); y=np.tanh(y/abs(y).max()*2.3); print(n,ecrire(n,y/abs(y).max()*.94,k),'Ko niveau',round(oreille(y),3))
net('rapport0',mix(.42,(0,coup('07',.28),1),(.075,coup('11',.30,r=1.15),1))); net('rapport1',mix(.42,(0,coup('10',.24),1),(.08,coup('03',1.48,r=1.1),1)))
net('rapport2',mix(.42,(0,coup('06',.36),1),(.07,coup('12',.68,r=1.2),.9))); net('rapport3',mix(.42,(0,coup('01',.16),1),(.085,coup('08',.86,r=1.1),1)))
net('main',filtre(lire('gear/handbrake.wav'),110))
# pétarades au lâcher de gaz : détonations réelles passées dans l'échappement
P=lire('fx/pistol.wav'); W=lire('fx/powder.wav'); d=lambda x: x[max(0,int(np.argmax(abs(x)>.3*abs(x).max()))-60):][:int(.22*SR)].copy()
def pop(x,r,g): x=resample(d(x),int(.22*SR/r)); y=fftconvolve(x,IR[0]); y=np.r_[y,np.zeros(SR)][:int(.3*SR)]; x=np.r_[filtre(x,None,2600),np.zeros(SR)][:int(.3*SR)]; y=filtre(y/abs(y).max()+.4*x/abs(x).max(),60,5200); m=int(.15*SR); y[-m:]*=np.linspace(1,0,m); return y/abs(y).max()*g
net('petard0',mix(.5,(0,pop(P,.62,1),1),(.075,pop(W,.8,.6),1),(.16,pop(P,.75,.45),1))); net('petard1',mix(.6,(0,pop(W,.7,1),1),(.11,pop(P,.55,.8),1),(.19,pop(W,.9,.5),1),(.27,pop(P,.8,.35),1)))
# soupape de décharge du turbo
s=filtre(lire('fx/steam3.wav'),500); i=int(np.argmax(abs(s)>.35*abs(s).max())); s=s[i:i+int(.5*SR)]; s=s*np.exp(-np.arange(len(s))/SR*6.5); m=int(.008*SR); s[:m]*=np.linspace(0,1,m); net('decharge',mix(.5,(0,s/abs(s).max(),1)),72)
print(json.dumps(J))
