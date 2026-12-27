// Le feu : rien n'explose sans source. Un choc froisse, fume et fait parfois fuir le réservoir, mais n'allume rien.
// Sources : la détonation du joueur, la citerne éventrée, les pompes. Ensuite la chaleur passe d'un véhicule à l'autre selon la distance et leur état.
import { rand } from './lib.js';

/** portée de chaque source, en mètres de tôle à tôle : re = tout saute, rf = prend feu ; R et k = souffle */
export const SOURCES = {
  moi: { re: 8, rf: 14, R: 15, k: 9 },
  citerne: { re: 9.5, rf: 17, R: 21, k: 10 },
  pompe: { re: 5, rf: 10, R: 14, k: 8 },
  lourd: { re: 1.6, rf: 5.5, R: 9, k: 6 },
  auto: { re: .9, rf: 3.6, R: 7, k: 4.5 },
};
const LOURD = 3000;

export class Feu {
  /** h : fleet(), fires(), wreck(v), flammes(v, durée), flaque(v, taille), annonce(texte), dehors(v) appelé quand une voiture finit de brûler sans exploser */
  constructor(h) { this.h = h; }
  source(v) { return v.player ? SOURCES.moi : v.S.fuel ? SOURCES.citerne : v.m > LOURD ? SOURCES.lourd : SOURCES.auto; }
  /** distance d'un point à la carrosserie */
  ecart(v, p) {
    const dx = p.x - v.cx, dz = p.z - v.cz, a = Math.abs(dx * v.fx + dz * v.fz) - v.hl, l = Math.abs(dz * v.fx - dx * v.fz) - v.hw;
    return Math.hypot(Math.max(a, 0), Math.max(l, 0), Math.max(0, Math.abs(p.y - v.pos.y) - 2));
  }
  /** choc sur la tôle : seul le réservoir (à l'arrière) peut fuir ; la citerne, elle, s'éventre et s'enflamme si le coup est rude */
  choc(v, zLocal, tot) {
    if (v.player || v.exploded) return;
    if (v.S.fuel) {
      if (tot > 1.3 && !v.fuite) { v.fuite = true; this.h.annonce('La citerne fuit'); }
      if (tot > 2.3 && !v.feu) this.enflamme(v, rand(2.2, 3.6));
    } else if (!v.fuite && zLocal > v.box[1] - 1.2 && tot > 5) v.fuite = true;
  }
  /** allume un véhicule ; delai imposé = il explosera, sinon ça dépend de son réservoir */
  enflamme(v, delai) {
    if (v.feu || v.exploded || v.player || v.dead) return; v.feu = true; this.h.wreck(v); const gros = v.m > LOURD;
    const saute = delai !== undefined || v.S.fuel || Math.random() < (v.fuite ? .9 : gros ? .1 : .3), t = delai ?? (v.S.fuel ? rand(2, 3.4) : v.fuite ? rand(2, 4) : rand(3.5, 7));
    if (v.S.fuel && !v.dit) { v.dit = true; this.h.annonce('La citerne prend feu'); }
    if (saute) v.burning = t; else v.brule = rand(9, 14);
    this.h.flammes(v, saute ? t + .3 : v.brule); if (v.fuite) this.h.flaque(v, v.S.fuel ? 7 : 2.6); this.h.fires().push({ v, r: 1.2, t: saute ? t + 1 : v.brule });
  }
  /** la carcasse saute dans un instant : maillon de la réaction en chaîne */
  amorce(v, delai) {
    if (v.exploded || v.player || v.dead) return; if (v.burning > 0) { v.burning = Math.min(v.burning, delai); return; }
    v.brule = 0; v.feu = true; v.burning = delai; this.h.wreck(v);
  }
  chauffe(v, q) {
    if (v.exploded || v.feu || v.player) return; v.chaleur = (v.chaleur || 0) + q * (v.fuite ? 1.7 : 1) / (v.m > LOURD && !v.S.fuel ? 1.8 : 1);
    if (v.chaleur >= 1) this.enflamme(v);
  }
  /** effet thermique d'une explosion sur les voisins : ceux du cœur sautent à la suite, les autres chauffent */
  souffle(p, S, src) {
    for (const v of this.h.fleet()) {
      if (v === src || v.player || v.exploded) continue; const d = this.ecart(v, p) - (src ? src.hw : 0), re = S.re * (v.fuite ? 1.35 : 1) / (v.m > LOURD && !v.S.fuel ? 1.5 : 1), faible = S === SOURCES.auto || S === SOURCES.lourd;
      // une voiture ordinaire n'emporte sa voisine que si celle-ci fuit ou a déjà chauffé ; une vraie bombe emporte tout
      if (d < re && (!faible || v.fuite || v.feu || (v.chaleur || 0) > .4)) this.amorce(v, faible ? rand(.35, 1.2) : .08 + Math.max(d, 0) * .1 + rand(.05, .4));
      else if (d < S.rf) this.chauffe(v, faible ? .7 * (1 - Math.max(d, 0) / S.rf) : 1.45 * (1 - Math.max(d - re, 0) / (S.rf - re)));
    }
  }
  /** flammes voisines : quelques secondes pour gagner la tôle d'à côté, moins si elle fuit */
  propage(dt) {
    const L = this.h.fleet(), fires = this.h.fires();
    for (const v of L) if (v.chaleur > 0 && !v.feu) v.chaleur = Math.max(0, v.chaleur - .02 * dt);
    for (const f of fires) {
      f.t -= dt; const p = f.v ? f.v.pos : f.p;
      for (const v of L) { if (v === f.v || v.feu || v.exploded || v.player) continue; const d = this.ecart(v, p) - f.r - (f.v ? f.v.hw * .5 : 0); if (d < 1.1) this.chauffe(v, .12 * dt * (1 - Math.max(d, 0) / 1.1)); }
    }
    for (const v of L) if (v.brule > 0 && !v.exploded && (v.brule -= dt) <= 0) this.h.dehors(v);
    return fires.filter(f => f.t > 0 && !f.v?.dead && !(f.v?.exploded && f.r < 1.5));
  }
}
