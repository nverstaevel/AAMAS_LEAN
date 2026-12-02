/* ===== Une cuisine à N cuisiniers : les gestes d'Overcooked, des cartes extensibles, et des chocs réglés deux à deux ===== */
const CUISSON = 20, DUREE = 400, VALEUR = 20, DX = [0, 0, 1, -1], DY = [-1, 1, 0, 0], RESTE = 4, AGIR = 5, RIEN = 0, OIGNON = 1, ASSIETTE = 2, SOUPE = 3, LOIN = 9999;
function alea(seed) { let a = seed >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
// M travées de quatre cases : deux couloirs d'une case de large, reliés par un passage entre deux îlots.
function plan(M) {
  const H = M === 1 ? ['OPXD'] : [], B = M === 1 ? ['XPXS'] : []; for (let i = 0; i < M && M > 1; i++) { H.push(i % 2 ? 'XPXD' : 'XOPX'); B.push(i % 2 ? 'XPOX' : 'XPXS'); }
  return ['X' + H.join('') + 'XX', 'X' + ' '.repeat(4 * M + 1) + 'X', 'X' + ' XXX'.repeat(M) + ' X', 'X' + ' '.repeat(4 * M + 1) + 'X', 'X' + B.join('') + 'XX'];
}
class Carte {
  constructor(g) { this.g = g; this.H = g.length; this.L = g[0].length; this.n = this.H * this.L; this.t = [...g.join('')]; const de = k => this.t.map((v, i) => v === k ? i : -1).filter(i => i >= 0); this.pots = de('P'); this.O = de('O'); this.D = de('D'); this.S = de('S'); this.X = de('X'); this.V = de(' '); this.dd = [-this.L, this.L, 1, -1];
    this.vois = new Map(this.V.map(v => [v, this.dd.map((d, u) => [v + d, u]).filter(([z]) => this.t[z] === ' ')])); this.dist = new Map(); for (const s of this.V) { const D = new Int16Array(this.n).fill(LOIN), q = [s]; D[s] = 0; for (let i = 0; i < q.length; i++) for (const [z] of this.vois.get(q[i])) if (D[z] === LOIN) { D[z] = D[q[i]] + 1; q.push(z); } this.dist.set(s, D); }
    this.abord = new Map(); for (let f = 0; f < this.n; f++) if (this.t[f] !== ' ') { const l = this.dd.map((d, u) => [f - d, u]).filter(([z]) => z >= 0 && z < this.n && this.t[z] === ' ' && z + this.dd[this.dd.indexOf(f - z)] === f); if (l.length) this.abord.set(f, l); } } // cases d'où l'on atteint un poste, et dans quelle direction
  // tours pour agir sur le poste f depuis la case p, tourné vers o
  temps(p, o, f) { let m = LOIN; for (const [z, u] of this.abord.get(f) || []) { const d = this.dist.get(p)[z], k = d + (d === 0 && o === u ? 0 : 1) + 1; if (k < m) m = k; } return m; }
}
class Cuisine {
  constructor(c, N, r) { this.c = c; this.N = N; const V = c.V.slice(); for (let i = V.length - 1; i > 0; i--) { const j = r() * (i + 1) | 0; [V[i], V[j]] = [V[j], V[i]]; } this.pos = V.slice(0, N); this.or = this.pos.map(() => r() * 4 | 0); this.tient = Array(N).fill(0); this.obj = new Uint8Array(c.n); this.nb = new Uint8Array(c.n); this.tic = new Int8Array(c.n).fill(-1); this.ne = new Int16Array(c.n); this.neM = new Int16Array(N); this.t = 0; this.score = 0; this.geste = 0; this.mort = new Uint8Array(N); }
  copie() { const q = Object.create(Cuisine.prototype); Object.assign(q, this); for (const k of ['pos', 'or', 'tient', 'obj', 'nb', 'tic', 'ne', 'neM', 'mort']) q[k] = this[k].slice(); return q; }
  utile(p, f = this.pos[p] + this.c.dd[this.or[p]]) { const k = this.c.t[f], h = this.tient[p]; return k === 'X' ? !!h !== !!this.obj[f] : k === 'O' || k === 'D' ? !h : k === 'P' ? (h === OIGNON && this.tic[f] < 0 && this.nb[f] < 3) || (h === ASSIETTE && this.tic[f] >= CUISSON) : k === 'S' && h === SOUPE; }
  interagir(p) { const f = this.pos[p] + this.c.dd[this.or[p]], k = this.c.t[f], h = this.tient[p]; if (!this.utile(p, f)) return;
    if (k === 'X') { if (h) { this.obj[f] = h; this.tient[p] = 0; this.ne[f] = this.neM[p]; } else { this.tient[p] = this.obj[f]; this.obj[f] = 0; this.neM[p] = this.ne[f]; } } else if (k === 'O') this.tient[p] = OIGNON; else if (k === 'D') this.tient[p] = ASSIETTE;
    else if (k === 'P') { if (h === OIGNON) { this.nb[f]++; this.tient[p] = 0; if (this.nb[f] === 3) this.tic[f] = 0; } else { this.nb[f] = 0; this.tic[f] = -1; this.tient[p] = SOUPE; this.neM[p] = this.ne[f]; this.ne[f] = this.t; } } else { this.tient[p] = 0; this.score += VALEUR; } }
  tour(a) { const { c, N } = this, v = Array(N); for (let p = 0; p < N; p++) { if (this.mort[p]) { v[p] = this.pos[p]; continue; } if (a[p] === AGIR) this.interagir(p); v[p] = this.pos[p]; if (a[p] < 4) { const z = this.pos[p] + c.dd[a[p]]; if (c.t[z] === ' ') v[p] = z; this.or[p] = a[p]; } }
    // Les chocs : on annule un pas vers une case disputée, occupée par quelqu'un qui reste, ou un échange de places.
    const occ = new Map(this.pos.map((z, p) => [z, p])); for (let ch = true; ch;) { ch = false; const vers = new Map(); for (let p = 0; p < N; p++) vers.set(v[p], (vers.get(v[p]) || 0) + 1); for (let p = 0; p < N; p++) if (v[p] !== this.pos[p]) { const q = occ.get(v[p]); if (vers.get(v[p]) > 1 || (q !== undefined && q !== p && (v[q] === v[p] || v[q] === this.pos[p]))) { v[p] = this.pos[p]; ch = true; this.geste++; } } } this.pos = v;
    for (const f of c.pots) if (this.tic[f] >= 0 && this.tic[f] < CUISSON) this.tic[f]++; this.t++; }
}
/* ===== Ce qu'il y a à faire, et sa criticité : l'attente de la commande, comme dans la cuisine à deux ===== */
const MARGE = { soupe: 1, suite: 7, patience: 8 };
function besoins(G) { const B = []; for (const p of G.c.pots) { const t = G.tic[p], age = 1 + G.t - G.ne[p]; if (t < 0) for (let k = G.nb[p]; k < 3; k++) B.push({ o: OIGNON, p, age, delai: 0 }); else { B.push({ o: ASSIETTE, p, age, delai: CUISSON - t }); for (let k = 0; k < 3; k++) B.push({ o: OIGNON, p, age: 1, delai: CUISSON - t + 2, suite: 1 }); } } return B; }
// Temps pour qu'un cuisinier satisfasse un besoin, et le premier poste où aller.
function aide(G, a, b, sources) { const c = G.c, p = G.pos[a], o = G.or[a], h = G.tient[a]; if (h === b.o) return [c.temps(p, o, b.p), b.p]; let m = LOIN, q = -1; const S = sources[b.o]; if (h === RIEN) { for (const f of S) { const t = c.temps(p, o, f); if (t >= m) continue; const [z] = c.abord.get(f)[0], k = t + c.temps(z, -1, b.p); if (k < m) { m = k; q = f; } } return [m, q]; } return [LOIN, -1]; }
module.exports = { CUISSON, DUREE, VALEUR, RESTE, AGIR, RIEN, OIGNON, ASSIETTE, SOUPE, LOIN, MARGE, alea, plan, Carte, Cuisine, besoins, aide };
