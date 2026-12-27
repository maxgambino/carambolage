"""Transfère les déplacements des crash-tests (ecrase.py) aux modèles du jeu, en attributs de sommets _CF _CR _CL _CD _CT (octets signés).
usage : froisse.py [véhicules]  (réécrit web/assets/<n>.glb ; relançable)"""
import json,struct,sys,os,numpy as np
from scipy.spatial import cKDTree
ICI=os.path.dirname(os.path.abspath(__file__)); A=os.path.join(ICI,'../web/assets')
ECH={'av':1.2,'ar':1.2,'co':1.,'to':.8}   # mètres pour 127
NOMS=('_CF','_CR','_CL','_CD','_CT')
def mat(n):
    m=np.eye(4)
    if 'matrix' in n: return np.array(n['matrix']).reshape(4,4).T
    if 'rotation' in n:
        x,y,z,w=n['rotation']; m[:3,:3]=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]
    if 'scale' in n: m[:3,:3]=m[:3,:3]@np.diag(n['scale'])
    if 'translation' in n: m[:3,3]=n['translation']
    return m
for nom in sys.argv[1:] or 'sedan taxi coupe hatch suv van bus truck tanker'.split():
    f=f'{A}/{nom}.glb'; b=open(f,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); q=20+n; m=struct.unpack('<I',b[q:q+4])[0]; B=bytearray(b[q+8:q+8+m])
    neuf=j.get('extras',{}).get('nu')
    if neuf:   # déjà traité : on repart du modèle nu
        j['bufferViews']=j['bufferViews'][:neuf[0]]; j['accessors']=j['accessors'][:neuf[1]]; B=B[:neuf[2]]
        for me in j['meshes']:
            for p in me['primitives']:
                for k in NOMS: p['attributes'].pop(k,None)
    while len(B)%4: B.append(0)
    j.setdefault('extras',{})['nu']=[len(j['bufferViews']),len(j['accessors']),len(B)]
    S={}
    for s in ECH:
        z=np.load(f'{ICI}/../out/ecrase/{nom}_{s}.npz'); S[s]=(cKDTree(z['R']),z['D'])
    def champ(s,P,mou=False):   # mou : organes internes, déplacés en bloc sans les plis de la peau
        t,D=S[s]; d,i=t.query(P,k=90 if mou else 6); w=1/(d+(.2 if mou else .012))**2; w/=w.sum(1,keepdims=True); return (D[i]*w[...,None]).sum(1)
    monde=[None]*len(j['nodes'])
    def descend(i,M):
        monde[i]=M@mat(j['nodes'][i])
        for c in j['nodes'][i].get('children',[]): descend(c,monde[i])
    for r in j['scenes'][j.get('scene',0)]['nodes']: descend(r,np.eye(4))
    tot=0; roues={i for i,nd in enumerate(j['nodes']) if nd.get('name','').startswith('wheel')}
    def enfants(i):
        for c in j['nodes'][i].get('children',[]): yield c; yield from enfants(c)
    for i in list(roues): roues|=set(enfants(i))
    for i,nd in enumerate(j['nodes']):
        if 'mesh' not in nd or i in roues: continue
        for p in j['meshes'][nd['mesh']]['primitives']:
            a=j['accessors'][p['attributes']['POSITION']]; v=j['bufferViews'][a['bufferView']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); X=np.frombuffer(bytes(B[o:o+a['count']*12]),'<f4').reshape(-1,3).astype('f8'); M=monde[i]; W=X@M[:3,:3].T+M[:3,3]
            P=np.c_[W[:,0],-W[:,2],W[:,1]]; Q=P*[-1,1,1]   # glTF -> Blender ; miroir pour l'autre flanc
            # le modèle a l'avant en -z (glTF) = +y (Blender) ; 'co' pousse depuis +x
            mou=nd.get('name','').startswith('chassis'); dr=champ('co',P,mou); ga=champ('co',Q,mou)*[-1,1,1]
            for k,D,e in zip(NOMS,(champ('av',P,mou),champ('ar',P,mou),ga,dr,champ('to',P,mou)),('av','ar','co','co','to')):
                G=np.c_[D[:,0],D[:,2],-D[:,1]]; E=np.zeros((len(G),4),'i1'); E[:,:3]=np.clip(np.round(G/ECH[e]*127),-127,127); off=len(B); B+=E.tobytes(); tot+=len(E)*4
                j['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(E)*4,'byteStride':4,'target':34962}); j['accessors'].append({'bufferView':len(j['bufferViews'])-1,'componentType':5120,'count':len(E),'type':'VEC3'}); p['attributes'][k]=len(j['accessors'])-1
    j['buffers'][0]['byteLength']=len(B); J=json.dumps(j,separators=(',',':')).encode(); J+=b' '*(-len(J)%4); T=12+8+len(J)+8+len(B); open(f,'wb').write(struct.pack('<III',0x46546C67,2,T)+struct.pack('<II',len(J),0x4E4F534A)+J+struct.pack('<II',len(B),0x004E4942)+B); print('OK',nom,T//1024,'Ko dont',tot//1024)
