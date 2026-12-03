/* La criticité causale. On remonte la partie depuis la dernière soupe servie, en suivant à chaque instant ce qui retardait :
   un cuisinier en route, un cuisinier gêné, une marmite qui cuit. Seul le temps passé sur ce chemin critique compte.
   Une attente hors du chemin ne retarde rien. C'est le chemin critique des programmes parallèles, appliqué à une équipe. */
const H = require('./habitudes.js'), { HAB, REGLAGE, R0, Carte, Geo, Cuisine, CuisinierAMAS, DUREE, alea, neuves, copie, mieux, Apprentissage } = H;
const numB = (c, b) => (b.t === 'oignon' ? Math.min(3, b.k) : b.t === 'soupe' ? 4 : 5) * 2 + Math.max(0, c.pots.indexOf(b.p));
// Une partie, avec sa trace complète et les deux mesures : le temps perdu (le symptôme) et le chemin critique (la cause).
function partie(geo, h, G = new Cuisine(geo.c)) {
  Object.assign(HAB, { on: true, part: h.part, marge: h.marge, qui: h.qui, sens: h.sens }); Object.assign(REGLAGE, h.gen); const A = [new CuisinierAMAS(geo), new CuisinierAMAS(geo)], c = geo.c, t0 = G.t, s0 = G.score, T = [], perte = { oignon: new Float64Array(8), soupe: 0, servir: 0, pietine: new Float64Array(c.n * 2) }; A.forEach(a => a.debut()); let J = 0;
  while (G.t < t0 + DUREE) { const vu = G.copie(), a = [0, 1].map(p => A[p].agir(G, p)), av = G.pos.slice(), x = { G: vu, pos: av, t: G.tient.slice(), e: [0, 1].map(p => { const q = A[p].ch[p]; return q ? numB(c, q.b) : -1; }), pot: [0, 1].map(p => { const q = A[p].ch[p]; return q && q.b.p >= 0 ? q.b.p : -1; }), tic: c.pots.map(f => G.tic[f]), nb: c.pots.map(f => G.nb[f]), a, dep: -1 };
    c.pots.forEach((f, i) => { if (G.tic[f] < 0) perte.oignon[G.nb[f] * 2 + i]++; else if (G.pret(f)) perte.soupe++; }); for (const p of [0, 1]) if (G.tient[p] === 3) perte.servir++; const sc = G.score; G.tour(a[0], a[1]);
    x.gene = [0, 1].map(p => a[p] === 4 || (a[p] < 4 && G.pos[p] === av[p] && c.t[av[p] + c.dd[a[p]]] === ' ')); for (const p of [0, 1]) if (x.gene[p]) perte.pietine[p * c.n + av[p]]++; x.sert = G.score > sc ? [0, 1].find(p => x.t[p] === 3 && !G.tient[p]) : -1; x.ev = [0, 1].map(p => a[p] === 5 && G.tient[p] !== x.t[p]); J += (G.score - sc) / 20 * (t0 + DUREE - G.t); T.push(x); }
  HAB.on = false; Object.assign(REGLAGE, R0); const K = remonte(c, T); return { score: G.score - s0, J, perte, cause: K, T };
}
function remonte(c, T) {
  const K = { e: new Float64Array(12), v: new Float64Array(c.n * 2), gene: 0, cuit: 0, sur: T.map(() => -1) }; let t = T.length - 1; while (t >= 0 && T[t].sert < 0) t--; if (t < 0) return K; let p = T[t].sert;
  while (t >= 0) { const x = T[t], f = x.pot[p], i = f >= 0 ? c.pots.indexOf(f) : -1;
    if (i >= 0 && x.gene[p] && x.t[p] === 2 && x.tic[i] >= 0 && x.tic[i] < 20) { // il attend la cuisson : la cause est le dernier oignon posé
      while (t >= 0 && T[t].tic[i] >= 0) { K.cuit++; t--; } if (t < 0) break; const q = [0, 1].find(q => T[t].ev[q] && T[t].t[q] === 1); p = q === undefined ? p : q; K.e[4 + i]++; t--; continue; }
    if (x.e[p] < 0) { if (T[t].e[1 - p] >= 0) { p = 1 - p; continue; } t--; continue; } // sans tâche : il attendait l'autre
    K.sur[t] = p; K.e[x.e[p]]++; K.v[p * c.n + x.pos[p]] += x.gene[p] ? 3 : 1; if (x.gene[p]) K.gene++; t--; }
  return K;
}
/* La relecture. Avec d'autres habitudes, aurait-on agi autrement une seule fois dans la partie passée ? On refait ses propres choix
   sur les situations vues, jusqu'au premier écart. Sans écart, la partie serait la même : inutile de la jouer.
   Rend le tour du premier écart, ou -1. Il ne faut ni les règles du jeu, ni un modèle de l'autre. */
