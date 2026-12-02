/* Des cuisiniers qui ignorent les règles. Les agents du second niveau sont les règles elles-mêmes :
   une par contexte (poste, objet tenu, contenu du poste), qui prédit un effet. */
const L = require('./base.js'), { HAB, REGLAGE, CROIT, REGLES, RECETTE, Carte, Cuisine, alea, Geo, CuisinierAMAS, DUREE, LOIN, AGIR, RESTE } = L;
const contenu = (G, f) => { const k = G.c.t[f]; return k === 'X' ? '' + G.obj[f] : k === 'P' ? G.nb[f] + (G.tic[f] >= 0 ? ':' + G.tic[f] : '') : '0'; };
class Savoir {
  constructor(parPoste = false) { this.parPoste = parPoste; this.ag = new Map(); this.ev = new Map(); this.essais = new Map(); this.nouv = 0; this.faux = 0; this.oublis = 0; }
  nom(c, f) { return this.parPoste ? c.t[f] + f : c.t[f]; } // une règle par sorte de poste, ou une par poste
  regle(k, h, c) { return this.ag.get(k + '|' + h + '|' + c); }
  oublie() { this.ag.clear(); this.ev.clear(); this.essais.clear(); this.oublis++; if (this.journal) this.journal('oubli'); }
  note(M, q, v) { const a = M.get(q); if (a === undefined) this.nouv++; else if (JSON.stringify(a) !== JSON.stringify(v)) { this.faux++; } else return false; if (this.journal) this.journal(a === undefined ? 'neuf' : 'faux', M === this.ev ? 'ev' : 'ag', q, v, a); M.set(q, v); return true; }
  // Ce que le contenu d'un poste devient en d tours, d'après ce qu'on a vu.
  devient(k, c, d) { while (d-- > 0) { const n = this.ev.get(k + '|' + c); if (n === undefined || n === c) return c; c = n; } return c; }
  // La recette, si l'on sait déjà aller jusqu'à une récompense : on remonte de la récompense au poste vide.
  recette() {
    for (const [q, e] of this.ag) { if (!(e.r > 0)) continue; const [, prod] = q.split('|');
      for (const [q2, e2] of this.ag) { if ('' + e2.h !== prod || prod === '0') continue; const [k, plat, fin] = q2.split('|'); if (k[0] === 'X' || plat === '0') continue; const vide = e2.c;
        const vus = new Map([[vide, []]]), file = [vide]; for (const c of file) { if (c === fin) break; const suite = []; const n = this.ev.get(k + '|' + c); if (n !== undefined && n !== c) suite.push([n, 't']); for (const h of [1, 2, 3]) { const x = this.regle(k, h, c); if (x && x.c !== c && x.h === 0) suite.push([x.c, h]); } for (const [n2, a] of suite) if (!vus.has(n2)) { vus.set(n2, [...vus.get(c), a]); file.push(n2); } }
        const s = vus.get(fin); if (!s) continue; const ing = s.filter(a => a !== 't'); if (!ing.length || ing.some(a => a !== ing[0])) continue; return { n: ing.length, ing: ing[0], plat: +plat, cuisson: s.length - ing.length + 1 }; } }
    return null;
  }
}
class Tas { constructor() { this.a = []; } get length() { return this.a.length; } push(x) { const a = this.a; let i = a.length; a.push(x); while (i) { const p = i - 1 >> 1; if (a[p].w <= x.w) break; a[i] = a[p]; i = p; } a[i] = x; } pop() { const a = this.a, r = a[0], x = a.pop(); if (a.length) { let i = 0; for (;;) { let j = 2 * i + 1; if (j >= a.length) break; if (j + 1 < a.length && a[j + 1].w < a[j].w) j++; if (a[j].w >= x.w) break; a[i] = a[j]; i = j; } a[i] = x; } return r; } }
/* Le choix d'un essai. Une règle inconnue est critique ; elle l'est moins si ses voisines (même poste, même objet) n'ont jamais rien donné. */
function essai(G, geo, S, a, opt, exclu, aideDe = null) {
  const c = G.c, o = 1 - a, s0 = G.pos[a] * 4 + G.or[a], D0 = geo.d.get(s0), postes = [...geo.face.keys()].filter(f => geo.face.get(f).some(s => D0[s] < LOIN));
  const tas = new Tas(), vus = new Set(); let n = 0, sortie = null; tas.push({ t: 0, w: 0, s: s0, h: G.tient[a], ch: {}, pr: null });
  const cont = (x, f, t) => { const q = x.ch[f]; return q ? S.devient(S.nom(c, f), q.c, t - q.t) : S.devient(S.nom(c, f), contenu(G, f), t); };
  while (tas.length && n++ < opt.noeuds) {
    const x = tas.pop(); if (x.but) { sortie = x; break; }
    const cle = x.s + '|' + x.h + '|' + Object.entries(x.ch).map(([f, q]) => S.nom(c, f) + q.c).sort().join(); if (vus.has(cle)) continue; vus.add(cle); const D = geo.d.get(x.s);
    const pres = new Map(); for (const f of postes) { let d = LOIN, sf = -1; for (const s of geo.face.get(f)) if (D[s] < d) { d = D[s]; sf = s; } if (d >= LOIN) continue; const q = S.nom(c, f) + cont(x, f, x.t + d), v = pres.get(q); if (!v || d < v[1]) pres.set(q, [f, d, sf]); } // parmi les postes semblables, le plus proche
    for (const [f, d, sf] of pres.values()) { const k = S.nom(c, f);
      let cc = cont(x, f, x.t + d); const pr = x.pr || { f };
      for (let att = 0; att < 45; att++) { const r = S.regle(k, x.h, cc), q = k + '|' + x.h + '|' + cc;
        if (!r) { if (!exclu.has(q)) tas.push({ t: x.t + d + att + 1, w: x.t + d + att + 1 + opt.doute * (S.essais.get(k + '|' + x.h) || 0), but: q, pr, op: { f, h: x.h, c: cc }, av: x }); break; }
        if (att === 0 && (r.h !== x.h || r.c !== cc) && !(k[0] === 'X' && !x.ch[f] && Object.keys(x.ch).filter(g => c.t[g] === 'X').length > 1)) tas.push({ t: x.t + d + 1, w: x.t + d + 1, s: sf, h: r.h, ch: r.c !== cc ? { ...x.ch, [f]: { c: r.c, t: x.t + d + 1 } } : x.ch, pr, op: { f, h: x.h, c: cc }, av: x });
        const nx = S.ev.get(k + '|' + cc); if (nx === undefined && k[0] === 'P' && !exclu.has('seul|' + (S.parPoste ? k + '|' : '') + cc)) tas.push({ t: x.t + d + att + 1, w: x.t + d + att + 1, but: 'seul|' + (S.parPoste ? k + '|' : '') + cc, pr: x.pr || { f, regarde: 1 }, op: { f, h: x.h, c: cc, regarde: 1 }, av: x }); if (nx === undefined || nx === cc) break; cc = nx; } /* ou regarder un poste changer seul */ }
    if (!opt.solo && geo.commun.length && x.h === 0 && Object.keys(x.ch).filter(g => c.t[g] === 'X').length < 6) { // demander à l'autre de poser un objet sur un comptoir partagé
      const so = G.pos[o] * 4 + G.or[o]; for (const f of geo.commun) if (cont(x, f, x.t) === '0') for (const [q, e] of S.ag) { const [k, h, cc] = q.split('|'); if (h !== '0' || !e.h || k[0] === 'X' || k[0] === 'P' || G.tient[o] && G.tient[o] !== e.h) continue; const src = S.parPoste ? [+k.slice(1)] : { O: c.O, D: c.D }[k] || []; const [w] = geo.trajet(so, G.tient[o] === e.h ? [[f]] : [src, [f]]); if (w < LOIN) tas.push({ t: x.t + w, w: x.t + w + 8, s: x.s, h: x.h, ch: { ...x.ch, [f]: { c: '' + e.h, t: x.t + w } }, pr: x.pr || { f: -1, demande: { h: e.h, f, src } }, op: { demande: 1 }, av: x }); } }
  }
  if (sortie) { sortie.ops = []; for (let x = sortie; x && x.op; x = x.av) sortie.ops.unshift(x.op); }
  return sortie;
}
// Le plus court chemin vers un poste : [première action, cases traversées]. `mur` : une case à éviter.
const chemin = (G, geo, a, f, mur) => {
  const s = G.pos[a] * 4 + G.or[a], but = new Set(geo.face.get(f)); if (but.has(s)) return [AGIR, [G.pos[a]]]; const P = new Map([[s, null]]), Q = [s];
  for (let i = 0; i < Q.length; i++) for (let u = 0; u < 4; u++) { const z = geo.suiv(Q[i], u); if ((z >> 2) === mur || P.has(z)) continue; P.set(z, [Q[i], u]); Q.push(z); if (but.has(z)) { const C = [z >> 2]; let e = z, x = u; while (P.get(e)) { x = P.get(e)[1]; e = P.get(e)[0]; C.push(e >> 2); } return [x, C]; } }
  return null; };
