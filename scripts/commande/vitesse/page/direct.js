// La recommandation de vitesse, en direct dans le navigateur : le même monde que vitesse/monde.py (route d'après une graine,
// voiture électrique ou à essence, conducteur IDM, trafic devant, voitures qui croisent, piétons), les mêmes agents kCELL (vitesse/../kcell.py, mêmes règles), le même bouclier
// et les mêmes criticités que vitesse/conseil.py. Ce qui change : le plan est cherché par échantillonnage (méthode de
// l'entropie croisée sur 5 nœuds) au lieu d'un QP linéarisé ; chaque plan candidat est vérifié exactement sur le modèle
// appris, avec sa marge. Les tirages au hasard ne sont pas ceux de numpy : les routes ne sont pas celles de Python.
const Direct = (() => {
  const DT = .5, SOUS = 10, G = 9.81, ALAT = 2, T = 20, ULO = -4, UHI = 2;
  const ECH = [30, 3, 3, .07], REACTION = .5, BEGO = 6, BLEAD = 8, D0 = 2;
  const ALAT_SUR = 3, ALAT_CONF = 2, BCONF = 1.5;
  const POIDS = { progres: .3, energie: .25, confort: 10, acoups: 6 };
  const LARGEUR = 7, LONGUEUR = 4.5, MARGE_T = 1, PCI = 32e6;
  let VEH = 've', EY = [1, 20], CONSO_REF = 160;   // la voiture choisie : ses échelles d'énergie
  const expo = (rng, lam) => -Math.log(Math.max(1 - rng.u(), 1e-12)) / lam;
  const cherche = (a, x) => { let lo = 0, hi = a.length; while (lo < hi) { const m = (lo + hi) >> 1; if (a[m] < x) lo = m + 1; else hi = m; } return lo; };   // searchsorted

  // ---------------------------------------------------------------- hasard reproductible
  class Rng {
    constructor(g) { this.a = (Math.imul(g | 0, 2654435761) ^ 0x5bd1e995) >>> 0 || 1; }
    u() { let t = this.a = (this.a + 0x6D2B79F5) >>> 0; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }
    unif(a, b) { return a + (b - a) * this.u(); }
    normal(m, s) { const u1 = Math.max(this.u(), 1e-12), u2 = this.u(); return m + s * Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2); }
    choix(xs, p) { const r = this.u(); let c = 0; for (let i = 0; i < xs.length; i++) { c += p ? p[i] : 1 / xs.length; if (r < c) return xs[i]; } return xs[xs.length - 1]; }
    clone() { const r = new Rng(1); r.a = this.a; return r; }
  }

  // ---------------------------------------------------------------- la route (monde.route)
  function route(graine, longueur = 4000) {
    const rng = new Rng(graine), kappa = [], inters = [], pousse = (v, n) => { for (let i = 0; i < n; i++) kappa.push(v); };
    let s = 0;
    while (s < longueur) {
      const L = rng.unif(80, 300);
      if (rng.u() < .55 && s > 150 && s + L < longueur - 100) {
        const a = kappa.length + Math.floor(L * rng.unif(.35, .65)), type = rng.choix(['priorite', 'stop', 'feu'], [.3, .3, .4]);
        const tourne = type !== 'priorite' ? rng.choix([0, -1, 1], [.6, .2, .2]) : 0;
        pousse(0, a - kappa.length);
        inters.push({ s: a, type, tourne, cycle: rng.unif(40, 70), vert: rng.unif(.4, .6), decal: rng.unif(0, 70) });
        if (tourne) pousse(tourne / 12, Math.floor(Math.PI / 2 * 12));
        pousse(0, Math.max(Math.floor(L * .4), 20));
      } else pousse(0, Math.floor(L));
      if (rng.u() < .7) { const R = rng.unif(60, 400), ang = rng.unif(15, 80) * Math.PI / 180, sg = rng.u() < .5 ? -1 : 1; pousse(sg / R, Math.floor(R * ang)); }
      s = kappa.length;
    }
    const n = kappa.length, z0 = new Float64Array(n);
    for (let q = 0; q < 4; q++) { const lam = rng.unif(300, 1500), amp = rng.unif(3, 18) * lam / 1500, ph = rng.unif(0, 7); for (let i = 0; i < n; i++) z0[i] += amp * Math.sin(2 * Math.PI * i / lam + ph); }
    const pente = new Float64Array(n), z = new Float64Array(n), cap = new Float64Array(n), x = new Float64Array(n), y = new Float64Array(n), vlim = new Float64Array(n);
    for (let i = 0; i < n; i++) pente[i] = Math.max(-.07, Math.min(.07, i === 0 ? z0[1] - z0[0] : i === n - 1 ? z0[i] - z0[i - 1] : (z0[i + 1] - z0[i - 1]) / 2));
    for (let i = 1; i < n; i++) { z[i] = z[i - 1] + pente[i - 1]; cap[i] = cap[i - 1] + kappa[i - 1]; }
    let ax = 0, ay = 0; for (let i = 0; i < n; i++) { ax += Math.cos(cap[i]); ay += Math.sin(cap[i]); x[i] = ax; y[i] = ay; }
    for (let i = 0; i < n;) { const L = Math.floor(rng.unif(500, 1400)), v = rng.choix([50, 70, 90], [.3, .4, .3]); for (let j = i; j < Math.min(n, i + L); j++) vlim[j] = v; i += L; }
    // le trafic dense, d'un tirage à part : des priorités deviennent des cédez-le-passage ; des voitures croisent (instants où
    // elles atteignent la voie de l'égo, vitesses) ; des passages piétons en zone 50 (parfois 70), loin des intersections
    const rng2 = new Rng(50000 + graine), TMAX = Math.max(3600, longueur / 2.5), passages = [];
    for (const I of inters) {
      if (I.type === 'priorite' && rng2.u() < .6) I.type = 'cedez';
      const flux = rng2.unif(1 / 25, 1 / 8); I.tc = []; I.vc = []; let tc = expo(rng2, flux);
      while (tc < TMAX) { I.tc.push(tc); I.vc.push(rng2.unif(8, 14)); tc += expo(rng2, flux); }
    }
    for (let c0 = 60; c0 < n - 60; c0 += 110) {
      const c = c0 + rng2.unif(-30, 30), i = Math.floor(c);
      if (inters.some(I => Math.abs(I.s - c) < 45) || Math.abs(kappa[i]) > 1 / 150) continue;
      if (rng2.u() < (vlim[i] <= 50 ? .5 : vlim[i] <= 70 ? .12 : 0)) {
        const lam = rng2.unif(1 / 40, 1 / 12), P = { s: c, ta: [], w: [], cote: [] }; let ta = expo(rng2, lam);
        while (ta < TMAX) { P.ta.push(ta); P.w.push(LARGEUR / rng2.unif(1, 1.6)); P.cote.push(rng2.u() < .5 ? -1 : 1); ta += expo(rng2, lam); }
        passages.push(P);
      }
    }
    for (const I of inters) if (I.type !== 'priorite') for (let j = Math.max(I.s - 150, 0); j < Math.min(n, I.s + 60); j++) vlim[j] = Math.min(vlim[j], 50);
    for (let i = 0; i < n; i++) vlim[i] /= 3.6;
    return { n, x, y, z, cap, kappa: Float64Array.from(kappa), pente, vlim, inters, passages, graine };
  }

  // ce que le système sait de la route (conseil.carte)
  function carte(R) {
    const n = R.n, vmax = new Float64Array(n), vdes = new Float64Array(n);
    for (let i = 0; i < n; i++) { const k = Math.max(Math.abs(R.kappa[i]), 1e-9); vmax[i] = Math.min(R.vlim[i], Math.sqrt(ALAT_SUR / k)); vdes[i] = Math.min(R.vlim[i], Math.sqrt(ALAT_CONF / k)); }
    for (let i = n - 2; i >= 0; i--) vdes[i] = Math.min(vdes[i], Math.sqrt(vdes[i + 1] ** 2 + 2 * BCONF));
    return { vmax, vdes };
  }
  const ent = (n, s) => Math.max(0, Math.min(n - 1, Math.trunc(s)));
  const at = (a, s) => a[ent(a.length, s)];
  function fen(a, s0, s1) { const i = ent(a.length, s0), j = ent(a.length, s1); let m = Infinity; for (let k = i; k <= j; k++) if (a[k] < m) m = a[k]; return m; }
  function interp(a, s) { const n = a.length; if (s <= 0) return a[0]; if (s >= n - 1) return a[n - 1]; const i = Math.floor(s), f = s - i; return a[i] * (1 - f) + a[i + 1] * f; }

  function feu(I, t) { const c = I.cycle, v = I.vert * c, u = ((t + I.decal) % c + c) % c; return u < v ? ['vert', v - u] : u < v + 3 ? ['orange', v + 3 - u] : ['rouge', c - u]; }
  function vcourbe(R, s) { const i = ent(R.n, s), k = Math.abs(R.kappa[i]); return Math.min(R.vlim[i], k > 1e-6 ? Math.sqrt(ALAT / k) : 1e9); }

  // ---------------------------------------------------------------- la voiture électrique (la vérité)
  const VE = { m: 1650, cr: .011, cda: .62, rho: 1.2, tau: .35, pmax: 110e3, fmax: 6000, pregen: 60e3, fregen: 3500, aux: 400, freinmax: 8.5 };
  function rendement(F, v) { const P = Math.abs(F * v), ch = Math.abs(F) / VE.fmax; return Math.max(.55, Math.min(.95, .93 - .25 * Math.exp(-P / 6e3) - .08 * ch * ch - .02 * (v / 40) ** 2)); }
  function resistance(v, p) { const th = Math.atan(p); return VE.m * G * (VE.cr * Math.cos(th) + Math.sin(th)) + .5 * VE.rho * VE.cda * v * v; }
  // la voiture à essence : boîte à 5 rapports, ralenti, coupure d'injection et frein moteur au lever de pied, pas de récupération
  const ES = { m: 1300, cr: .011, cda: .65, rho: 1.2, tau: .45, pmax: 90e3, fmax: 5000, freinmax: 8.5, aux: 300, rapports: [13.5, 8, 5.6, 4.3, 3.5], rayon: .3, eta_tr: .92, eta_ind: .38, ralenti: 800, rpm_max: 5500 };
  const KR = 60 / (2 * Math.PI * ES.rayon), frottement = r => 1500 + 1.5 * r + 2e-4 * r * r, pdispo = r => ES.pmax * Math.min(Math.max(r / 5000, .2), 1);
  function regime(v, P) {   // le rapport le plus long qui donne la puissance avec 20 % de réserve, au-dessus de 1300 tr/min
    const rpms = ES.rapports.map(g => v * g * KR);
    if (rpms[0] < 1100) return [Math.max(rpms[0], P > 0 ? 1200 : ES.ralenti), false, 1];
    const ok = rpms.filter(r => r <= ES.rpm_max);
    if (P <= 0) { const r = ok.filter(x => x >= 1100); return r.length ? [Math.min(...r), true, rpms.indexOf(Math.min(...r)) + 1] : [ES.ralenti, false, 1]; }
    for (const r of [...ok].sort((a, b) => a - b)) if (r >= 1300 && P <= .8 * pdispo(r)) return [r, true, rpms.indexOf(r) + 1];
    const r = ok.reduce((p, q) => pdispo(q) > pdispo(p) ? q : p, ok[0]); return [r, true, rpms.indexOf(r) + 1];
  }
  const resES = (v, p) => { const th = Math.atan(p); return ES.m * G * (ES.cr * Math.cos(th) + Math.sin(th)) + .5 * ES.rho * ES.cda * v * v; };
  function voitureEssence(etat, u, pente) {
    let [v, a] = etat, E = 0, aeff = 0, rap = 1; const h = DT / SOUS;
    for (let q = 0; q < SOUS; q++) {
      a += (u - a) * h / ES.tau;
      const Fr = resES(v, pente), F = ES.m * a + Fr, [rpm, emb, g] = regime(v, F * v), fr = frottement(rpm) + ES.aux; rap = g;
      const ftrac = Math.min(ES.fmax, pdispo(rpm) * ES.eta_tr / Math.max(v, 1)), fmot = emb ? -fr * ES.eta_tr / Math.max(v, 1) : 0;
      const Fm = Math.max(fmot, Math.min(ftrac, F)); let Fb = Math.min(F - Fm, 0); Fb = Math.max(Fb, -ES.m * ES.freinmax - Math.min(Fm, 0));
      const Fa = Fm + Fb, Pb = emb ? Fm * v / ES.eta_tr : Math.max(Fm, 0) * Math.max(v, rpm / (ES.rapports[0] * KR)) / ES.eta_tr;
      E += Math.max(Pb + fr, 0) / ES.eta_ind * h;   // la droite de Willans
      const vn = Math.max(v + h * (Fa - Fr) / ES.m, 0); if (vn === 0 && Fa <= Fr) a = Math.min(a, 0);
      aeff = (vn - v) / h; v = vn;
    }
    return [[v, a], E, aeff, rap];
  }
  function voiture(etat, u, pente, veh = 've') {
    if (veh === 'essence') return voitureEssence(etat, u, pente);
    let [v, a] = etat, E = 0, aeff = 0; const h = DT / SOUS;
    for (let q = 0; q < SOUS; q++) {
      a += (u - a) * h / VE.tau;
      const Fr = resistance(v, pente), F = VE.m * a + Fr, ftrac = Math.min(VE.fmax, VE.pmax / Math.max(v, 1)), freg = Math.min(VE.fregen, VE.pregen / Math.max(v, 1));
      const Fm = Math.max(-freg, Math.min(ftrac, F)); let Fb = Math.min(F - Fm, 0); Fb = Math.max(Fb, -VE.m * VE.freinmax - Math.min(Fm, 0));
      const Fa = Fm + Fb, Pm = Fm * v, Pb = Pm > 0 ? Pm / rendement(Fm, v) : Pm * rendement(Fm, v);
      E += (Pb + VE.aux) * h;
      const vn = Math.max(v + h * (Fa - Fr) / VE.m, 0); if (vn === 0 && Fa <= Fr) a = Math.min(a, 0);
      aeff = (vn - v) / h; v = vn;
    }
    return [[v, a], E, aeff];
  }

  // ---------------------------------------------------------------- le conducteur (un IDM qui anticipe)
  class Conducteur {
    constructor(R, rng, { v0 = 1, T = 1.4, s0 = 2.5, amax = 1.5, b = 2, bruit = .15, monde = null } = {}) {
      Object.assign(this, { R, rng, k: v0, T, s0, amax, b, bruit, monde }); this.arret = new Map(); this.pb = 0;
      this.marge = monde ? new Rng(Math.floor(1e6 * (v0 + T))).unif(.5, 2) : 1;   // sa marge pour s'insérer entre deux voitures (s)
    }
    clone() { const c = Object.create(Conducteur.prototype); Object.assign(c, this); c.arret = new Map(this.arret); c.rng = this.rng.clone(); return c; }
    desiree(s) { let v = 1e9; for (let d = 0; d < 250; d += 5) { const j = s + d; if (j >= this.R.n) break; v = Math.min(v, Math.sqrt(vcourbe(this.R, j) ** 2 * this.k ** 2 + 2 * this.b * d)); } return v; }
    obstacle(s, v, t) { const a = this.ligne(s, v, t), b = this.cede(s, v, t); return !b ? a : !a ? b : a[0] <= b[0] ? a : b; }
    // céder : il s'engage s'il a le temps de dégager la zone avant la prochaine fenêtre, avec sa marge ; sinon il s'arrête
    // avant ; s'il ne peut plus s'arrêter (4 m/s²), il passe
    cede(s, v, t) {
      if (!this.monde) return null; let best = null;
      for (const c of this.monde.conflits(s, v)) {
        const d = c.p_in - s; if (d < -.5 || v * v / 8 > d + 1) continue;
        const ta = (-v + Math.sqrt(v * v + 2 * this.amax * Math.max(d, 0))) / this.amax, tc = (-v + Math.sqrt(v * v + 2 * this.amax * Math.max(c.p_out - s, 0))) / this.amax;
        if (c.t0 - this.marge < t + tc && c.t1 + this.marge > t + ta && (!best || d < best[0])) best = [Math.max(d, .1), true];
      }
      return best;
    }
    ligne(s, v, t) {
      for (const I of this.R.inters) {
        const d = I.s - 3 - s; if (d < -1 || d > 200) continue;
        if (I.type === 'stop') {
          if ((this.arret.get(I) || 0) >= 2) continue;
          if (d < this.s0 + 2 && v < .5) this.arret.set(I, (this.arret.get(I) || 0) + DT);
          return [d, true];
        }
        if (I.type === 'feu') {
          const [c, reste] = feu(I, t);
          if (c === 'rouge' || (c === 'orange' && v * v / 6 < d + .5) || (c === 'vert' && reste < 2 && d > v * reste + 5 && v * v / 6 < d)) return [d, true];
        }
      }
      return null;
    }
    decide(s, v, t, devant) {
      const v0 = Math.max(this.desiree(s), .1); let a = this.amax * (1 - (v / v0) ** 4); const cibles = [];
      if (devant) cibles.push(devant); const o = this.obstacle(s, v, t); if (o) cibles.push([Math.max(o[0], .1), 0]);
      for (const [gap, vl] of cibles) { const ss = this.s0 + Math.max(v * this.T + v * (v - vl) / (2 * Math.sqrt(this.amax * this.b)), 0); a = Math.min(a, this.amax * (1 - (v / v0) ** 4 - (ss / Math.max(gap, .1)) ** 2)); }
      this.pb = .8 * this.pb + this.rng.normal(0, this.bruit);
      return Math.max(-VE.freinmax, Math.min(2.5, a + this.pb));
    }
  }
  const engage = (c, s, v) => c - s < 0 || v * v / 5 > c - s - 1;   // ne peut plus s'arrêter confortablement (2,5 m/s²) : le piéton cède

  function trafic(R, graine) {
    const rng = new Rng(10000 + graine), L = []; let s = rng.unif(100, 400);
    while (s < R.n - 300) {
      const sorties = R.inters.filter(I => I.s > s + 200).map(I => I.s);
      const fin = sorties.length && rng.u() < .7 ? rng.choix(sorties) : R.n;
      L.push({ entree: s, sortie: fin, v0: rng.unif(.7, 1.05), T: rng.unif(1, 2), graine: Math.floor(rng.u() * 1e9) });
      s = fin + rng.unif(100, 600) * .4;
    }
    return L;
  }

  class Monde {
    constructor(R, graine, veh = 've') { this.R = R; this.veh = veh; this.vehs = trafic(R, graine); this.t = 0; this.s = 0; this.etat = [0, 0]; this.lead = null; this.li = 0; this.fini = false; this.rapport = 1; this.pietons = new Map(); }
    clone() {
      const M = Object.create(Monde.prototype); Object.assign(M, this); M.etat = [...this.etat]; M.pietons = new Map([...this.pietons].map(([k, v]) => [k, { ...v }]));
      if (this.lead) { M.lead = { ...this.lead, etat: [...this.lead.etat], cond: this.lead.cond.clone() }; M.lead.cond.monde = M; }
      return M;
    }
    pente(s) { return this.R.pente[ent(this.R.n, s === undefined ? this.s : s)]; }
    devant() { return this.lead ? [this.lead.s - this.s - LONGUEUR, this.lead.v] : null; }
    _lead() {
      if (!this.lead && this.li < this.vehs.length && this.s >= this.vehs[this.li].entree) {
        const V = this.vehs[this.li++], v = Math.max(this.etat[0], 5);
        this.lead = { s: this.s + 60, v, sortie: V.sortie, cond: new Conducteur(this.R, new Rng(V.graine), { v0: V.v0, T: V.T, bruit: .1, monde: this }), etat: [v, 0] };
      }
      if (this.lead) {
        const L = this.lead; if (L.s >= L.sortie || L.s >= this.R.n - 1) { this.lead = null; return; }
        const u = L.cond.decide(L.s, L.v, this.t, null), [e] = voiture(L.etat, u, this.pente(L.s));
        L.s += (L.v + e[0]) / 2 * DT; L.v = e[0]; L.etat = e;
      }
    }
    // les piétons : au bord du trottoir, il regarde 1 s, puis traverse, sauf si une voiture ne peut plus s'arrêter (il la laisse passer)
    _pietons() {
      const t = this.t, vs = [[this.s, this.etat[0]]]; if (this.lead) vs.push([this.lead.s, this.lead.v]);
      this.R.passages.forEach((P, ip) => {
        const c = P.s; if (!(this.s - 20 < c && c < this.s + 250)) return;
        for (let j = cherche(P.ta, t - 300); j < P.ta.length && P.ta[j] <= t; j++) {
          const k = ip * 100000 + j; let st = this.pietons.get(k); if (!st) { st = { etat: 'attente', t0: null }; this.pietons.set(k, st); }
          if (st.etat === 'fini') continue;
          if (st.etat === 'traverse') { if (t >= st.t0 + P.w[j]) st.etat = 'fini'; continue; }
          if (st.etat === 'attente' && t < P.ta[j] + 1) continue;
          if (vs.some(([s, v]) => s < c + 4 + LONGUEUR && c - s < 150 && engage(c, s, v))) st.etat = 'cede'; else { st.t0 = t; st.etat = 'traverse'; }
        }
      });
    }
    // les zones à céder vues d'une voiture en s à v : s'arrêter avant p_in, ou avoir dépassé p_out ; occupée de t0 à t1
    conflits(s, v) {
      const t = this.t, L = [];
      for (const I of this.R.inters) {
        if (I.type !== 'cedez' && I.type !== 'stop') continue;
        const p_in = I.s - 3, p_out = I.s + LARGEUR / 2 + LONGUEUR + 1; if (s >= p_out || I.s - s > 200) continue;
        for (let j = cherche(I.tc, t - 3); j < I.tc.length && I.tc[j] < t + 16; j++) {
          const t1 = I.tc[j] + (LARGEUR + LONGUEUR) / I.vc[j]; if (I.tc[j] - t <= 120 / I.vc[j] && t1 >= t) L.push({ p_in, p_out, t0: I.tc[j], t1, nature: 'priorité', s: I.s });
        }
      }
      this.R.passages.forEach((P, ip) => {
        const c = P.s, p_in = c - 1, p_out = c + 4 + LONGUEUR; if (s >= p_out || c - s > 100) return;
        for (let j = cherche(P.ta, t - 300); j < P.ta.length && P.ta[j] <= t; j++) {
          const st = this.pietons.get(ip * 100000 + j) || { etat: 'attente' };
          if (st.etat === 'traverse') L.push({ p_in, p_out, t0: st.t0, t1: st.t0 + P.w[j], nature: 'piéton', s: c });
          else if (st.etat === 'attente' && !engage(c, s, v)) { const t0 = Math.max(P.ta[j] + 1, t); L.push({ p_in, p_out, t0, t1: t0 + P.w[j], nature: 'piéton', s: c }); }
        }
      });
      return L;
    }
    // les zones occupées que l'avant de l'égo a traversées entre s_av et s, entre t0 et t1 : la sûreté réalisée
    occupe(s_av, s, t0, t1) {
      const out = [];
      for (const I of this.R.inters) {
        if (I.type !== 'cedez' && I.type !== 'stop') continue; const a = I.s - 2, b = I.s + LARGEUR / 2 + LONGUEUR; if (!(s > a && s_av < b)) continue;
        for (let j = cherche(I.tc, t0 - 3); j < I.tc.length && I.tc[j] <= t1; j++) if (I.tc[j] < t1 - 1e-6 && I.tc[j] + (LARGEUR + LONGUEUR) / I.vc[j] > t0 + 1e-6) { out.push('priorité'); break; }
      }
      this.R.passages.forEach((P, ip) => {
        const a = P.s, b = P.s + 4 + LONGUEUR; if (!(s > a && s_av < b)) return;
        for (const [k, st] of this.pietons) if (Math.floor(k / 100000) === ip && st.t0 !== null && st.t0 < t1 - 1e-6 && st.t0 + P.w[k % 100000] > t0 + 1e-6) { out.push('piéton'); break; }
      });
      return out;
    }
    // ce qu'il faut pour dessiner les piétons : [passage, avancement (−1 : au bord), côté de départ]
    scene() {
      const out = [];
      this.R.passages.forEach((P, ip) => {
        if (!(this.s - 30 < P.s && P.s < this.s + 160)) return;
        for (let j = cherche(P.ta, this.t - 300); j < P.ta.length && P.ta[j] <= this.t; j++) {
          const st = this.pietons.get(ip * 100000 + j); if (!st || st.etat === 'fini') continue;
          out.push([+P.s.toFixed(1), st.etat === 'traverse' ? +Math.min((this.t - st.t0) / P.w[j], 1).toFixed(3) : -1, P.cote[j]]);
        }
      });
      return out;
    }
    inters() { return this.R.inters.filter(I => I.s - this.s > -5 && I.s - this.s < 300); }
    step(u) {
      const v0 = this.etat[0], [e, E, aeff, rap] = voiture(this.etat, u, this.pente(), this.veh); this.etat = e; this.rapport = rap || 0;
      this.s += (v0 + e[0]) / 2 * DT; this._lead(); this.t += DT; this._pietons(); this.fini = this.s >= this.R.n - 5; return [E, aeff];
    }
  }

  // ---------------------------------------------------------------- kCELL (les mêmes règles que kcell.py)
  function inverse(A, n) {
    const M = Array.from({ length: n }, (_, i) => { const r = new Float64Array(2 * n); for (let j = 0; j < n; j++) r[j] = A[i * n + j]; r[n + i] = 1; return r; });
    for (let c = 0; c < n; c++) {
      let p = c; for (let r = c + 1; r < n; r++) if (Math.abs(M[r][c]) > Math.abs(M[p][c])) p = r;
      [M[c], M[p]] = [M[p], M[c]]; const d = M[c][c] || 1e-300;
      for (let j = 0; j < 2 * n; j++) M[c][j] /= d;
      for (let r = 0; r < n; r++) if (r !== c) { const f = M[r][c]; if (f) for (let j = 0; j < 2 * n; j++) M[r][j] -= f * M[c][j]; }
    }
    const R = new Float64Array(n * n); for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) R[i * n + j] = M[i][n + j]; return R;
  }
  class KCell {
    constructor() { Object.assign(this, { N: 1024, l: 1, k: 4, ksteep: 5, lam: .1, tau: -.5, Nshort: 20, Nini: 10, reg: 1e-4, rls: 1e3, aV: .05, seuil: 9.4877, d: 4, m: 2 }); this.A = []; this.Bx = []; this.By = []; this.nb = 0; this.ni = 0; }
    inv(S) { const d = this.d, Q = Float64Array.from(S); for (let i = 0; i < d; i++) Q[i * d + i] += this.reg; return inverse(Q, d); }
    d2(a, x) { const d = this.d, z0 = x[0] - a.mu[0], z1 = x[1] - a.mu[1], z2 = x[2] - a.mu[2], z3 = x[3] - a.mu[3], S = a.Si, z = [z0, z1, z2, z3]; let r = 0; for (let i = 0; i < d; i++) { let q = 0; for (let j = 0; j < d; j++) q += S[i * d + j] * z[j]; r += z[i] * q; } return r; }
    loc(a, x, out) { for (let m = 0; m < 2; m++) { const T = a.T, o = m * 5; out[m] = T[o] * x[0] + T[o + 1] * x[1] + T[o + 2] * x[2] + T[o + 3] * x[3] + T[o + 4]; } return out; }
    // prédiction : moyenne des k plus proches, pondérée par l'activation ; et ce qui sert à la couverture et à l'erreur
    predit(x) {
      const k = this.k, Id = [-1, -1, -1, -1], Dd = [Infinity, Infinity, Infinity, Infinity];
      for (let i = 0; i < this.A.length; i++) {
        const d = this.d2(this.A[i], x); if (d >= Dd[k - 1]) continue;
        let j = k - 1; while (j > 0 && Dd[j - 1] > d) { Dd[j] = Dd[j - 1]; Id[j] = Id[j - 1]; j--; } Dd[j] = d; Id[j] = i;
      }
      const y = [0, 0], sig = [0, 0], yi = [0, 0]; if (Id[0] < 0) return { y, sig, dmin: Infinity };
      let W = 0; const w = Dd.map((d, j) => Id[j] < 0 ? 0 : Math.exp(-(d - Dd[0]) / (2 * this.l ** 2))); w.forEach(x => W += x);
      for (let j = 0; j < k; j++) if (Id[j] >= 0) { const a = this.A[Id[j]]; this.loc(a, x, yi); for (let m = 0; m < 2; m++) { y[m] += w[j] / W * yi[m]; sig[m] += 2 * w[j] / W * Math.sqrt(a.V[m]); } }
      return { y, sig, dmin: Dd[0] };
    }
    base(x) {   // la référence : régression linéaire sur les derniers points
      const n = this.Bx.length, d = 5, A = new Float64Array(25), B = new Float64Array(10);
      for (let r = 0; r < n; r++) { const z = [...this.Bx[r], 1]; for (let i = 0; i < d; i++) { for (let j = 0; j < d; j++) A[i * d + j] += z[i] * z[j]; for (let m = 0; m < 2; m++) B[i * 2 + m] += z[i] * this.By[r][m]; } }
      for (let i = 0; i < d; i++) A[i * d + i] += 1e-3; const Ai = inverse(A, d), z = [...x, 1], y = [0, 0];
      for (let m = 0; m < 2; m++) for (let i = 0; i < d; i++) { let w = 0; for (let j = 0; j < d; j++) w += Ai[i * d + j] * B[j * 2 + m]; y[m] += z[i] * w; }
      return y;
    }
    forme(a, x) {   // Welford
      const d = this.d, n = a.n + 1, mu0 = [...a.mu]; for (let i = 0; i < d; i++) a.mu[i] = mu0[i] + (x[i] - mu0[i]) / n;
      for (let i = 0; i < d; i++) for (let j = 0; j < d; j++) a.S[i * d + j] = (a.S[i * d + j] * (n - 1) + (x[i] - mu0[i]) * (x[j] - a.mu[j])) / n;
      a.Si = this.inv(a.S); a.n = n;
    }
    modele(a, x, y) {   // moindres carrés récursifs
      const z = [...x, 1], P = a.P, Pz = [0, 0, 0, 0, 0]; let den = 1;
      for (let i = 0; i < 5; i++) { for (let j = 0; j < 5; j++) Pz[i] += P[i * 5 + j] * z[j]; den += z[i] * Pz[i]; }
      const g = Pz.map(p => p / den), yl = this.loc(a, x, [0, 0]);
      for (let m = 0; m < 2; m++) for (let i = 0; i < 5; i++) a.T[m * 5 + i] += (y[m] - yl[m]) * g[i];
      for (let i = 0; i < 5; i++) for (let j = 0; j < 5; j++) P[i * 5 + j] -= g[i] * Pz[j];
    }
    conf(a, c) { a.C = (1 - this.lam) * a.C + this.lam * Math.tanh(this.ksteep * c); }
    cree() {   // un nouvel agent, ajusté sur les derniers points
      if (this.A.length >= this.N) return;
      const n = this.Nini, X = this.Bx.slice(-n), Y = this.By.slice(-n), d = this.d, mu = [0, 0, 0, 0], S = new Float64Array(16), Z = X.map(x => [...x, 1]);
      X.forEach(x => x.forEach((v, i) => mu[i] += v / n));
      X.forEach(x => { for (let i = 0; i < d; i++) for (let j = 0; j < d; j++) S[i * d + j] += (x[i] - mu[i]) * (x[j] - mu[j]) / n; });
      const ZZ = new Float64Array(25); Z.forEach(z => { for (let i = 0; i < 5; i++) for (let j = 0; j < 5; j++) ZZ[i * 5 + j] += z[i] * z[j]; }); for (let i = 0; i < 5; i++) ZZ[i * 5 + i] += 1 / this.rls;
      const P = inverse(ZZ, 5), Tm = new Float64Array(10);
      for (let m = 0; m < 2; m++) for (let i = 0; i < 5; i++) { let w = 0; for (let j = 0; j < 5; j++) { let zy = 0; Z.forEach((z, r) => zy += z[j] * Y[r][m]); w += P[i * 5 + j] * zy; } Tm[m * 5 + i] = w; }
      const a = { mu, S, Si: this.inv(S), T: Tm, P, n, C: 0, V: [0, 0] };
      const r = [0, 0]; Z.forEach((z, q) => { const yl = this.loc(a, X[q], [0, 0]); for (let m = 0; m < 2; m++) r[m] += (Y[q][m] - yl[m]) ** 2; });
      a.V = r.map(x => x / n * n / Math.max(n - 5, 1)); this.A.push(a); this.ni = 0;
    }
    apprend(x, y) {
      this.Bx.push(x); this.By.push(y); if (this.Bx.length > this.Nshort) { this.Bx.shift(); this.By.shift(); } this.nb++; this.ni++;
      const A = this.A, d2 = A.map(a => this.d2(a, x)), V = d2.map(d => d <= this.seuil), nv = V.filter(Boolean).length;
      let proche = -1; d2.forEach((d, i) => { if (proche < 0 || d < d2[proche]) proche = i; });
      const yb = this.base(x), nrm = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]), Eb = nrm(yb, y) + 1e-9;
      const Yl = A.map(a => this.loc(a, x, [0, 0])), Ei = Yl.map(q => nrm(q, y));
      // chaque agent voisin (ou le plus proche) mesure sa propre erreur sur ce point, avant toute mise à jour
      A.forEach((a, i) => { if (nv > 0 ? V[i] : i === proche) for (let m = 0; m < 2; m++) a.V[m] = (1 - this.aV) * a.V[m] + this.aV * (y[m] - Yl[i][m]) ** 2; });
      if (nv === 0) {   // incompétence
        if (!A.length) { if (this.ni >= this.Nini) this.cree(); }
        else { const a = A[proche], dp = (Eb - Ei[proche]) / Eb; if (dp > 0) { this.forme(a, x); this.modele(a, x, y); this.conf(a, dp); } else { this.conf(a, dp); if (this.ni >= this.Nini) this.cree(); } }
      } else if (nv === 1) {   // spécialisation
        const i = V.indexOf(true), a = A[i], dp = (Eb - Ei[i]) / Eb; if (dp > 0) { this.forme(a, x); this.modele(a, x, y); } this.conf(a, dp);
      } else {   // imprécision : un agent utile au groupe se déplace, un agent nuisible apprend
        const ph = d2.map((d, i) => V[i] ? Math.exp(-d / (2 * this.l ** 2)) : 0), s = ph.reduce((p, q) => p + q, 0), sy = [0, 0];
        ph.forEach((p, i) => { sy[0] += p * Yl[i][0]; sy[1] += p * Yl[i][1]; });
        const e = nrm([sy[0] / s, sy[1] / s], y) + 1e-9;
        A.forEach((a, i) => {
          if (!V[i]) return; const r = Math.max(s - ph[i], 1e-300), ym = [(sy[0] - ph[i] * Yl[i][0]) / r, (sy[1] - ph[i] * Yl[i][1]) / r], Da = (nrm(ym, y) - e) / e;
          if (Da > 0) this.forme(a, x); else if (Da < 0) this.modele(a, x, y); this.conf(a, Da);
        });
      }
      // inutilité : les voisins dont la confiance est trop basse disparaissent (jamais le dernier)
      this.A = A.filter((a, i) => !(V[i] && a.C < this.tau && A.length > 1));
    }
  }

  // ---------------------------------------------------------------- le modèle des agents, pas à pas (conseil.pas)
  const entree = (v, up, u, p) => [v / ECH[0], up / ECH[1], u / ECH[2], p / ECH[3]];
  function pas(K, v, up, u, p, eps0) {
    const { y, sig, dmin } = K.predit(entree(v, up, u, p)), g = Math.exp(-Math.max(dmin - K.seuil, 0) / K.seuil);
    const dv = g * y[0] * EY[0], e = g * y[1] * EY[1], x = v + dv;
    return { v: x > 0 ? x : (Math.exp(5 * x) - 1) / 5, e, ev: (g * sig[0] + (1 - g) * eps0[0]) * EY[0], g };
  }

  // ---------------------------------------------------------------- les criticités (explicites)
  const clip = x => Math.max(0, Math.min(1, x));
  function criticites(q) {
    return { progres: clip(1 - q.v / Math.max(q.vdes, 1)), energie: clip(q.conso / CONSO_REF - .5), confort: clip(Math.max(Math.abs(q.a) / 2, Math.abs(q.j) / 3)),
             surete: clip(1 - q.jeu / 10), connaissance: clip(1 - q.gamma) };
  }

  // ---------------------------------------------------------------- le conseil : plans échantillonnés, vérifiés avec leur marge
  const NOEUDS = [0, 2, 5, 10, 19];
  function deplie(k) { const U = new Float64Array(T); for (let i = 0; i < T; i++) { let j = 0; while (j < NOEUDS.length - 2 && i > NOEUDS[j + 1]) j++; const f = (i - NOEUDS[j]) / (NOEUDS[j + 1] - NOEUDS[j]); U[i] = Math.max(ULO, Math.min(UHI, k[j] * (1 - f) + k[j + 1] * f)); } return U; }
  class Conseil {
    constructor(L) { this.L = L; this.k = [0, 0, 0, 0, 0]; this.arrets = new Map(); this.bloque = null; this.immobile = 0; this.crit = { progres: 0, energie: 0, confort: 0, surete: 0, connaissance: 1 }; this.rng = new Rng(L.R.graine + 77); }
    deroule(U, v0, up0, s0) {
      const L = this.L, V = new Float64Array(T), S = new Float64Array(T), E = new Float64Array(T), Mv = new Float64Array(T), Ms = new Float64Array(T), g = new Float64Array(T);
      let v = v0, up = up0, s = s0, mv = 0, ms = 0;
      for (let k = 0; k < T; k++) {
        const r = pas(L.K, v, up, U[k], interp(L.R.pente, s), L.eps0); s += (v + r.v) / 2 * DT; v = r.v; up = U[k];
        mv += r.ev; ms += mv * DT; V[k] = v; S[k] = s; E[k] = r.e; Mv[k] = mv; Ms[k] = ms; g[k] = r.g;
      }
      return { U, V, S, E, Mv, Ms, g };
    }
    // le jeu de chaque contrainte de sûreté avec la fraction a de la marge (négatif : violée), et les plus serrées
    jeux(p, a, serrees) {
      const L = this.L, M = L.M, { V, S, Mv, Ms } = p; let min = Infinity; this.deficit = 0;
      const row = (b, nom) => { if (b < min) min = b; if (b < 0) this.deficit -= b; if (serrees && b < .5) serrees.add(nom); };
      for (let k = 0; k < T; k++) row(fen(L.Rg.vmax, (k ? S[k - 1] : M.s) - a * Ms[k], S[k] + a * Ms[k] + 5) - V[k] - a * Mv[k], 'vitesse');
      for (const I of M.inters()) {
        const q = I.s - 3; if (q < M.s - 1) continue;
        if (I.type === 'stop') { if ((this.arrets.get(I) || 0) >= 2) continue; for (let k = 0; k < T; k++) row(q - S[k] - a * Ms[k], 'stop'); }
        else if (I.type === 'feu') {
          const rouge = []; for (let k = 0; k < T; k++) if (feu(I, M.t + (k + 1) * DT)[0] !== 'vert') rouge.push(k);
          if (!rouge.length) continue; const kr = rouge[0];
          if (kr > 0 && S[kr] - a * Ms[kr] >= q + 1) row(S[kr - 1] - a * Ms[kr - 1] - q, 'feu');
          else for (const k of rouge) row(q - S[k] - a * Ms[k], 'feu');
        }
      }
      // céder (voitures qui croisent, piétons) : passer en entier avant la fenêtre occupée (± MARGE_T), ou rester avant
      for (const cf of L.conf) {
        if (M.s > cf.p_in + 1) continue;   // engagé (la zone commence 1 m après la ligne) : rien à décider
        const pin = Math.max(cf.p_in, M.s), occ = []; for (let k = 0; k < T; k++) { const tk = M.t + (k + 1) * DT; if (tk >= cf.t0 - MARGE_T && tk <= cf.t1 + MARGE_T) occ.push(k); }
        if (!occ.length) continue; const kr = occ[0];
        if (kr > 0 && S[kr - 1] - a * Ms[kr - 1] >= cf.p_out - .5) row(S[kr - 1] - a * Ms[kr - 1] - cf.p_out, 'cede');
        else for (const k of occ) row(pin - S[k] - a * Ms[k], 'cede');
      }
      const dv = M.devant();
      if (dv) { const [gap, vl] = dv; for (let k = 0; k < T; k++) { const Lk = M.s + gap + vl * DT * k + vl * vl / (2 * BLEAD) - D0, vv = V[k] + a * Mv[k]; row(Lk - (S[k] + a * Ms[k] + REACTION * vv + vv * vv / (2 * BEGO)), 'devant'); } }
      return min;
    }
    cout(p, up, w) {
      const L = this.L, { U, V, S, E } = p; let c = 0, e = 0;
      for (let k = 0; k < T; k++) { const d = at(L.Rg.vdes, S[k]) - V[k]; if (d > 0) c += w.progres * d * d; e += E[k]; c += w.confort * U[k] * U[k] / 4 + w.acoups * (U[k] - (k ? U[k - 1] : up)) ** 2 / 4; }
      const [al, be] = L.vt; e -= al * V[T - 1] ** 2 + be * interp(L.R.z, S[T - 1]);   // ce que le plan laisse en fin d'horizon
      return c + w.energie * e / 10;
    }
    decide(v, up) {
      const L = this.L, M = L.M, w = {}; L.conf = M.conflits(M.s, v); for (const k in POIDS) w[k] = POIDS[k] * (1 + 2 * (this.crit[k === 'acoups' ? 'confort' : k] || 0));
      const juge = k => {
        const p = this.deroule(deplie(k), v, up, M.s); p.k = k; p.cout = this.cout(p, up, w);
        p.jeu1 = this.jeux(p, 1); p.niveau = p.jeu1 >= 0 ? 0 : this.jeux(p, .5) >= 0 ? 1 : (p.jeu0 = this.jeux(p, 0)) >= 0 ? 2 : 3;
        // intenable même sans marge : on garde le plan qui dépasse le moins, toutes contraintes additionnées (comme les écarts du QP)
        if (p.niveau === 3) p.def0 = this.deficit;
        p.score = p.niveau * 1e6 + (p.niveau === 3 ? p.def0 * 1e3 : 0) + p.cout; return p;
      };
      // des profils simples (rester, freiner, accélérer), le plan d'avant décalé d'un pas, et des variations autour
      const prec = [...this.k], cands = [];
      for (const c of [-4, -3, -2, -1.5, -1, -.6, -.3, 0, .3, .6, 1, 1.5, 2]) cands.push([c, c, c, c, c]);
      for (const b of [-1, -2, -3]) cands.push([b, b, 0, 0, 0]);
      cands.push([.8, .8, .4, 0, 0], prec);
      for (let i = 0; i < 24; i++) cands.push(prec.map(x => x + this.rng.normal(0, .6)));
      for (let i = 0; i < 12; i++) cands.push(prec.map(x => x + this.rng.normal(0, .15)));   // la continuité : de petites retouches
      if (v < 1 && at(L.Rg.vdes, M.s) > 3) cands.push([.8, .8, .8, .5, 0], [1.2, 1, .6, .2, 0]);   // à l'arrêt, des plans qui démarrent
      let P = cands.map(juge).sort((a, b) => a.score - b.score), n = P.length;
      // un tour de l'entropie croisée autour des meilleurs
      const elites = P.slice(0, 6);
      for (let i = 0; i < 30; i++) { const e = elites[i % elites.length]; P.push(juge(e.k.map(x => Math.max(ULO, Math.min(UHI, x + this.rng.normal(0, .25)))))); }
      n += 30; P.sort((a, b) => a.score - b.score);
      let best = P[0];
      // le premier pas sort de la région des agents (l'optimiseur a choisi une consigne qu'ils n'ont pas vue) alors que le plan
      // tenait sa marge : avant de rendre la main, on ramène la première consigne vers la dernière jouée, couverte ; on garde
      // le premier plan dont le premier pas est couvert et qui tient toujours sa marge. En repli, on ne le fait pas : freiner
      // moins fort pour rester en terrain connu serait pire.
      if (best.g[0] < .5 && best.niveau === 0) {
        for (const f of [.75, .5, .25, 0]) {
          const k = [f * best.k[0] + (1 - f) * up, ...best.k.slice(1)], q = juge(k); n++;
          if (q.g[0] >= .5 && q.niveau === 0) { best = q; best.rapproche = 1 - f; break; }
        }
      }
      const serrees = new Set(); this.jeux(best, 1, serrees);
      this.k = NOEUDS.map(i => best.U[Math.min(i + 1, T - 1)]);   // le plan retenu, décalé d'un pas, pour le pas suivant
      const statut = best.niveau === 0 ? 'garanti' : best.niveau === 1 ? 'repli 0.5' : best.niveau === 2 ? 'repli 0' : 'intenable';
      return { best, statut, jeu: Math.min(best.jeu1, 10), serrees: [...serrees].sort(), essais: n, garantis: P.filter(p => p.niveau === 0).length, autres: P.slice(1, 40) };
    }
  }

  // ---------------------------------------------------------------- la sûreté réalisée, et le contrefactuel
  function violations(L, M, s_av, vs, dev, v2) {
    const viol = [];
    if (v2 > fen(L.Rg.vmax, s_av, M.s) + .3) viol.push('vitesse');
    if (dev && dev[0] < Math.max(v2 * .5, 2)) viol.push('devant');
    for (const I of M.R.inters) { const q = I.s - 3; if (s_av <= q && q < M.s) { if (I.type === 'feu' && feu(I, M.t)[0] === 'rouge') viol.push('feu rouge'); if (I.type === 'stop' && Math.min(...vs) > 1) viol.push('stop'); } }
    viol.push(...M.occupe(s_av, M.s, M.t - DT, M.t));
    return viol;
  }
  function contrefactuel(L, M0, U, vs) {
    const M = M0.clone(); vs = [...vs];
    for (let k = 0; k < Math.min(8, U.length); k++) {
      const s_av = M.s, dev = M.devant(); M.step(U[k]); const v2 = M.etat[0]; vs = [...vs.slice(-6), v2];
      if (violations(L, M, s_av, vs, dev, v2).length) return true; if (M.fini) break;
    }
    return false;
  }

  // ---------------------------------------------------------------- l'état en direct
  const neuf = () => ({ agents: new KCell(), vus: { dv: [], e: [] }, XtX: new Float64Array(16), Xty: new Float64Array(4), nvt: 0, trajets: 0 });
  const KS = { ve: neuf(), essence: neuf() }; let K = KS.ve;   // des agents par voiture : ils n'apprennent pas la même chose
  function vehicule(v) { VEH = v; EY = v === 've' ? [1, 20] : [1, 40]; CONSO_REF = v === 've' ? 160 : 500; K = KS[v]; }
  let L = null;
  const vide = mode => ({ mode, t: [], s: [], v: [], u: [], qui: [], statut: [], e: [], a: [], gamma: [], devant: [], viol: [], crit: [], serrees: [], demandes: [], plan: [], essais: [], pietons: [], cede: [], rapport: [] });
  const zones = (M, v) => M.conflits(M.s, v).map(c => [+c.p_in.toFixed(1), +c.p_out.toFixed(1), +c.t0.toFixed(2), +c.t1.toFixed(2), c.nature]);
  function eps0() {
    const q = (a, p) => { if (a.length < 40) return null; const b = [...a].sort((x, y) => x - y); return b[Math.floor(p * (b.length - 1))]; };
    const dv = q(K.vus.dv, .95), e = q(K.vus.e, .95); return [dv === null ? 1 : dv / EY[0], e === null ? 1 : e / EY[1]];
  }
  function vt() {   // ce que coûte d'acquérir vitesse et altitude, appris sur les pas vus (moindres carrés)
    if (K.nvt < 80) return [0, 0];
    const A = Float64Array.from(K.XtX); for (let i = 0; i < 4; i++) A[i * 4 + i] += 1e-6; const Ai = inverse(A, 4), c = [0, 0, 0, 0];
    for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) c[i] += Ai[i * 4 + j] * K.Xty[j];
    return [Math.max(c[0], 0), Math.max(c[1], 0)];
  }
  function observe(v, v2, z1, z2, e) {
    K.vus.dv.push(Math.abs(v2 - v)); K.vus.e.push(Math.abs(e)); if (K.vus.dv.length > 6000) { K.vus.dv.shift(); K.vus.e.shift(); }
    const x = [v2 * v2 - v * v, z2 - z1, DT, ((v + v2) / 2) ** 3 * DT]; for (let i = 0; i < 4; i++) { for (let j = 0; j < 4; j++) K.XtX[i * 4 + j] += x[i] * x[j]; K.Xty[i] += x[i] * e; } K.nvt++;
  }
  function affichage(R, Rg) {   // la route vue par la page : tous les 2 m, comme le trajet enregistré
    const pick = a => { const r = []; for (let i = 0; i < R.n; i += 2) r.push(a[i]); return r; };
    return { n: R.n, x: pick(R.x), y: pick(R.y), z: pick(R.z), cap: pick(R.cap), kappa: pick(R.kappa), vlim: pick(R.vlim), vmax: pick(Rg.vmax), vdes: pick(Rg.vdes), inters: R.inters, passages: R.passages.map(P => P.s) };
  }

  const tmax = R => Math.max(900, R.n * .3);
  function conducteurSeul(R, Rg, graine) {   // le même trajet, le conducteur seul (les agents ne regardent pas)
    const M = new Monde(R, graine, VEH), J = vide('conducteur'), cond = new Conducteur(R, new Rng(graine + 1), { monde: M }); let ap = 0, conso = .94 * CONSO_REF;
    const Lc = { R, Rg, M };
    while (!M.fini && M.t < tmax(R)) {
      const v = M.etat[0], u = cond.decide(M.s, v, M.t, M.devant()), s_av = M.s, dev = M.devant(), cz = zones(M, v), [E, aeff] = M.step(u), v2 = M.etat[0];
      conso = .98 * conso + .02 * (E / 3.6 / Math.max(M.s - s_av, .05));
      const viol = violations(Lc, M, s_av, [...J.v.slice(-6), v], dev, v2);
      const crit = criticites({ v: v2, vdes: at(Rg.vdes, M.s), conso, a: aeff, j: (aeff - ap) / DT, jeu: 10, gamma: 0 }); ap = aeff;
      J.t.push(M.t); J.s.push(M.s); J.v.push(v2); J.u.push(u); J.qui.push('conducteur'); J.statut.push('conducteur'); J.e.push(E / 1e3); J.a.push(aeff); J.gamma.push(0);
      J.devant.push(dev); J.viol.push(viol); J.crit.push(crit); J.serrees.push([]); J.plan.push(null); J.essais.push(null); J.pietons.push(M.scene()); J.cede.push(cz); J.rapport.push(M.rapport);
    }
    J.duree = M.t; J.distance = M.s; return J;
  }

  function nouvelle(graine, km = 4, veh = VEH) {
    vehicule(veh);
    const R = route(graine, km * 1000), Rg = carte(R), M = new Monde(R, graine, veh);
    L = { R, Rg, M, K: K.agents, graine, cond: new Conducteur(R, new Rng(graine + 1), { monde: M }), J: vide('partage'), up: 0, ap: 0, conso: .94 * CONSO_REF, rendu: 99, eps0: eps0(), vt: vt() };
    L.C = new Conseil(L); L.Jc = conducteurSeul(R, Rg, graine);
    L.D = { route: affichage(R, Rg), dt: DT, T, graine, vehicule: veh, conducteur: L.Jc, partage: L.J, direct: true };
    K.trajets++; return L.D;
  }

  function avance() {   // un pas du trajet partagé : le système conseille, le conducteur suit ou reprend la main
    const { M, C, J, cond } = L; if (M.fini || M.t >= tmax(L.R)) return false;
    if (J.t.length % 40 === 0) { L.eps0 = eps0(); L.vt = vt(); }
    const v = M.etat[0], ud = cond.decide(M.s, v, M.t, M.devant()), info = C.decide(v, L.up), U = info.best.U;
    // le système rend la main s'il ne sait pas (premier pas hors de ses agents), ou si aucun plan ne tient la sûreté, même sans marge
    let sait = info.best.g[0] >= .5 && info.best.niveau < 3;
    const ouvert = M.inters().filter(I => I.type === 'stop' && (C.arrets.get(I) || 0) < 2 && I.s - 3 - M.s > 6 && I.s - 3 - M.s < 30);
    C.immobile = v < .5 ? C.immobile + DT : 0;
    // bloqué : arrêté depuis plus de 3 s sans rien qui le retienne (feu rouge ou orange proche, véhicule de devant proche,
    // ligne d'un stop pas encore marqué à moins de 6 m) ; sa marge lui interdit d'avancer avec garantie. Il rend la main
    // jusqu'à l'arrêt marqué (stop), ou jusqu'à ce que le conducteur ait relancé la voiture (3 m/s)
    const dvt = M.devant(), tient = M.inters().some(I => { const d = I.s - 3 - M.s; return d > -1 && ((I.type === 'feu' && d < 40 && feu(I, M.t)[0] !== 'vert') || (I.type === 'stop' && d < 6 && (C.arrets.get(I) || 0) < 2)); }) || (dvt && dvt[0] < 15) || L.conf.some(c => c.p_in - M.s < 15 && c.t0 - M.t < 8);   // on cède : quelqu'un arrive ou passe
    if (C.immobile > 3 && !tient && !C.bloque) C.bloque = ouvert.length ? ouvert[0] : 'marge';
    if (C.bloque && (C.bloque === 'marge' ? v > 3 : (C.arrets.get(C.bloque) || 0) >= 2)) C.bloque = null;
    sait = sait && !C.bloque;
    const reprend = sait && Math.min(info.best.g[0], info.best.g[1], info.best.g[2]) >= .5 && L.rendu >= 4;
    let u, qui;
    if (sait && (!J.qui.length || J.qui.at(-1) === 'systeme' || reprend)) { u = U[0]; qui = 'systeme'; L.rendu = 0; } else { u = ud; qui = 'conducteur'; L.rendu++; }
    for (const I of M.inters()) if (I.type === 'stop' && Math.abs(I.s - 3 - M.s) < 6 && v < .5) C.arrets.set(I, (C.arrets.get(I) || 0) + DT);
    const demande = qui === 'conducteur' && J.qui.length && J.qui.at(-1) === 'systeme', M0 = demande ? M.clone() : null, bloc = !!C.bloque;
    const cz = zones(M, v), pente = M.pente(), s_av = M.s, dev = M.devant(), z1 = interp(L.R.z, M.s), prev = pas(L.K, v, L.up, u, pente, L.eps0);
    const [E, aeff] = M.step(u), v2 = M.etat[0];
    L.K.apprend(entree(v, L.up, u, pente), [(v2 - v) / EY[0], E / 1e3 / EY[1]]); observe(v, v2, z1, interp(L.R.z, M.s), E / 1e3);
    const viol = violations(L, M, s_av, [...J.v.slice(-6), v], dev, v2);
    if (demande) J.demandes.push({ i: J.t.length, blocage: bloc, utile: contrefactuel(L, M0, U, [...J.v.slice(-6), v]) });
    L.conso = .98 * L.conso + .02 * (E / 3.6 / Math.max(M.s - s_av, .05));
    const crit = criticites({ v: v2, vdes: at(L.Rg.vdes, M.s), conso: L.conso, a: aeff, j: (aeff - L.ap) / DT, jeu: info.jeu, gamma: prev.g }); L.ap = aeff; C.crit = crit;
    const r = (a, n) => Array.from(a, x => +x.toFixed(n)), b = info.best;
    J.t.push(M.t); J.s.push(M.s); J.v.push(v2); J.u.push(u); J.qui.push(qui); J.statut.push(info.statut); J.e.push(E / 1e3); J.a.push(aeff); J.gamma.push(prev.g);
    J.devant.push(dev); J.viol.push(viol); J.crit.push(crit); J.serrees.push(info.serrees);
    J.plan.push({ V: r(b.V, 3), S: r(b.S, 2), Mv: r(b.Mv, 3), g: r(b.g, 2), U: r(b.U, 2), x: entree(v, L.up, u, pente), autres: info.autres.slice(0, 24).map(p => ({ V: r(p.V, 2), S: r(p.S, 1), ok: p.niveau === 0 })) });
    J.essais.push({ n: info.essais, garantis: info.garantis }); J.pietons.push(M.scene()); J.cede.push(cz); J.rapport.push(M.rapport);
    L.up = u; if (M.fini || M.t >= tmax(L.R)) { J.duree = M.t; J.distance = M.s; }
    return true;
  }

  function chiffres(J) {
    const n = J.t.length || 1, a = J.a, D = J.demandes || []; let jk = 0; for (let i = 1; i < a.length; i++) jk += ((a[i] - a[i - 1]) / DT) ** 2;
    const dist = J.s.at(-1) || 1, E = J.e.reduce((p, q) => p + q, 0);
    return { duree: J.t.at(-1) || 0, distance: dist, kwh100: E / 3.6 / dist * 1e2, l100: E * 1e3 / PCI / dist * 1e5, systeme: J.qui.filter(q => q === 'systeme').length / n, garantis: J.statut.filter(s => s === 'garanti').length / n,
             hors_surete: J.viol.filter(v => v.length).length, hors_surete_systeme: J.viol.filter((v, i) => v.length && J.qui[i] === 'systeme').length,
             acoups: Math.sqrt(jk / Math.max(a.length - 1, 1)), demandes: D.length, utiles: D.filter(d => d.utile).length, fausses: D.filter(d => !d.utile && !d.blocage).length,
             blocages: D.filter(d => d.blocage).length, manquees: J.viol.filter((v, i) => v.length && J.qui[i] === 'systeme').length };
  }

  return { nouvelle, avance, chiffres, oublie: () => { KS[VEH] = neuf(); K = KS[VEH]; },
           agents: () => K.agents, trajets: () => K.trajets, etat: () => L, fini: () => !L || L.M.fini || L.M.t >= tmax(L.R), ECH, ey: () => EY, PCI, vehicule: () => VEH,
           outils: { Rng, route, carte, voiture, KCell, inverse, feu, cherche, ent, at, fen, interp, VE } };   // pour la version 4 (vitesse4/page/direct4.js)
})();
