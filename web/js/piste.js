// La piste : repère curviligne partagé avec Blender (blender/piste.py). s = mètres le long de la course, l = mètres à droite de l'axe.
import { clamp, lerp } from './lib.js';
const mod = (a, n) => ((a % n) + n) % n;
export class Piste {
  /** sens = 1 : celui de Blender ; -1 : la boucle à l'envers */
  constructor(J, sens = 1) {
    const n = this.n = J.pts.length, L = this.long = J.long; this.pas = J.pas; this.sens = sens; this.J = J; const A = k => this[k] = new Float64Array(n); A('x'); A('y'); A('z'); A('fx'); A('fz'); A('k');
    for (let i = 0; i < n; i++) { const p = J.pts[sens > 0 ? i : (n - i) % n]; this.x[i] = p[0]; this.y[i] = p[2]; this.z[i] = -p[1]; }
    for (let i = 0; i < n; i++) { const a = (i + n - 1) % n, b = (i + 1) % n, dx = this.x[b] - this.x[a], dz = this.z[b] - this.z[a], d = Math.hypot(dx, dz); this.fx[i] = dx / d; this.fz[i] = dz / d; }
    const k0 = new Float64Array(n); for (let i = 0; i < n; i++) { const a = (i + n - 2) % n, b = (i + 2) % n; k0[i] = (this.fx[a] * this.fz[b] - this.fz[a] * this.fx[b]) / (4 * this.pas); }   // + = virage à droite
    for (let i = 0; i < n; i++) { let q = 0; for (let j = -3; j <= 3; j++) q += k0[(i + j + n) % n]; this.k[i] = q / 7; }
    const inv = z => z.map(([a, b, k]) => [L - b, L - a, k]).reverse(); this.zd = sens > 0 ? J.droite : inv(J.gauche); this.zg = sens > 0 ? J.gauche : inv(J.droite); this.zone = [[], []];
    for (let i = 0; i < n; i++) { const s = (i + .5) * this.pas; for (const [q, Z] of [[0, this.zg], [1, this.zd]]) this.zone[q][i] = (Z.find(z => s >= z[0] && s < z[1]) || Z[Z.length - 1])[2]; }
    // distance au mur, resserrée en douceur avant chaque rétrécissement : on est guidé vers la route au lieu de percuter le bout d'une glissière
    this.larg = [0, 1].map(q => Float64Array.from({ length: n }, (_, i) => { let m = 99; for (let j = -3; j * this.pas < 45; j++) m = Math.min(m, J.murs[this.zone[q][(i + j + n) % n]] + Math.max(0, j - 1) * this.pas * .11); return m; }));
    this.tunnel = sens > 0 ? J.tunnel : [L - J.tunnel[1], L - J.tunnel[0]];
  }
  idx(s) { return mod(s, this.long) / this.pas; }
  /** point (s, l) -> o = {x, y, z, fx, fz} */
  at(s, l = 0, o = {}) { const f = this.idx(s), i = Math.floor(f) % this.n, j = (i + 1) % this.n, t = f - Math.floor(f); let fx = lerp(this.fx[i], this.fx[j], t), fz = lerp(this.fz[i], this.fz[j], t); const d = Math.hypot(fx, fz); fx /= d; fz /= d; o.fx = fx; o.fz = fz; o.x = lerp(this.x[i], this.x[j], t) - fz * l; o.z = lerp(this.z[i], this.z[j], t) + fx * l; o.y = lerp(this.y[i], this.y[j], t); return o; }
  courbe(s) { return this.k[Math.floor(this.idx(s)) % this.n]; }
  /** projette (x, z) sur la piste ; h = indice voisin connu, pour ne chercher qu'autour. Renvoie {i, s, l, fx, fz} */
  proj(x, z, h = -1, o = {}) {
    const n = this.n; let b = 0, m = 1e18; const w = h < 0 ? n : 14; for (let q = h < 0 ? 0 : -w; q < w; q++) { const i = h < 0 ? q : (h + q + n) % n, dx = x - this.x[i], dz = z - this.z[i], d = dx * dx + dz * dz; if (d < m) { m = d; b = i; } }
    if (h >= 0 && m > 1200) return this.proj(x, z, -1, o); const dx = x - this.x[b], dz = z - this.z[b], fx = this.fx[b], fz = this.fz[b], al = clamp(dx * fx + dz * fz, -this.pas, this.pas); o.i = b; o.s = mod(b * this.pas + al, this.long); const j = (b + (al < 0 ? n - 1 : 1)) % n, t = Math.abs(al) / this.pas; o.fx = lerp(fx, this.fx[j], t); o.fz = lerp(fz, this.fz[j], t); o.l = -(x - lerp(this.x[b], this.x[j], t)) * o.fz + (z - lerp(this.z[b], this.z[j], t)) * o.fx; o.y = lerp(this.y[b], this.y[j], t); return o;
  }
  bord(s, c) { return this.zone[c > 0 ? 1 : 0][Math.floor(this.idx(s)) % this.n]; }
  /** distance de l'axe au mur, du côté c */
  mur(s, c) { return this.larg[c > 0 ? 1 : 0][Math.floor(this.idx(s)) % this.n]; }
  /** écart signé le plus court de a vers b le long de la boucle */
  ecart(a, b) { const d = mod(b - a, this.long); return d > this.long / 2 ? d - this.long : d; }
}
