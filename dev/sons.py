"""Mixe les bruitages du jeu à partir de vrais enregistrements libres (CC0) -> web/assets/son/*.mp3
usage : sons.py <dossier des sources converties en wav 44,1 kHz mono> ; origine de chaque son : web/assets/son/CREDITS.md"""
import numpy as np, sys, os, glob, subprocess, wave
from scipy.signal import butter, sosfilt, resample
SR=44100; SRC=sys.argv[1]; OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../web/assets/son'); os.makedirs(OUT,exist_ok=True); rng=np.random.default_rng(4)
def lire(n,a=0,b=None,rate=1.,g=1.,lo=None,hi=None,fi=.004,fo=.05):
    """extrait [a,b] en secondes, joué à la vitesse rate, filtré, normalisé"""
    f=glob.glob(f'{SRC}/**/{n}*.wav',recursive=True); assert f,n; f=sorted(f)[0]; w=wave.open(f); x=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype('f8')/32768; x=x[int(a*SR):int(b*SR) if b else None]
    if rate!=1: x=resample(x,int(len(x)/rate))
    if lo: x=sosfilt(butter(2,lo,'hp',fs=SR,output='sos'),x)
    if hi: x=sosfilt(butter(2,hi,'lp',fs=SR,output='sos'),x)
    n1,n2=int(fi*SR),int(min(fo,len(x)/SR/2)*SR); x[:n1]*=np.linspace(0,1,n1); x[-n2:]*=np.linspace(1,0,n2)**2; return x/max(abs(x).max(),1e-6)*g
def mix(d,*L):
    y=np.zeros(int(d*SR))
    for t,x in L: i=int(t*SR); n=min(len(x),len(y)-i); y[i:i+n]+=x[:n]
    return y
