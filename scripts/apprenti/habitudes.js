const A = require('./apprenti.js'), { HAB, REGLES, RECETTE, REGLAGE, CROIT, CARTES, Carte, Cuisine, Geo, CuisinierAMAS, DUREE, alea, contenu } = A;
const MARGES = ['mS', 'mO', 'mP', 'gene', 'poli', 'tenue'], R0 = { ...REGLAGE };
const neuves = c => ({ part: new Int16Array(12), marge: new Int16Array(12), qui: new Int16Array(24), sens: [new Int8Array(c.n * 4), new Int8Array(c.n * 4)], gen: { ...R0 } });
const copie = h => ({ part: h.part.slice(), marge: h.marge.slice(), qui: h.qui.slice(), sens: h.sens.map(x => x.slice()), gen: { ...h.gen } });
Object.assign(RECETTE, { n: 3, ing: 1, plat: 2, cuisson: 20 }); CROIT.utile = (G, p) => { const K = G.copie(); return K.interagir(p) > 0; };
// Une partie avec ces habitudes. La trace : pour chaque tour, les marmites qui attendent et de quoi, les cuisiniers qui piétinent.
function partie(geo, h, G = new Cuisine(geo.c)) {
  Object.assign(HAB, { on: true, part: h.part, marge: h.marge, qui: h.qui, sens: h.sens }); Object.assign(REGLAGE, h.gen); const A2 = [new CuisinierAMAS(geo), new CuisinierAMAS(geo)], s0 = G.score, t0 = G.t; A2.forEach(a => a.debut()); const c = geo.c, perte = { oignon: new Float64Array(8), soupe: 0, servir: 0, pietine: new Float64Array(c.n * 2) }; let J = 0;
  while (G.t < t0 + DUREE) { const a = [0, 1].map(p => A2[p].agir(G, p)), av = G.pos.slice(); c.pots.forEach((f, i) => { if (G.tic[f] < 0) perte.oignon[G.nb[f] * 2 + i]++; else if (G.pret(f)) perte.soupe++; }); const sc = G.score; for (const p of [0, 1]) if (G.tient[p] === 3) perte.servir++; G.tour(a[0], a[1]); for (const p of [0, 1]) if (a[p] === 4 || (a[p] < 4 && G.pos[p] === av[p] && c.t[av[p] + c.dd[a[p]]] === ' ')) perte.pietine[p * c.n + av[p]]++; J += (G.score - sc) / 20 * (t0 + DUREE - G.t); }
  HAB.on = false; Object.assign(REGLAGE, R0); return { score: G.score - s0, J, perte };
}
const mieux = (a, b) => a.score > b.score || (a.score === b.score && a.J > b.J);
/* Les agents du second niveau : une habitude par situation. Sa criticité est le temps perdu dans cette situation
   pendant la dernière bonne partie, plafonné, plus son attente depuis son dernier essai : aucune n'est oubliée. */
class Apprentissage {
  constructor(carte, opt = {}) {
    this.o = { graine: 1, guide: 1, plafond: 120, attente: 2, ...opt }; this.c = carte; this.geo = new Geo(carte); this.r = alea(this.o.graine * 7919 + 13); this.h = this.o.depart ? copie(this.o.depart) : neuves(carte); this.juge = this.o.juge || (h => partie(this.geo, h)); this.b = this.juge(this.h); this.n = 1; this.trace = [[1, this.b.score]];
    const c = carte, L = this.ag = []; c.pots.forEach((f, i) => { for (let k = 0; k < 3; k++) L.push({ nom: 'oignon ' + (k + 1) + ', marmite ' + (i + 1), e: k * 2 + i, perte: x => x.oignon[k * 2 + i] }); L.push({ nom: 'soupe prête, marmite ' + (i + 1), e: 8 + i, perte: x => x.soupe / c.pots.length }); });
    L.push({ nom: 'service', e: 10, perte: x => x.servir }); for (const p of [0, 1]) for (const v of c.V) L.push({ nom: 'passage ' + v + ', cuisinier ' + (p + 1), p, v, perte: x => x.pietine[p * c.n + v] }); L.push({ nom: 'politesse', gen: 1, perte: x => x.pietine.reduce((a, b) => a + b, 0) / 4 }); L.forEach(a => a.t = 0);
  }
  z(x, lo, hi) { return Math.max(lo, Math.min(hi, x + (this.r() < .5 ? -1 : 1) * (1 + (this.r() * 3 | 0)))); }
  ajuste(k, a) { const r = this.r; if (a.gen) { const g = MARGES[r() * 6 | 0]; k.gen[g] = this.z(k.gen[g], 0, 12); } else if (a.v !== undefined) { const p = r() < .7 ? a.p : 1 - a.p, u = r() * 4 | 0, w = r() < .5 ? a.v : a.v + this.c.dd[r() * 4 | 0], e = (this.c.t[w] === ' ' ? w : a.v) * 4 + u; k.sens[p][e] = this.z(k.sens[p][e], 0, 5); } else { const q = r() * 3 | 0, t = a.e, p = r() < .5 ? 0 : 12; if (q === 0) k.part[t] = this.z(k.part[t], 0, 40); else if (q === 1 && t < 10) k.marge[t] = this.z(k.marge[t], -20, 20); else k.qui[p + t] = this.z(k.qui[p + t], -8, 8); } }
  choisir() { if (!this.o.guide) return this.ag[this.r() * this.ag.length | 0]; let m = -1, b = null; for (const a of this.ag) { const p = Math.min(this.o.plafond, a.perte(this.b.perte)) + this.o.attente * (this.n - a.t) + this.r(); if (p > m) { m = p; b = a; } } return b; }
  pas() { const k = copie(this.h), m = 1 + (this.r() * 3 | 0); for (let j = 0; j < m; j++) { const a = this.choisir(); a.t = this.n; this.ajuste(k, a); } const x = this.juge(k); this.n++; if (!mieux(this.b, x)) { if (x.score > this.b.score) this.trace.push([this.n, x.score]); this.h = k; this.b = x; } return x; }
}
module.exports = { ...A, Apprentissage, neuves, copie, partie, mieux, R0, MARGES };
if (require.main === module) { const [,, nom, n = 2000, g0 = 1, g1 = 3] = process.argv; for (const [m, o] of [['critique', {}], ['critique sans attente', { attente: 0 }], ['au hasard', { guide: 0 }]]) { const l = []; for (let g = +g0; g <= +g1; g++) { const E = new Apprentissage(new Carte(nom), { ...o, graine: g }); while (E.n < +n) E.pas(); l.push(E); } const a = k => (l.reduce((s, E) => s + E.trace.filter(x => x[0] <= k).at(-1)[1], 0) / l.length).toFixed(0); console.log(nom.padEnd(22), m.padEnd(22), l.map(E => E.b.score).join(' ').padEnd(26), '| moyenne à 100, 300, 1000, fin :', a(100), a(300), a(1000), a(1e9)); } }
