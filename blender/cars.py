"""Carambolage - génération des véhicules (modèles originaux, sans marque) -> GLB.
Convention Blender : avant de la voiture = +Y, haut = +Z, origine au sol au centre.
Chaque véhicule est un empty contenant : body, hood, trunk, door_L/R, bumper_F/R, glass, wheel_FL/FR/RL/RR, light_F/R...
usage : cars.py [noms...] (défaut : tous)
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector, Matrix
import numpy as np
OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../web/assets'))
bpy.ops.wm.read_factory_settings(use_empty=True)
C = bpy.context

# ---------------------------------------------------------------- matériaux
M = {}
def mat(n, col, rough=.5, metal=0., emit=None, es=1., alpha=1., coat=0.):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = es
    if alpha < 1: b.inputs['Alpha'].default_value = alpha; m.surface_render_method = 'BLENDED'
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = .04
    m.use_backface_culling = False; M[n] = m; return m
mat('paint', (.55, .03, .02), .32, .35, coat=1)
mat('paint2', (.86, .86, .84), .35, .1, coat=1)
mat('glass', (.015, .02, .022), .04, .0, alpha=.72)
mat('black', (.01, .01, .011), .3)
mat('trim', (.03, .03, .032), .38)
mat('chrome', (.75, .76, .78), .16, 1.)
mat('rim', (.62, .63, .65), .26, .62)
mat('rubber', (.02, .02, .021), .8)
mat('inner', (.035, .034, .033), .85)
mat('steel', (.32, .32, .33), .45, 1.)
mat('seat', (.075, .066, .06), .9)
mat('lamp', (.9, .92, .95), .08, .1, emit=(1, .94, .82), es=1.3)
mat('drl', (.88, .92, 1.), .1, 0, emit=(.9, .95, 1), es=.7)
mat('lens', (.022, .023, .026), .035)
mat('tlens', (.15, .003, .003), .05)
mat('white', (.7, .7, .7), .1)
mat('blue', (.01, .06, .42), .4)
mat('dark', (.1, .102, .108), .26, .6)
mat('orange', (.85, .24, .02), .4)
mat('cloth', (.13, .12, .115), .92)
mat('tail', (.42, .006, .004), .14, 0, emit=(1, .03, .01), es=.7)
mat('amber', (.8, .26, .02), .2, 0, emit=(1, .4, .02), es=.12)
mat('plate', (.82, .82, .78), .5)
mat('sign', (1, .78, .2), .4, 0, emit=(1, .72, .2), es=1.6)
mat('stripe', (.8, .05, .03), .4)

def link(o, parent=None):
    C.scene.collection.objects.link(o)
    if parent: o.parent = parent
    return o
def from_bm(bm, name, mats, parent, smooth=40):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(M[m])
    o = link(bpy.data.objects.new(name, me), parent)
    if smooth:
        for p in me.polygons: p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(smooth))
    return o
def box(bm, c, s, mi=0, bev=0., seg=1, rot=None):
    r = bmesh.ops.create_cube(bm, size=1); vs = r['verts']
    for v in vs: v.co = Vector((v.co.x*s[0], v.co.y*s[1], v.co.z*s[2]))
    fs = list({f for v in vs for f in v.link_faces})
    if bev:
        es = list({e for v in vs for e in v.link_edges})
        q = bmesh.ops.bevel(bm, geom=es, offset=bev, segments=seg, affect='EDGES', profile=.6)
        fs = [f for f in q['faces']] ; vs = q['verts']
        seen = set(vs); stack = list(vs)
        while stack:
            v = stack.pop()
            for e in v.link_edges:
                w = e.other_vert(v)
                if w not in seen: seen.add(w); stack.append(w)
        vs = list(seen); fs = list({f for v in vs for f in v.link_faces})
    if rot:
        for v in vs: v.co = rot @ v.co
    for v in vs: v.co += Vector(c)
    for f in fs: f.material_index = mi
    return vs
def cyl(bm, c, r, d, axis='X', mi=0, seg=20, r2=None):
    m = Matrix.Rotation(math.pi/2, 4, 'Y') if axis == 'X' else (Matrix.Rotation(math.pi/2, 4, 'X') if axis == 'Y' else Matrix.Identity(4))
    q = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=d, matrix=Matrix.Translation(c) @ m)
    for f in {f for v in q['verts'] for f in v.link_faces}: f.material_index = mi
    return q['verts']

# ---------------------------------------------------------------- interpolation monotone (évite les ondulations)
def curve(pts):
    xs = np.array([p[0] for p in pts], float); ys = np.array([p[1] for p in pts], float)
    h = np.diff(xs); d = np.diff(ys)/h; m = np.zeros(len(xs))
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(xs)-1):
        if d[i-1]*d[i] > 0:
            w1, w2 = 2*h[i]+h[i-1], h[i]+2*h[i-1]; m[i] = (w1+w2)/(w1/d[i-1]+w2/d[i])
    def f(x):
        x = min(max(x, xs[0]), xs[-1]); i = min(int(np.searchsorted(xs, x, side='right'))-1, len(h)-1); i = max(i, 0)
        t = (x-xs[i])/h[i]; t2, t3 = t*t, t*t*t
        return float((2*t3-3*t2+1)*ys[i]+(t3-2*t2+t)*h[i]*m[i]+(-2*t3+3*t2)*ys[i+1]+(t3-t2)*h[i]*m[i+1])
    return f

from mathutils.bvhtree import BVHTree
smooth = lambda x: (lambda t: t*t*(3-2*t))(min(1., max(0., x)))

# ---------------------------------------------------------------- texte, feux des gros gabarits
def text(s, pos, size, parent, m, name, back=False, side=0):
    """texte en volume plat, lisible depuis l'avant (défaut), l'arrière ou un flanc"""
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = s; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.resolution_u = 2; cu.space_character = 1.08
    t = bpy.data.objects.new(name+'_c', cu); C.scene.collection.objects.link(t); C.view_layer.update()
    me = bpy.data.meshes.new_from_object(t.evaluated_get(C.evaluated_depsgraph_get())); bpy.data.objects.remove(t)
    R = Matrix.Rotation(math.pi/2, 4, 'X')
    a = 0 if back else math.pi
    if side: a = math.pi/2*side
    me.transform(Matrix.Translation(pos) @ Matrix.Rotation(a, 4, 'Z') @ R); me.materials.clear(); me.materials.append(M[m])
    return link(bpy.data.objects.new(name, me), parent)
LF = ['black', 'lens', 'chrome', 'lamp', 'drl', 'amber']; LR = ['black', 'tlens', 'tail', 'amber', 'white']
def big_lamp(b, x, y, z, w, h):
    box(b, (x, y, z), (w, .05, h), 1, .025, 2)
    for k in (-.24, .1): cyl(b, (x+k*w, y+.028, z+h*.08), h*.33, .012, 'Y', 2, 20); cyl(b, (x+k*w, y+.036, z+h*.08), h*.26, .012, 'Y', 3, 20)
    box(b, (x, y+.03, z-h*.4), (w*.86, .01, .014), 4); box(b, (x+math.copysign(w*.38, x), y+.03, z+h*.08), (w*.14, .012, h*.55), 5, .004)
def big_tail(b, x, y, z, w, h, tall=False):
    box(b, (x, y, z), (w, .05, h), 1, .02, 2)
    for k, m in ((-.32, 2), (0, 3), (.32, 4)):
        c = (x, y-.028, z+k*h) if tall else (x+math.copysign(k*w, x)*-1, y-.028, z)
        box(b, c, (w*.8, .012, h*.24) if tall else (w*.26, .012, h*.72), m, .005)

# ---------------------------------------------------------------- roue
def wheel(name, pos, r, w, parent, side, spokes=5, style=0):
    bm = bmesh.new(); seg = 36
    hd = style == 'hd'; ri = .64 if hd else .7                    # rayon de jante
    g = .012
    prof = [(ri*r, -w*.42), (r*(ri+.05), -w*.5), (r*.86, -w*.535), (r*.945, -w*.5), (r*.985, -w*.42), (r, -w*.3), (r, -w*.17), (r-g, -w*.165), (r-g, -w*.125), (r, -w*.12),
            (r, w*.12), (r-g, w*.125), (r-g, w*.165), (r, w*.17), (r, w*.3), (r*.985, w*.42), (r*.945, w*.5), (r*.86, w*.535), (r*(ri+.05), w*.5), (ri*r, w*.42)]
    def lathe(pr, mi, closed=False):
        R = [[bm.verts.new((x, math.cos(i/seg*math.tau)*q, math.sin(i/seg*math.tau)*q)) for q, x in pr] for i in range(seg)]
        for i in range(seg):
            A, B = R[i], R[(i+1) % seg]
            for j in range(len(pr)-1): bm.faces.new((A[j], A[j+1], B[j+1], B[j])).material_index = mi
    lathe(prof, 0)
    lathe([(ri*r*1.012, w*.43), (ri*r*1.012, w*.465), (ri*r*.975, w*.47), (ri*r*.95, w*.43), (ri*r*.93, w*.3), (ri*r*.9, w*.05), (ri*r*.9, -w*.42)], 1)
    cyl(bm, (-w*.12, 0, 0), ri*r*.9, .01, 'X', 2, 24)
    if hd:                                                       # voile d'acier embouti des utilitaires
        lathe([(ri*r*.93, w*.2), (ri*r*.8, w*.06), (ri*r*.62, w*.02), (ri*r*.5, w*.16), (ri*r*.46, w*.2), (ri*r*.02, w*.2)], 1)
        cyl(bm, (w*.27, 0, 0), ri*r*.24, w*.16, 'X', 3, 18, ri*r*.2)
        for k in range(8):
            a = (k+.5)/8*math.tau; cyl(bm, (w*.075, math.cos(a)*ri*r*.72, math.sin(a)*ri*r*.72), ri*r*.085, w*.04, 'X', 2, 10)
        for k in range(10):
            a = k/10*math.tau; cyl(bm, (w*.22, math.cos(a)*ri*r*.36, math.sin(a)*ri*r*.36), .014, .03, 'X', 3, 6)
    else:
        cyl(bm, (w*.0, 0, 0), ri*r*.66, .022, 'X', 3, 28); cyl(bm, (w*.06, 0, 0), ri*r*.3, w*.14, 'X', 3, 20)
        x0, x1 = w*.27, w*.4                                     # face au moyeu / à la jante
        want = []
        def spoke(a0, a1, w0, w1):
            rows = []
            for k in range(5):
                t = k/4; q = ri*r*(.17+.79*t); a = a0+(a1-a0)*t; ww = w0+(w1-w0)*t+.006*math.cos(t*math.pi*2); x = x0+(x1-x0)*t**1.6-.012*math.sin(t*math.pi)
                c, s = math.cos(a), math.sin(a)
                rows.append([bm.verts.new((px, c*q-s*h, s*q+c*h)) for h, px in ((-ww, x-.05), (-ww*.78, x), (ww*.78, x), (ww, x-.05))])
            for A, B in zip(rows, rows[1:]):
                for j in range(3):
                    f = bm.faces.new((A[j], A[j+1], B[j+1], B[j])); f.material_index = 1 if j == 1 or style != 2 else 4; am = (a0+a1)/2
                    want.append((f, Vector(((0, 1, 0)[j], (j-1)*-math.sin(am), (j-1)*math.cos(am)))))
        for k in range(spokes):
            a = k/spokes*math.tau; d = math.tau/spokes
            if style == 0: spoke(a, a-d*.2, .02*r/.32, .0165*r/.32); spoke(a, a+d*.2, .02*r/.32, .0165*r/.32)      # branches en V
            elif style == 1: spoke(a, a-d*.24, .017*r/.32, .012*r/.32); spoke(a, a+d*.24, .017*r/.32, .012*r/.32)
            else: spoke(a, a, .036*r/.32, .05*r/.32)
        cyl(bm, (w*.24, 0, 0), ri*r*.235, w*.1, 'X', 1, 20, ri*r*.21); cyl(bm, (w*.3, 0, 0), ri*r*.105, .014, 'X', 2, 14, ri*r*.095)
        for k in range(5):
            a = (k+.5)/5*math.tau; cyl(bm, (w*.29, math.cos(a)*ri*r*.16, math.sin(a)*ri*r*.16), .0085, .012, 'X', 3, 6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if not hd:
        for f, d in want:
            f.normal_update()
            if f.normal.dot(d) < 0: f.normal_flip()
    if side < 0:
        for v in bm.verts: v.co.x *= -1
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    o = from_bm(bm, name, ['rubber', 'dark' if style == 1 else 'rim', 'black', 'steel', 'black'], parent, 32); o.location = pos; return o

# ---------------------------------------------------------------- habillage posé sur la peau : S(a, b) -> (point, normale)
def face(b, q, n, mi):
    q = [v for i, v in enumerate(q) if v not in q[:i]]
    if len(q) < 3: return
    try: f = b.faces.new(q)
    except ValueError: return
    f.material_index = mi; f.normal_update()
    if f.normal.dot(n) < 0: f.normal_flip()
def patch(b, S, fn, nu, nv, mi, off=.006, edge=-.003):
    """panneau bombé dont le bord rentre sous la tôle"""
    V = {}
    for i in range(nu+1):
        for j in range(nv+1):
            h = S(*fn(i/nu, j/nv))
            if h: V[i, j] = (b.verts.new(h[0]+h[1]*(edge if i in (0, nu) or j in (0, nv) else off)), h[1])
    for i in range(nu):
        for j in range(nv):
            q = [V.get(k) for k in ((i, j), (i+1, j), (i+1, j+1), (i, j+1))]
            if None not in q: face(b, [v[0] for v in q], q[0][1]+q[2][1], mi)
def strip(b, S, path, w, h, mi, closed=False):
    """jonc en relief le long d'un tracé"""
    rows = []; n = len(path)
    for i, (x, z) in enumerate(path):
        p, q = (path[(i-1) % n], path[(i+1) % n]) if closed else (path[max(0, i-1)], path[min(n-1, i+1)])
        t = Vector((q[0]-p[0], q[1]-p[1])); t = t.normalized() if t.length > 1e-6 else Vector((1, 0)); u = Vector((-t.y, t.x)); r = []
        for k, o in ((-.5, -.003), (-.34, h), (.34, h), (.5, -.003)):
            s = S(x+u.x*w*k, z+u.y*w*k)
            if not s: r = None; break
            r.append((b.verts.new(s[0]+s[1]*o), s[1]))
        rows.append(r)
    pairs = list(zip(rows, rows[1:]))+([(rows[-1], rows[0])] if closed else [])
    for A, B in pairs:
        if A and B:
            for j in range(3): face(b, [A[j][0], A[j+1][0], B[j+1][0], B[j][0]], A[j][1], mi)
