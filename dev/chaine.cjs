// d'où vient chaque explosion ? node chaine.cjs <graine> <scénario : rien|boum|citerne|pompe> [préfixe photos]
const [seed, sc, pre] = process.argv.slice(2);
require('./shot.cjs')(async (p, shot) => {
  await p.evaluate(([s, sc]) => {
    document.querySelectorAll('.layer').forEach(e => e.style.transition = 'none'); let a = s >>> 0; Math.random = () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    T.traf.seed = 2023 + +s; const f = T.feu, L = window.J = []; let ctx = 'inconnu'; const nom = v => v ? (v.player ? 'MOI' : v.type + v.id) : 'pompe';
    for (const [k, c] of [['souffle', (p, S, src) => 'explosion ' + nom(src)], ['propage', () => 'flammes'], ['choc', v => 'choc sur ' + v.type]]) { const o = f[k].bind(f); f[k] = (...x) => { const q = ctx; ctx = c(...x); const r = o(...x); ctx = q; return r; }; }
    for (const k of ['enflamme', 'amorce']) { const o = f[k].bind(f); f[k] = (v, d) => { const av = v.feu, b = v.burning; o(v, d); if (!av && v.feu) { v.cause = ctx; L.push([T.G.t.toFixed(1), k, nom(v), ctx, v.burning > 0 ? 'saute ' + v.burning.toFixed(1) : 'brûle']); } }; }
    T.begin(); window.t = 0; window.sc = sc;
  }, [seed, sc]);
  const pas = n => p.evaluate(n => { for (let i = 0; i < n && T.G.state !== 'end'; i++) { T.frame(1 / 60); t += 1 / 60; } return [t, T.G.state, T.G.t, T.G.wrecks, T.G.booms]; }, n);
  let r; do r = await pas(20); while (r[1] === 'run'); r = await pas(210);
  const avant = await p.evaluate(sc => { const d = T.F.list.filter(v => !v.player).map(v => +T.feu.ecart(v, T.P.pos).toFixed(1)).sort((a, b) => a - b); if (sc === 'boum') { T.G.det = 1; T.G.auto = false; dispatchEvent(new KeyboardEvent('keydown', { key: 'e', code: 'KeyE' })); dispatchEvent(new KeyboardEvent('keyup', { key: 'e', code: 'KeyE' })); } if (sc === 'citerne') { const v = T.F.list.find(v => v.S.fuel); v && T.feu.choc(v, 0, 3); } if (sc === 'pompe') T.explode(new T.V3(25.5, .6, -29.7), 1.5); return { avant: T.G.booms, 'voisins à moins de 6,5 m': d.filter(x => x < 6.5).length, 'moins de 11 m': d.filter(x => x < 11).length, total: d.length }; }, sc);
  console.log(seed, sc, JSON.stringify(avant)); if (pre) for (const [i, n] of [8, 14, 22, 36, 70, 120].entries()) { r = await pas(n); await p.evaluate(() => T.render()); await shot(pre + i); }
  while (r[1] !== 'end' && r[0] < 60) r = await pas(60); console.log(`${seed} ${sc} fin ${r[0].toFixed(0)}s épaves ${r[3]} explosions ${r[4]} score ${await p.evaluate(() => Math.round(T.G.score))}\n` + (await p.evaluate(() => J)).map(l => '   ' + l.join(' | ')).join('\n'));
}, { w: 960, h: 540 });
