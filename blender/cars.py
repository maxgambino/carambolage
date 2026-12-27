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
mat('rim', (.52, .53, .55), .3, 1.)
mat('rubber', (.016, .016, .017), .88)
mat('inner', (.035, .034, .033), .85)
mat('steel', (.32, .32, .33), .45, 1.)
mat('seat', (.075, .066, .06), .9)
mat('lamp', (.9, .92, .95), .08, .1, emit=(1, .94, .82), es=1.2)
mat('tail', (.42, .006, .004), .14, 0, emit=(1, .03, .01), es=.7)
mat('amber', (.8, .26, .02), .2, 0, emit=(1, .4, .02), es=.25)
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

# ---------------------------------------------------------------- roue
def wheel(name, pos, r, w, parent, side, spokes=5, style=0):
    bm = bmesh.new(); seg = 28
    prof = [(r*.66, -w*.5), (r*.9, -w*.52), (r*.975, -w*.44), (r, -w*.3), (r, w*.3), (r*.975, w*.44), (r*.9, w*.52), (r*.66, w*.5)]
    rings = []
    for i in range(seg):
        a = i/seg*math.tau; rings.append([bm.verts.new((x, math.cos(a)*rr, math.sin(a)*rr)) for rr, x in prof])
    for i in range(seg):
        A, B = rings[i], rings[(i+1) % seg]
        for j in range(len(prof)-1): bm.faces.new((A[j], A[j+1], B[j+1], B[j])).material_index = 0
    # jante (face extérieure en +X, puis miroir)
    pr = [(r*.665, w*.49), (r*.62, w*.44), (r*.6, w*.1), (r*.6, -w*.45)]
    rr = []
    for i in range(seg):
        a = i/seg*math.tau; rr.append([bm.verts.new((x, math.cos(a)*q, math.sin(a)*q)) for q, x in pr])
    for i in range(seg):
        A, B = rr[i], rr[(i+1) % seg]
        for j in range(3): bm.faces.new((A[j], A[j+1], B[j+1], B[j])).material_index = 1
    cyl(bm, (w*.02, 0, 0), r*.44, .03, 'X', 3, 24)      # disque
    cyl(bm, (-w*.1, 0, 0), r*.6, .01, 'X', 2, 24)
    cyl(bm, (w*.3, 0, 0), r*.17, w*.24, 'X', 1, 14, r*.12)
    for k in range(spokes):
        a = k/spokes*math.tau
        for da in ((-.13, .13) if style == 1 else (0,)):
            vs = box(bm, (0, 0, 0), (w*.13, r*(.1 if style == 1 else .17), r*.52), 1, .008)
            for v in vs:
                t = (v.co.z/(r*.52)+.5); v.co.x += w*(.33+.08*t); v.co.y *= 1+.35*(1-t); v.co.z += r*.36
            R = Matrix.Rotation(a+da, 4, 'X')
            for v in vs: v.co = R @ v.co
    if side < 0:
        for v in bm.verts: v.co.x *= -1
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = from_bm(bm, name, ['rubber', 'rim', 'black', 'steel'], parent, 35); o.location = pos; return o

