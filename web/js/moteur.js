// Moteur de conduite façon jeu de course de rue. Devant : une direction nette, qui répond tout de suite et ne rebondit jamais.
// Le frein à main déclenche un dérapage que l'on tient au gaz et au volant. Dessous : couple moteur, six rapports, rupteur, transferts de poids
import { clamp, lerp } from './lib.js';
export const M = 1320, RAPPORTS = [12.6, 8.15, 6.02, 4.86, 4.07, 3.3], ROUE = .335, ROUGE = 7900, RALENTI = 950;
const G = 9.81, A = 1.24, B = 1.38, H = .42, COUPLE = 940, TRAINEE = 1.8, PORTANCE = 1.1, RAYON = 6.2;
/** vitesse atteinte au rupteur sur chaque rapport, en m/s */
export const VMAX = RAPPORTS.map(r => ROUGE / 9.549 * ROUE / r);
/** couple disponible, de 0 à 1, selon le régime */
const courbe = n => n < 1000 ? .5 : n < 5600 ? .62 + .38 * Math.sin((n - 1000) / 4600 * 1.5708) : 1 - ((n - 5600) / 2600) ** 2 * .14;
/** adhérence en virage (m/s²) : forte, et qui monte avec la vitesse grâce à l'appui */
export const tenue = V => 22 + 19 * clamp((V - 12) / 42, 0, 1);
/** réglages de la direction au clavier. vif : souplesse du volant quand on braque, à haute vitesse ; retour : quand on lâche. Le volant est un ressort amorti : il part et revient en douceur, sans palier ni butée ;
 *  gain : part de l'adhérence demandée volant à fond ; route : part du virage que la voiture prend d'elle-même ; travers : angle (rad) face à la route au-delà duquel le braquage s'adoucit, sur la longueur doux : seulement quand on part vraiment en travers ;
 *  rappel : très léger retour du nez, touches lâchées depuis un moment */
