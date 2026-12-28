// la lumière à des endroits choisis, avec le nombre de triangles de l'image et d'une face de reflets : node lumiere.cjs 300,900 so [flou 0|1]
const L=(process.argv[2]||'300,900,1500,2200').split(',').map(Number), pre=process.argv[3]||'so', blur=+(process.argv[4]||0);
require('./shot.cjs')(async (p, shot) => {
  await p.addStyleTag({content:'#load,.layer,#hud{display:none!important}'});
  await p.evaluate(async () => { T.courseN(0); await T.begin(); T.C.sim0 = 1; });
  let k=0; for (const s of L) { console.log(await p.evaluate(([s,blur]) => { T.X.clear(); const C=T.C,J=C.moi; C.met(J, s, 5, 46); C.R.slice(1).forEach((r, i) => C.met(r, s + 14 + i * 9, [2, 7.5, 1, 5, 9][i], 46)); for (const v of [...T.F.list]) if (!v.cr) T.F.remove(v); C.camD=null; for (let i=0;i<20;i++) T.frame(1/60); if(!blur) T.fin.uniforms.uB.value=0;
   const i=T.info; i.autoReset=false; i.reset(); T.render(); const a=[i.render.calls,i.render.triangles]; i.reset(); T.vif.image(J.v.pos); const b=[i.render.calls,i.render.triangles]; i.autoReset=true; T.render(); return s+' image '+a+' reflets/face '+b; },[s,blur])); await shot(pre+(k++)); }
}, { w: 960, h: 540 });
