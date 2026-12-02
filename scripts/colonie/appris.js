/* ===== Une criticité apprise par renforcement : un petit réseau note chaque besoin ===== */
const NF = 11, NE = 2 * NF, NH = 32;
class Note { // entrées -> 32 -> 32 -> note
  constructor(no = NE) { this.no = no; this.n = (no + 1) * NH + (NH + 1) * NH + NH + 1; this.w = new Float32Array(this.n); this.a = new Float32Array(NH); this.b = new Float32Array(NH); }
  init(r, e) { let k = 0; const g = () => Math.sqrt(-2 * Math.log(1 - r())) * Math.cos(6.283185 * r()); for (let i = 0; i < NH; i++) { for (let j = 0; j < this.no; j++) this.w[k++] = g() * 1.2 / Math.sqrt(this.no); this.w[k++] = 0; } for (let i = 0; i < NH; i++) { for (let j = 0; j < NH; j++) this.w[k++] = g() * 1.2 / Math.sqrt(NH); this.w[k++] = 0; } for (let j = 0; j < NH; j++) this.w[k++] = g() * e; this.w[k] = 0; return this; }
  passe(x, d) { const { w, no, a, b } = this; let k = 0; for (let i = 0; i < NH; i++) { let s = 0; for (let j = 0; j < no; j++) s += w[k + j] * x[d + j]; k += no; a[i] = Math.tanh(s + w[k++]); } for (let i = 0; i < NH; i++) { let s = 0; for (let j = 0; j < NH; j++) s += w[k + j] * a[j]; k += NH; b[i] = Math.tanh(s + w[k++]); } let s = 0; for (let j = 0; j < NH; j++) s += w[k + j] * b[j]; return s + w[k + NH]; }
}
function traits(C, i, o) { // ce que l'agent i sait de chaque besoin, puis la moyenne sur les besoins
  const M = C.M, m = C.m, mo = new Float32Array(NF); for (let k = 0; k < K; k++) { const d = k * NE, v = m.vu[i][k], r = m.deb[i][k], w = m.imp[i][k], s = m.don[i][k], q = m.equipe(i, k), F = [m.prevu(i, k) / 100, v < 0 ? 2 : Math.min(2, (M.t - v) / 200), r < 0 ? .5 : Math.min(2, r / 4), r < 0 ? 1 : 0, w < 0 ? 0 : w / 6, w < 0 ? 1 : 0, s < 0 ? .6 : s / 2, s < 0 ? 1 : 0, Math.hypot(M.site[k][0] - M.ax[i], M.site[k][1] - M.ay[i]) / 50, (q - (r < 0 ? 3 : r / .9)) / 5, M.but[i] === k ? 1 : 0]; for (let f = 0; f < NF; f++) { o[d + f] = F[f]; mo[f] += F[f] / K; } }
  for (let k = 0; k < K; k++) for (let f = 0; f < NF; f++) o[k * NE + NF + f] = mo[f]; return o;
}
class ColonieApprise extends Colonie {
  constructor(M, net, opt = {}) { super(M, opt); this.net = net; this.o = new Float32Array(NE * K); this.filet = opt.filet || 0; }
  tour() { const M = this.M; this.m.percevoir(); for (let i = 0; i < M.N; i++) { if (!M.vivant[i]) continue; const c = M.but[i]; if (c >= 0) { if (M.surplace[i] < 0) continue; if (this.depuis[i] < 0) this.depuis[i] = M.t; if (M.t - this.depuis[i] < this.R.duree) continue; } const b = this.choisit(i); if (b !== c) { M.but[i] = b; this.depuis[i] = -1; } else this.depuis[i] = M.t; } }
  // Sous filet : la note du réseau, ramenée entre 0 et le plafond, plus la part d'attente.
  choisit(i) { traits(this, i, this.o); let b = 0, v = -1e9, mi = 1e9; const z = []; for (let k = 0; k < K; k++) { z.push(this.net.passe(this.o, k * NE)); mi = Math.min(mi, z[k]); } for (let k = 0; k < K; k++) { const p = this.filet ? Math.min(this.R.plafond, (z[k] - mi) * 12) + this.R.attente * (this.M.t - Math.max(0, this.m.vu[i][k])) : z[k]; if (p > v) { v = p; b = k; } } return b; }
}