// Chacun va vers son poste. Le plus critique prend le chemin le plus court ; s'il est gêné, l'autre quitte ce chemin.
function bouger(G, geo, poste, pr, rnd) {
  const o = 1 - pr, act = [RESTE, RESTE]; let route = null;
  if (poste[pr] !== undefined) { const d = chemin(G, geo, pr, poste[pr], -1), t = chemin(G, geo, pr, poste[pr], G.pos[o]); if (t && d && t[1].length <= d[1].length + 2) act[pr] = t[0]; else if (d) { act[pr] = d[0]; route = new Set(d[1]); } }
  if (route && route.has(G.pos[o])) { // céder : aller vers la case la plus proche hors du chemin
    const P = new Map([[G.pos[o], -1]]), Q = [G.pos[o]]; for (let i = 0; i < Q.length; i++) { if (!route.has(Q[i])) { act[o] = P.get(Q[i]); break; } for (let u = 0; u < 4; u++) { const z = Q[i] + geo.c.dd[u]; if (geo.c.t[z] !== ' ' || z === G.pos[pr] || P.has(z)) continue; P.set(z, P.get(Q[i]) < 0 ? u : P.get(Q[i])); Q.push(z); } } }
  else if (poste[o] !== undefined) { const t = chemin(G, geo, o, poste[o], G.pos[pr]); if (t) { act[o] = t[0]; const z = t[0] < 4 ? G.pos[o] + geo.c.dd[t[0]] : -1, prend = act[pr] < 4 ? G.pos[pr] + geo.c.dd[act[pr]] : -1; if (z >= 0 && (z === prend || (route && route.has(z)))) act[o] = RESTE; } }
  return act;
}
// Appliquer des habitudes (voir habitudes.js), ou revenir au cuisinier de départ.
const R0 = { ...REGLAGE }, poseHab = h => { if (h) { Object.assign(HAB, { on: true, part: h.part, marge: h.marge, qui: h.qui, sens: h.sens }); Object.assign(REGLAGE, h.gen); } else { HAB.on = false; Object.assign(REGLAGE, R0); } };
class Equipe {
  constructor(carte, S, opt = {}) { this.c = carte; this.geo = new Geo(carte); this.S = S; this.opt = { doute: 6, noeuds: 1500, tout: 0, hasard: 0, ...opt }; this.rnd = alea(opt.graine || 1); this.A = [new CuisinierAMAS(this.geo), new CuisinierAMAS(this.geo)]; }
  // Une partie. Rend le score, les règles nouvelles et celles prises en défaut.
  partie() { this.commence(); while (this.G.t < DUREE) this.tour(); return this.bilan(); }
  bilan() { return { score: this.G.score, nouv: this.S.nouv - this.n0, faux: this.S.faux - this.f0, premier: this.premier }; }
  commence(G = new Cuisine(this.c)) {
    const { geo, opt, S } = this; this.G = G; this.n0 = S.nouv; this.f0 = S.faux; this.A.forEach(a => a.debut()); this.premier = -1; this.pl = [null, null]; this.tentes = new Set(); this.rien = null; this.cours = null; this.montre = [null, null];
    this.T = opt.entre ? Object.assign(new Savoir(), { ag: new Map(S.ag), ev: new Map(S.ev), essais: new Map(S.essais) }) : S; const T = this.T; // T : les croyances suivies pendant la partie
    const loin = { ...opt, noeuds: 20000 }; if (!T.recette() && !essai(G, geo, T, 0, loin, new Set()) && !essai(G, geo, T, 1, loin, new Set())) { S.oublie(); T.ag.clear(); T.ev.clear(); T.essais.clear(); } // aucun plan au départ : une croyance est fausse
  }
  tour() {
    const { c, geo, opt, rnd, S, G, T } = this;
      const rec = T.recette(); let act = [RESTE, RESTE]; let fini = !!rec;
      if (rec && opt.tout) { const e = [0, 1].some(a => essai(G, geo, T, a, opt, new Set())); fini = !e; }
      if (fini) { Object.assign(RECETTE, rec); CROIT.utile = (G, p) => { const f = G.devant(p); if (c.t[f] === ' ') return false; const r = T.regle(T.nom(c, f), G.tient[p], contenu(G, f)); return !r || r.h !== G.tient[p]; }; if (!this.cours) { this.A.forEach(a => a.debut()); this.cours = 1; } if (this.hab) poseHab(this.hab); act = [0, 1].map(p => this.A[p].agir(G, p)); if (this.hab) poseHab(null); }
      else { this.cours = null; const ex = new Set(); let dem = [null, null]; const pl = [null, null];
        for (const a of [0, 1]) { if (opt.hasard) { act[a] = rnd() * 6 | 0; continue; } const e = this.plan(G, T, a, ex, opt); pl[a] = e; if (e) { if (!opt.solo) ex.add(e.but); if (e.pr.demande) dem[1 - a] = e.pr.demande; } }
        if (!opt.hasard) { const poste = [undefined, undefined], w = [1e9, 1e9], pres = (a, F) => F.find(x => geo.face.get(x) && geo.face.get(x).some(s => geo.d.get(G.pos[a] * 4)[s] < LOIN));
          for (const a of [0, 1]) { const d = dem[a]; if (d && !(pl[a] && pl[a].w < 4)) { poste[a] = G.tient[a] === d.h ? d.f : G.tient[a] ? pres(a, c.X.filter(x => !G.obj[x])) : pres(a, d.src); w[a] = pl[1 - a].w; } else if (pl[a] && pl[a].pr.f >= 0) { poste[a] = pl[a].ops[0].f; w[a] = pl[a].w; } }
          const pr = w[1] < w[0] ? 1 : 0; act = opt.solo ? [0, 1].map(a => { if (poste[a] === undefined) return RESTE; const t = chemin(G, geo, a, poste[a], G.pos[1 - a]); return t ? t[0] : rnd() * 4 | 0; }) : bouger(G, geo, poste, pr, rnd); // chacun pour soi : l'autre n'est qu'un obstacle
          for (const a of [0, 1]) if (act[a] === AGIR && pl[a] && !(dem[a] && !(pl[a].w < 4))) { const p = pl[a].ops[0]; if (p.regarde || contenu(G, p.f) !== p.c) act[a] = RESTE; } } } // on attend que le poste soit comme prévu
      if (act[0] === AGIR && act[1] === AGIR && !fini && !opt.hasard) { const x = [0, 1].map(a => !T.regle(T.nom(c, G.devant(a)), G.tient[a], contenu(G, G.devant(a)))); if (G.devant(0) === G.devant(1) || (x[0] && x[1])) act[1] = RESTE; } // un essai à la fois, pour savoir à qui est dû l'effet
      const fait = [0, 1].map(a => !fini && act[a] === AGIR && this.pl[a] && this.pl[a].ops[0] && G.devant(a) === this.pl[a].ops[0].f), n1 = S.nouv + S.faux;
      this.observe(G, act, S); if (!opt.entre && S.nouv + S.faux > n1) this.pl = [null, null]; else for (const a of [0, 1]) if (fait[a]) { const q = this.pl[a]; q.ops.shift(); if (!q.ops.length) { if (opt.entre) this.tentes.add(q.but); this.pl[a] = null; } }
      if (G.score && this.premier < 0) this.premier = G.t;
    this.sait = fini; return act;
  }
  // Le plan en cours, gardé tant que rien ne le contredit.
  plan(G, T, a, ex, opt) {
    let p = this.pl[a]; if (p && p.ops.length && !p.ops[0].demande) { const o = p.ops[0], k = T.nom(this.c, o.f), x = contenu(G, o.f); if (o.regarde && x !== o.c && p.vu === o.c) { this.tentes.add(p.but); p = null; } else { p.vu = x; if (o.h !== G.tient[a] || G.t > p.lim || ex.has(p.but) || (x !== o.c && T.devient(k, x, 45) !== T.devient(k, o.c, 45))) p = null; } } else p = null;
    if (!p) { const e = new Set([...ex, ...this.tentes]), cle = a + '|' + G.cle() + [...e].join(); if (this.rien === cle) return this.pl[a] = null; p = essai(G, this.geo, T, a, opt, e) || (G.t % 10 === 0 ? essai(G, this.geo, T, a, { ...opt, noeuds: 20000 }, e) : null); if (!p && G.t % 10 === 0) this.rien = cle; if (p) p.lim = G.t + 2 * p.t + 25; }
    this.montre[a] = p; this.pl[a] = p && p.ops.length && !p.pr.demande ? p : null; return p;
  }
  // Jouer un tour et corriger les règles concernées.
  observe(G, act, S) {
    const c = G.c, P = c.pots.concat(c.X), av = new Map(); for (const f of geoPostes(this.geo)) av.set(f, contenu(G, f)); const h = G.tient.slice(), f = [0, 1].map(a => act[a] === AGIR ? G.devant(a) : -1), s0 = G.score; G.tour(act[0], act[1]); const r = G.score - s0;
    const ok = [0, 1].filter(a => f[a] >= 0 && c.t[f[a]] !== ' '), touche = new Set(ok.map(a => f[a]));
    if (!(ok.length === 2 && f[0] === f[1])) for (const a of ok) { const k = S.nom(c, f[a]), q = k + '|' + h[a] + '|' + av.get(f[a]); let ra = r; if (ok.length === 2) { const b = S.regle(S.nom(c, f[1 - a]), h[1 - a], av.get(f[1 - a])); if (b) ra = r - b.r; else if (r) continue; }
      const e = { h: G.tient[a], c: contenu(G, f[a]), r: Math.max(0, ra) }; if (S.note(S.ag, q, e) && e.h === h[a] && e.r === 0) S.essais.set(k + '|' + h[a], (S.essais.get(k + '|' + h[a]) || 0) + 1);
      if (k[0] === 'P' && e.h === h[a] && !S.ev.has(k + '|' + av.get(f[a]))) S.ev.set(k + '|' + av.get(f[a]), e.c); } // deviné : un geste sans effet laisse le poste évoluer seul
    for (const p of c.pots) if (!touche.has(p)) S.note(S.ev, S.nom(c, p) + '|' + av.get(p), contenu(G, p));
  }
}
const geoPostes = g => g.face.keys();
module.exports = { ...L, poseHab, Savoir, Equipe, contenu, essai };
if (require.main === module) { const nP = +process.argv[2] || 6, M = { 'AMAS': {}, 'plus proche': { doute: 0 }, 'tout explorer': { tout: 1 }, 'au hasard': { hasard: 1 }, 'AMAS, entre parties': { entre: 1 } };
  for (const nom of process.argv[3] ? [process.argv[3]] : Object.keys(L.CARTES)) for (const m in M) { const t0 = Date.now(), E = new Equipe(new Carte(nom), new Savoir(), { ...M[m], graine: 3 }), l = []; for (let i = 0; i < nP; i++) { const r = E.partie(); l.push(r.score + (r.premier >= 0 ? '@' + r.premier : '') + '(' + r.nouv + (r.faux ? '!' + r.faux : '') + ')'); } console.log(nom.padEnd(22), m.padEnd(20), l.join(' '), JSON.stringify(E.S.recette()), 'connues', E.S.ag.size + E.S.ev.size, 'oublis', E.S.oublis, (Date.now() - t0) + 'ms'); } }