function relit(geo, h, T, qui = [0, 1]) {
  Object.assign(HAB, { on: true, part: h.part, marge: h.marge, qui: h.qui, sens: h.sens }); Object.assign(REGLAGE, h.gen); const A = qui.map(() => new CuisinierAMAS(geo)); A.forEach(a => a.debut()); let t = 0, e = -1; for (; t < T.length && e < 0; t++) for (let i = 0; i < qui.length; i++) if (A[i].agir(T[t].G, qui[i]) !== T[t].a[qui[i]]) { e = t; relit.qui = qui[i]; break; } HAB.on = false; Object.assign(REGLAGE, R0); relit.lus = t; return e;
}
/* Trois façons de viser : le symptôme, la cause, ou personne. Une part des essais est toujours tirée au hasard : rien n'est oublié. */
const poids = { symptome: (a, b) => a.perte(b.perte), cause: (a, b, c) => a.gen ? b.cause.gene : a.v !== undefined ? b.cause.v[a.p * c.n + a.v] / 4 : b.cause.e[a.e] };
class Vise extends Apprentissage {
  constructor(c, o) { const geo = new Geo(c); super(c, { juge: h => partie(geo, h), hasard: .3, ...o }); }
  // Un essai. Avec la relecture, on ne joue que les changements qui auraient changé quelque chose.
  pas() { if (!this.o.relit) return super.pas(); let k; for (let i = 0; i < 60; i++) { k = copie(this.h); const m = 1 + (this.r() * 3 | 0); for (let j = 0; j < m; j++) this.ajuste(k, this.choisir()); this.lu = (this.lu || 0) + 1; const t = relit(this.geo, k, this.b.T); if (t >= 0 && (!this.o.chemin || this.r() < .3 || this.b.cause.sur[t] === relit.qui)) break; } const x = this.juge(k); this.n++; if (!mieux(this.b, x)) { if (x.score > this.b.score) this.trace.push([this.n, x.score]); this.h = k; this.b = x; } return x; }
  choisir() { const L = this.ag, o = this.o; if (!o.vise || this.r() < o.hasard) return L[this.r() * L.length | 0]; if (this.wb !== this.b) { this.wb = this.b; this.w = L.map(a => Math.min(o.plafond, poids[o.vise](a, this.b, this.c))); this.ws = this.w.reduce((a, b) => a + b, 0); } let u = this.r() * this.ws; for (let i = 0; i < L.length; i++) if ((u -= this.w[i]) < 0) return L[i]; return L[this.r() * L.length | 0]; }
}
module.exports = { ...H, partie, remonte, poids, relit, Vise };
if (require.main === module) { const [,, nom, nE = 60] = process.argv, c = new Carte(nom), E = new Vise(c, { graine: 1 }), b = E.b, r = alea(5), rang = l => { const o = l.map((x, i) => [x, i]).sort((a, b) => a[0] - b[0]), R = []; for (let i = 0; i < o.length;) { let j = i; while (j < o.length && o[j][0] === o[i][0]) j++; for (let k = i; k < j; k++) R[o[k][1]] = (i + j - 1) / 2; i = j; } return R; }, cor = (a, b) => { const x = rang(a), y = rang(b), m = (a.length - 1) / 2; let s = 0, u = 0, v = 0; x.forEach((q, i) => { s += (q - m) * (y[i] - m); u += (q - m) ** 2; v += (y[i] - m) ** 2; }); return s / Math.sqrt(u * v || 1); };
  let inerte = 0, tot = 0; const vrai = E.ag.map(a => { let bon = 0; for (let i = 0; i < nE; i++) { const k = copie(E.h); E.ajuste(k, a); const x = E.juge(k); tot++; if (x.score === b.score && x.J === b.J) inerte++; else if (mieux(x, b)) bon++; } return bon / nE; }); const S = E.ag.map(a => poids.symptome(a, b)), K = E.ag.map(a => poids.cause(a, b, c)), moy = w => { const s = w.reduce((a, b) => a + b, 0); return w.reduce((q, x, i) => q + x * vrai[i], 0) / s; };
  console.log(nom.padEnd(22), 'score', b.score, 'essais sans effet', (100 * inerte / tot).toFixed(0) + '%', '| chance qu\'un essai améliore : au hasard', (100 * vrai.reduce((a, b) => a + b) / vrai.length).toFixed(1) + '%', 'symptôme', (100 * moy(S)).toFixed(1) + '%', 'cause', (100 * moy(K)).toFixed(1) + '%', '| corrélation de rang symptôme', cor(S, vrai).toFixed(2), 'cause', cor(K, vrai).toFixed(2)); const o = E.ag.map((a, i) => [vrai[i], a.nom, S[i], K[i]]).sort((a, b) => b[0] - a[0]).slice(0, 6); for (const x of o) console.log('    ', (100 * x[0]).toFixed(0) + '%', x[1], 'symptôme', x[2].toFixed(0), 'cause', x[3].toFixed(0)); }
