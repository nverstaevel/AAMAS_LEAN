/* ===== Cache-cache en 2D : les règles (modèle AMAS/CacheCache.lean) ===== */
function alea(seed) { let a = seed >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const LARG = 15, HAUT = 12, NC = LARG * HAUT, DIR = [1, -1, LARG, -LARG], SENS = [0, 1, 2, 3];
const NH = 2, NS = 2, NJ = NH + NS, PREPA = 44, CHASSE = 40;
const FILE = new Int16Array(NC);
/* Actions de base : 0 rester, 1-4 avancer, 5-8 prendre ou poser dans une direction, 9-12 verrouiller. */
class Partie {
  constructor(rnd, opt = {}) {
    const no = opt.ouvertures || 2, nb = opt.caisses || 3; this.prepa = opt.prepa || PREPA; this.chasse = opt.chasse ?? CHASSE; this.no = no; this.nb = nb; this.R = nb;
    for (;;) { if (this.tirer(rnd, no, nb)) break; }
    this.t = 0; this.vus = 0; this.vu = false;
  }
  tirer(rnd, no, nb) {
    const E = n => rnd() * n | 0, mur = this.mur = new Uint8Array(NC), ded = this.dedans = new Uint8Array(NC);
    for (let c = 0; c < NC; c++) { const x = c % LARG, y = c / LARG | 0; if (!x || !y || x === LARG - 1 || y === HAUT - 1) mur[c] = 1; }
    const w = 3 + E(2), h = 2 + E(2), x0 = 3 + E(LARG - w - 5), y0 = 3 + E(HAUT - h - 5), bords = [];
    for (let y = y0 - 1; y <= y0 + h; y++) for (let x = x0 - 1; x <= x0 + w; x++) { const c = y * LARG + x, ix = x >= x0 && x < x0 + w, iy = y >= y0 && y < y0 + h; if (ix && iy) ded[c] = 1; else { mur[c] = 1; if (ix || iy) bords.push(c); } }
    const O = []; let g = 0; while (O.length < no && g++ < 99) { const c = bords[E(bords.length)]; if (O.every(o => Math.abs(o % LARG - c % LARG) + Math.abs((o / LARG | 0) - (c / LARG | 0)) > 2)) O.push(c); }
    if (O.length < no) return false;
    this.ouv = O; for (const o of O) mur[o] = 0;
    this.int = O.map(o => o + DIR.find(d => ded[o + d]));   // case intérieure en face de chaque ouverture
    this.ext = O.map((o, i) => 2 * o - this.int[i]);
    for (let k = 0; k < 5; k++) { const c = E(NC); if (!mur[c] && !ded[c] && !O.some(o => Math.abs(o % LARG - c % LARG) + Math.abs((o / LARG | 0) - (c / LARG | 0)) < 3)) mur[c] = 1; }
    const libre = []; for (let c = 0; c < NC; c++) if (!mur[c] && !ded[c] && !O.includes(c) && !this.ext.includes(c)) libre.push(c);
    for (let i = libre.length - 1; i > 0; i--) { const j = E(i + 1); [libre[i], libre[j]] = [libre[j], libre[i]]; }
    this.objCase = new Int16Array(NC).fill(-1); this.opos = []; this.verrou = [];
    for (let k = 0; k <= nb; k++) { const c = libre.pop(); this.opos.push(c); this.objCase[c] = k; this.verrou.push(0); }
    this.pos = []; this.porte = []; this.perche = [];
    for (let p = 0; p < NJ; p++) { this.pos.push(p < NH ? libre.pop() : 0); this.porte.push(-1); this.perche.push(-1); }
    const D = this.dist(this.pos[0], this.D0 = new Int16Array(NC)); // tout doit être accessible
    for (let c = 0; c < NC; c++) if (!this.opaque(c) && D[c] < 0) return false;
    for (let k = 0; k < nb; k++) if (!DIR.some(d => D[this.opos[k] + d] >= 0)) return false;
    // les chercheurs partent le plus loin possible de la pièce
    const DR = this.dist(this.int[0], new Int16Array(NC)); libre.sort((a, b) => DR[b] - DR[a]); for (let s = NH; s < NJ; s++) this.pos[s] = libre[s - NH];
    return true;
  }
  opaque(c) { const k = this.objCase[c]; return this.mur[c] === 1 || (k >= 0 && k !== this.R); }
  equipe(p) { return p < NH ? 1 : 2; }
  joueurEn(c, sauf) { for (let q = 0; q < NJ; q++) if (q !== sauf && this.pos[q] === c) return true; return false; }
  dist(src, D) { D.fill(-1); let a = 0, b = 0; if (typeof src === 'number') { D[src] = 0; FILE[b++] = src; } else for (const c of src) { D[c] = 0; FILE[b++] = c; } while (a < b) { const c = FILE[a++]; for (const d of DIR) { const e = c + d; if (D[e] < 0 && !this.opaque(e)) { D[e] = D[c] + 1; FILE[b++] = e; } } } return D; }
  met(k, c) { this.opos[k] = c; this.objCase[c] = k; }
  ote(k) { this.objCase[this.opos[k]] = -1; this.opos[k] = -1; }
  jouer(p, a) {
    if (a === 0 || (p >= NH && this.t < this.prepa)) return false;
    const i = a - 1 & 3, d = DIR[i], c = this.pos[p], e = c + d, eq = this.equipe(p), k = this.objCase[e], sur = this.perche[p];
    if (a <= 4) {
      if (!this.opaque(e)) { this.pos[p] = e; return true; }                       // marcher, ou surfer sur sa caisse
      if (sur < 0 && (this.opos[this.R] !== c || this.porte[p] >= 0)) return false; // il faut être en hauteur pour franchir
      if (sur < 0 && k >= 0 && (this.verrou[k] === 0 || this.verrou[k] === eq)) { this.ote(k); this.verrou[k] = 0; this.perche[p] = k; this.pos[p] = e; return true; } // monter sur une caisse libre
      const f = e + d; if (f < 0 || f >= NC || this.opaque(f)) return false;
      if (sur >= 0) { if (this.joueurEn(c, p) || this.objCase[c] >= 0) return false; this.met(sur, c); this.perche[p] = -1; }
      this.pos[p] = f; return true;                                               // sauter par-dessus
    }
    if (sur >= 0) { if (a > 8 || this.opaque(e) || this.joueurEn(c, p) || this.objCase[c] >= 0) return false; this.met(sur, c); this.perche[p] = -1; this.pos[p] = e; return true; } // descendre
    if (a <= 8) {
      if (this.porte[p] >= 0) { if (this.opaque(e) || k >= 0 || this.joueurEn(e, p)) return false; this.met(this.porte[p], e); this.porte[p] = -1; return true; }
      const o = k >= 0 ? k : this.objCase[c]; if (o < 0 || (this.verrou[o] && this.verrou[o] !== eq)) return false;
      this.ote(o); this.verrou[o] = 0; this.porte[p] = o; return true;
    }
    const o = k >= 0 ? k : this.objCase[c]; if (o < 0 || this.verrou[o]) return false; this.verrou[o] = eq; return true;
  }
  // Vue : toutes les cases touchées par le segment doivent être transparentes.
  voit(a, b) {
    let x = a % LARG, y = a / LARG | 0; const X = b % LARG, Y = b / LARG | 0, dx = Math.abs(X - x), dy = Math.abs(Y - y), sx = X > x ? 1 : -1, sy = Y > y ? 1 : -1; let e = dx - dy;
    if (this.opaque(a)) return false;
    while (x !== X || y !== Y) { if (e > 0) { x += sx; e -= 2 * dy; } else if (e < 0) { y += sy; e += 2 * dx; } else { if (this.opaque(y * LARG + x + sx) || this.opaque((y + sy) * LARG + x)) return false; x += sx; y += sy; e += 2 * dx - 2 * dy; } if (this.opaque(y * LARG + x)) return false; }
    return true;
  }
  vuNow() { for (let h = 0; h < NH; h++) for (let s = NH; s < NJ; s++) if (this.voit(this.pos[s], this.pos[h])) return true; return false; }
  // Un tour : les cacheurs jouent, puis les chercheurs. Rend -1 si un cacheur est vu, 1 sinon, 0 pendant la préparation.
  tour(acts) { for (let p = 0; p < NJ; p++) this.jouer(p, acts[p]); this.t++; if (this.t <= this.prepa) return 0; const v = this.vuNow(); if (v) { this.vus++; this.vu = true; } return v ? -1 : 1; }
  get fini() { return this.t >= this.prepa + this.chasse; }
  // --- Le fort : les conditions exactes du théorème ---
  bouchee(j) { const k = this.objCase[this.ouv[j]]; return k >= 0 && k !== this.R && this.verrou[k] === 1; }
  loin(r) { for (const d of DIR) for (const f of DIR) if (this.dedans[r + d + f] === 1) return false; return true; }
  rampeSure() { const r = this.opos[this.R]; if (r < 0) { for (let h = 0; h < NH; h++) if (this.porte[h] === this.R) return this.dedans[this.pos[h]] === 1; return false; } if (this.dedans[r]) return true; if (this.verrou[this.R] !== 1 || !this.loin(r)) return false; for (let k = 0; k < this.nb; k++) { const c = this.opos[k]; if (c < 0) return false; if (this.verrou[k] !== 1 && !this.dedans[c]) return false; } return true; }
  ferme() { for (let j = 0; j < this.no; j++) if (!this.bouchee(j)) return false; for (let h = 0; h < NH; h++) if (!this.dedans[this.pos[h]] || this.perche[h] >= 0) return false; for (let s = NH; s < NJ; s++) if (this.dedans[this.pos[s]] || this.perche[s] >= 0) return false; return this.rampeSure(); }
  copie() { const q = Object.create(Partie.prototype); Object.assign(q, this); q.objCase = this.objCase.slice(); q.opos = this.opos.slice(); q.verrou = this.verrou.slice(); q.pos = this.pos.slice(); q.porte = this.porte.slice(); q.perche = this.perche.slice(); return q; }
}

/* ===== Manœuvres : rendent une action de base. Les deux camps, appris ou non, s'en servent. ===== */
const DA = new Int16Array(NC);
const vers = (G, p, cibles) => { G.dist(cibles, DA); const c = G.pos[p], m = DA[c]; if (m <= 0) return 0; for (const i of SENS) if (DA[c + DIR[i]] === m - 1) return 1 + i; return 0; };
const cote = (a, b) => DIR.indexOf(b - a);
function atteindre(G, p, k) { // case d'où l'on peut saisir l'objet k
  const o = G.opos[k], c = G.pos[p]; if (o < 0) return 0; if (k === G.R) return c === o ? -1 : vers(G, p, o);
  if (cote(c, o) >= 0) return -1; const l = []; for (const d of DIR) if (!G.opaque(o + d)) l.push(o + d); return l.length ? vers(G, p, l) : 0;
}
const bras = (G, p, k) => { const i = cote(G.pos[p], G.opos[k]); if (i >= 0) return i; for (const j of SENS) if (G.objCase[G.pos[p] + DIR[j]] < 0) return j; return 0; };
function prendre(G, p, k) { if (G.porte[p] === k) return 0; if (G.porte[p] >= 0) return poser(G, p); const eq = G.equipe(p); if (G.opos[k] < 0 || (G.verrou[k] && G.verrou[k] !== eq)) return 0; const a = atteindre(G, p, k); return a < 0 ? 5 + bras(G, p, k) : a; }
function verrouiller(G, p, k) { if (G.opos[k] < 0 || G.verrou[k]) return 0; const a = atteindre(G, p, k); return a < 0 ? 9 + bras(G, p, k) : a; }
function poser(G, p) { if (G.porte[p] < 0) return 0; const c = G.pos[p]; for (const i of SENS) { const e = c + DIR[i]; if (!G.opaque(e) && G.objCase[e] < 0 && !G.ouv.includes(e) && !G.joueurEn(e, p)) return 5 + i; } return 0; }
function boucher(G, p, j) { // de l'intérieur
  const o = G.ouv[j], k = G.objCase[o]; if (k >= 0 && k !== G.R) { if (G.verrou[k]) return 0; return verrouiller(G, p, k); }
  if (G.porte[p] < 0 || G.porte[p] === G.R) return 0; const a = G.pos[p] === G.int[j] ? -1 : vers(G, p, G.int[j]); return a < 0 ? 5 + cote(G.int[j], o) : a;
}
function rentrer(G, p) { if (G.dedans[G.pos[p]]) return 0; const l = []; for (let c = 0; c < NC; c++) if (G.dedans[c] && !G.opaque(c)) l.push(c); return vers(G, p, l); }
function poserDedans(G, p) { if (G.porte[p] < 0) return 0; if (!G.dedans[G.pos[p]]) return rentrer(G, p); const c = G.pos[p]; for (const i of SENS) { const e = c + DIR[i]; if (G.dedans[e] && !G.opaque(e) && G.objCase[e] < 0 && !G.joueurEn(e, p)) return 5 + i; } for (const i of SENS) if (G.dedans[c + DIR[i]] && !G.opaque(c + DIR[i])) return 1 + i; return 0; }
const DF = new Int16Array(NC);
function fuir(G, p) { const S = []; for (let s = NH; s < NJ; s++) S.push(G.pos[s]); G.dist(S, DF); const c = G.pos[p]; let m = -1, a = 0; for (let i = -1; i < 4; i++) { const e = i < 0 ? c : c + DIR[i]; if (G.opaque(e)) continue; let v = 0; for (const s of S) if (G.voit(s, e)) v++; const q = (DF[e] < 0 ? 50 : DF[e]) - 12 * v; if (q > m || a === 0 && i < 0) { m = q; a = i + 1; } } return a; }
// Chercheurs
function poursuivre(G, p) { let m = 1e9, b = 0; for (let h = 0; h < NH; h++) { const a = vers(G, p, G.pos[h]), d = DA[G.pos[p]]; if (d >= 0 && d < m) { m = d; b = a; } } return b; }
function franchir(G, p, r, i) { const e = r + DIR[i], f = e + DIR[i]; return G.opaque(e) && f >= 0 && f < NC && G.dedans[f] === 1 && !G.opaque(f); }
function pied(G, sauf) { const l = []; for (let c = 0; c < NC; c++) if (!G.opaque(c) && !G.dedans[c] && (G.objCase[c] < 0 || c === sauf) && SENS.some(i => franchir(G, 0, c, i))) l.push(c); return l; } // au pied du fort
function parRampe(G, p) { // amener la rampe au pied du fort, monter, sauter
  if (G.dedans[G.pos[p]]) return poursuivre(G, p); const R = G.R, c = G.pos[p];
  if (G.porte[p] === R) { const l = pied(G); if (!l.length) return 0; for (const i of SENS) if (l.includes(c + DIR[i]) && !G.joueurEn(c + DIR[i], p)) return 5 + i; if (l.includes(c)) { for (const i of SENS) if (!G.opaque(c + DIR[i])) return 1 + i; } return vers(G, p, l); }
  if (G.opos[R] < 0) return poursuivre(G, p);
  const r = G.opos[R], bon = SENS.find(i => franchir(G, p, r, i)); if (bon !== undefined) return c === r ? 1 + bon : vers(G, p, r); return prendre(G, p, R);
}
function parSurf(G, p) { // amener une caisse libre contre la rampe, monter dessus, surfer jusqu'au fort
  const c = G.pos[p], R = G.R, r = G.opos[R]; if (G.dedans[c]) return poursuivre(G, p);
  if (G.perche[p] >= 0) { const i = SENS.find(i => franchir(G, p, c, i)); if (i !== undefined) return 1 + i; const l = pied(G); return l.length ? vers(G, p, l) : 0; }
  if (r < 0) return poursuivre(G, p); const lib = k => k >= 0 && k !== R && G.verrou[k] !== 1;
  const pres = SENS.find(i => lib(G.objCase[r + DIR[i]])); if (pres !== undefined && G.porte[p] < 0) return c === r ? 1 + pres : vers(G, p, r);
  if (G.porte[p] >= 0 && G.porte[p] !== R) { if (c === r) { const i = SENS.find(i => !G.opaque(r + DIR[i])); return i === undefined ? 0 : 1 + i; } const i = cote(c, r), l = []; for (const d of DIR) if (!G.opaque(r + d)) l.push(r + d); for (const i of SENS) if (l.includes(c + DIR[i]) && !G.joueurEn(c + DIR[i], p)) return 5 + i; if (i >= 0) { return 1 + i; } return l.length ? vers(G, p, l) : 0; }
  let m = 1e9, b = -1; G.dist(c, DF); for (let k = 0; k < G.nb; k++) if (G.opos[k] >= 0 && G.verrou[k] !== 1) for (const d of DIR) { const q = DF[G.opos[k] + d]; if (q >= 0 && q < m) { m = q; b = k; } } return b < 0 ? 0 : prendre(G, p, b);
}
function degager(G, p) { // ôter une caisse mal verrouillée d'une ouverture
  if (G.porte[p] >= 0) return poser(G, p); for (let j = 0; j < G.no; j++) { const k = G.objCase[G.ouv[j]]; if (k >= 0 && k !== G.R && G.verrou[k] !== 1) return prendre(G, p, k); } return poursuivre(G, p);
}
