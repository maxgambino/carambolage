// lance la voiture à 290 km/h droit dans chaque mur : elle ne doit jamais passer de l'autre côté ni tomber. node traverse.cjs <épreuve> <0 ou 1 : une zone sur deux>
const [n, m = 0] = process.argv.slice(2);
require('./shot.cjs')(async p => {
  console.log(await p.evaluate(async ([n, m]) => {
    T.courseN(n); await T.begin(); const C = T.C, K = T.key; while (T.G.state !== 'course') T.frame(1 / 60); let k = 0, dehors = [], bas = 0, ep = 0;
    for (let s0 = 40 + m * 125; s0 < 2540; s0 += 250) for (const c of [-1, 1]) for (const ang of [.35, 1.1]) {
      C.t += 5; C.fin = 0; C.met(C.moi, s0, 0, 80); const v = C.moi.v, q = v.tr, a = c * ang, fx = q.fx * Math.cos(a) - q.fz * Math.sin(a), fz = q.fz * Math.cos(a) + q.fx * Math.sin(a), y = Math.atan2(-fx, -fz); C.moi.fan = 0; v.rb.setRotation({ x: 0, y: Math.sin(y / 2), z: 0, w: Math.cos(y / 2) }, true); v.rb.setLinvel({ x: fx * 80, y: 0, z: fz * 80 }, true); C.moi.mot.vol = 0; k++;
      let out = 0; const t0 = C.t; let bas_ = 99, e0 = 100; T.G.slow = 1; T.G.hitStop = 0; for (let i = 0; i < 260 && C.t - t0 < 1 && !v.wrecked; i++) { K.up = 1; K.lf = K.rt = K.dn = K.sp = 0; T.frame(1 / 60); if (C.moi.v !== v) break; const P = v.rb.translation(), t = C.p.proj(P.x, P.z); { const L = v.rb.linvel(); bas_ = Math.min(bas_, Math.hypot(L.x, L.z)); e0 = Math.min(e0, C.etat); } out = Math.max(out, Math.abs(t.l) - C.p.mur(t.s, t.l)); if (P.y - t.y < -1) bas++; } if (v.wrecked) ep++; else if (C.moi.v !== v) (window.sauf ||= []).push(`s${s0} ${c} ${ang} REPLACÉE après état ${e0.toFixed(0)}`); else (window.sauf ||= []).push(`s${s0} ${c} ${ang} état ${e0.toFixed(0)} vitesse mini ${bas_.toFixed(0)} l${C.moi.l.toFixed(1)}`); if (out > .3) dehors.push(`s${s0} ${c} ${ang} +${out.toFixed(1)}`); }
    return `${k} tirs : ${ep} épaves, ${dehors.length} sorties du décor, ${bas} pas sous la route\n` + dehors.slice(0, 12).join('\n') + (window.sauf || []).join('\n');
  }, [+n, +m]));
});
