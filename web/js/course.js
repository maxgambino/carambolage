// Course et chasse : pilotes rivaux, percussions, takedowns, turbo gagné en prenant des risques, remise en piste après une sortie
import * as THREE from 'three';
import { V3, Q4, clamp, lerp, rand } from './lib.js';
import { Flux } from './flux.js';
import { Traffic, LANES } from './traffic.js';
export const COURSES = [
  { id: 'port', genre: 'course', nom: 'Sprint du port', brief: 'Deux tours contre cinq pilotes. Percutez-les pour gagner du turbo, ou pour les envoyer dans le mur.', sens: 1, tours: 2, rivaux: 5, force: .92, dense: 1, med: [1, 2, 3] },
  { id: 'chasse', genre: 'chasse', nom: 'La chasse', brief: 'Deux minutes. Une seule règle : sortir le plus de rivaux possible de la route.', sens: 1, temps: 120, rivaux: 5, force: .92, dense: .85, med: [10, 6, 3] },
  { id: 'envers', genre: 'course', nom: 'À rebours', brief: 'Deux tours du circuit à l\'envers, trafic plus dense et pilotes plus agressifs.', sens: -1, tours: 2, rivaux: 5, force: .96, dense: 1.1, med: [1, 2, 3], apres: 'port' },
];
const PILOTES = [['Kessler', 0x1558c0], ['Ibarra', 0xe0a800], ['Novak', 0x14823c], ['Sorel', 0xd8dade], ['Okoye', 0x6a1fa0], ['Lindqvist', 0xe0560a]];
const ACC = [15, 25], MAX = [52, 66], ACCJ = [19, 30], MAXJ = [57, 77], BORD = 11.2, ord = n => n === 1 ? '1er' : n + 'e', chrono = t => `${Math.floor(t / 60)}:${(t % 60).toFixed(1).padStart(4, '0').replace('.', ',')}`;
export { ord, chrono };
const _a = {}, _b = {}, _v = new V3(), _w = new V3(), _p = new V3(), _q = new Q4(), $ = id => document.getElementById(id), mesure = Traffic.prototype.measure;
export class Course {
  /** h : tout ce que la boucle principale prête (F, W, X, snd, G, key, cam, toast, numero, wreck, aftertouch, fouet, fini, joueur) */
  constructor(h) { this.h = h; this.on = false; this.flux = new Flux({ visible: h.visible, horn: h.horn, repere: v => this.repere(v) }); this.R = []; this.camP = new V3(); this.camT = new V3(); }
  get moi() { return this.R[0]; }
  repere(v) { mesure(v); v.tr = this.p.proj(v.pos.x, v.pos.z, v.tr ? v.tr.i : -1, v.tr || {}); v.va = v.vel.x * v.tr.fx + v.vel.z * v.tr.fz; }
  // ------------------------------------------------------------------ départ
  prepare(E, vitrine = false) {
    const { F, W } = this.h; this.E = E; this.on = true; this.vitrine = vitrine; this.p = W().sens(E.sens); this.R = []; const n = E.rivaux + 1; Object.assign(this, { t: 0, td_n: 0, sorties: 0, tomb: 0, cap: 1, bar: .35, choc: 0, fin: 0, suite: 0, frole: new Set(), contre: 0, derap: 0, derive: false, aspi: 0, vengeance: null, inp: 0, annonce: 0, racle: 0, record: 0, topV: 0, camD: null, plan: null, acc: 0 });
    for (let k = 0; k < n; k++) { const moi = k === 0, g = moi ? n - 1 : k - 1, d = -9 - g * 7.5, l = g % 2 ? 6.9 : 3.1, q = moi ? ['Vous', 0xb00d08] : PILOTES[(k - 1) % PILOTES.length]; const r = { i: k, nom: q[0], coul: q[1], joueur: moi, d, tours: 0, cible: l, but: l, think: 0, sonne: 0, hs: 0, fan: 0, agr: rand(.5, 1), att: rand(4, 9), k: [1, 1.015, 1.005, .995, .985, .975][k % 6], tur: 0, fini: 0, dg: 0 }; this.R.push(r); this.met(r, d, l, 0); }
    this.flux.pose(F(), this.p, this.moi.d, this.h.lite, E.dense); for (const v of F().list) this.repere(v); for (let i = 0; i < 8; i++) this.flux.update(1 / 60, this.moi.d); for (const v of F().list) this.repere(v); this.classe();
  }
  /** pose (ou remplace) la voiture d'un pilote sur la piste */
  met(r, d, l, sp) {
    const { F } = this.h, o = this.p.at(d, l, _a); if (r.v && !r.v.dead) F().remove(r.v); const v = r.v = F().add('coupe', o.x, o.y + .04, o.z, Math.atan2(-o.fx, -o.fz), { player: r.joueur, paint: r.coul, m: 1500, speed: sp }); v.grip = r.joueur ? 4.4 : 3.4; v.cr = r; v.arr = 1; if (r.joueur) { v.rb.setDominanceGroup(1); this.derive = false; this.inp = 0; this.adh = 9; } r.d = d; r.cible = r.but = l; r.hs = 0; r.sonne = 0; r.touche = null; r.dg = 0; if (r.joueur) this.h.joueur(v); this.repere(v); r.s = v.tr.s; r.l = v.tr.l;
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
      if (r.joueur && !this.auto) { const c = r.jalon; if (!c || this.t - c.t > .8 || this.t < c.t) { if (c && this.t - c.t < 1 && r.pousse > .7 && Math.hypot(v.pos.x - c.x, v.pos.z - c.z) < 1.5) { this.met(r, r.d, this.voieLibre(r.d), 25); r.fan = 1.5; } r.jalon = { t: this.t, x: r.v.pos.x, z: r.v.pos.z }; r.pousse = 0; } if (r.gaz) r.pousse += dt; }
      else { r.lent = v.vel.length() < 4 ? (r.lent || 0) + dt : 0; if (r.lent > 2.5) { r.lent = 0; this.met(r, r.d, this.voieLibre(r.d), 20); r.fan = 1.5; } }
    }
  }
  get auto() { return this.vitrine || this.fin > 0; }
  /** conduite automatique : trajectoire, trafic, freinage avant virage, et l'envie de taper le joueur */
  conduit(r, dt) {
    const v = r.v, p = this.p, sp = Math.max(v.speed, 1), J = this.moi; v.arcade = false; if ((r.think -= dt) <= 0) { r.think = rand(.09, .15); this.choisit(r); }
    r.cible += clamp(r.but - r.cible, -dt * (r.vise ? 12 : 8), dt * (r.vise ? 12 : 8)); const o = p.at(r.s + 7 + sp * .4, r.cible, _a), dx = o.x - v.pos.x, dz = o.z - v.pos.z, L2 = dx * dx + dz * dz; let st = Math.atan(2 * 2.7 * (-dx * v.fz + dz * v.fx) / L2); const mx = 2.7 * 29 / Math.max(sp * sp, 110); if (r.sonne > 0) st *= .25; v.steer = lerp(v.steer, clamp(st, -Math.min(mx, .45), Math.min(mx, .45)), 1 - Math.exp(-dt * 14)); v.arr = 1; this.tient(v, dt, r.sonne > 0 ? .12 : 1);
    const e = r.joueur ? 0 : r.d - J.d, F = this.E.force; let vm = MAX[0] * F * r.k * 1.06; if (this.E.genre === 'chasse' && !this.vitrine) vm = J.v.wrecked ? 34 : clamp(Math.max(J.v.speed, 34) - (e - 14 * (r.i - 2)) * .22, 24, 64); else if (!r.joueur) vm *= 1 - clamp(e / 220, -.28, .32); if (r.joueur) vm = Math.max(44, Math.min(sp, 56)); r.tur = lerp(r.tur, vm > 53 && sp > 40 ? 1 : 0, 1 - Math.exp(-dt * 4));
    for (let d = 8; d < 150; d += 14) { const c = Math.sqrt(22 / Math.max(Math.abs(p.courbe(r.s + d)), 1e-4)); vm = Math.min(vm, Math.sqrt(c * c + 20 * Math.max(0, d - 14))); } if (r.gene) vm = Math.min(vm, r.gene);
    v.drive = clamp((vm - sp) * 2, -3, ACC[r.tur > .5 ? 1 : 0]); v.brake = sp > vm + 1.5 ? clamp((sp - vm) * .09, .05, 1) : 0; v.mat.userData.u.uTail.value = v.brake > .06 ? 3.4 : 1;
  }
  choisit(r) {
    const v = r.v, p = this.p, sp = Math.max(v.speed, 8), J = this.moi, G = this.h.G, k = p.courbe(r.s + 30 + sp * .3), mD = Math.min(9.6, p.mur(r.s + 25, 1) - 1.7), mG = -Math.min(9.6, p.mur(r.s + 25, -1) - 1.7), ligne = Math.max(clamp(k * 900, -6, 6) + 4 + (r.i - 2.5) * 1.2, 1.5), dj = r.joueur ? 99 : p.ecart(r.s, J.s); r.gene = 0; r.vise = false;
    // attaque : à la hauteur du joueur, le rival donne un coup de volant
    if (!r.joueur && !J.v.wrecked && !this.auto && this.t > 10 && r.att < 0 && Math.abs(dj) < 6.5 && Math.abs(J.l - r.l) < 7.5 && J.fan <= 0) { r.vise = true; r.but = J.l; if (r.att < -1.1) r.att = rand(5, 12) / (r.agr * this.E.force * (this.vengeance === r ? 2 : 1)); return; }
    let best = 1e9, but = r.cible, dur = 0; for (let c = mG; c <= mD + .01; c += 1.55) {
      let q = Math.abs(c - ligne) * .13 + Math.abs(c - r.but) * .1 + (c < 1 ? 2.4 + (1 - c) * .25 : 0); for (const o of this.h.F().list) { if (o === v || !o.tr) continue; const ds = p.ecart(r.s, o.tr.s); if (ds < -7 || ds > 110) continue; const dl = Math.abs(c - o.tr.l), larg = o.hw + 1.35; if (o.cr && !o.wrecked) { if (Math.abs(ds) < 6.5) { if (dl < larg + 1) q += 3.5; } else if (ds > 0 && sp - o.va > 1 && (ds - 5) / (sp - o.va) < 1.6 && dl < larg) q += 3.5; continue; } const vv = sp - o.va; if (vv < .5) continue; const t1 = Math.max(0, (ds - o.hl - 2.4) / vv), t2 = (ds + o.hl + 2.4) / vv; if (t1 > 3.4 || t2 < 0) continue;
        // où serai-je, en travers de la route, pendant que je le croise ?
        const x1 = r.l + clamp(c - r.l, -7 * Math.max(t1 - .25, 0), 7 * Math.max(t1 - .25, 0)), x2 = r.l + clamp(c - r.l, -7 * Math.max(t2 - .25, 0), 7 * Math.max(t2 - .25, 0)), lo = Math.min(x1, x2), hi = Math.max(x1, x2), e = o.tr.l < lo ? lo - o.tr.l : o.tr.l > hi ? o.tr.l - hi : 0; if (e < larg) q += 12 / (t1 + .3); else if (e < larg + .7) q += 1.4 / (t1 + .4); }
      if (q < best) { best = q; but = c; } } r.but = but; if (best > 7.5) { let g = 1e3, gv = 0; for (const o of this.h.F().list) { if (o === v || !o.tr) continue; const ds = p.ecart(r.s, o.tr.s) - o.hl - 2.2; if (ds > 0 && ds < g && Math.abs(but - o.tr.l) < o.hw + 1.2) { g = ds; gv = o.va; } } if (g < 1e3) r.gene = Math.max(gv, 0) + Math.sqrt(2 * 14 * Math.max(g - 3, 0)) * .8; }
  }
  /** la voiture du joueur. Un modèle simple et direct : un cap que l'on tourne, une vitesse que l'on pousse, des pneus qui ramènent la trajectoire dans l'axe du cap */
  pilote(r, dt) {
    const v = r.v, { key, G } = this.h, p = this.p, q = v.tr, rb = v.rb, l = rb.linvel(), av = rb.angvel(), h = Math.hypot(v.fx, v.fz) || 1, fx = v.fx / h, fz = v.fz / h, x = (key.rt ? 1 : 0) - (key.lf ? 1 : 0); v.arcade = true;
    let V = l.x * fx + l.z * fz, S = -l.x * fz + l.z * fx; const sp = Math.max(V, 1), sol = !v.air; if (key.up) this.manuel = true;                       // V : vitesse dans l'axe, S : glisse vers la droite
    this.inp = lerp(this.inp, x, 1 - Math.exp(-dt * (!x ? 11 : x * this.inp < 0 ? 16 : 9))); const turbo = key.sp && this.bar > .001 && !(key.dn && !this.derive); if (turbo) this.bar = Math.max(0, this.bar - dt * .24); else if (this.bar <= .001) key.sp = 0; G.turbo = lerp(G.turbo, turbo ? 1 : 0, 1 - Math.exp(-dt * 7));
    // accélérateur : automatique tant qu'on n'a pas touché la flèche haut, puis entièrement manuel
    const gaz = key.up || turbo || !this.manuel, frein = key.dn && !this.derive, max = turbo ? MAXJ[1] : MAXJ[0] + (this.aspi > .5 ? 4 : 0); let acc = frein ? V > 1 ? -31 : -9 * clamp((V + 9) / 4, 0, 1) : gaz ? (turbo ? ACCJ[1] : ACCJ[0]) * clamp((max - V) / 16, -.35, 1) : V > .5 ? -4.5 : V < -.5 ? 6 : 0; r.gaz = gaz && !frein;
    // direction : e, l'angle entre le nez et la route (positif à droite) ; plus on va vite, moins on peut se mettre en travers
    const e = Math.atan2(-fx * q.fz + fz * q.fx, fx * q.fx + fz * q.fz), k = p.courbe(q.s + sp * .1), route = Math.abs(e) < 1 ? k * V : 0, L = clamp(19 / sp, .24, 1.25), butee = x => x * e > 0 ? clamp((L - Math.abs(e)) / (L * .55), 0, 1) : 1; let w;
    if (!this.derive && key.dn && Math.abs(this.inp) > .45 && V > 24 && sol) { this.derive = true; this.dT = this.dF = 0; this.dS = Math.sign(this.inp); } if (this.derive) { this.dT += dt; this.dF = x === this.dS ? 0 : this.dF + dt; if (V < 16 || !sol || this.dF > .12) { this.derive = false; this.adh = 1.6; } }
    if (this.derive) { // dérapage : la trajectoire tourne plus serré, le nez prend de l'avance dans le virage
      const M = Math.hypot(V, S), b = Math.atan2(-S, V), tour = this.dS * Math.min(1, 47 / sp) * butee(this.dS) + route * .6; acc = gaz ? clamp(acc, -4, 14) - 5 : -9; const M2 = Math.max(M + acc * dt, 0), b2 = b - tour * dt; V = M2 * Math.cos(b2); S = -M2 * Math.sin(b2); w = tour + (this.dS * .42 * Math.min(1, this.dT * 3.5) - b) * 5; v.steer = lerp(v.steer, -this.dS * .3, 1 - Math.exp(-dt * 9)); }
    else { this.adh = lerp(this.adh ?? 9, 9, 1 - Math.exp(-dt * 3.2)); w = this.inp * Math.min(sp * .1, 1.45, 43 / sp) * butee(this.inp) * (V < -.5 ? -1 : 1) + route * .4 - e * (1 - Math.abs(this.inp)) * 3 * clamp(V / 18, 0, 1);
      // à l'approche du bord, l'angle permis se referme en douceur : on vient longer le mur au lieu de le percuter
      const c = e >= 0 ? 1 : -1, bord = Math.min(p.mur(q.s, c), p.mur(q.s + sp * .3, c), BORD) - 1.32 - q.l * c, La = clamp(bord / (.34 * sp), 0, 1.2); if (e * c > La) w = Math.min(w * c, route * .4 * c) * c - c * Math.min((e * c - La) * 9, 2.2); if (bord < .5 && V > 30 && e * c > La - .03) V -= 9 * dt;
      if (sol) { V += acc * dt; const S2 = S * Math.exp(-dt * this.adh); V = Math.sign(V || 1) * Math.sqrt(V * V + (S * S - S2 * S2) * .8); S = S2; } v.steer = lerp(v.steer, this.inp * clamp(9 / sp, .07, .45), 1 - Math.exp(-dt * 14)); }
    // la caisse suit la route sans jamais talonner ni décoller ; projetée en l'air, elle retombe normalement
    const pente = (p.at(q.s + 3, q.l, _b).y - p.at(q.s - 3, q.l, _b).y) / 6 * Math.cos(e), haut = v.pos.y - q.y - .02, colle = haut < .5, [ax, az] = this.redresse(v, dt, av, -pente * fx, -pente * fz), vy = colle ? pente * V + clamp(-haut * 14, -5, 5) + 9.81 * dt : l.y; rb.setLinvel({ x: fx * V - fz * S, y: vy, z: fz * V + fx * S }, true); rb.setAngvel({ x: ax, y: lerp(av.y, -w, 1 - Math.exp(-dt * 26)), z: az }, true);
    v.glisse = this.derive || Math.abs(S) > 5.5; v.drive = 0; v.brake = 0; v.mat.userData.u.uTail.value = key.dn ? 3.4 : 1; const m = 1 - Math.exp(-dt * 8); v.penche ??= [0, 0]; v.penche[0] = lerp(v.penche[0], clamp(-w * V * .0011, -.05, .05), m); v.penche[1] = lerp(v.penche[1], clamp(acc * .0011, -.035, .026), m); this.acc = acc; const der = Math.atan2(-S, Math.max(V, 1));
    // prises de risque : contresens, dérapage, aspiration, frôlements
    const gagne = n => { this.bar = Math.min(this.cap, this.bar + n); }; if (r.l < -.6 && sp > 28 && Math.abs(r.l) < 11) { this.contre += dt; gagne(dt * .075); } else { if (this.contre > 2.5) this.h.toast(`Contresens ${Math.round(this.contre * sp)} m`, 'turbo', 1100); this.contre = 0; } if (this.derive && Math.abs(der) > .1) { this.derap += dt; gagne(dt * .16); } else { if (this.derap > .9) this.h.toast('Dérapage', 'turbo', 1000); this.derap = 0; }
    if (this.gene > 0) this.gene -= dt; this.aspi = Math.max(0, this.aspi - dt * 2); for (const o of this.h.F().list) { if (o === v || o.wrecked) continue; const ds = p.ecart(r.s, o.tr.s), dl = Math.abs(o.tr.l - r.l); if (ds > 3 && ds < 22 && dl < 1.3 && sp > 34 && o.va > 20) { this.aspi = Math.min(1, this.aspi + dt * 4); gagne(dt * .05); } if (Math.abs(ds) < 4 && dl < 6 && !o.passe && sp - o.va > 16) { o.passe = true; this.h.snd.passe(clamp((sp - o.va) / 60, .25, 1) * clamp(1.25 - dl / 7, .3, 1) * (o.m > 3000 ? 1.3 : 1), Math.sign(o.tr.l - r.l) * .7); } if (!o.cr && !o.frole && sp > 26 && Math.abs(ds) < o.hl + 1.5 && dl < o.hw + 2.1) { o.frole = true; const face = o.va < 0; gagne(face ? .2 : .12); this.h.toast(face ? 'Frôlé de face' : 'Frôlement', 'turbo', 800); this.h.snd.bip(face ? 1100 : 900, .1, .07); } }
    this.topV = Math.max(this.topV, sp);
  }
  /** aligne le toit de la voiture sur la normale de la route (nx, 1, nz) et amortit : renvoie les vitesses de tangage et de roulis */
  redresse(v, dt, a, nx, nz) { const q = v.quat, ux = 2 * (q.x * q.y - q.w * q.z), uy = Math.max(v.up ?? 1, .2), uz = 2 * (q.y * q.z + q.w * q.x), k = 1 - Math.exp(-dt * 16); return [lerp(a.x, clamp((uy * nz - uz) * 11, -4, 4), k), lerp(a.z, clamp((ux - uy * nx) * 11, -4, 4), k)]; }
  /** remet le nez dans l'axe de la trajectoire : l'antidérapage de tous les pilotes, presque coupé quand on vient d'être percuté */
  tient(v, dt, f) { const vl = Math.hypot(v.vel.x, v.vel.z), a = v.rb.angvel(); if (v.up < .97 && v.up > -.3) { const q = v.quat, ux = 2 * (q.x * q.y - q.w * q.z), uz = 2 * (q.y * q.z + q.w * q.x); a.x = a.x * (1 - dt * 3) - uz * dt * 26 * f; a.z = a.z * (1 - dt * 3) + ux * dt * 26 * f; if (v.air) v.rb.setAngvel(a, true); } if (vl < 6 || v.air && v.pos.y - v.tr.y > .6) return; const q = v.tr; if (f >= .5 && v.fx * q.fx + v.fz * q.fz < .55) { v.rb.setAngvel({ x: a.x, y: lerp(a.y, -(Math.sign(v.fx * q.fz - v.fz * q.fx) || 1) * 3, 1 - Math.exp(-dt * 10)), z: a.z }, true); return; }   // parti en travers : on le remet dans le sens de la route
    const der = (v.vel.x * v.fz - v.vel.z * v.fx) / vl; v.rb.setAngvel({ x: a.x, y: lerp(a.y, clamp(-v.speed * v.steer / 2.7 + der * 5, -4, 4), 1 - Math.exp(-dt * 9 * f)), z: a.z }, true); }
  /** murs : un contact rasant frotte et redresse, un choc franc casse ; un rival sonné par le joueur ne tient plus */
  glisse(r, dt) {
    if (r.joueur && !this.auto) return this.frotte(r, dt); const v = r.v, q = v.tr, rx = -q.fz, rz = q.fx, sin = v.fx * rx + v.fz * rz, e = v.hw + Math.abs(sin) * v.hl * .9; if (v.air && v.pos.y - q.y > 1.2) return;
    for (const c of [1, -1]) {
      const m = this.p.mur(r.s, c) - .16 - e, over = q.l * c - m; if (over < -.35) continue; const vn = (v.vel.x * rx + v.vel.z * rz) * c, brut = r.sonne > 0 ? 2.2 : 20; if (vn > brut) { if (over > -.12 || vn * dt * 2 > -over) { this.epave(v, 'mur'); this.choque(v, c, vn, true); this.h.wreck(v); } continue; }
      if (vn > -.4 && over > -.2) { const j = (vn + .5 + Math.max(0, over) * 4) * v.m; v.rb.applyImpulse({ x: -rx * c * j, y: 0, z: -rz * c * j }, true); const a = v.rb.angvel(); v.rb.setAngvel({ x: a.x * .8, y: lerp(a.y, clamp(sin, -.5, .5) * 5 + (sin * c > 0 ? c * .4 : 0) - this.p.courbe(r.s) * v.speed, .35), z: a.z * .8 }, true); const l = v.rb.linvel(), f = 1 - Math.min(.05, vn * .006) - dt * .12; v.rb.setLinvel({ x: l.x * f, y: l.y, z: l.z * f }, true); this.choque(v, c, vn); }
    }
  }
  /** le joueur contre un mur : jamais d'accident, la voiture glisse le long et se remet dans l'axe */
  frotte(r, dt) {
    const v = r.v, q = v.tr, rx = -q.fz, rz = q.fx, l = v.rb.linvel(), sin = v.fx * rx + v.fz * rz, e = v.hw + Math.abs(sin) * v.hl * .9; 
    for (const c of [1, -1]) { const over = q.l * c - (Math.min(this.p.mur(r.s, c), BORD) - .18 - e), vn = (l.x * rx + l.z * rz) * c; if (over + vn * dt < 0 || vn < -.3 && over < .1) continue; let f = l.x * q.fx + l.z * q.fz; if (over > 2.5) { this.met(r, r.d, this.voieLibre(r.d), 40); r.fan = 1.5; return; } const neuf = this.t - (r.mur || -9) > .35; r.mur = this.t; f *= 1 - (neuf ? clamp((vn - 4) * .006, 0, .07) : 0) - dt * .06; const n = -(.5 + Math.max(0, over) * 7) * c;
      v.rb.setLinvel({ x: q.fx * f + rx * n, y: l.y, z: q.fz * f + rz * n }, true); const a = v.rb.angvel(); v.rb.setAngvel({ x: a.x, y: lerp(a.y, clamp((sin + c * .03) * 7, -2, 2) - this.p.courbe(r.s) * f, .3), z: a.z }, true); if (this.inp * c > 0) this.inp *= .5; this.derive = false; this.choque(v, c, neuf ? vn : Math.min(vn, 1.5)); return; }
  }
  choque(v, c, vn, fort) { const { X, snd, F, cam } = this.h, d = v.pos.distanceTo(cam.position); _w.set(c * v.hw, .55, rand(v.box[0], v.box[1]) * .8); _p.copy(_w).applyQuaternion(v.quat).add(v.pos); if (v.speed > 8 && d < 90) { X.sparks(_p, fort ? 30 : 3, fort ? 14 : 5 + v.speed * .14); if (v.cr.joueur) this.racle = 1; } if (vn > 1.6 && (v.racT || 0) < this.t) { v.racT = this.t + .14; F().dent(v, _w, _v.set(-c, 0, 0), clamp(vn * .012, .015, .12) * this.usure(v, vn * .004), .9); snd.hit(vn * (fort ? 1 : .55), d); if (v.cr.joueur) this.h.G.shake = Math.max(this.h.G.shake, Math.min(vn * .02, .22)); } }
  /** dégâts réduits tant qu'on roule : la tôle marque, puis plus rien ne plie au-delà d'un plafond, pour que la voiture reste entière jusqu'au bout */
  usure(v, plus = 0) { if (!v.cr || v.wrecked) return 1; const m = v.cr.joueur ? .3 : .9, k = (v.cr.joueur ? .3 : .6) * Math.max(0, 1 - (v.use || 0) / m); v.use = (v.use || 0) + plus * k; return k; }
  // ------------------------------------------------------------------ chocs
  /** choc d'une carrosserie : o = autre véhicule ou objet, tot = variation de vitesse cumulée */
  heurt(v, o, dir, tot, pt) {
    if (v.wrecked) return; const r = v.cr, meuble = !!o && !o.S;
    if (!r) { if (o && o.S && tot > 1.8) this.h.wreck(v); else if (tot > .8) this.flux.bump(v); return; }
    const J = this.moi;
    if (o && o.cr) {                                                      // pilote contre pilote
      const a = o.cr; if (!(r.touche && r.touche.par === a && r.touche.t < .35)) { const q = v.tr, rx = -q.fz, rz = q.fx, cote = Math.sign(q.l - o.tr.l) || 1, ds = Math.abs(this.p.ecart(v.tr.s, o.tr.s)), app = Math.abs((v.vel.x - o.vel.x) * rx + (v.vel.z - o.vel.z) * rz);
        if (ds < 3.6) { if (a.joueur) { const k = clamp(2.2 + app * .9 + (this.h.G.turbo > .3 ? 1.6 : 0) + (this.inp * cote > .3 ? 1.6 : 0), 2, 8); v.rb.applyImpulse({ x: rx * cote * k * v.m, y: 0, z: rz * cote * k * v.m }, true); r.sonne = .7 + k * .13; r.dg += k * .5; this.gagne(.05); } else { const k = r.joueur && !this.auto ? clamp(.9 + app * .3, .9, 2.4) : .35; v.rb.applyImpulse({ x: rx * cote * k * v.m, y: 0, z: rz * cote * k * v.m }, true); } }
        else if (a.joueur && this.p.ecart(v.tr.s, o.tr.s) < 0) { r.sonne = Math.max(r.sonne, .9 + tot * .12); r.dg += tot; v.rb.applyImpulse({ x: rx * rand(-2.4, 2.4) * v.m, y: 0, z: rz * rand(-2.4, 2.4) * v.m }, true); } } r.touche = { par: a, t: 0 }; if (a.joueur || r.joueur) this.h.G.shake = Math.max(this.h.G.shake, .16);
      if (!r.joueur && a.joueur && this.t > 3 && (tot > 8.5 || r.dg > 17)) { this.epave(v, 'percute'); this.h.wreck(v); } else this.encaisse(v, o, a.joueur || r.joueur ? 1 : .97); return; }
    const mou = !r.joueur && (r.sonne > 0 || r.touche?.par === J);                     // un rival percuté par le joueur ne pardonne plus
    if (r.joueur && !o || meuble) { if (!r.joueur) this.encaisse(v, null, .97); return; }
    if (!o) { if (dir.y > .6) return; const vn = Math.abs(v.prevV.x * dir.x + v.prevV.z * dir.z), q = v.tr, h = pt.y - q.y, L = Math.abs((pt.x - v.pos.x) * -q.fz + (pt.z - v.pos.z) * q.fx + q.l), dur = h > .35 && (L > 12.4 || L > this.p.mur(q.s, q.l) - .8 && Math.abs(dir.x * q.fx + dir.z * q.fz) < .8); if (!dur) { if (h > .35) this.encaisse(v, null, .96); return; }   // un trottoir ou un débris n'est pas un mur
      if (mou ? tot > 3 : r.fan <= 0 && vn > 27 && tot > 12) { this.epave(v, 'mur'); this.h.wreck(v); } else this.encaisse(v, null, vn > 12 ? .7 : .93, dir); return; }
    if (r.joueur) return this.percute(r, v, o, dir);
    if (mou ? tot > 2.6 : r.fan <= 0 && this.mortel(v, o, dir)) { this.epave(v, 'trafic'); this.h.wreck(v); return; } this.encaisse(v, o, o.m > 3000 ? .62 : o.va < -3 ? .7 : .86);
  }
  /** le joueur contre le trafic : on passe au travers en bousculant ; un accident demande un poids lourd de plein fouet, ou deux gros chocs de face coup sur coup */
  percute(r, v, o, dir) {
    const q = v.tr, G = this.h.G, face = o.va < -3, gros = o.m > 3000, vis = (v.hw + o.hw - Math.abs(o.tr.l - q.l)) / (2 * v.hw), f = v.va - o.va, bout = Math.abs(this.p.ecart(q.s, o.tr.s)) > (v.hl + o.hl) * .6 && Math.abs(dir.y) < .6, neuf = !(o.vu > this.t - .8);
    if (neuf && bout && r.fan <= 0 && vis > (gros ? .6 : .7) && f > (gros ? 44 : 60) && (gros || face)) { const sur = gros && face ? 0 : 4; if (this.t - (r.gros ?? -99) < sur || !sur) { r.gros = undefined; this.epave(v, 'trafic'); this.h.wreck(v); return; } r.gros = this.t; G.shake = Math.max(G.shake, .6); }
    const rx = -q.fz, rz = q.fx, l = v.rb.linvel(), cote = Math.sign(q.l - o.tr.l) || 1; let F = l.x * q.fx + l.z * q.fz, lat = l.x * rx + l.z * rz; if (neuf) { o.garde = v.va * (gros ? .72 : face ? bout ? .86 : .94 : bout ? .94 : .98); F = Math.min(F, o.garde); } o.vu = this.t; F = Math.max(F, Math.min(o.garde ?? F, v.va)); if (gros) { F = Math.max(F, o.va); lat = cote * Math.max(cote * lat, bout ? 9 : 2.5); }
    v.rb.setLinvel({ x: q.fx * F + rx * lat, y: Math.min(l.y, .8), z: q.fz * F + rz * lat }, true); if (gros) { const a = v.rb.angvel(); v.rb.setAngvel({ x: a.x * .3, y: clamp(a.y, -1, 1), z: a.z * .3 }, true); }
    if (neuf && !gros) { const a = o.rb.linvel(), av = face ? o.va * .2 : bout ? Math.max(o.va, F + 4) : o.va, k = -cote * clamp(f * .2, 3, 10); o.rb.setLinvel({ x: q.fx * av + rx * k, y: Math.max(a.y, clamp(f * .06, .4, 3)), z: q.fz * av + rz * k }, true); }
  }
  /** seuls les vrais face-à-face arrêtent une voiture : assez de tôle en vis-à-vis et assez de vitesse */
  mortel(v, o, dir) { const face = o.va < -3, gros = o.m > 3000, vis = (v.hw + o.hw - Math.abs(o.tr.l - v.tr.l)) / (2 * v.hw), f = Math.abs(v.va - o.va); if (Math.abs(this.p.ecart(v.tr.s, o.tr.s)) < (v.hl + o.hl) * .6 || Math.abs(dir.y) > .6) return false; return gros ? vis > (face ? .45 : .7) && f > 42 : face && vis > .7 && f > 56; }
  /** choc encaissé : la tôle plie (voir impact), la voiture garde l'essentiel de son élan et reste droite ; l'autre est chassé sur le côté */
  encaisse(v, o, garde, dir) {
    const q = v.tr, rx = -q.fz, rz = q.fx, l = v.rb.linvel(), id = o ? o.id : -1; let c = v.enc; if (!c || c.id !== id || this.t - c.t > .6) { c = v.enc = { id, t: this.t, v: Math.max(v.va, 0) * garde, neuf: true }; }
    const f = Math.max(l.x * q.fx + l.z * q.fz, Math.min(c.v, v.va + 1)); let lat = clamp(l.x * rx + l.z * rz, -5, 5); if (o && o.S && !o.cr) { const cote = Math.sign(q.l - o.tr.l) || 1, lourd = o.m > 3000;
      if (c.neuf) { const fr = Math.abs(v.va - o.va), po = clamp(fr * .2, 2.5, 8); if (!lourd) { const a = o.rb.linvel(), av = o.va < -3 ? o.va * .25 : Math.max(o.va, f + 2), k = -cote * po; o.rb.setLinvel({ x: q.fx * av + rx * k, y: Math.max(a.y, clamp(fr * .05, 0, 2)), z: q.fz * av + rz * k }, true); } if (v.cr.joueur && fr > 12) { this.h.G.shake = Math.max(this.h.G.shake, .4); this.h.G.blanc = Math.max(this.h.G.blanc, .12); } } lat = cote * Math.max(cote * lat, lourd ? 5 : 1); }
    else if (dir && Math.abs(dir.x * q.fx + dir.z * q.fz) > .5) lat = -Math.sign(q.l || 1) * 5; c.neuf = false; const a = v.rb.angvel(); v.rb.setLinvel({ x: q.fx * f + rx * lat, y: Math.min(l.y, .8), z: q.fz * f + rz * lat }, true); v.rb.setAngvel({ x: a.x * .3, y: clamp(a.y * .4, -1.2, 1.2), z: a.z * .3 }, true);
  }
  gagne(n) { this.bar = Math.min(this.cap, this.bar + n); }
  /** note la cause d'une sortie juste avant que la voiture devienne une épave */
  epave(v, cause) { v.cause ??= cause; }
  /** appelé quand un véhicule vient d'être détruit */
  detruit(v) {
    const r = v.cr, G = this.h.G; if (!r || r.hs > 0) return; const par = r.touche && r.touche.t < 2.8 ? r.touche.par : null; r.hs = r.joueur ? 99 : this.E.genre === 'chasse' ? 3.2 : 5;
    if (v.vel.length() > 14) { const q = v.tr; v.rb.applyImpulse({ x: 0, y: rand(1.6, 3.6) * v.m, z: 0 }, true); const s = v.speed * .09; v.rb.setAngvel({ x: rand(-1, 1) + q.fz * s, y: rand(-3, 3), z: rand(-1, 1) - q.fx * s }, true); }
    if (r.joueur) { v.arcade = false; v.penche = null; v.rb.setDominanceGroup(0); if (this.vitrine) { r.hs = 3; return; } this.sorties++; this.tomb = 0; this.suite = 0; this.choc = .001; this.vengeance = par && !par.joueur ? par : null; this.bar = Math.max(0, this.bar - .25); this.cap = Math.max(1, this.cap - 1); this.bar = Math.min(this.bar, this.cap); G.state = 'choc'; G.t = 0; G.elan = 1; G.turbo = 0; G.hitStop = .28; G.blanc = .5; G.yaw = Math.atan2(-v.tr.fx, -v.tr.fz) + .5; G.pitch = .24; document.body.dataset.s = 'choc'; this.h.toast(par && !par.joueur ? `${par.nom} vous a sorti` : v.cause === 'mer' ? 'À la mer' : 'Accident', '', 1500); this.derive = false; return; }
    if (this.vitrine) return; const J = this.moi, apres = J.v.wrecked && this.choc > 0 && v.pos.distanceTo(J.v.pos) < 14, mien = par && par.joueur || apres; if (!mien) { if (v.pos.distanceTo(J.v.pos) < 120) this.h.toast(`${r.nom} est sorti`, '', 1000); return; } this.takedown(r, apres);
  }
  takedown(r, apres) {
    const { G, snd, toast } = this.h, rev = this.vengeance === r; this.td_n++; this.suite++; this.suiteT = 9; this.cap = Math.min(3, this.cap + (rev ? 2 : 1)); this.bar = this.cap; const c = r.v.cause, t = apres ? 'Takedown dans l\'épave' : rev ? 'Vengeance' : c === 'mer' ? 'Takedown à la mer' : c === 'trafic' ? 'Takedown dans le trafic' : c === 'mur' ? 'Takedown contre le mur' : 'Takedown'; if (rev) this.vengeance = null;
    toast(this.suite > 1 && !rev && !apres ? `${t} ×${this.suite}` : t, 'turbo', 2100); snd.carillon(1 + Math.min(this.suite, 5) * .12); G.blanc = Math.max(G.blanc, .22); G.shake = Math.max(G.shake, .25); this.h.compte?.(this.td_n);
  }
  voieLibre(d) { let best = 5.45, m = -1; for (const l of [5.45, 1.95, 8.95, -1.95]) { let g = 60; for (const v of this.h.F().list) if (v.tr) { const e = this.p.ecart(this.p.idx(d) * this.p.pas, v.tr.s); if (Math.abs(v.tr.l - l) < 2.6 && e > -14 && e < g) g = Math.abs(e); } if (g > m + 4) { m = g; best = l; } } return best; }
  revient(r) { const J = this.moi; let d = r.d; if (!r.joueur) { const e = r.d - J.d; if (this.E.genre === 'chasse') d = J.d + rand(35, 60) * (r.i % 2 ? 1 : -1); else d = J.d + clamp(e, -110, 260); while (Math.abs(d - J.d) < 34) d -= 12; } this.met(r, d, this.voieLibre(d), r.joueur ? 42 : clamp(J.v.speed, 30, 48)); r.fan = r.joueur ? 3 : 1; }
  classe() { const L = this.L = [...this.R].sort((a, b) => (a.fini || 1e9) - (b.fini || 1e9) || b.d - a.d); L.forEach((r, i) => r.place = i + 1); }
  // ------------------------------------------------------------------ règles, par image
  image(rdt) {
    const { G, snd, toast, numero } = this.h, E = this.E, J = this.moi, P = this.p; this.racle *= Math.exp(-rdt * 9); if (this.vitrine) return;
    if (this.suite && (this.suiteT -= rdt) < 0) this.suite = 0;
    if (G.state === 'choc') { this.choc += rdt; if (this.choc > 1.2 && this.h.dirige()) G.elan -= rdt / 3.2; const v = J.v; if (this.choc > 3 || this.choc > 1.7 && v.vel.length() < 2.5 || this.choc > 2.1 && v.pos.y < -1.4 || this.choc > .7 && this.h.key.e) { this.choc = 0; J.hs = 0; this.revient(J); this.camD = null; G.state = 'course'; G.t = 0; document.body.dataset.s = 'course'; G.blanc = .9; G.hitStop = 0; } }
    this.classe(); if (this.fin) { this.fin += rdt; if (this.fin > 4.2 && G.state === 'arrivee') this.h.fini(this); return; } if (G.state === 'grille' || G.state === 'intro') return;
    for (const r of this.R) { const t = Math.floor(r.d / P.long); if (t > r.tours) { r.tours = t; if (E.tours && t >= E.tours && !r.fini) r.fini = this.t; if (r.joueur && E.tours && t < E.tours) { toast(t === E.tours - 1 ? 'Dernier tour' : `Tour ${t + 1}`, '', 1500); snd.bip(780, .25, .12); } } }
    if (E.temps) { const k = Math.ceil(E.temps - this.t); if (k !== this.annonce && k <= 5 && k > 0) numero(k, true), snd.bip(330, .1, .1); this.annonce = k; if (k <= 0) this.arrive(); } else if (J.fini) this.arrive();
  }
  arrive() { const { G, toast, snd } = this.h; if (this.fin) return; if (!this.E.temps) { let k = 0; for (const r of this.L) if (!r.fini) r.fini = this.t + 1e3 + k++; this.classe(); } this.fin = .001; if (this.moi.v.wrecked) { this.moi.hs = 0; this.revient(this.moi); } G.state = 'arrivee'; G.t = 0; G.turbo = 0; G.blanc = 1; this.derive = false; document.body.dataset.s = 'arrivee'; this.camD = null; toast(this.E.temps ? 'Terminé' : this.moi.place === 1 ? 'Victoire' : `${ord(this.moi.place)} à l'arrivée`, '', 3200); snd.carillon(1.3); }
  medaille() { const m = this.E.med, n = this.E.temps ? this.td_n : this.moi.place; return this.E.temps ? n >= m[0] ? 3 : n >= m[1] ? 2 : n >= m[2] ? 1 : 0 : n <= m[0] ? 3 : n <= m[1] ? 2 : n <= m[2] ? 1 : 0; }
  /** ralenti demandé par la course */
  temps() { const G = this.h.G; return G.state === 'choc' ? this.choc < 1.5 || this.h.key.sp && G.elan > 0 ? .3 : .85 : G.state === 'arrivee' || G.state === 'end' ? .45 : 1; }
  // ------------------------------------------------------------------ caméra
  borne(v, m = .7) { const q = this.p.proj(v.x, v.z, this._ci ?? -1, _b); this._ci = q.i; const l = clamp(q.l, -this.p.mur(q.s, -1) + m, this.p.mur(q.s, 1) - m); if (l !== q.l) { v.x += -q.fz * (l - q.l); v.z += q.fx * (l - q.l); } v.y = Math.max(v.y, q.y + .55); const T = this.p.tunnel; if (q.s > T[0] - 3 && q.s < T[1] + 3) v.y = Math.min(v.y, 5.6); return v; }
  camera(rdt, c) {
    const G = this.h.G, p = this.p, J = this.moi, v = J.v, k = r => 1 - Math.exp(-rdt * r); let want = 60;
    if (this.vitrine) { const s = this.plan; if (!s || (s.t += rdt) > 6.5 || p.ecart(s.s, this.L[0].s) > 45) { const r = this.L[Math.random() * 3 | 0], e = 78, sd = rand(-1, 1) < 0 ? -1 : 1, S = r.s + e; this.plan = { t: 0, s: S, r, l: sd * rand(8, 10.6), h: rand(.7, 1) < .85 ? rand(.7, 1.3) : rand(3, 5) }; } const q = this.plan, o = p.at(q.s, q.l, _a); c.position.set(o.x, o.y + q.h, o.z); this.borne(c.position, .5); _v.copy(q.r.v.pos); _v.y += .7; if (q.t < rdt * 1.5) this.camT.copy(_v); else this.camT.lerp(_v, k(14)); c.lookAt(this.camT); want = clamp(3400 / Math.max(c.position.distanceTo(_v), 12) * .5, 24, 62); this.foyer = this.camT; return want; }
    if (G.state === 'intro') { const h = G.t / 5.6, e = h * (2 - h), o = p.at(J.d + lerp(74, 20, e), lerp(-9, -6.5, e), _a); c.position.set(o.x, o.y + lerp(7, 1.5, e), o.z); this.borne(c.position); const q = p.at(J.d + 14, 4, _a); c.lookAt(q.x, q.y + 1, q.z); this.foyer = _p.set(q.x, q.y, q.z); return 46; }
    if (['choc', 'arrivee', 'end'].includes(G.state)) { const ar = G.state !== 'choc'; if (G.drag > 0) G.drag -= rdt; else G.yaw += rdt * (ar ? .3 : .22); const far = ar ? 6.4 : 8.5, pt = G.pitch; _v.set(Math.sin(G.yaw) * Math.cos(pt), Math.sin(pt), Math.cos(G.yaw) * Math.cos(pt)).multiplyScalar(far).add(v.pos); _v.y += .4; this.borne(_v); if (this.camD !== ar) { this.camD = ar; this.camP.copy(_v); this.camT.copy(v.pos); } if (ar) this.camP.copy(_v); else this.camP.lerp(_v, k(5)); this.camP.y = Math.max(this.camP.y, .6); _w.copy(v.pos); _w.y += .7; this.camT.lerp(_w, k(16)); c.position.copy(this.camP); c.lookAt(this.camT); this.foyer = this.camT; return 54; }
    // poursuite : basse et proche, elle suit la trajectoire avec un léger retard, recule à l'accélération et s'ouvre avec la vitesse
    const sp = Math.max(v.speed, 0), vif = clamp((sp - 12) / 60, 0, 1); _v.set(v.fx, 0, v.fz).normalize(); _w.copy(v.vel).setY(0); if (_w.length() > 5 && sp > 4) _v.lerp(_w.normalize(), .55).normalize(); const a = Math.atan2(_v.x, _v.z); if (this.camD === null || typeof this.camD !== 'object' || !this.camD) this.camD = { a, y: v.pos.y, r: 0, d: 0, w: 0 }; const D = this.camD; let da = a - D.a; da = Math.atan2(Math.sin(da), Math.cos(da)); D.a += da * k(7.5); D.y = lerp(D.y, v.pos.y, k(v.air ? 6 : 18)); D.d = lerp(D.d, clamp(this.acc * .022, -.5, .55), k(3.5)); const dist = v.box[1] + 2.75 + D.d;
    this.camP.set(v.pos.x - Math.sin(D.a) * dist, D.y + 1.62 - vif * .22, v.pos.z - Math.cos(D.a) * dist); this.borne(this.camP, .5); c.position.copy(this.camP); this.camT.set(v.pos.x + Math.sin(D.a) * 9, D.y + 1.12, v.pos.z + Math.cos(D.a) * 9); if (sp > 5) { const o = p.at(J.s + 14, 0, _a); this.camT.y = lerp(this.camT.y, o.y + 1.12, .5); } c.lookAt(this.camT);
    D.r = lerp(D.r, clamp(-this.inp * vif * .035 - (this.derive ? this.dS * .03 : 0), -.07, .07), k(4)); c.rotateZ(D.r); const t = this.t, b = vif * vif * .009 + G.turbo * .008; c.position.y += (Math.sin(t * 71) + Math.sin(t * 113 + 1)) * b * .6; c.position.x += Math.sin(t * 89 + 2) * b * .6; c.rotateX(Math.sin(t * 97) * b * .05); this.foyer = _p.copy(v.pos); return 57 + vif * 17 + G.turbo * 9;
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
    const voir = G.state === 'course', pris = []; this.R.slice(1).map((r, i) => [r, i, r.v.pos.distanceTo(cam.position)]).sort((a, b) => a[2] - b[2]).forEach(([r, i, d]) => { const e = this.noms[i], v = r.v; _v.copy(v.pos); _v.y += 1.75; _v.project(cam); const px = (_v.x * .5 + .5) * innerWidth, py = (-_v.y * .5 + .5) * innerHeight; if (!voir || v.wrecked || d > 95 || _v.z > 1 || pris.some(q => Math.abs(q[0] - px) < 84 && Math.abs(q[1] - py) < 26)) { e.style.opacity = 0; return; } pris.push([px, py]); e.style.opacity = clamp((95 - d) / 25, 0, 1); if (e.dataset.r !== r.nom) { e.dataset.r = r.nom; e.firstChild.textContent = r.nom; } e.classList.toggle('v', this.vengeance === r); e.classList.toggle('s', r.sonne > 0); e.style.transform = `translate(-50%,-100%) translate(${px.toFixed(1)}px,${py.toFixed(1)}px) scale(${clamp(16 / d, .55, 1).toFixed(2)})`; });
  }
}
