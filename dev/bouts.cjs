// arrive sur le trottoir à pleine vitesse avant chaque rétrécissement : la voiture doit être ramenée vers la route, jamais détruite. node bouts.cjs <épreuve>
const [n] = process.argv.slice(2);
require('./shot.cjs')(async p => { console.log(await p.evaluate(async n => {
  T.courseN(n); await T.begin(); const C = T.C, K = T.key, P = C.p, o = []; while (T.G.state !== 'course') T.frame(1 / 60);
  for (const c of [-1, 1]) for (let s = 0; s < 2576; s += 2) { if (!(['rue', 'quai'].includes(P.bord(s, c)) && !['rue', 'quai'].includes(P.bord(s + 2, c)))) continue; for (const V of [30, 50]) for (const dl of [0, .8]) {
    C.t += 5; C.fin = 0; C.met(C.moi, s - 50, c * (P.mur(s - 50, c) - 1.6 - dl), V); const v = C.moi.v; C.moi.fan = 0; let e = 100, mn = 99; for (let i = 0; i < 150 && C.moi.v === v && !v.wrecked; i++) { K.up = 1; K.lf = K.rt = K.dn = K.sp = K.sh = 0; T.frame(1 / 60); e = Math.min(e, C.etat); mn = Math.min(mn, v.speed); } o.push(`${c < 0 ? 'gauche' : 'droite'} ${s} à ${V}m/s : ${v.wrecked ? 'ÉPAVE' : 'passe'}, état ${e.toFixed(0)}, mini ${mn.toFixed(0)}`); } }
  return o.join('\n'); }, +n)); });
