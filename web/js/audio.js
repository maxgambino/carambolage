// Son : vrais enregistrements libres (voir assets/son/CREDITS.md), mixés par dev/sons.py. Seuls le vent et le crissement des pneus restent synthétisés.
import { clamp, rand } from './lib.js';
const NOMS = { boom: 3, loin: 0, crash: 4, choc: 4, verre: 3, klaxon: 6, pli: 3, retombe: 3 }, BOUCLES = { sirene: 4.5, feu: 4.55, diesel: 4.35, ralenti: 4.35, renault: .8, course0: .8641, course3: .616, rue: 12, racle: 13.586 }, MARGE = .12;
export class Sound {
  constructor() { this.on = false; this.mute = false; this.n = 0; this.raw = {}; this.B = {}; this.L = {}; const l = Object.keys(BOUCLES); for (const [k, n] of Object.entries(NOMS)) if (n) for (let i = 0; i < n; i++) l.push(k + i); else l.push(k); this.names = l; }
  /** télécharge les fichiers en tâche de fond, sans retarder le jeu */
  load() { for (const n of this.names) this.raw[n] ??= fetch(`assets/son/${n}.mp3`).then(r => r.ok ? r.arrayBuffer() : null).catch(() => null); }
  start() {
    if (this.ctx) { this.ctx.resume(); return; } const C = window.AudioContext || window.webkitAudioContext; if (!C) return; const c = this.ctx = new C(), sr = c.sampleRate; this.on = true; this.load();
    const w = () => Math.random() * 2 - 1, noise = c.createBuffer(1, 2 * sr, sr); { const a = noise.getChannelData(0); for (let i = 0; i < a.length; i++) a[i] = w(); }
    const out = this.out = c.createGain(), cp = c.createDynamicsCompressor(), lp = this.lp = c.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 20000; out.gain.value = this.mute ? 0 : .85; cp.threshold.value = -12; cp.ratio.value = 6; cp.attack.value = .004; cp.release.value = .22; out.connect(lp); lp.connect(cp); cp.connect(c.destination);
    const rv = this.rv = c.createConvolver(), ir = c.createBuffer(2, sr * 2.2, sr); for (let k = 0; k < 2; k++) { const a = ir.getChannelData(k); let l = 0; for (let i = 0; i < a.length; i++) { const t = i / sr; l += (w() - l) * (.5 * Math.exp(-t * 2) + .04); a[i] = l * Math.exp(-t * 2.9) * (t < .02 ? 0 : 1); } for (const [t, g] of [[.045, .5], [.083, .35], [.13, .25]]) a[(t + k * .009) * sr | 0] += g; } rv.buffer = ir; const rg = c.createGain(); rg.gain.value = .45; rv.connect(rg); rg.connect(out);
    const loop = (type, f, q) => { const s = c.createBufferSource(); s.buffer = noise; s.loop = true; const g = c.createGain(), F = c.createBiquadFilter(); g.gain.value = 0; F.type = type; F.frequency.value = f; F.Q.value = q; s.connect(F); F.connect(g); g.connect(out); s.start(); return { s, g, F }; };
    this.wind = loop('lowpass', 500, .4); this.skid = loop('bandpass', 980, 7); this.skid2 = loop('bandpass', 1480, 9);
    for (const n of this.names) this.raw[n].then(b => b && c.decodeAudioData(b)).then(b => { if (!b) return; this.B[n] = b; if (n in BOUCLES) this.voice(n, b); }).catch(() => { });
  }
  voice(n, b) { const c = this.ctx, s = c.createBufferSource(), g = c.createGain(), F = c.createBiquadFilter(); s.buffer = b; s.loop = true; s.loopStart = MARGE; s.loopEnd = MARGE + BOUCLES[n]; g.gain.value = 0; F.type = 'lowpass'; F.frequency.value = 18000; s.connect(F); F.connect(g); g.connect(n === 'sirene' ? this.rv : this.out); s.start(0, MARGE); this.L[n] = { s, g, F }; }
  play(n, vol, rate = 1, dist = 0, rev = .5, delay = 0) { const b = this.B[n]; if (!this.on || !b || this.n > 26 || vol < .015) return; const c = this.ctx, s = c.createBufferSource(), g = c.createGain(), f = c.createBiquadFilter(); s.buffer = b; s.playbackRate.value = rate * (this.slow || 1); g.gain.value = vol / (1 + dist * .035); f.type = 'lowpass'; f.frequency.value = 19000 / (1 + dist * .045); s.connect(f); f.connect(g); g.connect(this.out); const r = c.createGain(); r.gain.value = rev; g.connect(r); r.connect(this.rv); this.n++; s.onended = () => { this.n--; g.disconnect(); r.disconnect(); }; s.start(c.currentTime + delay); }
  hit(dv, d) { const t = performance.now(); if (t - (this.lh || 0) < 35) return; this.lh = t; const v = clamp(dv / 10, .06, 1.3); this.play(v > .3 ? 'crash' + (Math.random() * 4 | 0) : 'choc' + (Math.random() * 4 | 0), v, rand(.86, 1.14) * (v > .8 ? .85 : 1), d); if (v > .75) this.play('choc' + (Math.random() * 4 | 0), v * .5, rand(.6, .8), d, .5, .04);
    if (v > .55 && t - (this.lp2 || 0) > 160) { this.lp2 = t; this.play('pli' + (Math.random() * 3 | 0), Math.min(1.1, v * .9), rand(.85, 1.15), d, .4, .03); this.play('retombe' + (Math.random() * 3 | 0), v * .4, rand(.85, 1.1), d, .5, rand(.45, .8)); } }
  shatter(v, d) { this.play('verre' + (Math.random() * 3 | 0), v, rand(.9, 1.15), d, .4); }
  explode(s, d) { const t = d / 340; this.play('boom' + (Math.random() * 3 | 0), 1.3 * s, rand(.86, 1.05) / Math.sqrt(s), d * .45, .8, t); if (d > 25 || s > 1.2) this.play('loin', .8 * s, rand(.8, 1), d * .1, .6, t + .05); }
  tick(p) {
    if (!this.on) return; const c = this.ctx, t = c.currentTime, S = (a, v, k = .06) => a.setTargetAtTime(v, t, k), V = (n, v, r = 1, k = .08) => { const l = this.L[n]; if (l) { S(l.g.gain, v, k); S(l.s.playbackRate, r * this.slow, .05); } }; this.slow = p.slow < .9 ? .62 : 1; S(this.lp.frequency, p.slow < .9 ? 1700 : 20000, .1);
    // moteur du joueur : deux régimes enregistrés en fondu, plus le souffle d'admission d'une vraie voiture qui accélère
    const x = clamp(p.rpm, 0, 1), m = p.eng * (.3 + p.thr * .26), h = clamp((x - .25) / .5, 0, 1); V('course0', m * Math.sqrt(1 - h), .72 + x * 1.15); V('course3', m * Math.sqrt(h) * .95, .5 + x * .82); V('renault', p.eng * p.thr * (.1 + x * .2), .75 + x * .6); for (const n of ['course0', 'course3']) if (this.L[n]) S(this.L[n].F.frequency, 900 + x * 5200 + p.thr * 3500);
    // voisins : la voiture et le poids lourd les plus proches
    const a = p.near || {}, q = d => d == null ? 0 : 1 / (1 + (d / 7) ** 1.6); V('ralenti', q(a.car) * .42, .9 + clamp((a.carV || 0) / 18, 0, 1) * .75, .15); V('diesel', q(a.big) * .6, .85 + clamp((a.bigV || 0) / 16, 0, 1) * .55, .15); V('rue', .34, 1, .5); V('feu', p.fire * .75, .9, .3);
    S(this.wind.g.gain, clamp(p.spd / 60, 0, 1) ** 2 * .3); S(this.wind.F.frequency, 300 + p.spd * 16); S(this.skid.g.gain, p.skid * .3, .04); S(this.skid2.g.gain, p.skid * .22, .04); S(this.skid.F.frequency, 940 + Math.sin(t * 23) * 50, .02); S(this.skid2.F.frequency, 1450 + Math.sin(t * 31) * 90, .02); V('racle', p.scr * .8, .75 + clamp((p.scrV || 0) / 22, 0, 1) * .5, .07);
  }
  /** vrais klaxons ; ralentis pour les poids lourds */
  horn(d, dur, low, pitch = 1) { if (!this.on || (this.hn || 0) > 4 || d > 90) return; const n = 'klaxon' + (low ? [0, 3][Math.random() * 2 | 0] : Math.random() * 6 | 0), b = this.B[n]; if (!b) return; const r = pitch * (low ? .62 : 1), l = b.duration / r, k = clamp(Math.round(dur / (l + .12)), 1, 4); this.hn = (this.hn || 0) + 1; setTimeout(() => this.hn--, dur * 1000); for (let i = 0; i < k; i++) this.play(n, .5, r, d * 1.6, .5, i * (l + rand(.08, .2))); }
  /** sirène lointaine des secours, qui se rapproche */
  siren(dur = 26) { const l = this.L.sirene; if (!l) return; const t = this.ctx.currentTime, g = l.g.gain; g.cancelScheduledValues(t); g.setValueAtTime(0, t); g.linearRampToValueAtTime(.3, t + dur * .8); g.linearRampToValueAtTime(0, t + dur); }
  hush() { const l = this.L.sirene; if (l) { const t = this.ctx.currentTime; l.g.gain.cancelScheduledValues(t); l.g.gain.setTargetAtTime(0, t, .2); } }
  setMute(m) { this.mute = m; if (this.out) this.out.gain.value = m ? 0 : .85; }
}