def disc(b, S, x, z, r, off, mi, dome=0., n=18):
    c = S(x, z)
    if not c: return
    p, nn = c; t = Vector((0, 0, 1)); u = t.cross(nn).normalized(); v = nn.cross(u)
    R = [[b.verts.new(p+(u*math.cos(k/n*math.tau)+v*math.sin(k/n*math.tau))*r*f+nn*(off+dome*(1-f*f))) for k in range(n)] for f in (1, .6)]; cc = b.verts.new(p+nn*(off+dome))
    base = [b.verts.new(p+(u*math.cos(k/n*math.tau)+v*math.sin(k/n*math.tau))*r*1.03-nn*.01) for k in range(n)]
    for k in range(n):
        q = (k+1) % n; face(b, [base[k], base[q], R[0][q], R[0][k]], u*math.cos(k/n*math.tau)+v*math.sin(k/n*math.tau), mi); face(b, [R[0][k], R[0][q], R[1][q], R[1][k]], nn, mi); face(b, [R[1][k], R[1][q], cc], nn, mi)
def blob(b, c, s, mi, lv=2, sq=.55):
    """coque arrondie (cube lissé)"""
    t = bmesh.new(); bmesh.ops.create_cube(t, size=1); bmesh.ops.subdivide_edges(t, edges=t.edges[:], cuts=2**lv-1, use_grid_fill=True)
    me = bpy.data.meshes.new('blob'); t.to_mesh(me); t.free(); 
    for v in b.verts: v.tag = True                       # l'ordre des sommets n'est pas garanti : on repère les nouveaux
    b.from_mesh(me); bpy.data.meshes.remove(me); vs = [v for v in b.verts if not v.tag]; assert len(vs) == 6*4**lv+2, len(vs)
    for v in b.verts: v.tag = False
    for v in vs:
        p = v.co*2; l = (abs(p.x)**4+abs(p.y)**4+abs(p.z)**4)**.25; sp = p/l; v.co = Vector((sp.x*s[0]/2+c[0], sp.y*s[1]/2+c[1], sp.z*s[2]/2+c[2]))
    for f in {f for v in vs for f in v.link_faces}: f.material_index = mi
    return vs
def torus(b, mtx, R, r, mi, n=22, m=6):
    G = [[b.verts.new(mtx @ Vector(((R+r*math.cos(j/m*math.tau))*math.cos(i/n*math.tau), (R+r*math.cos(j/m*math.tau))*math.sin(i/n*math.tau), r*math.sin(j/m*math.tau)))) for j in range(m)] for i in range(n)]
    for i in range(n):
        for j in range(m): b.faces.new((G[i][j], G[(i+1) % n][j], G[(i+1) % n][(j+1) % m], G[i][(j+1) % m])).material_index = mi

