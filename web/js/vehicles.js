// Véhicules : modèle Blender fusionné, suspension à rayons, froissage de la tôle, pièces détachables
import * as THREE from 'three';
import RAPIER from '../lib/rapier.js';
import { V3, Q4, M4, clamp, lerp, rand, merge, uber, lit, U } from './lib.js';

// belt : hauteur de caisse, cab : [zAvant, zArrière, demi-largeur, hauteur] de l'habitacle (repère three, avant = -z)
export const SPEC = {
  sedan: { m: 1350, val: 18000, hp: 30, belt: .92, cab: [-.85, 1.35, .68, 1.44] }, taxi: { m: 1400, val: 21000, hp: 30, belt: .92, cab: [-.85, 1.35, .68, 1.44] },
  coupe: { m: 1320, val: 60000, hp: 60, belt: .86, cab: [-.7, 1.3, .64, 1.27] }, hatch: { m: 1080, val: 12000, hp: 26, belt: .94, cab: [-.8, 1.75, .68, 1.5] },
  suv: { m: 2000, val: 34000, hp: 40, belt: 1.15, cab: [-.8, 2.2, .76, 1.79] }, van: { m: 2300, val: 27000, hp: 42, belt: 1.25, cab: [-1.5, 2.62, .9, 2.3] },
  truck: { m: 7500, val: 85000, hp: 95, belt: 1.05, bottom: .5, cab: [-4.05, 4.1, 1.22, 3.5] }, bus: { m: 11000, val: 220000, hp: 130, belt: 1.4, cab: [-5.55, 5.55, 1.26, 3.05] },
  tanker: { m: 13000, val: 260000, hp: 70, belt: 1.1, bottom: .5, cab: [-5.25, 5.1, 1.15, 3.1], fuel: true },
};
export const G_CAR = 0x0001, G_STATIC = 0x0002, G_DEBRIS = 0x0004, G_PROP = 0x0008;
export const grp = (m, f) => (m << 16) | f;
const LOOSE = { hood: 7, trunk: 7, bumper_F: 5, bumper_R: 5, door_FL: 9, door_FR: 9, door_RL: 10, door_RR: 10, mirror_L: 1.6, mirror_R: 1.6, spoiler: 7, taxisign: 5, rails: 9 };
const PAINTS = [0x8d9196, 0x1b1d20, 0xc9c9c4, 0x2a3f63, 0x6d1414, 0x3b4a3f, 0xb8b2a2, 0x14283a, 0x8a5a22, 0x55585c, 0xd9d7d0, 0x24523f];
export const models = {};

