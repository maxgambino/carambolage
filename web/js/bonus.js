// Bonus à attraper : modèles Blender qui tournent dans un halo, sur la route, en vol et au fond du carrefour
import * as THREE from 'three';
import { V3, uber } from './lib.js';
import { place } from './niveaux.js';
export const BONUS = {
  euro1: { nom: 'Bonus', val: 25000, c: 0xd06a22 }, euro2: { nom: 'Bonus', val: 60000, c: 0xaebccb }, euro3: { nom: 'Bonus', val: 120000, c: 0xffb21a },
  x2: { nom: 'Dégâts doublés', mult: 2, c: 0xff9010 }, x4: { nom: 'Dégâts quadruplés', mult: 4, c: 0xff2a14 }, boum: { nom: 'Détonation', c: 0xff8a10 }, turbo: { nom: 'Turbo', c: 0x25d860 }, coeur: { nom: 'Cœur brisé', c: 0xd01040 },
}, ORDRE = Object.keys(BONUS);
export const icone = t => `<i class="ico" style="background-position:${ORDRE.indexOf(t) / 7 * 100}% 0"></i>`;
export class Bonus {
  constructor(scene, geos) {
    this.scene = scene; this.geos = geos; this.mat = uber(0xffffff, { side: THREE.DoubleSide }); this.L = []; this.t = 0;
    const c = document.createElement('canvas'); c.width = 4; c.height = 64; const g = c.getContext('2d'), G = g.createLinearGradient(0, 0, 0, 64); G.addColorStop(0, 'rgba(255,255,255,0)'); G.addColorStop(.75, 'rgba(255,255,255,.35)'); G.addColorStop(1, 'rgba(255,255,255,.75)'); g.fillStyle = G; g.fillRect(0, 0, 4, 64);
    this.tex = new THREE.CanvasTexture(c); this.cyl = new THREE.CylinderGeometry(.62, .62, 1, 20, 1, true).translate(0, .5, 0);
  }
  pose(N) {
    for (const b of this.L) { this.scene.remove(b.o, b.h); b.h.material.dispose(); }
    this.L = N.bonus.map(([t, s, l, y]) => {
      const o = new THREE.Mesh(this.geos[t], this.mat), p = place(N, s, l, y), h = new THREE.Mesh(this.cyl, new THREE.MeshBasicMaterial({ map: this.tex, color: new THREE.Color(BONUS[t].c).multiplyScalar(1.6), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false }));
      o.position.copy(p); o.scale.setScalar(.95); o.castShadow = true; h.position.set(p.x, .03, p.z); h.scale.set(1, y + 1.4, 1); this.scene.add(o, h); return { t, o, h, y, p, pris: false };
    });
  }
  update(rdt, voir) { this.t += rdt; for (const b of this.L) { b.o.visible = b.h.visible = voir && !b.pris; b.o.rotation.y = this.t * 2.2 + b.p.x; b.o.position.y = b.y + Math.sin(this.t * 2.1 + b.p.z) * .1; } }
  /** renvoie le bonus touché par la voiture, ou null */
  touche(P, r) { for (const b of this.L) if (!b.pris && Math.hypot(b.p.x - P.cx, b.p.z - P.cz) < r + P.hl * .35 && Math.abs(b.p.y - P.pos.y - .8) < r) { b.pris = true; return b; } return null; }
}
