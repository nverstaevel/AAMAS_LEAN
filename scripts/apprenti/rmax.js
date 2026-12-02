/* R-max (Brafman et Tennenholtz, 2002) : tenir l'inconnu pour excellent, et aller au plus proche inconnu.
   - « une tête » : une règle par contexte, comme l'AMAS, mais un seul planificateur commande les deux cuisiniers et calcule
     le plus court plan commun (recherche en largeur sur l'état complet). C'est la version à objets.
   - « à plat » : la version d'origine. Chaque état complet du jeu et chaque action commune sont à essayer. */
const A = require('./apprenti.js'), { Carte, Cuisine, Geo, Savoir, Equipe, contenu, alea, DUREE, AGIR, RESTE, CARTES } = A;
class UneTete extends Equipe {
  constructor(c, S, opt) { super(c, S, { max: 4e6, comptoirs: 2, ...opt }); const m = this.o = c.pots.concat(c.X); this.slot = new Map(m.map((f, i) => [f, 6 + i])); this.L = 6 + m.length; this.M = new Uint8Array(this.opt.max * this.L); this.H = new Int32Array(1 << 23); this.par = new Int32Array(this.opt.max); this.act = new Uint8Array(this.opt.max); this.etats = 0; this.plans = 0; this.pire = 0; this.abandons = 0; }
  // Le plus court plan commun vers un inconnu : une suite d'actions [a0, a1].
  cherche() {
    const { c, S, geo, G, M, L, H, par, act } = this, ids = new Map(), noms = [], id = s => { if (!ids.has(s)) { ids.set(s, noms.length); noms.push(s); } return ids.get(s); }, np = c.pots.length; H.fill(-1); this.plans++;
    const R = new Map(), regle = (f, h, i) => { const k = (f * 4 + h) * 256 + i; let v = R.get(k); if (v === undefined) { const e = S.regle(S.nom(c, f), h, noms[i]); v = e ? [e.h, id(e.c)] : null; R.set(k, v); } return v; }, V = new Map(), seul = (f, i) => { const k = f * 256 + i; let v = V.get(k); if (v === undefined) { const e = S.ev.get(S.nom(c, f) + '|' + noms[i]); v = e === undefined ? -1 : id(e); V.set(k, v); } return v; }, vide = id('0');
    const w = new Uint8Array(L), met = (p, a) => { let h = 2166136261; for (let i = 0; i < L; i++) h = Math.imul(h ^ w[i], 16777619); h = (h ^ h >>> 15) & H.length - 1; for (;;) { const e = H[h]; if (e < 0) break; let q = e * L, i = 0; while (i < L && M[q + i] === w[i]) i++; if (i === L) return; h = h + 1 & H.length - 1; } H[h] = n; M.set(w, n * L); par[n] = p; act[n] = a; n++; };
    let n = 0; for (const a of [0, 1]) { w[a * 3] = G.pos[a]; w[a * 3 + 1] = G.or[a]; w[a * 3 + 2] = G.tient[a]; } this.o.forEach((f, i) => w[6 + i] = id(contenu(G, f))); met(-1, 0); const rac = w.slice(), suite = (p, a) => { const s = [a]; for (let e = p; par[e] >= 0; e = par[e]) s.unshift(act[e]); this.etats += n; this.pire = Math.max(this.pire, n); return s.map(x => [x / 6 | 0, x % 6]); };
    const f = [0, 0], nv = [0, 0];
    for (let e = 0; e < n; e++) { const q = e * L; if (n > this.opt.max - 40) { this.abandons++; break; }
      for (let j = 0; j < 36; j++) { const a = [j / 6 | 0, j % 6]; w.set(M.subarray(q, q + L)); let ok = 1, inc = 0; f[0] = f[1] = -1;
        for (const p of [0, 1]) if (a[p] === AGIR) f[p] = w[p * 3] + c.dd[w[p * 3 + 1]]; if (f[0] >= 0 && f[0] === f[1]) continue;
        for (const p of [0, 1]) if (a[p] === AGIR) { if (c.t[f[p]] === ' ') { ok = 0; break; } const s = this.slot.get(f[p]), r = regle(f[p], w[p * 3 + 2], s ? w[s] : vide); if (!r) { inc++; continue; } if (r[0] === w[p * 3 + 2] && (!s || s < 6 + np || r[1] === w[s])) { ok = 0; break; } w[p * 3 + 2] = r[0]; if (s) w[s] = r[1]; }
        if (!ok || inc > 1) continue; if (inc) return suite(e, j);
        for (const p of [0, 1]) { nv[p] = w[p * 3]; if (a[p] < 4) { const z = w[p * 3] + c.dd[a[p]]; if (c.t[z] === ' ') nv[p] = z; w[p * 3 + 1] = a[p]; } } if (!(nv[0] === nv[1] || (nv[0] === w[3] && nv[1] === w[0]))) { w[0] = nv[0]; w[3] = nv[1]; }
        for (let i = 0; i < np; i++) if (c.pots[i] !== f[0] && c.pots[i] !== f[1]) { const v = seul(c.pots[i], w[6 + i]); if (v < 0) { inc = 1; break; } w[6 + i] = v; } if (inc) return suite(e, j);
        let d = 0; for (let i = 6 + np; i < L; i++) if (w[i] !== rac[i]) d++; if (d > this.opt.comptoirs) continue; met(e, j); } }
    this.etats += n; this.pire = Math.max(this.pire, n); return null;
  }
  commence(G) { const S = this.T = this.S; this.pl = [null, null]; this.tentes = new Set(); this.G = G || new Cuisine(this.c); this.n0 = S.nouv; this.f0 = S.faux; this.premier = -1; this.cours = null; this.suite = []; this.A.forEach(a => a.debut()); }
  tour() { const { G, S } = this; if (S.recette()) return super.tour(); if (!this.suite.length) this.suite = this.cherche() || [[RESTE, RESTE]]; const n = S.nouv + S.faux; this.observe(G, this.suite.shift(), S); if (S.nouv + S.faux > n) this.suite = []; if (G.score && this.premier < 0) this.premier = G.t; }
}
// À plat : rend le nombre de tours joués avant la première soupe, ou -1.
function aPlat(c, depart, maxT, rnd) {
  const N = new Map(), T = []; let t = 0, parties = 0; const et = G => { const k = G.cle().replace(/\|\d+$/, ''); let i = N.get(k); if (i === undefined) { i = T.length; N.set(k, i); T.push(new Int32Array(36).fill(-1)); } return i; };
  while (t < maxT) { const G = depart(parties++); let s = et(G), plan = []; while (G.t < DUREE && t < maxT) { let a = plan.shift(); if (a === undefined) { const libre = []; for (let j = 0; j < 36; j++) if (T[s][j] < 0) libre.push(j); if (libre.length) a = libre[rnd() * libre.length | 0]; else { const P = new Map([[s, null]]), Q = [s]; let b = -1; for (let i = 0; i < Q.length && b < 0; i++) for (let j = 0; j < 36; j++) { const z = T[Q[i]][j]; if (z < 0) { b = Q[i]; break; } if (!P.has(z)) { P.set(z, [Q[i], j]); Q.push(z); } } if (b < 0) a = rnd() * 36 | 0; else { for (let e = b; P.get(e); e = P.get(e)[0]) plan.unshift(P.get(e)[1]); a = plan.shift(); } } }
      G.tour(a / 6 | 0, a % 6); t++; if (G.score) return { t, parties, etats: T.length }; const z = et(G); if (T[s][a] !== z) plan = []; T[s][a] = z; s = z; } }
  return { t: -1, parties, etats: T.length };
}
// Un départ tiré au hasard, chacun de son côté du mur s'il y en a un.
const departs = (c, geo, g) => n => { const r = alea(g * 1009 + n * 31 + 5), G = new Cuisine(c), o = [0, 1].map(p => c.V.filter(v => geo.reg[v] === geo.reg[c.depart[p]])); do G.pos = o.map(V => V[r() * V.length | 0]); while (G.pos[0] === G.pos[1]); G.or = [r() * 4 | 0, r() * 4 | 0]; return G; };
module.exports = { ...A, UneTete, aPlat, departs };
if (require.main === module) { const [,, nom, g = 1] = process.argv; for (const pp of [0, 1]) { const c = new Carte(nom), geo = new Geo(c), S = new Savoir(!!pp), E = new UneTete(c, S, {}), d = departs(c, geo, +g), t0 = Date.now(), l = []; for (let i = 0; i < 4; i++) { E.commence(d(i)); while (E.G.t < DUREE) E.tour(); const b = E.bilan(); l.push(b.score + '@' + b.premier + '(' + b.nouv + ')'); } console.log(nom, pp ? 'par poste' : 'par sorte', l.join(' '), 'plans', E.plans, 'états', E.etats, 'pire', E.pire, 'abandons', E.abandons, (Date.now() - t0) / 1000 + 's'); } }