function split(name, root) {
  const meshes = [], glass = [], wheels = []; root.updateWorldMatrix(true, true);
  root.traverse(o => {
    if (!o.isMesh) return; let p = o; while (p.parent && p.parent.name !== name && p.parent.parent) p = p.parent;
    const part = p.name; o.userData.part = part;
    if (part.startsWith('wheel_')) { let w = wheels.find(w => w.name === part); if (!w) wheels.push(w = { name: part, pos: p.position.clone(), meshes: [] }); w.meshes.push(o); }
    else if (o.material.name === 'glass') glass.push(o); else meshes.push(o);
  });
  meshes.sort((a, b) => a.userData.part < b.userData.part ? -1 : 1); return { meshes, glass, wheels };
}
/** root : modèle complet ; low : version allégée affichée au loin */
export function prepareModel(name, root, low) {
  const { meshes, glass, wheels } = split(name, root), L = split(name, low);
  const body = merge(meshes), gl = glass.length ? merge(glass) : null;
  // soudure : sommets confondus de même normale partagent leur normale recalculée
  const P = body.attributes.position.array, N = body.attributes.normal.array, map = new Map(), n = P.length / 3, weld = new Uint32Array(n); let g = 0;
  for (let i = 0; i < n; i++) { const k = [P[i * 3], P[i * 3 + 1], P[i * 3 + 2]].map(v => Math.round(v * 2000)).join() + '|' + [N[i * 3], N[i * 3 + 1], N[i * 3 + 2]].map(v => Math.round(v * 6)).join(); let w = map.get(k); if (w === undefined) map.set(k, w = g++); weld[i] = w; }
  const mk = geo => { const p = geo.attributes.position.array, m = p.length / 3, a = new Float32Array(m * 3), f = (x, y, z, s) => { const h = (i, j, k) => { const t = Math.sin(i * 127.1 + j * 311.7 + k * 74.7 + s * 19.3) * 43758.5453; return t - Math.floor(t); }, X = Math.floor(x), Y = Math.floor(y), Z = Math.floor(z); let u = x - X, v = y - Y, w = z - Z; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); w = w * w * (3 - 2 * w); return lerp(lerp(lerp(h(X, Y, Z), h(X + 1, Y, Z), u), lerp(h(X, Y + 1, Z), h(X + 1, Y + 1, Z), u), v), lerp(lerp(h(X, Y, Z + 1), h(X + 1, Y, Z + 1), u), lerp(h(X, Y + 1, Z + 1), h(X + 1, Y + 1, Z + 1), u), v), w) * 2 - 1; };
    for (let i = 0; i < m; i++) { const x = p[i * 3], y = p[i * 3 + 1], z = p[i * 3 + 2]; for (let k = 0; k < 3; k++) a[i * 3 + k] = f(x * 4.2, y * 4.6, z * 4.2, k) * .7 + f(x * 10, y * 11, z * 10, k + 5) * .3; } return a; };
  const bb = new THREE.Box3().copy(body.boundingBox);
  // pare-brise feuilleté : triangles de vitre tournés vers l'avant, à l'avant de l'habitacle ; il reste en place, étoilé, quand les autres vitres tombent
  let pare = null; if (gl) { const q = gl.attributes.position.array, I = gl.index.array, z0 = SPEC[name].cab[0], k = []; for (let i = 0; i < I.length; i += 3) { const [a, b, c] = [I[i] * 3, I[i + 1] * 3, I[i + 2] * 3], u = [q[b] - q[a], q[b + 1] - q[a + 1], q[b + 2] - q[a + 2]], w = [q[c] - q[a], q[c + 1] - q[a + 1], q[c + 2] - q[a + 2]], nx = u[1] * w[2] - u[2] * w[1], ny = u[2] * w[0] - u[0] * w[2], nz = u[0] * w[1] - u[1] * w[0], l = Math.hypot(nx, ny, nz) || 1; if (Math.abs(nx) / l < .6 && (q[a + 2] + q[b + 2] + q[c + 2]) / 3 < z0 + (SPEC[name].m > 3000 ? .6 : 1.05) && Math.abs(nz) / l > .3) k.push(I[i], I[i + 1], I[i + 2]); } pare = new THREE.BufferAttribute(new Uint32Array(k), 1); }
  const W = wheels.map(w => { const geo = merge(w.meshes); return { name: w.name, pos: w.pos, geo, lo: merge(L.wheels.find(l => l.name === w.name).meshes), r: geo.boundingBox.max.y, front: w.pos.z < 0 }; });
  body.userData.parts.forEach(p => { const c = new V3(), b = new THREE.Box3(); for (let i = p.v0; i < p.v1; i++) b.expandByPoint(c.set(P[i * 3], P[i * 3 + 1], P[i * 3 + 2])); p.c = b.getCenter(new V3()); p.s = b.getSize(new V3()); });
  W.forEach((w, i) => w.k = name + i);
  /** voiture à l'arrêt en une seule géométrie (stationnement) : coque allégée, vitres sombres, roues */
  const garee = () => { const v = L.glass.map(m => { const c = new THREE.Mesh(m.geometry, new THREE.MeshStandardMaterial({ color: 0x05070a, roughness: .05, metalness: 0 })); c.name = 'vitre'; c.applyMatrix4(m.matrixWorld); c.updateMatrixWorld(); return c; }); return colle([[merge([...L.meshes, ...v]), null], ...W.map(w => [w.lo, w.pos])]); };
  return models[name] = { garee, name, body, low: merge(L.meshes), glass: gl, pare, eB: body.userData.ecrase, eG: gl && gl.userData.ecrase, weld, nw: g, noiseB: mk(body), noiseG: gl && mk(gl), wheels: W, bb, parts: body.userData.parts };
}

