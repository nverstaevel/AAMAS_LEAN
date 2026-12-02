/* Des réserves dimensionnées par la preuve (AMAS/Degats.lean).
   Criticité d'un besoin = son manque : la réserve pleine, moins le niveau estimé, moins le travail déjà promis.
   Chaque agent apprend rythmes et niveaux par relevés datés : il garde, et transmet, le plus récent. */
const L = require('./essai.js'); const { Monde, K } = L;
const FEN = 20; // un relevé de rythme : la moyenne des 20 dernières mesures sur place
class Releves {
  constructor(M, opt = {}) {
    this.M = M; const N = M.N, z = v => [...Array(N)].map(() => new Float64Array(K).fill(v)); this.o = { duree: 40, mode: 'manque', ...opt };
    this.niv = z(M.plein); this.ryt = z(M.charge * N * .62 / K); this.date = z(0); this.dR = z(0);            // le dernier relevé connu de chaque besoin, et sa date
    this.mes = [...Array(N)].map(() => []);                                                     // mesures de la visite en cours
    this.dit = [...Array(N)].map(() => [...Array(N)].map(() => ({ k: -1, t: -1, q: 0 })));     // ce que chacun sait des dernières promesses
    this.reste = new Float64Array(N);                                                           // travail promis, pas encore livré
  }
  percevoir() {
    const M = this.M, N = M.N, t = M.t;
    for (let i = 0; i < N; i++) { const k = M.surplace[i]; if (k < 0) continue; const a = this.mes[i]; a.push(M.dep[k]); if (a.length > FEN) a.shift(); this.reste[i] -= M.don[i][k]; this.niv[i][k] = M.niv[k]; this.date[i][k] = t; if (a.length === FEN) { this.ryt[i][k] = a.reduce((x, y) => x + y) / FEN; this.dR[i][k] = t; } }
    for (let i = 0; i < N; i++) for (let j = i + 1; j < N; j++) { const dx = M.ax[i] - M.ax[j], dy = M.ay[i] - M.ay[j]; if (dx * dx + dy * dy > 81) continue;
      for (let k = 0; k < K; k++) {
        let [s, d] = this.date[i][k] > this.date[j][k] ? [i, j] : [j, i]; this.date[d][k] = this.date[s][k]; this.niv[d][k] = this.niv[s][k];
        [s, d] = this.dR[i][k] > this.dR[j][k] ? [i, j] : [j, i]; this.dR[d][k] = this.dR[s][k]; this.ryt[d][k] = this.ryt[s][k]; }
      const A = this.dit[i], B = this.dit[j]; for (let q = 0; q < N; q++) if (A[q].t > B[q].t) B[q] = A[q]; else if (B[q].t > A[q].t) A[q] = B[q]; }
  }
  // Le manque estimé : relevé, plus ce qui a dû s'épuiser depuis, moins les promesses connues.
  manque(i, k) { const M = this.M, d = M.t - this.date[i][k]; let m = M.plein - this.niv[i][k] + this.ryt[i][k] * d; for (let q = 0; q < M.N; q++) { if (q === i) continue; const x = this.dit[i][q]; if (x.k === k) m -= x.q * Math.max(0, Math.min(1, (x.fin - this.date[i][k]) / x.dur)); } return m; }
  tour() {
    const M = this.M; this.percevoir();
    for (let i = 0; i < M.N; i++) { if (M.but[i] >= 0 && this.reste[i] > 1e-9) continue;
      let b = 0, v = -1e18; for (let z = 0; z < K; z++) { const k = (z + i) % K; let p = this.o.mode === 'hostile' ? -this.manque(i, k) : this.o.mode === 'attente' ? M.t - this.date[i][k] : this.o.mode === 'oracle' ? this.vrai[k] : this.manque(i, k); if (p > v) { v = p; b = k; } }
      const part = M.t ? 1 : (i + 1) / M.N, q = part * this.o.duree * M.don[i][b], /* au départ, les relèves sont étalées */ dist = Math.max(0, Math.hypot(M.site[b][0] - M.ax[i], M.site[b][1] - M.ay[i]) - 2.5) / 1.5; M.but[i] = b; this.reste[i] = q; this.mes[i] = [];
      this.dit[i][i] = { k: b, t: M.t, q, fin: M.t + dist + part * this.o.duree, dur: part * this.o.duree }; if (this.promet) this.promet(i, b, q); }
  }
}
/* Joue un monde en suivant le manque promis exact, pour mesurer chaque terme de la borne. */
function suit(graine, T, optM, optA) {
  const M = new Monde(graine, { places: 99, ...optM }), A = new Releves(M, optA), m = A.vrai = new Float64Array(K), r = { eps: 0, P: 0, R: 0, U: 0, m: 0, v: 0, age: 0, viol: 0, rat: 0, dec: 0, rup: 0 }; let e = 0, sais = 0, chg = -1; r.av = [0, 0]; r.ap = [0, 0];
  A.promet = (i, b, q) => { let mx = 0; for (let k = 0; k < K; k++) mx = Math.max(mx, m[k]); r.eps = Math.max(r.eps, mx - m[b]); r.P = Math.max(r.P, q); e = Math.max(0, e - q); m[b] = Math.max(0, m[b] - q); r.dec++; };
  while (M.t < T) {
    A.tour(); M.pas(); const u = new Float64Array(K); for (let i = 0; i < M.N; i++) u[M.but[i]] += Math.max(0, A.reste[i] - (M.surplace[i] >= 0 ? M.don[i][M.but[i]] : 0));
    let g = 0; for (let k = 0; k < K; k++) { m[k] += M.dep[k]; g += M.dep[k]; const v = M.plein - M.niv[k]; r.m = Math.max(r.m, m[k]); r.v = Math.max(r.v, v); r.U = Math.max(r.U, u[k]); if (M.niv[k] <= 0) r.rup++; }
    e += g; r.R = Math.max(r.R, e);
    for (let i = 0; i < M.N; i++) for (let k = 0; k < K; k++) r.age = Math.max(r.age, M.t - A.dR[i][k]);
    const err = z => { for (let i = 0; i < M.N; i++) for (let k = 0; k < K; k++) { z[0] += Math.abs(A.ryt[i][k] - M.debit[k]); z[1]++; } };
    if (M.nSaison !== sais) { sais = M.nSaison; if (M.t > 100) { chg = M.t; err(r.av); } }                                              // les rythmes viennent de changer
    if (chg >= 0 && A.dR.every(x => x.every(d => d >= chg + FEN))) { r.rat = Math.max(r.rat, M.t - chg); err(r.ap); chg = -1; }          // tout le monde a un relevé neuf de tout
    for (let k = 0; k < K; k++) if (M.plein - M.niv[k] > (185 * r.P + 137 * r.eps) / 60 + r.R + r.U + 1e-6) r.viol++;
  }
  r.borneM = (185 * r.P + 137 * r.eps) / 60 + r.R; r.borne = r.borneM + r.U; r.prej = M.prejudice(); return r;
}
module.exports = { Releves, suit };
if (require.main === module) {
  const n = +process.argv[2] || 100, T = 6000, fs = require('fs'), R = { n, T }, max = (l, k) => Math.max(...l.map(x => x[k])), moy = l => l.reduce((a, b) => a + b, 0) / l.length;
  const lot = (g0, m, oM, oA) => [...Array(m).keys()].map(i => suit(g0 + i, T, oM, oA));
  // 1. Dimensionner : les termes de la borne sont mesurés sur les mondes 1 à 100.
  R.cal = {}; for (const charge of [.6, .8]) { const l = lot(1, n, { charge, reserve: 1e6 }, {}); const c = { eps: max(l, 'eps'), P: max(l, 'P'), R: max(l, 'R'), U: max(l, 'U') }; c.C = Math.ceil(((185 * c.P + 137 * c.eps) / 60 + c.R + c.U) / 100) * 100 + 100; R.cal[charge] = c; console.log('calibrage', charge, JSON.stringify(c)); }
  // 2. Vérifier : mondes réservés, avec cette réserve.
  R.test = {}; for (const charge of [.6, .8]) { const C = R.cal[charge].C, l = lot(8001, n, { charge, reserve: C }, {}); const ap = l.reduce((a, x) => a + x.ap[0], 0) / l.reduce((a, x) => a + x.ap[1], 0), av = l.reduce((a, x) => a + x.av[0], 0) / l.reduce((a, x) => a + x.av[1], 0);
    R.test[charge] = { C, pire: max(l, 'v'), rup: l.reduce((a, x) => a + x.rup, 0), viol: l.reduce((a, x) => a + x.viol, 0), dec: l.reduce((a, x) => a + x.dec, 0), eps: max(l, 'eps'), R: max(l, 'R'), U: max(l, 'U'), age: max(l, 'age'), rat: max(l, 'rat'), ratMoy: moy(l.map(x => x.rat)), av, ap }; console.log('test', charge, JSON.stringify(R.test[charge])); }
  // 3. Comparer les criticités, à réserves égales.
  R.prej = {}; for (const C of [100, 200, 400, 800, R.cal[.8].C]) { R.prej[C] = {}; for (const mode of ['manque', 'oracle', 'attente', 'hostile']) { const l = lot(8001, n, { charge: .8, reserve: C }, { mode }); R.prej[C][mode] = { m: moy(l.map(x => x.prej)), rup: l.filter(x => x.rup > 0).length }; } console.log(C, JSON.stringify(R.prej[C])); }
  // 4. La limite : plus de demande que de travail.
  const s = lot(8001, 20, { charge: 1.7, reserve: 1e6 }, { mode: 'oracle' }), s2 = [...Array(20).keys()].map(i => suit(8001 + i, 2 * T, { charge: 1.7, reserve: 1e6 }, { mode: 'oracle' })); R.sur = [moy(s.map(x => x.v)), moy(s2.map(x => x.v))]; console.log('surcharge', R.sur);
  fs.writeFileSync(__dirname + '/res/reserve.json', JSON.stringify(R));
}
