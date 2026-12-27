// points de vue fixes du décor : node vues.cjs <préfixe> [numéros séparés par des virgules]
const V = [[5.4, 1.7, 120, 2, 3, 40], [9, 1.7, 9, -17, 7, -20], [-13.4, 1.65, 34, -15.6, 2.2, 22], [12, 1.7, 60, 15.6, 4.5, 46], [2, 1.1, 40, 2, .2, 26], [30, 2.2, 6, 34, 3, -30], [0, 34, 70, -4, 6, -10], [-20, 2, 8.5, -50, 5, -14]];
const [, , pre = 'v', ids] = process.argv, L = ids ? ids.split(',').map(Number) : V.map((_, i) => i);
require('./shot.cjs')(async (p, shot) => { await p.evaluate(() => { document.querySelectorAll('.layer,.hud,header').forEach(e => e.style.display = 'none'); for (let i = 0; i < 60; i++) T.frame(1 / 60); });
  for (const i of L) { await p.evaluate(([x, y, z, a, b, c]) => { const m = T.cam; m.fov = 52; m.updateProjectionMatrix(); m.position.set(x, y, z); m.lookAt(a, b, c); m.updateMatrixWorld(); T.W.shadowAt(m.position); T.render(); }, V[i]); await shot(pre + i); } }, { w: 1100, h: 620, q: 'manual&pr=1' });
