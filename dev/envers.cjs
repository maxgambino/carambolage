// la voiture du joueur est retournée en pleine course : le jeu doit prévenir, puis la remettre dans le sens. node envers.cjs <épreuve> <style du volant : 0 droit, 1 tient sa voie à contresens>
const [n, tient = 0] = process.argv.slice(2);
require('./shot.cjs')(async p => {
  console.log(await p.evaluate(async ([n, tient]) => {
    T.courseN(n); await T.begin(); const C = T.C, K = T.key, out = []; let t = 0, dit = []; const h = C.h.toast; C.h.toast = (...a) => { dit.push(a[0]); return h(...a); };
    while (T.G.state !== 'course') T.frame(1 / 60); C.t = 10; C.met(C.moi, C.moi.d + 300, -5, 30); C.moi.fan = 60;
    { const v = C.moi.v, q = v.rb.rotation(); v.rb.setRotation({ x: -q.z, y: q.w, z: q.x, w: -q.y }, true); const l = v.rb.linvel(); v.rb.setLinvel({ x: -l.x, y: 0, z: -l.z }, true); }
    for (let i = 0; i < 60 * 14; i++) { K.up = 1; const J = C.moi, v = J.v; if (tient && v.tr) { const k = (Math.abs(J.l) > 9.5 ? 1 : 0); const e = Math.atan2(-v.fx * -v.tr.fz + v.fz * -v.tr.fx, -(v.fx * v.tr.fx + v.fz * v.tr.fz)), w = e * 2 - (J.l + 5) * .06 * -1; K.lf = J.envers > 0 && -w < -.08 - J.mot.vol * 0 ? 1 : 0; K.rt = J.envers > 0 && -w > .08 ? 1 : 0; } T.frame(1 / 60); t += 1 / 60; if (i % 60 === 0) out.push(`${t.toFixed(0)}s d${J.d.toFixed(0)} l${J.l.toFixed(1)} ${(J.v.speed * 3.6).toFixed(0)}km/h envers ${(J.envers || 0).toFixed(1)}${J.v.wrecked ? ' ÉPAVE' : ''} ${dit.splice(0).join(' / ')}`); }
    return out.join('\n');
  }, [+n, +tient]));
});
