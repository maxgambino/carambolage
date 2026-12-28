// Les carrefours : même ville, quatre façons de l'aborder. Repère du joueur : s = mètres avant le centre du carrefour, l = mètres à droite de l'axe.
import { V3 } from './lib.js';
const axe = a => ({ yaw: a, f: new V3(-Math.sin(a), 0, -Math.cos(a)), r: new V3(Math.cos(a), 0, -Math.sin(a)) });
export const NIVEAUX = [
  { id: 'saut', nom: 'Le grand saut', brief: 'Prenez le turbo, visez le tremplin et tombez au milieu du trafic.', ...axe(0), auto: 'coupe', masse: 2700, s0: 290, l0: 5.45, tremplin: true, flot: 'x', dir: -1, det: 8, or: [1500000, 900000, 450000],
    lourds: { '1,1,1': 'tanker', '1,0,2': 'bus', '-1,2,1': 'truck', '-1,0,3': 'bus' },
    bonus: [['turbo', 188, 5.45, 1.3], ['euro3', 34, 5.45, 3.2], ['euro1', 4, 9, 1.2], ['x2', -11, -6, 1.2], ['euro2', -34, 2, 1.2], ['coeur', -10, 21, 1.2], ['x4', -13, 31, 1.3]] },
  { id: 'contresens', nom: 'Contresens', brief: 'Pas de tremplin, et votre file est bouchée. Passez à gauche et entrez à fond.', ...axe(Math.PI), auto: 'coupe', masse: 2700, s0: 238, l0: 5.45, tremplin: false, flot: 'x', dir: 1, det: 9, or: [2800000, 1400000, 600000],
    lourds: { '1,1,1': 'tanker', '-1,1,1': 'bus', '1,0,2': 'truck', '-1,2,3': 'bus' },
    bonus: [['turbo', 172, 5.45, 1.3], ['turbo', 118, -5.45, 1.3], ['euro2', 40, -5.45, 1.2], ['coeur', 24, -1.95, 1.2], ['x2', -8, 6, 1.2], ['boum', 7, -22, 1.2], ['euro3', -30, -4, 1.2], ['x4', -4, 34, 1.3]] },
  { id: 'boulevard', nom: 'Le boulevard', brief: "L'avenue a le feu vert et les bus sont de sortie. Sautez par-dessus la file.", ...axe(-Math.PI / 2), auto: 'coupe', masse: 2700, s0: 252, l0: 5.45, tremplin: true, flot: 'z', dir: 1, det: 10, or: [3500000, 1800000, 750000],
    lourds: { '1,1,1': 'bus', '1,0,2': 'bus', '-1,1,1': 'bus', '-1,2,2': 'tanker', '-1,0,3': 'truck' },
    bonus: [['turbo', 165, 5.45, 1.3], ['euro2', 34, 5.45, 3.2], ['x2', 2, -9, 1.2], ['coeur', -4, 9, 1.2], ['euro1', -16, 2, 1.2], ['boum', -28, 6, 1.2], ['x4', -40, -4, 1.3]] },
  { id: 'poids', nom: 'Poids lourd', brief: 'Neuf tonnes, pas de tremplin. Traversez la file au lieu de la contourner.', ...axe(Math.PI / 2), auto: 'truck', masse: 9000, s0: 245, l0: 5.45, tremplin: false, flot: 'z', dir: -1, det: 12, or: [3500000, 2000000, 1000000],
    lourds: { '1,1,1': 'truck', '1,2,2': 'bus', '-1,1,1': 'tanker', '-1,0,2': 'truck', '-1,1,3': 'bus' },
    bonus: [['turbo', 180, 5.45, 1.7], ['turbo', 105, 1.95, 1.7], ['euro1', 60, 5.45, 1.6], ['x2', -6, -4, 1.6], ['euro3', -24, 6, 1.6], ['coeur', 4, -9, 1.6], ['x4', -38, 0, 1.6]] },
];
/** repère du joueur -> monde */
export const place = (N, s, l, y = 0) => new V3(N.r.x * l - N.f.x * s, y, N.r.z * l - N.f.z * s);
export const avant = (N, p) => -(p.x * N.f.x + p.z * N.f.z), cote = (N, p) => p.x * N.r.x + p.z * N.r.z;
const CLE = 'carambolage.v5'; let S = {}; try { S = JSON.parse(localStorage.getItem(CLE)) || {}; } catch { }
export const record = id => S[id]?.best || 0, medaille = id => S[id]?.med || 0;   // 0 rien, 1 bronze, 2 argent, 3 or
export const ouvert = i => i === 0 || medaille(NIVEAUX[i - 1].id) > 0;
export const rang = (N, n) => n >= N.or[0] ? 3 : n >= N.or[1] ? 2 : n >= N.or[2] ? 1 : 0;
export function garde(id, score, med) { const o = S[id] || {}, rec = score > (o.best || 0); S[id] = { best: Math.max(o.best || 0, Math.round(score)), med: Math.max(o.med || 0, med) }; try { localStorage.setItem(CLE, JSON.stringify(S)); } catch { } return rec; }
/** progression du pilote : chaque course rapporte de l'expérience, chaque niveau rapproche d'une nouvelle peinture */
export const PEINTURES = [['Rouge', 0xb00d08, 1], ['Noir', 0x0b0c0f, 2], ['Blanc', 0xe9e9e4, 3], ['Citron', 0x9fd012, 4], ['Turquoise', 0x05a5ad, 6], ['Rose', 0xe0247f, 8], ['Cuivre', 0xa3450f, 10], ['Or', 0xc99a1a, 13]];
const seuil = n => 300 * n * (n - 1) / 2 + 200 * (n - 1);
export function pilote() { const o = S.pilote || {}, xp = o.xp || 0; let n = 1; while (xp >= seuil(n + 1)) n++; return { xp, n, part: (xp - seuil(n)) / (seuil(n + 1) - seuil(n)), reste: seuil(n + 1) - xp, p: o.p || 0 }; }
const ecrit = () => { try { localStorage.setItem(CLE, JSON.stringify(S)); } catch { } };
export function gagneXp(x) { const a = pilote().n; S.pilote = { ...S.pilote, xp: (S.pilote?.xp || 0) + Math.round(x) }; ecrit(); const b = pilote().n; return { a, b, neuves: PEINTURES.filter(p => p[2] > a && p[2] <= b).map(p => p[0]) }; }
export function peint(i) { S.pilote = { ...S.pilote, p: i }; ecrit(); }
/** caractère de la conduite : 0 souple, 1 équilibrée, 2 vive */
export const conduite = () => S.conduite ?? 0;
export function noteConduite(i) { S.conduite = i; ecrit(); }
/** meilleur tour d'une épreuve */
export const tourRecord = id => S[id]?.tour || 0;
export function noteTour(id, t) { if (!t || S[id]?.tour && S[id].tour <= t) return false; S[id] = { ...S[id], tour: t }; ecrit(); return true; }
/** courses : meilleur temps ou plus grand nombre de takedowns */
export const resultat = id => S[id]?.val || 0;
export function noteCourse(id, val, med) { const o = S[id] || {}; S[id] = { ...o, val, med: Math.max(o.med || 0, med) }; try { localStorage.setItem(CLE, JSON.stringify(S)); } catch { } }
