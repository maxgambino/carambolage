// Moteur de conduite : deux essieux, pneus à glissement, transferts de poids, moteur à courbe de couple, boîte six rapports
import { clamp, lerp } from './lib.js';
export const M = 1320, RAPPORTS = [12.6, 8.15, 6.02, 4.86, 4.07, 3.3], ROUE = .335, ROUGE = 7900, RALENTI = 950;
const G = 9.81, IZ = 1950, A = 1.24, B = 1.38, H = .42, COUPLE = 940, TRAINEE = 1.8, PORTANCE = 1.1, PIC = .118;
/** vitesse atteinte au rupteur sur chaque rapport, en m/s */
export const VMAX = RAPPORTS.map(r => ROUGE / 9.549 * ROUE / r);
/** couple disponible, de 0 à 1, selon le régime */
const courbe = n => n < 1000 ? .5 : n < 5600 ? .62 + .38 * Math.sin((n - 1000) / 4600 * 1.5708) : 1 - ((n - 5600) / 2600) ** 2 * .14;
/** pneu : la force monte avec l'angle de dérive, culmine vers 7°, puis retombe quand il glisse */
const pneu = a => Math.sin(1.5 * Math.atan(14 * a));
export class Voiture {
  constructor(V = 0) { this.V = V; this.S = 0; this.w = 0; this.d = 0; this.vol = 0; this.gaz = 0; this.fre = 0; this.ax = 0; this.ay = 0; this.n = RALENTI; this.pat = 0; this.g = 0; while (this.g < 5 && V > VMAX[this.g] * .82) this.g++; this.passe = 0; this.sens = 0; this.tourne = 0; this.glisse = 0; this.gliA = 0; this.gliV = 0; this.evt = null; this.rup = 0; }
  /** c : { x: -1..1 volant, gaz, frein, main, turbo } ; adh : adhérence du sol ; etat : 0..1 santé de la voiture */
  avance(dt, c, adh = 1, etat = 1) { const n = Math.max(1, Math.ceil(dt * 240)), h = dt / n; this.tourne = 0; for (let i = 0; i < n; i++) this.sous(h, c, adh, etat); }
  sous(h, c, adh, etat) {
    const V = this.V, sp = Math.max(Math.abs(V), .1), av = V >= 0 ? 1 : -1;
    // volant au clavier : il se tourne progressivement, plus lentement à grande vitesse, et revient vite
    const cible = c.x, tx = Math.abs(cible) < Math.abs(this.vol) || cible * this.vol < 0 ? 9 : 6.2 - 2.6 * clamp(sp / 75, 0, 1); this.vol += clamp(cible - this.vol, -tx * h, tx * h);
    this.gaz = lerp(this.gaz, c.gaz ? 1 : 0, 1 - Math.exp(-h * 14)); this.fre = lerp(this.fre, c.frein ? 1 : 0, 1 - Math.exp(-h * 16));
    // charges : le freinage charge l'avant, l'accélération charge l'arrière, l'air plaque la voiture
    const app = PORTANCE * V * V, L = A + B, tr = M * this.ax * H / L, Nf = Math.max(400, M * G * B / L + app * .45 - tr), Nr = Math.max(400, M * G * A / L + app * .55 + tr), mu = 2.05 * adh, mf = mu * Nf * .97, mr = mu * Nr * 1.05;
    // moteur et boîte
    const R = RAPPORTS[this.g], roue = sp * R / ROUE * 9.549; let F = 0; this.rup = Math.max(0, this.rup - h);
    if (this.passe > 0) { this.passe -= h; this.n = lerp(this.n, Math.max(roue, RALENTI), 1 - Math.exp(-h * 26)); }
    else {
      const emb = this.g === 0 && V > -1 ? Math.max(roue, RALENTI + this.gaz * 4300 * clamp(1 - V / 16, 0, 1)) : Math.max(roue, RALENTI); this.n = lerp(this.n, emb + this.pat * 1500, 1 - Math.exp(-h * 30)); if (this.n > ROUGE + 150) this.rup = .05;
      const T = COUPLE * courbe(this.n) * this.gaz * (c.turbo ? 1.55 : 1) * (.72 + .28 * etat); F = (this.rup > 0 ? 0 : T) * R / ROUE - (1 - this.gaz) * (V > 1 ? 1 : 0) * (300 + this.n * .28) * R / 4.2;
      if (V > 2 || this.g > 0) { if (roue > ROUGE - 130 && this.g < 5 && this.gaz > .4) this.change(1); else if (this.g > 0 && sp < VMAX[this.g - 1] * (c.frein ? .84 : c.gaz ? .72 : .58)) this.change(-1); }
    }
    if (V < 1 && c.frein) F = -M * 5 * clamp((V + 10) / 4, 0, 1);                                  // marche arrière
    let Ff = 0, Fr = F; if (c.frein && V > 1 || !c.frein && V < -.5) { const k = this.fre * (Math.abs(this.vol) > .3 ? .74 : .93); Ff = -mf * k * av; Fr = -mr * k * .8 * av; if (V < 0) { Ff = mf * .4; Fr = 0; } }
    const main = c.main && V > 4; if (main) Fr = -mr * .2;
    // angles de dérive. Le volant commande la dérive du train avant : les roues suivent la trajectoire, comme la chasse d'une vraie direction
    const lent = clamp(sp / 7, 0, 1), sf = Math.atan2(this.S + A * this.w, sp), sr = Math.atan2(this.S - B * this.w, sp), der = Math.abs(sr); this.d = clamp(sf * av * .94 * lent + this.vol * (PIC * (1 - .3 * clamp((sp - 45) / 30, 0, 1)) * lent + .5 * (1 - lent)), -.62, .62);
    const af = sf - this.d * av, ar = sr, gl = main ? .5 : der > .16 && this.gaz > .5 ? .8 : 1, xf = Math.sqrt(Math.max(.08, 1 - (Ff / mf) ** 2)); if (Fr > 0) Fr = Math.min(Fr, mr * Math.sqrt(Math.max(.12, 1 - pneu(ar) ** 2 * .88)) * .96); const xr = main ? 1 : Math.sqrt(Math.max(.2, 1 - (Fr / mr) ** 2 * .72));
    const Yf = -mf * pneu(af) * xf, Yr = -mr * pneu(ar) * xr * gl; this.pat = this.gaz > .5 && this.g < 2 && F > mr * .8 ? clamp(1 - V / 22, 0, 1) : 0;
    const Fx = Ff + Fr - TRAINEE * V * Math.abs(V) - M * .12 * clamp(V, -1, 1) - Math.abs(Yf * Math.sin(this.d)) * av * .5, Fy = Yf * Math.cos(this.d) + Yr;
    // lent, la voiture suit simplement ses roues ; vite, ce sont les forces des pneus qui décident
    const wk = V * Math.tan(this.d) / L, k = clamp((sp - 2) / 5, 0, 1); let dw = (A * Yf * Math.cos(this.d) - B * Yr) / IZ - this.w * (1.1 + sp * .012); const bt = Math.atan2(this.S, sp); if (Math.abs(bt) > .36 && V > 6) dw += (Math.abs(bt) - .36) * Math.sign(bt) * 40 - this.w * 2.4;   // au-delà de 20° de travers, l'antipatinage évite le tête-à-queue
    this.ax = lerp(this.ax, Fx / M, 1 - Math.exp(-h * 18)); this.ay = lerp(this.ay, Fy / M, 1 - Math.exp(-h * 18));
    this.V += (Fx / M + this.S * this.w) * h; this.S += (Fy / M - V * this.w) * h; this.w += dw * h; this.tourne += this.w * h; if (k < 1) { this.w = lerp(wk, this.w, k); this.S *= lerp(Math.exp(-h * 20), 1, k); } if (Math.abs(this.V) < .25 && !c.gaz && !c.frein) this.V *= 1 - h * 8;
    this.gliA = Math.abs(ar); this.gliV = Math.abs(af); this.glisse = clamp(Math.max((this.gliA - .1) / .16, (this.gliV - .11) / .1, main ? .8 : 0, this.pat * .9, Ff < 0 && V > 12 ? .35 * this.fre : 0), 0, 1) * clamp(sp / 8, 0, 1);
  }
  /** sans pilote : seulement le régime et le rapport qui vont avec la vitesse */
  suis(V, dt) { const s = Math.abs(V); if (this.g < 5 && s > VMAX[this.g] * .97) this.g++; else if (this.g && s < VMAX[this.g - 1] * .7) this.g--; this.n = lerp(this.n, Math.max(RALENTI, s * RAPPORTS[this.g] / ROUE * 9.549), 1 - Math.exp(-dt * 20)); this.gaz = .8; this.passe = 0; }
  change(k) { this.g += k; this.passe = k > 0 ? .13 : .1; this.sens = k; this.evt = k > 0 ? 'monte' : 'descend'; }
}
