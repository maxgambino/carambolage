// Lampes : halos des phares, des feux arrière et des lampadaires, et la liste des sources qui éclairent la rue (voir Optique dans lumiere.js)
import * as THREE from 'three';
import { V3, clamp } from './lib.js';

const N = 220, _a = new V3(), _d = new V3(), _c = new V3(), BLANC = [1, .93, .78], ROUGE = [1, .07, .025], CHAUD = [1, .8, .52];
/** centre des lampes d'un modèle fusionné, lu dans ses sommets lumineux : { av: [gauche, droite], ar: [gauche, droite], tout } */
function lampes(g) {
  if (g.userData.lampes) return g.userData.lampes; const p = g.attributes.position, c = g.attributes.aCol, z = [0, 1, 2, 3, 4].map(() => ({ v: new V3(), n: 0 })), add = (k, i) => { z[k].v.x += p.getX(i); z[k].v.y += p.getY(i); z[k].v.z += p.getZ(i); z[k].n++; };
  for (let i = 0; i < p.count; i++) { if (c.getW(i) * 6 < .25) continue; const r = c.getX(i) ** 2, v = c.getY(i) ** 2, x = p.getX(i), Z = p.getZ(i), rouge = r > v * 5; add(4, i); if (Math.abs(x) < .3) continue; if (rouge && Z > .8) add(x < 0 ? 2 : 3, i); else if (!rouge && v > .25 && Z < -.8) add(x < 0 ? 0 : 1, i); }
  const f = q => q.n ? q.v.divideScalar(q.n) : null; return g.userData.lampes = { av: [f(z[0]), f(z[1])], ar: [f(z[2]), f(z[3])], tout: f(z[4]) };
}
export class Lampes {
  constructor(scene) {
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3)); g.setIndex([0, 1, 2, 0, 2, 3]); const ia = k => { const a = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4); a.setUsage(THREE.DynamicDrawUsage); g.setAttribute(k, a); return a; };
    this.p = ia('i0'); this.c = ia('i1'); this.g = g; this.n = 0; g.instanceCount = 0;
    const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexShader: 'attribute vec4 i0, i1; varying vec2 vP; varying vec3 vC; void main() { vP = position.xy; vC = i1.rgb; vec4 v = viewMatrix * vec4( i0.xyz, 1. ); float s = i0.w * ( 1. - v.z * .009 ); v.xyz *= 1. - min( .35 / max( - v.z, .5 ), .4 ); v.xy += position.xy * s * vec2( i1.w, 1. ); gl_Position = projectionMatrix * v; }',
      fragmentShader: 'varying vec2 vP; varying vec3 vC; void main() { float d = dot( vP, vP ), a = exp( - d * 26. ) + exp( - d * 5.5 ) * .16 + exp( - abs( vP.y ) * 34. - vP.x * vP.x * 5. ) * .22; gl_FragColor = vec4( vC * a * smoothstep( 1., .55, d ), 1. ); }' });
    this.o = new THREE.Mesh(g, m); this.o.frustumCulled = false; this.o.renderOrder = 1.5; scene.add(this.o);
  }
  pose(v, s, c, k, l = 1) { if (this.n >= N || k < .01) return; const i = this.n++ * 4, p = this.p.array, q = this.c.array; p[i] = v.x; p[i + 1] = v.y; p[i + 2] = v.z; p[i + 3] = s; q[i] = c[0] * k; q[i + 1] = c[1] * k; q[i + 2] = c[2] * k; q[i + 3] = l; }
  /** une fois par image, avant le rendu */
  image(F, W, cam, opt) {
    this.n = 0; const src = [], cp = cam.position; cam.getWorldDirection(_c); const vu = (x, y, z, m) => (x - cp.x) * _c.x + (y - cp.y) * _c.y + (z - cp.z) * _c.z > m;
    for (const v of F.list) {
      const e = v.pos.distanceTo(cp); if (e > 210 || v.exploded) continue; const u = v.mat.userData.u, L = lampes(v.M.body); _d.set(0, 0, -1).applyQuaternion(v.quat); const f = ((cp.x - v.pos.x) * _d.x + (cp.z - v.pos.z) * _d.z) / Math.max(e, 1), on = u.uLamp.value, ar = u.uTail.value, pr = clamp(.2 + e / 30, .28, 1);
      if (f > .05 && on) for (const q of L.av) if (q) this.pose(_a.copy(q).applyQuaternion(v.quat).add(v.pos), .85 * pr, BLANC, 1.9 * f * f * pr, 1.25);
      if (f < -.05 && ar) for (const q of L.ar) if (q) this.pose(_a.copy(q).applyQuaternion(v.quat).add(v.pos), (.34 + ar * .07) * (e > 12 ? .8 : 1), ROUGE, (ar > 2 ? 2.4 : .75) * -f, 1.3);
      if (on && L.av[0] && L.av[1] && e < 95 && vu(v.pos.x, v.pos.y, v.pos.z, -22)) { _a.copy(L.av[0]).add(L.av[1]).multiplyScalar(.5).applyQuaternion(v.quat).add(v.pos).addScaledVector(_d, .25); src.push({ e: e - (v.player ? 200 : 0), x: _a.x, y: _a.y + .1, z: _a.z, dx: _d.x, dy: _d.y - .075, dz: _d.z, cos: .82, R: 38, c: BLANC, k: 3 }); }
      if (ar > 2 && e < 40 && L.ar[0] && L.ar[1]) { _a.copy(L.ar[0]).add(L.ar[1]).multiplyScalar(.5).applyQuaternion(v.quat).add(v.pos).addScaledVector(_d, -.3); src.push({ e: e + 12, x: _a.x, y: _a.y, z: _a.z, dx: -_d.x, dy: -.1, dz: -_d.z, cos: .2, R: 7, c: ROUGE, k: 1.1 }); }
    }
    const l = W.inst.lamp?.[0]; if (l) { const T = lampes(l.geometry).tout; for (const o of W.props) if (T && o.t === 'lamp' && !o.hidden) { const dx = o.x - cp.x, dz = o.z - cp.z, e = Math.hypot(dx, dz); if (e > 230 || !vu(o.x, o.y + 5, o.z, -9)) continue; const droit = _a.set(0, 1, 0).applyQuaternion(o.q).y > .9; if (!droit) continue; _a.copy(T).multiplyScalar(o.s || 1).applyQuaternion(o.q); _a.x += o.x; _a.y += o.y; _a.z += o.z; this.pose(_a, 1.05, CHAUD, 1.1, 1.1); if (e < 60) src.push({ e: e + 14, x: _a.x, y: _a.y - .2, z: _a.z, dx: 0, dy: -1, dz: 0, cos: .35, R: 12, c: CHAUD, k: 1.6 }); } }
    this.p.needsUpdate = this.c.needsUpdate = true; this.g.instanceCount = this.n; src.sort((a, b) => a.e - b.e); opt.sources(src);
  }
}
