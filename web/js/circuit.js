// Le circuit exporté depuis Blender : décor, mer, mobilier affiché au voisinage, physique de la piste et des murs. Même contrat que World.
import * as THREE from 'three';
import RAPIER from '../lib/rapier.js';
import { V3, Q4, M4, lit, U } from './lib.js';
import { CIEL_GLSL } from './lumiere.js';
import { maille, K, SOL } from './world.js';
import { G_CAR, G_STATIC, G_DEBRIS, G_PROP, grp } from './vehicles.js';
import { Piste } from './piste.js';
const ARBRE = new Set(['tree', 'palm']), A = 'assets/', _m = new M4(), _v = new V3(), _s = new V3(), up = new V3(0, 1, 0), _p = new M4(), _f = new THREE.Frustum(), _b = new THREE.Sphere();
export async function chargeCircuit(renderer, progress) {
  const r = await fetch(A + 'circuit.bin'); if (!r.ok) throw new Error('circuit.bin : ' + r.status); const tot = +r.headers.get('content-length') || 14e6, rd = r.body.getReader(), l = []; let n = 0; for (; ;) { const { done, value } = await rd.read(); if (done) break; l.push(value); n += value.length; progress(Math.min(.92, n / tot * .92)); }
  const bin = await new Response(new Blob(l).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(), J = await (await fetch(A + 'circuit.json')).json(), t = await new THREE.TextureLoader().loadAsync(A + 'tex/sunhc.png'); t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; progress(1); return { bin, J, t };
}
export class Circuit {
  constructor(ville, C) {
    this.ville = ville; this.C = C; const D = ville.D, T = D.T, { vtx, gu, mats, nrm } = ville.kit, { bin, J } = C; this.J = J; this.sun = ville.sun; this.sunDir = ville.sunDir; this.g = new THREE.Group(); this.g.visible = false; ville.scene.add(this.g); this.statics = []; this.props = []; this.byCol = new Map();
    // sols : la lumière cuite est portée par les sommets, vMapUv.x × 4 = distance à l'axe
    const f = vtx.frag + 'uniform sampler2D tGrunge; uniform sampler2D tUsure; float gCr, gEau, gBit;', bl = vtx.maps.replace(/\s*radiance \*=[^;]+;/, ' radiance *= clamp( dot( bL, vec3( .333 ) ) * 3.5, .12, 1. ) * ( .08 + .92 * ciel( vSunW ) );'), macro = k => `{ vec2 q = vSunW.xz; float a = texture2D( map, q * .031 ).r, b = texture2D( map, q.yx * .011 + .37 ).r; diffuseColor.rgb *= .72 + ( a + b ) * ${k}; vec3 g = texture2D( tGrunge, q / 19. ).rgb, g2 = texture2D( tGrunge, q.yx / 31. + .23 ).rgb; diffuseColor.rgb *= .62 + g.g * .42 + g2.g * .34; gCr = max( g.r, g2.r * .7 ); }`, sol = (o, e) => lit(new THREE.MeshStandardMaterial(o), { ...vtx, metal: '', emissive: '', maps: bl, frag: f, uniforms: gu, ...e });
    const route = sol({ map: T.asC, normalMap: T.asN, roughnessMap: T.asR, normalScale: nrm(.8) }, { color: macro('1.15') + `{ float c = abs( vMapUv.x * 4. ), w = abs( fract( ( c - 1.9 ) / 3.55 ) - .5 ) * 3.55, on = step( c, 11.4 ); diffuseColor.rgb *= 1. + on * ( .1 * exp( - pow( ( w - .95 ) / .3, 2. ) ) - .13 * exp( - w * w / .12 ) ); diffuseColor.rgb *= ( 1. - .62 * gCr ) * vec3( 1.2, 1.2, 1.22 ); }` + SOL.usure('vMapUv * 4.') + SOL.eau, norm: SOL.norm, fin: SOL.fin, rough: 'roughnessFactor *= .88; roughnessFactor = mix( roughnessFactor, .42, gCr * .8 );' + SOL.rugo });
    const pave = sol({ map: T.pvC, normalMap: T.pvN, roughness: .82 }, { color: macro('.75') + 'diffuseColor.rgb *= 1. - .3 * gCr;', rough: '' }), marque = sol({ map: T.paint, roughness: .55, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 }, { color: '', rough: '', frag: vtx.frag }), tache = sol({ map: T.stain, roughness: .35, transparent: true, opacity: .55, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2 }, { color: '', rough: '', frag: vtx.frag });
    const M = [...mats, route, pave, marque, tache];
    for (const m of J.meshes) { const o = new THREE.Mesh(maille(bin, J.ib, m), M); o.castShadow = m.name.startsWith('ville'); o.receiveShadow = true; o.matrixAutoUpdate = false; o.renderOrder = m.name === 'marques' ? 0 : m.name === 'taches' ? -1 : -2; o.layers.enable(1); this.g.add(o); if (o.castShadow) this.statics.push(o); } C.bin = null;
    // la mer : deux houles croisées, reflets du ciel et du soleil
    const eau = lit(new THREE.MeshStandardMaterial({ color: 0x0a2a30, roughness: .1, metalness: 0, envMapIntensity: 1.25 }), { key: 'eau', uniforms: { tVague: { value: T.plN }, tCiel: { value: T.ciel } }, frag: 'uniform sampler2D tVague;' + CIEL_GLSL, maps: 'vec3 rE = inverseTransformDirection( reflect( - geometryViewDir, geometryNormal ), viewMatrix ); rE.y = abs( rE.y ) + .04; radiance = cielVers( normalize( rE ), uSunDir );', norm: `{ vec2 q = vSunW.xz; float d = length( vSunW - cameraPosition ); vec2 n = ( texture2D( tVague, q * .045 + uTime * vec2( .011, .007 ) ).xy + texture2D( tVague, q.yx * .071 - uTime * vec2( .013, .009 ) ).xy + texture2D( tVague, q * .19 + uTime * vec2( -.03, .04 ) ).xy * .7 - 1.35 ) * 1.3 / ( 1. + d * .009 ); normal = normalize( ( viewMatrix * vec4( normalize( vec3( n.x, 1., n.y ) ), 0. ) ).xyz ); }`, out: '{ float fr = pow( 1. - max( dot( normalize( vViewPosition ), normal ), 0. ), 3. ); outgoingLight = mix( outgoingLight, outgoingLight * vec3( .8, .95, 1. ), 1. - fr ); }' });
    const e = new THREE.Mesh(new THREE.PlaneGeometry(3600, 3600).rotateX(-Math.PI / 2), eau); e.position.set(0, J.mer, 0); e.receiveShadow = false; e.renderOrder = -3; e.layers.enable(1); this.g.add(e);
    // mobilier : seules les pièces proches sont envoyées à la carte graphique
    const quai = new Piste(J, 1), qp = {}; for (const p of J.props) if (p.t === 'tree') { quai.proj(p.x, -p.y, -1, qp); if (quai.bord(qp.s, qp.l) === 'quai') p.t = 'palm'; }      // platanes en ville, palmiers sur le quai
    this.by = {}; J.props.forEach(p => (this.by[p.t] ??= []).push(p)); this.inst = {}; for (const [t, l] of Object.entries(this.by)) { const n = Math.min(l.length, 110), mk = (g, m) => { const im = new THREE.InstancedMesh(g, m, n); im.castShadow = t !== 'plaque' && t !== 'avaloir'; im.receiveShadow = true; im.frustumCulled = false; im.count = 0; im.onBeforeShadow = () => { im.count = im.userData.pres; }; im.onAfterShadow = () => { im.count = im.userData.tout; }; this.g.add(im); return im; }; this.inst[t] = ville.pieces(t).map(q => mk(...q)); }
    this.sens(1);
  }
  sens(d) { return this.piste = d > 0 ? this.p1 ??= new Piste(this.J, 1) : this.p2 ??= new Piste(this.J, -1); }
  montre(o) { this.g.visible = o; if (o) { const h = this.J.sunh; U.tSunH.value = this.C.t; U.uSunH.value.set(h.S, h.cy, h.max, 1); } }
  physics() {
    this.pw?.free(); const W = this.pw = new RAPIER.World({ x: 0, y: -9.81, z: 0 }), P = this.p1 ??= new Piste(this.J, 1), J = this.J, G = grp(G_STATIC, 0xffff), st = d => W.createCollider(d.setCollisionGroups(G).setFriction(.55).setRestitution(.05)); W.numSolverIterations = 6; this.props = []; this.byCol = new Map(); const o = {}, q = new Q4();
    // chaussée et trottoirs : un seul ruban, suivi au plus près
    const PR = { rue: [[11, 0], [11.03, .15], [17, .15]], quai: [[11, 0], [11.03, .15], [16.1, .15]], mur: [[11, 0], [11.4, 0], [17, 0]], pont: [[11, 0], [11.4, 0], [12.4, 0]], tunnel: [[11, 0], [11.03, .15], [12.4, .15]] }, V = [], I = [];
    for (let i = 0; i < P.n; i++) { const a = PR[P.zone[0][i]], b = PR[P.zone[1][i]], pr = [[-a[2][0], a[2][1]], [-a[1][0], a[1][1]], [-11, 0], [0, 0], [11, 0], b[1], b[2]], k = V.length / 3; for (const s of [i, i + 1]) for (const [l, h] of pr) { P.at(s * P.pas, l, o); V.push(o.x, o.y + h, o.z); } for (let j = 0; j < 6; j++) I.push(k + j, k + j + 1, k + j + 8, k + j, k + j + 8, k + j + 7); }
    st(RAPIER.ColliderDesc.trimesh(new Float32Array(V), new Uint32Array(I), RAPIER.TriMeshFlags.FIX_INTERNAL_EDGES));
    const pave = (s, L, l, w, y0, y1, u = true) => { P.at(s + L / 2, l, o); const y = u ? o.y : 0, h = (y1 - y0) / 2; q.setFromAxisAngle(up, Math.atan2(-o.fx, -o.fz)); return st(RAPIER.ColliderDesc.cuboid(w / 2, h, L / 2 + .06).setTranslation(o.x, y + (y0 + y1) / 2, o.z).setRotation(q)); };
    for (let s = 0; s < P.long; s += 8) pave(s, 8, 0, 24, -1.2, -.22);                                       // dessous plein : rien ne passe à travers le ruban
    for (let s = 0; s < P.long; s += 4) for (const c of [1, -1]) { const b = P.bord(s + 2, c), sec = c < 0 || !(b === 'mur' && s > J.droite.find(z => z[2] === 'quai')[0] && s < J.pont[0]);
      if (b === 'rue') pave(s, 4, c * 16.1, 1, -.5, 12); else if (b === 'quai') pave(s, 4, c * 15.85, .6, -.5, 1.05); else if (b === 'tunnel') { pave(s, 4, c * 12.3, 1, -.5, 7.2); c > 0 && pave(s, 4, 0, 26, 7.1, 7.6); } else { pave(s, 4, c * 11.68, .56, -.5, b === 'pont' ? 1.3 : .95); if (b === 'mur' && sec) pave(s, 4, c * 17.4, .8, -.5, 12); } }
    st(RAPIER.ColliderDesc.cuboid(900, 1, 900).setTranslation(0, J.mer - 2.6, 0));
    for (const [t, l] of Object.entries(this.by)) for (const p of l) {
      const b = { t, x: p.x, y: p.z ?? .15, z: -p.y, s: p.s || 1, q: new Q4().setFromAxisAngle(up, p.r), m: new M4() }; if (K[t] && !p.fixe) {
        const [m, cs] = K[t], rb = W.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(b.x, b.y + .004, b.z).setRotation(b.q).setAngularDamping(.4).setLinearDamping(.05)); for (const c of cs) { const d = c[0] === 'cyl' ? RAPIER.ColliderDesc.cylinder(c[1], c[2]).setTranslation(c[3], c[4], c[5]) : RAPIER.ColliderDesc.cuboid(c[1], c[2], c[3]).setTranslation(c[4], c[5], c[6]), k = W.createCollider(d.setMass(m / cs.length).setFriction(.6).setRestitution(.15).setCollisionGroups(grp(G_PROP, G_CAR | G_STATIC | G_PROP)), rb); this.byCol.set(k.handle, b); } rb.sleep(); b.rb = rb; }
      this.props.push(b); this.place(b);
    } this.par = {}; for (const b of this.props) (this.par[b.t] ??= []).push(b); return W;
  }
  place(o) { o.m.compose(_v.set(o.x, o.y, o.z), o.q, _s.setScalar(o.s)); }
  hide(o) { o.hidden = true; o.rb?.setEnabled(false); }
  feux() { }
  /** à chaque image, n'envoie que le mobilier utile : d'abord celui qui peut porter une ombre (seul dessiné dans la carte d'ombre), puis celui que la caméra voit ; un petit objet disparaît plus tôt qu'un arbre */
  montreMobilier(cam) {
    _f.setFromProjectionMatrix(_p.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)); const c = cam.position, s = this.sun.target.position;
    // ce qui se glisse entre l'objectif et la voiture suivie (tronc, lampadaire, voiture garée) s'efface au lieu de boucher l'image
    const f = this.suivi, vx = f ? f.x - c.x : 0, vz = f ? f.z - c.z : 0, vl = vx * vx + vz * vz, cache = (o, r) => { if (!f || vl > 400) return false; if (r === 1.1 && o.q.x * o.q.x + o.q.z * o.q.z > .03) { _v.set(0, 4.5 * o.s, 0).applyQuaternion(o.q); const a = o.x + _v.x - (c.x + f.x) / 2, b = o.y + _v.y - c.y, d = o.z + _v.z - (c.z + f.z) / 2; if (a * a + b * b + d * d < 22) return true; } const k = Math.max(-.15, Math.min(.72, ((o.x - c.x) * vx + (o.z - c.z) * vz) / (vl || 1))), a = c.x + vx * k - o.x, b = c.z + vz * k - o.z; return a * a + b * b < r * r; };
    this.garees = []; for (const t in this.par) { const im = this.inst[t], g = im[0].geometry, r = (g.boundingSphere || (g.computeBoundingSphere(), g.boundingSphere)).radius, h = ARBRE.has(t) ? 7 : r + 1, R = Math.min(240, 70 + r * 60), max = im[0].instanceMatrix.count, loin = [], rc = t[0] === 'g' ? 2.1 : ARBRE.has(t) ? 1.1 : Math.min(r, .8); let n = 0;
      for (const o of this.par[t]) { if (o.hidden || n >= max || cache(o, rc)) continue; const dx = o.x - s.x, dz = o.z - s.z; if (dx * dx + dz * dz < 3600) { for (const q of im) q.setMatrixAt(n, o.m); n++; if (t[0] === 'g') this.garees.push(o); continue; } const a = o.x - c.x, b = o.z - c.z; if (a * a + b * b > R * R) continue; _b.center.set(o.x, o.y + (ARBRE.has(t) ? 4 : r * .6), o.z); _b.radius = h; if (_f.intersectsSphere(_b)) loin.push(o); }
      const pres = n; for (const o of loin) { if (n >= max) break; for (const q of im) q.setMatrixAt(n, o.m); n++; } for (const q of im) { q.userData.tout = q.count = n; q.userData.pres = pres; q.instanceMatrix.needsUpdate = true; } }
  }
  sync() { for (const o of this.props) if (o.rb && !o.hidden && !o.rb.isSleeping()) { const a = o.rb.translation(), b = o.rb.rotation(); o.x = a.x; o.y = a.y; o.z = a.z; o.q.set(b.x, b.y, b.z, b.w); this.place(o); } }
  shadowAt(p) { const s = this.sun; s.target.position.set(Math.round(p.x / 2) * 2, 0, Math.round(p.z / 2) * 2); s.position.copy(s.target.position).addScaledVector(this.sunDir, 95); }
}