# ---------------------------------------------------------------- carrosserie loftée
def car(name, P):
    """P : dictionnaire de profils (voir plus bas)."""
    root = link(bpy.data.objects.new(name, None))
    Lf, Lr = P['front'], P['rear']; wb_f, wb_r, WR, WW = P['axF'], P['axR'], P['wr'], P['ww']; RA = WR*1.12
    top, belt, half, zb = curve(P['top']), curve(P['belt']), curve(P['half']), curve(P['bottom'])
    ws0, ws1, rs1, rs0 = P['ws0'], P['ws1'], P['rs1'], P['rs0']; roofw = P.get('roofw', .72); van = bool(P.get('noRear'))
    d0, d1, d2 = P['doors']; rE, rR = P.get('rE', .13), P.get('rR', .09)
    ends = [Lf-rE*k for k in (1, .7, .42, .2, .06, 0)]+[Lr+rR*k for k in (1, .65, .34, .1, 0)]
    marks = sorted({*ends, rs0, rs1, ws1, ws0, P['hood'], d0, d1, d2, *P.get('extra', [])})
    near = lambda y: min(abs(y-wb_f), abs(y-wb_r)) < RA*1.25
    st = [marks[0]]
    for a, b in zip(marks, marks[1:]):
        n = max(1, round((b-a)/(.055 if near((a+b)/2) else P.get('step', .1)))); st += [a+(b-a)*(k+1)/n for k in range(n)]
    st = [s for i, s in enumerate(st) if i == 0 or s-st[i-1] > .006]
    Lm = lambda y: min(range(len(st)), key=lambda i: abs(st[i]-y))
    HS = (.2, .27, .34, .41, .48, .55, .62, .68, .735, .78, .8, .82, .86, .905, .95)
    I_SILL, I_S0, I_BELT = 3, 6, 6+len(HS); I_W0, I_W1, I_R = I_BELT+1, I_BELT+5, I_BELT+6; FR = (.8, .68, .56, .42, .28, .14, 0)
    scoop, crease = P.get('scoop', .026), P.get('crease', .8)
    def section(y):
        w = half(y); zt = top(y); zbelt = belt(y); b = zb(y)
        for t, dz, dw in ((max(0, (y-Lf+rE)/rE), P.get('dropF', .05), .05), (max(0, (Lr+rR-y)/rR), P.get('dropR', .035), .035)):
            k = 1-math.sqrt(max(0, 1-min(1, t)**2)); zt -= dz*k; zbelt -= dz*k; b += .05*k; w -= dw*k
        cabin = max(0., zt-zbelt); cab = min(1, cabin/.12); H = zbelt-b
        far = smooth((min(abs(y-wb_f), abs(y-wb_r))-RA*1.05)/.28)
        mid = smooth((y-wb_r)/.3)*smooth((wb_f-y)/.3)
        pts = [(0, b), (w*.5, b), (w*.84, b+.004), (w-.07, b+.018), (w-.034-.012*mid, b+.05), (w-.024-.012*mid, b+.1)]
        for h in HS:
            x = -.012*(max(0, .64-h)/.44)**2-scoop*far*(.35+.65*mid)*math.exp(-((h-.36)/.13)**2)
            if h > .64: x -= .010*(min(h, crease)-.64)/.16
            if h > crease: x -= .055*((h-crease)/(1-crease))**1.25
            pts.append((w+x, b+H*(.0+h)))
        xb = w-.072; pts.append((xb, zbelt))
        rw = xb-(xb-w*roofw)*min(1, cabin/P['cabH'])
        side = [(xb-.008*cab, zbelt+.014*cab)]
        for t in (.25, .5, .75, .93):
            side.append((xb-.008*cab+(rw-xb)*t+math.sin(t*math.pi)*.02*cab, zbelt+(cabin-.03*cab)*t*.98+.014*cab))
        crown = .032+.02*cab; zr = zt if cab > .02 else zbelt; hood = smooth((y-ws0)/.2)*smooth((Lf-.05-y)/.3)*P.get('dome', .012)
        fend = P.get('fend', .014)*math.exp(-((y-wb_f)/.45)**2)+P.get('fendR', .0)*math.exp(-((y-wb_r)/.4)**2)*(1-cab)
        roof = [(rw-.036*cab-.03, zt-.012*cab if cab > .02 else zbelt+crown*.3+fend)]
        for f in FR: roof.append((rw*f, zr+crown*(1-.8*f**2.2)+hood*smooth((.64-f)/.1)+fend*.5*(f > .7)))
        return pts+side+roof
    secs = [section(y) for y in st]; nv = len(secs[0])
    def yoff(i, x, z):
        y = st[i]; w = max(half(y), .1); f = min(1.05, abs(x)/w)
        k = max(0, 1-(Lf-y)/.55); kr = max(0, 1-(y-Lr)/.4)
        r = P.get('nose', .28)*f**2.6*k**1.3; rr = P.get('tailr', .16)*f**2.8*kr**1.3; zz = (z-P['noseZ'])/.35
        rake = -P.get('rakeF', .1)*max(0, zz)**1.5*k*k-P.get('chin', .07)*max(0, -zz)**2*k*k+P.get('rakeR', .05)*max(0, zz)**1.5*kr*kr+.06*max(0, -zz-.3)**2*kr*kr
        return y-r+rr+rake
    bm = bmesh.new(); grid = {}
    for i, s in enumerate(secs):
        for j, (x, z) in enumerate(s):
            if I_SILL < j < I_BELT:                                  # élargissement autour des roues
                for ax in (wb_f, wb_r):
                    d = math.hypot(st[i]-ax, z-WR); x += P.get('flare', .02)*(math.exp(-((d-RA)/.085)**2) if d > RA else 1)*(1 if z > WR*.7 else z/WR/.7)
            for sd in (1, -1):
                if x < 1e-6 and sd < 0: grid[i, j, -1] = grid[i, j, 1]; continue
                grid[i, j, sd] = bm.verts.new((x*sd, yoff(i, x, z), z))
    lay = bm.faces.layers.int.new('part')
    iH, iWS0, iWS1, iRS1, iRS0 = Lm(P['hood']), Lm(ws0), Lm(ws1), Lm(rs1), Lm(rs0); i0, i1, i2 = Lm(d2), Lm(d1), Lm(d0)
    iBF, iBR = Lm(Lf-P.get('bumpF', .34)), Lm(Lr+P.get('bumpR', .28)); four = P.get('four', True); bpil = P.get('bpil', .05)
    jz = lambda i, z: min(range(I_S0, I_BELT+1), key=lambda j: abs(secs[i][j][1]-z)); jBF, jBR = jz(iBF, P['bumpFz']), jz(iBR, P['bumpRz'])
    low = 'trim' if P.get('dark') else 'paint'; notch = iRS0 > Lm(Lr+.2)
    def classify(i, j):
        """(matériau, pièce) de la face entre stations i,i+1 et points j,j+1"""
        a, b = i, i+1
        if j < 2: return 'inner', 0
        if a >= iBF and j < jBF: return ('trim' if j < I_SILL+1 else low), 7
        if b <= iBR and j < jBR: return ('trim' if j < I_SILL+1 else low), 8
        if j == 2 or j < P.get('clad', 0): return 'trim', 0
        mid = (st[a]+st[b])/2
        if I_W0 <= j < I_W1 and P['gl0'] <= mid <= P['gl1'] and min(secs[k][I_R][1]-belt(st[k]) for k in (a, b)) > P.get('glmin', .15):
            if P.get('panel') and mid < P['panel']: return 'paint', 0
            if any(abs(mid-q) < bpil+.02 for q in P.get('pillars', [d1])): return 'black', 0
            return 'glass', 9
        if j >= I_R:
            if iWS1 <= a and b <= iWS0: return ('glass', 9) if j > I_R else ('paint', 0)
            if iRS0 <= a and b <= iRS1 and not van: return ('glass', 9) if j > I_R else ('paint', 0)
            if j > I_R and a >= iWS0 and b <= iH: return 'paint', 1
            if j > I_R and b <= iRS0 and notch: return 'paint', 2
        if I_S0-1 <= j < I_BELT:
            if i1 <= a and b <= i2: return 'paint', 3
            if four and i0 <= a and b <= i1: return 'paint', 5
        return 'paint', 0
    names = ['paint', 'glass', 'trim', 'inner', 'black']
    for i in range(len(st)-1):
        for j in range(nv-1):
            for sd in (1, -1):
                q = [grid[i, j, sd], grid[i+1, j, sd], grid[i+1, j+1, sd], grid[i, j+1, sd]]; q = [v for k, v in enumerate(q) if v not in q[:k]]
                if len(q) < 3: continue
                if sd < 0: q.reverse()
                try: f = bm.faces.new(q)
                except ValueError: continue
                m, p = classify(i, j)
                if p in (3, 5) and sd > 0: p += 1
                f.material_index = names.index(m); f[lay] = p
    NC = 14; cap = {}
    for i, lr in ((0, 8), (len(st)-1, 7)):                          # faces avant / arrière, en bandes
        def get(e):
            if not isinstance(e, tuple): return e
            key = (e[1], e[2], round(e[3], 3))
            if key not in cap: co = e[1].co.lerp(e[2].co, e[3]); co.y = yoff(i, co.x, co.z); cap[key] = bm.verts.new(co)
            return cap[key]
        for j in range(nv-1):
            row = [[p]+([('m', p, q, k/NC) for k in range(1, NC)]+[q] if p is not q else []) for p, q in ((grid[i, j, 1], grid[i, j, -1]), (grid[i, j+1, 1], grid[i, j+1, -1]))]
            r0, r1 = [get(e) for e in row[0]], [get(e) for e in row[1]]
            for k in range(NC):
                q = [r0[min(k, len(r0)-1)], r0[min(k+1, len(r0)-1)], r1[min(k+1, len(r1)-1)], r1[min(k, len(r1)-1)]]; q = [v for z, v in enumerate(q) if v not in q[:z]]
                if len(q) < 3: continue
                if i == 0: q.reverse()
                try: f = bm.faces.new(q)
                except ValueError: continue
                if j < (jBF if lr == 7 else jBR): f[lay] = lr; f.material_index = names.index('trim' if j < I_SILL+1 else low)
                else: f[lay] = 2 if lr == 8 and (2 <= k < NC-2 if j < I_R else notch or 2 <= k < NC-2) else 0; f.material_index = 0
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0025); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    skin = BVHTree.FromBMesh(bm); shell = from_bm(bm, name+'_shell', names, None, 0)
    # --- la peau, vue de face (s = longueur le long du contour depuis l'axe) ou de côté
    ctr = {}
    def contour(z, front):
        key = (round(z, 4), front)
        if key not in ctr:
            yp = Lf-1.15 if front else Lr+1.15; sg = 1 if front else -1; pts = []
            for f in np.linspace(0, math.pi/2, 110):
                d = Vector((math.sin(f), sg*math.cos(f), 0)); l, n, _, _ = skin.ray_cast(Vector((0, yp, z))+d*4, -d)
                if l and (not pts or (l-pts[-1][0]).length < .5): pts.append((l, n if n.dot(d) > 0 else -n))
            s = [0]
            for a, b in zip(pts, pts[1:]): s.append(s[-1]+(b[0]-a[0]).length)
            ctr[key] = (np.array(s), pts)
        return ctr[key]
    def ends_(front):
        def S(s, z):
            A, pts = contour(z, front); a = abs(s)
            if not pts or a > A[-1]: return None
            i = min(int(np.searchsorted(A, a, side='right'))-1, len(A)-2); t = (a-A[i])/max(1e-6, A[i+1]-A[i]); p = pts[i][0].lerp(pts[i+1][0], t); n = pts[i][1].lerp(pts[i+1][1], t).normalized()
            return (Vector((-p.x, p.y, p.z)), Vector((-n.x, n.y, n.z))) if s < 0 else (p, n)
        return S
    SF, SR = ends_(True), ends_(False)
    def flank(sd):
        def S(y, z):
            l, n, _, _ = skin.ray_cast(Vector((sd*4, y, z)), Vector((-sd, 0, 0)))
            return (l, n if n.x*sd > 0 else -n) if l else None
        return S
    # --- passages de roue par booléen
    cb = bmesh.new()
    for y in (wb_f, wb_r):
        for sd in (1, -1): cyl(cb, (sd*(half(y)), y, WR), RA, .62, 'X', 3, 48)
    cut = from_bm(cb, 'cut', names, None, 0); md = shell.modifiers.new('b', 'BOOLEAN'); md.object = cut; md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.use_self = False
    me = bpy.data.meshes.new_from_object(shell.evaluated_get(C.evaluated_depsgraph_get())); bpy.data.objects.remove(cut); bpy.data.objects.remove(shell)
    base = bmesh.new(); base.from_mesh(me); lay = base.faces.layers.int['part']; bmesh.ops.triangulate(base, faces=[f for f in base.faces if len(f.verts) > 4]); base.normal_update()
    def part(ids, nm, gap=0., bev=.005, depth=.03):
        """isole une pièce : bord chanfreiné qui accroche la lumière, puis retour de tôle sombre"""
        b = base.copy(); l = b.faces.layers.int['part']; bmesh.ops.delete(b, geom=[f for f in b.faces if f[l] not in ids], context='FACES')
        if not b.faces: b.free(); return None
        b.normal_update()
        if nm == 'glass':
            for v in b.verts: v.co -= v.normal*.005
            return from_bm(b, nm, names, root, 45)
        kl = b.verts.layers.float.new('seam'); ref = [(f, f.normal.copy()) for f in b.faces]
        for v in b.verts: v[kl] = 1
        ed = [e for e in b.edges if e.is_boundary]; sh = {}
        for e in ed:
            f = e.link_faces[0]; m = (e.verts[0].co+e.verts[1].co)/2; t = (e.verts[1].co-e.verts[0].co).normalized(); inn = f.normal.cross(t)
            if inn.dot(f.calc_center_median()-m) < 0: inn = -inn
            for v in e.verts: sh.setdefault(v, []).append(inn)
        dr, nr = {}, {}
        for v, ls in sh.items():
            s = Vector((0, 0, 0)); [s := s+q for q in ls]; dr[v] = s/max(.45*len(ls), s.length) if s.length > .05 else Vector((0, 0, 0)); nr[v] = v.normal.copy()
        for v in sh: v.co += dr[v]*(gap+bev)
        def ring(ed, src, fn, mi):
            r = bmesh.ops.extrude_edge_only(b, edges=ed); nv_ = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]; mp = {}
            for v in nv_:
                for e in v.link_edges:
                    o = e.other_vert(v)
                    if o in src: mp[v] = src[o]; break
            for v, o in mp.items(): v.co += fn(o)
            for g in r['geom']:
                if isinstance(g, bmesh.types.BMFace) and mi is not None: g.material_index = mi
            return [g for g in r['geom'] if isinstance(g, bmesh.types.BMEdge) and g.is_boundary], mp
        e2, m2 = ring(ed, {v: v for v in sh}, lambda o: -dr[o]*bev-nr[o]*bev, None)
        for v in m2: v[kl] = .3
        if depth:
            _, m3 = ring(e2, m2, lambda o: -nr[o]*depth, 4)
            for v in m3: v[kl] = 0
        bmesh.ops.recalc_face_normals(b, faces=b.faces); b.normal_update()
        for f in [f for f, n in ref if f.normal.dot(n) < 0]: f.normal_flip()
        return from_bm(b, nm, names, root, 34)
    ob = {n: part([k], n, g) for k, n, g in ((0, 'body', 0), (1, 'hood', .0035), (2, 'trunk', .0035), (7, 'bumper_F', .003), (8, 'bumper_R', .003), (3, 'door_FL', .0035), (4, 'door_FR', .0035), (5, 'door_RL', .0035), (6, 'door_RR', .0035), (9, 'glass', 0))}
    base.free(); hw = half(0)
    # --- habitacle, moteur, soubassement
    b = bmesh.new(); fw = ws0-.12; low_ = zb(0)
    box(b, (0, (wb_f+wb_r)/2, low_+.13), (hw*1.7, wb_f-wb_r-.75, .1), 0, .02); box(b, (0, (Lf+wb_f)/2-.12, .42), (hw*.85, Lf-wb_f-.16, .12), 0, .02); box(b, (0, (Lr+wb_r)/2+.12, .42), (hw*.95, wb_r-Lr-.1, .14), 0, .02)
    box(b, (0, fw, belt(fw)-.28), (hw*1.6, .05, .5), 0)
    vs = blob(b, (0, fw-.24, belt(fw)-.05), (hw*1.72, .5, .2), 2, 2); blob(b, (-.42*hw, fw-.3, belt(fw)+.02), (.34, .26, .14), 2, 1)
    box(b, (0, fw-.52, belt(fw)-.16), (.26, .1, .22), 4, .03, 2); box(b, (0, fw-.95, low_+.3), (.2, .9, .26), 2, .05, 2)
    if P.get('engine', True):
        ez = belt(wb_f); box(b, (0, wb_f+.05, ez-.27), (.55, .5, .24), 5, .03, 2); box(b, (0, wb_f+.02, ez-.13), (.44, .42, .07), 4, .025, 2)
        for k in (-.12, .12): box(b, (k, wb_f+.02, ez-.09), (.05, .36, .02), 5, .008)
        for k in range(6): box(b, (-.22+k*.088, wb_f-.19, ez-.2), (.05, .1, .05), 5, .012)                                   # collecteur
        for sd in (-1, 1): cyl(b, (sd*hw*.68, wb_f+.02, ez-.1), .1, .12, 'Z', 0, 14); cyl(b, (sd*hw*.68, wb_f+.02, ez-.03), .035, .03, 'Z', 5, 10)   # têtes d'amortisseur
        for q, r in (((-.2, .28), .07), ((.05, .3), .05), ((.2, .27), .06)): cyl(b, (q[0], wb_f+q[1], ez-.24), r, .04, 'Y', 5, 16)   # poulies
        def tuyau(P_, r, m):
            for a, c in zip(P_, P_[1:]):
                a, c = Vector(a), Vector(c); d = c-a; q = bmesh.ops.create_cone(b, cap_ends=True, segments=8, radius1=r, radius2=r, depth=d.length*1.08, matrix=Matrix.Translation((a+c)/2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4())
                for f in {f for v in q['verts'] for f in v.link_faces}: f.material_index = m
        tuyau([(-.15, Lf-.42, ez-.1), (-.2, wb_f+.42, ez-.06), (-.12, wb_f+.26, ez-.12)], .026, 4); tuyau([(hw*.55, wb_f+.1, ez-.14), (hw*.4, wb_f-.12, ez-.06), (.12, wb_f-.16, ez-.08)], .034, 2); tuyau([(hw*.5, wb_f+.33, ez-.08), (.1, wb_f+.33, ez-.13), (-hw*.5, wb_f+.25, ez-.12)], .012, 4)
        blob(b, (-hw*.52, wb_f+.28, ez-.16), (.2, .2, .2), 2, 2)
        box(b, (hw*.55, wb_f+.25, ez-.19), (.2, .26, .18), 4, .01); cyl(b, (-hw*.5, wb_f-.1, ez-.16), .09, .14, 'Z', 1); box(b, (0, Lf-.4, (zb(Lf)+top(Lf-.4))/2), (hw*1.2, .06, (top(Lf-.4)-zb(Lf))*.66), 1)
    sy = ws0-P.get('seatY', .98); sz = low_+.33
    for row in P.get('seats', (0, -.88)):
        for sx in (-.43, .43):
            blob(b, (sx*hw, sy+row, sz), (.5, .54, .2), 3, 1); q = blob(b, (0, 0, 0), (.48, .17, .66), 3, 1)
            for v in q: v.co = Matrix.Rotation(math.radians(14), 3, 'X') @ v.co+Vector((sx*hw, sy+row-.3, sz+.35))
            zh = min(sz+.78, top(sy+row-.38)-.12); blob(b, (sx*hw, sy+row-.39, zh), (.25, .11, .17), 3, 1)
    torus(b, Matrix.Translation((-.42*hw, fw-.56, belt(fw)-.03)) @ Matrix.Rotation(math.radians(66), 4, 'X'), .18, .014, 2); cyl(b, (-.42*hw, fw-.5, belt(fw)-.05), .05, .1, 'Y', 2, 10)
    for y in (wb_f, wb_r): cyl(b, (0, y, WR), .05, hw*1.6, 'X', 1, 8)
    from_bm(b, 'chassis', ['inner', 'steel', 'trim', 'cloth', 'black', 'rim'], root, 40)
    # --- face avant
    MT = ['black', 'chrome', 'trim', 'lens', 'plate', 'paint', 'blue', 'dark', 'tlens', 'white']; bF, bR, det, lf, lr = [bmesh.new() for _ in range(5)]
    ease = lambda u: .5-.5*math.cos(math.pi*u)
    def shape(c, p=5):
        """contour (s0, s1, bas0, haut0, bas1, haut1, bombé) -> fonction (u, v) à bouts arrondis"""
        s0, s1, l0, h0, l1, h1, bo = c
        def f(u, v):
            u = ease(u); lo, hi = l0+(l1-l0)*u-bo*.35*math.sin(math.pi*u), h0+(h1-h0)*u+bo*math.sin(math.pi*u); k = (1-abs(2*u-1)**p)**(1/3) if 0 < u < 1 else .3
            return s0+(s1-s0)*u, (lo+hi)/2+(hi-lo)*(v-.5)*k
        return f
    mir = lambda f, sd: (lambda u, v: (lambda q: (q[0]*sd, q[1]))(f(u, v)))
    rim = lambda f, n=14, m=3: [f(k/n, 0) for k in range(n)]+[f(1, k/m) for k in range(m)]+[f(1-k/n, 1) for k in range(n)]+[f(0, 1-k/m) for k in range(m)]
    H = P['head']; hf = shape(H); hh = H[3]-H[2]
    for sd in (1, -1):
        f = mir(hf, sd); patch(lf, SF, f, 14, 5, 1, .008); strip(lf, SF, rim(f), .012, .009, 0, True)
        for u, k in P.get('proj', ((.3, .36), (.6, .33))):
            s, z = f(u, .56); e = SF(s, z)
            ht = (f(u, 1)[1]-f(u, 0)[1]); disc(lf, SF, s, z, ht*k*1.18, .010, 2); disc(lf, SF, s, z, ht*k*.9, .013, 3, .008)
        v = P.get('drl', .13); strip(lf, SF, [f(.07+.84*k/14, v) for k in range(15)], .0135, .014, 4)
        if P.get('drlup'): strip(lf, SF, [f(.93, v+(.84-v)*k/4) for k in range(5)], .013, .014, 4)
        strip(lf, SF, [f(.8+.1*k/3, .5) for k in range(4)], .03, .0125, 5)
    G = P['grille']; gf = shape((-G[0], G[0], G[1], G[2], G[1], G[2], G[3] if len(G) > 3 else .01), 8); onB = (G[1]+G[2])/2 < P['bumpFz']; g = bF if onB else det
    patch(g, SF, gf, 20, 4, 0, .003); nb = P.get('bars', 4); fm = P.get('gframe', 1)
    for k in range(nb): strip(g, SF, [gf(.05+.9*q/18, (k+.7)/(nb+.4)) for q in range(19)], .0105, .012, P.get('barm', 1))
    for k in range(P.get('vbars', 0)): strip(g, SF, [gf((k+1)/(P['vbars']+1), .08+.84*q/3) for q in range(4)], .008, .010, 7)
    if fm is not None: strip(g, SF, rim(gf, 20), .016, .014, fm, True)
    if P.get('badge', True): disc(g, SF, 0, (G[1]+G[2])/2, .036, .022, 1, .006, 16)
    zl = zb(Lf)+.05; I = P.get('intake', (.52, zl+.035, zl+.14)); jf = shape((-I[0], I[0], I[1], I[2], I[1], I[2], .004), 7); patch(bF, SF, jf, 20, 3, 0, .003)
    for k in range(3): strip(bF, SF, [jf(.04+.92*q/16, (k+.6)/3.2) for q in range(17)], .012, .010, 2)
    for sd in (1, -1):
        c = P.get('corner', (.62, .84, zl+.04, zl+.13, zl+.05, zl+.19, .005)); f = mir(shape(c, 4), sd); patch(bF, SF, f, 8, 4, 0, .003); strip(bF, SF, rim(f, 8), .011, .008, P.get('cornerm', 2), True)
        s, z = f(.42, .5); disc(bF, SF, s, z, .03, .008, 1); disc(bF, SF, s, z, .023, .011, 3, .005)
    lip = P.get('lip', .02); strip(bF, SF, [(s, zl+.004) for s in np.linspace(-.86, .86, 31)], .05, lip, 2)
    # --- face arrière
    T = P['tail']; tf = shape(T, 6)
    for sd in (1, -1):
        f = mir(tf, sd); patch(lr, SR, f, 12, 5, 1, .011); strip(lr, SR, rim(f, 12), .011, .007, 0, True)
        if P.get('tallt'):
            strip(lr, SR, [f(.2, .1+.8*k/8) for k in range(9)], .022, .015, 2); strip(lr, SR, [f(.55, .5+.4*k/5) for k in range(6)], .03, .0145, 2); strip(lr, SR, [f(.55, .32+.12*k/2) for k in range(3)], .03, .0145, 3); strip(lr, SR, [f(.55, .1+.14*k/2) for k in range(3)], .03, .0145, 4)
        else:
            strip(lr, SR, [f(.06+.88*k/14, .82) for k in range(15)], .018, .015, 2); strip(lr, SR, [f(.94, .82-.62*k/4) for k in range(5)], .018, .015, 2); strip(lr, SR, [f(.5+.44*k/8, .18) for k in range(9)], .018, .015, 2)
            strip(lr, SR, [f(.44+.36*k/6, .5) for k in range(7)], .026, .0145, 3); strip(lr, SR, [f(.14+.2*k/4, .42) for k in range(5)], .03, .0145, 4)
    if P.get('bar'): strip(lr, SR, [(s, tf(0, .82)[1]) for s in np.linspace(-T[0]-.01, T[0]+.01, 13)], .018, .012, 2)
    zr = zb(Lr)+.05; df = shape((-.62*hw, .62*hw, zr-.01, zr+.12, zr-.01, zr+.12, .0), 8); patch(bR, SR, df, 16, 3, 0, .003)
    for k in P.get('fins', (-.4, -.13, .13, .4)): strip(bR, SR, [(k*hw, zr+.11*q/3) for q in range(4)], .012, .035, 2)
    for sd in (1, -1): strip(bR, SR, [(sd*s, zr+.2) for s in np.linspace(.6*hw, .82*hw, 5)], .024, .006, 8)
    def plate(b, S, z, front, par, nm):
        p, n = S(0, z); q = max if front else min; y = q(S(0, z+k)[0].y for k in (-.055, 0, .055)); d = 1 if front else -1
        box(b, (0, y+d*.004, z), (.545, .014, .135), 0, .004); box(b, (0, y+d*.010, z), (.52, .012, .11), 4, .003)
        for k in (-.243, .243): box(b, (k, y+d*.0166, z), (.034, .001, .104), 6)
        return (nm, (0, y+d*.0172, z), front, par)
    pls = [plate(bF, SF, P.get('plateF', zl+.2), True, 'bumper_F', 'imF')]; zp = P['plateR']; onT = zp > P['bumpRz']; pls.append(plate(det if onT else bR, SR, zp, False, 'body' if onT else 'bumper_R', 'imR'))
    ez = zb(Lr)+.1
    for sx in P.get('exh', (.5,)): y = SR(sx, ez+.03)[0].y; cyl(bR, (sx, y+.03, ez), .042, .13, 'Y', 1, 18); cyl(bR, (sx, y-.036, ez), .035, .004, 'Y', 0, 18)
    from_bm(bF, 'fascia_F', MT, ob['bumper_F'], 45); from_bm(bR, 'fascia_R', MT, ob['bumper_R'], 45); from_bm(lf, 'light_F', LF, root, 50); from_bm(lr, 'light_R', LR, root, 50)
    for nm, pos, front, par in pls: text(P.get('im', 'CB-481-KX'), pos, .084, ob[par], 'black', nm, not front)
    # --- flancs : poignées, joncs de vitres, lèvres d'ailes, bas de caisse
    for sd in (1, -1):
        S = flank(sd)
        for dn, y in ((('door_F', d1+.2), ('door_R', d2+.24)) if four else (('door_F', d1+.24),)):
            o = ob.get(dn+('L' if sd < 0 else 'R')); z = zb(y)+(belt(y)-zb(y))*.865
            if not o: continue
            b = bmesh.new(); patch(b, S, shape((y-.075, y+.075, z-.02, z+.02, z-.02, z+.02, 0), 4), 8, 3, 0, .0015, .0005); strip(b, S, [(y+k, z+.003) for k in np.linspace(-.085, .085, 8)], .021, .021, 5); from_bm(b, dn+'_p', MT, o, 50)
        y0, y1 = P['gl0']+.02, P['gl1']-.02; strip(det, S, [(y, belt(y)+.006) for y in np.linspace(max(y0, P.get('panel', -9)), y1, 24)], .017, .006, P.get('beltm', 0))
        for ax in (wb_f, wb_r):                                      # lèvre d'aile
            pa = [(ax+math.cos(a)*(RA+.006), WR+math.sin(a)*(RA+.006)) for a in np.linspace(math.radians(-24), math.radians(204), 40)]; pa = [q for q in pa if q[1] > zb(q[0])+.03]
            strip(det, S, pa if not P.get('clad') else [(ax+(q[0]-ax)*1.05, WR+(q[1]-WR)*1.05) for q in pa], .055 if P.get('clad') else .016, .009 if P.get('clad') else .0055, 2 if P.get('clad') else 5)
        if P.get('rub'):
            strip(det, S, [(y, P['rub']) for y in np.linspace(wb_r+RA+.06, wb_f-RA-.1, 16)], .09, .014, 2); strip(det, S, [(y, belt(0)+.03) for y in np.linspace(Lr+.25, -.35, 12)], .035, -.001, 0)
            for y in (.52, -.72): strip(det, S, [(y, z) for z in np.linspace(.36, 2.05, 16)], .012, .0012, 0)
        if P.get('skirt'): strip(det, S, [(y, zb(y)+.045) for y in np.linspace(wb_r+RA+.05, wb_f-RA-.05, 20)], .06, .022, 2)
        if P.get('vent'):
            yv = wb_f-RA-.13; f = lambda u, v: (yv-.11+.15*u+.05*v, .5+.14*v); patch(det, S, f, 5, 4, 0, .002)
            for k in range(3): strip(det, S, [f(.05+.9*q/4, .25+.25*k) for q in range(5)], .012, .010, 7)
        if P.get('scoopR'):
            yv = wb_r+RA+.1; f = lambda u, v: (yv+.2*u-.06*v*(1-u), .42+.24*v*(1-.35*u)); patch(det, S, f, 6, 4, 0, .002); strip(det, S, [f(1, .02+.96*q/6) for q in range(7)], .014, .012, 5)
    # --- rétroviseurs
    for sd, nm in ((-1, 'L'), (1, 'R')):
        b = bmesh.new(); my = ws0-P.get('mirY', .36); mx = sd*(half(my)+.075); mz = belt(my)+.085; big_ = P.get('mirS', 1)
        vs = blob(b, (mx, my, mz), (.23, .16, .145*big_), 0, 2)
        for v in vs:
            if v.co.y < my-.035: v.co.y = my-.035
        box(b, (mx, my-.037, mz), (.185, .006, .108*big_), 1, .002); blob(b, (mx-sd*.12, my+.015, mz-.055), (.18, .07, .035), 2, 1); box(b, (mx+sd*.03, my+.077, mz+.01), (.11, .008, .012), 3, .003)
        from_bm(b, 'mirror_'+nm, ['paint', 'chrome', 'black', 'amber'], root, 45)
    # --- pare-brise : cadre sérigraphié, baie, essuie-glaces
    def up(x, y):
        l, n, _, _ = skin.ray_cast(Vector((x, y, 6)), Vector((0, 0, -1))); return (l, n if n.z > 0 else -n) if l else None
    xw = lambda y: section(y)[I_R+1][0]
    def frame(ya, yb, w):
        n = 12; A = [(-xw(ya)+2*xw(ya)*k/n, ya) for k in range(n+1)]; B = [(xw(yb)-2*xw(yb)*k/n, yb) for k in range(n+1)]; R_ = [(xw(ya+(yb-ya)*k/6), ya+(yb-ya)*k/6) for k in range(1, 6)]; L_ = [(-xw(yb+(ya-yb)*k/6), yb+(ya-yb)*k/6) for k in range(1, 6)]
        strip(det, up, A+R_+B+L_, w, .0012, 0, True)
    frame(ws0-.012, ws1+.012, .05)
    if not van: frame(rs0+.012, rs1-.012, .045)
    yc = ws0+.02; strip(det, up, [(x, yc) for x in np.linspace(-xw(ws0), xw(ws0), 15)], .06, .004, 2)
    b = bmesh.new()
    for x0, x1 in ((-.62, -.05), (.02, .56)):
        pts = [up(hw*(x0+(x1-x0)*t), ws0-.02-(ws0-ws1)*.2*t) for t in (0, 1)]; v0, v1 = [p[0]+p[1]*.022 for p in pts]; d = v1-v0; box(b, (v0+v1)/2, (.013, d.length, .016), 0, 0, 1, d.to_track_quat('Y', 'Z').to_matrix()); box(b, v0, (.04, .04, .03), 0, .008)
    if P.get('fin', True):
        y = rs1+.16; z = top(y)+.045; q = box(b, (0, y, z+.03), (.05, .16, .07), 1, .012, 2)
        for v in q:
            t = (v.co.z-z)/.07; v.co.y += -.04*max(0, t); v.co.x *= 1-.6*max(0, min(1, t)); v.co.z -= .045*max(0, (v.co.y-y+.02)/.08)
    from_bm(b, 'roofbits', ['trim', 'paint'], root, 45)
    from_bm(det, 'details', MT, root, 45)
    if P.get('taxi'):
        b = bmesh.new(); y = (ws1+rs1)/2+.1; z = top(y)+.1; blob(b, (0, y, z+.06), (.66, .2, .17), 0, 2); box(b, (0, y, z-.035), (.72, .24, .03), 1, .01); t = from_bm(b, 'taxisign', ['sign', 'black'], root, 50)
        for bk in (False, True): text('TAXI', (0, y+(.103 if not bk else -.103), z+.06), .13, t, 'black', f'tx{bk}', bk)
    if P.get('spoiler'):
        b = bmesh.new(); y = Lr+.17; z = top(y)+.19; prof = [(-.13, .012), (-.06, .03), (.05, .024), (.13, -.004), (.05, -.004), (-.06, .004)]; rows = []
        for k in range(13):
            u = k/12*2-1; x = u*hw*.88; dz = -.035*abs(u)**4; rows.append([b.verts.new((x, y+.03*(1-u*u)+py, z+dz+pz+(.0 if py > -.1 else .012))) for py, pz in prof])
        for A, B in zip(rows, rows[1:]):
            for j in range(6): b.faces.new((A[j], A[(j+1) % 6], B[(j+1) % 6], B[j])).material_index = 0
        for sd in (1, -1): box(b, (sd*hw*.88, y+.0, z-.02), (.014, .3, .13), 0, .005); q = box(b, (sd*hw*.5, y+.05, z-.09), (.022, .13, .2), 1, .006)
        b.faces.ensure_lookup_table(); bmesh.ops.recalc_face_normals(b, faces=b.faces); from_bm(b, 'spoiler', ['paint', 'black'], root, 45)
    if P.get('rails'):
        b = bmesh.new()
        for sd in (1, -1):
            y0, y1 = rs1+.12, ws1-.12; ys = np.linspace(y0, y1, 9); X = lambda y: sd*(section(y)[I_R][0]-.01)
            for a, c in zip(ys, ys[1:]): p, q = Vector((X(a), a, top(a)+.055)), Vector((X(c), c, top(c)+.055)); d = q-p; box(b, (p+q)/2, (.032, d.length+.004, .026), 0, 0, 1, d.to_track_quat('Y', 'Z').to_matrix())
            for y in (y0+.04, (y0+y1)/2, y1-.04): box(b, (X(y), y, top(y)+.02), (.03, .1, .07), 1, .008)
        from_bm(b, 'rails', ['chrome', 'trim'], root, 40)
    for nm, y in (('F', wb_f), ('R', wb_r)):
        for s, sd in (('L', -1), ('R', 1)): wheel('wheel_'+nm+s, (sd*(half(y)+P.get('flare', .02)-WW*.5-.016), y, WR), WR, WW, root, sd, P.get('spokes', 5), P.get('wstyle', 0))
    return root

# ---------------------------------------------------------------- ombre des recoins, calculée par lancer de rayons et stockée par sommet
def occlusion(root, n=40, dist=.55):
    C.view_layer.update(); rnd = np.random.default_rng(3); obs = [o for o in bpy.data.objects if o.type == 'MESH']
    def tree(os_):
        V, F = [], []
        for o in os_:
            k = len(V); mw = o.matrix_world; V += [mw @ v.co for v in o.data.vertices]; F += [[k+i for i in p.vertices] for p in o.data.polygons if o.data.materials[p.material_index].name != 'glass']
        return BVHTree.FromPolygons(V, F)
    top_ = lambda o: o if o.parent is root else top_(o.parent)
    over = lambda o: o.parent is not root or o.name in ('details', 'light_F', 'light_R', 'roofbits', 'ribs', 'signtxt', 'signtxt2') or o.name.startswith('pub')
    wheels = [o for o in obs if o.name.startswith('wheel')]; rest = [o for o in obs if o not in wheels]
    full = tree(obs); shell = tree([o for o in obs if not over(o)]); own = {}
    u, v = (np.arange(n)+.5)/n, np.arange(n)*2.399963; H = [Vector((math.sqrt(a)*math.cos(b), math.sqrt(a)*math.sin(b), math.sqrt(1-a))) for a, b in zip(u, v)]
    for o in obs:
        t = tree([o]) if o in wheels else full if over(o) else shell; mw = o.matrix_world; R = mw.to_3x3(); A = []
        for q in o.data.vertices:
            p = mw @ q.co; nn = (R @ q.normal).normalized() if q.normal.length > .1 else Vector((0, 0, 1)); m = nn.to_track_quat('Z', 'Y').to_matrix(); s = 0; p = p+nn*.004
            for h in H:
                d = t.ray_cast(p, m @ h, dist)[3]
                if d is not None: s += 1-(d/dist)**1.5*.8
            A.append(max(0., 1-s/n))
        k = o.data.attributes.get('seam')
        if k: A = [a*q.value for a, q in zip(A, k.data)]; o.data.attributes.remove(k)
        at = o.data.attributes.new('_AO', 'FLOAT', 'POINT'); at.data.foreach_set('value', np.array(A, np.float32))

def occlusion_props(R):
    '''même calcul pour chaque objet du mobilier, isolé des autres'''
    for o in R:
        if o.name == 'tree_leaves': continue
        fam = [o, *o.children]; C.view_layer.update(); V, F = [], []
        for q in fam:
            k = len(V); V += [q.matrix_world @ v.co for v in q.data.vertices]; F += [[k+i for i in p.vertices] for p in q.data.polygons]
        k = len(V); V += [Vector((x, y, 0)) for x, y in ((-9, -9), (9, -9), (9, 9), (-9, 9))]; F.append([k, k+1, k+2, k+3]); t = BVHTree.FromPolygons(V, F); n = 32
        H = [Vector((math.sqrt((i+.5)/n)*math.cos(i*2.4), math.sqrt((i+.5)/n)*math.sin(i*2.4), math.sqrt(1-(i+.5)/n))) for i in range(n)]
        for q in fam:
            A = []
            for v in q.data.vertices:
                nn = v.normal if v.normal.length > .1 else Vector((0, 0, 1)); m = nn.to_track_quat('Z', 'Y').to_matrix(); p = q.matrix_world @ v.co+nn*.004; s = 0
                for h in H:
                    d = t.ray_cast(p, m @ h, .7)[3]
                    if d is not None: s += 1-(d/.7)**1.5*.8
                A.append(max(0., 1-s/n))
            q.data.attributes.new('_AO', 'FLOAT', 'POINT').data.foreach_set('value', np.array(A, np.float32))

SEDAN = dict(front=2.34, rear=-2.32, axF=1.42, axR=-1.37, wr=.335, ww=.22, noseZ=.5, cabH=.48, nose=.3, rakeF=.09, chin=.06,
    top=[(-2.32, .985), (-1.95, 1.0), (-1.62, 1.005), (-.92, 1.375), (-.25, 1.43), (.25, 1.405), (1.08, .945), (1.55, .89), (2.1, .79), (2.34, .72)],
    belt=[(-2.32, .955), (-1.6, .965), (-.5, .93), (.9, .885), (1.6, .845), (2.1, .765), (2.34, .7)],
    half=[(-2.32, .83), (-1.9, .885), (-1.2, .905), (0, .905), (1.2, .9), (1.8, .885), (2.34, .81)],
    bottom=[(-2.32, .28), (-1.7, .19), (0, .16), (1.7, .17), (2.34, .2)], bumpFz=.52, bumpRz=.58,
    ws0=1.08, ws1=.25, rs1=-.92, rs0=-1.62, hood=2.16, doors=(.9, -.14, -1.08), gl0=-1.42, gl1=.9, pillars=[-.14], roofw=.62, beltm=1,
    head=(.44, .98, .575, .665, .63, .71, .012), tail=(.4, .98, .7, .83, .74, .86, .01), bar=True, grille=(.4, .47, .665, .012), vbars=9, bars=3, plateF=.38, plateR=.66, intake=(.5, .235, .32), im='CB-481-KX')
SPECS = {
 'sedan': SEDAN,
 'taxi': {**SEDAN, 'taxi': True, 'spokes': 9, 'wstyle': 2, 'im': 'TX-207-LM', 'vbars': 0, 'bars': 5, 'bar': False},
 'coupe': dict(front=2.27, rear=-2.17, axF=1.36, axR=-1.28, wr=.35, ww=.275, noseZ=.42, cabH=.38, nose=.4, rakeF=.2, chin=.05, dome=.02, fend=.035, fendR=.03, scoop=.05, flare=.034, dropF=.04, rE=.12,
    top=[(-2.17, .93), (-1.9, .935), (-1.7, .93), (-.72, 1.2), (-.22, 1.245), (.1, 1.225), (1.0, .85), (1.5, .79), (2.0, .66), (2.27, .555)],
    belt=[(-2.17, .9), (-1.6, .905), (-.6, .845), (.9, .81), (1.4, .775), (1.95, .645), (2.27, .54)],
    half=[(-2.17, .86), (-1.7, .945), (-1.25, .955), (-.4, .9), (.4, .89), (1.3, .93), (1.8, .905), (2.27, .8)],
    bottom=[(-2.17, .24), (-1.6, .14), (0, .115), (1.7, .115), (2.27, .13)], bumpFz=.47, bumpRz=.56,
    ws0=1.0, ws1=.1, rs1=-.72, rs0=-1.66, hood=2.0, doors=(.76, -.5, -.5), four=False, gl0=-1.24, gl1=.8, glmin=.12, pillars=[-.56], roofw=.6, bpil=.03,
    head=(.42, 1.0, .5, .56, .565, .635, .008), proj=((.34, .4), (.6, .4)), drlup=True, tail=(.3, 1.0, .72, .8, .74, .82, .004), bar=True, grille=(.46, .27, .4, .01), vbars=0, bars=4, barm=7, gframe=0, badge=False,
    corner=(.58, .92, .2, .33, .22, .42, .006), cornerm=5, intake=(.52, .165, .215), lip=.045, plateF=.45, plateR=.6, exh=(.44, .33, -.33, -.44), spoiler=True, spokes=5, wstyle=1, skirt=True, vent=True, scoopR=True, fin=False, seats=(0,), seatY=1.02, im='EV-003-RT', mirY=.32),
 'hatch': dict(front=2.02, rear=-1.93, axF=1.27, axR=-1.24, wr=.32, ww=.205, noseZ=.54, cabH=.54, nose=.32, rakeR=.05, rakeF=.08, tailr=.2,
    top=[(-1.93, 1.08), (-1.86, 1.16), (-1.56, 1.42), (-.8, 1.49), (.12, 1.465), (1.0, .985), (1.42, .915), (1.82, .82), (2.02, .75)],
    belt=[(-1.93, 1.0), (-1.2, .985), (-.3, .945), (.8, .915), (1.4, .87), (1.82, .79), (2.02, .72)],
    half=[(-1.93, .79), (-1.6, .855), (-1, .875), (0, .875), (1.2, .87), (1.7, .84), (2.02, .75)],
    bottom=[(-1.93, .28), (-1.5, .19), (0, .165), (1.5, .175), (2.02, .21)], bumpFz=.53, bumpRz=.6,
    ws0=1.0, ws1=.12, rs1=-1.56, rs0=-1.84, hood=1.86, doors=(.82, -.16, -1.0), gl0=-1.5, gl1=.82, pillars=[-.16, -1.04], roofw=.66,
    head=(.4, .92, .59, .7, .66, .76, .02), tail=(.52, .98, .72, .93, .76, .95, .01), grille=(.36, .58, .665, .008), bars=2, intake=(.5, .25, .36), plateF=.46, plateR=.66, spokes=7, wstyle=2, im='GA-916-PV'),
 'suv': dict(front=2.36, rear=-2.32, axF=1.42, axR=-1.4, wr=.395, ww=.255, noseZ=.74, cabH=.6, nose=.24, rakeR=.05, rakeF=.05, chin=.08, clad=7, flare=.026, crease=.8, fend=.02,
    top=[(-2.32, 1.28), (-2.24, 1.4), (-1.98, 1.7), (-1.0, 1.77), (.18, 1.74), (1.0, 1.215), (1.5, 1.15), (2.15, 1.05), (2.36, .985)],
    belt=[(-2.32, 1.18), (-1.2, 1.17), (0, 1.135), (.9, 1.125), (1.5, 1.09), (2.15, 1.01), (2.36, .95)],
    half=[(-2.32, .9), (-1.9, .955), (-1, .97), (0, .97), (1.3, .965), (1.9, .94), (2.36, .87)],
    bottom=[(-2.32, .4), (-1.8, .3), (0, .27), (1.8, .28), (2.36, .33)], bumpFz=.7, bumpRz=.72,
    ws0=1.0, ws1=.18, rs1=-1.98, rs0=-2.24, hood=2.18, doors=(.84, -.16, -1.12), gl0=-1.96, gl1=.86, pillars=[-.16, -1.17], roofw=.71, beltm=1,
    head=(.5, 1.02, .8, .905, .84, .93, .008), tail=(.56, 1.04, .88, 1.05, .9, 1.06, .008), bar=True, grille=(.46, .66, .92, .012), bars=5, intake=(.56, .4, .5), corner=(.66, .86, .42, .52, .44, .6, .005), plateF=.58, plateR=.8, spokes=5, wstyle=0, rails=True, im='FK-650-DN'),
 'van': dict(front=2.56, rear=-2.66, axF=1.72, axR=-1.55, wr=.355, ww=.225, noseZ=.72, cabH=.95, nose=.22, tailr=.04, rakeF=.1, rakeR=.0, chin=.07, scoop=.012, flare=.02, dome=.008,
    top=[(-2.66, 2.24), (-2.5, 2.28), (0, 2.31), (.8, 2.28), (1.08, 2.2), (1.88, 1.3), (2.2, 1.17), (2.45, 1.03), (2.56, .95)],
    belt=[(-2.66, 1.24), (0, 1.24), (1.4, 1.2), (1.9, 1.15), (2.2, 1.08), (2.45, .97), (2.56, .91)],
    half=[(-2.66, .965), (-2.4, .985), (0, .99), (1.6, .985), (2.1, .955), (2.56, .86)],
    bottom=[(-2.66, .34), (-2.2, .27), (0, .25), (2, .26), (2.56, .31)], bumpFz=.68, bumpRz=.6,
    ws0=1.88, ws1=1.08, rs1=-2.6, rs0=-2.62, hood=2.4, noRear=True, doors=(1.62, .52, .52), four=False, gl0=.55, gl1=1.62, glmin=.3, panel=.55, pillars=[-9], roofw=.86, extra=[-1.2],
    head=(.52, 1.0, .74, .9, .84, 1.02, .01), tail=(.9, 1.06, .85, 1.4, .85, 1.4, 0), tallt=True, grille=(.44, .7, .84, .01), bars=3, intake=(.6, .38, .5), corner=(.68, .88, .4, .5, .42, .58, .005), plateR=.74, plateF=.58, seats=(0,), spokes=8, wstyle=2, step=.16, mirS=1.7, rub=.62, mirY=.42, fin=False, seatY=1.1, im='DR-742-HS'),
}

# ---------------------------------------------------------------- gros gabarits (bus, camion, citerne)
def panel_box(b, x0, x1, y0, y1, z0, z1, mi, nx=6, ny=12, nz=6, r=.06):
    """caisse arrondie et subdivisée (se froisse correctement)"""
    q = bmesh.ops.create_cube(b, size=1); vs = q['verts']
    for v in vs: v.co = Vector((x0+(x1-x0)*(v.co.x+.5), y0+(y1-y0)*(v.co.y+.5), z0+(z1-z0)*(v.co.z+.5)))
    before = set(b.verts)-set(vs)
    es = list({e for v in vs for e in v.link_edges})
    if r: bmesh.ops.bevel(b, geom=es, offset=r, segments=3, affect='EDGES', profile=.5)
    mine = lambda: [v for v in b.verts if v not in before]
    for ax, (lo, hi, n) in enumerate(((x0, x1, nx), (y0, y1, ny), (z0, z1, nz))):
        for k in range(1, n):
            p = Vector((0, 0, 0)); p[ax] = lo+(hi-lo)*k/n; no = Vector((0, 0, 0)); no[ax] = 1
            vv = mine(); ge = vv+list({e for v in vv for e in v.link_edges})+list({f for v in vv for f in v.link_faces})
            bmesh.ops.bisect_plane(b, geom=ge, plane_co=p, plane_no=no, dist=.0005)
    fs = list({f for v in mine() for f in v.link_faces})
    for f in fs: f.material_index = mi
    return fs
def big_wheels(root, axles, hw, r, w, dual=()):
    for k, y in enumerate(axles):
        for s, sd in (('L', -1), ('R', 1)):
            nm = {0: 'F'}.get(k, 'R' if k == 1 else f'X{k}')
            wheel(f'wheel_{nm}{s}', (sd*(hw-w*.5), y, r), r, w*(1.9 if k in dual else 1), root, sd, 8, 'hd')
def arches(o, axles, hw, r):
    b = bmesh.new()
    for y in axles:
        for sd in (1, -1): cyl(b, (sd*hw, y, r), r*1.17, .95, 'X', 0, 32)
    c = from_bm(b, 'cut', ['inner'], None, 0); m = o.modifiers.new('b', 'BOOLEAN'); m.object = c; m.operation = 'DIFFERENCE'; m.solver = 'EXACT'
    dg = C.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); o.data = me; bpy.data.objects.remove(c)
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(35))
def bus():
    root = link(bpy.data.objects.new('bus', None)); hw = 1.27; L = 5.6; H = 3.05
    b = bmesh.new(); fs = panel_box(b, -hw, hw, -L, L, .32, H, 0, 6, 22, 8, .14)
    for f in fs:
        c = f.calc_center_median(); n = f.normal
        if c.z < .7: f.material_index = 2
        elif c.z < .98: f.material_index = 1
    body = from_bm(b, 'body', ['paint', 'paint2', 'trim', 'inner'], root, 35); arches(body, (3.5, -2.7), hw, .5)
    g = bmesh.new(); e = .012
    for sd in (1, -1):
        ys = np.linspace(-L+.35, L-.35, 9)
        for a, c in zip(ys, ys[1:]):
            if sd > 0 and (abs((a+c)/2-4.5) < .65 or abs((a+c)/2-.0) < .65):  # portes
                box(g, (sd*(hw+e/2), (a+c)/2-.31, 1.55), (.02, .57, 2.1), 0, .006); box(g, (sd*(hw+e/2), (a+c)/2+.31, 1.55), (.02, .57, 2.1), 0, .006)
            else: box(g, (sd*(hw+e/2), (a+c)/2, 1.98), (.02, c-a-.05, 1.12), 0, .008)
    box(g, (0, L+.008, 1.85), (hw*1.82, .02, 1.5), 0, .008); box(g, (0, -L-.008, 2.05), (hw*1.6, .02, .95), 0, .008)
    k = g.copy(); [setattr(v.co, 'x', v.co.x-math.copysign(.006, v.co.x)) for v in k.verts if abs(v.co.x) > hw]; [setattr(v.co, 'y', v.co.y-math.copysign(.006, v.co.y)) for v in k.verts if abs(v.co.y) > L]; from_bm(k, 'vitres', ['lens'], root, 35)
    from_bm(g, 'glass', ['glass'], root, 35)
    d = bmesh.new(); box(d, (0, L+.015, 2.8), (1.9, .03, .3), 0, .01); box(d, (0, -L-.015, 2.8), (.6, .02, .28), 0, .01); box(d, (0, L+.03, .55), (2.4, .12, .3), 1, .04, 2); box(d, (0, -L-.03, .55), (2.4, .12, .3), 1, .04, 2)
    box(d, (0, -1.5, H+.12), (1.7, 2.2, .26), 2, .08, 2); box(d, (0, 2.4, H+.08), (1.2, 1.2, .18), 2, .06, 2)
    box(d, (0, L+.095, .55), (.52, .01, .12), 3); box(d, (0, -L-.095, .55), (.52, .01, .12), 3)
    for sd in (1, -1): box(d, (sd*(hw+.18), L+.12, 2.25), (.16, .12, .42), 0, .03, 2); box(d, (sd*(hw+.05), L+.06, 2.5), (.3, .04, .04), 0)
    from_bm(d, 'details', ['black', 'trim', 'paint2', 'plate'], root, 35)
    a = bmesh.new(); z = bmesh.new()
    for sd in (1, -1):
        big_lamp(a, sd*.93, L+.03, .86, .5, .2); big_tail(z, sd*1.05, -L-.02, 1.05, .22, .5, True)
    from_bm(a, 'light_F', LF, root, 35); from_bm(z, 'light_R', LR, root, 35)
    text('12  GARE CENTRALE', (0, L+.036, 2.8), .15, root, 'sign', 'signtxt'); text('12', (0, -L-.03, 2.8), .2, root, 'sign', 'signtxt2', True)
    c = bmesh.new(); box(c, (0, 0, .42), (2.1, 2*L-.4, .2), 0)
    for y in np.arange(-4.6, 4, .85):
        for x in (-.8, .8): box(c, (x, y, .95), (.8, .42, .12), 1, .03); box(c, (x, y-.2, 1.3), (.8, .1, .7), 1, .03)
    from_bm(c, 'chassis', ['inner', 'seat'], root, 35)
    big_wheels(root, (3.5, -2.7), hw-.02, .5, .29, (1,)); root['dims'] = [2.54, 11.2, 3.05]; return root
