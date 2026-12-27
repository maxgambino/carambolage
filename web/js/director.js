// Caméra « réalisateur » : repère les chocs et explosions qui vont arriver dans le trafic, choisit un point de vue dégagé et y coupe juste avant
import * as THREE from 'three';
import RAPIER from '../lib/rapier.js';
import { V3, clamp, lerp, rand } from './lib.js';
const a_ = new V3(), b_ = new V3(), c_ = new V3(), d_ = new V3(), ray = new RAPIER.Ray({ x: 0, y: 0, z: 0 }, { x: 0, y: 0, z: 1 });
export class Director {
  constructor(o) { Object.assign(this, o); this.pos = new V3(); this.look = new V3(); this.focus = new V3(); this.reset(); }
  reset() { this.shot = null; this.idle = 0; this.next = 0; this.last = []; this.cuts = 0; this.hot = null; }
  /** signale un événement qui vient de se produire */
  note(p, w, v) { if (!this.hot || w > this.hot.w * (1 - this.hot.t)) this.hot = { p: p.clone(), w, v, t: 0 }; const s = this.shot; if (s && !s.hit && s.at.distanceTo(p) < 9) { s.hit = true; s.end = Math.max(s.end, s.t + 1.5); } }
  street(p) { const B = 11.6; return Math.abs(p.x) < B || Math.abs(p.z) < B || p.x > 0 && p.x < 44 && p.z < 0 && p.z > -44; }
  clear(from, to, skip) { a_.copy(to).sub(from); const L = a_.length(); a_.divideScalar(L); ray.origin = { x: from.x, y: from.y, z: from.z }; ray.dir = { x: a_.x, y: a_.y, z: a_.z }; const W = this.world(), F = this.fleet(); return !W.pw.castRay(ray, L, true, undefined, (1 << 16) | 3, undefined, undefined, c => { const v = F.byCollider.get(c.handle); return v ? !skip.includes(v) : true; }); }
  /** ce qui va se passer dans la seconde qui vient, noté selon l'énergie du choc */
  scan(P, fuses) {
    const L = this.fleet().list, out = [];
    for (const v of L) {
      if (v.burning > .25 && v.burning < 1.5) out.push({ s: v.S.fuel ? 95 : 34, t: v.burning, at: v.pos.clone(), a: v, boom: true }); const sp = v.vel.length(); if (sp < 5 || v.pos.y > 3) continue; const ux = v.vel.x / sp, uz = v.vel.z / sp;
      for (const o of L) { if (o === v || o.wrecked && v.wrecked && sp < 9) continue; const rx = o.cx - v.cx, rz = o.cz - v.cz, wx = v.vel.x - o.vel.x, wz = v.vel.z - o.vel.z, w2 = wx * wx + wz * wz; if (w2 < 25 || rx * rx + rz * rz > 900) continue; const tc = (rx * wx + rz * wz) / w2; if (tc < 0 || tc > 2.2) continue; const mx = rx - wx * tc, mz = rz - wz * tc, al = Math.abs(ux * o.fx + uz * o.fz), wid = v.hw + lerp(o.hl, o.hw, al) * .85; if (mx * mx + mz * mz > wid * wid) continue; const w = Math.sqrt(w2), t = tc - (v.hl + lerp(o.hw, o.hl, al)) / w; if (t < .2 || t > 1.7) continue; const br = Math.max(0, w - (v.ai && !v.wrecked ? v.brake * 7 * t : 0)); if (br < 4) continue;
        out.push({ s: br * (1 + Math.min(v.m, 9000) / 9000) * (o.wrecked ? 1 : 1.35) * (v === P || o === P ? .6 : 1), t, at: new V3(v.cx + ux * (sp * t + v.hl * .8), .8, v.cz + uz * (sp * t + v.hl * .8)), a: v, b: o }); }
    }
    for (const f of fuses) if (f.p && f.t > .1) out.push({ s: 60, t: f.t, at: f.p.clone(), boom: true });
    if (this.hot && this.hot.t < .3 && this.hot.w > 9) out.push({ s: this.hot.w * .8, t: 0, at: this.hot.p.clone(), a: this.hot.v });
    for (const e of out) for (const q of this.last) if (q.distanceTo(e.at) < 7) e.s *= .75; return out.sort((x, y) => y.s - x.s);
  }
  /** cherche une place de caméra dans la rue, sans rien devant */
  place(e, kind) {
    const L = this.fleet().list, big = e.boom ? (e.s > 80 ? 24 : 15) : e.a && e.a.m > 3000 || e.b && e.b.m > 3000 ? 13 : 8.5, skip = [e.a, e.b], tgt = c_.copy(e.at).setY(1.1), best = { s: -1e9 }, vx = e.a && !e.boom ? e.a.vel.x : 0, vz = e.a && !e.boom ? e.a.vel.z : 0, vl = Math.hypot(vx, vz), off = rand(6.28);
    for (let i = 0; i < 26; i++) {
      const an = off + i * 2.39996, r = big * (kind === 'crane' ? rand(1.5, 2.2) : rand(.8, 1.35)), h = kind === 'crane' ? rand(6.5, 11) : i % 3 === 0 ? rand(3, 4.6) : rand(.55, 1.7); d_.set(tgt.x + Math.sin(an) * r, h, tgt.z + Math.cos(an) * r); if (!this.street(d_)) continue;
      let s = rand(1.5), bad = false; for (const v of L) { const dx = v.cx - d_.x, dz = v.cz - d_.z; if (h < v.S.cab[3] + .8 && Math.hypot(dx, dz) < v.hl + 1.3) { bad = true; break; } } if (bad) continue;
      if (vl > 3) { const ux = vx / vl, uz = vz / vl, rx = d_.x - e.a.pos.x, rz = d_.z - e.a.pos.z, al = rx * ux + rz * uz, la = Math.abs(rx * uz - rz * ux); if (h < 3 && al > -3 && al < vl * 2 + 6 && la < e.a.hw + 2) continue; const face = -((tgt.x - d_.x) * ux + (tgt.z - d_.z) * uz) / r; s += 2.2 - Math.abs(face - .45) * 2.4; }     // trois quarts face à celui qui arrive
      if (!this.clear(tgt, d_, skip)) continue; if (e.a && !e.boom && e.a.pos.distanceTo(tgt) > 5 && !this.clear(b_.copy(e.a.pos).setY(1.2), d_, skip)) s -= 2; s -= Math.abs(Math.hypot(d_.x - tgt.x, d_.z - tgt.z) - big) * .06; if (s > best.s) { best.s = s; best.p = d_.clone(); }
    } return best.p;
  }
  /** dernier plan : vue d'ensemble sur le plus gros tas, pendant le compte à rebours de fin */
  final() { const c = new V3(); let n = 0; for (const v of this.fleet().list) if (v.wrecked && Math.hypot(v.pos.x, v.pos.z) < 45) { const w = v.exploded || v.player ? 3 : 1; c.addScaledVector(v.pos, w); n += w; } if (!n) return; c.divideScalar(n); if (Math.abs(c.x) > 9 && Math.abs(c.z) > 9) Math.abs(c.x) < Math.abs(c.z) ? c.x = 0 : c.z = 0; c.y = 1; if (this.start({ at: c, s: 5, t: 0 }, 'crane')) { this.shot.end = 6; this.next = 9; } }
  start(e, kind) {
    const s = { e, kind, t: 0, at: e.at.clone(), end: 0, hit: false, fov: 44, seed: rand(100) };
    if (kind === 'chase') { const v = e.a; s.end = e.t + 1.9; s.fov = 62; this.pos.set(v.pos.x - v.vel.x / v.vel.length() * (v.hl + 4.4), v.S.cab[3] + .75, v.pos.z - v.vel.z / v.vel.length() * (v.hl + 4.4)); if (!this.street(this.pos)) return false; }
    else { const p = this.place(e, kind); if (!p) return false; this.pos.copy(p); s.end = kind === 'crane' ? 4.2 : kind === 'detail' ? 3 : e.t + 1.9; s.fov = kind === 'crane' ? 50 : e.boom ? 50 : 43; }
    this.shot = s; this.cuts++; this.last.push(s.at); if (this.last.length > 3) this.last.shift(); this.look.copy(e.a && kind !== 'crane' ? a_.copy(e.a.pos).lerp(e.at, .5) : e.at); this.look.y = Math.max(this.look.y, .9); this.focus.copy(e.at); return true;
  }
  /** renvoie true si le réalisateur tient la caméra ; false : caméra de la voiture du joueur */
  update(rdt, G, P, busy) {
    if (this.hot) this.hot.t += rdt; const s = this.shot; if (busy) { this.shot = null; this.idle = -.6; return false; }
    if (s) { s.t += rdt; if (s.t >= s.end || s.t > 6.5) { this.shot = null; this.idle = 0; this.next = 0; } }
    if ((this.next -= rdt) <= 0 && G.state === 'crash') {
      this.next = .12; const E = this.scan(P, G.fuses), e = E[0], cur = this.shot; if (e) this.idle = Math.max(this.idle, .01); const own = this.idle > (this.cuts ? .7 : 1.3);
      if (e && (cur ? (cur.hit || cur.kind === 'crane' || cur.kind === 'detail') && cur.t > 1.9 && e.s > 11 : own && e.s > 9)) for (const q of E.slice(0, 3)) { const kind = q.a && q.b && !q.a.wrecked && q.t > .75 && Math.random() < .4 ? 'chase' : 'side'; if (this.start(q, kind) || this.start(q, 'side')) break; }
      else if (!cur && this.idle > 3) { const W = this.fleet().list.filter(v => v.wrecked && !v.player); if (W.length) { if (this.wide = !this.wide) { const c = new V3(); W.forEach(v => c.add(v.pos)); c.divideScalar(W.length); c.x = clamp(c.x, -30, 30); c.z = clamp(c.z, -45, 20); c.y = 1; if (Math.abs(c.x) > 9 && Math.abs(c.z) > 9) c.z = 0; this.start({ at: c, s: 5, t: 0 }, 'crane'); } else { const v = W.sort((a, b) => (b.exploded ? 2 : 0) + b.vel.length() * .4 + rand(1.5) - (a.exploded ? 2 : 0) - a.vel.length() * .4)[0]; this.start({ at: v.pos.clone(), a: v, s: 5, t: 0 }, 'detail'); } } }
    }
    if (!this.shot) { this.idle += rdt; return false; }
    const S = this.shot, e = S.e, k = r => 1 - Math.exp(-rdt * r); S.slow = e.s > 15 && !S.hit && S.kind !== 'crane' && S.kind !== 'detail' && e.t - S.sim < .22; S.sim = (S.sim || 0) + rdt * G.ts;
    if (e.a && !e.a.dead && S.kind !== 'crane') { const m = clamp(S.sim / Math.max(e.t, .3), 0, 1); c_.copy(e.a.pos); if (e.b && !e.b.dead) c_.lerp(e.b.pos, .3 + .2 * m); if (!e.boom && !S.hit) c_.lerp(e.at, .35); } else c_.copy(e.at); c_.y = clamp(c_.y + .7, .9, 6);
    if (S.kind === 'chase' && !S.hit && e.a.vel.length() > 3 && !e.a.wrecked) { const v = e.a, q = v.vel.length(); d_.set(v.pos.x - v.vel.x / q * (v.hl + 4.4), v.S.cab[3] + .75, v.pos.z - v.vel.z / q * (v.hl + 4.4)); if (this.street(d_)) this.pos.lerp(d_, k(10)); c_.set(v.pos.x + v.vel.x / q * 9, 1, v.pos.z + v.vel.z / q * 9); }
    else if (S.kind === 'crane') { a_.copy(this.pos).sub(e.at); d_.set(a_.z, 0, -a_.x).normalize().multiplyScalar(rdt * 1.9).add(this.pos); d_.y -= rdt * .35; if (this.street(d_)) this.pos.copy(d_); } else { a_.copy(c_).sub(this.pos).setY(0); const d = a_.length(); if (d > 5.5) this.pos.addScaledVector(a_.divideScalar(d), rdt * (d > 15 ? 2.2 : .55)); }
    // ne pas se laisser traverser par une épave
    for (const v of this.fleet().list) { const dx = this.pos.x - v.cx, dz = this.pos.z - v.cz, d = Math.hypot(dx, dz), m = v.hl + .9; if (d < m && Math.abs(this.pos.y - v.pos.y) < v.S.cab[3] + .7) this.pos.y = lerp(this.pos.y, v.pos.y + v.S.cab[3] + 1.1, k(9)); }
    this.look.lerp(c_, k(S.kind === 'chase' ? 7 : 6)); this.focus.lerp(c_, k(6)); this.fov = S.fov * (S.kind === 'side' ? 1 - Math.min(S.t, 3) * .035 : 1); this.t = (this.t || 0) + rdt; const w = .035; this.sway = [Math.sin(this.t * 1.7 + S.seed) * w, Math.sin(this.t * 2.3 + S.seed * 2) * w]; return true;
  }
}
