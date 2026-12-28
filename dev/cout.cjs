// temps de calcul d'une image à trois endroits du circuit (rendu logiciel : seul l'écart entre deux versions compte) : node cout.cjs

require('./shot.cjs')(async (p) => {
  await p.evaluate(async () => { T.courseN(0); await T.begin(); T.C.sim0 = 1; }); const out=[];
  for (const s of [60,700,2250]) out.push(await p.evaluate(s => { const C=T.C,J=C.moi; C.met(J, s, 5, 46); C.camD=null; for (let i=0;i<8;i++) T.frame(1/60); const g=document.querySelector('canvas').getContext('webgl2'),px=new Uint8Array(4),f=()=>{T.render(); g.readPixels(0,0,1,1,g.RGBA,g.UNSIGNED_BYTE,px);}; f();f(); const L=[]; for(let i=0;i<5;i++){ const t=performance.now(); f(); L.push(performance.now()-t);} L.sort((a,b)=>a-b); return Math.round(L[2]); }, s)); console.log(out.join(' '), 'ms');
}, { w: 1280, h: 720 });