def cab(root, y0, y1, hw, H, zb=.55):
    """cabine avancée"""
    b = bmesh.new(); fs = panel_box(b, -hw, hw, y0, y1, zb, H, 0, 6, 6, 8, .13)
    for v in b.verts:
        t = max(0, (v.co.z-1.6)/(H-1.6));
        if v.co.y > (y0+y1)/2: v.co.y -= .3*t**1.4*(v.co.y-(y0+y1)/2)/((y1-y0)/2)
        v.co.x *= 1-.06*t
    for f in b.faces:
        if f.calc_center_median().z < .85: f.material_index = 1
    o = from_bm(b, 'body', ['paint', 'trim', 'inner'], root, 35)
    g = bmesh.new()
    def pt(x, z):
        h, l, n, _ = o.ray_cast(Vector((x, y1+2, z)), Vector((0, -1, 0))); return l.y+.012 if h else y1
    nx, nz = 8, 4; vs = {}
    for i in range(nx+1):
        for j in range(nz+1):
            x = -hw*.88+hw*1.76*i/nx; z = 1.68+(H-.28-1.68)*j/nz; vs[i, j] = g.verts.new((x, pt(x, z), z))
    for i in range(nx):
        for j in range(nz): g.faces.new((vs[i+1, j], vs[i, j], vs[i, j+1], vs[i+1, j+1]))
    for sd in (1, -1):
        zz = (1.7, H-.32); yy = (y0+.5, y1-.34); vv = []
        for y, z in ((yy[0], zz[0]), (yy[1], zz[0]), (yy[1]-.24, zz[1]), (yy[0], zz[1])): vv.append(g.verts.new((sd*(hw*(1-.06*max(0, (z-1.6)/(H-1.6)))+.012), y, z)))
        f = g.faces.new(vv if sd > 0 else vv[::-1])
    k = g.copy(); k.normal_update(); [setattr(v, 'co', v.co-v.normal*.005) for v in k.verts]; from_bm(k, 'vitres', ['lens'], root, 35)
    from_bm(g, 'glass', ['glass'], root, 35)
    d = bmesh.new(); box(d, (0, y1+.02, 1.15), (hw*1.3, .06, .62), 0, .02)
    for k in range(4): box(d, (0, y1+.055, .95+.14*k), (hw*1.24, .02, .035), 2, .008)
    box(d, (0, y1+.05, .62), (hw*2.02, .22, .34), 1, .05, 2); box(d, (0, y1+.165, .62), (.52, .01, .12), 3)
    for sd in (1, -1):
        box(d, (sd*(hw+.2), y1-.25, 1.95), (.2, .1, .5), 0, .03, 2); box(d, (sd*(hw+.06), y1-.25, 2.1), (.3, .03, .03), 0)
        box(d, (sd*(hw+.01), y0+.62, 1.45), (.03, .2, .04), 0)
    from_bm(d, 'details', ['black', 'trim', 'chrome', 'plate'], root, 35)
    a = bmesh.new()
    for sd in (1, -1): big_lamp(a, sd*hw*.76, y1+.165, .68, .46, .21)
    from_bm(a, 'light_F', LF, root, 35)
    return o
