// longe chaque mur en appui, plein gaz : la voiture doit avancer de ce que dit son compteur. node muret.cjs <épreuve>
const [n, ccd = ''] = process.argv.slice(2);
require('./shot.cjs')(async p => {
  console.log(await p.evaluate(async ([n, ccd]) => {
    T.courseN(n); await T.begin(); const C = T.C, K = T.key; while (T.G.state !== 'course') T.frame(1 / 60); let pire = [], tot = 0, col = 0, casses = 0;
    for (const s0 of [60, 300, 560, 700, 860, 1130, 1420, 1600, 1880, 2100, 2350]) for (const c of [-1, 1]) for (const V of [25, 45]) {
      C.t = 10; C.E.temps && (C.t = 5); C.fin = 0; C.met(C.moi, s0, c * (C.p.mur(s0, c) - 1.6), V); const J = C.moi, v = J.v; if (ccd) v.rb.enableCcd(ccd === '1'); J.fan = 9; C.flux.cap = 0; for (const u of [...T.F.list]) if (!u.cr) T.F.remove(u); for (const r of C.R) if (r !== J) C.met(r, s0 + 900 + r.i * 25, 0, 40);   // le mur seul : ni circulation, ni rivaux, ni épaves
      let dm = 0, vm = 0, k = 0, a = null;
      for (let i = 0; i < 70; i++) { K.up = 1; K.dn = K.sp = 0; K.lf = c < 0 && i % 12 < 5 ? 1 : 0; K.rt = c > 0 && i % 12 < 5 ? 1 : 0; const P0 = v.rb.translation(), x = P0.x, z = P0.z; T.frame(1 / 60); if (v.wrecked || J.v !== v) { casses++; break; } const P = v.rb.translation(), L = v.rb.linvel(), dd = Math.hypot(P.x - x, P.z - z), vv = Math.hypot(L.x, L.z) / 60; tot++; if (vv > .25 && T.G.ts > .95 && dd < vv * .5) { k++; col++; } dm += dd; vm += vv; }
      if (k > 2) pire.push(`s${s0} ${c < 0 ? 'gauche' : 'droite'} ${V}m/s : ${k} pas bloqués, ${dm.toFixed(0)} m pour ${vm.toFixed(0)}`); }
    return `${col} pas bloqués sur ${tot}, ${casses} épaves\n` + pire.slice(0, 14).join('\n');
  }, [+n, ccd]));
});
