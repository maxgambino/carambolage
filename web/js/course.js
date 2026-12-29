// Course et chasse : pilotes rivaux, percussions, takedowns, turbo gagné en prenant des risques, remise en piste après une sortie
import * as THREE from 'three';
import { V3, Q4, clamp, lerp, rand } from './lib.js';
import { Flux } from './flux.js';
import { Traffic, LANES } from './traffic.js';
import { Voiture, REG, tenue, aspire } from './moteur.js';
import { K as MEUBLES } from './world.js';
export const COURSES = [
  { id: 'port', genre: 'course', nom: 'Sprint du port', brief: 'Deux tours contre cinq pilotes. Même voiture, mêmes chocs, mêmes dégâts pour tous.', sens: 1, tours: 2, rivaux: 5, force: .8, dense: .85, med: [1, 2, 3] },
  { id: 'chasse', genre: 'chasse', nom: 'La chasse', brief: 'Deux minutes. Une seule règle : sortir le plus de rivaux possible de la route.', sens: 1, temps: 120, rivaux: 5, force: .9, dense: .72, med: [4, 2, 1] },
  { id: 'envers', genre: 'course', nom: 'À rebours', brief: 'Deux tours du circuit à l\'envers, trafic plus dense et pilotes plus agressifs.', sens: -1, tours: 2, rivaux: 5, force: .76, dense: .95, med: [1, 2, 3], apres: 'port' },
];
const PILOTES = [['Kessler', 0x1558c0], ['Ibarra', 0xe0a800], ['Novak', 0x14823c], ['Sorel', 0xd8dade], ['Okoye', 0x6a1fa0], ['Lindqvist', 0xe0560a]];
/** ce que le moteur du joueur donne à chaque vitesse, sans puis avec turbo : les rivaux ont exactement la même voiture */
const PUISSANCE = [false, true].map(turbo => Array.from({ length: 128 }, (_, V) => { const m = new Voiture(V); m.gaz = 1; for (let i = 0; i < 24; i++) m.avance(1 / 60, { x: 0, gaz: true, frein: false, main: false, turbo }); return (m.V - V) / .4; }));
const pousse = (V, turbo) => { const t = PUISSANCE[+turbo], x = clamp(V, 0, 126.9), i = x | 0; return lerp(t[i], t[i + 1], x - i); };
/** au-delà, tout pilote est à l'accident : mur ou arbre, face à face, poids lourd, arrière d'une voiture (m/s perdus d'un coup) */
/** ce que coûte un choc contre le décor, selon la vitesse perdue (m/s) : comme l'énergie, deux fois plus vite fait quatre fois plus mal. On peut frotter, pas s'écraser */
const dur_ = vn => .085 * Math.max(0, vn - 1) ** 2;
/** mobilier scellé dans le trottoir : il casse, mais il se paie */
const SCELLE = new Set(['tree', 'palm', 'lamp', 'signal', 'bollard', 'shelter', 'pump', 'morris', 'kiosque', 'mailbox', 'cabinet', 'bench']);
const FATAL = { mur: 34, face: 38, lourd: 33, dos: 47, pilote: 23 };
/** vitesse d'un coup de volant, en travers de la route (m/s) */
const ELAN = 6.5;
const ord = n => n === 1 ? '1er' : n + 'e', chrono = t => `${Math.floor(t / 60)}:${(t % 60).toFixed(1).padStart(4, '0').replace('.', ',')}`;
export { ord, chrono };
const _a = {}, _b = {}, _v = new V3(), _w = new V3(), _p = new V3(), _q = new Q4(), $ = id => document.getElementById(id), mesure = Traffic.prototype.measure;
export class Course {
  /** h : tout ce que la boucle principale prête (F, W, X, snd, G, key, cam, toast, numero, wreck, aftertouch, fouet, fini, joueur) */
  constructor(h) { this.h = h; this.on = false; this.flux = new Flux({ visible: h.visible, horn: h.horn, repere: v => this.repere(v) }); this.R = []; this.camP = new V3(); this.camT = new V3(); }
  get moi() { return this.R[0]; }
  /** état de la voiture du joueur, sur 100 ; chaque rival a le sien, abîmé par les mêmes règles */
  get etat() { return this.R[0]?.etat ?? 100; }
  set etat(x) { if (this.R?.[0]) this.R[0].etat = x; }
  repere(v) { mesure(v); v.tr = this.p.proj(v.pos.x, v.pos.z, v.tr ? v.tr.i : -1, v.tr || {}); v.va = v.vel.x * v.tr.fx + v.vel.z * v.tr.fz; }
  // ------------------------------------------------------------------ départ
  prepare(E, vitrine = false) {
    const { F, W } = this.h; this.E = E; this.on = true; this.vitrine = vitrine; this.p = W().sens(E.sens); this.R = []; const n = E.rivaux + 1; Object.assign(this, { t: 0, td_n: 0, sorties: 0, tomb: 0, cap: 1, bar: .35, choc: 0, fin: 0, suite: 0, frole: new Set(), contre: 0, derap: 0, derive: false, aspi: 0, vengeance: null, inp: 0, annonce: 0, racle: 0, record: 0, topV: 0, cri: 0, flamme: 0, trot: 0, points: 0, meilleur: 0, banque: null, combo: { n: 0, pts: 0, t: 0, mult: 1, nom: '' }, virage: null, tourT: 0, tours: [], sonE: [], camD: null, plan: null, acc: 0 });
    for (let k = 0; k < n; k++) { const moi = k === 0, g = moi ? n - 1 : k - 1, d = -9 - g * 7.5, l = g % 2 ? 6.9 : 3.1, q = moi ? ['Vous', this.h.teinte?.() ?? 0xb00d08] : PILOTES[(k - 1) % PILOTES.length]; const r = { i: k, nom: q[0], coul: q[1], joueur: moi, d, tours: 0, cible: l, but: l, think: 0, sonne: 0, hs: 0, fan: 0, agr: rand(.5, 1), att: rand(4, 9), k: [1, 1.015, 1.005, .995, .985, .975][k % 6], tur: 0, desaxe: 0, reserve: .35, fini: 0, etat: 100, z: [0, 0, 0, 0], recup: 0 }; this.R.push(r); this.met(r, d, l, 0); }
    this.flux.pose(F(), this.p, this.moi.d, this.h.lite, E.dense); for (const v of F().list) this.repere(v); for (let i = 0; i < 8; i++) this.flux.update(1 / 60, this.moi.d); for (const v of F().list) this.repere(v); this.classe();
  }
  /** pose (ou remplace) la voiture d'un pilote sur la piste */
  met(r, d, l, sp) {
    const { F } = this.h, o = this.p.at(d, l, _a); if (r.v && !r.v.dead) F().remove(r.v); const v = r.v = F().add('coupe', o.x, o.y + .04, o.z, Math.atan2(-o.fx, -o.fz), { player: r.joueur, paint: r.coul, m: 1500, speed: sp }); v.grip = 4.4; v.cr = r; v.arr = 1; r.etat = 100; r.z = [0, 0, 0, 0]; r.desaxe = r.recup = r.prepa = 0; r.assaut = r.pris = r.fonce = null; if (r.joueur) this.etale(v, r); r.imp = r.vc = undefined; if (r.joueur) { v.rb.enableCcd(false); // l'anti-traversée figeait la voiture le long des murs
      this.derive = false; this.inp = 0; this.virage = null; r.mot = new Voiture(sp); r.wp = undefined; r.envers = 0; } r.d = d; r.cible = r.but = l; r.hs = 0; r.sonne = 0; r.touche = null; if (r.joueur) this.h.joueur(v); this.repere(v); r.s = v.tr.s; r.l = v.tr.l;
  }
  // ------------------------------------------------------------------ pas de simulation
  sim(dt) {
    const F = this.h.F(), p = this.p, G = this.h.G, go = this.vitrine || G.state !== 'grille' && G.state !== 'intro'; for (const v of F.list) this.repere(v);
    for (const r of this.R) { const q = r.v.tr; r.d += p.ecart(r.s, q.s); r.s = q.s; r.l = q.l; r.sonne -= dt; r.fan -= dt; r.desaxe -= dt; r.att -= dt; this.sillage(r, dt); if (r.touche && (r.touche.t += dt) > 4) r.touche = null; }
    this.flux.update(dt, this.moi.d); if (go) this.t += dt;
    for (const r of this.R) {
      const v = r.v; if (r.hs > 0) { if ((r.hs -= dt) <= 0) this.revient(r); continue; } if (v.wrecked) continue; if (!go) { v.brake = 1; v.drive = 0; continue; } v.rb.wakeUp();
      this.decor(r); if (v.wrecked) continue; this.attaques(r, dt); if (v.wrecked) continue; if (r.joueur && !this.auto) this.pilote(r, dt); else this.conduit(r, dt); this.glisse(r, dt);
      if (v.up < .15 && v.vel.length() < 9 || v.pos.y < p.y[v.tr.i] - 1.4) { this.epave(v, v.pos.y < -1 ? 'mer' : ''); this.h.wreck(v); }
      if (r.joueur && !this.auto) { const c = r.jalon; if (!c || this.t - c.t > .8 || this.t < c.t) { if (c && this.t - c.t < 1 && r.pousse > .7 && Math.hypot(v.pos.x - c.x, v.pos.z - c.z) < 1.5) { this.met(r, r.d, this.voieLibre(r.d), 25); r.fan = 1.5; } r.jalon = { t: this.t, x: r.v.pos.x, z: r.v.pos.z }; r.pousse = 0; } if (r.gaz) r.pousse += dt; }
      else { r.lent = v.vel.length() < 4 ? (r.lent || 0) + dt : 0; if (r.lent > 2.5) { r.lent = 0; this.met(r, r.d, this.voieLibre(r.d), 20); r.fan = 1.5; } }
    }
  }
  /** aspiration : juste derrière une voiture lancée, l'air pousse moins fort. La même règle pour les six pilotes */
  sillage(r, dt) { let s = 0; const v = r.v; if (v.speed > 30) for (const o of this.h.F().list) { if (o === v || o.wrecked || !o.tr || o.va < 18 || Math.abs(o.tr.l - r.l) > 1.6) continue; const d = this.p.ecart(r.s, o.tr.s); if (d > 3 && d < 32) { s = 1; break; } } r.sil = lerp(r.sil || 0, s, 1 - Math.exp(-dt * 3)); }
  /** ce que le décor fixe prend à chaque voiture : la vitesse demandée avant le pas de physique, moins celle qui en ressort. Aucun choc ne peut y échapper */
  avant() { for (const r of this.R) { const v = r.v; if (v.wrecked || r.hs > 0 || r.joueur && this.auto) { r.vc = null; continue; } const l = v.rb.linvel(); (r.vc ||= {}).x = l.x; r.vc.z = l.z; } }
  apres() {
    for (const r of this.R) {
      const v = r.v, c = r.vc; if (!c || v.wrecked) continue; const l = v.rb.linvel(), dx = c.x - l.x, dz = c.z - l.z, perte = Math.hypot(dx, dz); if (perte < 2) continue;
      const q = v.tr, lat = dx * -q.fz + dz * q.fx, cote = Math.sign(q.l) || 1, bord = this.p.mur(q.s, q.l) - Math.abs(q.l) < v.hl + 1.2, cause = bord && lat * cote > perte * .5 ? 'mur' : 'arbre'; r.arbre = this.t; r.imp = { perte, cote, cause, f: c.x * q.fx + c.z * q.fz };
    }
  }
  /** contre un mur, la voiture ripe : elle garde son élan le long du mur, s'en écarte un peu et son nez revient dans l'axe */
  ripe(v, c, f, n) {
    const q = v.tr, rx = -q.fz, rz = q.fx, y = v.rb.linvel().y, a = v.rb.angvel(), sens = v.fx * q.fx + v.fz * q.fz < 0 ? -1 : 1, sin = (v.fx * rx + v.fz * rz) * sens; v.rb.setLinvel({ x: q.fx * f - rx * n * c, y, z: q.fz * f - rz * n * c }, true);
    if (v.cr.joueur && v.cr.mot && !this.auto && this.h.sens() * c < 0 && sin * c < .05) { v.cr.ripe = 0; v.cr.mc = c; v.cr.wp = undefined; return; }   // on braque pour s'écarter : l'arrière peut retoucher le mur, il pousse la voiture mais ne reprend pas le volant
    const w = clamp(sin * c > -.05 ? (sin + c * .05) * 8 * sens : 0, -4, 4); v.rb.setAngvel({ x: a.x, y: w - this.p.courbe(q.s) * f, z: a.z }, true); const m = v.cr.mot; if (m && v.cr.joueur) { m.w = -w; m.drift = 0; v.cr.wp = undefined; v.cr.ripe = .22; v.cr.mc = c; } else v.cr.sonne = Math.max(v.cr.sonne, .3);
  }
  /** au pas suivant, une fois connus les chocs entre voitures (percute les compte déjà), le décor présente la note */
  decor(r) {
    const v = r.v, i = r.imp; r.imp = null; if (!i || v.wrecked || this.t - (r.vehic ?? -9) < .4) return; const { perte, cote, cause } = i;
    if (this.t - (r.choc ?? -9) < .3 && perte < 12) return; r.choc = r.mur = this.t; this.choque(v, cote, perte, perte > 9); const G = this.h.G; if (r.joueur) { G.shake = Math.max(G.shake, clamp(perte * .055, .1, .9)); if (perte > 14) G.hitStop = Math.max(G.hitStop, .05); }
    if (perte > FATAL.mur && r.fan <= 0) { this.epave(v, cause); this.h.wreck(v); } else if (!this.blesse(dur_(perte), cause, r, cause === 'mur' ? cote > 0 ? 3 : 2 : 0) && cause === 'mur') this.ripe(v, cote, i.f * (1 - clamp(perte * .014, 0, .4)), 1.6 + perte * .08);
  }
  get auto() { return this.vitrine || this.fin > 0; }
  /** conduite automatique : trajectoire, trafic, freinage avant virage, et l'envie de taper le joueur */
  conduit(r, dt) {
    const v = r.v, p = this.p, sp = Math.max(v.speed, 1), J = this.moi; v.arcade = false; if ((r.think -= dt) <= 0) { r.think = rand(.09, .15); this.choisit(r); }
    r.cible += clamp(r.but - r.cible, -dt * (r.vise ? 12 : 8), dt * (r.vise ? 12 : 8)); const o = p.at(r.s + 7 + sp * .4, r.cible, _a), dx = o.x - v.pos.x, dz = o.z - v.pos.z, L2 = dx * dx + dz * dz; let st = Math.atan(2 * 2.7 * (-dx * v.fz + dz * v.fx) / L2); const mx = 2.7 * tenue(sp) * .92 / Math.max(sp * sp, 110); if (r.sonne > 0) st *= .4; v.steer = lerp(v.steer, clamp(st, -Math.min(mx, .45), Math.min(mx, .45)), 1 - Math.exp(-dt * 14)); v.arr = 1; this.tient(v, dt, r.sonne > 0 ? .3 : 1);
    // même moteur, même adhérence que le joueur : seul change le talent, un peu plus ou un peu moins près de la limite
    const e = r.joueur ? 0 : r.d - J.d, T = clamp(this.E.force * r.k, .6, 1); let vm = 125; if (this.E.genre === 'chasse' && !this.vitrine) vm = J.v.wrecked ? 34 : clamp(Math.max(J.v.speed, 42) - (e - 14 * (r.i - 2)) * .26, 30, 96); if (r.joueur) vm = Math.max(54, Math.min(sp, 72));
    const lien = this.E.temps || r.joueur ? 1 : 1 - clamp(e / 1500, -.06, .06);                      // course : à peine plus prudent devant, à peine plus pressé derrière
    for (let d = 8; d < 240; d += 14) { const k = Math.max(Math.abs(p.courbe(r.s + d)), 1e-4); let c = Math.sqrt(28 / k); c = Math.sqrt(tenue(c) * .5 * T * lien / k); vm = Math.min(vm, Math.sqrt(c * c + 30 * T * Math.max(0, d - 10))); } if (r.gene) vm = Math.min(vm, r.gene);
    r.reserve = Math.min(1, r.reserve + dt * .035); const veut = vm > sp + 10 && sp > 32 && r.sonne <= 0; r.boost = veut && r.reserve > (r.boost ? .02 : .3); if (r.boost) r.reserve -= dt * .22 * (1 + .6 * r.z[1]); r.tur = lerp(r.tur, r.boost ? 1 : 0, 1 - Math.exp(-dt * 6));
    v.drive = clamp((vm - sp) * 2, -3, (pousse(sp, r.boost) + aspire(sp, r.sil) + sp * .02) * T * lien * (.72 + .28 * this.forme(r))); v.brake = sp > vm + 1.5 ? clamp((sp - vm) * .09, .05, 1) : 0; v.mat.userData.u.uTail.value = v.brake > .06 ? 3.4 : 1;
  }
  choisit(r) {
    const v = r.v, p = this.p, sp = Math.max(v.speed, 8), J = this.moi, G = this.h.G, k = p.courbe(r.s + 30 + sp * .3), mD = Math.min(9.6, p.mur(r.s + 25, 1) - 1.7), mG = -Math.min(9.6, p.mur(r.s + 25, -1) - 1.7), ligne = Math.max(clamp(k * 900, -6, 6) + 4 + (r.i - 2.5) * 1.2, 1.5); r.gene = 0; r.vise = false;
    // attaque : à la hauteur d'un autre pilote, joueur ou non, il donne un coup de volant
    if (!r.joueur && !this.auto && this.t > 10 && r.att < 0) {
      let T = null, m = 99; for (const a of this.R) { if (a === r || a.v.wrecked || a.hs > 0 || a.fan > 0) continue; const d = Math.abs(p.ecart(r.s, a.s)); if (d < 6.5 && Math.abs(a.l - r.l) < 7.5 && d < m) { m = d; T = a; } }
      if (r.haine && !r.haine.v.wrecked && Math.abs(p.ecart(r.s, r.haine.s)) < 12) T = r.haine; const fin = () => { r.att = rand(20, 36) / (r.agr * this.E.force * (this.vengeance === r ? 2 : 1)); r.prepa = 0; r.haine = null; };
      // il se cale à la hauteur, s'écarte un instant (c'est là qu'on peut le voir venir), puis donne le même coup de volant que le joueur
      if (T) { const c = Math.sign(T.l - r.l) || 1, ec = p.ecart(r.s, T.s); r.vise = true; r.gene = Math.max(T.v.speed + clamp(ec * 1.1, -5, 7), 12); r.but = clamp(T.l - c * (r.prepa ? 3.7 : 2.9), mG, mD); r.sur = T; if (r.prepa) { if (this.t - r.prepa > .5) { if (this.portee(r, c)) { this.coup_(r, c); fin(); } else if (this.t - r.prepa > 1.2) fin(); } } else if (this.portee(r, c)) r.prepa = this.t; else if (r.att < -4) fin(); return; }
    }
    let best = 1e9, but = r.cible, dur = 0; for (let c = mG; c <= mD + .01; c += 1.55) {
      let q = Math.abs(c - ligne) * .13 + Math.abs(c - r.but) * .1 + (c < 1 ? 2.4 + (1 - c) * .25 : 0); for (const o of this.h.F().list) { if (o === v || !o.tr) continue; const ds = p.ecart(r.s, o.tr.s); if (ds < -7 || ds > 110) continue; const dl = Math.abs(c - o.tr.l), larg = o.hw + 1.35; if (o.cr && !o.wrecked) { if (Math.abs(ds) < 6.5) { if (dl < larg + 1) q += 3.5; } else if (ds > 0 && sp - o.va > 1 && (ds - 5) / (sp - o.va) < 1.6 && dl < larg) q += 3.5; continue; } const vv = sp - o.va; if (vv < .5) continue; const t1 = Math.max(0, (ds - o.hl - 2.4) / vv), t2 = (ds + o.hl + 2.4) / vv; if (t1 > 3.4 || t2 < 0) continue;
        // où serai-je, en travers de la route, pendant que je le croise ?
        const x1 = r.l + clamp(c - r.l, -7 * Math.max(t1 - .25, 0), 7 * Math.max(t1 - .25, 0)), x2 = r.l + clamp(c - r.l, -7 * Math.max(t2 - .25, 0), 7 * Math.max(t2 - .25, 0)), lo = Math.min(x1, x2), hi = Math.max(x1, x2), e = o.tr.l < lo ? lo - o.tr.l : o.tr.l > hi ? o.tr.l - hi : 0; if (e < larg) q += 12 / (t1 + .3); else if (e < larg + .7) q += 1.4 / (t1 + .4); }
      if (q < best) { best = q; but = c; } } r.but = but; if (best > 7.5) { let g = 1e3, gv = 0; for (const o of this.h.F().list) { if (o === v || !o.tr) continue; const ds = p.ecart(r.s, o.tr.s) - o.hl - 2.2; if (ds > 0 && ds < g && Math.abs(but - o.tr.l) < o.hw + 1.2) { g = ds; gv = o.va; } } if (g < 1e3) r.gene = Math.max(gv, 0) + Math.sqrt(2 * 14 * Math.max(g - 3, 0)) * .8; }
  }
  /** la voiture du joueur : tout passe par le moteur de conduite (moteur.js). Ni guidage ni suivi de la route : le volant tourne les roues, les pneus font le reste */
  pilote(r, dt) {
    const v = r.v, { key, G, snd } = this.h, p = this.p, q = v.tr, rb = v.rb, l = rb.linvel(), av = rb.angvel(), h = Math.hypot(v.fx, v.fz) || 1, fx = v.fx / h, fz = v.fz / h, x = this.h.sens(), m = r.mot; v.arcade = true;
    // la physique a pu pousser la voiture (choc, mur) : le modèle repart de sa vitesse réelle
    m.V = l.x * fx + l.z * fz; m.S = -l.x * fz + l.z * fx; if (r.wp !== undefined) { const d = -av.y - r.wp, lim = r.desaxe > 0 && r.sonne > 0 ? 2.2 : 0; if (lim && Math.abs(d) > .04) m.w += clamp(d, -lim, lim); }   // un frôlement ne tourne pas le volant à la place du joueur : seul un vrai coup fait pivoter la voiture
    const b = p.bord(q.s, q.l), marche = b === 'mur' || b === 'pont' ? 0 : clamp((Math.abs(q.l) - 10.9) / .25, 0, 1), haut = v.pos.y - q.y - .02 - marche * .15, sol = haut < .45, frein = !!key.dn, main = !!(key.sh || key.e), turbo = key.sp && this.bar > .001 && !frein && m.V > -1;
    if (turbo) this.bar = Math.max(0, this.bar - dt * .22 * (1 + .6 * r.z[1])); else if (this.bar <= .001) key.sp = 0; G.turbo = lerp(G.turbo, turbo ? 1 : 0, 1 - Math.exp(-dt * 7)); if (!turbo) this.bar = Math.min(this.cap, this.bar + dt * .035); else if (!this.souf) { this.flamme = .2; this.coup = .95; G.shake = Math.max(G.shake, .16); snd.leve(.9); } this.souf = turbo; const gaz = (key.up || turbo) && !frein, avant = r.gaz; r.gaz = gaz;
    const e = Math.atan2(-fx * q.fz + fz * q.fx, fx * q.fx + fz * q.fz), pente = (p.at(q.s + 3, q.l, _b).y - p.at(q.s - 3, q.l, _b).y) / 6 * Math.cos(e);
    if (sol) {
      // en ligne droite, touches lâchées, un léger rappel remet le nez dans l'axe de la route : jamais dans un virage
      if (r.ripe > 0) { r.ripe -= dt; if (x * r.mc < 0) { r.ripe = 0; if (m.vol * r.mc > 0) m.vol = m.vv = 0; } else { const sn = Math.sin(e); m.w = lerp(m.w, clamp(-sn * 9, -4, 4), .4); } }   // on braque pour s'écarter du mur : la main est rendue tout de suite
      const w0 = m.V * .12, w1 = m.V * .32, kr = (p.courbe(q.s + w0) + p.courbe(q.s + w1)) / 2, cote = Math.sign(m.vol) || x; let tourne = 0, fort = 0; for (let t = .1; t < .85; t += .2) { tourne += p.courbe(q.s + m.V * t) * m.V * .2 * cote; fort = Math.max(fort, tourne); } const ev = e - cote * fort;   // ev : le nez, au-delà de ce que la route va demander dans les huit dixièmes qui viennent
      const aide = r.ripe > 0 ? clamp(-Math.sin(e) * 9, -4, 4) : !x && !m.drift && m.V > 14 ? -clamp(e, -.12, .12) * REG.rappel * clamp((m.libre - .15) * 2.5, 0, 1) * clamp(1 - Math.abs(kr) * 400, 0, 1) * clamp((.5 - Math.abs(e)) * 5, 0, 1) : 0;
      m.avance(dt, { x, gaz, frein, main, turbo, aide, sillage: r.sil, k: kr, e: ev, mou: r.sonne > 0 && r.desaxe > 0 }, 1 - marche * .2 - .08 * Math.max(r.z[2], r.z[3]), this.forme(r)); m.V -= 9.81 * pente * dt + marche * clamp(m.V, -1, 1) * 2.5 * dt; const t = m.tourne, c = Math.cos(t), s = Math.sin(t), gx = fx * c - fz * s, gz = fz * c + fx * s, [ax, az] = this.redresse(v, dt, av, -pente * fx, -pente * fz);
      rb.setLinvel({ x: gx * m.V - gz * m.S, y: pente * m.V + clamp(-haut * 14, -5, 5) + 9.81 * dt, z: gz * m.V + gx * m.S }, true); r.wp = t / dt; rb.setAngvel({ x: ax, y: -r.wp, z: az }, true);
    } else { m.n = lerp(m.n, gaz ? 7600 : 2500, 1 - Math.exp(-dt * 5)); r.wp = undefined; }
    if (marche !== this.trot && (marche > .5) !== (this.trot > .5) && Math.abs(m.V) > 8) { G.shake = Math.max(G.shake, .2); snd.play('choc' + (Math.random() * 4 | 0), .3, .7, 0, .1); m.V *= .985; } this.trot = marche;
    // ce que l'on voit et entend de la mécanique : passages de rapport, retours de flamme, crissement
    if (m.evt) { const k = m.evt === 'monte'; snd.rapport(k, m.n / 7900); if (k && m.g > 1) { this.flamme = .11; this.coup = -.3; } m.evt = null; } if (avant && !gaz && m.n > 5000 && m.V > 12) { snd.leve(m.n / 7900); this.flamme = .16; } else if (!gaz && m.n > 4300 && Math.random() < dt * 2.6) { snd.petarade(.35); this.flamme = .08; }
    if (main && !this.tire && sol) snd.play('main', .55, 1, 0, .04); this.tire = main; this.flamme = Math.max(0, this.flamme - dt); this.cri = sol ? m.glisse : 0; const V = m.V, S = m.S, sp = Math.max(V, 1), der = Math.atan2(-S, sp), k = 1 - Math.exp(-dt * 9); this.inp = m.vol; this.derive = sol && V > 14 && Math.abs(der) > .15; this.dS = Math.sign(der); v.steer = m.d; v.glisse = m.glisse > .5; v.drive = v.brake = 0; v.mat.userData.u.uTail.value = frein ? 3.4 : 1;
    v.penche ??= [0, 0]; v.penche[0] = lerp(v.penche[0], clamp(-m.ay * .0036, -.075, .075), k); v.penche[1] = lerp(v.penche[1], clamp(m.ax * .0026, -.05, .035), k); this.acc = m.ax;
    r.envers = Math.cos(e) < -.3 && V > -2 ? (r.envers || 0) + dt : 0; if (r.envers > 1.2 && r.envers < 1.2 + dt * 1.5) this.h.toast('Vous roulez à l\'envers', '', 1600); if (r.envers > 5) { this.met(r, r.d, this.voieLibre(r.d), 22); r.fan = 2; return; }
    this.risques(r, dt, V, der); this.topV = Math.max(this.topV, sp);
  }
  // ------------------------------------------------------------------ prises de risque : elles remplissent le turbo et s'enchaînent
  /** un risque réussi : des points, un multiplicateur qui monte, et trois secondes pour continuer la série */
  risque(nom, pts, turbo = 0, suite = false) { const c = this.combo; this.gagne(turbo); if (!suite) c.n++; c.pts += pts; c.t = suite ? Math.max(c.t, 1.4) : 3; c.nom = nom; const m = Math.min(10, 1 + (c.n >> 1)); if (m > c.mult) this.h.snd.bip(620 + m * 70, .12, .07); c.mult = m; }
  encaisseCombo() { const c = this.combo; if (c.pts) { const n = Math.round(c.pts * c.mult); this.points += n; this.meilleur = Math.max(this.meilleur || 0, n); if (n >= 400) { this.banque = { n, t: 1.5 }; if (n >= 1200) this.h.snd.carillon(1.1); else this.h.snd.bip(990, .2, .08); } } this.combo = { n: 0, pts: 0, t: 0, mult: 1, nom: '' }; }
  risques(r, dt, V, der) {
    const v = r.v, p = this.p, c = this.combo, sp = Math.max(V, 1); if (c.t > 0 && (c.t -= dt) <= 0) this.encaisseCombo();
    if (r.l < -.6 && sp > 24 && r.l > -11) { if (!this.contre) c.n++; this.contre += dt; this.risque('Contresens', sp * dt * .7, dt * .075, true); } else this.contre = 0;
    if (this.derive) { if (this.derap > .25 && !this.derO) { this.derO = true; c.n++; } this.derap += dt; if (this.derap > .25) this.risque('Dérapage', Math.abs(der) * sp * dt * 5, dt * .17, true); } else if (this.derap) { this.derap = Math.max(0, this.derap - dt * 4); if (!this.derap) this.derO = false; }
    this.aspi = Math.max(0, this.aspi - dt * 2);
    for (const o of this.h.F().list) {
      if (o === v || o.wrecked) continue; const ds = p.ecart(r.s, o.tr.s), dl = Math.abs(o.tr.l - r.l); if (ds > 3 && ds < 24 && dl < 1.3 && sp > 30 && o.va > 18) { this.aspi = Math.min(1, this.aspi + dt * 4); this.risque('Aspiration', sp * dt * .6, dt * .05, true); }
      if (Math.abs(ds) < 4 && dl < 6 && !o.passe && sp - o.va > 14) { o.passe = true; this.h.snd.passe(clamp((sp - o.va) / 55, .25, 1) * clamp(1.25 - dl / 7, .3, 1) * (o.m > 3000 ? 1.3 : 1), Math.sign(o.tr.l - r.l) * .7); }
      if (!o.cr && !o.frole && !(o.vu > this.t - 2) && sp > 22 && Math.abs(ds) < o.hl + 1.5 && dl < o.hw + 2.1) { o.frole = true; const face = o.va < 0; this.risque(face ? 'Frôlé de face' : 'Frôlement', face ? 220 : 110, face ? .2 : .12); this.h.snd.bip(face ? 1100 : 900, .1, .07); }
    }
    // virage négocié vite et proprement, sans toucher
    const k = Math.abs(p.courbe(r.s)), w = this.virage; if (k > 1 / 170) { const u = sp / Math.sqrt(26 / k); if (!w) this.virage = { n: 1, u, ok: true, k }; else { w.n++; w.u += u; w.k = Math.max(w.k, k); } } else if (w && k < 1 / 400) { if (w.ok && w.n * dt > .5 && w.u / w.n > .93) this.risque('Virage parfait', 180 + w.k * 9000, .14); this.virage = null; }
  }
  /** la voiture d'un pilote encaisse n points de dégâts sur 100 ; à zéro, c'est l'accident. Même barème pour le joueur et les rivaux.
   *  Juste après avoir été poussé par un autre pilote, on tape le décor ou le trafic déséquilibré, donc bien plus fort */
  blesse(n, cause, r = this.moi, z = -1) {
    const v = r.v, a = r.etat; if (v.wrecked || r.joueur && this.auto || n <= 0) return false; if (r.fan > 0) n *= .25; else n *= cause === 'percute' ? 1 : r.desaxe > 0 ? .8 : .55; if (z >= 0) { const b = r.z[z]; n *= 1 + .5 * b; r.z[z] = Math.min(1, b + n / 42); this.tole(r, z, n, b); } r.etat = Math.max(0, a - n);   // une tôle déjà enfoncée protège moins : revenir sur le même côté paie
    if (r.joueur) { if (n > 2) { if (this.virage) this.virage.ok = false; this.douleur = 1; } if (a > 30 && r.etat <= 30 && r.etat > 0) { this.h.toast('Voiture très abîmée', 'boum', 1700); this.h.snd.bip(300, .3, .12, 'sawtooth', 0, 180); } }
    if (r.etat > 0) return false; this.epave(v, cause); this.h.wreck(v); return true;
  }
  /** aligne le toit de la voiture sur la normale de la route (nx, 1, nz) et amortit : renvoie les vitesses de tangage et de roulis */
  redresse(v, dt, a, nx, nz) { const q = v.quat, ux = 2 * (q.x * q.y - q.w * q.z), uy = Math.max(v.up ?? 1, .2), uz = 2 * (q.y * q.z + q.w * q.x), k = 1 - Math.exp(-dt * 16); return [lerp(a.x, clamp((uy * nz - uz) * 11, -4, 4), k), lerp(a.z, clamp((ux - uy * nx) * 11, -4, 4), k)]; }
  /** remet le nez dans l'axe de la trajectoire : l'antidérapage de tous les pilotes, presque coupé quand on vient d'être percuté */
  tient(v, dt, f) { const vl = Math.hypot(v.vel.x, v.vel.z), a = v.rb.angvel(); if (v.up < .97 && v.up > -.3) { const q = v.quat, ux = 2 * (q.x * q.y - q.w * q.z), uz = 2 * (q.y * q.z + q.w * q.x); a.x = a.x * (1 - dt * 3) - uz * dt * 26 * f; a.z = a.z * (1 - dt * 3) + ux * dt * 26 * f; if (v.air) v.rb.setAngvel(a, true); } if (vl < 6 || v.air && v.pos.y - v.tr.y > .6) return; const q = v.tr; if (f >= .5 && v.fx * q.fx + v.fz * q.fz < .55) { v.rb.setAngvel({ x: a.x, y: lerp(a.y, -(Math.sign(v.fx * q.fz - v.fz * q.fx) || 1) * 3, 1 - Math.exp(-dt * 10)), z: a.z }, true); return; }   // parti en travers : on le remet dans le sens de la route
    const der = (v.vel.x * v.fz - v.vel.z * v.fx) / vl; v.rb.setAngvel({ x: a.x, y: lerp(a.y, clamp(-v.speed * v.steer / 2.7 + der * 5, -4, 4), 1 - Math.exp(-dt * 9 * f)), z: a.z }, true); }
  /** murs, pour une voiture conduite par l'ordinateur : un contact rasant frotte et redresse, un choc franc casse, au même prix que pour le joueur */
  glisse(r, dt) {
    if (r.joueur && !this.auto) return this.frotte(r, dt); const v = r.v, q = v.tr, rx = -q.fz, rz = q.fx, sin = v.fx * rx + v.fz * rz, e = v.hw + Math.abs(sin) * v.hl * .9; if (v.air && v.pos.y - q.y > 1.2) return;
    for (const c of [1, -1]) {
      const m = this.p.mur(r.s, c) - .16 - e, over = q.l * c - m; if (over < -.35) continue; const vn = (v.vel.x * rx + v.vel.z * rz) * c, neuf = this.t - (r.mur ?? -9) > .35 && vn > 1.5, la = over > -.12 || vn * dt * 2 > -over;
      if (vn > FATAL.mur && r.fan <= 0) { if (la) { this.epave(v, 'mur'); this.choque(v, c, vn, true); this.h.wreck(v); return; } continue; }
      if (vn > -.4 && over > -.2) {
        r.mur = this.t; if (this.blesse(neuf ? dur_(vn) : dt * 1.5 * clamp(v.speed / 20, 0, 1), 'mur', r, c > 0 ? 3 : 2)) return;
        const j = (vn + .5 + Math.max(0, over) * 4) * v.m; v.rb.applyImpulse({ x: -rx * c * j, y: 0, z: -rz * c * j }, true); const a = v.rb.angvel(); v.rb.setAngvel({ x: a.x * .8, y: lerp(a.y, clamp(sin, -.5, .5) * 5 + (sin * c > 0 ? c * .4 : 0) - this.p.courbe(r.s) * v.speed, .35), z: a.z * .8 }, true); const l = v.rb.linvel(), f = neuf ? 1 - clamp((vn - 1) * .026, 0, .45) : 1 - dt * .15; v.rb.setLinvel({ x: l.x * f, y: l.y, z: l.z * f }, true); this.choque(v, c, vn);
      }
    }
  }
  /** le joueur contre un mur : on frotte, on s'abîme, on perd sa vitesse ; de plein fouet, c'est l'accident */
  frotte(r, dt) {
    const v = r.v, q = v.tr, G = this.h.G, rx = -q.fz, rz = q.fx, l = v.rb.linvel(), sin = v.fx * rx + v.fz * rz, e = v.hw + Math.abs(sin) * v.hl * .9;
    for (const c of [1, -1]) {
      const over = q.l * c - (this.p.mur(r.s, c) - .16 - e), vn = (l.x * rx + l.z * rz) * c; if (over + vn * dt < 0 || vn < -.3 && over < .1) continue; if (over > 2.5) { this.met(r, r.d, this.voieLibre(r.d), 30); r.fan = 1.5; return; }
      let f = l.x * q.fx + l.z * q.fz, n = -(.5 + Math.max(0, over) * 7); const neuf = this.t - (r.mur ?? -9) > .35 && vn > 1.5, dur = neuf ? 0 : Math.min(Math.max(vn, 0) / dt, 60); r.mur = this.t;
      if (neuf) { this.choque(v, c, vn, vn > 9); if (vn > FATAL.mur && r.fan <= 0) { this.epave(v, 'mur'); this.h.wreck(v); return; } f *= 1 - clamp((vn - 1) * .026, 0, .45); n = -(.6 + vn * .3); G.shake = Math.max(G.shake, clamp(vn * .055, .1, .8)); if (vn > 18) G.hitStop = Math.max(G.hitStop, .05); if (this.blesse(dur_(vn), 'mur', r, c > 0 ? 3 : 2)) return; }
      else { f -= Math.sign(f) * Math.min(Math.abs(f), (5 + dur * .42) * dt); this.choque(v, c, 1.2); if (this.blesse(dt * (1.5 + dur * .16) * clamp(Math.abs(f) / 20, 0, 1), 'mur', r, c > 0 ? 3 : 2)) return; }
if (r.joueur && !this.auto) this.ripe(v, c, f, -n); else { v.rb.setLinvel({ x: q.fx * f + rx * n * c, y: l.y, z: q.fz * f + rz * n * c }, true); const a = v.rb.angvel(); v.rb.setAngvel({ x: a.x, y: lerp(a.y, clamp((sin + c * .03) * 7, -2.4, 2.4) - this.p.courbe(r.s) * f, .3), z: a.z }, true); } return;
    }
  }
  choque(v, c, vn, fort) { const { X, snd, F, cam } = this.h, d = v.pos.distanceTo(cam.position); _w.set(c * v.hw, .55, rand(v.box[0], v.box[1]) * .8); _p.copy(_w).applyQuaternion(v.quat).add(v.pos); if (v.speed > 8 && d < 90) { X.sparks(_p, fort ? 30 : 3, fort ? 14 : 5 + v.speed * .14); if (v.cr.joueur) this.racle = 1; } if (vn > 1.6 && (v.racT || 0) < this.t) { v.racT = this.t + .14; F().dent(v, _w, _v.set(-c, 0, 0), clamp(vn * .012, .015, .12) * this.usure(v, vn * .004), .9); snd.hit(vn * (fort ? 1 : .55), d); if (v.cr.joueur) this.h.G.shake = Math.max(this.h.G.shake, Math.min(vn * .02, .22)); } }
  /** dégâts réduits tant qu'on roule : la tôle marque, puis plus rien ne plie au-delà d'un plafond, pour que la voiture reste entière jusqu'au bout */
  usure(v, plus = 0) { if (!v.cr || v.wrecked) return 1; const m = .06 + .8 * (1 - v.cr.etat / 100), k = .5 * Math.max(0, 1 - (v.use || 0) / m); v.use = (v.use || 0) + plus * k; return k; }
  // ------------------------------------------------------------------ chocs
  /** choc d'une carrosserie : o = autre véhicule ou objet, tot = variation de vitesse cumulée */
  heurt(v, o, dir, tot, pt) {
    if (v.wrecked) return; const r = v.cr, meuble = !!o && !o.S;
    if (!r) { if (o && o.S && tot > 1.8) this.h.wreck(v); else if (tot > .8) this.flux.bump(v); return; }
    if (o && o.cr) return this.carrosserie(r, v, o, dir, tot);
    if (r.joueur && this.auto) return this.encaisse(v, o && o.S ? o : null, .9);
    if (meuble) return this.mobilier(v, o); if (!o) return this.obstacle(r, dir, pt); this.percute(r, v, o, dir); if (!v.wrecked) this.chasse(v, o);
  }
  /** pilote contre pilote, à armes égales. Deux masses égales qui se heurtent : chacune prend une part de l'élan de l'autre, donc la voiture visée est chassée et celle qui frappe s'arrête presque sur le côté.
   *  Les dégâts dépendent de la violence du choc, et surtout de qui l'a lancé : celui qui arrive avec l'élan en rend le triple de ce qu'il prend. La règle est la même pour les six */
  carrosserie(r, v, o, dir, tot) {
    const a = o.cr, q = v.tr, rx = -q.fz, rz = q.fx, porte = r.assaut || a.assaut, neuf = !!porte || !(r.touche && r.touche.par === a && r.touche.t < .35), ec = this.p.ecart(q.s, o.tr.s), ds = Math.abs(ec), bout = ds > 3.6, cote = Math.sign(q.l - o.tr.l) || 1; const colle = r.touche && r.touche.par === a ? Math.min(r.touche.t, .1) : 0; r.touche = { par: a, t: 0 }; r.vehic = this.t;
    const l = v.rb.linvel(), w = v.rb.angvel(); let f = l.x * q.fx + l.z * q.fz, lat = clamp(l.x * rx + l.z * rz, -9, 9);
    // qui arrive sur l'autre, et à quelle vitesse, en travers de la route
    const vr = v.prevV.x * rx + v.prevV.z * rz, vo = o.prevV.x * rx + o.prevV.z * rz, mien = Math.max(-vr * cote, r.assaut && r.assaut.c === -cote ? ELAN : 0, 0), sien = Math.max(vo * cote, a.assaut && a.assaut.c === cote ? ELAN : 0, 0), app = Math.min(mien + sien, 14), derriere = bout && ec < 0; if (bout) tot = Math.max(tot, Math.abs((v.prevV.x - o.prevV.x) * q.fx + (v.prevV.z - o.prevV.z) * q.fz) * .55);   // à l'arrière, c'est la vitesse d'arrivée qui compte
    const part = bout ? derriere ? 1 : 0 : mien + sien > .4 ? sien / (mien + sien) : .5, prix = lerp(bout ? .22 : .4, 1.3, part);           // part : 1 si l'on subit, 0 si l'on frappe
    if (neuf && !bout) { const moy = cote * (sien - mien) / 2; lat = clamp(moy + cote * app * .3, -9, 9); lat = cote * Math.max(cote * lat, .3); } if (!bout) f = Math.max(f, v.va - 2);
    v.rb.setLinvel({ x: q.fx * f + rx * lat, y: Math.min(l.y, .6), z: q.fz * f + rz * lat }, true); v.rb.setAngvel({ x: w.x * .3, y: clamp(w.y, -1.3, 1.3), z: w.z * .3 }, true); if (!neuf) { if (!bout && colle && v.speed > 12) { r.lime = (r.lime || 0) + colle * lerp(1.2, 3.2, part); if (r.lime > .5) { const n = r.lime; r.lime = 0; this.blesse(n, 'percute', r, cote > 0 ? 2 : 3); } } return; }   // flanc contre flanc : la tôle se lime, surtout chez celui qu'on pousse
    if (r.assaut) r.fini_ = this.t; const G = this.h.G; if (r.joueur || a.joueur) { G.shake = Math.max(G.shake, clamp(.08 + app * .04 + tot * .03, .1, .6)); if (tot > 14) G.hitStop = Math.max(G.hitStop, .05); }
    const dur = Math.min(app + (bout ? tot : 0), 12); r.sonne = Math.max(r.sonne, .15 + dur * .07 * prix); if (dur > 2.5 && part > .4) r.desaxe = 1.6; if (part > .4 && dur > 3 && !r.joueur && r.haine !== a && Math.random() < (a.joueur ? .6 : .35)) { r.haine = a; r.att = Math.min(r.att, rand(1.5, 4)); }   // un rival frappé n'oublie pas
    const coin = Math.abs(q.l - o.tr.l), travers = derriere && coin > .45 && coin < 2.2 && tot > 1.2; if (travers) { const y = clamp(.7 + tot * .16, 0, 2.2) * -cote; v.rb.setAngvel({ x: w.x * .3, y: -y, z: w.z * .3 }, true); r.sonne = Math.max(r.sonne, .8); r.desaxe = 2; }   // touché au coin arrière : la voiture part en travers, comme dans une interception
    if (tot > FATAL.pilote && r.fan <= 0) { this.epave(v, 'percute'); this.h.wreck(v); return; }
    const n = (bout ? clamp((tot - .7) * 1.3, .3, 15) : clamp(app * 1.02, .4, 12)) * prix * (this.t - (r.cogne?.[a.i] ?? -9) < 1.2 ? .35 : 1), av = r.etat; (r.cogne ??= {})[a.i] = this.t; this.blesse(n, 'percute', r, bout ? derriere ? 1 : 0 : cote > 0 ? 2 : 3); const pris = av - r.etat;
    if (a.joueur && part > .5 && pris > 3 && !this.auto) { r.pris = { n: Math.round(pris), t: 1.1 }; this.risque(travers ? 'Coin arrière' : bout ? 'Percussion arrière' : a.assaut ? 'Coup de volant' : 'Coup de portière', pris * 14, .03 + pris * .006); }
  }
  // ------------------------------------------------------------------ attaques, les mêmes pour les six pilotes
  /** le pilote à portée d'un coup de volant, du côté c */
  portee(r, c) { let T = null, m = 5; if (r.recup > 0 || r.v.wrecked || r.sonne > .1 || r.v.speed < 14) return T; for (const a of this.R) { if (a === r || a.v.wrecked || a.hs > 0 || a.fan > 0) continue; const d = Math.abs(this.p.ecart(r.s, a.s)), dl = (a.l - r.l) * c; if (d < 3.4 && dl > 1.2 && dl < m) { m = dl; T = a; } } return T; }
  /** coup de volant : la voiture se jette d'un pas sur le côté. S'il ne touche personne, on s'est déporté pour rien, parfois dans un mur */
  coup_(r, c) { r.assaut = { c, t: .36 }; r.recup = 1.5; r.prepa = 0; const d = r.v.pos.distanceTo(this.h.cam.position); if (d < 60) this.h.snd.passe(r.joueur ? .7 : .4, c * .6); }
  /** deux appuis rapides du même côté, à la hauteur d'un rival */
  tape(c) { const t = this.t, k = this.tap; this.tap = { c, t }; if (this.auto || !k || k.c !== c || t - k.t > .26) return; if (this.portee(this.moi, c)) { this.coup_(this.moi, c); this.tap = null; } }
  attaques(r, dt) {
    r.recup -= dt; const v = r.v, q = v.tr, A = r.assaut, rx = -q.fz, rz = q.fx;
    if (A) { if (r.touche && r.touche.t < .05 && r.fini_ > this.t - .1 || (A.t -= dt) <= 0) r.assaut = null; else { const l = v.rb.linvel(), f = l.x * q.fx + l.z * q.fz; v.rb.setLinvel({ x: q.fx * f + rx * A.c * ELAN, y: l.y, z: q.fz * f + rz * A.c * ELAN }, true); } }
    // coincé entre un mur et une autre voiture : la tôle se fait broyer
    const T = r.touche; if (T && T.t < .15 && !T.par.v.wrecked) { const c = Math.sign(q.l) || 1; if (this.p.mur(q.s, c) - Math.abs(q.l) < v.hw + .75 && (T.par.l - r.l) * c < -1 && Math.abs(this.p.ecart(r.s, T.par.s)) < 3.6 && v.speed > 15) { this.blesse(dt * 13, 'mur', r, c > 0 ? 3 : 2); this.choque(v, c, 1); } }
    if (r.pris && (r.pris.t -= dt) <= 0) r.pris = null; if (!r.joueur || this.auto) v.grip = r.sonne > 0 ? 1.1 : 4.4 * (1 - .08 * Math.max(r.z[2], r.z[3]));
  }
  /** ce que la voiture a encore dans le ventre : l'avant abîmé, le moteur souffre */
  forme(r) { return clamp(r.etat / 45, .3, 1) * (1 - .55 * r.z[0]); }
  /** la carrosserie raconte les coups : chaque zone plie, puis s'ouvre, puis perd ses pièces */
  tole(r, z, n, a) {
    const v = r.v, F = this.h.F(), b = r.z[z], c = z === 3 ? 1 : -1, passe = x => a < x && b >= x; if (z < 2) { _w.set(rand(-.6, .6) * v.hw, .6, v.box[z]); _v.set(0, 0, z ? -1 : 1); } else { _w.set(c * v.hw, .62, rand(v.box[0], v.box[1]) * .55); _v.set(-c, 0, 0); } if (n > 2.5) F.dent(v, _w, _v, clamp(n * .009, .03, .17), rand(.8, 1.15));
    if (v.wrecked) return; if (z === 0) { if (passe(.45)) F.ajar(v, 'hood', rand(.2, .4)); if (passe(.8)) { F.detach(v, 'bumper_F', 3); v.mat.userData.u.uLamp.value = 0; } } else if (z === 1) { if (passe(.45)) F.ajar(v, 'trunk', rand(.25, .5)); if (passe(.7)) F.detach(v, 'spoiler', 3); if (passe(.9)) F.detach(v, 'bumper_R', 3); }
    else { const L = c > 0 ? 'R' : 'L'; if (passe(.35)) F.detach(v, 'mirror_' + L, 3); if (passe(.6)) this.h.vitres(v); if (passe(.85)) F.ajar(v, 'door_F' + L, rand(.25, .5)); }
  }
  /** du mobilier fauché : la voiture ralentit et s'abîme selon ce qu'elle renverse */
  mobilier(v, o) { if (o.tape > this.t - 1) return; o.tape = this.t; const m = Math.min((MEUBLES[o.t]?.[0] || 20) * (SCELLE.has(o.t) ? 3 : 1), 1000), s = v.vel.length(), l = v.rb.linvel(), f = 1 - m / (m + 1320) * .6; if (o.rb && s > 9) { const q = v.tr, c = Math.sign((o.x - v.pos.x) * -v.fz + (o.z - v.pos.z) * v.fx) || Math.sign(q.l) || 1, gr = o.t.startsWith('gare'), w = gr ? .12 : 1, k = (Math.min(s * .16, 9) + 2) * (gr ? .7 : 1); o.rb.setLinvel({ x: l.x * .85 - v.fz * c * k, y: gr ? .6 + s * .025 : 3 + s * .07, z: l.z * .85 + v.fx * c * k }, true); o.rb.setAngvel({ x: rand(-4, 4) * w, y: rand(-5, 5) * (gr ? .5 : 1), z: rand(-4, 4) * w }, true); } v.rb.setLinvel({ x: l.x * f, y: l.y, z: l.z * f }, true); if (v.cr.joueur) this.h.G.shake = Math.max(this.h.G.shake, clamp(m * s * .00005, .04, .8)); this.blesse(clamp(m * s * .00036, 0, 26), 'decor', v.cr, 0); }
  /** arbre ou obstacle fixe planté sur le trottoir (les murs sont traités par frotte) */
  obstacle(r, dir, pt) { const v = r.v, q = v.tr, h = pt.y - q.y, L = Math.abs((pt.x - v.pos.x) * -q.fz + (pt.z - v.pos.z) * q.fx + q.l); if (Math.abs(dir.y) > .6 || h < .35 || L < 12.4 || L > this.p.mur(q.s, q.l) - .8 || r.arbre > this.t - .5) return; r.arbre = this.t; const vn = Math.abs(v.prevV.x * dir.x + v.prevV.z * dir.z); if (vn > FATAL.mur && r.fan <= 0) { this.epave(v, 'arbre'); this.h.wreck(v); } else this.blesse(dur_(vn) * 1.2, 'arbre', r, 0); }
  /** un pilote contre le trafic : la vitesse perdue dépend des masses et de l'angle ; de face ou contre un poids lourd, c'est l'accident */
  percute(r, v, o, dir) {
    const q = v.tr, G = this.h.G, face = o.va < -3, gros = o.m > 3000, vis = clamp((v.hw + o.hw - Math.abs(o.tr.l - q.l)) / (2 * v.hw), 0, 1), f = Math.abs(v.va - o.va), bout = Math.abs(this.p.ecart(q.s, o.tr.s)) > (v.hl + o.hl) * .6 && Math.abs(dir.y) < .6, neuf = !(o.vu > this.t - .8), rx = -q.fz, rz = q.fx, l = v.rb.linvel(), cote = Math.sign(q.l - o.tr.l) || 1, m = r.mot; if (!(o.vu > this.t - .25)) o.colle = this.t; o.vu = r.vehic = this.t;
    let F = l.x * q.fx + l.z * q.fz, lat = l.x * rx + l.z * rz; const dv = bout ? f * o.m / (o.m + v.m) * (.35 + .65 * vis) : 0, sens = Math.sign(v.va - o.va) || 1;
    if (neuf) {
      if (r.joueur && this.combo.pts && f > 14) this.combo.t = Math.min(this.combo.t, .6); if (r.fan <= 0 && bout && vis > .3 && dv > (gros ? FATAL.lourd : face ? FATAL.face : FATAL.dos)) { this.epave(v, 'trafic'); this.h.wreck(v); return; }
      const perte = bout ? dv * .55 : clamp(f * .04, .3, 3); F = v.va - sens * perte; o.garde = F; lat += cote * (bout ? clamp(dv * .28 * (1.3 - vis), .5, 6) : clamp(f * .06, .5, 3)); if (r.joueur) m.w += cote * (bout ? (1 - vis) * clamp(dv * .03, 0, .5) : 0); else r.sonne = Math.max(r.sonne, .25); if (r.joueur) G.shake = Math.max(G.shake, clamp(dv * .045, .12, .9)); if (r.joueur && dv > 8) { G.hitStop = Math.max(G.hitStop, .07); G.blanc = Math.max(G.blanc, .16); }
      if (this.blesse(bout ? 1.5 + dv * .55 : 1.5 + f * .05, 'trafic', r, bout ? sens > 0 ? 0 : 1 : cote > 0 ? 2 : 3)) return;
    } else F = sens > 0 ? Math.max(F, Math.min(o.garde ?? F, v.va)) : F; if (gros) lat = cote * Math.max(cote * lat, bout ? 7 : 2.5);
    v.rb.setLinvel({ x: q.fx * F + rx * lat, y: Math.min(l.y, .8), z: q.fz * F + rz * lat }, true); const a = v.rb.angvel(); v.rb.setAngvel({ x: a.x * .3, y: clamp(a.y, -2.2, 2.2), z: a.z * .3 }, true);
    if (neuf && !gros) { const a = o.rb.linvel(), av = face ? o.va * .2 : bout ? Math.max(o.va, F + 4) : o.va, k = -cote * clamp(f * .2, 3, 10); o.rb.setLinvel({ x: q.fx * av + rx * k, y: Math.max(a.y, clamp(f * .06, .4, 3)), z: q.fz * av + rz * k }, true); }
  }
  /** à 300 km/h on avance d'un mètre et demi par image : la voiture percutée peut se retrouver encastrée dans le capot. On la remet devant dès le premier contact, et si elle s'accroche encore elle est chassée sur le côté */
  chasse(v, o) {
    if (o.m > 3000 || o.cr || v.va < 6) return; const q = v.tr, p = this.p, e = p.ecart(q.s, o.tr.s), manque = v.hl + o.hl - .25 - e, l = v.rb.linvel(), F = l.x * q.fx + l.z * q.fz; if (e < 0 || Math.abs(o.tr.l - q.l) > v.hw + o.hw - .25) return;
    const c = q.l > p.mur(q.s, 1) - 5 ? -1 : q.l < 5 - p.mur(q.s, -1) ? 1 : Math.sign(o.tr.l - q.l) || 1, jette = (av, k, y) => { o.rb.setLinvel({ x: q.fx * av - q.fz * c * k, y, z: q.fz * av + q.fx * c * k }, true); o.rb.setAngvel({ x: 0, y: -c * 2.5, z: 0 }, true); };
    if (manque > .35 && manque < 4) { const t = o.rb.translation(); o.rb.setTranslation({ x: t.x + q.fx * manque, y: t.y + .06, z: t.z + q.fz * manque }, true); jette(F + 5, 7, 1.6); o.colle = this.t; } else if (this.t - o.colle > .25) { o.colle = this.t; jette(F + 3, 11, 2.2); }
  }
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
    const r = v.cr, G = this.h.G; if (!r || r.hs > 0) return; const par = r.touche && r.touche.t < 3 ? r.touche.par : null; r.hs = r.joueur ? 99 : 3.2;
    if (v.vel.length() > 14) { const q = v.tr; v.rb.applyImpulse({ x: 0, y: rand(1.6, 3.6) * v.m, z: 0 }, true); const s = v.speed * .09; v.rb.setAngvel({ x: rand(-1, 1) + q.fz * s, y: rand(-3, 3), z: rand(-1, 1) - q.fx * s }, true); }
    if (r.joueur) { v.arcade = false; v.penche = null; v.rb.enableCcd(true); if (this.vitrine) { r.hs = 3; return; } this.sorties++; this.tomb = 0; this.suite = 0; this.choc = .001; this.vengeance = par && !par.joueur ? par : null; this.bar = Math.max(0, this.bar - .25); this.cap = Math.max(1, this.cap - 1); this.bar = Math.min(this.bar, this.cap); G.state = 'choc'; G.t = 0; G.elan = 1; G.turbo = 0; G.hitStop = .28; G.blanc = .5; G.yaw = Math.atan2(-v.tr.fx, -v.tr.fz) + .5; G.pitch = .24; document.body.dataset.s = 'choc'; this.h.toast(par && !par.joueur ? `${par.nom} vous a sorti` : v.cause === 'mer' ? 'À la mer' : 'Accident', '', 1500); this.derive = false; this.cri = 0; if (this.combo.pts * this.combo.mult > 300) this.h.toast('Enchaînement perdu', '', 1500); this.combo = { n: 0, pts: 0, t: 0, mult: 1, nom: '' }; return; }
    if (this.vitrine) return; const J = this.moi, apres = J.v.wrecked && this.choc > 0 && v.pos.distanceTo(J.v.pos) < 14, mien = par && par.joueur || apres; if (!mien) { if (v.pos.distanceTo(J.v.pos) < 120) this.h.toast(`${r.nom} est sorti`, '', 1000); return; } this.takedown(r, apres);
  }
  takedown(r, apres) {
    const { G, snd, toast } = this.h, rev = this.vengeance === r; this.td_n++; this.suite++; this.suiteT = 9; this.cap = Math.min(3, this.cap + (rev ? 2 : 1)); this.bar = this.cap; this.risque('Takedown', 500); const c = r.v.cause, t = apres ? 'Takedown dans l\'épave' : rev ? 'Vengeance' : c === 'mer' ? 'Takedown à la mer' : c === 'trafic' ? 'Takedown dans le trafic' : c === 'mur' ? 'Takedown contre le mur' : 'Takedown'; if (rev) this.vengeance = null;
    toast(this.suite > 1 && !rev && !apres ? `${t} ×${this.suite}` : t, 'turbo', 2100); snd.carillon(1 + Math.min(this.suite, 5) * .12); G.blanc = Math.max(G.blanc, .22); G.shake = Math.max(G.shake, .25); this.h.compte?.(this.td_n);
  }
  voieLibre(d) { let best = 5.45, m = -1; for (const l of [5.45, 1.95, 8.95, -1.95]) { let g = 60; for (const v of this.h.F().list) if (v.tr) { const e = this.p.ecart(this.p.idx(d) * this.p.pas, v.tr.s); if (Math.abs(v.tr.l - l) < 2.6 && e > -14 && e < g) g = Math.abs(e); } if (g > m + 4) { m = g; best = l; } } return best; }
  revient(r) { const J = this.moi; let d = r.d; if (!r.joueur) { const e = r.d - J.d; if (this.E.genre === 'chasse') d = J.d + rand(35, 60) * (r.i % 2 ? 1 : -1); else d = J.d + clamp(e, -300, 400); while (Math.abs(d - J.d) < 34) d -= 12; } this.met(r, d, this.voieLibre(d), r.joueur ? 46 : clamp(J.v.speed, 40, 72)); r.fan = 2; }
  classe() { const L = this.L = [...this.R].sort((a, b) => (a.fini || 1e9) - (b.fini || 1e9) || b.d - a.d); L.forEach((r, i) => r.place = i + 1); }
  // ------------------------------------------------------------------ règles, par image
  image(rdt) {
    const { G, snd, toast, numero } = this.h, E = this.E, J = this.moi, P = this.p; this.racle *= Math.exp(-rdt * 9); if (this.vitrine) return;
    if (this.suite && (this.suiteT -= rdt) < 0) this.suite = 0; if (!this.vuCoup && G.state === 'course' && this.t > 4) { const c = this.portee(J, 1) ? 1 : this.portee(J, -1) ? -1 : 0; if (c) { this.vuCoup = true; toast(`Deux fois ${c > 0 ? '→' : '←'} : coup de volant`, '', 2600); } }
    if (G.state === 'choc') { this.choc += rdt; if (this.choc > 1.2 && this.h.dirige()) G.elan -= rdt / 3.2; const v = J.v; if (this.choc > 2.5 || this.choc > 1.5 && v.vel.length() < 2.5 || this.choc > 2.1 && v.pos.y < -1.4 || this.choc > .7 && this.h.key.e) { this.choc = 0; J.hs = 0; this.revient(J); this.camD = null; G.state = 'course'; G.t = 0; document.body.dataset.s = 'course'; G.blanc = .9; G.hitStop = 0; } }
    this.classe(); if (this.fin) { this.fin += rdt; if (this.fin > 4.2 && G.state === 'arrivee') this.h.fini(this); return; } if (G.state === 'grille' || G.state === 'intro') return;
    for (const r of this.R) { const t = Math.floor(r.d / P.long); if (t > r.tours) { r.tours = t; if (E.tours && t >= E.tours && !r.fini) r.fini = this.t; if (r.joueur && E.tours && t > 0) { const T = this.t - this.tourT; this.tourT = this.t; this.tours.push(T); const b = this.record; if (!b || T < b) this.record = T; if (t < E.tours) this.h.toast(chrono(T) + (b ? T < b ? `  record, ${(b - T).toFixed(1).replace('.', ',')} s gagnées` : `  à ${(T - b).toFixed(1).replace('.', ',')} s du record` : ''), 'turbo', 2600); } if (r.joueur && E.tours && t < E.tours) { toast(t === E.tours - 1 ? 'Dernier tour' : `Tour ${t + 1}`, '', 1500); snd.bip(780, .25, .12); } } }
    if (E.temps) { const k = Math.ceil(E.temps - this.t); if (k !== this.annonce && k <= 5 && k > 0) numero(k, true), snd.bip(330, .1, .1); this.annonce = k; if (k <= 0) this.arrive(); } else if (J.fini) this.arrive();
  }
  arrive() { const { G, toast, snd } = this.h; if (this.fin) return; if (!this.E.temps) { let k = 0; for (const r of this.L) if (!r.fini) r.fini = this.t + 1e3 + k++; this.classe(); } this.encaisseCombo(); this.fin = .001; if (this.moi.v.wrecked) { this.moi.hs = 0; this.revient(this.moi); } G.state = 'arrivee'; G.t = 0; G.turbo = 0; G.blanc = 1; this.derive = false; document.body.dataset.s = 'arrivee'; this.camD = null; toast(this.E.temps ? 'Terminé' : this.moi.place === 1 ? 'Victoire' : `${ord(this.moi.place)} à l'arrivée`, '', 3200); snd.carillon(1.3); }
  medaille() { const m = this.E.med, n = this.E.temps ? this.td_n : this.moi.place; return this.E.temps ? n >= m[0] ? 3 : n >= m[1] ? 2 : n >= m[2] ? 1 : 0 : n <= m[0] ? 3 : n <= m[1] ? 2 : n <= m[2] ? 1 : 0; }
  /** ralenti demandé par la course */
  temps() { const G = this.h.G; return G.state === 'choc' ? this.choc < 1.5 || this.h.key.sp && G.elan > 0 ? .3 : .85 : G.state === 'arrivee' || G.state === 'end' ? .45 : 1; }
  // ------------------------------------------------------------------ caméra
  borne(v, m = .7) { const q = this.p.proj(v.x, v.z, this._ci ?? -1, _b); this._ci = q.i; const l = clamp(q.l, -this.p.mur(q.s, -1) + m, this.p.mur(q.s, 1) - m); if (l !== q.l) { v.x += -q.fz * (l - q.l); v.z += q.fx * (l - q.l); } v.y = Math.max(v.y, q.y + .55); const T = this.p.tunnel; if (q.s > T[0] - 3 && q.s < T[1] + 3) v.y = Math.min(v.y, 5.6); return v; }
  camera(rdt, c) {
    const G = this.h.G, p = this.p, J = this.moi, v = J.v, k = r => 1 - Math.exp(-rdt * r); let want = 60;
    if (this.vitrine) { const s = this.plan; if (!s || (s.t += rdt) > 6.5 || p.ecart(s.s, this.L[0].s) > 45) { const r = this.L[Math.random() * 3 | 0], e = 78, sd = rand(-1, 1) < 0 ? -1 : 1, S = r.s + e; this.plan = { t: 0, s: S, r, l: sd * rand(8, 10.6), h: rand(.7, 1) < .85 ? rand(.7, 1.3) : rand(3, 5) }; } const q = this.plan, o = p.at(q.s, q.l, _a); c.position.set(o.x, o.y + q.h, o.z); this.borne(c.position, .5); _v.copy(q.r.v.pos); _v.y += .7; if (q.t < rdt * 1.5) this.camT.copy(_v); else this.camT.lerp(_v, k(14)); c.lookAt(this.camT); want = clamp(3400 / Math.max(c.position.distanceTo(_v), 12) * .5, 24, 62); this.foyer = this.camT; return want; }
    if (G.state === 'intro') { const h = G.t / 4, e = h * (2 - h), o = p.at(J.d + lerp(74, 20, e), lerp(-9, -6.5, e), _a); c.position.set(o.x, o.y + lerp(7, 1.5, e), o.z); this.borne(c.position); const q = p.at(J.d + 14, 4, _a); c.lookAt(q.x, q.y + 1, q.z); this.foyer = _p.set(q.x, q.y, q.z); return 46; }
    if (['choc', 'arrivee', 'end'].includes(G.state)) { const ar = G.state !== 'choc'; if (G.drag > 0) G.drag -= rdt; else G.yaw += rdt * (ar ? .3 : .22); const far = ar ? 6.4 : 8.5, pt = G.pitch; _v.set(Math.sin(G.yaw) * Math.cos(pt), Math.sin(pt), Math.cos(G.yaw) * Math.cos(pt)).multiplyScalar(far).add(v.pos); _v.y += .4; this.borne(_v); if (this.camD !== ar) { this.camD = ar; this.camP.copy(_v); this.camT.copy(v.pos); } if (ar) this.camP.copy(_v); else this.camP.lerp(_v, k(5)); this.camP.y = Math.max(this.camP.y, .6); _w.copy(v.pos); _w.y += .7; this.camT.lerp(_w, k(16)); c.position.copy(this.camP); c.lookAt(this.camT); this.foyer = this.camT; return 54; }
    // poursuite : basse et proche, elle suit la trajectoire avec un léger retard, recule à l'accélération et s'ouvre avec la vitesse
    const sp = Math.max(v.speed, 0), vif = clamp((sp - 12) / 80, 0, 1); _v.set(v.fx, 0, v.fz).normalize(); _w.copy(v.vel).setY(0); { const f = clamp((sp - 3) / 9, 0, 1) * .6; if (f > 0 && _w.length() > 3) _v.lerp(_w.normalize(), f).normalize(); } const a = Math.atan2(_v.x, _v.z); if (this.camD === null || typeof this.camD !== 'object' || !this.camD) this.camD = { a, y: v.pos.y, r: 0, d: 0, w: 0 }; const D = this.camD; let da = a - D.a; da = Math.atan2(Math.sin(da), Math.cos(da)); D.va = lerp(D.va || 0, da * (this.derive ? 4.1 : 4.8), k(20)); D.a += D.va * Math.min(rdt, 1 / 20); D.v = lerp(D.v || 0, da * .5, k(7)); D.y = lerp(D.y, v.pos.y, k(v.air ? 6 : 18)); this.coup = (this.coup || 0) * Math.exp(-rdt * 6); D.c = lerp(D.c || 0, this.coup, k(13)); D.d = lerp(D.d, clamp(this.acc * .05, -.9, 1.1), k(4.5)); const dist = v.box[1] + 3.5 - vif * .55 + D.d + D.c;
    // le regard entre dans le virage avant la caméra : la voiture se déporte et montre son flanc
    this.camP.set(v.pos.x - Math.sin(D.a) * dist, D.y + 2.3 - vif * .4, v.pos.z - Math.cos(D.a) * dist); this.borne(this.camP, .5); c.position.copy(this.camP); { const g = D.a + D.v, X = this.camP.x + Math.sin(g) * (dist + 9), Z = this.camP.z + Math.cos(g) * (dist + 9); this.camT.set(X, D.y + .95, Z); } if (sp > 5) { const o = p.at(J.s + 14, 0, _a); this.camT.y = lerp(this.camT.y, o.y + .95, .5); } c.lookAt(this.camT);
    D.r = lerp(D.r, clamp(-this.inp * vif * .055 - (this.derive ? this.dS * .025 : 0), -.09, .09), k(5)); c.rotateZ(D.r); const t = this.t, b = vif * vif * .006 + G.turbo * .008; c.position.y += (Math.sin(t * 31) + Math.sin(t * 47 + 1)) * b * .6; c.position.x += Math.sin(t * 37 + 2) * b * .6; this.foyer = _p.copy(v.pos); return 57 + vif * 23 + G.turbo * 11;
  }
  // ------------------------------------------------------------------ affichage
  installe() {
    const J = this.h.W().J, n = J.pts.length, xs = J.pts.map(p => p[0]), ys = J.pts.map(p => -p[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys); this.vb = [x0 - 40, y0 - 40, x1 - x0 + 80, y1 - y0 + 80]; const d = 'M' + J.pts.filter((_, i) => i % 6 === 0).map(p => `${p[0].toFixed(0)} ${(-p[1]).toFixed(0)}`).join('L') + 'Z'; $('plan').setAttribute('viewBox', this.vb.join(' ')); $('plan').innerHTML = `<path class="f" d="${d}"/><path class="r" d="${d}"/>` + [...Array(6)].map((_, i) => `<circle r="${i < 5 ? 21 : 29}"/>`).join('');
    this.pts = [...$('plan').querySelectorAll('circle')].reverse(); $('noms').innerHTML = [...Array(6)].map(() => '<div class="nomr"><b></b><u><s></s></u><i></i><em></em></div>').join(''); this.noms = [...$('noms').children]; this.vieux = {};
  }
  met_(id, s) { if (this.vieux[id] !== s) { this.vieux[id] = s; $(id).textContent = s; } }
  hud() {
    const E = this.E, J = this.moi, { cam, G } = this.h; if (E.temps) { this.met_('pos', this.td_n); this.met_('possur', this.td_n > 1 ? 'takedowns' : 'takedown'); this.met_('tour', chrono(Math.max(0, E.temps - this.t))); const nx = [...E.med].reverse().find(m => this.td_n < m); this.met_('infoc', nx ? `${['Or', 'Argent', 'Bronze'][E.med.indexOf(nx)]} à ${nx}` : 'Or atteint'); } else { this.met_('pos', J.place); this.met_('possur', `${J.place === 1 ? 'er' : 'e'} sur ${this.R.length}`); this.met_('tour', `Tour ${clamp(J.tours + 1, 1, E.tours)}/${E.tours}`); this.met_('infoc', chrono(this.t) + (this.td_n ? `  ·  ${this.td_n} takedown${this.td_n > 1 ? 's' : ''}` : '')); }
    const cl = `scaleX(${clamp(this.bar / this.cap, 0, 1)})`; $('jauge').style.transform = cl; this.vieux.cap !== this.cap && ((this.vieux.cap = this.cap), $('turbo').style.setProperty('--n', this.cap)); this.tableau();
    if ((this.nh = (this.nh || 0) + 1) % 5 === 1) this.R.forEach((r, i) => { const c = this.pts[i], v = r.v; c.setAttribute('cx', v.pos.x.toFixed(0)); c.setAttribute('cy', v.pos.z.toFixed(0)); if (c.dataset.r !== r.nom) { c.dataset.r = r.nom; c.setAttribute('fill', r.joueur ? '#ff2a18' : '#' + new THREE.Color(r.coul).getHexString()); } });
    const voir = G.state === 'course', pris = []; this.R.slice(1).map((r, i) => [r, i, r.v.pos.distanceTo(cam.position)]).sort((a, b) => a[2] - b[2]).forEach(([r, i, d]) => { const e = this.noms[i], v = r.v; _v.copy(v.pos); _v.y += 1.75; _v.project(cam); const px = (_v.x * .5 + .5) * innerWidth, py = (-_v.y * .5 + .5) * innerHeight; if (!voir || v.wrecked || d > 95 || _v.z > 1 || pris.some(q => Math.abs(q[0] - px) < 84 && Math.abs(q[1] - py) < 26)) { e.style.opacity = 0; return; } pris.push([px, py]); e.style.opacity = clamp((95 - d) / 25, 0, 1); if (e.dataset.r !== r.nom) { e.dataset.r = r.nom; e.firstChild.textContent = r.nom; } { const h = Math.ceil(r.etat / 4) * 4; if (e.dataset.h !== '' + h) { e.dataset.h = h; const j = e.children[1]; j.firstChild.style.transform = `scaleX(${h / 100})`; j.classList.toggle('bas', h <= 30); } } e.classList.toggle('v', this.vengeance === r); e.classList.toggle('s', r.sonne > 0); e.classList.toggle('p', this.portee(J, 1) === r || this.portee(J, -1) === r); e.classList.toggle('a', r.prepa > 0 && r.sur === J); { const k = r.pris ? '−' + r.pris.n : ''; if (e.dataset.k !== k) { e.dataset.k = k; const j = e.lastChild; j.textContent = k; j.className = ''; if (k) { void j.offsetWidth; j.className = 'on'; } } } e.style.transform = `translate(-50%,-100%) translate(${px.toFixed(1)}px,${py.toFixed(1)}px) scale(${clamp(16 / d, .55, 1).toFixed(2)})`; });
  }
  etale() { this.vieux && (this.vieux.zo = null); }
  /** régime, rapport, état de la voiture, enchaînement */
  tableau() {
    const m = this.moi.mot, V = this.vieux, c = this.combo; if (!m) return; const n = clamp(m.n / 8200, 0, 1), rg = this.moi.v.speed < -1 ? 'R' : m.g + 1; $('regime').style.setProperty('--r', n.toFixed(3)); if (V.rg !== rg) { V.rg = rg; const e = $('rap'); e.textContent = rg; e.classList.remove('on'); void e.offsetWidth; e.classList.add('on'); } const z = n > .9; if (V.z !== z) { V.z = z; $('compteur').classList.toggle('rouge', z); }
    const e = Math.ceil(this.etat); if (V.etat !== e) { V.etat = e; $('etatj').style.transform = `scaleX(${e / 100})`; $('etat').classList.toggle('bas', e <= 30); } { const Z = this.moi.z, h = Z.map(x => Math.ceil(x * 5)).join(''); if (V.zo !== h) { V.zo = h; Z.forEach((x, i) => $('z' + i).setAttribute('fill', x < .12 ? '#fff' : x < .45 ? '#ffc53a' : x < .8 ? '#ff8a1f' : '#ff2a18')); } } this.douleur = (this.douleur || 0) * .9; const d = this.douleur > .5; if (V.d !== d) { V.d = d; $('etat').classList.toggle('mal', d); }
    const B = this.banque; if (B && (B.t -= 1 / 60) <= 0) this.banque = null; const pl = !!this.banque && c.pts < 60; if (V.pl !== pl) { V.pl = pl; $('combo').classList.toggle('plein', pl); } const o = c.pts >= 60 || pl; if (V.o !== o) { V.o = o; $('combo').classList.toggle('on', o); } if (pl) { this.met_('cpts', '+' + B.n.toLocaleString('fr-FR')); this.met_('cmult', ''); this.met_('cnom', 'Enchaînement'); } else if (o) { this.met_('cpts', Math.round(c.pts).toLocaleString('fr-FR')); this.met_('cmult', c.mult > 1 ? '×' + c.mult : ''); this.met_('cnom', c.nom); $('ctemps').style.transform = `scaleX(${clamp(c.t / 3, 0, 1)})`; }
  }
}
