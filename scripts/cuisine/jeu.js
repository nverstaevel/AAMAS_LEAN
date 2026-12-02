/* ===== Overcooked : les règles d'origine (Carroll et coll., 2019), réécrites et vérifiées coup par coup ===== */
// Sous licence MIT, d'après https://github.com/HumanCompatibleAI/overcooked_ai (ancienne dynamique : la cuisson démarre seule).
const CUISSON = 20, DUREE = 400, VALEUR = 20;
const NORD = 0, SUD = 1, EST = 2, OUEST = 3, RESTE = 4, AGIR = 5, DX = [0, 0, 1, -1], DY = [-1, 1, 0, 0], OPP = [1, 0, 3, 2];
const RIEN = 0, OIGNON = 1, ASSIETTE = 2, SOUPE = 3;
const CARTES = {
  cramped_room: ['Cuisine étroite', ['XXPXX', 'O  2O', 'X1  X', 'XDXSX']],
  asymmetric_advantages: ['Avantages asymétriques', ['XXXXXXXXX', 'O XSXOX S', 'X   P 1 X', 'X2  P   X', 'XXXDXDXXX']],
  coordination_ring: ['Anneau', ['XXXPX', 'X 1 P', 'D2X X', 'O   X', 'XOSXX']],
  forced_coordination: ['Coordination forcée', ['XXXPX', 'O X1P', 'O2X X', 'D X X', 'XXXSX']],
  counter_circuit: ['Comptoir central', ['XXXPPXXX', 'X  2   X', 'D XXXX S', 'X  1   X', 'XXXOOXXX']],
};
class Carte {
  constructor(nom) {
    const g = CARTES[nom][1]; this.nom = nom; this.H = g.length; this.L = g[0].length; this.n = this.H * this.L; this.t = []; this.depart = [0, 0];
    g.forEach((l, y) => [...l].forEach((c, x) => { if (c === '1' || c === '2') { this.depart[+c - 1] = y * this.L + x; c = ' '; } this.t.push(c); }));
    const de = c => this.t.map((v, i) => v === c ? i : -1).filter(i => i >= 0); this.pots = de('P'); this.O = de('O'); this.D = de('D'); this.S = de('S'); this.X = de('X'); this.V = de(' ');
    this.dd = [-this.L, this.L, 1, -1];
  }
}
class Cuisine {
  constructor(c) { this.c = c; this.pos = c.depart.slice(); this.or = [0, 0]; this.tient = [0, 0]; this.obj = new Uint8Array(c.n); this.nb = new Uint8Array(c.n); this.tic = new Int8Array(c.n).fill(-1); this.t = 0; this.score = 0; this.ev = [0, 0]; this.ne = new Int16Array(c.n); this.neM = [0, 0]; }
  copie() { const q = Object.create(Cuisine.prototype); q.c = this.c; q.pos = this.pos.slice(); q.or = this.or.slice(); q.tient = this.tient.slice(); q.obj = this.obj.slice(); q.nb = this.nb.slice(); q.tic = this.tic.slice(); q.ne = this.ne.slice(); q.neM = this.neM.slice(); q.t = this.t; q.score = this.score; q.ev = [0, 0]; return q; }
  devant(p) { return this.pos[p] + this.c.dd[this.or[p]]; }
  pret(f) { return this.tic[f] >= CUISSON; }
  // Une action ; rend un code d'événement : 1 oignon posé en marmite, 2 assiette prise, 3 soupe prise, 4 soupe servie, 5 autre échange
  interagir(p) {
    const f = this.devant(p), k = this.c.t[f], h = this.tient[p];
    if (k === 'X') { if (h && !this.obj[f]) { this.obj[f] = h; this.tient[p] = 0; this.ne[f] = this.neM[p]; return 5; } if (!h && this.obj[f]) { this.tient[p] = this.obj[f]; this.obj[f] = 0; this.neM[p] = this.ne[f]; return 5; } }
    else if (k === 'O') { if (!h) { this.tient[p] = OIGNON; return 5; } }
    else if (k === 'D') { if (!h) { this.tient[p] = ASSIETTE; return 2; } }
    else if (k === 'P') { if (h === ASSIETTE && this.pret(f)) { this.nb[f] = 0; this.tic[f] = -1; this.tient[p] = SOUPE; this.neM[p] = this.ne[f]; this.ne[f] = this.t; return 3; } if (h === OIGNON && this.tic[f] < 0 && this.nb[f] < 3) { this.nb[f]++; this.tient[p] = 0; return 1; } }
    else if (k === 'S' && h === SOUPE) { this.tient[p] = 0; this.score += VALEUR; return 4; }
    return 0;
  }
  tour(a0, a1) {
    const a = [a0, a1], c = this.c; this.ev[0] = a0 === AGIR ? this.interagir(0) : 0; this.ev[1] = a1 === AGIR ? this.interagir(1) : 0;
    const n = [0, 0]; for (let p = 0; p < 2; p++) { n[p] = this.pos[p]; if (a[p] < 4) { const q = this.pos[p] + c.dd[a[p]]; if (c.t[q] === ' ') n[p] = q; this.or[p] = a[p]; } }
    if (!(n[0] === n[1] || (n[0] === this.pos[1] && n[1] === this.pos[0]))) { this.pos[0] = n[0]; this.pos[1] = n[1]; }
    for (const f of c.pots) { if (this.tic[f] < 0 && this.nb[f] === 3) this.tic[f] = 0; if (this.tic[f] >= 0 && this.tic[f] < CUISSON) this.tic[f]++; }
    this.t++; return this.ev;
  }
  cle() { return this.pos.join() + '|' + this.or.join() + '|' + this.tient.join() + '|' + this.c.X.map(f => this.obj[f]).join('') + '|' + this.c.pots.map(f => this.nb[f] + ':' + this.tic[f]).join(',') + '|' + this.score; }
}
function alea(seed) { let a = seed >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