def rear_lights(root, y, hw, z):
    a = bmesh.new()
    for sd in (1, -1): big_tail(a, sd*hw*.78, y-.03, z, .42, .16)
    from_bm(a, 'light_R', LR, root, 35)
def truck():
    root = link(bpy.data.objects.new('truck', None)); o = cab(root, 2.35, 4.1, 1.18, 2.7); arches(o, (3.15,), 1.2, .47)
    b = bmesh.new(); fs = panel_box(b, -1.25, 1.25, -4.1, 2.15, 1.05, 3.55, 0, 6, 14, 7, .025)
    bx = from_bm(b, 'cargo', ['paint2', 'stripe', 'steel'], root, 30)
    for p in bx.data.polygons:
        if 1.75 < p.center.z < 2.13 and abs(p.normal.x) > .5: p.material_index = 1
    d = bmesh.new()
    for y in np.linspace(-4.05, 2.1, 9):
        for sd in (1, -1): box(d, (sd*1.258, y, 2.3), (.03, .05, 2.5), 0)
    box(d, (0, -4.12, 2.3), (.04, .03, 2.4), 0); box(d, (.12, -4.14, 2.2), (.03, .03, 2.2), 0); box(d, (-.12, -4.14, 2.2), (.03, .03, 2.2), 0); box(d, (0, -4.05, .62), (2.3, .1, .14), 0)
    from_bm(d, 'ribs', ['steel'], root, 30)
    for sd in (1, -1): text('LIVRAISON 24H/24', (sd*1.262, -1., 2.85), .42, root, 'stripe', f'pub{sd}', side=sd)
    c = bmesh.new();
    for x in (-.45, .45): box(c, (x, -.2, .82), (.12, 7.8, .24), 0)
    box(c, (1.0, .6, .75), (.4, 1.1, .5), 1, .05, 2); box(c, (-1.0, .6, .75), (.4, 1.1, .5), 1, .05, 2)
    from_bm(c, 'chassis', ['inner', 'steel'], root, 35); rear_lights(root, -4.1, 1.2, .82)
    big_wheels(root, (3.15, -2.4), 1.2, .47, .28, (1,)); root['dims'] = [2.5, 8.3, 3.55]; return root