# ---------------------------------------------------------------- carrosserie loftée
def car(name, P):
    """P : dictionnaire de profils (voir plus bas)."""
    root = link(bpy.data.objects.new(name, None))
    Lf, Lr = P['front'], P['rear']            # y avant / arrière
    wb_f, wb_r, WR, WW = P['axF'], P['axR'], P['wr'], P['ww']
    top, belt, half, zb = curve(P['top']), curve(P['belt']), curve(P['half']), curve(P['bottom'])
    ws0, ws1, rs1, rs0 = P['ws0'], P['ws1'], P['rs1'], P['rs0']   # pied/haut de pare-brise, haut/pied de lunette
    roofw = P.get('roofw', .72)
    # stations : lignes imposées (portes, capot, vitres) + remplissage
    d0, d1, d2 = P['doors']                   # avant porte AV, milieu, arrière porte AR (d2=None -> 2 portes)
    marks = sorted({Lr, Lr+.05, Lr+.14, P['trunk'], rs0, rs1, ws1, ws0, P['hood'], Lf-.14, Lf-.05, Lf, d0, d1, d2, *P.get('extra', [])})
    st = [marks[0]]
    for a, b in zip(marks, marks[1:]):
        n = max(1, round((b-a)/P.get('step', .115)))
        st += [a+(b-a)*(k+1)/n for k in range(n)]
    st = [s for i, s in enumerate(st) if i == 0 or s-st[i-1] > .012]
    Lm = lambda y: min(range(len(st)), key=lambda i: abs(st[i]-y))
    def section(y):
        w = half(y); zt = top(y); zbelt = belt(y); b = zb(y)
        cabin = max(0., zt-zbelt)             # hauteur de l'habitacle au-dessus de la ceinture
        cab = min(1, cabin/.12)
        H = zbelt-b
        pts = [(0, b), (w*.55, b), (w*.86, b+.005), (w*.945, b+.05), (w*.965, b+.12),           # dessous, bas de caisse
               (w*.978, b+H*.32), (w*.995, b+H*.5), (w, b+H*.62), (w*.996, b+H*.72), (w*.985, b+H*.78), (w*.975, b+H*.88), (w*.945, b+H*.965), (w*.915, zbelt)]
        # vitres latérales puis pavillon
        rw = w*(.915-(.915-roofw)*min(1, cabin/P['cabH']))
        side = [(w*.905, zbelt+.012*cab)]
        for t in (.25, .5, .75, .93):
            bow = math.sin(t*math.pi)*.018*cab
            side.append((w*.905+(rw-w*.905)*t+bow, zbelt+(cabin-.03*cab)*t*.98+.012*cab))
        crown = .035+.02*cab
        zr = zt if cab > .02 else zbelt
        roof = [(rw-.035*cab-.03, zt-.012*cab if cab > .02 else zbelt+crown*.25), (rw*.82, zr+crown*.45), (rw*.58, zr+crown*.75), (rw*.3, zr+crown*.95), (0, zr+crown)]
        return pts+side+roof
    secs = [section(y) for y in st]; nv = len(secs[0]); I_BELT, I_W0, I_W1, I_R = 12, 13, 17, 18
    # galbe avant / arrière : arrondi en plan (les bords reculent)
    def yoff(i, x, z):
        y = st[i]; w = max(half(y), .1); f = abs(x)/w
        k = max(0, 1-(Lf-y)/.55); kr = max(0, 1-(y-Lr)/.4)
        r = P.get('nose', .28)*f**2.6*k**1.3; rr = P.get('tailr', .16)*f**2.8*kr**1.3
        zz = (z-P['noseZ'])/.35
        rake = -P.get('rakeF', .1)*max(0, zz)**1.5*k*k - .05*max(0, -zz)**2*k*k + P.get('rakeR', .05)*max(0, zz)**1.5*kr*kr
        return y-r+rr+rake
    bm = bmesh.new(); grid = {}
    for i, s in enumerate(secs):
        for j, (x, z) in enumerate(s):
            for sd in (1, -1):
                if x < 1e-6 and sd < 0: grid[i, j, -1] = grid[i, j, 1]; continue
                grid[i, j, sd] = bm.verts.new((x*sd, yoff(i, x, z), z))
    lay = bm.faces.layers.int.new('part')
    PART = dict(body=0, hood=1, trunk=2, dFL=3, dFR=4, dRL=5, dRR=6, bF=7, bR=8, glass=9)
    iH, iWS0, iWS1, iRS1, iRS0, iT = Lm(P['hood']), Lm(ws0), Lm(ws1), Lm(rs1), Lm(rs0), Lm(P['trunk'])
    i0, i1, i2 = Lm(d2) , Lm(d1), Lm(d0)
    iBF, iBR = Lm(Lf-P.get('bumpF', .32)), Lm(Lr+P.get('bumpR', .26))
    four = P.get('four', True)
    bpil = P.get('bpil', .05)
    def classify(i, j):
        """(matériau, pièce) de la face entre stations i,i+1 et points j,j+1"""
        a, b = i, i+1
        if j < 2: return 'inner', 0
        if a >= iBF and j < P.get('bumpFj', 7): return ('trim' if P.get('dark') or j < 4 else 'paint'), 7
        if b <= iBR and j < P.get('bumpRj', 7): return ('trim' if P.get('dark') or j < 4 else 'paint'), 8
        if j == 2 or (P.get('clad') and j < 5): return 'trim', (0)
        # vitres latérales
        if I_W0 <= j < I_W1 and P['gl0'] <= (st[a]+st[b])/2 <= P['gl1'] and secs[a][I_R][1]-belt(st[a]) > .16 and secs[b][I_R][1]-belt(st[b]) > .16:
            mid = (st[a]+st[b])/2
            pil = any(abs(mid-q) < bpil+.02 for q in P.get('pillars', [d1]))
            if P.get('panel') and mid < P['panel']: return 'paint', 0
            if pil: return 'black', 0
            return 'glass', 9
        if j >= I_R:                                   # pavillon / pare-brise / lunette / capot / coffre
            if iWS1 <= a and b <= iWS0: return ('glass', 9) if j > I_R else ('black', 0)
            if iRS0 <= a and b <= iRS1 and not P.get('noRear'): return ('glass', 9) if j > I_R else ('paint', 0)
            if a >= iWS0 and b <= iH: return 'paint', 1
            if a >= iT and b <= iRS0 and iT != iRS0: return 'paint', 2
        if j >= I_BELT-2 and a >= iWS0+1 and b <= iH: return 'paint', 1
        if 3 <= j < I_BELT:
            if i1 <= a and b <= i2: return 'paint', 3
            if four and i0 <= a and b <= i1: return 'paint', 5
        return 'paint', 0
    names = ['paint', 'glass', 'trim', 'inner', 'black']
    for i in range(len(st)-1):
        for j in range(nv-1):
            for sd in (1, -1):
                q = [grid[i, j, sd], grid[i+1, j, sd], grid[i+1, j+1, sd], grid[i, j+1, sd]]
                q = [v for k, v in enumerate(q) if v not in q[:k]]
                if len(q) < 3: continue
                if sd < 0: q.reverse()
                try: f = bm.faces.new(q)
                except ValueError: continue
                m, p = classify(i, j)
                if p in (3, 5) and sd > 0: p += 1       # x>0 = côté droit
                f.material_index = names.index(m); f[lay] = p
    for i, lr in ((0, 8), (len(st)-1, 7)):              # fermeture avant / arrière en bandes
        for j in range(nv-1):
            a, b, c, d = grid[i, j, 1], grid[i, j+1, 1], grid[i, j+1, -1], grid[i, j, -1]
            # subdivision transversale pour pouvoir se froisser
            n = 8; row = []
            for (p, q) in ((a, d), (b, c)):
                r = [p]
                if p is not q:
                    for k in range(1, n): r.append(('m', p, q, k/n))
                    r.append(q)
                row.append(r)
            grid.setdefault('cap', {})
            def get(e):
                if not isinstance(e, tuple): return e
                key = (e[1], e[2], round(e[3], 3))
                if key not in grid['cap']:
                    t = e[3]; co = e[1].co.lerp(e[2].co, t); co.y = yoff(i, co.x, co.z)
                    grid['cap'][key] = bm.verts.new(co)
                return grid['cap'][key]
            r0, r1 = [get(e) for e in row[0]], [get(e) for e in row[1]]
            for k in range(n):
                q = [r0[min(k, len(r0)-1)], r0[min(k+1, len(r0)-1)], r1[min(k+1, len(r1)-1)], r1[min(k, len(r1)-1)]]
                q = [v for z, v in enumerate(q) if v not in q[:z]]
                if len(q) < 3: continue
                if i == 0: q.reverse()
                try: f = bm.faces.new(q)
                except ValueError: continue
                lim = P.get('bumpFj' if lr == 7 else 'bumpRj', 7)
                if j < lim: f[lay] = lr; f.material_index = names.index('trim' if P.get('dark') or j < 4 else 'paint')
                else: f[lay] = 0 if lr == 7 or iT == iRS0 else 2; f.material_index = 0
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.002)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    shell = from_bm(bm, name+'_shell', names, None, 0)
    # passages de roue par booléen
    cb = bmesh.new()
    for y in (wb_f, wb_r):
        for sd in (1, -1): cyl(cb, (sd*(half(y)), y, WR*1.0), WR*1.13, .62, 'X', 3, 40)
    cut = from_bm(cb, 'cut', names, None, 0)
    md = shell.modifiers.new('b', 'BOOLEAN'); md.object = cut; md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.use_self = False
    dg = C.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(shell.evaluated_get(dg))
    bpy.data.objects.remove(cut); bpy.data.objects.remove(shell)
    base = bmesh.new(); base.from_mesh(me); lay = base.faces.layers.int['part']
    tri = [f for f in base.faces if len(f.verts) > 4]; bmesh.ops.triangulate(base, faces=tri)
    # séparation en pièces, avec un retour de tôle vers l'intérieur (joints visibles)
    base.normal_update()
    def part(ids, nm, gap=.0, depth=.03):
        b = base.copy(); l = b.faces.layers.int['part']
        bmesh.ops.delete(b, geom=[f for f in b.faces if f[l] not in ids], context='FACES')
        if not b.faces: b.free(); return None
        b.normal_update()
        ed = [e for e in b.edges if e.is_boundary]
        if gap:
            sh = {}
            for e in ed:
                f = e.link_faces[0]; m = (e.verts[0].co+e.verts[1].co)/2; t = (e.verts[1].co-e.verts[0].co).normalized(); inn = f.normal.cross(t)
                if inn.dot(f.calc_center_median()-m) < 0: inn = -inn
                for v in e.verts: sh.setdefault(v, []).append(inn)
            for v, ls in sh.items():
                s = Vector((0, 0, 0)); [s := s+q for q in ls]
                if s.length > .1: v.co += s.normalized()*gap
        if depth:
            nrm = {v: v.normal.copy() for e in ed for v in e.verts}
            r = bmesh.ops.extrude_edge_only(b, edges=ed); nv_ = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
            old = {tuple(round(c, 5) for c in v.co): n for v, n in nrm.items()}
            for v in nv_: v.co -= old.get(tuple(round(c, 5) for c in v.co), Vector((0, 0, 1)))*depth
            for g in r['geom']:
                if isinstance(g, bmesh.types.BMFace): g.material_index = 4
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        return from_bm(b, nm, names, root, 38)
    objs = {'body': part([0], 'body', .0, .035), 'hood': part([1], 'hood', .004), 'trunk': part([2], 'trunk', .004), 'bumper_F': part([7], 'bumper_F', .003), 'bumper_R': part([8], 'bumper_R', .003),
            'door_FL': part([3], 'door_FL', .004), 'door_FR': part([4], 'door_FR', .004), 'door_RL': part([5], 'door_RL', .004), 'door_RR': part([6], 'door_RR', .004), 'glass': part([9], 'glass', .004, 0)}
    base.free()
    # --- habitacle, moteur, soubassement
    b = bmesh.new(); hw = half(0)
    box(b, (0, (wb_f+wb_r)/2, .3), (hw*1.25, wb_f-wb_r-.75, .16), 0, .02)
    box(b, (0, (Lf+wb_f)/2-.1, .42), (hw*.85, Lf-wb_f-.1, .12), 0, .02); box(b, (0, (Lr+wb_r)/2+.1, .42), (hw*.95, wb_r-Lr, .14), 0, .02)
    fw = ws0-.15 if not P.get('cabover') else ws0-.3
    box(b, (0, fw, .66), (hw*1.6, .06, .5), 0)
    box(b, (0, fw-.22, belt(fw)-.07), (hw*1.62, .36, .16), 0, .05, 2)
    if P.get('engine', True):
        ez = belt(wb_f)
        box(b, (0, wb_f+.05, ez-.25), (.5, .5, .26), 1, .03); box(b, (0, wb_f+.02, ez-.1), (.36, .4, .07), 2, .02); box(b, (hw*.55, wb_f+.25, ez-.17), (.2, .26, .18), 2, .01)
        cyl(b, (-hw*.5, wb_f-.1, ez-.13), .1, .16, 'Z', 1)
        box(b, (0, Lf-.36, (zb(Lf)+top(Lf-.36))/2), (hw*1.2, .06, (top(Lf-.36)-zb(Lf))*.7), 1)
    sy = ws0-.95 if not P.get('cabover') else ws0-.75
    for row in P.get('seats', (0, -.9)):
        for sx in (-.42, .42):
            box(b, (sx*hw, sy+row, .5), (.48, .5, .16), 3, .04, 2)
            q = box(b, (sx*hw, sy+row-.27, .82), (.46, .12, .6), 3, .04, 2, Matrix.Rotation(math.radians(12), 3, 'X'))
            box(b, (sx*hw, sy+row-.36, 1.2 if top(sy) > 1.35 else 1.08), (.24, .09, .15), 3, .03, 2)
    R = Matrix.Rotation(math.radians(-68), 4, 'X'); T = Matrix.Translation((-.42*hw, fw-.5, belt(fw)-.02))
    q = bmesh.ops.create_circle(b, segments=16, radius=.18, matrix=T @ R)
    for y in (wb_f, wb_r): cyl(b, (0, y, WR), .05, hw*1.6, 'X', 1, 8)
    from_bm(b, 'chassis', ['inner', 'steel', 'black', 'seat'], root, 35)
    # --- passages de roue (fond sombre)
    # --- détails : feux, calandre, plaques, rétros, poignées
    zN = P['noseZ']
    def surf_y(x, z, front=True):
        """position Y de la peau à l'avant/arrière pour (x,z)"""
        best = None
        for o in ('bumper_F', 'body', 'hood') if front else ('bumper_R', 'body', 'trunk'):
            ob = objs.get(o)
            if not ob: continue
            d = Vector((0, -1 if front else 1, 0)); org = Vector((x, (Lf+1) if front else (Lr-1), z))
            hit, loc, n, _ = ob.ray_cast(org, d)
            if hit and (best is None or (loc.y > best[0].y) == front): best = (loc.copy(), n.copy())
        return best
    EDGE = .007
    def patch(b, x0, x1, z0, z1, front, mi, off=.012, nx=6, nz=3, corner=.0, shape=None):
        vs = {}
        for a in range(nx+1):
            for c in range(nz+1):
                u, v = a/nx, c/nz; x = x0+(x1-x0)*u; z = z0+(z1-z0)*v
                if shape: x, z = shape(u, v, x, z)
                h = surf_y(x, z, front)
                if not h: continue
                e = 0 if (a in (0, nx) or c in (0, nz)) else off
                vs[a, c] = b.verts.new((x, h[0].y+((e+EDGE) if front else -(e+EDGE)), z))
        for a in range(nx):
            for c in range(nz):
                q = [vs.get(k) for k in ((a, c), (a+1, c), (a+1, c+1), (a, c+1))]
                if None in q: continue
                f = b.faces.new(q); f.material_index = mi
                f.normal_update()
                if (f.normal.y > 0) != front: f.normal_flip()
    det = bmesh.new(); lf = bmesh.new(); lr = bmesh.new()
    hx0, hx1, hz0, hz1 = P['head']; tx0, tx1, tz0, tz1 = P['tail']
    sl = P.get('slant', .04)
    for sd in (1, -1):
        shp = lambda u, v, x, z: (x, z+sl*u*(1 if sd else 1)-(.35*(hz1-hz0))*(1-u)*(1-v)*0)
        patch(det, sd*(hx0-.02), sd*(hx1+.018), hz0-.018, hz1+.018, True, 0, .008, 14, 5, shape=shp)
        patch(lf, sd*hx0, sd*hx1, hz0, hz1, True, 0, .022, 14, 5, shape=shp)
        patch(lr, sd*tx0, sd*tx1, tz0, tz1, False, 0, .018, 8, 3)
        if P.get('fog', True): patch(det, sd*hx0*1.02, sd*hx1*.92, zb(Lf)+.1, zb(Lf)+.2, True, 0, .02, 8, 4)
    gx, gz0, gz1 = P['grille']
    patch(det, -gx, gx, gz0, gz1, True, 0, .004, 12, 3)
    for k in range(P.get('bars', 4)):
        z = gz0+(gz1-gz0)*(k+.6)/P.get('bars', 4); patch(det, -gx*.97, gx*.97, z-.006, z+.006, True, 1, .02, 12, 2)
    patch(det, -gx*1.05, gx*1.05, zb(Lf)+.09, zb(Lf)+.2, True, 0, .02, 16, 4)
    def plate(pz, front):
        ys = [surf_y(0, z, front)[0].y for z in (pz, pz+.055, pz+.11)]; y = max(ys) if front else min(ys)
        box(det, (0, y+(.012 if front else -.012), pz+.055), (.52, .012, .11), 2, .004); box(det, (0, y+(.004 if front else -.004), pz+.055), (.55, .012, .14), 0)
    plate(P.get('plateF', zb(Lf)+.24), True)
    plate(P.get('plateR', (tz0+tz1)/2-.05), False)
    patch(det, -hw*.62, hw*.62, zb(Lr)+.05, zb(Lr)+.17, False, 0, .01, 10, 2)
    for sx in P.get('exh', (.5,)): cyl(det, (sx, Lr+.02, zb(Lr)+.09), .036, .16, 'Y', 1, 14); cyl(det, (sx, Lr-.062, zb(Lr)+.09), .029, .004, 'Y', 0, 14)
    from_bm(det, 'details', ['black', 'chrome', 'plate'], root, 50); from_bm(lf, 'light_F', ['lamp'], root, 50); from_bm(lr, 'light_R', ['tail'], root, 50)
    for sd, nm in ((-1, 'L'), (1, 'R')):
        b = bmesh.new(); my = ws0-.32 if not P.get('cabover') else ws0-.12; mx = sd*(half(my)*.93+.12); mz = belt(my)+.09
        vs = box(b, (mx, my, mz), (.21, .11, .14), 0, .035, 3);
        for v in vs: v.co.y += .05*abs(v.co.x-mx)/.1*-1 if v.co.y > my else 0
        box(b, (mx, my-.056, mz), (.165, .006, .1), 1); box(b, (mx-sd*.13, my, mz-.05), (.12, .05, .03), 2)
        from_bm(b, 'mirror_'+nm, ['paint', 'chrome', 'black'], root, 40)
    b = bmesh.new()
    for sd in (1, -1):
        for y in ([d1+.16, d2+.2] if four else [d1+.2]):
            hy = half(y); box(b, (sd*(hy*.982), y, zb(y)+(belt(y)-zb(y))*.83), (.035, .16, .026), 0, .01, 2)
    # essuie-glaces
    for x in (-.45, .12):
        y0, y1 = ws0-.05, ws0-.05-(ws0-ws1)*.35
        v0 = Vector((x*hw, y0, top(y0)+.065)); v1 = Vector(((x+.48)*hw, y1, top(y1)+.07)); mid = (v0+v1)/2; d = v1-v0
        box(b, mid, (.014, d.length, .014), 1, 0, 1, d.to_track_quat('Y', 'Z').to_matrix())
    from_bm(b, 'handles', ['trim', 'black'], root, 40)
    if P.get('taxi'):
        b = bmesh.new(); y = (ws1+rs1)/2+.1; z = top(y)+.1
        box(b, (0, y, z+.07), (.62, .2, .16), 0, .04, 2); box(b, (0, y, z-.02), (.7, .24, .03), 1, .01)
        from_bm(b, 'taxisign', ['sign', 'black'], root, 40)
    if P.get('spoiler'):
        b = bmesh.new(); y = Lr+.16; z = top(y)+.2
        vs = box(b, (0, y, z), (hw*1.72, .25, .032), 0, .012, 2)
        for v in vs: v.co.z += .1*(v.co.y-y)*-1.2
        for sx in (.55, -.55): box(b, (sx*hw, y+.03, z-.1), (.03, .15, .2), 1, .008)
        from_bm(b, 'spoiler', ['paint', 'black'], root, 40)
    if P.get('rails'):
        b = bmesh.new()
        for sd in (1, -1):
            y0, y1 = rs1+.1, ws1-.15; box(b, (sd*hw*(roofw-.05), (y0+y1)/2, top((y0+y1)/2)+.07), (.035, y1-y0, .03), 0, .01, 2)
            for y in (y0+.1, (y0+y1)/2, y1-.1): box(b, (sd*hw*(roofw-.05), y, top(y)+.04), (.03, .06, .06), 0)
        from_bm(b, 'rails', ['trim'], root, 40)
    for nm, y in (('F', wb_f), ('R', wb_r)):
        for s, sd in (('L', -1), ('R', 1)): wheel('wheel_'+nm+s, (sd*(half(y)-WW*.5-.012), y, WR), WR, WW, root, sd, P.get('spokes', 5), P.get('wstyle', 0))
    root['dims'] = [hw*2, Lf-Lr, max(top(y) for y in st)+.05]
    return root

