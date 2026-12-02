/* ===== Ce qu'un agent sait : seulement ce qu'il a vu, ou ce qu'un voisin lui a dit ===== */
class Memoire {
  constructor(M) { const N = M.N; this.M = M; const z = v => [...Array(N)].map(() => new Float64Array(K).fill(v)); this.niv = z(70); this.vu = z(-1); this.deb = z(-1); this.nDeb = z(0); this.imp = z(-1); this.impT = z(-1); this.don = z(-1); this.cible = [...Array(N)].map(() => new Int8Array(N).fill(-1)); this.cibleT = [...Array(N)].map(() => new Float64Array(N).fill(-1e9)); this.nv = z(0); this.surprises = new Float64Array(N); }
  percevoir() {
    const M = this.M, t = M.t, N = M.N;
    for (let i = 0; i < N; i++) { if (!M.vivant[i]) continue; const k = M.surplace[i]; this.cible[i][i] = M.but[i]; this.cibleT[i][i] = t; if (k < 0) continue;
      if (this.vu[i][k] < 0 || t - this.vu[i][k] > 30) { const p = this.prevu(i, k); if (p - M.niv[k] > 15) this.surprises[i]++; }
      this.niv[i][k] = M.niv[k]; this.vu[i][k] = t; this.nv[i][k] = M.nb[k];
      const o = M.dep[k]; this.nDeb[i][k] = Math.min(40, this.nDeb[i][k] + 1); this.deb[i][k] = this.deb[i][k] < 0 ? o : this.deb[i][k] + (o - this.deb[i][k]) / this.nDeb[i][k]; // rythme : moyenne des observations récentes
      this.don[i][k] = M.don[i][k]; if (M.niv[k] <= 0) { this.imp[i][k] = M.poids[k]; this.impT[i][k] = t; } } // l'importance ne s'apprend qu'en voyant un manque
    for (let i = 0; i < N; i++) if (M.vivant[i]) for (let j = i + 1; j < N; j++) { if (!M.vivant[j]) continue; const dx = M.ax[i] - M.ax[j], dy = M.ay[i] - M.ay[j]; if (dx * dx + dy * dy > PORTEE * PORTEE) continue;
      for (let k = 0; k < K; k++) { const a = this.vu[i][k], b = this.vu[j][k]; if (a !== b) { const [s, d] = a > b ? [i, j] : [j, i]; this.niv[d][k] = this.niv[s][k]; this.vu[d][k] = this.vu[s][k]; this.nv[d][k] = this.nv[s][k]; if (this.deb[s][k] >= 0) this.deb[d][k] = this.deb[d][k] < 0 ? this.deb[s][k] : .5 * (this.deb[d][k] + this.deb[s][k]); } if (this.impT[i][k] > this.impT[j][k]) { this.imp[j][k] = this.imp[i][k]; this.impT[j][k] = this.impT[i][k]; } else if (this.impT[j][k] > this.impT[i][k]) { this.imp[i][k] = this.imp[j][k]; this.impT[i][k] = this.impT[j][k]; } }
      const ci = this.cible[i], cj = this.cible[j], ti = this.cibleT[i], tj = this.cibleT[j]; for (let q = 0; q < N; q++) if (ti[q] > tj[q]) { tj[q] = ti[q]; cj[q] = ci[q]; } else if (tj[q] > ti[q]) { ti[q] = tj[q]; ci[q] = cj[q]; } }
  }
  // Niveau attendu maintenant, d'après le dernier niveau connu et le rythme appris.
  prevu(i, k) { const v = this.vu[i][k]; if (v < 0) return 70; const r = this.deb[i][k] < 0 ? 1 : this.deb[i][k], n = Math.min(PLACES, this.nv[i][k]), d = this.M.t - v; return Math.max(0, Math.min(100, this.niv[i][k] + Math.min(d, 40) * .5 * n * .9 - r * d)); }
  equipe(i, k) { let n = 0; const c = this.cible[i], T = this.cibleT[i], t = this.M.t; for (let q = 0; q < c.length; q++) if (q !== i && c[q] === k && t - T[q] < 150) n++; return n; }
}
const REGLE = { plafond: 100, attente: .1, horizon: 120, inertie: 27, duree: 12, doue: 2, foule: .5 };
/* L'agent AMAS : priorité = attente + criticité apprise, plafonnée. */
class Colonie {
  constructor(M, opt = {}) { this.M = M; this.m = new Memoire(M); this.R = { ...REGLE, ...opt }; this.depuis = new Float64Array(M.N).fill(-1e9); this.opt = opt; }
  // Criticité apprise d'un besoin, entre 0 et le plafond.
  critique(i, k) {
    const R = this.R, M = this.M, m = this.m, vrai = this.opt.oracle; if (m.vu[i][k] < 0 && !vrai) return R.plafond;                       // l'inconnu est critique
    const r = vrai ? M.debit[k] : Math.max(.05, m.deb[i][k]), L = vrai ? M.niv[k] : m.prevu(i, k), w = vrai ? M.poids[k] : m.imp[i][k] < 0 ? 6 : m.imp[i][k], d = Math.hypot(M.site[k][0] - M.ax[i], M.site[k][1] - M.ay[i]) / VIT;
    const n = vrai ? this.vraiEquipe(i, k) : m.equipe(i, k), besoin = r / .9, couvert = n / Math.max(.5, besoin), urg = Math.max(0, Math.min(1, 1 - (L / r - d) / R.horizon)), don = vrai ? M.don[i][k] : m.don[i][k] < 0 ? 1.1 : m.don[i][k];
    const manque = Math.max(0, Math.min(1, 1.15 + .9 * urg - couvert)); return R.plafond * Math.min(1, (R.foule + (1 - R.foule) * urg) * (.35 + .65 * w / 6) * (R.foule + (1 - R.foule) * manque) * Math.pow(don / 1.4, R.doue) * (L > 97 ? .2 : 1));
  }
  vraiEquipe(i, k) { let n = 0; for (let q = 0; q < this.M.N; q++) if (q !== i && this.M.vivant[q] && this.M.but[q] === k) n++; return n; }
  priorite(i, k) { const v = this.m.vu[i][k]; return this.critique(i, k) + this.R.attente * (this.M.t - Math.max(0, v)); }
  tour() { const M = this.M, R = this.R; this.m.percevoir(); for (let i = 0; i < M.N; i++) { if (!M.vivant[i]) continue; const c = M.but[i]; if (c >= 0 && (M.surplace[i] < 0 || M.t - this.depuis[i] < R.duree)) { if (M.surplace[i] >= 0 && this.depuis[i] < 0) this.depuis[i] = M.t; if (M.surplace[i] < 0) continue; if (M.t - this.depuis[i] < R.duree) continue; }
      let b = -1, v = -1e9; for (let k = 0; k < K; k++) { const p = this.priorite(i, k) + (k === c ? R.inertie : 0); if (p > v) { v = p; b = k; } } if (b !== c) { M.but[i] = b; this.depuis[i] = -1; } else this.depuis[i] = M.t; } }
}
/* Seuils de réponse (Bonabeau, Theraulaz, Deneubourg, 1998), fixes ou renforcés par l'expérience */
class Seuils {
  constructor(M, opt = {}) { this.M = M; this.m = new Memoire(M); this.o = { quitte: .01, appr: 0, oubli: 0, th: .5, ec: .3, essais: 3, prevu: 1, ...opt }; this.th = [...Array(M.N)].map(() => Float64Array.from({ length: K }, () => Math.max(.02, this.o.th + this.o.ec * (2 * M.r() - 1)))); }
  tour() { const M = this.M, o = this.o, r = M.r; this.m.percevoir(); for (let i = 0; i < M.N; i++) { if (!M.vivant[i]) continue; const c = M.but[i];
      if (o.appr) for (let k = 0; k < K; k++) this.th[i][k] = Math.max(.02, Math.min(1, this.th[i][k] + (M.surplace[i] === k ? -o.appr : o.oubli)));
      if (c >= 0) { if (M.surplace[i] >= 0 && r() < o.quitte) M.but[i] = -1; else continue; }
      for (let q = 0; q < o.essais && M.but[i] < 0; q++) { const k = r() * K | 0, s = 1 - (o.prevu ? this.m.prevu(i, k) : this.m.niv[i][k]) / 100, p = s * s / (s * s + this.th[i][k] ** 2); if (r() < p) M.but[i] = k; } } }
}
