// Circulation du circuit : deux sens, trois voies par sens, créée loin devant le joueur et retirée derrière lui
import { clamp, lerp, rand, rng } from './lib.js';
import { SPEC } from './vehicles.js';
import { LANES, idm } from './traffic.js';
const MIX = ['sedan', 'hatch', 'suv', 'sedan', 'van', 'taxi', 'hatch', 'sedan', 'suv', 'hatch', 'taxi', 'truck', 'sedan', 'suv', 'van', 'bus', 'hatch', 'sedan', 'tanker'], LOIN = 300;
export class Flux {
  /** h : visible(x, z), horn(v, durée) */
  constructor(h) { this.h = h; this.n = 0; }
  pose(F, p, d0, lite, dense = 1) { this.F = F; this.p = p; this.cap = lite ? 12 : 16; this.dense = dense; this.r = rng(this.seed = (this.seed || 77) + 1); this.L = []; for (const dir of [1, -1]) for (let l = 0; l < 3; l++) this.L.push({ dir, l, c: d0 + 150 + this.r() * 150 }); }
  car(type, d, dir, lane) {
    const r = this.r, lourd = SPEC[type].m > 3000, l = LANES[lane] * dir, o = this.p.at(d, l), v0 = (lourd ? 15 : 17.5) + r() * 3 - lane;
    const v = this.F.add(type, o.x, o.y + .03, o.z, Math.atan2(-o.fx * dir, -o.fz * dir), { speed: v0, ai: { flux: true, dir, lane, lat: l, v0, d, T: .9 + r() * .5, s0: 2.5, acc: lourd ? 1.1 : 2, mu: lourd ? .5 : .78, react: .35 + r() * .6, haz: 0, horn: r() < .7, a: 0, mode: 'drive' } }); v.grip = 1.1; if (lourd) v.rb.setDominanceGroup(1); return v;
  }
  bump(v) { const a = v.ai; if (a) { a.haz = Math.max(a.haz, 4); a.peur = 1.2; } }
  scare(p, size) { for (const v of this.F.list) if (v.ai && v.pos.distanceTo(p) < 45 * size) v.ai.peur = rand(1.5, 4); }
  shock() { }
  /** dj = distance parcourue par le joueur ; v.tr = repère de piste de chaque véhicule, tenu à jour par Course */
  update(dt, dj) {
    this.n++; const F = this.F, p = this.p; let nb = 0;
    for (const v of [...F.list]) {
      const a = v.ai; if (!a) { if (v.wrecked && !v.cr) { const e = p.ecart(p.idx(dj) * p.pas, v.tr.s); v.vieux = (v.vieux || 0) + dt; if ((e < -45 || e > 330 || v.vieux > 30) && !this.h.visible(v.pos.x, v.pos.z)) F.remove(v); } continue; } if (!a.flux) continue; nb++;
      const e = p.ecart(p.idx(dj) * p.pas, v.tr.s); if (e < -80 || e < -22 && !this.h.visible(v.pos.x, v.pos.z) || e > LOIN + 70) { F.remove(v); continue; }
      const sp = Math.max(v.speed, 0), D = a.dir; let g = 1e3, gv = 0, evite = 0;
      for (const o of F.list) { if (o === v || !o.tr) continue; const ds = p.ecart(v.tr.s, o.tr.s) * D; if (ds < 0 || ds > 80) continue; const ov = o.va * D, dl = o.tr.l - v.tr.l; if (Math.abs(dl) > v.hw + o.hw + .25) continue; const gap = ds - v.hl - o.hl; if (o.cr && ov < -5) { if (gap / (sp - ov) < 1.7) { evite = dl * D > 0 ? -1 : 1; if (a.horn) { a.horn = false; this.h.horn(v, rand(.6, 1.6)); } } continue; } if (gap < g) { g = gap; gv = ov; } }
      let acc = idm(sp, a.v0, g, Math.max(gv, 0), a); if (evite) acc = Math.min(acc, -5); if (a.peur > 0) { a.peur -= dt; acc = Math.min(acc, -6.5); }
      if (acc < -5 && gv < 3 && g < 60) { a.t = (a.t || 0) + dt; if (a.t < a.react) acc = Math.max(acc, -.5); else a.haz = 3; } else a.t = Math.max(0, (a.t || 0) - dt); a.a = lerp(a.a, clamp(acc, -a.mu * 9.6, a.acc), 1 - Math.exp(-dt * 8));
      if (sp < .35 && acc < .25) { v.brake = .45; v.drive = 0; } else { v.drive = a.a > 0 ? a.a + sp * .02 : 0; v.brake = a.a < -.12 ? -a.a / 9.81 : 0; }
      const dec = evite * 1.5; a.dec = lerp(a.dec || 0, dec, 1 - Math.exp(-dt * 3)); const o = p.at(v.tr.s + D * (6 + sp * .5), a.lat + a.dec * D, _o), dx = o.x - v.pos.x, dz = o.z - v.pos.z, L2 = dx * dx + dz * dz; v.steer = lerp(v.steer, clamp(Math.atan(2 * 2.7 * (-dx * v.fz + dz * v.fx) / L2), -.4, .4), 1 - Math.exp(-dt * 12));
      if (a.haz > 0) a.haz -= dt; const u = v.mat.userData.u, on = (this.n / 60 + v.id * .37) % .78 < .42 ? 1 : 0; u.uTail.value = v.brake > .06 ? 3.4 : 1; u.uBlink.value.set(a.haz > 0 ? on : 0, a.haz > 0 ? on : 0);
    }
    for (const q of this.L) {
      q.c += q.dir * 17 * dt * .8; if (q.c < dj + 60) q.c = dj + LOIN; if (nb >= this.cap || q.c > dj + LOIN) continue; const s = q.c, l = LANES[q.l] * q.dir; let ok = true; for (const v of F.list) if (v.tr && Math.abs(p.ecart(v.tr.s, s)) < 14 && Math.abs(v.tr.l - l) < 2.6) { ok = false; break; }
      const o = p.at(s, l, _o); if (ok && !(q.c < dj + LOIN - 40 && this.h.visible(o.x, o.z))) { let t = MIX[this.r() * MIX.length | 0]; if (q.dir > 0 && q.l < 2 && SPEC[t].m > 3000) t = 'suv'; if (t === 'tanker' && F.list.some(v => v.S.fuel)) t = 'truck'; const v = this.car(t, s, q.dir, q.l); this.h.repere(v); nb++; } q.c += (150 + this.r() * 200) / this.dense * (q.l === 1 ? 1.25 : 1);
    }
  }
}
const _o = {};