def shift(d, **k): r = dict(d); r.update(k); return r
SEDAN = dict(front=2.32, rear=-2.3, axF=1.42, axR=-1.36, wr=.325, ww=.215, noseZ=.62, cabH=.5,
    top=[(-2.3, .93), (-1.75, .97), (-1.5, .985), (-.85, 1.36), (-.2, 1.42), (.3, 1.4), (1.02, .95), (1.5, .89), (2.1, .81), (2.32, .75)],
    belt=[(-2.3, .9), (-1.6, .945), (-.5, .93), (.9, .9), (1.6, .86), (2.1, .79), (2.32, .735)],
    half=[(-2.3, .8), (-1.9, .87), (-1.2, .905), (0, .91), (1.2, .9), (1.8, .87), (2.32, .78)],
    bottom=[(-2.3, .3), (-1.7, .2), (0, .17), (1.7, .19), (2.32, .24)],
    ws0=1.02, ws1=.3, rs1=-.85, rs0=-1.5, hood=2.12, trunk=-2.2, doors=(.86, -.14, -1.06), gl0=-1.28, gl1=.86, pillars=[-.14], roofw=.66,
    head=(.42, .74, .575, .69), tail=(.42, .76, .7, .84), grille=(.36, .56, .68), plateR=.72)
SPECS = {
 'sedan': SEDAN,
 'taxi': shift(SEDAN, taxi=True, spokes=8, bars=3),
 'coupe': dict(front=2.25, rear=-2.15, axF=1.38, axR=-1.28, wr=.345, ww=.265, noseZ=.52, cabH=.4, nose=.36, rakeF=.16,
    top=[(-2.15, .91), (-1.8, .93), (-1.55, .94), (-.75, 1.2), (-.2, 1.255), (.12, 1.235), (.98, .87), (1.5, .82), (2.0, .72), (2.25, .63)],
    belt=[(-2.15, .88), (-1.5, .91), (-.5, .85), (.9, .84), (1.4, .815), (1.95, .71), (2.25, .615)],
    half=[(-2.15, .84), (-1.7, .93), (-1.25, .96), (-.3, .905), (.5, .9), (1.3, .945), (1.8, .91), (2.25, .78)],
    bottom=[(-2.15, .26), (-1.6, .15), (0, .125), (1.7, .13), (2.25, .15)],
    ws0=.98, ws1=.12, rs1=-.75, rs0=-1.55, hood=2.0, trunk=-2.05, doors=(.72, -.52, -.52), four=False, gl0=-1.2, gl1=.76, pillars=[-.6], roofw=.62,
    head=(.44, .76, .5, .58), tail=(.36, .8, .7, .79), grille=(.38, .3, .43), bars=3, slant=.03, plateF=.2, plateR=.5, exh=(.5, .38, -.38, -.5), spoiler=True, spokes=5, wstyle=1, fog=True),
 'hatch': dict(front=2.02, rear=-1.92, axF=1.26, axR=-1.22, wr=.31, ww=.195, noseZ=.64, cabH=.54, nose=.3, rakeR=.12,
    top=[(-1.92, .98), (-1.86, 1.1), (-1.55, 1.42), (-.8, 1.49), (.15, 1.46), (.98, .98), (1.4, .9), (1.85, .82), (2.02, .77)],
    belt=[(-1.92, .96), (-1.2, .96), (-.3, .93), (.8, .9), (1.4, .86), (1.85, .8), (2.02, .755)],
    half=[(-1.92, .77), (-1.6, .84), (-1, .865), (0, .87), (1.2, .86), (1.7, .82), (2.02, .72)],
    bottom=[(-1.92, .3), (-1.5, .2), (0, .17), (1.5, .19), (2.02, .24)],
    ws0=.98, ws1=.15, rs1=-1.55, rs0=-1.88, hood=1.85, trunk=-1.88, doors=(.78, -.16, -.98), gl0=-1.45, gl1=.8, pillars=[-.16, -1.02], roofw=.7,
    head=(.4, .68, .6, .75), tail=(.55, .76, .72, .92), grille=(.3, .6, .68), bars=2, plateR=.62, spokes=7),
 'suv': dict(front=2.35, rear=-2.3, axF=1.42, axR=-1.4, wr=.385, ww=.25, noseZ=.82, cabH=.6, nose=.22, rakeR=.08, rakeF=.05, clad=True,
    top=[(-2.3, 1.2), (-2.24, 1.32), (-1.95, 1.7), (-1.0, 1.77), (.2, 1.74), (.98, 1.2), (1.5, 1.13), (2.15, 1.04), (2.35, .96)],
    belt=[(-2.3, 1.16), (-1.2, 1.16), (0, 1.13), (.9, 1.12), (1.5, 1.09), (2.15, 1.01), (2.35, .94)],
    half=[(-2.3, .88), (-1.9, .94), (-1, .965), (0, .965), (1.3, .96), (1.9, .93), (2.35, .84)],
    bottom=[(-2.3, .42), (-1.8, .31), (0, .28), (1.8, .3), (2.35, .36)],
    ws0=.98, ws1=.2, rs1=-1.95, rs0=-2.26, hood=2.18, trunk=-2.26, doors=(.82, -.16, -1.12), gl0=-1.95, gl1=.84, pillars=[-.16, -1.16], roofw=.74,
    head=(.5, .8, .82, .96), tail=(.68, .86, .86, 1.1), grille=(.44, .72, .94), bars=5, plateR=.72, plateF=.5, spokes=6, rails=True),
 'van': dict(front=2.55, rear=-2.65, axF=1.75, axR=-1.55, wr=.35, ww=.225, noseZ=.85, cabH=.95, nose=.2, tailr=.06, rakeF=.12, rakeR=0,
    top=[(-2.65, 2.22), (-2.5, 2.27), (0, 2.3), (.9, 2.26), (1.85, 1.3), (2.2, 1.14), (2.42, 1.02), (2.55, .92)],
    belt=[(-2.65, 1.25), (0, 1.25), (1.4, 1.22), (1.9, 1.16), (2.2, 1.06), (2.42, .98), (2.55, .9)],
    half=[(-2.65, .95), (-2.4, .985), (0, .99), (1.6, .985), (2.1, .95), (2.55, .84)],
    bottom=[(-2.65, .34), (-2.2, .27), (0, .25), (2, .27), (2.55, .33)],
    ws0=1.85, ws1=.95, rs1=-2.62, rs0=-2.64, hood=2.42, trunk=-2.64, noRear=True, doors=(1.62, .5, .5), four=False, gl0=.5, gl1=1.6, panel=.55, pillars=[.52], roofw=.86, extra=[-1.2],
    head=(.55, .82, .78, 1.0), tail=(.84, .93, .9, 1.35), grille=(.46, .72, .9), bars=3, plateR=.6, plateF=.45, seats=(0,), spokes=6, engine=True, step=.17),
}
SPECS['van']['tail'] = (.8, .92, .9, 1.35)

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
            wheel(f'wheel_{nm}{s}', (sd*(hw-w*.5), y, r), r, w*(1.9 if k in dual else 1), root, sd, 8, 0)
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
    from_bm(g, 'glass', ['glass'], root, 35)
    d = bmesh.new(); box(d, (0, L+.015, 2.8), (1.7, .03, .28), 0, .01); box(d, (0, L+.03, .55), (2.4, .12, .3), 1, .04, 2); box(d, (0, -L-.03, .55), (2.4, .12, .3), 1, .04, 2)
    box(d, (0, -1.5, H+.12), (1.7, 2.2, .26), 2, .08, 2); box(d, (0, 2.4, H+.08), (1.2, 1.2, .18), 2, .06, 2)
    box(d, (0, L+.095, .55), (.52, .01, .12), 3); box(d, (0, -L-.095, .55), (.52, .01, .12), 3)
    for sd in (1, -1): box(d, (sd*(hw+.18), L+.12, 2.25), (.16, .12, .42), 0, .03, 2); box(d, (sd*(hw+.05), L+.06, 2.5), (.3, .04, .04), 0)
    from_bm(d, 'details', ['black', 'trim', 'paint2', 'plate'], root, 35)
    d = bmesh.new(); box(d, (0, L+.034, 2.8), (1.4, .012, .17), 0); from_bm(d, 'sign', ['sign'], root, 35)
    a = bmesh.new(); z = bmesh.new()
    for sd in (1, -1):
        box(a, (sd*.95, L+.015, .86), (.42, .05, .17), 0, .02, 2); box(z, (sd*1.05, -L-.012, 1.0), (.2, .05, .42), 0, .02, 2)
    from_bm(a, 'light_F', ['lamp'], root, 35); from_bm(z, 'light_R', ['tail'], root, 35)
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
    from_bm(g, 'glass', ['glass'], root, 35)
    d = bmesh.new(); box(d, (0, y1+.02, 1.15), (hw*1.3, .06, .62), 0, .02)
    for k in range(4): box(d, (0, y1+.055, .95+.14*k), (hw*1.24, .02, .035), 2, .008)
    box(d, (0, y1+.05, .62), (hw*2.02, .22, .34), 1, .05, 2); box(d, (0, y1+.165, .62), (.52, .01, .12), 3)
    for sd in (1, -1):
        box(d, (sd*(hw+.2), y1-.25, 1.95), (.2, .1, .5), 0, .03, 2); box(d, (sd*(hw+.06), y1-.25, 2.1), (.3, .03, .03), 0)
        box(d, (sd*(hw+.01), y0+.62, 1.45), (.03, .2, .04), 0)
    from_bm(d, 'details', ['black', 'trim', 'chrome', 'plate'], root, 35)
    a = bmesh.new()
    for sd in (1, -1): box(a, (sd*hw*.78, y1+.17, .68), (.42, .03, .17), 0, .015, 2)
    from_bm(a, 'light_F', ['lamp'], root, 35)
    return o
def rear_lights(root, y, hw, z):
    a = bmesh.new()
    for sd in (1, -1): box(a, (sd*hw*.8, y-.02, z), (.36, .05, .14), 0, .015, 2)
    from_bm(a, 'light_R', ['tail'], root, 35)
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
    from_bm(d, 'ribs', ['steel', 'inner', 'sign'], root, 35)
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
        root = BUILD[n](); tri = sum(len(p.vertices)-2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons)
        os.makedirs(OUT, exist_ok=True)
        bpy.ops.export_scene.gltf(filepath=f'{OUT}/{n}.glb', export_format='GLB', export_apply=True, export_texcoords=False, export_extras=True, export_animations=False, export_yup=True)
        os.makedirs(OUT+'/../../out/blend', exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(f'{OUT}/../../out/blend/{n}.blend'))
        print('OK', n, 'tris', tri, os.path.getsize(f'{OUT}/{n}.glb')//1024, 'Ko', flush=True)
