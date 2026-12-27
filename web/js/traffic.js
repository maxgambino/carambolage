// Circulation : chaque véhicule a un conducteur (distance de sécurité, temps de réaction, distraction, freinage d'urgence, embardée)
import { V3, clamp, lerp, rand, rng } from './lib.js';
import { SPEC } from './vehicles.js';
export const LANES = [1.95, 5.45, 8.95], STOP = 16.5;
export const MIX = ['sedan', 'hatch', 'suv', 'sedan', 'van', 'taxi', 'hatch', 'sedan', 'suv', 'hatch', 'taxi', 'truck', 'sedan', 'suv'], EDGE = 175;
const TURN = [[-19, 8.95], [-10.5, 9.1], [-5.7, 10.2], [-5.45, 21]];                       // virage à droite, tourné de 180° pour l'autre sens
const bez = t => { const u = 1 - t, k = [u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t]; return [0, 1].map(i => TURN.reduce((s, p, j) => s + p[i] * k[j], 0)); }, ARC = [...Array(25)].map((_, i) => bez(i / 24));
export const idm = (v, v0, gap, lv, a) => { const s = a.s0 + Math.max(0, v * a.T + v * (v - lv) / (2 * Math.sqrt(a.acc * 2.6))), r = v / Math.max(v0, .5); return a.acc * (1 - r ** 4 - (s / Math.max(gap, .15)) ** 2); };

