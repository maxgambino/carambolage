// Course et chasse : pilotes rivaux, percussions, takedowns, turbo gagné en prenant des risques, remise en piste après une sortie
import * as THREE from 'three';
import { V3, Q4, clamp, lerp, rand } from './lib.js';
import { Flux } from './flux.js';
import { Traffic, LANES } from './traffic.js';
export const COURSES = [
  { id: 'port', genre: 'course', nom: 'Sprint du port', brief: 'Deux tours contre cinq pilotes. Percutez-les pour gagner du turbo, ou pour les envoyer dans le mur.', sens: 1, tours: 2, rivaux: 5, force: .94, dense: 1, med: [1, 2, 3] },
  { id: 'chasse', genre: 'chasse', nom: 'La chasse', brief: 'Deux minutes. Une seule règle : sortir le plus de rivaux possible de la route.', sens: 1, temps: 120, rivaux: 5, force: .92, dense: .85, med: [12, 8, 4] },
  { id: 'envers', genre: 'course', nom: 'À rebours', brief: 'Deux tours du circuit à l\'envers, trafic plus dense et pilotes plus agressifs.', sens: -1, tours: 2, rivaux: 5, force: 1, dense: 1.2, med: [1, 2, 3], apres: 'port' },
];
const PILOTES = [['Kessler', 0x1558c0], ['Ibarra', 0xe0a800], ['Novak', 0x14823c], ['Sorel', 0xd8dade], ['Okoye', 0x6a1fa0], ['Lindqvist', 0xe0560a]];
const ACC = [15, 25], MAX = [50, 66], ord = n => n === 1 ? '1er' : n + 'e', chrono = t => `${Math.floor(t / 60)}:${(t % 60).toFixed(1).padStart(4, '0').replace('.', ',')}`;
export { ord, chrono };
const _a = {}, _b = {}, _v = new V3(), _w = new V3(), _p = new V3(), _q = new Q4(), $ = id => document.getElementById(id), mesure = Traffic.prototype.measure;
export class Course {
  /** h : tout ce que la boucle principale prête (F, W, X, snd, G, key, cam, toast, numero, wreck, aftertouch, fouet, fini, joueur) */
  constructor(h) { this.h = h; this.on = false; this.flux = new Flux({ visible: h.visible, horn: h.horn, repere: v => this.repere(v) }); this.R = []; this.camP = new V3(); this.camT = new V3(); }
  get moi() { return this.R[0]; }
  repere(v) { mesure(v); v.tr = this.p.proj(v.pos.x, v.pos.z, v.tr ? v.tr.i : -1, v.tr || {}); v.va = v.vel.x * v.tr.fx + v.vel.z * v.tr.fz; }
  // ------------------------------------------------------------------ départ
  prepare(E, vitrine = false) {
    const { F, W } = this.h; this.E = E; this.on = true; this.vitrine = vitrine; this.p = W().sens(E.sens); this.R = []; const n = E.rivaux + 1; Object.assign(this, { t: 0, td: null, td_n: 0, sorties: 0, tomb: 0, cap: 1, bar: .35, choc: 0, fin: 0, suite: 0, frole: new Set(), contre: 0, derap: 0, derive: false, aspi: 0, vengeance: null, inp: 0, annonce: 0, racle: 0, record: 0, topV: 0, camD: null, plan: null });
    for (let k = 0; k < n; k++) { const moi = k === 0, g = moi ? n - 1 : k - 1, d = -9 - g * 7.5, l = g % 2 ? 6.9 : 3.1, q = moi ? ['Vous', 0xb00d08] : PILOTES[(k - 1) % PILOTES.length]; const r = { i: k, nom: q[0], coul: q[1], joueur: moi, d, tours: 0, cible: l, but: l, think: 0, sonne: 0, hs: 0, fan: 0, agr: rand(.5, 1), att: rand(4, 9), k: [1, 1.015, 1.005, .995, .985, .975][k % 6], tur: 0, fini: 0, dg: 0 }; this.R.push(r); this.met(r, d, l, 0); }
    this.flux.pose(F(), this.p, this.moi.d, this.h.lite, E.dense); for (const v of F().list) this.repere(v); for (let i = 0; i < 8; i++) this.flux.update(1 / 60, this.moi.d); for (const v of F().list) this.repere(v); this.classe();
  }
  /** pose (ou remplace) la voiture d'un pilote sur la piste */
  met(r, d, l, sp) {
    const { F } = this.h, o = this.p.at(d, l, _a); if (r.v && !r.v.dead) F().remove(r.v); const v = r.v = F().add('coupe', o.x, o.y + .04, o.z, Math.atan2(-o.fx, -o.fz), { player: r.joueur, paint: r.coul, m: 1500, speed: sp }); v.grip = 3.3; v.cr = r; v.arr = 1; r.d = d; r.cible = r.but = l; r.hs = 0; r.sonne = 0; r.touche = null; r.dg = 0; if (r.joueur) this.h.joueur(v); this.repere(v); r.s = v.tr.s; r.l = v.tr.l;
  }
  // ------------------------------------------------------------------ pas de simulation
  sim(dt) {
    const F = this.h.F(), p = this.p, G = this.h.G, go = this.vitrine || G.state !== 'grille' && G.state !== 'intro'; for (const v of F.list) this.repere(v);
    for (const r of this.R) { const q = r.v.tr; r.d += p.ecart(r.s, q.s); r.s = q.s; r.l = q.l; r.sonne -= dt; r.fan -= dt; r.att -= dt; if (r.touche && (r.touche.t += dt) > 3) r.touche = null; }
    this.flux.update(dt, this.moi.d); if (go) this.t += dt;
    for (const r of this.R) {
      const v = r.v; if (r.hs > 0) { if ((r.hs -= dt) <= 0) this.revient(r); continue; } if (v.wrecked) continue; if (!go) { v.brake = 1; v.drive = 0; continue; } v.rb.wakeUp();
      if (r.joueur && !this.auto) this.pilote(r, dt); else this.conduit(r, dt); this.glisse(r, dt);
      if (v.up < .15 && v.vel.length() < 9 || v.pos.y < p.y[v.tr.i] - 1.4) { this.epave(v, v.pos.y < -1 ? 'mer' : ''); this.h.wreck(v); }
      r.lent = v.vel.length() < 4 ? (r.lent || 0) + dt : 0; if (r.lent > (r.joueur ? 5 : 2.5)) { r.lent = 0; this.met(r, r.d, this.voieLibre(r.d), 20); r.fan = 1.5; }
    }
  }
  get auto() { return this.vitrine || !!this.td || this.fin > 0; }
  /** conduite automatique : trajectoire, trafic, freinage avant virage, et l'envie de taper le joueur */
  conduit(r, dt) {
    const v = r.v, p = this.p, sp = Math.max(v.speed, 1), J = this.moi; if ((r.think -= dt) <= 0) { r.think = rand(.09, .15); this.choisit(r); }
    r.cible += clamp(r.but - r.cible, -dt * (r.vise ? 12 : 8), dt * (r.vise ? 12 : 8)); const o = p.at(r.s + 7 + sp * .4, r.cible, _a), dx = o.x - v.pos.x, dz = o.z - v.pos.z, L2 = dx * dx + dz * dz; let st = Math.atan(2 * 2.7 * (-dx * v.fz + dz * v.fx) / L2); const mx = 2.7 * 29 / Math.max(sp * sp, 110); if (r.sonne > 0) st *= .25; v.steer = lerp(v.steer, clamp(st, -Math.min(mx, .45), Math.min(mx, .45)), 1 - Math.exp(-dt * 14)); v.arr = 1; this.tient(v, dt, r.sonne > 0 ? .12 : 1);
    const e = r.joueur ? 0 : r.d - J.d, F = this.E.force; let vm = MAX[0] * F * r.k * 1.06; if (this.E.genre === 'chasse' && !this.vitrine) vm = J.v.wrecked ? 34 : clamp(Math.max(J.v.speed, 34) - (e - 14 * (r.i - 2)) * .22, 24, 64); else if (!r.joueur) vm *= 1 - clamp(e / 300, -.14, .3); if (r.joueur) vm = Math.max(44, Math.min(sp, 56)); r.tur = lerp(r.tur, vm > 53 && sp > 40 ? 1 : 0, 1 - Math.exp(-dt * 4));
    for (let d = 8; d < 150; d += 14) { const c = Math.sqrt(22 / Math.max(Math.abs(p.courbe(r.s + d)), 1e-4)); vm = Math.min(vm, Math.sqrt(c * c + 20 * Math.max(0, d - 14))); } if (r.gene) vm = Math.min(vm, r.gene);
    v.drive = clamp((vm - sp) * 2, -3, ACC[r.tur > .5 ? 1 : 0]); v.brake = sp > vm + 1.5 ? clamp((sp - vm) * .09, .05, 1) : 0; v.mat.userData.u.uTail.value = v.brake > .06 ? 3.4 : 1;
  }
  choisit(r) {
    const v = r.v, p = this.p, sp = Math.max(v.speed, 8), J = this.moi, G = this.h.G, k = p.courbe(r.s + 30 + sp * .3), mD = Math.min(9.6, p.mur(r.s + 25, 1) - 1.7), mG = -Math.min(9.6, p.mur(r.s + 25, -1) - 1.7), ligne = Math.max(clamp(k * 900, -6, 6) + 4 + (r.i - 2.5) * 1.2, 1.5), dj = r.joueur ? 99 : p.ecart(r.s, J.s); r.gene = 0; r.vise = false;
    // attaque : à la hauteur du joueur, le rival donne un coup de volant
    if (!r.joueur && !J.v.wrecked && !this.auto && this.t > 6 && r.att < 0 && Math.abs(dj) < 6.5 && Math.abs(J.l - r.l) < 7.5 && J.fan <= 0) { r.vise = true; r.but = J.l; if (r.att < -1.1) r.att = rand(3, 8) / (r.agr * this.E.force * (this.vengeance === r ? 2 : 1)); return; }
    let best = 1e9, but = r.cible, dur = 0; for (let c = mG; c <= mD + .01; c += 1.55) {
      let q = Math.abs(c - ligne) * .13 + Math.abs(c - r.but) * .1 + (c < 1 ? 2.4 + (1 - c) * .25 : 0); for (const o of this.h.F().list) { if (o === v || !o.tr) continue; const ds = p.ecart(r.s, o.tr.s); if (ds < -7 || ds > 110) continue; const dl = Math.abs(c - o.tr.l), larg = o.hw + 1.35; if (o.cr && !o.wrecked) { if (Math.abs(ds) < 6.5) { if (dl < larg + 1) q += 3.5; } else if (ds > 0 && sp - o.va > 1 && (ds - 5) / (sp - o.va) < 1.6 && dl < larg) q += 3.5; continue; } const vv = sp - o.va; if (vv < .5) continue; const t1 = Math.max(0, (ds - o.hl - 2.4) / vv), t2 = (ds + o.hl + 2.4) / vv; if (t1 > 3.4 || t2 < 0) continue;
        // où serai-je, en travers de la route, pendant que je le croise ?
        const x1 = r.l + clamp(c - r.l, -7 * Math.max(t1 - .25, 0), 7 * Math.max(t1 - .25, 0)), x2 = r.l + clamp(c - r.l, -7 * Math.max(t2 - .25, 0), 7 * Math.max(t2 - .25, 0)), lo = Math.min(x1, x2), hi = Math.max(x1, x2), e = o.tr.l < lo ? lo - o.tr.l : o.tr.l > hi ? o.tr.l - hi : 0; if (e < larg) q += 12 / (t1 + .3); else if (e < larg + .7) q += 1.4 / (t1 + .4); }
      if (q < best) { best = q; but = c; } } r.but = but; if (best > 7.5) { let g = 1e3, gv = 0; for (const o of this.h.F().list) { if (o === v || !o.tr) continue; const ds = p.ecart(r.s, o.tr.s) - o.hl - 2.2; if (ds > 0 && ds < g && Math.abs(but - o.tr.l) < o.hw + 1.2) { g = ds; gv = o.va; } } if (g < 1e3) r.gene = Math.max(gv, 0) + Math.sqrt(2 * 14 * Math.max(g - 3, 0)) * .8; }
  }
  /** la voiture du joueur : accélère seule, turbo, dérapage au frein, aide légère dans les courbes */
  pilote(r, dt) {
    const v = r.v, { key, G } = this.h, p = this.p, sp = Math.max(v.speed, 1), x = (key.rt ? 1 : 0) - (key.lf ? 1 : 0); this.inp = lerp(this.inp, x, 1 - Math.exp(-dt * (x ? 9 : 13))); const turbo = key.sp && this.bar > .001 && !key.dn; if (turbo) this.bar = Math.max(0, this.bar - dt * .27); G.turbo = lerp(G.turbo, turbo ? 1 : 0, 1 - Math.exp(-dt * 6)); if (!turbo) key.sp && this.bar <= .001 && (key.sp = 0);
    const k = p.courbe(r.s + sp * .16), av = v.rb.angvel(), sin = v.fx * v.tr.fz - v.fz * v.tr.fx, vl = Math.hypot(v.vel.x, v.vel.z) || 1, der = (v.vel.x * v.fz - v.vel.z * v.fx) / vl;  // sin > 0 : le nez est à gauche de la route ; der : glisse latérale
    // dérapage : un coup de frein en braquant, on tient le volant, on relâche pour raccrocher
    if (!this.derive && key.dn && Math.abs(this.inp) > .4 && sp > 24 && !v.air) { this.derive = true; this.dT = 0; this.dV = sp; this.dS = Math.sign(this.inp); } if (this.derive) { this.dT += dt; if (sp < 17 || v.air || this.dT > .35 && (x !== this.dS) && Math.abs(der) < .16 || this.dT > .5 && Math.abs(der) < .05) this.derive = false; }
    let lat; if (this.derive) { v.arr = lerp(v.arr, .5, 1 - Math.exp(-dt * 14)); this.dV -= dt * 5; if (vl < this.dV && !v.air) { const f = Math.min(this.dV / vl, 1 + dt * 1.2), l = v.rb.linvel(); v.rb.setLinvel({ x: l.x * f, y: l.y, z: l.z * f }, true); } const but = this.dS * (x === this.dS ? .36 : x ? .08 : .22), e = but - der * 1; lat = clamp(e * 60 + k * sp * sp * .35, -34, 34); v.rb.setAngvel({ x: av.x, y: lerp(av.y, -(k * sp + (but - der) * 3.4 + this.dS * (x === this.dS ? .1 : 0)), 1 - Math.exp(-dt * 7)), z: av.z }, true); }
    else { v.arr = lerp(v.arr, 1, 1 - Math.exp(-dt * 5)); lat = this.inp * 27 + (1 - Math.abs(this.inp)) * clamp(k * sp * sp * .8, -20, 20) + (x ? 0 : clamp(sin * 26, -9, 9));}
    v.steer = clamp(2.7 * lat / Math.max(sp * sp, 110), -.45, .45); if (!this.derive) this.tient(v, dt, r.sonne > 0 ? .3 : 1); const max = turbo ? MAX[1] : MAX[0] + (this.aspi > .5 ? 3 : 0); v.drive = key.dn && !this.derive ? 0 : (turbo ? ACC[1] : ACC[0]) * clamp((max - sp) / 12, -.35, 1); v.brake = key.dn ? this.derive ? .08 : 1.1 : 0; v.mat.userData.u.uTail.value = v.brake > .06 ? 3.4 : 1; if (v.air) v.rb.setAngvel({ x: av.x * .97, y: av.y * .97 - this.inp * .02, z: av.z * .96 }, true);
    // prises de risque : contresens, dérapage, aspiration, frôlements
    const gagne = n => { this.bar = Math.min(this.cap, this.bar + n); }; if (r.l < -.6 && sp > 28 && Math.abs(r.l) < 11) { this.contre += dt; gagne(dt * .075); } else { if (this.contre > 2.5) this.h.toast(`Contresens ${Math.round(this.contre * sp)} m`, 'turbo', 1100); this.contre = 0; } if (this.derive && Math.abs(der) > .1) { this.derap += dt; gagne(dt * .16); } else { if (this.derap > .9) this.h.toast('Dérapage', 'turbo', 1000); this.derap = 0; }
    this.aspi = Math.max(0, this.aspi - dt * 2); for (const o of this.h.F().list) { if (o === v || o.wrecked) continue; const ds = p.ecart(r.s, o.tr.s), dl = Math.abs(o.tr.l - r.l); if (ds > 3 && ds < 22 && dl < 1.3 && sp > 34 && o.va > 20) { this.aspi = Math.min(1, this.aspi + dt * 4); gagne(dt * .05); } if (!o.cr && !o.frole && sp > 26 && Math.abs(ds) < o.hl + 1.5 && dl < o.hw + 2.1) { o.frole = true; const face = o.va < 0; gagne(face ? .2 : .12); this.h.toast(face ? 'Frôlé de face' : 'Frôlement', 'turbo', 800); this.h.snd.bip(face ? 1100 : 900, .1, .07); } }
    this.topV = Math.max(this.topV, sp);
  }
  /** remet le nez dans l'axe de la trajectoire : l'antidérapage de tous les pilotes, presque coupé quand on vient d'être percuté */
  tient(v, dt, f) { const vl = Math.hypot(v.vel.x, v.vel.z); if (vl < 6 || v.air && v.pos.y - v.tr.y > .6) return; const der = (v.vel.x * v.fz - v.vel.z * v.fx) / vl, a = v.rb.angvel(); v.rb.setAngvel({ x: a.x, y: lerp(a.y, clamp(-v.speed * v.steer / 2.7 + der * 5, -4, 4), 1 - Math.exp(-dt * 9 * f)), z: a.z }, true); }
  /** murs : un contact rasant frotte et redresse, un choc franc casse ; un rival sonné par le joueur ne tient plus */
  glisse(r, dt) {
    const v = r.v, q = v.tr, rx = -q.fz, rz = q.fx, sin = v.fx * rx + v.fz * rz, e = v.hw + Math.abs(sin) * v.hl * .9; if (v.air && v.pos.y - q.y > 1.2) return;
    for (const c of [1, -1]) {
      const m = this.p.mur(r.s, c) - .16 - e, over = q.l * c - m; if (over < -.35) continue; const vn = (v.vel.x * rx + v.vel.z * rz) * c, brut = r.joueur ? this.derive ? 21 : 17 : r.sonne > 0 ? 2.2 : 12; if (vn > brut) { if (over > -.12 || vn * dt * 2 > -over) { this.epave(v, 'mur'); this.choque(v, c, vn, true); this.h.wreck(v); } continue; }
      if (vn > -.4 && over > -.2) { const j = (vn + .5 + Math.max(0, over) * 4) * v.m; v.rb.applyImpulse({ x: -rx * c * j, y: 0, z: -rz * c * j }, true); const a = v.rb.angvel(); v.rb.setAngvel({ x: a.x * .8, y: lerp(a.y, clamp(sin, -.5, .5) * 5 + (sin * c > 0 ? c * .4 : 0) - this.p.courbe(r.s) * v.speed, .35), z: a.z * .8 }, true); const l = v.rb.linvel(), f = 1 - Math.min(.05, vn * .006) - dt * .12; v.rb.setLinvel({ x: l.x * f, y: l.y, z: l.z * f }, true); this.choque(v, c, vn); }
    }
  }
  choque(v, c, vn, fort) { const { X, snd, F, cam } = this.h, d = v.pos.distanceTo(cam.position); _w.set(c * v.hw, .55, rand(v.box[0], v.box[1]) * .8); _p.copy(_w).applyQuaternion(v.quat).add(v.pos); if (v.speed > 8 && d < 90) { X.sparks(_p, fort ? 30 : 3, fort ? 14 : 5 + v.speed * .14); if (v.cr.joueur) this.racle = 1; } if (vn > 1.6 && (v.racT || 0) < this.t) { v.racT = this.t + .14; F().dent(v, _w, _v.set(-c, 0, 0), clamp(vn * .012, .015, .12), .9); snd.hit(vn * (fort ? 1 : .55), d); if (v.cr.joueur) this.h.G.shake = Math.max(this.h.G.shake, vn * .035); } }
  // ------------------------------------------------------------------ chocs
  /** choc d'une carrosserie : o = autre véhicule ou objet, tot = variation de vitesse cumulée */
  heurt(v, o, dir, tot, pt) {
    if (v.wrecked) return; const r = v.cr, meuble = !!o && !o.S;
    if (!r) { if (o && o.S && tot > 1.8) this.h.wreck(v); else if (tot > .8) this.flux.bump(v); return; }
    if (r.fan > 0 && !(o && o.cr)) { if (tot < 12) return; } const J = this.moi;
    if (o && o.cr) {                                                      // pilote contre pilote
      const a = o.cr; if (!(r.touche && r.touche.par === a && r.touche.t < .35)) { const q = v.tr, rx = -q.fz, rz = q.fx, cote = Math.sign(q.l - o.tr.l) || 1, ds = Math.abs(this.p.ecart(v.tr.s, o.tr.s)), app = Math.abs((v.vel.x - o.vel.x) * rx + (v.vel.z - o.vel.z) * rz);
        if (ds < 3.6) { if (a.joueur) { const k = clamp(2.2 + app * .9 + (this.h.G.turbo > .3 ? 1.6 : 0) + (this.inp * cote > .3 ? 1.6 : 0), 2, 8); v.rb.applyImpulse({ x: rx * cote * k * v.m, y: 0, z: rz * cote * k * v.m }, true); r.sonne = .7 + k * .13; r.dg += k * .5; this.gagne(.05); } else { const k = r.joueur && !this.auto ? clamp(1 + app * .4, 1, 3) : .35; v.rb.applyImpulse({ x: rx * cote * k * v.m, y: 0, z: rz * cote * k * v.m }, true); } }
        else if (a.joueur && this.p.ecart(v.tr.s, o.tr.s) < 0) { r.sonne = Math.max(r.sonne, .9 + tot * .12); r.dg += tot; v.rb.applyImpulse({ x: rx * rand(-2.4, 2.4) * v.m, y: 0, z: rz * rand(-2.4, 2.4) * v.m }, true); } } r.touche = { par: a, t: 0 }; if (a.joueur || r.joueur) this.h.G.shake = Math.max(this.h.G.shake, .25);
      if (tot > (r.joueur ? 18 : a.joueur ? 8.5 : 15) || !r.joueur && a.joueur && r.dg > 17) { this.epave(v, 'percute'); this.h.wreck(v); } return; }
    if (meuble) { if (tot > 9) { this.epave(v, 'mur'); this.h.wreck(v); } return; } const leger = o && o.m < 2600 && o.va > 0, seuil = o ? r.joueur ? leger ? 13 : 7 : r.sonne > 0 || r.touche?.par === J ? 2.6 : leger ? 11 : 6.5 : r.joueur ? 17 : r.sonne > 0 ? 3 : 11; if (!o && dir.y > .6) return; if (tot > seuil) { this.epave(v, o ? 'trafic' : 'mur'); this.h.wreck(v); }
  }
  gagne(n) { this.bar = Math.min(this.cap, this.bar + n); }
  /** note la cause d'une sortie juste avant que la voiture devienne une épave */
  epave(v, cause) { v.cause ??= cause; }
  /** appelé quand un véhicule vient d'être détruit */
  detruit(v) {
    const r = v.cr, G = this.h.G; if (!r || r.hs > 0) return; const par = r.touche && r.touche.t < 2.8 ? r.touche.par : null; r.hs = r.joueur ? 99 : this.E.genre === 'chasse' ? 3.2 : 5;
    if (v.vel.length() > 14) { const q = v.tr; v.rb.applyImpulse({ x: 0, y: rand(1.6, 3.6) * v.m, z: 0 }, true); const s = v.speed * .09; v.rb.setAngvel({ x: rand(-1, 1) + q.fz * s, y: rand(-3, 3), z: rand(-1, 1) - q.fx * s }, true); }
    if (r.joueur) { if (this.vitrine) { r.hs = 3; return; } this.sorties++; this.tomb = 0; this.suite = 0; this.td = null; this.choc = .001; this.vengeance = par && !par.joueur ? par : null; this.bar = Math.max(0, this.bar - .25); this.cap = Math.max(1, this.cap - 1); this.bar = Math.min(this.bar, this.cap); G.state = 'choc'; G.t = 0; G.elan = 1; G.turbo = 0; G.hitStop = .28; G.blanc = .5; G.yaw = Math.atan2(-v.tr.fx, -v.tr.fz) + .5; G.pitch = .24; document.body.dataset.s = 'choc'; this.h.toast(par && !par.joueur ? `${par.nom} vous a sorti` : v.cause === 'mer' ? 'À la mer' : 'Accident', '', 1500); this.derive = false; return; }
    if (this.vitrine) return; const J = this.moi, apres = J.v.wrecked && this.choc > 0 && v.pos.distanceTo(J.v.pos) < 14, mien = par && par.joueur || apres; if (!mien) { if (v.pos.distanceTo(J.v.pos) < 120) this.h.toast(`${r.nom} est sorti`, '', 1000); return; } this.takedown(r, apres);
  }
  takedown(r, apres) {
    const { G, snd, toast } = this.h, rev = this.vengeance === r; this.td_n++; this.suite++; this.suiteT = 9; this.cap = Math.min(3, this.cap + (rev ? 2 : 1)); this.bar = this.cap; const c = r.v.cause, t = apres ? 'Takedown dans l\'épave' : rev ? 'Vengeance' : c === 'mer' ? 'Takedown à la mer' : c === 'trafic' ? 'Takedown dans le trafic' : c === 'mur' ? 'Takedown contre le mur' : 'Takedown'; if (rev) this.vengeance = null;
    toast(this.suite > 1 && !rev && !apres ? `${t} ×${this.suite}` : t, 'turbo', 2100); snd.carillon(1 + Math.min(this.suite, 5) * .12); G.blanc = .55; G.hitStop = .12; G.shake = .7; this.h.compte?.(this.td_n); if (!apres) { this.td = { r, v: r.v, t: 0, p: null, d: 2.1 }; this.plan = null; this.h.fouet(.7); }
  }
  voieLibre(d) { let best = 5.45, m = -1; for (const l of [5.45, 1.95, 8.95, -1.95]) { let g = 60; for (const v of this.h.F().list) if (v.tr) { const e = this.p.ecart(this.p.idx(d) * this.p.pas, v.tr.s); if (Math.abs(v.tr.l - l) < 2.6 && e > -14 && e < g) g = Math.abs(e); } if (g > m + 4) { m = g; best = l; } } return best; }
  revient(r) { const J = this.moi; let d = r.d; if (!r.joueur) { const e = r.d - J.d; if (this.E.genre === 'chasse') d = J.d + rand(35, 60) * (r.i % 2 ? 1 : -1); else d = J.d + clamp(e, -110, 260); while (Math.abs(d - J.d) < 34) d -= 12; } this.met(r, d, this.voieLibre(d), r.joueur ? 34 : clamp(J.v.speed, 30, 48)); r.fan = r.joueur ? 2 : 1; }
  classe() { const L = this.L = [...this.R].sort((a, b) => (a.fini || 1e9) - (b.fini || 1e9) || b.d - a.d); L.forEach((r, i) => r.place = i + 1); }
  // ------------------------------------------------------------------ règles, par image
  image(rdt) {
    const { G, snd, toast, numero } = this.h, E = this.E, J = this.moi, P = this.p; this.racle *= Math.exp(-rdt * 9); if (this.vitrine) return;
    if (this.suite && (this.suiteT -= rdt) < 0) this.suite = 0; if (this.td) { this.td.t += rdt; if (this.td.t > this.td.d || this.td.v.dead) { this.td = null; this.camD = null; this.h.fouet(.6); J.fan = 1.2; J.v.arr = 1; this.inp = 0; } }
    if (G.state === 'choc') { this.choc += rdt; if (this.choc > 1.2 && this.h.dirige()) G.elan -= rdt / 3.2; const v = J.v; if (this.choc > 5.4 || this.choc > 2.6 && v.vel.length() < 2.5 || this.choc > 2.1 && v.pos.y < -1.4 || this.choc > 1.3 && this.h.key.e) { this.choc = 0; J.hs = 0; this.revient(J); this.camD = null; G.state = 'course'; G.t = 0; document.body.dataset.s = 'course'; G.blanc = .9; G.hitStop = 0; } }
    this.classe(); if (this.fin) { this.fin += rdt; if (this.fin > 4.2 && G.state === 'arrivee') this.h.fini(this); return; } if (G.state === 'grille' || G.state === 'intro') return;
    for (const r of this.R) { const t = Math.floor(r.d / P.long); if (t > r.tours) { r.tours = t; if (E.tours && t >= E.tours && !r.fini) r.fini = this.t; if (r.joueur && E.tours && t < E.tours) { toast(t === E.tours - 1 ? 'Dernier tour' : `Tour ${t + 1}`, '', 1500); snd.bip(780, .25, .12); } } }
    if (E.temps) { const k = Math.ceil(E.temps - this.t); if (k !== this.annonce && k <= 5 && k > 0) numero(k, true), snd.bip(330, .1, .1); this.annonce = k; if (k <= 0) this.arrive(); } else if (J.fini) this.arrive();
  }
  arrive() { const { G, toast, snd } = this.h; if (this.fin) return; if (!this.E.temps) { let k = 0; for (const r of this.L) if (!r.fini) r.fini = this.t + 1e3 + k++; this.classe(); } this.fin = .001; this.td = null; if (this.moi.v.wrecked) { this.moi.hs = 0; this.revient(this.moi); } G.state = 'arrivee'; G.t = 0; G.turbo = 0; G.blanc = 1; this.derive = false; document.body.dataset.s = 'arrivee'; this.camD = null; toast(this.E.temps ? 'Terminé' : this.moi.place === 1 ? 'Victoire' : `${ord(this.moi.place)} à l'arrivée`, '', 3200); snd.carillon(1.3); }
  medaille() { const m = this.E.med, n = this.E.temps ? this.td_n : this.moi.place; return this.E.temps ? n >= m[0] ? 3 : n >= m[1] ? 2 : n >= m[2] ? 1 : 0 : n <= m[0] ? 3 : n <= m[1] ? 2 : n <= m[2] ? 1 : 0; }
  /** ralenti demandé par la course */
  temps() { const G = this.h.G; return this.td ? this.td.t < 1.5 ? .4 : .8 : G.state === 'choc' ? this.choc < 1.5 || this.h.key.sp && G.elan > 0 ? .3 : .85 : G.state === 'arrivee' || G.state === 'end' ? .45 : 1; }
  // ------------------------------------------------------------------ caméra
  borne(v, m = .7) { const q = this.p.proj(v.x, v.z, this._ci ?? -1, _b); this._ci = q.i; const l = clamp(q.l, -this.p.mur(q.s, -1) + m, this.p.mur(q.s, 1) - m); if (l !== q.l) { v.x += -q.fz * (l - q.l); v.z += q.fx * (l - q.l); } v.y = Math.max(v.y, q.y + .55); const T = this.p.tunnel; if (q.s > T[0] - 3 && q.s < T[1] + 3) v.y = Math.min(v.y, 5.6); return v; }
  camera(rdt, c) {
    const G = this.h.G, p = this.p, J = this.moi, v = J.v, k = r => 1 - Math.exp(-rdt * r); let want = 60;
    if (this.vitrine) { const s = this.plan; if (!s || (s.t += rdt) > 6.5 || p.ecart(s.s, this.L[0].s) > 45) { const r = this.L[Math.random() * 3 | 0], e = 78, sd = rand(-1, 1) < 0 ? -1 : 1, S = r.s + e; this.plan = { t: 0, s: S, r, l: sd * rand(8, 10.6), h: rand(.7, 1) < .85 ? rand(.7, 1.3) : rand(3, 5) }; } const q = this.plan, o = p.at(q.s, q.l, _a); c.position.set(o.x, o.y + q.h, o.z); this.borne(c.position, .5); _v.copy(q.r.v.pos); _v.y += .7; if (q.t < rdt * 1.5) this.camT.copy(_v); else this.camT.lerp(_v, k(14)); c.lookAt(this.camT); want = clamp(3400 / Math.max(c.position.distanceTo(_v), 12) * .5, 24, 62); this.foyer = this.camT; return want; }
    if (G.state === 'intro') { const h = G.t / 5.6, e = h * (2 - h), o = p.at(J.d + lerp(74, 20, e), lerp(-9, -6.5, e), _a); c.position.set(o.x, o.y + lerp(7, 1.5, e), o.z); this.borne(c.position); const q = p.at(J.d + 14, 4, _a); c.lookAt(q.x, q.y + 1, q.z); this.foyer = _p.set(q.x, q.y, q.z); return 46; }
    if (this.td) { const T = this.td, q = T.v.tr; if (!this.plan) { const sd = q.l > 0 ? -1 : 1, d = 9 + T.v.vel.length() * .32; this.plan = { s: q.s + d, l: clamp(q.l + sd * 5, -9.5, 9.5), h: rand(.8, 1.9) }; const o = p.at(this.plan.s, this.plan.l, _a); this.camP.set(o.x, o.y + this.plan.h, o.z); this.borne(this.camP); this.camT.copy(T.v.pos); } _v.copy(T.v.pos); _v.y += .4; const d = this.camP.distanceTo(_v); if (d < 5.5) { _w.copy(this.camP).sub(_v).setY(0).normalize().multiplyScalar(5.5 - d); this.camP.add(_w); this.borne(this.camP); } else if (d > 11) this.camP.lerp(_v, k(.5)); let gene = false; for (const o of this.h.F().list) if (o !== T.v && o.pos.distanceTo(this.camP) < o.hl + 3) gene = true; this.camH = lerp(T.t < rdt * 1.5 ? 0 : this.camH, gene ? 2.6 : 0, k(9)); this.camT.lerp(_v, k(11)); c.position.copy(this.camP); c.position.y += this.camH; this.borne(c.position); c.lookAt(this.camT); this.foyer = this.camT; return clamp(620 / Math.max(d, 8), 32, 58); }
    if (['choc', 'arrivee', 'end'].includes(G.state)) { const ar = G.state !== 'choc'; if (G.drag > 0) G.drag -= rdt; else G.yaw += rdt * (ar ? .3 : .22); const far = ar ? 6.4 : 8.5, pt = G.pitch; _v.set(Math.sin(G.yaw) * Math.cos(pt), Math.sin(pt), Math.cos(G.yaw) * Math.cos(pt)).multiplyScalar(far).add(v.pos); _v.y += .4; this.borne(_v); if (this.camD !== ar) { this.camD = ar; this.camP.copy(_v); this.camT.copy(v.pos); } if (ar) this.camP.copy(_v); else this.camP.lerp(_v, k(5)); this.camP.y = Math.max(this.camP.y, .6); _w.copy(v.pos); _w.y += .7; this.camT.lerp(_w, k(16)); c.position.copy(this.camP); c.lookAt(this.camT); this.foyer = this.camT; return 54; }
    // poursuite : entre l'axe de la voiture et sa trajectoire, plus basse et plus large quand ça va vite
    const sp = Math.max(v.speed, 0); _v.set(v.fx, 0, v.fz); _w.copy(v.vel).setY(0); if (_w.length() > 5) _v.lerp(_w.normalize(), .62).normalize(); const a = Math.atan2(_v.x, _v.z); if (this.camD === null || typeof this.camD !== 'object' || !this.camD) this.camD = { a, y: v.pos.y, r: 0 }; const D = this.camD; let da = a - D.a; da = Math.atan2(Math.sin(da), Math.cos(da)); D.a += da * k(9); D.y = lerp(D.y, v.pos.y, k(v.air ? 5 : 16)); const dist = v.box[1] + 3.5 + sp * .012 - G.turbo * .35; this.camP.set(v.pos.x - Math.sin(D.a) * dist, D.y + 1.86, v.pos.z - Math.cos(D.a) * dist); this.borne(this.camP, .5); c.position.copy(this.camP); this.camT.set(v.pos.x + Math.sin(D.a) * 9, D.y + .95, v.pos.z + Math.cos(D.a) * 9); if (sp > 5) { const o = p.at(J.s + 14, 0, _a); this.camT.y = lerp(this.camT.y, o.y + .95, .5); } c.lookAt(this.camT); D.r = lerp(D.r, clamp(-da * 1.6 + (this.derive ? this.dS * .03 : 0), -.06, .06), k(4)); c.rotateZ(D.r); this.foyer = _p.copy(v.pos); want = 58 + clamp(sp / 62, 0, 1) * 15 + G.turbo * 11; if (G.turbo > .05) { c.position.x += rand(-1, 1) * .011 * G.turbo; c.position.y += rand(-1, 1) * .011 * G.turbo; } return want;
  }
  // ------------------------------------------------------------------ affichage
  installe() {
    const J = this.h.W().J, n = J.pts.length, xs = J.pts.map(p => p[0]), ys = J.pts.map(p => -p[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys); this.vb = [x0 - 40, y0 - 40, x1 - x0 + 80, y1 - y0 + 80]; const d = 'M' + J.pts.filter((_, i) => i % 6 === 0).map(p => `${p[0].toFixed(0)} ${(-p[1]).toFixed(0)}`).join('L') + 'Z'; $('plan').setAttribute('viewBox', this.vb.join(' ')); $('plan').innerHTML = `<path class="f" d="${d}"/><path class="r" d="${d}"/>` + [...Array(6)].map((_, i) => `<circle r="${i < 5 ? 21 : 29}"/>`).join('');
    this.pts = [...$('plan').querySelectorAll('circle')].reverse(); $('noms').innerHTML = [...Array(6)].map(() => '<div class="nomr"><b></b><i></i></div>').join(''); this.noms = [...$('noms').children]; this.vieux = {};
  }
  met_(id, s) { if (this.vieux[id] !== s) { this.vieux[id] = s; $(id).textContent = s; } }
  hud() {
    const E = this.E, J = this.moi, { cam, G } = this.h; if (E.temps) { this.met_('pos', this.td_n); this.met_('possur', this.td_n > 1 ? 'takedowns' : 'takedown'); this.met_('tour', chrono(Math.max(0, E.temps - this.t))); const nx = [...E.med].reverse().find(m => this.td_n < m); this.met_('infoc', nx ? `${['Or', 'Argent', 'Bronze'][E.med.indexOf(nx)]} à ${nx}` : 'Or atteint'); } else { this.met_('pos', J.place); this.met_('possur', `${J.place === 1 ? 'er' : 'e'} sur ${this.R.length}`); this.met_('tour', `Tour ${clamp(J.tours + 1, 1, E.tours)}/${E.tours}`); this.met_('infoc', chrono(this.t) + (this.td_n ? `  ·  ${this.td_n} takedown${this.td_n > 1 ? 's' : ''}` : '')); }
    const cl = `scaleX(${clamp(this.bar / this.cap, 0, 1)})`; $('jauge').style.transform = cl; this.vieux.cap !== this.cap && ((this.vieux.cap = this.cap), $('turbo').style.setProperty('--n', this.cap)); const V = this.p.sens;
    this.R.forEach((r, i) => { const c = this.pts[i], v = r.v; c.setAttribute('cx', v.pos.x.toFixed(0)); c.setAttribute('cy', v.pos.z.toFixed(0)); if (c.dataset.r !== r.nom) { c.dataset.r = r.nom; c.setAttribute('fill', r.joueur ? '#ff2a18' : '#' + new THREE.Color(r.coul).getHexString()); } });
    const voir = G.state === 'course' && !this.td, pris = []; this.R.slice(1).map((r, i) => [r, i, r.v.pos.distanceTo(cam.position)]).sort((a, b) => a[2] - b[2]).forEach(([r, i, d]) => { const e = this.noms[i], v = r.v; _v.copy(v.pos); _v.y += 1.75; _v.project(cam); const px = (_v.x * .5 + .5) * innerWidth, py = (-_v.y * .5 + .5) * innerHeight; if (!voir || v.wrecked || d > 95 || _v.z > 1 || pris.some(q => Math.abs(q[0] - px) < 84 && Math.abs(q[1] - py) < 26)) { e.style.opacity = 0; return; } pris.push([px, py]); e.style.opacity = clamp((95 - d) / 25, 0, 1); if (e.dataset.r !== r.nom) { e.dataset.r = r.nom; e.firstChild.textContent = r.nom; } e.classList.toggle('v', this.vengeance === r); e.classList.toggle('s', r.sonne > 0); e.style.transform = `translate(-50%,-100%) translate(${px.toFixed(1)}px,${py.toFixed(1)}px) scale(${clamp(16 / d, .55, 1).toFixed(2)})`; });
  }
}