def tanker():
    root = link(bpy.data.objects.new('tanker', None)); o = cab(root, 3.55, 5.3, 1.2, 2.75); arches(o, (4.35,), 1.22, .5)
    b = bmesh.new(); n, m = 28, 22; R = []
    for j in range(m+1):
        y = -5.2+8.5*j/m; e = min(j, m-j); k = {0: .0, 1: .8, 2: .97}.get(e, 1); y += {0: 0, 1: -.22, 2: -.3}.get(e, 0)*(1 if j < m/2 else -1)
        if e == 0: R.append([b.verts.new((0, y, 2.12))]); continue
        R.append([b.verts.new((math.cos(a)*1.22*k, y, 2.12+math.sin(a)*1.0*k)) for a in [q/n*math.tau for q in range(n)]])
    for j in range(m):
        A, B = R[j], R[j+1]
        for q in range(n):
            f = [A[q % len(A)], A[(q+1) % len(A)], B[(q+1) % len(B)], B[q % len(B)]]; f = [v for i, v in enumerate(f) if v not in f[:i]]
            fc = b.faces.new(f); fc.material_index = 1 if j in (5, 6, 15, 16) else 0
    bmesh.ops.recalc_face_normals(b, faces=b.faces); from_bm(b, 'cargo', ['chrome', 'stripe'], root, 40)
    d = bmesh.new()
    for y in (-3.6, -.95, 1.7):
        cyl(d, (0, y, 3.14), .28, .14, 'Z', 0);
        for sd in (1, -1): box(d, (sd*.75, y, 1.1), (.12, .3, .5), 1)
    box(d, (0, -.95, 3.17), (.5, 6.2, .03), 1); box(d, (0, -5.1, .75), (2.4, .1, .16), 1)
    for sd in (1, -1): box(d, (sd*1.1, 0, 1.15), (.24, 5.4, .06), 1, .01)
    box(d, (0, -5.215, 2.1), (.45, .02, .3), 2)
    from_bm(d, 'ribs', ['steel', 'inner', 'orange'], root, 35)
    c = bmesh.new()
    for x in (-.45, .45): box(c, (x, 0, .88), (.12, 9.8, .26), 0)
    from_bm(c, 'chassis', ['inner'], root, 35); rear_lights(root, -5.1, 1.2, .95)
    big_wheels(root, (4.35, -2.5, -3.75), 1.22, .5, .29, (1, 2)); root['dims'] = [2.5, 10.6, 3.15]; return root

