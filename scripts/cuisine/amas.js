/* ===== Les cuisiniers AMAS : la coopération vient des criticités des postes ===== */
const LOIN = 999, REGLAGE = { mS: 1, mO: 7, mP: 0, gene: 1, poli: 2, tenue: 1, patience: 6, oubli: 5 };
// Distances entre états (case, orientation), sans tenir compte du coéquipier.
class Geo {
  constructor(c0, mur = -1) {
    const c = mur < 0 ? c0 : Object.assign(Object.create(Object.getPrototypeOf(c0)), c0, { t: c0.t.map((k, i) => i === mur ? '#' : k), V: c0.V.filter(p => p !== mur) }); this.sans = new Map();
    this.c = c; const N = c.n * 4; this.N = N; this.d = new Map(); this.face = new Map();
    const suiv = (s, a) => { const p = s >> 2, q = p + c.dd[a]; return (c.t[q] === ' ' ? q : p) * 4 + a; };
    this.suiv = suiv;
    for (const p of c.V) for (let o = 0; o < 4; o++) { const s = p * 4 + o, D = new Int16Array(N).fill(LOIN), q = [s]; D[s] = 0; for (let i = 0; i < q.length; i++) for (let a = 0; a < 4; a++) { const e = suiv(q[i], a); if (D[e] === LOIN) { D[e] = D[q[i]] + 1; q.push(e); } } this.d.set(s, D); const f = p + c.dd[o]; if (c.t[f] !== ' ') { if (!this.face.has(f)) this.face.set(f, []); this.face.get(f).push(s); } }
    this.reg = new Int8Array(c.n).fill(-1); let k = 0; for (const p of c.V) if (this.reg[p] < 0) { const q = [p]; this.reg[p] = k; for (let i = 0; i < q.length; i++) for (const d of c.dd) { const e = q[i] + d; if (c.t[e] === ' ' && this.reg[e] < 0) { this.reg[e] = k; q.push(e); } } k++; }
    this.acces = f => new Set((this.face.get(f) || []).map(s => this.reg[s >> 2]));
    this.commun = c.X.filter(f => this.acces(f).size > 1);          // comptoirs qui relient deux zones
    this.passe = c.X.filter(f => { const F = this.face.get(f) || []; return F.some(u => F.some(v => (u >> 2) !== (v >> 2) && this.d.get(u)[v] > 3)); }); // comptoirs entre deux côtés éloignés
  }
  avecMur(q) { if (!this.sans.has(q)) this.sans.set(q, new Geo(this.c, q)); return this.sans.get(q); } // la même carte, un cuisinier immobile compté comme un mur
  // Temps pour agir sur une suite de postes ; chaque étape est une liste de postes possibles. Rend [temps, premier poste].
  trajet(s0, etapes) {
    let v = null, prem = null; const D0 = this.d.get(s0); v = []; // états atteints : [état, coût, premier poste]
    for (const F of etapes) { const m = new Map(); for (const f of F) for (const s of this.face.get(f) || []) { let b = LOIN, pf = f; if (prem === null) b = D0[s] + 1; else for (const [e, k, q] of v) { const w = k + this.d.get(e)[s] + 1; if (w < b) { b = w; pf = q; } } if (b < LOIN && (!m.has(s) || m.get(s)[1] > b)) m.set(s, [s, b, pf]); } v = [...m.values()]; prem = 1; if (!v.length) return [LOIN, -1]; }
    let r = [LOIN, -1]; for (const [, k, q] of v) if (k < r[0]) r = [k, q]; return r;
  }
}
// Un besoin : un poste attend quelque chose. `delai` est le temps avant que ce besoin fasse perdre du temps au poste.
function besoins(G, geo) {
  const c = G.c, B = [];
  for (const p of c.pots) { const n = G.nb[p], tic = G.tic[p];
    if (tic < 0) { for (let k = n; k < 3; k++) B.push({ t: 'oignon', p, k, k0: n, delai: 0 }); }
    else { const r = CUISSON - tic; B.push({ t: 'soupe', p, delai: r }); for (let k = 0; k < 3; k++) B.push({ t: 'oignon', p, k, delai: r + 2, apres: 1 }); } }
  for (const f of c.X) if (G.obj[f] === SOUPE) B.push({ t: 'servir', p: f, delai: 0 });
  for (let a = 0; a < 2; a++) if (G.tient[a] === SOUPE) B.push({ t: 'servir', p: -1, a, delai: 0 });
  return B;
}
// Temps qu'il faut au cuisinier `a` pour satisfaire un besoin, et premier poste à rejoindre.
function aide(G, geo, a, b, ex) {
  const c = G.c, s = G.pos[a] * 4 + G.or[a], h = G.tient[a], sur = o => c.X.filter(f => G.obj[f] === o && !(ex && ex.has(f))), libre = c.X.filter(f => !G.obj[f]);
  const avec = (o, src, fin) => { if (h === o) return geo.trajet(s, fin); const S = src.concat(sur(o)); if (h === RIEN) return geo.trajet(s, [S, ...fin]); if (h === SOUPE) { const q = geo.trajet(s, [c.S, S, ...fin]); if (q[0] < LOIN) return q; } return geo.trajet(s, [libre, S, ...fin]); };
  if (b.t === 'servir') { if (b.p < 0) { if (b.a !== a) return [LOIN, -1]; return geo.trajet(s, [c.S]); } if (ex && ex.has(b.p)) return [LOIN, -1]; return h === RIEN ? geo.trajet(s, [[b.p], c.S]) : geo.trajet(s, [libre, [b.p], c.S]); }
  return b.t === 'oignon' ? avec(OIGNON, c.O, [[b.p]]) : avec(ASSIETTE, c.D, [[b.p]]);
}
// Passage par un comptoir : seul moyen quand un cuisinier n'a pas accès au poste, raccourci sinon.
function relais(G, geo, a, b, direct) {
  const c = G.c, s = G.pos[a] * 4 + G.or[a], h = G.tient[a], o = b.t === 'oignon' ? OIGNON : b.t === 'soupe' ? ASSIETTE : SOUPE, autre = 1 - a, so = G.pos[autre] * 4 + G.or[autre], fin = b.t === 'servir' ? c.S : [b.p];
  if (b.t === 'servir' && b.p >= 0) return [LOIN, -1]; if (b.t === 'servir' && b.a !== a) return [LOIN, -1]; const jette = h !== o && h !== RIEN; if (jette && direct < LOIN) return [LOIN, -1]; const L = c.X.filter(f => !G.obj[f]);
  const force = direct >= LOIN; if (!force && b.t !== 'oignon') return [LOIN, -1]; let m = [LOIN, -1], mt = LOIN;
  for (const f of force ? geo.commun : geo.passe) { if (G.obj[f]) continue; const [k, q] = h === o ? geo.trajet(s, [[f]]) : geo.trajet(s, jette ? [L, o === OIGNON ? c.O : c.D, [f]] : [o === OIGNON ? c.O : c.D, [f]]); if (k >= LOIN) continue; const [w1] = geo.trajet(so, [[f]]), [w2] = geo.trajet(so, [[f], fin]); if (w2 >= LOIN) continue; const t = Math.max(k + 1, w1) + w2 - w1; if (t < mt) { mt = t; m = [k, q]; } }
  return force || mt + REGLAGE.mP <= direct ? m : [LOIN, -1];
}
// Criticité d'une commande : le temps écoulé depuis qu'elle attend, c'est-à-dire depuis que sa marmite s'est vidée.
// Elle compte seulement si quelqu'un peut agir maintenant pour elle : s'avancer trop tôt gênerait l'autre.
function criticite(G, b, t) {
  const R = REGLAGE, age = 1 + G.t - (b.t === 'servir' ? (b.p < 0 ? G.neM[b.a] : G.ne[b.p]) : G.ne[b.p]);
  if (b.t === 'servir') return age;
  if (b.t === 'soupe') return t + R.mS >= b.delai ? age : 0;
  if (!b.apres) return age;
  return t + R.mO >= b.delai ? 1 : 0;                                   // la commande suivante, qui n'attend pas encore
}
// Répartition : le besoin le plus critique d'abord, servi par le cuisinier le mieux placé ; puis le plus critique des autres.
function repartir(G, geo, laisse = [new Set(), new Set()], retard = [0, 0], avant = [null, null]) {
  const B = besoins(G, geo), surComptoir = { [OIGNON]: 0, [ASSIETTE]: 0 }; for (const f of geo.commun) if (G.obj[f]) surComptoir[G.obj[f]]++;
  const gp = [0, 1].map(a => retard[1 - a] > REGLAGE.patience ? geo.avecMur(G.pos[1 - a]) : geo);
  for (const b of B) { b.T = [0, 1].map(a => aide(G, gp[a], a, b, laisse[a])); b.R = [0, 1].map(a => retard[1 - a] > REGLAGE.patience ? [LOIN, -1] : relais(G, geo, a, b, b.T[a][0])); }
  const choix = [null, null], pris = new Set(), T = (b, a) => Math.min(b.T[a][0], b.R[a][0]) + (retard[a] > REGLAGE.patience ? 4 * retard[a] : 0);
  for (const b of B) { const t = Math.min(T(b, 0), T(b, 1)); b.cr = t >= LOIN ? -1 : criticite(G, b, t); }
  for (let tour = 0; tour < 2; tour++) { let m = null; for (const b of B) { if (pris.has(b) || b.cr <= 0) continue; for (let a = 0; a < 2; a++) { if (choix[a]) continue; const t = T(b, a) - (avant[a] && avant[a].t === b.t && avant[a].p === b.p ? REGLAGE.tenue : 0); if (t < LOIN && (!m || b.cr > m.b.cr || (b.cr === m.b.cr && t < m.t))) m = { a, t, b }; } } if (!m) break; pris.add(m.b); const a = m.a, d = m.b.T[a][0] <= m.b.R[a][0]; choix[a] = { b: m.b, cr: m.b.cr, t: m.t, poste: d ? m.b.T[a][1] : m.b.R[a][1], relais: !d };
    const f = choix[a].poste; if (tour === 0 && G.c.t[f] === 'X' && G.obj[f]) { const ex = new Set(laisse[1 - a]); ex.add(f); for (const b of B) b.T[1 - a] = aide(G, gp[1 - a], 1 - a, b, ex); } } // un objet visé par l'un ne compte plus pour l'autre
  return choix;
}
// Le pas vers un poste : le plus court chemin, en évitant `bloque` si possible.
function pas(G, geo, a, f, evite) {
  const c = G.c, s = G.pos[a] * 4 + G.or[a]; geo.long = 0; if (!geo.face.has(f)) { geo.long = LOIN; return -1; } if (geo.face.get(f).includes(s)) return AGIR;
  const D = new Int16Array(geo.N).fill(LOIN), q = geo.face.get(f).slice(); for (const e of q) D[e] = 0; // recherche arrière par relaxation
  const av = new Map(); if (!geo.pred) { geo.pred = new Map(); for (const p of c.V) for (let o = 0; o < 4; o++) for (let x = 0; x < 4; x++) { const e = geo.suiv(p * 4 + o, x); if (!geo.pred.has(e)) geo.pred.set(e, []); geo.pred.get(e).push(p * 4 + o); } }
  for (let i = 0; i < q.length; i++) for (const e of geo.pred.get(q[i]) || []) if (D[e] === LOIN && !(evite >= 0 && (e >> 2) === evite)) { if (evite >= 0 && (q[i] >> 2) === evite) continue; D[e] = D[q[i]] + 1; q.push(e); }
  let b = -1, m = LOIN; for (let x = 0; x < 4; x++) { const e = geo.suiv(s, x); if (evite >= 0 && (e >> 2) === evite) continue; if (e !== s && D[e] < m) { m = D[e]; b = x; } } geo.long = m >= LOIN ? LOIN : m + 1; return m >= LOIN ? -1 : b;
}
// À longueur presque égale, on prend le chemin qui n'oblige pas le coéquipier à s'écarter.
function pasPoli(G, geo, a, f) { const x = pas(G, geo, a, f, -1), l = geo.long; if (x < 0 || x === AGIR) return x; const y = pas(G, geo, a, f, G.pos[1 - a]); return y >= 0 && geo.long <= l + REGLAGE.poli ? y : x; }
const deplace = (G, p, u) => u < 4 && u >= 0 && G.c.t[G.pos[p] + G.c.dd[u]] === ' ' ? G.pos[p] + G.c.dd[u] : G.pos[p];
const utile = (G, p) => { const K = G.copie(); return K.interagir(p) > 0; };
// Le plus critique va au plus court ; l'autre lui laisse le passage, même s'il doit s'écarter.
class CuisinierAMAS {
  constructor(geo) { this.geo = geo; }
  debut() { this.laisse = [new Map(), new Map()]; this.but = [-1, -1]; this.dou = [-1, -1]; this.ici = [-1, -1]; this.avantObj = null; this.retard = 0; this.vuT = null; this.avantCh = null; this.bloque = 0; this.avant = -1; this.voulu = false; this.detour = 0; }
  agir(G, a) {
    const geo = this.retard > REGLAGE.patience ? this.geo.avecMur(G.pos[1 - a]) : this.geo, o = 1 - a, vus = this.vus(G, a), ch = repartir(G, this.geo, vus, [0, 1].map(p => p === a ? 0 : this.retard), this.avantCh || [null, null]); this.avantCh = ch.map(q => q && { t: q.b.t, p: q.b.p }); this.suivi(G, o, ch[o]); this.ch = ch; const s = G.pos[a] * 4 + G.or[a]; this.bloque = this.voulu && this.avant === s ? this.bloque + 1 : 0;
    const moi = ch[a], lui = ch[o], prio = moi && (!lui || moi.cr > lui.cr || (moi.cr === lui.cr && a < o)); let x = RESTE;
    if (prio) {
      x = this.cap(G, a, moi.poste);
      if (x < 4 && deplace(G, a, x) === G.pos[o]) { if (this.bloque > 1) this.detour = 4; }   // un partenaire qui ne cède pas : on le contourne
      if (this.detour > 0) { this.detour--; const y = pas(G, geo, a, moi.poste, G.pos[o]); if (y >= 0) x = y; else if (this.bloque > 3) x = this.ecart(G, a, o, null, moi); }
      if (x < 0 || (x === AGIR && !utile(G, a))) x = RESTE;
    } else {
      const xl = lui ? this.cap(G, o, lui.poste) : RESTE, cible = deplace(G, o, xl);
      x = moi ? pasPoli(G, geo, a, moi.poste) : RESTE; if (x < 4 && deplace(G, a, x) === G.pos[o] && cible === G.pos[o]) { const y = pas(G, geo, a, moi.poste, G.pos[o]); x = y >= 0 && y !== AGIR ? y : this.attente(G, a, o, this.suite(G, o, lui), moi); } // il occupe la place et y reste encore
      if (x < 0 || (x === AGIR && !utile(G, a))) x = RESTE;
      const q = deplace(G, a, x);
      if (x !== AGIR) { if (cible === G.pos[a] && cible !== G.pos[o] && (q === G.pos[a] || q === G.pos[o])) x = this.ecart(G, a, o, this.suite(G, o, lui), moi); else if (q === cible && q !== G.pos[a]) x = RESTE; }
    }
    this.avant = s; this.voulu = x < 4; this.but = ch.map(q => q ? q.poste : -1); this.dou = [0, 1].map(p => G.pos[p] !== this.ici[p] ? this.ici[p] : this.dou[p]); this.ici = G.pos.slice(); return x;
  }
  // Le plus critique garde son cap : pour un même but, il ne revient pas sur ses pas.
  cap(G, p, f) {
    const geo = this.geo, x = pasPoli(G, geo, p, f), vient = G.pos[p] !== this.ici[p] ? this.ici[p] : this.dou[p]; if (x >= 4 || x < 0 || this.but[p] !== f || vient < 0 || deplace(G, p, x) !== vient) return x;
    const l = geo.long, y = pas(G, geo, p, f, vient); return y >= 0 && geo.long <= l + 4 ? y : x;
  }
  // Un partenaire qui n'avance pas vers le besoin qu'on lui prête prend du retard : ce besoin revient à l'autre.
  suivi(G, o, lui) {
    const e = G.pos[o] + '|' + G.or[o] + '|' + G.tient[o], v = this.vuT; if (v) { if (v.e === e && (lui || this.retard > REGLAGE.patience)) this.retard = Math.min(60, this.retard + 1); else if (v.e !== e) this.retard = Math.max(0, this.retard - REGLAGE.oubli); } this.vuT = { e };
  }
  // Ce qu'un cuisinier vient de poser pour l'autre, il ne le reprend pas tout de suite.
  vus(G) { const o = G.c.X; if (this.avantObj) for (let p = 0; p < 2; p++) { const f = this.avantF[p]; if (G.c.t[f] === 'X' && !this.avantObj[f] && G.obj[f] && this.avantT[p] && !G.tient[p]) this.laisse[p].set(f, G.t + 20); }
    this.avantObj = G.obj.slice(); this.avantF = [G.devant(0), G.devant(1)]; this.avantT = G.tient.slice(); return this.laisse.map(m => { for (const [f, t] of m) if (t < G.t || !G.obj[f]) m.delete(f); return new Set(m.keys()); }); }
  // Le meilleur endroit où attendre : près du poste, et hors du trajet de l'autre.
  attente(G, a, o, route, moi) {
    const geo = this.geo, c = G.c, s = G.pos[a] * 4 + G.or[a], F = geo.face.get(moi.poste) || [], D = geo.d.get(s), q0 = G.pos[o]; let m = LOIN, b = -1;
    for (const p of c.V) { if (p === q0 || geo.reg[p] !== geo.reg[G.pos[a]]) continue; for (let u = 0; u < 4; u++) { const e = p * 4 + u; if (D[e] > 6) continue; const E = geo.d.get(e), k = Math.min(...F.map(x => E[x])) + (route.has(p) ? Math.max(0, 12 - route.get(p)) : 0) + D[e] * .1; if (k < m) { m = k; b = e; } } }
    if (b < 0 || b === s) return RESTE; // un pas vers cet état, sans passer par le coéquipier
    const P = new Map([[s, -1]]), Q = [s]; for (let i = 0; i < Q.length; i++) { for (let u = 0; u < 4; u++) { const e = geo.suiv(Q[i], u); if ((e >> 2) === q0 || P.has(e)) continue; P.set(e, P.get(Q[i]) < 0 ? u : P.get(Q[i])); Q.push(e); } } return P.has(b) && P.get(b) >= 0 ? P.get(b) : RESTE;
  }
  // Les cases que le plus critique va traverser, jusqu'au bout de ce qu'il fait : plus c'est tôt, plus c'est gênant d'y être.
  suite(G, o, lui) {
    const c = G.c, m = new Map(), K = G.copie(), b = lui.b, P = [lui.poste]; if (!lui.relais) { if (b.t !== 'servir' && lui.poste !== b.p) P.push(b.p); if (b.t === 'soupe') P.push(c.S[0]); else if (b.t === 'servir' && !c.S.includes(lui.poste)) P.push(c.S[0]); }
    let k = 0; for (const f of P) for (let i = 0; i < 20; i++) { if (!this.geo.face.has(f)) break; const x = pas(K, this.geo, o, f, -1); if (x < 0) break; k++; if (x === AGIR) break; K.pos[o] = deplace(K, o, x); K.or[o] = x; if (!m.has(K.pos[o])) m.set(K.pos[o], k); }
    return m;
  }
  ecart(G, a, o, route, moi) {
    let b = RESTE, m = LOIN * 9; for (let u = 0; u < 4; u++) { const q = G.pos[a] + G.c.dd[u]; if (G.c.t[q] !== ' ' || q === G.pos[o]) continue; const D = this.geo.d.get(q * 4 + u);
      let k = route && route.has(q) ? REGLAGE.gene * Math.max(1, 12 - route.get(q)) : 0; if (moi && this.geo.face.has(moi.poste)) k += Math.min(...this.geo.face.get(moi.poste).map(e => D[e])); if (k < m) { m = k; b = u; } } return b;
  }
}