export const REG = { vif: 17, retour: 24, gain: .82, route: .45, travers: .4, doux: .6, rappel: .8 };
/** trois caractères au choix du joueur, au menu ou en pleine course */
export const TYPES = [['Souple', { vif: 14, retour: 24, gain: .72, route: .55, travers: .32, doux: .6, rappel: 1.2 }], ['Équilibrée', { ...REG }], ['Vive', { vif: 20, retour: 24, gain: 1, route: .22, travers: .55, doux: .6, rappel: .4 }]];
export const regle = i => Object.assign(REG, TYPES[i][1]);
export class Voiture {
  constructor(V = 0) { this.V = V; this.S = 0; this.w = 0; this.d = 0; this.vol = 0; this.vv = 0; this.libre = 0; this.gaz = 0; this.fre = 0; this.ax = 0; this.ay = 0; this.n = RALENTI; this.pat = 0; this.g = 0; while (this.g < 5 && V > VMAX[this.g] * .82) this.g++; this.passe = 0; this.sens = 0; this.tourne = 0; this.glisse = 0; this.gliA = 0; this.evt = null; this.rup = 0; this.drift = 0; }
  /** c : { x: -1..1 volant, gaz, frein, main, turbo } ; mou : voiture bousculée, elle flotte un instant ; adh : adhérence du sol ; etat : 0..1 santé de la voiture */
  avance(dt, c, adh = 1, etat = 1) { const n = Math.max(1, Math.ceil(dt * 240)), h = dt / n; this.tourne = 0; for (let i = 0; i < n; i++) this.sous(h, c, adh, etat); }
  sous(h, c, adh, etat) {
    const V = this.V, sp = Math.max(Math.abs(V), .1), av = V >= 0 ? 1 : -1;
    // volant au clavier : un ressort amorti, plus vif à basse vitesse. Un petit appui reste une petite correction, un long appui monte sans à-coup
    const cible = c.x, rap = clamp((sp - 8) / 32, 0, 1), om0 = cible * this.vol < 0 ? REG.retour * 1.4 : cible === 0 ? REG.retour : lerp(22, REG.vif, rap); this.vv += (om0 * om0 * (cible - this.vol) - 2 * om0 * this.vv) * h; this.vol = clamp(this.vol + this.vv * h, -1, 1); this.libre = cible ? 0 : this.libre + h;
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
    let Ff = 0, Fr = F; if (c.frein && V > 1 || !c.frein && V < -.5) { const k = this.fre * (Math.abs(this.vol) > .3 ? .82 : .93); Ff = -mf * k * av; Fr = -mr * k * .8 * av; if (V < 0) { Ff = mf * .4; Fr = 0; } }
    const main = c.main && V > 4; if (main) Fr = this.drift ? Math.max(Fr, 0) * .3 - M * 2 : -M * 6;
    Fr = Math.min(Fr, mr * .98); this.pat = this.gaz > .5 && this.g < 2 && F > mr * .8 ? clamp(1 - V / 22, 0, 1) : 0;
    const Fx = Ff + Fr - TRAINEE * V * Math.abs(V) - M * .12 * clamp(V, -1, 1); this.ax = lerp(this.ax, Fx / M, 1 - Math.exp(-h * 18));
    if (V < 3) {                                                                                     // au pas et en marche arrière : la voiture suit ses roues
      this.drift = 0; this.V += Fx / M * h; this.S *= Math.exp(-h * 14); this.w = lerp(this.w, this.vol * clamp(this.V, -9, 9) / RAYON, 1 - Math.exp(-h * 12)); this.ay = this.w * this.V;
    } else {
      // v : vitesse réelle, b : angle entre le nez et la trajectoire (positif : le nez est à droite), prise : ce que les pneus peuvent courber
      let v = Math.hypot(V, this.S), b = Math.atan2(-this.S, V), om; const prise = tenue(v) * adh / v, vol = this.vol;
      if (!this.drift && main && Math.abs(vol) > .3 && V > 13) this.drift = Math.sign(vol);
      if (this.drift) {
        // dérapage : le volant règle l'angle, la trajectoire suit l'angle, le gaz l'entretient
        const D = this.drift, pour = vol * D, tenu = main || pour > .15 && c.gaz, but = tenu ? D * (.17 + .3 * clamp(pour, 0, 1)) : 0, db = (but - b) * (tenu ? main ? 6 : 4.5 : pour < -.2 ? 6 : 4.2);
        om = prise * .9 * clamp(b / .36, -1, 1); this.w = lerp(this.w, om + db, 1 - Math.exp(-h * 16)); b += (this.w - om) * h; if (!tenu && Math.abs(b) < .07 || V < 11) this.drift = 0;
        v += (Fx / M * Math.cos(b) - Math.abs(Math.sin(b)) * (c.gaz ? 6 : 10)) * h;
      } else {
        // adhérence : le lacet demandé arrive sans dépasser, et la trajectoire suit le nez
        const max = prise * (c.frein ? 1.06 : 1), sv = Math.sign(vol), plus = Math.max(0, (c.e || 0) * sv), tr0 = clamp((plus - REG.travers) / REG.doux, 0, 1), dose = 1 - rap * .7 * tr0 * tr0 * (3 - 2 * tr0), kv = (c.k || 0) * v, dedans = vol * Math.sign(kv), pli = rap * kv * (dedans < 0 ? REG.route * (1 + dedans) : REG.route + .35 * dedans);
        const w = clamp(vol * (.75 + .25 * Math.abs(vol)) * Math.min(v / RAYON, max * lerp(1, REG.gain, rap)) * dose + pli, -max, max) + (c.aide || 0); this.w = lerp(this.w, w, 1 - Math.exp(-h * 17));
        om = clamp(b * (c.mou ? 2 : 9), -prise * 1.15, prise * 1.15); b += (this.w - om) * h; v += (Fx / M * Math.cos(b) - Math.abs(this.w * v) * .055 - Math.max(0, Math.abs(b) - .1) * 14 - clamp((dedans - .7) / .3, 0, 1) * clamp((Math.abs(kv) / max - .8) * 40, 0, 11)) * h;
      }
      this.V = v * Math.cos(b); this.S = -v * Math.sin(b); this.ay = lerp(this.ay, om * v, 1 - Math.exp(-h * 18));
      this.d = this.drift ? clamp(vol * .2 - b * .8, -.5, .5) : vol * clamp(.5 - v * .0065, .1, .5);
      this.gliA = Math.abs(b); this.glisse = clamp(Math.max(this.drift ? .55 + Math.abs(b) : (Math.abs(b) - .05) / .09, main ? .8 : 0, this.pat * .9, this.fre && V > 12 ? .35 * this.fre : 0), 0, 1);
    }
    if (V < 3) { this.d = this.vol * .5; this.glisse = this.pat * .9; } this.tourne += this.w * h; if (Math.abs(this.V) < .25 && !c.gaz && !c.frein) this.V *= 1 - h * 8;
  }
  /** sans pilote : seulement le régime et le rapport qui vont avec la vitesse */
  suis(V, dt) { const s = Math.abs(V); if (this.g < 5 && s > VMAX[this.g] * .97) this.g++; else if (this.g && s < VMAX[this.g - 1] * .7) this.g--; this.n = lerp(this.n, Math.max(RALENTI, s * RAPPORTS[this.g] / ROUE * 9.549), 1 - Math.exp(-dt * 20)); this.gaz = .8; this.passe = 0; }
  change(k) { this.g += k; this.passe = k > 0 ? .13 : .1; this.sens = k; this.evt = k > 0 ? 'monte' : 'descend'; }
}