def ecrire(n,x,sat=1.4,k=80,pic=.92,fo=.15):
    x=np.tanh(x/np.abs(x).max()*sat); x*=pic/np.abs(x).max()
    if fo: m=int(fo*SR); x[-m:]*=np.linspace(1,0,m)
    p=f'{OUT}/{n}.mp3'; r=subprocess.run(['ffmpeg','-v','error','-y','-f','s16le','-ar',str(SR),'-ac','1','-i','-','-b:a',f'{k}k',p],input=(x*32767).astype('<i2').tobytes()); print(n,round(len(x)/SR,2),'s',os.path.getsize(p)//1024,'Ko',r.returncode or '')
def boucle(n,x,f=.35,marge=.12,**k):
    """raccord fondu, puis marges périodiques : le lecteur boucle entre marge et marge + durée"""
    m=int(f*SR); w=np.linspace(0,1,m); y=x[:-m].copy(); y[:m]=y[:m]*np.sqrt(w)+x[-m:]*np.sqrt(1-w); q=int(marge*SR); ecrire(n,np.r_[y[-q:],y,y[:q]],fo=0,sat=k.pop('sat',.6),**k); return len(y)/SR
D={}
# explosions : claquement, déflagration grave, grondement réel (tonnerre), retombées de tôle et de verre
def explosion(n,t_a,t_n,t_b,bang,deb):
    ecrire(n,mix(4.8,(0,lire('metal-clan~explosion-fuzzy1',rate=.8,g=.95)),(0,lire(bang,rate=.62,g=.9)),(.01,lire(t_n,t_a,t_b,rate=.72,g=.85,fo=1.2)),(0,lire('muffled-di',rate=1.25,g=1.,hi=220,fo=.8)),(.02,lire('100-cc0-sf~explosion',rate=.55,g=.6)),*[(t,lire(m,rate=r_,g=g,lo=300)) for t,m,r_,g in deb]),sat=2.6,k=112,fo=.9)
explosion('boom0',1.12,'5-156999-A',5,'explosions~explosion2',[(.9,'75-cc0-bre~bfh1_metal_falling_01',.85,.16),(1.35,'100-cc0-me~metal_falling_01',.9,.13),(1.9,'75-cc0-bre~bfh1_glass_falling_02',1,.08),(2.3,'75-cc0-bre~bfh1_metal_falling_03',.8,.1)])
explosion('boom1',.75,'4-156993-A',5,'explosions~explosions4',[(.8,'100-cc0-me~metal_falling_02',.75,.13),(1.2,'75-cc0-bre~bfh1_metal_falling_02',.8,.16),(1.7,'75-cc0-bre~bfh1_rock_falling_03',.8,.12),(2.2,'75-cc0-bre~bfh1_glass_falling_01',.9,.08)])
explosion('boom2',.1,'5-156999-C',5,'explosion-~explosion_1',[(.7,'75-cc0-bre~bfh1_glass_breaking_03',.8,.1),(1.05,'75-cc0-bre~bfh1_metal_falling_05',.7,.14),(1.6,'75-cc0-bre~bfh1_metal_falling_01',.7,.13),(2.5,'100-cc0-me~metal_falling_01',.8,.08)])
ecrire('loin',mix(4.5,(0,lire('muffled-di',rate=1.1,g=1)),(.05,lire('3-144891-A',.4,5,g=.5,fo=1.5)),(0,lire('explosion-~explosion_somewhere',g=.5))),sat=1.6,k=64,fo=1)
# collisions : choc sourd, tôle pliée, casse, morceaux qui retombent
C=[('crash-coll~qubodup-crash',.8,'100-cc0-sf~slam_01','100-cc0-me~metal_sheet_03','75-cc0-bre~bfh1_breaking_01','75-cc0-bre~bfh1_metal_falling_01'),('mechanical~',.85,'100-cc0-sf~slam_06','100-cc0-me~metal_sheet_01','75-cc0-bre~bfh1_misc_07','100-cc0-me~metal_falling_01'),('crash-coll~qubodup-crash',.62,'100-cc0-sf~slam_03','100-cc0-me~metal_sheet_05','75-cc0-bre~bfh1_breaking_03','75-cc0-bre~bfh1_metal_falling_02'),('75-cc0-bre~bfh1_misc_01',.6,'100-cc0-sf~metal_12','100-cc0-me~metal_sheet_06','75-cc0-bre~bfh1_breaking_02','100-cc0-me~metal_falling_02')]
for i,(a,r,b,c,d,e) in enumerate(C): ecrire(f'crash{i}',mix(1.7,(0,lire(a,rate=r)),(0,lire(b,rate=.6,g=.8)),(0,lire('metal-impa~thud3',rate=.45,g=.9,hi=400)),(.03,lire(c,rate=.65,g=.7)),(.1,lire(c,rate=.5,g=.5)),(.07,lire(d,rate=.8,g=.5)),(.32,lire(e,rate=.85,g=.3))),sat=2.2,k=96,fo=.3)
for i,(a,b,r) in enumerate([('100-cc0-sf~metal_07','car-sound-~Car_Hood_Clos',.8),('100-cc0-sf~metal_09','75-cc0-bre~bfh1_metal_hit_03',.8),('100-cc0-sf~metal_10','car-sound-~Car_Door_Clos',.75),('100-cc0-me~metal_slam_01','75-cc0-bre~bfh1_metal_hit_02',.7)]): ecrire(f'choc{i}',mix(.9,(0,lire(a,rate=r)),(0,lire(b,rate=.8,g=.7))),k=80)
ecrire('verre0',mix(2.,(0,lire('2-112213-A',.55,2,g=1,fo=.3)),(.02,lire('3-203371-A',0,1.2,g=.5))),k=96); ecrire('verre1',mix(1.9,(0,lire('2-112213-A',2.76,4.5,fo=.3)),(0,lire('75-cc0-bre~bfh1_glass_breaking_01',g=.6))),k=96); ecrire('verre2',mix(1.6,(0,lire('4-204777-A',.55,1.75,g=1,fo=.3)),(.03,lire('3-203374-A',0,.8,g=.6)),(.4,lire('75-cc0-bre~bfh1_glass_falling_01',g=.4))),k=96)
# klaxons
for i,(f,a,b) in enumerate([('2-54086-A',1.04,1.95),('2-125520-A',1.08,3.2),('4-178402-A',.83,1.75),('5-179868-A',0,.86),('4-175855-A',.16,.62),('4-175846-A',.1,1.6)]): ecrire(f'klaxon{i}',lire(f,a,b,lo=120,fo=.08),sat=.9,k=64,fo=.06)
# boucles
D['sirene']=boucle('sirene',lire('2-70936-A',0,5,lo=200),f=.5,k=64); D['feu']=boucle('feu',mix(4.9,(0,lire('5-186924-A',0,4.9)),(0,lire('4-181563-A',0,4.9,g=.6))),k=72)
D['diesel']=boucle('diesel',lire('3-128160-A',.2,4.9),k=72); D['ralenti']=boucle('ralenti',lire('3-154758-A',.2,4.9),k=72); D['renault']=boucle('renault',lire('3-141240-A',3.9,5),f=.3,k=72)
for i in (0,3): x=lire(f'racing-car~loop_{i}',fi=.0001,fo=.0002); D[f'course{i}']=len(x)/SR; q=int(.12*SR); x=np.tile(x,3); m=D[f'course{i}']; ecrire(f'course{i}',x[int(m*SR)-q:int(2*m*SR)+q],fo=0,sat=.6,k=96)
ecrire('demarrage',lire('car-engine~generic_car_startengine',g=1),k=72,fo=.2); print('durées',{k:round(v,4) for k,v in D.items()})
D['rue']=boucle('rue',lire('gatve',0,14,lo=60),f=2.,k=64); print('rue',D['rue'])
# version 4 : tôle qui racle, se plie et retombe (sources « v4 » : 68 Workshop Sounds et 31 pings, bart, CC0)
def lisse(x,f=.25):   # niveau égalisé pour une boucle sans à-coups
    n=int(f*SR); e=np.sqrt(np.convolve(x*x,np.ones(n)/n,'same')+1e-6); return x/(e+.15*e.max())
D['racle']=boucle('racle',lisse(lire('workshop_-_dragging_metal',.4,12.6,rate=.86,lo=90))/8,f=.6,k=80); print('racle',D['racle'])
for i,(a,b,r,c) in enumerate([(3.6,5.3,.5,'100-cc0-me~metal_sheet_03'),(6.6,8.2,.44,'100-cc0-me~metal_sheet_01'),(9.2,11.4,.55,'100-cc0-me~metal_sheet_02')]):
    ecrire(f'pli{i}',mix(2.6,(0,lire('workshop_-_dragging_metal',a,b,rate=r,g=1,lo=70,hi=5200,fi=.02,fo=1.)),(0,lire(c,rate=.42,g=.7,hi=4200)),(.09,lire('workshop_-_scrapes',1.2,2.4,rate=.5,g=.4,fo=.5)),(0,lire('metal-impa~thud3',rate=.32,g=1.1,hi=260))),sat=1.8,k=88,fo=.6)
for i,L in enumerate([[('loud_clatter',.85),('metal_drop_3',.8),('jingle5',.9)],[('metal_clatter',.8),('metal_drop.',.75),('clatter.',.9)],[('tool_clatter',.8),('jingle3',.85),('metal_drop_2',.8)]]):
    ecrire(f'retombe{i}',mix(2.,*[(t,lire('workshop_-_'+n.replace('.','.w')[:-2] if n.endswith('.') else 'workshop_-_'+n,rate=r,g=g)) for (n,r),t,g in zip(L,(0,.28,.55),(1,.6,.45))]),k=72,fo=.3)
