/* ===== Cuisiniers appris : observation et petit réseau ===== */
const NOBS = 97;
function observer(G, geo, p, o) {
  const c = G.c, L = c.L, q = 1 - p, s = G.pos[p] * 4 + G.or[p], D = geo.d.get(s), x = G.pos[p] % L, y = G.pos[p] / L | 0; let i = 0; const w = v => { o[i++] = v; }, un = (k, n) => { for (let j = 0; j < n; j++) o[i++] = j === k ? 1 : 0; }, rel = f => { w((f % L - x) / 4); w(((f / L | 0) - y) / 4); };
  un(G.or[p], 4); un(G.tient[p], 4); rel(G.pos[q]); un(G.or[q], 4); un(G.tient[q], 4); for (let d = 0; d < 4; d++) { const e = G.pos[p] + c.dd[d]; w(c.t[e] === ' ' && e !== G.pos[q] ? 1 : 0); }
  const f = G.devant(p), k = c.t[f]; un(f === G.pos[q] ? 7 : k === 'X' ? (G.obj[f] ? 1 : 0) : k === 'O' ? 2 : k === 'D' ? 3 : k === 'P' ? 4 : k === 'S' ? 5 : 6, 8);
  const pres = F => { let m = LOIN, b = -1, bs = -1; for (const e of F) for (const u of geo.face.get(e) || []) if (D[u] < m) { m = D[u]; b = e; bs = u; } return [m, b, bs]; };
  const dir = bs => { let m = LOIN, a = -1; if (bs >= 0 && bs !== s) for (let u = 0; u < 4; u++) { const e = geo.suiv(s, u), d = geo.d.get(e)[bs]; if (e !== s && d < m) { m = d; a = u; } } un(a, 4); };
  const cible = (F, dr) => { const [m, b, bs] = pres(F); if (b < 0) { w(0); w(0); w(2); if (dr) un(-1, 4); } else { rel(b); w(m / 8); if (dr) dir(bs); } };
  cible(c.O, 1); cible(c.D, 1); cible(c.S, 1); for (let t = 1; t < 4; t++) { const F = c.X.filter(e => G.obj[e] === t); w(F.length ? 1 : 0); cible(F, 0); } cible(c.X.filter(e => !G.obj[e]), 0);
  for (let j = 0; j < 2; j++) { const e = c.pots[j]; if (e === undefined) { for (let z = 0; z < 8; z++) w(0); continue; } cible([e], 0); un(G.tic[e] >= 0 ? 3 : G.nb[e], 4); w(G.tic[e] >= 0 ? (CUISSON - G.tic[e]) / CUISSON : 1); }
  w(G.t / DUREE); w(p); w(1); while (i < NOBS) w(0); return o;
}
class Reseau {
  constructor(nh = 64, no = NOBS, na = 6) { this.no = no; this.na = na; this.nh = nh; this.n = (no + 1) * nh + (nh + 1) * nh + (nh + 1) * (na + 1); this.w = new Float32Array(this.n); this.h1 = new Float32Array(nh); this.h2 = new Float32Array(nh); this.out = new Float32Array(na + 1); }
  init(rnd) { let k = 0; const g = () => Math.sqrt(-2 * Math.log(1 - rnd())) * Math.cos(6.283185 * rnd()), bloc = (i, o, s) => { for (let a = 0; a < o; a++) { for (let b = 0; b < i; b++) this.w[k++] = g() * s / Math.sqrt(i); this.w[k++] = 0; } }; bloc(this.no, this.nh, 1.2); bloc(this.nh, this.nh, 1.2); bloc(this.nh, this.na + 1, .05); return this; }
  passe(x) { const { w, no, nh, na, h1, h2, out } = this; let k = 0;
    for (let a = 0; a < nh; a++) { let s = 0; for (let b = 0; b < no; b++) s += w[k + b] * x[b]; k += no; h1[a] = Math.tanh(s + w[k++]); }
    for (let a = 0; a < nh; a++) { let s = 0; for (let b = 0; b < nh; b++) s += w[k + b] * h1[b]; k += nh; h2[a] = Math.tanh(s + w[k++]); }
    for (let a = 0; a <= na; a++) { let s = 0; for (let b = 0; b < nh; b++) s += w[k + b] * h2[b]; k += nh; out[a] = s + w[k++]; } return out; }
  probas(pr) { const { out, na } = this; let m = -1e9, s = 0; for (let a = 0; a < na; a++) if (out[a] > m) m = out[a]; for (let a = 0; a < na; a++) s += pr[a] = Math.exp(out[a] - m); for (let a = 0; a < na; a++) pr[a] /= s; return pr; }
}
const tirage = (pr, n, u) => { for (let a = 0; a < n; a++) if ((u -= pr[a]) < 0) return a; return n - 1; };
class CuisinierAppris { constructor(net, geo, rnd) { this.net = net; this.geo = geo; this.rnd = rnd; this.o = new Float32Array(NOBS); this.pr = new Float32Array(8); } debut() {} agir(G, p) { this.net.passe(observer(G, this.geo, p, this.o)); return tirage(this.net.probas(this.pr), 6, this.rnd()); } }
