/* ===== Joueurs appris : observation, manœuvres au choix, petit réseau de neurones ===== */
const KO = 5, KJ = 3, NOBS = KO * 11 + KJ * 5 + 8 + 5 + NS * 7 + 5, NACH = 22, NACS = 16, GARDE = 3;
const DO = new Int16Array(NC);
function observer(G, p, o) {
  let i = 0; const c = G.pos[p], x = c % LARG, y = c / LARG | 0, eq = G.equipe(p), m = p < NH ? NH - 1 - p : NH + NJ - 1 - p, w = e => o[i++] = e; G.dist(c, DO);
  const rel = e => { w((e % LARG - x) / 8); w(((e / LARG | 0) - y) / 8); }; const D = e => { let d = DO[e]; if (d < 0) for (const q of DIR) { const v = DO[e + q]; if (v >= 0 && (d < 0 || v < d)) d = v; } return d < 0 ? 1.5 : d / 20; };
  for (let s = 0; s < KO; s++) { // quatre caisses au plus, puis la rampe
    const k = s === KO - 1 ? G.R : s; if (s < KO - 1 && s >= G.nb) { for (let j = 0; j < 11; j++) w(0); continue; }
    const e = G.opos[k]; let q = e, tm = 0, tc = 0, te = 0; if (e < 0) for (let j = 0; j < NJ; j++) if (G.porte[j] === k || G.perche[j] === k) { q = G.pos[j]; if (j === p) tm = 1; else if (j === m) tc = 1; else te = 1; }
    rel(q); w(D(q)); w(e >= 0 ? 1 : 0); w(G.verrou[k] === eq ? 1 : 0); w(G.verrou[k] && G.verrou[k] !== eq ? 1 : 0); w(tm); w(tc); w(te); w(G.dedans[q]); w(k === G.R ? (e >= 0 && G.loin(e) ? 1 : 0) : G.ouv.includes(q) ? 1 : 0);
  }
  for (let j = 0; j < KJ; j++) { if (j >= G.no) { for (let q = 0; q < 5; q++) w(0); continue; } const e = G.ouv[j], k = G.objCase[e]; rel(e); w(D(e)); w(k >= 0 && k !== G.R && G.verrou[k] === 1 ? 1 : 0); w(k >= 0 && k !== G.R && G.verrou[k] !== 1 ? 1 : 0); }
  w(x / 15); w(y / 12); w(G.dedans[c]); w(G.porte[p] >= 0 ? 1 : 0); w(G.perche[p] >= 0 ? 1 : 0); w(p & 1); w(G.rampeSure() ? 1 : 0); w(G.opos[G.R] === c ? 1 : 0);
  rel(G.pos[m]); w(G.dedans[G.pos[m]]); w(G.porte[m] >= 0 ? 1 : 0); w(D(G.pos[m]));
  for (let q = 0; q < NS; q++) { const a = (p < NH ? NH : 0) + q; rel(G.pos[a]); w(G.dedans[G.pos[a]]); w(G.perche[a] >= 0 ? 1 : 0); w(G.porte[a] >= 0 ? 1 : 0); w(G.voit(c, G.pos[a]) ? 1 : 0); w(D(G.pos[a])); }
  const r = G.prepa - G.t; w(r > 0 ? 1 : 0); w(Math.max(0, r) / 44); w(r > 0 && r < 10 ? 1 : 0); w(r <= 0 ? (G.t - G.prepa) / G.chasse : 0); w(1);
  return o;
}
const objet = (G, s) => s === KO - 1 ? G.R : s < G.nb ? s : -1;
function manoeuvre(G, p, a) {
  if (a < 5) return a; if (a < 10) { const k = objet(G, a - 5); return k < 0 ? 0 : prendre(G, p, k); }
  if (p >= NH) return a === 10 ? poursuivre(G, p) : a === 11 ? parRampe(G, p) : a === 12 ? parSurf(G, p) : a === 13 ? degager(G, p) : a === 14 ? poser(G, p) : verrouiller(G, p, G.R);
  if (a < 15) { const k = objet(G, a - 10); return k < 0 ? 0 : G.porte[p] >= 0 ? poser(G, p) : verrouiller(G, p, k); }
  if (a < 18) return a - 15 < G.no ? boucher(G, p, a - 15) : 0;
  return a === 18 ? rentrer(G, p) : a === 19 ? poserDedans(G, p) : a === 20 ? poser(G, p) : fuir(G, p);
}
class Reseau {
  constructor(no, na, nh = 64) { this.no = no; this.na = na; this.nh = nh; this.n = (no + 1) * nh + (nh + 1) * nh + (nh + 1) * (na + 1); this.w = new Float32Array(this.n); this.h1 = new Float32Array(nh); this.h2 = new Float32Array(nh); this.out = new Float32Array(na + 1); }
  init(rnd) { let k = 0; const g = () => Math.sqrt(-2 * Math.log(1 - rnd())) * Math.cos(6.283185 * rnd()), bloc = (i, o, s) => { for (let a = 0; a < o; a++) { for (let b = 0; b < i; b++) this.w[k++] = g() * s / Math.sqrt(i); this.w[k++] = 0; } }; bloc(this.no, this.nh, 1.2); bloc(this.nh, this.nh, 1.2); bloc(this.nh, this.na + 1, .05); return this; }
  passe(x, d = 0) { // x : observation à partir de d
    const { w, no, nh, na, h1, h2, out } = this; let k = 0;
    for (let a = 0; a < nh; a++) { let s = 0; for (let b = 0; b < no; b++) s += w[k + b] * x[d + b]; k += no; h1[a] = Math.tanh(s + w[k++]); }
    for (let a = 0; a < nh; a++) { let s = 0; for (let b = 0; b < nh; b++) s += w[k + b] * h1[b]; k += nh; h2[a] = Math.tanh(s + w[k++]); }
    for (let a = 0; a <= na; a++) { let s = 0; for (let b = 0; b < nh; b++) s += w[k + b] * h2[b]; k += nh; out[a] = s + w[k++]; }
    return out;
  }
  probas(pr) { const { out, na } = this; let m = -1e9, s = 0; for (let a = 0; a < na; a++) if (out[a] > m) m = out[a]; for (let a = 0; a < na; a++) s += pr[a] = Math.exp(out[a] - m); for (let a = 0; a < na; a++) pr[a] /= s; return pr; }
}
const tirage = (pr, n, u) => { for (let a = 0; a < n; a++) if ((u -= pr[a]) < 0) return a; return n - 1; };
// Un camp piloté par un réseau. Chaque décision est gardée trois tours, ou moins si elle est finie.
class CampAppris {
  constructor(net, rnd) { this.net = net; this.rnd = rnd; this.o = new Float32Array(NOBS); this.pr = new Float32Array(24); this.debut(); }
  debut() { this.a = new Int8Array(NJ).fill(-1); this.g = new Int8Array(NJ); }
  agir(G, p) {
    let b = -1; if (this.a[p] >= 0 && this.g[p] > 0) { b = manoeuvre(G, p, this.a[p]); this.g[p]--; if (b === 0) b = -1; }
    if (b < 0) { this.net.passe(observer(G, p, this.o)); this.net.probas(this.pr); this.a[p] = tirage(this.pr, this.net.na, this.rnd()); this.g[p] = GARDE - 1; b = manoeuvre(G, p, this.a[p]); }
    return b;
  }
}