export class Traffic {
  constructor(hooks) { this.h = hooks; this.n = 0; this.src = []; }
  car(type, road, dir, lane, along, sp) {
    const X = road === 'x', lat = X ? LANES[lane] * dir : -LANES[lane] * dir, heavy = SPEC[type].m > 3000, r = this.r, dis = r() < .46;
    const ai = { road, dir, lane, lat, v0: (heavy ? 13.5 : 15) + r() * 3, T: heavy ? .8 : .32 + r() * .42, s0: 1.5 + r() * 1.1, acc: heavy ? 1.1 : 1.7 + r() * .9, dis, react: dis ? 1.3 + r() * 1.4 : .4 + r() * .55, lock: r() < .4, mu: heavy ? .5 : .76, haz: r() < .75, horn: r() < .5, mode: 'drive', a: 0, look: 0, hzT: 0, ind: 0, lc: 2 + r() * 8, turn: X && this.flot === 'x' && lane === 2 && !heavy && r() < .28 && along * dir < -45 };
    const v = this.F.add(type, X ? along : lat, .02, X ? lat : along, X ? Math.atan2(-dir, 0) : Math.atan2(0, -dir), { speed: sp ?? ai.v0, ai }); v.grip = .98; this.measure(v); return v;
  }
  measure(v) { const q = v.quat, x = -2 * (q.x * q.z + q.w * q.y), z = -(1 - 2 * (q.x * q.x + q.y * q.y)), l = Math.hypot(x, z) || 1; v.fx = x / l; v.fz = z / l; const c = (v.box[0] + v.box[1]) / 2; v.cx = v.pos.x - v.fx * c; v.cz = v.pos.z - v.fz * c; v.hl = (v.box[1] - v.box[0]) / 2; v.hw = v.box[2]; }
  pick() { return MIX[this.r() * MIX.length | 0]; }
  /** met en place la rue pour un carrefour N : une rue roule au vert, le joueur arrive par l'autre, sa file attend au rouge et son approche est vide */
  reset(F, arrive, lite, N) {
    this.F = F; this.r = rng(this.seed = (this.seed || 2023) + 1); const r = this.r; this.cap = lite ? 46 : 62; this.src = []; this.n = 0; this.alert = false; const A = this.flot = N.flot, B = A === 'x' ? 'z' : 'x', pd = N.dir;
    for (const dir of [1, -1]) for (let l = 0; l < 3; l++) {
      const v0 = 14.2 - l * .5; let d = 20 - r() * 10, e = d + 14 + r() * 6;
      for (let i = 0; i < 3; i++) { const t = this.pick(), a = (e - v0 * arrive) * dir; if (Math.abs(a) < EDGE + 40) this.car(t === 'truck' ? 'suv' : t, A, dir, l, a, v0); e += 17 + r() * 8; }
      for (let i = 0; i < (lite ? 5 : 6); i++) { const t = N.lourds[`${dir},${l},${i}`] || this.pick(), big = SPEC[t].m > 3000 ? 7 : 0; d -= big / 2; const a = (d - v0 * arrive) * dir; if (Math.abs(a) < EDGE + 55) this.car(t, A, dir, l, a, v0); d -= 12.5 + big / 2 + r() * 5.5; }
      this.src.push({ road: A, dir, l, t: 0 });
    }
    const queue = (dir, l, n, from = STOP + 3) => { let z = from + r() * .8; for (let i = 0; i < n; i++) { let t = this.pick(); if (t === 'truck' || dir === pd && l === 1 && t === 'van') t = 'sedan'; const v = this.car(t, B, dir, l, -z * dir, 0); v.brake = .5; z += 2 * v.hl + 1.5 + r() * 1.6; } };
    queue(pd, 0, lite ? 2 : 4); queue(pd, 1, lite ? 2 : 3, STOP + 4); queue(pd, 2, lite ? 2 : 4); for (let l = 0; l < 3; l++) { queue(-pd, l, lite ? 2 : 3); this.src.push({ road: B, dir: -pd, l, t: 3 + r() * 6 }); }
  }
  spawn(dt) { for (const s of this.src) { if ((s.t -= dt) > 0 || this.F.list.length >= this.cap) continue; const p = -EDGE * s.dir, lat = (s.road === 'x' ? 1 : -1) * LANES[s.l] * s.dir; s.t = .4; let ok = true, last = null, dl = 1e9; for (const v of this.F.list) { const a = s.road === 'x' ? v.pos.x : v.pos.z, b = s.road === 'x' ? v.pos.z : v.pos.x; if (Math.abs(b - lat) > 2) continue; const d = (a - p) * s.dir; if (d < 13) { if (d > -90) ok = false; } else if (d < dl) { dl = d; last = v; } } if (!ok) continue; const v = this.car(this.pick(), s.road, s.dir, s.l, p); if (last) v.rb.setLinvel({ x: v.fx * Math.min(v.ai.v0, last.vel.length() + 5), y: 0, z: v.fz * Math.min(v.ai.v0, last.vel.length() + 5) }, true); s.t = s.road === this.flot ? .5 + rand(1.6) : 6 + rand(8); } }
  /** la voie visée est-elle libre entre a et b mètres devant ? */
  free(v, off, a, b) { for (const o of this.F.list) { if (o === v) continue; const dx = o.cx - v.cx, dz = o.cz - v.cz, al = dx * v.fx + dz * v.fz, la = -dx * v.fz + dz * v.fx; if (al > a - o.hl - v.hl && al < b + o.hl && Math.abs(la - off) < v.hw + o.hw + .25) return false; } return true; }
  see(v, a) {
    a.g = 1e3; a.gv = 0; a.hz = 1e3; a.hv = 0; const { fx, fz } = v;
    for (const o of this.F.list) {
      if (o === v) continue; const dx = o.cx - v.cx, dz = o.cz - v.cz, al = dx * fx + dz * fz; if (al < 0 || al > 75) continue; const la = -dx * fz + dz * fx, c = Math.abs(o.fx * fx + o.fz * fz), s = Math.abs(o.fx * fz - o.fz * fx), gap = al - v.hl - c * o.hl - s * o.hw, ov = o.vel.x * fx + o.vel.z * fz, ol = -o.vel.x * fz + o.vel.z * fx, bad = o.wrecked || ov < -1 && c > .6 || o.ai && o.ai.mode === 'stop', m = v.hw + s * o.hl + c * o.hw + (bad ? .3 : .15);
      let hit = Math.abs(la) < m; if (!hit && o.wrecked && Math.abs(ol) > 1.5) hit = Math.abs(la + ol * clamp(gap / Math.max(v.speed - ov, 2), 0, 1.6)) < m; if (!hit) continue;
      if (bad) { if (gap < a.hz) { a.hz = gap; a.hv = ov; } } else if (gap < a.g) { a.g = gap; a.gv = ov; }
    }
  }
  /** une explosion fait piler ceux qui arrivent et fuir ceux qui s'éloignent */
  scare(p, size) { for (const v of this.F.list) { const a = v.ai; if (!a || v.wrecked) continue; const dx = p.x - v.pos.x, dz = p.z - v.pos.z, d = Math.hypot(dx, dz); if (d > 38 * size) continue; if (dx * v.fx + dz * v.fz > -2) { if (a.mode === 'drive' && v.speed > 1) { a.boom = rand(.15, .7); } } else if (a.mode === 'drive' && v.speed > 3) { a.v0 = 19; a.acc = 3.2; a.T = .5; } } }
  /** l'accident du joueur : certains pilent pour regarder ou par réflexe */
  shock(p) { this.alert = true; for (const v of this.F.list) { const a = v.ai; if (!a || v.wrecked || a.road !== this.flot) continue; const d = (a.road === 'x' ? p.x - v.pos.x : p.z - v.pos.z) * a.dir; if (d > -6 && d < 75 && Math.random() < .5) a.boom = rand(.2, 1.6); if (!a.dis && Math.random() < .3) { a.dis = true; a.react = rand(1.1, 2.2); } } }
  bump(v) { const a = v.ai; if (!a) return; if (a.mode !== 'stop') a.mode = 'panic'; a.haz = true; }
  update(dt) {
    this.n++; for (const v of this.F.list) this.measure(v); this.spawn(dt);
    for (const v of [...this.F.list]) {
      const a = v.ai, u = v.mat.userData.u; if (!a || v.wrecked) continue; const X = a.road === 'x', p = X ? v.pos.x : v.pos.z, l = X ? v.pos.z : v.pos.x, side = X ? v.fz : v.fx, s = X ? a.dir : -a.dir, sp = Math.max(v.speed, 0), al = p * a.dir;
      if (al > 215 || al > 62 && a.mode === 'drive' && (a.road === this.flot || this.h.behind(v.pos)) && !this.h.visible(v.pos.x, v.pos.z)) { this.F.remove(v); continue; }
      // en temps normal chacun regarde la route ; après le choc, les distraits regardent l'accident et voient trop tard celui de devant qui pile
      if (a.g === undefined || (this.alert ? (a.look -= dt) < 0 : (this.n + v.id) % 3 === 0)) { this.see(v, a); a.look = a.dis ? rand(.25, a.react * .8) : .06; }
      let v0 = a.v0, acc; const st = Math.atan(6.5 * 2.7 / Math.max(sp * sp, 30));
      if (a.turn) { const d = -19 - al; if (a.arc === undefined) { a.ind = d < 45 ? 1 : 0; if (d > 0) v0 = Math.min(v0, Math.sqrt(30 + 4.5 * d)); else a.arc = 0; } if (a.arc !== undefined) v0 = 5.6; }
      acc = idm(sp, v0, a.g, a.gv, a); if (a.road !== this.flot && al < -STOP + .6) acc = Math.min(acc, idm(sp, v0, -STOP - al - v.hl + 1.2, 0, a));
      // danger inattendu : épave, véhicule arrêté, voiture en travers
      const sight = a.dis ? 14 + sp * .5 : 50; if (a.hz < sight) { a.hzT += dt; if (a.hzT > a.react || sp < 2) { const need = sp > a.hv ? (sp - Math.max(a.hv, -4)) ** 2 / (2 * Math.max(a.hz - 1, .2)) : 0; if (need > 3.4 && sp > 2 && a.mode === 'drive') { a.mode = 'panic'; if (a.horn) this.h.horn(v, rand(.5, 1.6)); } if (a.mode === 'panic' && need > 6.2 && !a.sw && sp > 5) { a.sw = 1; const w = X ? a.dir : -a.dir, c = [3.3, -3.3].map(o => [o, l + o * w]).filter(([o, L]) => Math.abs(L) < 10.2 && (L * a.lat > 0 || a.dis) && this.free(v, o, -2, a.hz + 7)); if (c.length) { const k = c[rand(c.length) | 0]; a.lat = k[1]; a.sw = 2; a.ind = Math.sign(k[0]); } } acc = Math.min(acc, idm(sp, v0, a.hz, Math.max(a.hv, 0), a)); } } else a.hzT = Math.max(0, a.hzT - dt);
      if (a.boom !== undefined && (a.boom -= dt) < 0) { a.boom = undefined; if (a.mode === 'drive') { a.mode = 'panic'; if (a.horn) this.h.horn(v, rand(.3, .9)); } }
      if (a.mode === 'drive' && !a.turn && sp > 6 && Math.abs(al) > 34 && (a.lc -= dt) < 0) { a.lc = 3 + rand(7); if (a.g < 22 && a.gv < a.v0 - 1.2) for (const o of [-1, 1]) { const L = a.lane + o; if (L < 0 || L > 2 || a.chg || !this.free(v, 3.5 * o, -9, 15)) continue; a.chg = .7; a.ind = o; a.nl = L; break; } }
      if (a.chg) { a.chg -= dt; if (a.chg <= 0) { a.chg = 0; a.lane = a.nl; a.lat = Math.sign(a.lat) * LANES[a.nl]; a.off = 2.2; } } if (a.off > 0 && (a.off -= dt) <= 0) a.ind = 0;
      if (a.mode === 'panic' && a.sw === 2 && !a.spun && Math.abs(side) > .13 && sp > 7) { a.spun = true; if (Math.random() < .5) { a.lost = rand(-1, 1) < 0 ? -1 : 1; v.grip = .72; } }   // contre-braquage trop fort : perte de contrôle
      if (a.mode === 'panic') { v.brake = a.lost ? .3 : a.sw === 2 ? a.mu * .42 : a.lock ? 1.25 : a.mu; v.drive = 0; if (sp < .4) { a.mode = 'stop'; a.t = 0; } }
      else if (a.mode === 'stop') { v.brake = .8; v.drive = 0; a.t += dt; }
      else { a.a = lerp(a.a, clamp(acc, -a.mu * 9.6, a.acc), 1 - Math.exp(-dt * 7)); if (sp < .35 && acc < .25) { v.brake = .45; v.drive = 0; a.t = (a.t || 0) + dt; } else { a.t = 0; v.drive = a.a > 0 ? a.a + sp * .02 : 0; v.brake = a.a < -.12 ? -a.a / 9.81 : 0; } }
      if (a.arc !== undefined) { while (a.arc < 24) { const q = ARC[a.arc], dx = q[0] * a.dir - v.pos.x, dz = q[1] * a.dir - v.pos.z; if (Math.hypot(dx, dz) < 4.2) a.arc++; else break; } if (a.arc >= 24) { a.turn = false; a.arc = undefined; a.road = 'z'; a.lane = 1; a.lat = -LANES[1] * a.dir; a.off = .8; } else { const q = ARC[a.arc], dx = q[0] * a.dir - v.pos.x, dz = q[1] * a.dir - v.pos.z, L = Math.hypot(dx, dz); v.steer = lerp(v.steer, clamp(Math.atan(2 * 2.7 * (-dx * v.fz + dz * v.fx) / (L * L)), -.55, .55), 1 - Math.exp(-dt * 12)); } }
      else if (a.lost && a.mode === 'panic') v.steer = lerp(v.steer, a.lost * .5, 1 - Math.exp(-dt * 9)); else v.steer = lerp(v.steer, clamp((-(l - a.lat) * (a.sw === 2 ? .11 : .045) - side * 1.05) * s, -st, st), 1 - Math.exp(-dt * 14));
      u.uTail.value = v.brake > .06 ? 3.4 : 1; const on = (U_t + v.id * .37) % .78 < .42 ? 1 : 0, hz = (a.mode === 'stop' || a.t > 2.5 && a.hz < 14) && a.haz && a.t > .7; u.uBlink.value.set(hz || a.ind < 0 ? on : 0, hz || a.ind > 0 ? on : 0);
    } U_t += dt;
  }
}
let U_t = 0;
