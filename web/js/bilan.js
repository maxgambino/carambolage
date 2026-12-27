// Décompte final : la caméra remonte les rues, chaque épave reçoit son étiquette et son prix, puis bonus, multiplicateur, total et médaille
import { V3, clamp, lerp } from './lib.js';
import { icone, BONUS } from './bonus.js';
import { rang } from './niveaux.js';
export const NOMS = { sedan: 'Berline', hatch: 'Compacte', coupe: 'Coupé', suv: '4x4', van: 'Fourgon', taxi: 'Taxi', truck: 'Camion', bus: 'Bus', tanker: 'Citerne' };
const _p = new V3(), _q = new V3(), $ = id => document.getElementById(id), MED = ['', 'bronze', 'argent', "or"];
export class Bilan {
  /** o : fleet, cam, eur, bip, fini */
  constructor(o) { Object.assign(this, o); this.tags = [...Array(9)].map(() => { const e = document.createElement('div'); e.className = 'tag'; e.innerHTML = '<b></b><span></span>'; $('tags').append(e); return { e, v: null, t: 9 }; }); this.pos = new V3(); this.look = new V3(); }
  start(G, N, P) {
    this.G = G; this.N = N; this.P = P; this.t = 0; this.somme = 0; this.vu = new Set(); this.ph = 0; this.pht = 0; this.fov = 52; this.dern = -1; this.aff = 0; this.tags.forEach(q => { q.v = null; q.e.style.opacity = 0; }); $('prises').innerHTML = ''; $('annonceB').innerHTML = '';
    // les deux rues où il y a le plus à compter, de la plus lointaine épave vers le carrefour
    const L = this.fleet().filter(v => v.gain > 0), bras = [[0, 1], [0, -1], [1, 0], [-1, 0]].map(([x, z]) => { const l = L.filter(v => (x ? v.pos.x * x : v.pos.z * z) > 12 && Math.abs(x ? v.pos.z : v.pos.x) < 13); return { x, z, n: l.reduce((s, v) => s + v.gain, 0), loin: Math.max(26, ...l.map(v => x ? v.pos.x * x : v.pos.z * z)) }; }).sort((a, b) => b.n - a.n).slice(0, 2);
    this.trav = bras.map(b => { const d = Math.min(b.loin + 13, 95), side = b.x ? -b.x : b.z; return { a: new V3(b.x * d + (b.z ? side * 1.2 : 0), 4.4, b.z * d + (b.x ? side * 1.2 : 0)), b: new V3(b.x * 17, 3.6, b.z * 17), dur: clamp(d / 15, 2.6, 5) }; });
    const c = new V3(); let n = 0; for (const v of L) { const d = Math.hypot(v.pos.x, v.pos.z); if (d < 30) { c.addScaledVector(v.pos, v.gain); n += v.gain; } } if (n) c.divideScalar(n); c.y = .8; this.centre = c;
  }
  /** avance d'une image ; renvoie la caméra voulue {pos, look, fov, coupe} */
  update(dt) {
    this.t += dt; this.pht += dt; let coupe = false; const T = this.trav[this.ph];
    if (T) {
      const k = clamp(this.pht / T.dur, 0, 1), e = k * k * (3 - 2 * k) * .5 + k * .5; this.pos.lerpVectors(T.a, T.b, e); this.look.set(lerp(T.a.x, 0, .55 + e * .45), 1.2, lerp(T.a.z, 0, .55 + e * .45)).lerp(_p.set(0, 1.1, 0), e); this.etiquette(this.ph === this.trav.length - 1 ? 60 : 42);
      if (this.pht > T.dur + .35) { this.ph++; this.pht = 0; coupe = true; if (this.ph === this.trav.length) this.total(); }
    } else { const a = .7 + this.pht * .05, c = this.centre; this.pos.set(c.x + Math.sin(a + this.N.yaw) * 13, 5.4, c.z + Math.cos(a + this.N.yaw) * 13); for (const ax of ['x', 'z']) { const o = ax === 'x' ? 'z' : 'x'; if (Math.abs(this.pos[ax]) > 11.5 && Math.abs(this.pos[o]) > 11.5) this.pos[ax] = Math.sign(this.pos[ax]) * 11.5; } this.look.copy(c); this.etapes(); }
    this.rendu(dt); this.aff = lerp(this.aff || 0, this.somme, 1 - Math.exp(-dt * 11)); if (Math.abs(this.aff - this.somme) < 60) this.aff = this.somme; $('compteB').textContent = this.eur(this.aff); return coupe;
  }
  etiquette(portee) {
    if (this.pht < .12) return;
    for (const v of this.fleet()) {
      if (!(v.gain > 0) || this.vu.has(v)) continue; const d = v.pos.distanceTo(this.pos); if (d > portee || d < 5) continue; _p.copy(v.pos).setY(v.S.cab[3] + 1.6).project(this.cam); if (_p.z > 1 || Math.abs(_p.x) > .86 || Math.abs(_p.y) > .8) continue;
      if (this.tags.some(q => q.v && q.t < 1.5 && Math.abs(q.x - _p.x) < .2 && Math.abs(q.y - _p.y) < .16)) continue; const q = this.tags.find(q => q.t > 1.9); if (!q || this.t - this.dern < .12) return; q.x = _p.x; q.y = _p.y; this.dern = this.t; this.vu.add(v); q.v = v; q.t = 0; q.e.children[0].textContent = v.player ? 'Votre voiture' : NOMS[v.type]; q.e.children[1].textContent = this.eur(v.gain); q.e.dataset.c = v.gain > 45000 ? 'h' : v.gain > 12000 ? 'm' : 'b'; this.somme += v.gain; this.bip(620 + Math.min(v.gain / 160, 700), .07, .07);
    }
  }
  total() { this.somme = this.G.score; this.et = 0; this.ett = 0; this.pris = this.G.prises.slice(); this.bip(300, .4, .12, 'triangle', 0, 900); }
  annonce(a, b = '', c = '') { const e = $('annonceB'); e.innerHTML = `<b class="${c}">${a}</b>${b ? `<b>${b}</b>` : ''}`; e.classList.remove('on'); void e.offsetWidth; e.classList.add('on'); }
  etapes() {
    const G = this.G; if (this.et === 0 && this.pht > .7) {
      if (this.pris.length) { const t = this.pris.shift(), b = BONUS[t], s = document.createElement('span'); s.innerHTML = icone(t) + `<em>${b.val ? this.eur(b.val) : b.mult ? '×' + b.mult : t === 'coeur' ? '÷2' : ''}</em>`; $('prises').append(s); this.pht = .25; this.bip(700, .12, .1); return; }
      this.et = 1; this.pht = 0; if (G.cash) { this.annonce('Bonus', this.eur(G.cash)); this.somme = G.score + G.cash; this.bip(520, .2, .12, 'triangle', 0, 1040); } else this.pht = 2;
    } else if (this.et === 1 && this.pht > 1.5) { this.et = 2; this.pht = 0; if (G.mult !== 1) { this.annonce(G.mult < 1 ? 'Cœur brisé' : 'Dégâts ×' + G.mult, G.mult < 1 ? 'Total divisé par deux' : ''); this.somme = G.total; this.bip(G.mult < 1 ? 400 : 440, .4, .14, 'triangle', 0, G.mult < 1 ? 160 : 1320); } else this.pht = 2; }
    else if (this.et === 2 && this.pht > 1.5) { this.et = 3; this.pht = 0; this.somme = G.total; this.annonce('Total', this.eur(G.total)); this.bip(660, .3, .12); }
    else if (this.et === 3 && this.pht > 1.7) { this.et = 4; this.pht = 0; const m = rang(this.N, G.total); this.annonce(m ? "Médaille d" + (m === 3 ? "'or" : m === 2 ? "'argent" : 'e bronze') : 'Pas de médaille', '', MED[m]); if (m) this.carillon(.8 + m * .12); }
    else if (this.et === 4 && this.pht > 2) this.fini();
  }
  rendu(dt) {
    for (const q of this.tags) { q.t += dt; if (!q.v || q.t > 1.9) { q.e.style.opacity = 0; continue; } _q.copy(q.v.pos).setY(q.v.pos.y + q.v.S.cab[3] * .6).project(this.cam); if (_q.z > 1) { q.e.style.opacity = 0; continue; } q.x = _q.x; q.y = _q.y; const d = q.v.pos.distanceTo(this.pos), k = clamp(20 / d, .62, 1.5); q.e.style.opacity = clamp(q.t * 6, 0, 1) * clamp((1.9 - q.t) * 3, 0, 1); q.e.style.transform = `translate(${(_q.x * .5 + .5) * innerWidth}px,${(-_q.y * .5 + .5) * innerHeight}px) translateY(-100%) scale(${k})`; }
  }
  stop() { this.tags.forEach(q => { q.v = null; q.e.style.opacity = 0; }); $('annonceB').classList.remove('on'); $('annonceB').innerHTML = ''; }
}