BUILD = {**{k: (lambda k=k: car(k, SPECS[k])) for k in SPECS}, 'bus': bus, 'truck': truck, 'tanker': tanker}
if __name__ == '__main__':
    todo = [a for a in sys.argv[1:] if a in BUILD] or list(BUILD)
    for n in todo:
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        for me in list(bpy.data.meshes): bpy.data.meshes.remove(me)
        root = BUILD[n](); occlusion(root); tri = sum(len(p.vertices)-2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons)
        os.makedirs(OUT, exist_ok=True)
        bpy.ops.export_scene.gltf(filepath=f'{OUT}/{n}.glb', export_format='GLB', export_apply=True, export_texcoords=False, export_extras=True, export_animations=False, export_yup=True, export_attributes=True)
        os.makedirs(OUT+'/../../out/blend', exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(f'{OUT}/../../out/blend/{n}.blend'))
        for o in bpy.data.objects:                                   # version allégée pour les véhicules lointains
            if o.type == 'MESH': d = o.modifiers.new('d', 'DECIMATE'); d.ratio = .16 if o.name.startswith('wheel') else .2 if len(o.data.polygons) > 60 else 1
        bpy.ops.export_scene.gltf(filepath=f'{OUT}/{n}_lo.glb', export_format='GLB', export_apply=True, export_texcoords=False, export_animations=False, export_yup=True, export_attributes=True)
        lo = sum(len(p.vertices)-2 for o in bpy.data.objects if o.type == 'MESH' for p in o.evaluated_get(C.evaluated_depsgraph_get()).data.polygons); print('allégé', lo, 'roue', sum(len(p.vertices)-2 for p in bpy.data.objects['wheel_FL'].data.polygons))
        print('OK', n, 'tris', tri, 'sommets', sum(len(o.data.vertices) for o in bpy.data.objects if o.type == 'MESH'), os.path.getsize(f'{OUT}/{n}.glb')//1024, 'Ko', flush=True)