/** réunit des géométries déjà fusionnées, chacune décalée */
function colle(l) {
  const n = l.reduce((a, [g]) => a + g.attributes.position.count, 0), I = [], o = { position: [new Float32Array(n * 3), 3], normal: [new Float32Array(n * 3), 3], aCol: [new Uint8Array(n * 4), 4], aMat: [new Uint8Array(n * 4), 4] }; let v = 0;
  for (const [g, d] of l) { for (const k in o) o[k][0].set(g.attributes[k].array, v * o[k][1]); const c = g.attributes.position.count; if (d) for (let i = 0; i < c; i++) { o.position[0][(v + i) * 3] += d.x; o.position[0][(v + i) * 3 + 1] += d.y; o.position[0][(v + i) * 3 + 2] += d.z; } for (const i of g.index.array) I.push(i + v); v += c; }
  const g = new THREE.BufferGeometry(); for (const k in o) g.setAttribute(k, new THREE.BufferAttribute(...o[k], k[0] === 'a')); g.setIndex(I); g.computeBoundingBox(); g.computeBoundingSphere(); return g;
}
/** roues détaillées (roues.glb) : une géométrie par modèle et par côté ; étrier fixe et voile de vitesse à part */
export function monteRoues(R) {
  for (const M of Object.values(models)) { if (!R[M.name + '_R']) continue; const t = {};
    for (const w of M.wheels) { const c = w.pos.x > 0 ? 'D' : 'G', f = k => t[c + k] ??= ((g = R[M.name + '_R' + k]) => c === 'D' ? g : g.clone().rotateY(Math.PI))(); w.k = M.name + c; w.geo = f(''); w.lo = f('_lo'); w.etrier = f('_e'); w.voile = f('_d'); } }
}
const CAPR = 120, voileMat = () => lit(new THREE.MeshStandardMaterial({ color: 0x8d9094, metalness: .85, roughness: .36, transparent: true, depthWrite: false, side: THREE.DoubleSide }), { key: 'voile', vert: 'attribute float aF; varying float vF; varying vec3 vObj;', vmain: 'vF = aF; vObj = position;', frag: 'varying float vF; varying vec3 vObj;', color: 'float rv = length( vObj.yz ); diffuseColor.rgb *= .62 + .16 * sin( rv * 95. ) * sin( rv * 41. ); diffuseColor.a = vF;' });
const _v = new V3(), _v2 = new V3(), _q = new Q4(), _m = new M4(), _f = new V3(), _r = new V3(), _u = new V3(), _p = new V3(), _F = new V3(), _T = new V3(), _n = new V3(), Z0 = new M4().makeScale(0, 0, 0);
const glassMat = () => lit(new THREE.MeshPhysicalMaterial({ color: 0x0a0e10, roughness: .04, metalness: 0, transparent: true, opacity: .5, envMapIntensity: 1.35, specularIntensity: 1, side: THREE.DoubleSide, depthWrite: false }), { key: 'carglass', out: 'diffuseColor.a = clamp( opacity + pow( 1. - abs( dot( normalize( vViewPosition ), normal ) ), 3. ) * .5, 0., 1. );' });
/** vitrage étoilé puis pulvérisé : uP = point d'impact + force (0 à 1 étoile, au-delà verre blanchi) */
export const VITRE = { tFis: { value: null } };
const glassFele = () => { const u = { uP: { value: new THREE.Vector4(0, 1, -1, 0) }, tFis: VITRE.tFis }, m = lit(new THREE.MeshPhysicalMaterial({ color: 0x0a0e10, roughness: .06, metalness: 0, transparent: true, opacity: .5, envMapIntensity: 1.35, side: THREE.DoubleSide, depthWrite: false }), { key: 'carglassF', uniforms: u, vert: 'varying vec3 vObj;', vmain: 'vObj = position;', frag: 'varying vec3 vObj; uniform vec4 uP; uniform sampler2D tFis; float gF;',
  color: `{ vec3 n = abs( normalize( cross( dFdx( vObj ), dFdy( vObj ) ) ) ), q = vObj - uP.xyz; vec2 a = n.x > .6 ? q.zy : vec2( q.x, q.y * .6 + q.z * .8 ); vec2 uv = a / 1.5 + .5; float f = texture2D( tFis, uv ).r * step( max( abs( uv.x - .5 ), abs( uv.y - .5 ) ), .49 ) * smoothstep( 1.2, .4, length( a ) / ( .35 + uP.w ) ), w = max( 0., uP.w - 1. ); f = max( f, texture2D( tFis, ( n.x > .6 ? vObj.zy : vec2( vObj.x, vObj.y * .6 + vObj.z * .8 ) ) * 1.5 ).g * w * .9 * smoothstep( .9, .1, length( a ) ) + w * .12 * smoothstep( 1., .2, length( a ) ) ); gF = clamp( f, 0., 1. ); diffuseColor.rgb = mix( diffuseColor.rgb, vec3( .62, .68, .68 ), gF ); }`, rough: 'roughnessFactor = mix( roughnessFactor, .5, gF );',
  out: 'diffuseColor.a = clamp( opacity + pow( 1. - abs( dot( normalize( vViewPosition ), normal ) ), 3. ) * .5 + gF * .6, 0., 1. );' }); m.userData.u = u; return m; };
let sharedGlass = null;

