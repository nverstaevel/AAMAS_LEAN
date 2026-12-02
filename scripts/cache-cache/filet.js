/* ===== Le filet : une politique quelconque, surveillée par un plan de secours (théorème filet) ===== */
class CampFilet {
  constructor(libre) { this.libre = libre; }
  debut(G) { this.libre.debut(G); this.p = meilleurPlan(G, G.prepa); this.certifie = this.p.n <= G.prepa; this.corriges = 0; this.tours = 0; this.t = -1; }
  decider(G) { // les deux cacheurs à la fois
    const a = []; for (let h = 0; h < NH; h++) a.push(this.libre.agir(G, h));
    if (G.t >= G.prepa) return G.ferme() ? a.map((b, h) => b >= 1 && b <= 4 && G.dedans[G.pos[h] + DIR[b - 1]] && !G.opaque(G.pos[h] + DIR[b - 1]) && G.perche[h] < 0 ? b : 0) : a;
    const reste = G.prepa - G.t - 1, K = G.copie(); for (let h = 0; h < NH; h++) K.jouer(h, a[h]); this.tours++;
    const q = meilleurPlan(K, reste); if (q.n <= reste) { this.p = q; this.certifie = true; return a; }
    if (!this.certifie) return a; // aucune garantie possible : la politique joue seule
    this.corriges++; return [0, 1].map(h => agir(G, h, this.p.Q));
  }
  agir(G, h) { if (this.t !== G.t) { this.t = G.t; this.d = this.decider(G); } return this.d[h]; }
}
