/* ===== La colonie : des besoins dont l'importance et le rythme sont cachés ===== */
function alea(seed) { let a = seed >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const K = 5, LX = 100, LY = 64, VIT = 1.5, PORTEE = 9, PLACES = 8;
class Monde {
  constructor(graine, opt = {}) {
    const r = this.r = alea(graine); this.opt = opt; this.N = opt.N || 24; this.t = 0; this.gauss = () => Math.sqrt(-2 * Math.log(1 - r())) * Math.cos(6.283185 * r());
    const a0 = r() * 6.28; this.site = [...Array(K).keys()].map(k => { const a = a0 + k * 6.283 / K + (r() - .5) * .5, d = .62 + .33 * r(); return [LX / 2 + Math.cos(a) * d * 44, LY / 2 + Math.sin(a) * d * 27]; });
    this.poids = [...Array(K)].map(() => 1 + Math.floor(r() * 6)); this.charge = opt.charge || .8; this.plein = opt.reserve || 100; this.places = opt.places || PLACES; this.niv = new Float64Array(K).fill(opt.reserve || 70); this.debit = new Float64Array(K); this.saison();
    this.ax = new Float64Array(this.N); this.ay = new Float64Array(this.N); this.vivant = new Uint8Array(this.N).fill(1); this.but = new Int8Array(this.N).fill(-1); this.surplace = new Int8Array(this.N).fill(-1);
    this.don = [...Array(this.N)].map(() => Float64Array.from({ length: K }, () => Math.min(2.2, Math.max(.25, Math.exp(this.gauss() * .55 - .1))))); // habileté cachée de chacun pour chaque tâche
    for (let i = 0; i < this.N; i++) { this.ax[i] = LX / 2 + this.gauss() * 4; this.ay[i] = LY / 2 + this.gauss() * 4; }
    this.mal = 0; this.malT = 0; this.manque = new Float64Array(K); this.nb = new Int32Array(K); this.dep = new Float64Array(K);
  }
  // Les rythmes changent avec les saisons : une part du travail total, répartie autrement.
  saison() { const r = this.r, q = [...Array(K)].map(() => .25 + r() * r() * 3), s = q.reduce((a, b) => a + b, 0); for (let k = 0; k < K; k++) this.debit[k] = this.charge * this.N * .62 * q[k] / s; if (this.opt.dormeur) { const z = this.reveil === undefined ? (this.reveil = 0, this.dormeur = r() * K | 0) : this.dormeur; this.debit[z] = this.t < 2000 ? 0 : this.charge * this.N * .25; } this.prochaine = this.t + 900 + r() * 900; this.nSaison = (this.nSaison || 0) + 1; }
  pas() { // un tour, une fois les buts choisis
    this.t++; if (this.t >= this.prochaine && !this.opt.fixe) this.saison(); if (this.opt.dormeur && this.t === 2000) this.debit[this.dormeur] = this.charge * this.N * .25; const P = new Float64Array(K); this.nb.fill(0);
    for (let i = 0; i < this.N; i++) { if (!this.vivant[i]) continue; const k = this.but[i]; this.surplace[i] = -1; if (k < 0) continue; const dx = this.site[k][0] - this.ax[i], dy = this.site[k][1] - this.ay[i], d = Math.hypot(dx, dy); if (d > 2.5) { this.ax[i] += dx / d * VIT; this.ay[i] += dy / d * VIT; } else { this.surplace[i] = k; if (this.nb[k]++ < this.places) P[k] += this.don[i][k]; } }
    this.mal = 0; for (let k = 0; k < K; k++) { this.dep[k] = Math.max(0, this.debit[k] * (1 + .25 * this.gauss())); this.niv[k] = Math.min(this.plein, this.niv[k] + P[k] - this.dep[k]); if (this.niv[k] <= 0) { this.niv[k] = 0; this.mal += this.poids[k]; this.manque[k]++; } }
    this.malT += this.mal; return this.mal;
  }
  // Le préjudice : part des dégâts possibles réellement subis, en %.
  prejudice() { return 100 * this.malT / this.t / this.poids.reduce((a, b) => a + b, 0); }
}