export class Fleet {
  constructor(scene, world, hooks) {
    this.scene = scene; this.world = world; this.h = hooks; this.list = []; this.byCollider = new Map(); this.loose = []; this.ray = new RAPIER.Ray({ x: 0, y: 0, z: 0 }, { x: 0, y: -1, z: 0 });
    sharedGlass ??= glassMat(); this.wheelMat = uber(0xffffff, { dirt: .2 }); this.wheelInst = {}; this.eye = new V3(); const vm = voileMat();
    for (const m of Object.values(models)) for (const w of m.wheels) if (!this.wheelInst[w.k]) for (const [q, geo] of [['', w.geo], ['l', w.lo], ['o', w.lo], ['e', w.etrier], ['d', w.voile]]) { if (!geo) continue; let g = geo; if (q === 'd') { g = geo.clone(); g.setAttribute('aF', new THREE.InstancedBufferAttribute(new Float32Array(CAPR), 1)); } const im = new THREE.InstancedMesh(g, q === 'o' ? OMBRE : q === 'd' ? vm : this.wheelMat, CAPR); im.count = 0; im.visible = false; im.frustumCulled = false; im.castShadow = q === 'l' || q === 'o'; im.receiveShadow = q !== 'o'; if (q === 'd') im.renderOrder = .5; scene.add(im); this.wheelInst[w.k + q] = im; }
  }
  add(type, x, y, z, yaw, o = {}) {
    const M = models[type], S = SPEC[type], W = this.world, v = { type, M, S, m: o.m || S.m, hp: S.hp, dmg: 0, wrecked: false, exploded: false, burning: 0, steer: 0, drive: 0, brake: 0, grip: 1.25, speed: 0, crush: [0, 0, 0, 0], partDmg: {}, gone: {}, player: !!o.player, ai: o.ai || null, id: this.nid = (this.nid || 0) + 1, spin: 0, pos: new V3(x, y, z), quat: new Q4(), vel: new V3(), t: 0, glass: 1, prevV: new V3() };
    const q = _q.setFromAxisAngle(_v.set(0, 1, 0), yaw), bb = M.bb, hw = Math.min(bb.max.x, -bb.min.x), w = type === 'coupe' ? .93 : Math.min(hw, S.m > 3000 ? 1.25 : bb.max.x) - (S.m > 3000 ? 0 : .1); v.quat.copy(q);
    v.rb = W.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(x, y, z).setRotation(q).setLinearDamping(.03).setAngularDamping(.35).setCcdEnabled(!!o.player));
    const L = bb.max.z - bb.min.z, h = S.belt, b0 = S.bottom || .27, zc = (bb.max.z + bb.min.z) / 2, H = S.cab[3], com = S.m > 3000 ? .95 : .48, I = [v.m * (h * h * 1.6 + L * L) / 12, v.m * (4 * w * w + L * L) / 12, v.m * (4 * w * w + H * H) / 12 * 1.25];
    v.rb.setAdditionalMassProperties(v.m, { x: 0, y: com, z: zc }, { x: I[0], y: I[1], z: I[2] }, { x: 0, y: 0, z: 0, w: 1 }, true); v.com = com; v.zc = zc;
    const cd = (hx, hy, hz, cx, cy, cz, r) => { const c = W.createCollider(RAPIER.ColliderDesc.roundCuboid(hx - r, hy - r, hz - r, r).setTranslation(cx, cy, cz).setDensity(0).setFriction(.38).setRestitution(.06).setActiveEvents(RAPIER.ActiveEvents.CONTACT_FORCE_EVENTS).setContactForceEventThreshold(S.m * 24).setCollisionGroups(grp(G_CAR, G_CAR | G_STATIC | G_PROP)), v.rb); this.byCollider.set(c.handle, v); return c; };
    v.box = [bb.min.z + .04, bb.max.z - .04, w, b0, h]; v.c0 = cd(w, (h - b0) / 2, L / 2 - .04, 0, (h + b0) / 2, zc, .06);
    const [z0, z1, cw, ch] = S.cab; v.c1 = cd(cw, (ch - h + .1) / 2, (z1 - z0) / 2, 0, (ch + h - .1) / 2, (z0 + z1) / 2, .08);
    const paint = o.paint ?? (type === 'taxi' ? 0xd99a14 : type === 'bus' ? 0x1d5c86 : type === 'tanker' ? 0x7a1a12 : type === 'truck' ? PAINTS[(v.id * 7) % 12] : type === 'van' && v.id % 2 ? 0xd9d7d0 : PAINTS[(v.id * 5) % 12]);
    v.mat = uber(paint, { car: true, dirt: o.player ? .05 : rand(.05, .4) }); v.mesh = new THREE.Mesh(M.body, v.mat); v.mesh.receiveShadow = true; v.ombre = new THREE.Mesh(M.low, OMBRE); v.ombre.castShadow = true; v.mesh.add(v.ombre);
    if (M.glass) { v.gm = new THREE.Mesh(M.glass, sharedGlass); v.gm.renderOrder = 1; v.mesh.add(v.gm); }
    this.scene.add(v.mesh); v.wheels = M.wheels.map((w, i) => ({ i, on: true, w, x: w.pos.x, z: w.pos.z, y: w.r, rot: rand(6), n: 0, comp: .12, body: null }));
    if (o.speed) v.rb.setLinvel(_v.set(0, 0, -o.speed).applyQuaternion(q), true); this.list.push(v); return v;
  }
  remove(v) { this.byCollider.delete(v.c0.handle); this.byCollider.delete(v.c1.handle); this.world.removeRigidBody(v.rb); for (const w of v.wheels) if (w.body) this.world.removeRigidBody(w.body); this.scene.remove(v.mesh); v.mat.dispose(); if (v.own) { v.mesh.geometry.dispose(); } if (v.ownG) v.gm.geometry.dispose(); if (v.fele) v.fele.dispose(); this.list.splice(this.list.indexOf(v), 1); v.dead = true; }
  clear() { while (this.list.length) this.remove(this.list[0]); for (const l of this.loose) { this.world.removeRigidBody(l.rb); this.scene.remove(l.mesh); l.mesh.geometry.dispose(); l.mesh.material.dispose(); } this.loose.length = 0; }

  /** forces de roulement : appelé avant chaque pas physique */
  drive(dt) {
    for (const v of this.list) {
      const rb = v.rb; if (rb.isSleeping()) continue; const t = rb.translation(), r = rb.rotation(), lv = rb.linvel(), av = rb.angvel(); v.pos.set(t.x, t.y, t.z); v.quat.set(r.x, r.y, r.z, r.w); v.prevV.copy(v.vel.set(lv.x, lv.y, lv.z));
      _u.set(0, 1, 0).applyQuaternion(v.quat); _f.set(0, 0, -1).applyQuaternion(v.quat); _r.set(1, 0, 0).applyQuaternion(v.quat); v.up = _u.y; v.speed = v.vel.dot(_f); v.air = true;
      const nW = v.wheels.length, k = v.m * 9.81 / (nW * .12), c = 2 * .32 * Math.sqrt(k * v.m / nW); _F.set(0, 0, 0); _T.set(0, 0, 0); const cx = v.pos.x + _u.x * v.com + -_f.x * v.zc, cy = v.pos.y + _u.y * v.com - _f.y * v.zc, cz = v.pos.z + _u.z * v.com - _f.z * v.zc;
      if (_u.y > .25) for (const w of v.wheels) {
        if (!w.on) continue; const R = w.w.r, hy = R + .3; _p.set(w.x, hy, w.z).applyQuaternion(v.quat).add(v.pos); const ray = this.ray; ray.origin.x = _p.x; ray.origin.y = _p.y; ray.origin.z = _p.z; ray.dir.x = -_u.x; ray.dir.y = -_u.y; ray.dir.z = -_u.z;
        const len = R + .42, hit = this.world.castRay(ray, len, true, undefined, grp(G_CAR, G_STATIC | G_CAR), undefined, rb); if (!hit) { w.comp = lerp(w.comp, 0, .3); w.n = 0; continue; }
        v.air = false; const toi = hit.timeOfImpact, comp = Math.min(len - toi, .34); w.comp = comp;
        const px = _p.x - _u.x * toi - cx, py = _p.y - _u.y * toi - cy, pz = _p.z - _u.z * toi - cz;                                   // bras de levier
        const vx = lv.x + av.y * pz - av.z * py, vy = lv.y + av.z * px - av.x * pz, vz = lv.z + av.x * py - av.y * px, vu = vx * _u.x + vy * _u.y + vz * _u.z;
        let N = Math.max(0, k * comp - c * vu); N = Math.min(N, v.m * 9.81 * 2.2); w.n = N; let fx = _u.x * N, fy = _u.y * N, fz = _u.z * N;
        const st = w.w.front ? v.steer : 0, cs = Math.cos(st), sn = Math.sin(st), dx = _f.x * cs + _r.x * sn, dy = _f.y * cs + _r.y * sn, dz = _f.z * cs + _r.z * sn, sx = _r.x * cs - _f.x * sn, sy = _r.y * cs - _f.y * sn, sz = _r.z * cs - _f.z * sn;
        const vl = vx * dx + vy * dy + vz * dz, vs = vx * sx + vy * sy + vz * sz, me = v.m / nW / dt; let fs = -vs * me * .55, fl = v.drive * v.m / nW - vl * v.m / nW * .02; if (v.arcade) fs = fl = 0; else if (v.brake) fl += clamp(-vl * me * .6, -v.brake * N, v.brake * N);
        const mx = N * v.grip * (w.w.front ? 1 : v.arr ?? 1), l = Math.hypot(fs, fl); w.slip = l > mx && Math.abs(vs) + Math.abs(v.brake ? vl : 0) > 3 ? 1 : 0; if (l > mx) { fs *= mx / l; fl *= mx / l; } if (v.arcade) w.slip = v.glisse && !w.w.front ? 1 : 0;
        const ax = dx * fl + sx * fs, ay = dy * fl + sy * fs, az = dz * fl + sz * fs, lift = .62 * py; fx += ax; fy += ay; fz += az; const qy = lift; _F.x += fx; _F.y += fy; _F.z += fz;
        const nx = _u.x * N, ny = _u.y * N, nz = _u.z * N; _T.x += py * nz - pz * ny + qy * az - pz * ay; _T.y += pz * nx - px * nz + pz * ax - px * az; _T.z += px * ny - py * nx + px * ay - qy * ax;
        w.rot -= vl * dt / R;
      }
      if (!v.arcade && (_F.x || _F.y || _F.z)) { rb.applyImpulse(_v.copy(_F).multiplyScalar(dt), false); rb.applyTorqueImpulse(_v.copy(_T).multiplyScalar(dt), false); }
      if (v.wrecked && !v.air) v.brake = v.player ? .3 : v.lockW ?? .5;
    }
  }

  own(v) { if (v.own) return; v.own = true; const g = v.M.body, n = new THREE.BufferGeometry(); for (const k of ['position', 'normal', 'aMat']) { n.setAttribute(k, g.attributes[k].clone()); n.attributes[k].setUsage(THREE.DynamicDrawUsage); } n.setAttribute('aCol', g.attributes.aCol); n.setIndex(g.index); n.boundingSphere = g.boundingSphere.clone(); n.boundingSphere.radius += .6; v.mesh.geometry = n; v.rest = g.attributes.position.array; }
  /** enfonce la tôle autour de p (repère véhicule) dans la direction d */
  dent(v, p, d, depth, rad) {
    // le pli vient des crash-tests simulés dans Blender : à chaque direction de choc son champ d'écrasement, dosé par la profondeur
    this.own(v); const g = v.mesh.geometry, P = g.attributes.position.array, A = g.attributes.aMat.array, R = v.rest, N = v.M.noiseB, r2 = rad * rad, gros = v.m > 3000, mx = gros ? 1.1 : .98; let hit = false;
    const F = [Math.max(d.z, 0) / (gros ? 1 : .8), Math.max(-d.z, 0) / (gros ? .9 : .72), Math.max(d.x, 0) / .46, Math.max(-d.x, 0) / .46, Math.max(-d.y, 0) / .42], E = [1.2, 1.2, 1, 1, .8], K = [0, 1, 2, 3, 4].filter(k => F[k] * [.8, .72, .46, .46, .42][k] > .2), S = K.map(k => F[k] * E[k] / 127 * 1.15);
    const run = (P, R, N, A, C, seg) => { for (const [i0, i1] of seg) for (let i = i0; i < i1; i += 3) {
      const x = P[i] - p.x, y = (P[i + 1] - p.y) * .7, z = P[i + 2] - p.z, ax = x * d.x + y * d.y + z * d.z, q = x * x + y * y + z * z - ax * ax * .7; if (q >= r2) continue; hit = true; let w = 1 - q / r2; w *= w * (3 - 2 * w); const D = depth * w, a = D * (C ? .2 : .75), b = D * (C ? .07 : .3);
      let nx = P[i] + d.x * a + N[i] * b, ny = P[i + 1] + d.y * a + N[i + 1] * b, nz = P[i + 2] + d.z * a + N[i + 2] * b; if (C) for (let j = 0; j < K.length; j++) { const c = C[K[j]], t = S[j] * D; nx += c[i] * t; ny += c[i + 1] * t; nz += c[i + 2] * t; }
      let ex = nx - R[i], ey = ny - R[i + 1], ez = nz - R[i + 2]; const e = Math.hypot(ex, ey, ez); if (e > mx) { const s = mx / e; nx = R[i] + ex * s; ny = R[i + 1] + ey * s; nz = R[i + 2] + ez * s; }
      P[i] = nx; P[i + 1] = Math.max(ny, .06); P[i + 2] = nz; if (A) { const j = i / 3 * 4 + 3; A[j] = Math.min(255, A[j] + w * depth * 430); } } };
    // les pièces arrachées sont repliées en un point : on ne les déforme plus
    run(P, R, N, A, v.M.eB, v.seg || [[0, P.length]]); if (!hit) return; v.dirty = true; g.attributes.position.needsUpdate = g.attributes.aMat.needsUpdate = true;
    if (v.gm && v.gm.visible) { if (!v.ownG) { v.ownG = true; const s = v.M.glass, n = new THREE.BufferGeometry(); for (const k of ['position', 'normal']) n.setAttribute(k, s.attributes[k].clone()); n.setIndex(v.glass > 0 ? s.index : v.M.pare); n.boundingSphere = s.boundingSphere.clone(); v.gm.geometry = n; } run(v.gm.geometry.attributes.position.array, v.M.glass.attributes.position.array, v.M.noiseG, null, v.M.eG, [[0, v.gm.geometry.attributes.position.array.length]]); v.gm.geometry.attributes.position.needsUpdate = true; }
    // la boîte de collision suit l'écrasement
    const [z0, z1, w] = v.box, c = v.crush, ax = Math.abs(d.x) > Math.abs(d.z) * 1.3; if (ax) { if (d.x < 0) c[1] = Math.min(.32, c[1] + depth * .5); else c[0] = Math.min(.32, c[0] + depth * .5); } else if (Math.abs(d.z) > .3) { if (d.z > 0) c[2] = Math.min(.75, c[2] + depth * .6); else c[3] = Math.min(.65, c[3] + depth * .6); }
    const a = z0 + c[2], b = z1 - c[3], l = -w + c[0], q = w - c[1], he = v.c0.halfExtents(); v.c0.setHalfExtents({ x: (q - l) / 2 - .06, y: he.y, z: (b - a) / 2 - .06 }); v.c0.setTranslationWrtParent({ x: (q + l) / 2, y: (v.box[3] + v.box[4]) / 2, z: (a + b) / 2 });
  }
  /** étoile une vitre au point p (repère véhicule) ; tombe = les vitres trempées s'en vont, le pare-brise feuilleté reste */
  fissure(v, p, f, tombe) {
    if (!v.gm || !v.gm.visible) return; if (!v.fele) { v.gm.material = v.fele = glassFele(); const c = v.S.cab, L = clamp(p.z, c[0] - .2, c[1]); v.fele.userData.u.uP.value.set(clamp(p.x, -c[2], c[2]) * .8, lerp(v.S.belt, c[3], .55), tombe || p.z < c[0] + .6 ? c[0] + .35 : L, 0); } const q = v.fele.userData.u.uP.value; q.w = Math.min(2, q.w + f);
    if (tombe) { if (v.ownG) v.gm.geometry.setIndex(v.M.pare); else { const s = v.M.glass, n = new THREE.BufferGeometry(); v.ownG = true; for (const k of ['position', 'normal']) n.setAttribute(k, s.attributes[k].clone()); n.setIndex(v.M.pare); n.boundingSphere = s.boundingSphere.clone(); v.gm.geometry = n; } }
  }
  normals(v) {
    const g = v.mesh.geometry, P = g.attributes.position.array, N = g.attributes.normal.array, I = g.index.array, W = v.M.weld, S = this.acc && this.acc.length >= v.M.nw * 3 ? this.acc : (this.acc = new Float32Array(v.M.nw * 3)); S.fill(0, 0, v.M.nw * 3);
    for (let i = 0; i < I.length; i += 3) { const a = I[i] * 3, b = I[i + 1] * 3, c = I[i + 2] * 3, ux = P[b] - P[a], uy = P[b + 1] - P[a + 1], uz = P[b + 2] - P[a + 2], vx = P[c] - P[a], vy = P[c + 1] - P[a + 1], vz = P[c + 2] - P[a + 2], nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx; for (let k = 0; k < 3; k++) { const w = W[I[i + k]] * 3; S[w] += nx; S[w + 1] += ny; S[w + 2] += nz; } }
    for (let i = 0; i < W.length; i++) { const w = W[i] * 3, x = S[w], y = S[w + 1], z = S[w + 2], l = Math.hypot(x, y, z); if (l > 1e-9) { N[i * 3] = x / l; N[i * 3 + 1] = y / l; N[i * 3 + 2] = z / l; } } g.attributes.normal.needsUpdate = true; v.dirty = false;
  }
  /** ouvre une pièce sur sa charnière (capot, coffre, portière) sans l'arracher */
  ajar(v, name, ang) {
    const p = v.M.parts.find(p => p.name === name); if (!p || v.gone[name] || (v.aj ??= {})[name]) return; v.aj[name] = 1; this.own(v); if (!v.restOwn) { v.rest = v.rest.slice(); v.restOwn = true; } const g = v.mesh.geometry, door = name.startsWith('door'), hood = name === 'hood', hz = p.c.z + (hood ? .5 : -.5) * p.s.z, hy = p.c.y + p.s.y * .4, hx = p.c.x, t = door ? ang * Math.sign(p.c.x) : hood ? ang : -ang, c = Math.cos(t), s = Math.sin(t);
    for (const P of [g.attributes.position.array, v.rest]) for (let i = p.v0 * 3; i < p.v1 * 3; i += 3) { const x = P[i] - hx, y = P[i + 1] - hy, z = P[i + 2] - hz; if (door) { P[i] = hx + x * c + z * s; P[i + 2] = hz - x * s + z * c; } else { P[i + 1] = hy + y * c - z * s; P[i + 2] = hz + y * s + z * c; } } v.dirty = true; g.attributes.position.needsUpdate = true;
  }
  detach(v, name, kick = 3) {
    const p = v.M.parts.find(p => p.name === name); if (!p || v.gone[name] || this.loose.length > 90) return; v.gone[name] = 1; this.own(v); { const a = p.v0 * 3, b = p.v1 * 3; v.seg = (v.seg || [[0, v.mesh.geometry.attributes.position.array.length]]).flatMap(([x, y]) => b <= x || a >= y ? [[x, y]] : [[x, a], [b, y]].filter(q => q[1] > q[0])); } const g = v.mesh.geometry, P = g.attributes.position.array, n = p.v1 - p.v0, c = new V3(), b = new THREE.Box3(); for (let i = p.v0; i < p.v1; i++) b.expandByPoint(_v.set(P[i * 3], P[i * 3 + 1], P[i * 3 + 2])); b.getCenter(c); const s = b.getSize(new V3());
    const q = new THREE.BufferGeometry(), pp = new Float32Array(n * 3); for (let i = 0; i < n; i++) { const j = (p.v0 + i) * 3; pp[i * 3] = P[j] - c.x; pp[i * 3 + 1] = P[j + 1] - c.y; pp[i * 3 + 2] = P[j + 2] - c.z; P[j] = c.x; P[j + 1] = c.y; P[j + 2] = c.z; }
    if (v.dirty) this.normals(v); q.setAttribute('position', new THREE.BufferAttribute(pp, 3)); q.setAttribute('aCol', new THREE.BufferAttribute(g.attributes.aCol.array.slice(p.v0 * 4, p.v1 * 4), 4, true)); q.setAttribute('aMat', new THREE.BufferAttribute(g.attributes.aMat.array.slice(p.v0 * 4, p.v1 * 4), 4, true)); q.setIndex(Array.from(g.index.array.subarray(p.i0, p.i1), i => i - p.v0)); q.computeVertexNormals(); g.attributes.position.needsUpdate = true;
    const m = new THREE.Mesh(q, v.mat); m.castShadow = m.receiveShadow = true; const mat = v.mat.clone(); mat.onBeforeCompile = v.mat.onBeforeCompile; mat.customProgramCacheKey = v.mat.customProgramCacheKey; m.material = mat; this.scene.add(m); _p.copy(c).applyQuaternion(v.quat).add(v.pos);
    const rb = this.world.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(_p.x, _p.y, _p.z).setRotation(v.quat).setAngularDamping(.6).setLinearDamping(.08)); this.world.createCollider(RAPIER.ColliderDesc.cuboid(Math.max(s.x / 2 * .85, .03), Math.max(s.y / 2 * .85, .03), Math.max(s.z / 2 * .85, .03)).setMass(14).setFriction(.55).setRestitution(.25).setCollisionGroups(grp(G_DEBRIS, G_STATIC)), rb);
    _v.copy(p.c).sub(_v2.set(0, .5, 0)).normalize().applyQuaternion(v.quat); const lv = v.rb.linvel(); rb.setLinvel({ x: lv.x * .92 + _v.x * kick * rand(.6, 1.4), y: lv.y + kick * rand(.5, 1.5), z: lv.z * .92 + _v.z * kick * rand(.6, 1.4) }, true); rb.setAngvel({ x: rand(-6, 6), y: rand(-6, 6), z: rand(-6, 6) }, true); this.loose.push({ rb, mesh: m });
  }
  popWheel(v, w, kick = 4) { if (!w.on || this.loose.length > 90) return; w.on = false; _p.set(w.x, w.y, w.z).applyQuaternion(v.quat).add(v.pos); const lv = v.rb.linvel(); _v.set(Math.sign(w.x), .7, 0).applyQuaternion(v.quat); w.body = this.world.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(_p.x, Math.max(_p.y, .4), _p.z).setRotation(v.quat).setAngularDamping(.15)); this.world.createCollider(RAPIER.ColliderDesc.cylinder(.1, w.w.r).setRotation({ x: 0, y: 0, z: .7071, w: .7071 }).setMass(20).setFriction(.8).setRestitution(.5).setCollisionGroups(grp(G_DEBRIS, G_STATIC)), w.body); w.body.setLinvel({ x: lv.x + _v.x * kick, y: lv.y + _v.y * kick, z: lv.z + _v.z * kick }, true); }

  sync(dt) {
    for (const k in this.wheelInst) this.wheelInst[k].count = 0; let budget = 5;
    for (const v of this.list) {
      const t = v.rb.translation(), r = v.rb.rotation(); v.pos.set(t.x, t.y, t.z); v.quat.set(r.x, r.y, r.z, r.w); v.mesh.position.copy(v.pos); v.mesh.quaternion.copy(v.quat); if (v.penche) v.mesh.quaternion.multiply(_q.setFromEuler(_e.set(v.penche[1], 0, v.penche[0]))); if (v.dirty && budget-- > 0) this.normals(v); v.mesh.updateMatrix(); v.mesh.updateMatrixWorld(); const d2 = v.pos.distanceToSquared(this.eye), far = d2 > (this.leger ? 500 : 2500); v.ombre.visible = !v.own && !far; v.mesh.castShadow = v.own ? d2 < (this.leger ? 300 : 1200) : far; if (!v.own) v.mesh.geometry = far ? v.M.low : v.M.body;
      const loin = d2 > (this.leger ? 300 : 900); if (v.cache) continue; for (const w of v.wheels) { const kr = w.w.k, im = this.wheelInst[kr + (loin ? 'l' : '')], om = this.wheelInst[kr + 'o']; if (im.count >= CAPR) continue; if (w.body) { const a = w.body.translation(), b = w.body.rotation(); _m.compose(_p.set(a.x, a.y, a.z), _q.set(b.x, b.y, b.z, b.w), _v.set(1, 1, 1)); } else { w.y = lerp(w.y, w.w.r + w.comp - .12, .5); _q.setFromEuler(_e.set(w.rot, (w.w.front ? -v.steer : 0) + (w.toe || 0), w.tilt || 0, 'YXZ')); _m.compose(_p.set(w.x, w.y, w.z), _q, _v.set(1, 1, 1)).premultiply(v.mesh.matrixWorld); } im.setMatrixAt(im.count++, _m); if (loin) continue; if (om.count < CAPR) om.setMatrixAt(om.count++, _m); if (w.body || !w.w.etrier) continue;
        const vf = clamp((Math.abs(v.speed || 0) - 13) / 24, 0, 1) * .82, dm = this.wheelInst[kr + 'd'], em = this.wheelInst[kr + 'e']; if (vf > .02) { dm.geometry.attributes.aF.array[dm.count] = vf; dm.setMatrixAt(dm.count++, _m); }
        _q.setFromEuler(_e.set(w.w.front ? 1.2 : -1.2, (w.w.front ? -v.steer : 0) + (w.toe || 0), w.tilt || 0, 'YXZ')); em.setMatrixAt(em.count++, _m.compose(_p.set(w.x, w.y, w.z), _q, _v.set(1, 1, 1)).premultiply(v.mesh.matrixWorld)); }
    }
    for (const k in this.wheelInst) { const im = this.wheelInst[k]; im.visible = im.count > 0; im.instanceMatrix.needsUpdate = true; if (im.geometry.attributes.aF) im.geometry.attributes.aF.needsUpdate = true; }
    for (const l of this.loose) if (!l.rb.isSleeping()) { const a = l.rb.translation(), b = l.rb.rotation(); l.mesh.position.set(a.x, a.y, a.z); l.mesh.quaternion.set(b.x, b.y, b.z, b.w); }
  }
}
const _e = new THREE.Euler();   // l'ombre d'une voiture intacte vient de sa version allégée, invisible elle-même
const OMBRE = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false });
export { LOOSE };
