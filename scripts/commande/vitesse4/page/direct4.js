// La version 4 en direct dans le navigateur : le monde de vitesse4/monde.py (voies, tout le trafic, changements de voie),
// le conducteur de l'égo, et les agents contraintes de vitesse4/conseil.py. Repris du direct de la version 3 (Direct, dans
// vitesse/page/direct.js) : la route, la physique des deux voitures, l'agent « voiture » (kCELL) et la recherche du plan par
// échantillonnage (au lieu du QP linéarisé de Python), chaque plan vérifié exactement, avec sa marge, contre tous les agents.
// Les tirages au hasard ne sont pas ceux de numpy : les routes ne sont pas celles de Python.
const Direct4 = (() => {
  if (typeof Direct === 'undefined' || !Direct.outils) return null;
  const { Rng, route: route3, carte, voiture, KCell, inverse, feu, cherche, at, fen, interp, VE } = Direct.outils;
  const DT = .5, T = 20, ULO = -4, UHI = 2, LV = 3.5, LONG = 4.5, LARGEUR = 7, DUREE = 4.2, CLIGNOTANT = 1.5, VUE_AV = 150, VUE_AR = 80, PCI = 32e6;
  const NCHG = Math.ceil(DUREE / DT), MARGE_T = 1;
  // R157 (annexe 3, tableau 3 ; § 5.2.3.3 ; § 5.2.6.7.2.1) et Code de la route (R412-12), comme vitesse4/conseil.py
  const REACTION = .75, BEGO = 6, BLEAD = 7, D0 = 2, REPRISE = 6, INS_A = 3, INS_B = .4, INS_C = 1, AMAX_AUTRE = 2.5, EYO = 1.5;
  const VT = [2, 2.78, 5.56, 8.33, 11.11, 13.89, 16.67], TG = [1, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6];
  const temps_min = v => { if (v > 16.67 + 1e-9) return 2; if (v <= VT[0]) return TG[0]; for (let i = 1; i < VT.length; i++) if (v <= VT[i]) return TG[i - 1] + (TG[i] - TG[i - 1]) * (v - VT[i - 1]) / (VT[i] - VT[i - 1]); return 1.6; };
  const dmin = v => Math.max(v * temps_min(v), 2);
  const ECHELLE = { vitesse: 3, stop: 10, feu: 10, devant: 10, distance: 10, cede: 10, insertion: 10, voie: 10 };
  const POIDS = { progres: .3, energie: .25, confort: 10, acoups: 6, gene: 2, changement: 1.5, droite: .3, place: 8 };
  const RANG = { garanti: 0, 'repli 0.5': 2, 'repli 0': 3, intenable: 4 };
  const TYPES = { voiture: { L: 4.5, vf: [.9, 1.12], T: [.8, 1.8], amax: [1.2, 2.2], b: [1.5, 2.5], vmax: 50 },
                  camion: { L: 12, vf: [.85, .95], T: [1.6, 2.2], amax: [.6, .9], b: [1.2, 1.8], vmax: 24 },
                  velo: { L: 1.8, vf: [.7, 1], T: [1, 1.5], amax: [.6, 1], b: [1.5, 2], vmax: 6.5 } };
  const TY = { voiture: 0, camion: 1, velo: 2 };
  const ex = (rng, echelle) => -Math.log(Math.max(1 - rng.u(), 1e-12)) * echelle;
  const clip = (x, a, b) => Math.max(a, Math.min(b, x));
  const bit = k => 1 << k, masque = (k, c) => bit(k) | (c === null ? 0 : bit(c));
  const apres = (a, x) => { let lo = 0, hi = a.length; while (lo < hi) { const m = (lo + hi) >> 1; if (a[m] <= x) lo = m + 1; else hi = m; } return lo; };   // searchsorted 'right'

  // ---------------------------------------------------------------- la route à voies (monde.route)
  function route(graine, longueur) {
    const R = route3(graine, longueur), n = R.n, rng = new Rng(70000 + graine), vk = i => R.vlim[i] * 3.6;
    const imin = new Int8Array(n), imax = new Int8Array(n), dens = new Float64Array(n), zones = [];
    let lo = 0, nv = 0, z0 = 0;
    while (z0 < n) {
      const z1 = Math.min(n, z0 + Math.floor(rng.unif(600, 1500))), w = []; for (let i = z0; i < z1; i++) w.push(vk(i)); w.sort((a, b) => a - b);
      const vz = w.length % 2 ? w[(w.length - 1) / 2] : (w[w.length / 2 - 1] + w[w.length / 2]) / 2;
      const nn = vz <= 50 ? rng.choix([1, 2], [.45, .55]) : vz <= 70 ? rng.choix([1, 2, 3], [.2, .65, .15]) : rng.choix([1, 2], [.3, .7]);
      const lo0 = lo, nv0 = nv;
      if (nv) { if (nn > nv) lo = (rng.u() < .4 && lo >= nn - nv) ? lo - (nn - nv) : lo; else if (nn < nv) lo = rng.u() < .5 ? lo + (nv - nn) : lo; }
      nv = nn; for (let i = z0; i < z1; i++) { imin[i] = lo; imax[i] = lo + nv - 1; }
      if (nv0 - nv === 2) { const zm = Math.min(z1, z0 + 200), a = lo0 + (lo > lo0 ? 1 : 0); for (let i = z0; i < zm; i++) { imin[i] = a; imax[i] = a + nv0 - 2; } }
      const regime = rng.choix(['fluide', 'charge', 'sature'], [.45, .38, .17]), d = { fluide: 7, charge: 18, sature: 32 }[regime] * rng.unif(.8, 1.2);
      for (let i = z0; i < z1; i++) dens[i] = d; zones.push({ s0: z0, s1: z1, voies: nv, regime }); z0 = z1;
    }
    R.inters.forEach((I, j) => { const i = Math.floor(I.s); I.j = j; I.voie_tourne = I.tourne && imax[i] > imin[i] ? (I.tourne > 0 ? imax[i] : imin[i]) : null; });
    const arrets = [];
    for (let c0 = 200; c0 < n - 200; c0 += 250) {
      const c = c0 + rng.unif(-80, 80), i = Math.floor(c);
      if (imax[i] === imin[i] || R.inters.some(I => Math.abs(I.s - c) < 80) || Math.abs(R.kappa[i]) > 1 / 200) continue;
      if (rng.u() < (vk(i) <= 50 ? .35 : .1)) { const t0 = rng.unif(0, 600); arrets.push({ s: c, voie: imin[i], t0, t1: t0 + rng.unif(60, 400) }); }
    }
    for (const P of R.passages) { const i = Math.floor(P.s), nl = imax[i] - imin[i] + 1; P.w = P.w.map(w => w * (nl * LV + 1) / LARGEUR); }
    Object.assign(R, { imin, imax, dens, zones, arrets, ints: R.inters.map(I => I.s), pass_s: R.passages.map(P => P.s) });
    return R;
  }
  const voies = (R, s) => { const i = clip(Math.floor(s), 0, R.n - 1); return [R.imin[i], R.imax[i]]; };
  function voie_ok(R, k, s0, s1) { const i = clip(Math.floor(s0), 0, R.n - 1), j = clip(Math.floor(s1), 0, R.n - 1); for (let q = i; q <= j; q++) if (R.imin[q] > k || R.imax[q] < k) return false; return true; }
  function fin_voie(R, k, s, portee = 400) { const i = clip(Math.floor(s), 0, R.n - 1), j = clip(Math.floor(s + portee), 0, R.n - 1); for (let q = i; q <= j; q++) if (R.imin[q] > k || R.imax[q] < k) return q; return null; }
  function vitesses(R) {
    if (R._vd) return [R._vd, R._vdd];
    const anticipe = kap => { const v = new Float64Array(R.n); for (let i = 0; i < R.n; i++) v[i] = Math.min(R.vlim[i], Math.sqrt(2 / Math.max(Math.abs(kap[i]), 1e-9))); for (let i = R.n - 2; i >= 0; i--) v[i] = Math.min(v[i], Math.sqrt(v[i + 1] ** 2 + 3)); return v; };
    const kd = Float64Array.from(R.kappa); for (const I of R.inters) if (I.tourne) { const a = Math.floor(I.s); for (let i = a; i < Math.min(R.n, a + Math.floor(Math.PI / 2 * 12) + 2); i++) kd[i] = 0; }
    R._vd = anticipe(R.kappa); R._vdd = anticipe(kd); return [R._vd, R._vdd];
  }
  function idm(v, v0, gap, vl, T, s0, amax, b) {
    let a = amax * (1 - (v / Math.max(v0, .1)) ** 4);
    if (gap !== null) { const ss = s0 + Math.max(v * T + v * (v - vl) / (2 * Math.sqrt(amax * b)), 0); a -= amax * (ss / Math.max(gap, .1)) ** 2; }
    return a;
  }

  // ---------------------------------------------------------------- les autres usagers
  class Veh {
    constructor(id, type, s, k, v, rng, R, arret = null) {
      const P = TYPES[type], u = ab => rng.unif(ab[0], ab[1]);
      Object.assign(this, { id, type, L: P.L, s, k, y: k * LV, cible: null, tc: 0, D: 4, clign: null, v, a: 0, dernier: -99, marque: -1, frein: 0, arret, t_fin: null });
      this.vf = u(P.vf); this.T = u(P.T); this.amax = u(P.amax); this.b = u(P.b);
      this.pol = rng.choix([0, .3, .6], [.25, .5, .25]); this.bsafe = this.pol === 0 ? rng.unif(2.5, 4.5) : rng.unif(1.5, 3);
      this.iI = cherche(R.ints, s); this.suit = this.tire(rng, R);
    }
    tire(rng, R) { if (this.iI >= R.inters.length) return true; return rng.u() < (R.inters[this.iI].tourne === 0 ? .85 : .55); }
    msk() { return masque(this.k, this.cible); }
  }

  // ---------------------------------------------------------------- le monde (monde.Monde)
  class Monde {
    constructor(R, graine, veh) {
      Object.assign(this, { R, veh, rng: new Rng(60000 + graine), t: 0, s: 0, etat: [0, 0], fini: false, cible: null, tc: -99, clign: null, ego_marque: -1, pietons: new Map(), vehs: [], nid: 0, rapport: 1, _sous: 0 });
      this.k = voies(R, 0)[0]; this.y = this.k * LV; this.peuple();
    }
    clone() {
      const M = Object.create(Monde.prototype); Object.assign(M, this); M.etat = [...this.etat]; M.rng = this.rng.clone();
      M.pietons = new Map([...this.pietons].map(([k, v]) => [k, { ...v }])); M.vehs = this.vehs.map(V => Object.assign(Object.create(Veh.prototype), V)); return M;
    }
    nouveau(type, s, k, v, arret = null) { const V = new Veh(this.nid++, type, s, k, v, this.rng, this.R, arret); this.vehs.push(V); return V; }
    tireType(s) { const i = clip(Math.floor(s), 0, this.R.n - 1); return this.rng.choix(['voiture', 'camion', 'velo'], this.R.vlim[i] * 3.6 <= 50 ? [.84, .08, .08] : [.86, .14, 0]); }
    libre(s, k, avant = 12, arriere = 12) {
      if ((k === this.k || k === this.cible) && -arriere < this.s - s && this.s - s < avant + LONG) return false;
      return !this.vehs.some(V => (V.msk() & bit(k)) && -arriere < V.s - s && V.s - s < avant + V.L);
    }
    peuple() {
      const [vd] = vitesses(this.R), R = this.R;
      for (const z of R.zones) for (let k = R.imin[z.s0]; k <= R.imax[z.s0]; k++) {
        let s = z.s0 + ex(this.rng, 1000 / R.dens[z.s0]);
        while (s < z.s1 - 5) {
          if (voie_ok(R, k, s - 15, s + 15) && Math.abs(s) > 40) { const ty = this.tireType(s); if ((ty !== 'velo' || k === R.imin[Math.floor(s)]) && this.libre(s, k, 15, 15)) this.nouveau(ty, s, k, vd[Math.floor(s)] * this.rng.unif(.6, .9)); }
          s += Math.max(ex(this.rng, 1000 / R.dens[Math.floor(Math.min(s, R.n - 1))]), 12);
        }
      }
    }
    entrees() {
      const R = this.R, [vd] = vitesses(R); let [lo, hi] = voies(R, 5);
      for (let k = lo; k <= hi; k++) if (this.rng.u() < R.dens[5] * vd[5] / 1000 * DT * .8 && this.libre(0, k, 20, 0)) { const ty = this.tireType(0); if (ty !== 'velo' || k === lo) this.nouveau(ty, 0, k, vd[5] * .8); }
      for (const I of R.inters) if (this.rng.u() < DT / 25) { const s = I.s + 8; [lo] = voies(R, s); if (this.libre(s, lo, 25, 25)) this.nouveau(this.tireType(s), s, lo, 3); }
      for (const a of R.arrets) if (a.t0 <= this.t && this.t < a.t0 + DT && this.libre(a.s, a.voie, 5, 5)) this.nouveau('voiture', a.s, a.voie, 0, a).t_fin = a.t1;
    }
    tous() { const L = this.vehs.map(V => [V.s, V.L, V.v, V.msk(), false, V]); L.push([this.s, LONG, this.etat[0], this.egoMsk(), true, null]); return L; }
    egoMsk() { return masque(this.k, this.cible); }
    static meneur(tous, s, ks, soi = null) {
      let b = null;
      for (const [sj, Lj, vj, kj, ego, o] of tous) { if ((ego && soi === null) || (o !== null && o === soi)) continue; if (sj > s && (kj & ks)) { const g = sj - Lj - s; if (!b || g < b[0]) b = [g, vj, ego ? 'ego' : o]; } }
      return b;
    }
    static suiveur(tous, s, L, ks, soi = null) {
      let b = null;
      for (const [sj, , vj, kj, ego, o] of tous) { if ((ego && soi === null) || (o !== null && o === soi)) continue; if (sj <= s && (kj & ks)) { const g = s - L - sj; if (!b || g < b[0]) b = [g, vj, ego ? 'ego' : o]; } }
      return b;
    }
    static engage(c, s, v) { return c - s < 0 || v * v / 5 > c - s - 1; }
    obstacle(s, v, k, suit, marque, iI, amax) {
      const R = this.R; let dm = null; const prend = d => { if (d !== null && d >= -1 && d <= 200 && (dm === null || d < dm)) dm = d; };
      for (const j of [iI, iI + 1]) {
        if (j >= R.inters.length) break; const I = R.inters[j], d = I.s - 3 - s; if (d < -1 || d > 200) continue;
        if (I.type === 'feu') { const [c, reste] = feu(I, this.t); if (c === 'rouge' || (c === 'orange' && v * v / 6 < d + .5) || (c === 'vert' && reste < 2 && d > v * reste + 5 && v * v / 6 < d)) prend(d); }
        else if (I.type === 'stop' && marque < j) prend(d);
        if (I.voie_tourne !== null && suit && k !== I.voie_tourne) prend(d - 8);
        if ((I.type === 'cedez' || I.type === 'stop') && d < 60 && !(v * v / 8 > d + 1)) {
          const p_out = I.s + LARGEUR / 2 + 6, ta = v > 3 ? d / Math.max(v, 1) : Math.sqrt(2 * Math.max(d, 0) / amax), tl = ta + (p_out - I.s + 3) / Math.max(v, 3);
          for (let m = cherche(I.tc, this.t - 3); m < I.tc.length && I.tc[m] < this.t + 20; m++) { const t1 = I.tc[m] + (LARGEUR + LONG) / I.vc[m]; if (I.tc[m] - 1 < this.t + tl && t1 + 1 > this.t + ta) { prend(Math.max(d, .1)); break; } }
        }
      }
      const fv = fin_voie(R, k, s, 250); if (fv !== null) prend(fv - s - 2);
      const ip = cherche(R.pass_s, s - 1);
      if (ip < R.passages.length) {
        const P = R.passages[ip], d = P.s - 1 - s;
        if (d >= 0 && d < 60 && !Monde.engage(P.s, s, v)) for (let m = cherche(P.ta, this.t - 300); m < apres(P.ta, this.t + 2); m++) {
          const st = this.pietons.get(ip * 100000 + m); if ((!st && P.ta[m] <= this.t + 2) || (st && (st.etat === 'attente' || st.etat === 'traverse'))) { prend(Math.max(d, .1)); break; }
        }
      }
      return dm;
    }
    bouge() {
      const R = this.R, [vd, vdd] = vitesses(R), n = R.n; let tous = this.tous(); const dec = [];
      for (const V of this.vehs) {
        if (V.arret) { dec.push(0); continue; }
        const i = clip(Math.floor(V.s), 0, n - 1), v0 = V.type === 'velo' ? 6.5 * V.vf : Math.min((V.suit ? vd : vdd)[i] * V.vf, TYPES[V.type].vmax);
        const m = Monde.meneur(tous, V.s, V.msk(), V); let a = idm(V.v, v0, m ? m[0] : null, m ? m[1] : 0, V.T, 2, V.amax, V.b);
        if (V.pol > 0 || V.v < 6) for (const [sj, Lj, vj, , ego, o] of tous) {   // il laisse s'insérer devant lui qui clignote vers sa voie
          const cj = ego ? this.clign : o.clign; if (o === V || cj !== V.k || !(sj - V.s > 0 && sj - V.s < 25) || sj - Lj - V.s < 1.5) continue;
          a = Math.min(a, idm(V.v, v0, sj - Lj - V.s, vj, V.T, 1, V.amax, V.b));
        }
        const d = this.obstacle(V.s, V.v, V.cible === null ? V.k : V.cible, V.suit, V.marque, V.iI, V.amax); if (d !== null) a = Math.min(a, idm(V.v, v0, d, 0, V.T, 1, V.amax, V.b));
        if (V.frein > this.t) a = Math.min(a, -5); else if (this.rng.u() < DT / 900) V.frein = this.t + this.rng.unif(1, 2.5);
        dec.push(clip(a, -8, V.amax));
      }
      this.vehs.forEach((V, q) => {
        if (V.arret) return; const a = dec[q], v2 = Math.max(V.v + a * DT, 0); V.s += (V.v + v2) / 2 * DT; V.v = v2; V.a = a;
        if (V.cible !== null) { const f = Math.min((this.t + DT - V.tc) / V.D, 1); V.y = (V.k + (V.cible - V.k) * (1 - Math.cos(Math.PI * f)) / 2) * LV; if (f >= 1) { V.k = V.cible; V.cible = null; V.y = V.k * LV; } }
        if (V.iI < R.inters.length) {
          const I = R.inters[V.iI];
          if (I.type === 'stop' && Math.abs(I.s - 3 - V.s) < 6 && V.v < .5) V.marque = V.iI;
          const vt = I.voie_tourne;
          if (vt !== null && V.cible === null && I.s - V.s < 25 && V.v < 2) { if (V.suit && V.k !== vt) V.suit = false; else if (!V.suit && V.k === vt) V.suit = true; }
          if (V.s >= I.s) { if (!V.suit) V.t_fin = this.t; V.iI++; V.suit = V.tire(this.rng, R); }
        }
      });
      tous = this.tous();
      for (const V of this.vehs) {
        if (V.arret || V.cible !== null) continue;
        if (V.type === 'velo' && fin_voie(R, V.k, V.s, 150) === null) { const m = Monde.meneur(tous, V.s, bit(V.k), V); if (!(m && m[2] instanceof Veh && m[2].arret && m[0] < 30)) continue; }
        if (V.clign !== null) {
          if (this.t >= V.tc) {
            if (this.sur(tous, V, V.clign, V)) { V.cible = V.clign; V.tc = V.dernier = this.t; V.D = this.rng.unif(3, 5); V.clign = null; }
            else if (this.mobil(tous, V, V) !== V.clign) V.clign = null; else V.tc = this.t + .5;
          }
          continue;
        }
        if ((V.id + Math.round(this.t / DT)) % 2) continue;
        const c = this.mobil(tous, V, V); if (c !== null) { V.clign = c; V.tc = this.t + this.rng.unif(.5, 2); }
      }
      this.vehs = this.vehs.filter(V => V.s < n - 2 && (V.t_fin === null || V.t_fin > this.t));
    }
    sur(tous, V, c, soi) {
      if (!voie_ok(this.R, c, V.s - V.L, V.s + 30)) return false;
      const f = Monde.suiveur(tous, V.s, V.L, bit(c), soi), m = Monde.meneur(tous, V.s, bit(c), soi), lent = V.v < 3 && (!f || f[1] < 1);
      if (m && m[0] < (lent ? 1 : Math.max(2, .5 * V.v))) return false;
      if (f) {
        if (f[0] < (lent ? 1 : 2)) return false; if (lent) return true;
        const o = f[2], T_ = o instanceof Veh ? o.T : 1.2, am = o instanceof Veh ? o.amax : 1.5;
        if (idm(f[1], f[1] + 3, f[0], V.v, T_, 2, am, 2) < -V.bsafe) return false;
      }
      return true;
    }
    mobil(tous, V, soi) {
      const R = this.R, [lo, hi] = voies(R, V.s), vd = vitesses(R)[0][clip(Math.floor(V.s), 0, R.n - 1)] * V.vf; let oblige = null;
      const fv = fin_voie(R, V.k, V.s, 250); if (fv !== null) oblige = V.k + 1 <= hi && voie_ok(R, V.k + 1, V.s, fv + 30) ? V.k + 1 : V.k - 1;
      const md = Monde.meneur(tous, V.s, bit(V.k), soi);
      if (md && md[2] instanceof Veh && md[2].arret && md[0] < 40) oblige = V.k + 1 <= hi ? V.k + 1 : V.k - 1 >= lo ? V.k - 1 : null;
      if (V.iI < R.inters.length) {
        const I = R.inters[V.iI], vt = I.voie_tourne;
        if (vt !== null && I.s - V.s < 180) { if (V.suit && V.k !== vt) oblige = V.k + (vt > V.k ? 1 : -1); if (!V.suit && V.k === vt) oblige = V.k + (vt === hi ? -1 : 1); }
      }
      if (oblige !== null && oblige >= lo && oblige <= hi) return oblige;
      if (this.t - V.dernier < (soi === null ? 15 : 10)) return null;
      const a0 = idm(V.v, vd, md ? md[0] : null, md ? md[1] : 0, V.T, 2, V.amax, V.b); let best = null, gain = 0;
      for (const c of [V.k - 1, V.k + 1]) {
        if (c < lo || c > hi || (oblige !== null && c !== oblige) || !this.sur(tous, V, c, soi)) continue;
        const mc = Monde.meneur(tous, V.s, bit(c), soi), ac = idm(V.v, vd, mc ? mc[0] : null, mc ? mc[1] : 0, V.T, 2, V.amax, V.b);
        let g = ac - a0 + (c < V.k ? .3 : -.3) + (c === oblige ? 5 : 0);
        const f = Monde.suiveur(tous, V.s, V.L, bit(c), soi); if (f && f[2] instanceof Veh) g -= V.pol * Math.max(0, -idm(f[1], f[1] + 2, f[0], V.v, f[2].T, 2, f[2].amax, f[2].b));
        if (g > .2 + .1 * (1 - V.pol) && g > gain) { best = c; gain = g; }
      }
      return best;
    }
    pietonsBougent() {
      const t = this.t, proches = [[this.s, this.etat[0]], ...this.vehs.map(V => [V.s, V.v])];
      this.R.passages.forEach((P, ip) => {   // tous les passages, comme en Python : un piéton figé loin de l'égo bloquerait le trafic
        const c = P.s, pres = proches.filter(([s]) => s < c + 8.5 && c - s < 150);
        for (let j = cherche(P.ta, t - 300); j < apres(P.ta, t); j++) {
          const k = ip * 100000 + j; let st = this.pietons.get(k); if (!st) { st = { etat: 'attente', t0: null }; this.pietons.set(k, st); }
          if (st.etat === 'fini') continue; if (st.etat === 'traverse') { if (t >= st.t0 + P.w[j]) st.etat = 'fini'; continue; }
          if (st.etat === 'attente' && t < P.ta[j] + 1) continue;
          if (pres.some(([s, v]) => Monde.engage(c, s, v))) st.etat = 'cede'; else { st.t0 = t; st.etat = 'traverse'; }
        }
      });
    }
    conflits(s, v) {
      const t = this.t, out = [];
      for (const I of this.R.inters) {
        if (I.type !== 'cedez' && I.type !== 'stop') continue; const p_in = I.s - 3, p_out = I.s + LARGEUR / 2 + LONG + 1; if (s >= p_out || I.s - s > 200) continue;
        for (let j = cherche(I.tc, t - 3); j < I.tc.length && I.tc[j] < t + 16; j++) { const t1 = I.tc[j] + (LARGEUR + LONG) / I.vc[j]; if (I.tc[j] - t <= 120 / I.vc[j] && t1 >= t) out.push({ p_in, p_out, t0: I.tc[j], t1, nature: 'priorité' }); }
      }
      this.R.passages.forEach((P, ip) => {
        const c = P.s, p_in = c - 1, p_out = c + 4 + LONG; if (s >= p_out || c - s > 100) return;
        for (let j = cherche(P.ta, t - 300); j < apres(P.ta, t); j++) {
          const st = this.pietons.get(ip * 100000 + j) || { etat: 'attente' };
          if (st.etat === 'traverse') out.push({ p_in, p_out, t0: st.t0, t1: st.t0 + P.w[j], nature: 'piéton' });
          else if (st.etat === 'attente' && !Monde.engage(c, s, v)) { const t0 = Math.max(P.ta[j] + 1, t); out.push({ p_in, p_out, t0, t1: t0 + P.w[j], nature: 'piéton' }); }
        }
      });
      return out;
    }
    occupe(s_av, s, t0, t1) {
      const out = [];
      for (const I of this.R.inters) {
        if (I.type !== 'cedez' && I.type !== 'stop') continue; if (!(s > I.s - 2 && s_av < I.s + LARGEUR / 2 + LONG)) continue;
        for (let j = cherche(I.tc, t0 - 3); j < apres(I.tc, t1); j++) if (I.tc[j] < t1 - 1e-6 && I.tc[j] + (LARGEUR + LONG) / I.vc[j] > t0 + 1e-6) { out.push('priorité'); break; }
      }
      this.R.passages.forEach((P, ip) => {
        if (!(s > P.s && s_av < P.s + 4 + LONG)) return;
        for (const [k, st] of this.pietons) if (Math.floor(k / 100000) === ip && st.t0 !== null && st.t0 < t1 - 1e-6 && st.t0 + P.w[k % 100000] > t0 + 1e-6) { out.push('piéton'); break; }
      });
      return out;
    }
    autour() {
      let ks = this.egoMsk(); const lo = Math.min(this.k, this.cible ?? this.k), hi = Math.max(this.k, this.cible ?? this.k); if (lo > 0) ks |= bit(lo - 1); ks |= bit(hi + 1);
      return this.vehs.filter(V => V.s - this.s > -VUE_AR && V.s - this.s < VUE_AV && (V.msk() & ks)).map(V => ({ id: V.id, type: V.type, k: V.k, cible: V.cible, y: V.y, s: V.s, L: V.L, v: V.v, clign: V.clign, arret: !!V.arret }));
    }
    devant() { const m = Monde.meneur(this.tous(), this.s, this.egoMsk()); return m ? [m[0], m[1]] : null; }
    pente(s) { return this.R.pente[clip(Math.floor(s === undefined ? this.s : s), 0, this.R.n - 1)]; }
    step(u, voie = null) {
      if (voie !== null && this.cible === null && voie !== this.k && Math.abs(voie - this.k) === 1) { this.cible = voie; this.tc = this.t; }
      const v0 = this.etat[0], [e, E, aeff, rap] = voiture(this.etat, u, this.pente(), this.veh); this.etat = e; this.rapport = rap || 0;
      this.s += (v0 + e[0]) / 2 * DT;
      if (this.cible !== null) { const f = Math.min((this.t + DT - this.tc) / DUREE, 1); this.y = (this.k + (this.cible - this.k) * (1 - Math.cos(Math.PI * f)) / 2) * LV; if (f >= 1) { this.k = this.cible; this.cible = null; this.y = this.k * LV; } }
      const iI = cherche(this.R.ints, this.s - 6);
      for (const j of [iI, iI + 1]) if (j < this.R.inters.length) { const I = this.R.inters[j]; if (I.type === 'stop' && I.s - 3 - this.s > -1 && I.s - 3 - this.s < 6 && this.etat[0] < .5) this.ego_marque = Math.max(this.ego_marque, j); }
      this.bouge(); this.entrees(); this.t += DT; this.pietonsBougent(); this.fini = this.s >= this.R.n - 5;
      return [E, aeff];
    }
    scene(plan) {
      return { y: +this.y.toFixed(2), clign: this.clign,
        u: this.vehs.filter(V => V.s - this.s > -70 && V.s - this.s < 160).map(V => [V.id, TY[V.type], +V.s.toFixed(1), +V.y.toFixed(2), +V.v.toFixed(1), V.clign === null ? -1 : V.clign, V.arret ? 1 : 0]),
        p: [...this.pietons].filter(([k, st]) => st.etat === 'traverse' && Math.abs(this.R.passages[Math.floor(k / 100000)].s - this.s - 60) < 100).map(([k, st]) => [Math.floor(k / 100000), +((this.t - st.t0) / this.R.passages[Math.floor(k / 100000)].w[k % 100000]).toFixed(2)]),
        V: plan ? Array.from(plan, x => +x.toFixed(2)) : null };
    }
  }

  // ---------------------------------------------------------------- le conducteur de l'égo (monde.Conducteur)
  class Conducteur {
    constructor(rng, { v0 = 1, T = 1.4, amax = 1.5, b = 2, bruit = .15, pol = .3, bsafe = 3 } = {}) { Object.assign(this, { rng, pb: 0, clign: null, t_clign: 0, vf: v0, T, amax, b, bruit, pol, bsafe, L: LONG, suit: true, dernier: -99 }); }
    proxy(M) { Object.assign(this, { s: M.s, k: M.k, cible: M.cible, v: M.etat[0], iI: cherche(M.R.ints, M.s - 3) }); return this; }
    acceleration(M) {
      const R = M.R, s = M.s, v = M.etat[0], i = clip(Math.floor(s), 0, R.n - 1), v0 = Math.max(vitesses(R)[0][i] * this.vf, .1);
      const m = Monde.meneur(M.tous(), s, M.egoMsk()); let a = idm(v, v0, m ? m[0] : null, m ? m[1] : 0, this.T, 2.5, this.amax, this.b);
      if (this.pol > 0 || v < 6) for (const V of M.vehs) if (V.clign === M.k && M.cible === null && V.s - s > 0 && V.s - s < 25 && V.s - V.L - s >= 1.5) a = Math.min(a, idm(v, v0, V.s - V.L - s, V.v, this.T, 1, this.amax, this.b));
      const d = M.obstacle(s, v, M.cible === null ? M.k : M.cible, true, M.ego_marque, cherche(R.ints, s - 6), this.amax); if (d !== null) a = Math.min(a, idm(v, v0, d, 0, this.T, 1, this.amax, this.b));
      this.pb = .8 * this.pb + this.rng.normal(0, this.bruit);
      return clip(a + this.pb, -VE.freinmax, 2.5);
    }
    voie(M) {
      if (M.cible !== null) return null;
      if (this.clign !== null) {
        const c = this.clign;
        if (M.t >= this.t_clign) {
          if (M.sur(M.tous(), this.proxy(M), c, null)) { this.clign = M.clign = null; this.dernier = M.t; return c; }
          if (M.mobil(M.tous(), this.proxy(M), null) !== c) this.clign = M.clign = null; else this.t_clign = M.t + .5;
        }
        return null;
      }
      const c = M.mobil(M.tous(), this.proxy(M), null); if (c !== null) { this.clign = M.clign = c; this.t_clign = M.t + CLIGNOTANT; }
      return null;
    }
    decide(M) { return [this.acceleration(M), this.voie(M)]; }
  }

  // ---------------------------------------------------------------- kCELL des autres usagers (5 entrées, 1 sortie ; les mêmes règles que kcell.py)
  class KCellG {
    constructor(d, m, seuil, N) { Object.assign(this, { d, m, seuil, N, l: 1, k: 4, ksteep: 5, lam: .1, tau: -.5, Nshort: 20, Nini: 10, reg: 1e-4, rls: 1e3, aV: .05 }); this.A = []; this.Bx = []; this.By = []; this.ni = 0; }
    inv(S) { const d = this.d, Q = Float64Array.from(S); for (let i = 0; i < d; i++) Q[i * d + i] += this.reg; return inverse(Q, d); }
    d2(a, x) { const d = this.d; let r = 0; for (let i = 0; i < d; i++) { let q = 0; for (let j = 0; j < d; j++) q += a.Si[i * d + j] * (x[j] - a.mu[j]); r += (x[i] - a.mu[i]) * q; } return r; }
    loc(a, x) { const d = this.d, out = []; for (let m = 0; m < this.m; m++) { let y = a.T[m * (d + 1) + d]; for (let i = 0; i < d; i++) y += a.T[m * (d + 1) + i] * x[i]; out.push(y); } return out; }
    predit(x) {
      const k = this.k, Id = new Array(k).fill(-1), Dd = new Array(k).fill(Infinity);
      for (let i = 0; i < this.A.length; i++) { const d = this.d2(this.A[i], x); if (d >= Dd[k - 1]) continue; let j = k - 1; while (j > 0 && Dd[j - 1] > d) { Dd[j] = Dd[j - 1]; Id[j] = Id[j - 1]; j--; } Dd[j] = d; Id[j] = i; }
      const y = new Array(this.m).fill(0), sig = new Array(this.m).fill(0); if (Id[0] < 0) return { y, sig, dmin: Infinity };
      const w = Dd.map((d, j) => Id[j] < 0 ? 0 : Math.exp(-(d - Dd[0]) / 2)), W = w.reduce((p, q) => p + q, 0);
      for (let j = 0; j < k; j++) if (Id[j] >= 0) { const a = this.A[Id[j]], yi = this.loc(a, x); for (let m = 0; m < this.m; m++) { y[m] += w[j] / W * yi[m]; sig[m] += 2 * w[j] / W * Math.sqrt(a.V[m]); } }
      return { y, sig, dmin: Dd[0] };
    }
    base(x) {
      const n = this.Bx.length, d = this.d + 1, A = new Float64Array(d * d), B = new Float64Array(d * this.m);
      for (let r = 0; r < n; r++) { const z = [...this.Bx[r], 1]; for (let i = 0; i < d; i++) { for (let j = 0; j < d; j++) A[i * d + j] += z[i] * z[j]; for (let m = 0; m < this.m; m++) B[i * this.m + m] += z[i] * this.By[r][m]; } }
      for (let i = 0; i < d; i++) A[i * d + i] += 1e-3; const Ai = inverse(A, d), z = [...x, 1], y = new Array(this.m).fill(0);
      for (let m = 0; m < this.m; m++) for (let i = 0; i < d; i++) { let w = 0; for (let j = 0; j < d; j++) w += Ai[i * d + j] * B[j * this.m + m]; y[m] += z[i] * w; }
      return y;
    }
    forme(a, x) { const d = this.d, n = a.n + 1, mu0 = [...a.mu]; for (let i = 0; i < d; i++) a.mu[i] = mu0[i] + (x[i] - mu0[i]) / n; for (let i = 0; i < d; i++) for (let j = 0; j < d; j++) a.S[i * d + j] = (a.S[i * d + j] * (n - 1) + (x[i] - mu0[i]) * (x[j] - a.mu[j])) / n; a.Si = this.inv(a.S); a.n = n; }
    modele(a, x, y) {
      const d = this.d + 1, z = [...x, 1], P = a.P, Pz = new Array(d).fill(0); let den = 1;
      for (let i = 0; i < d; i++) { for (let j = 0; j < d; j++) Pz[i] += P[i * d + j] * z[j]; den += z[i] * Pz[i]; }
      const g = Pz.map(p => p / den), yl = this.loc(a, x);
      for (let m = 0; m < this.m; m++) for (let i = 0; i < d; i++) a.T[m * d + i] += (y[m] - yl[m]) * g[i];
      for (let i = 0; i < d; i++) for (let j = 0; j < d; j++) P[i * d + j] -= g[i] * Pz[j];
    }
    conf(a, c) { a.C = (1 - this.lam) * a.C + this.lam * Math.tanh(this.ksteep * c); }
    cree() {
      if (this.A.length >= this.N) return;
      const n = this.Nini, d = this.d, D1 = d + 1, X = this.Bx.slice(-n), Y = this.By.slice(-n), mu = new Array(d).fill(0), S = new Float64Array(d * d), Z = X.map(x => [...x, 1]);
      X.forEach(x => x.forEach((v, i) => mu[i] += v / n)); X.forEach(x => { for (let i = 0; i < d; i++) for (let j = 0; j < d; j++) S[i * d + j] += (x[i] - mu[i]) * (x[j] - mu[j]) / n; });
      const ZZ = new Float64Array(D1 * D1); Z.forEach(z => { for (let i = 0; i < D1; i++) for (let j = 0; j < D1; j++) ZZ[i * D1 + j] += z[i] * z[j]; }); for (let i = 0; i < D1; i++) ZZ[i * D1 + i] += 1 / this.rls;
      const P = inverse(ZZ, D1), Tm = new Float64Array(D1 * this.m);
      for (let m = 0; m < this.m; m++) for (let i = 0; i < D1; i++) { let w = 0; for (let j = 0; j < D1; j++) { let zy = 0; Z.forEach((z, r) => zy += z[j] * Y[r][m]); w += P[i * D1 + j] * zy; } Tm[m * D1 + i] = w; }
      const a = { mu, S, Si: this.inv(S), T: Tm, P, n, C: 0, V: new Array(this.m).fill(0) }, r = new Array(this.m).fill(0);
      X.forEach((x, q) => { const yl = this.loc(a, x); for (let m = 0; m < this.m; m++) r[m] += (Y[q][m] - yl[m]) ** 2; });
      a.V = r.map(v => v / Math.max(n - D1, 1)); this.A.push(a); this.ni = 0;
    }
    apprend(x, y) {
      this.Bx.push(x); this.By.push(y); if (this.Bx.length > this.Nshort) { this.Bx.shift(); this.By.shift(); } this.ni++;
      const A = this.A, d2 = A.map(a => this.d2(a, x)), V = d2.map(d => d <= this.seuil), nv = V.filter(Boolean).length;
      let pr = -1; d2.forEach((d, i) => { if (pr < 0 || d < d2[pr]) pr = i; });
      const nrm = (a, b) => Math.hypot(...a.map((q, i) => q - b[i])), Eb = nrm(this.base(x), y) + 1e-9, Yl = A.map(a => this.loc(a, x)), Ei = Yl.map(q => nrm(q, y));
      A.forEach((a, i) => { if (nv > 0 ? V[i] : i === pr) for (let m = 0; m < this.m; m++) a.V[m] = (1 - this.aV) * a.V[m] + this.aV * (y[m] - Yl[i][m]) ** 2; });
      if (nv === 0) {
        if (!A.length) { if (this.ni >= this.Nini) this.cree(); }
        else { const a = A[pr], dp = (Eb - Ei[pr]) / Eb; if (dp > 0) { this.forme(a, x); this.modele(a, x, y); this.conf(a, dp); } else { this.conf(a, dp); if (this.ni >= this.Nini) this.cree(); } }
      } else if (nv === 1) { const i = V.indexOf(true), a = A[i], dp = (Eb - Ei[i]) / Eb; if (dp > 0) { this.forme(a, x); this.modele(a, x, y); } this.conf(a, dp); }
      else {
        const ph = d2.map((d, i) => V[i] ? Math.exp(-d / 2) : 0), s = ph.reduce((p, q) => p + q, 0), sy = new Array(this.m).fill(0);
        ph.forEach((p, i) => Yl[i].forEach((q, m) => sy[m] += p * q)); const e = nrm(sy.map(q => q / s), y) + 1e-9;
        A.forEach((a, i) => { if (!V[i]) return; const r = Math.max(s - ph[i], 1e-300), ym = sy.map((q, m) => (q - ph[i] * Yl[i][m]) / r), Da = (nrm(ym, y) - e) / e; if (Da > 0) this.forme(a, x); else if (Da < 0) this.modele(a, x, y); this.conf(a, Da); });
      }
      this.A = A.filter((a, i) => !(V[i] && a.C < this.tau && A.length > 1));
    }
  }
  const x_autre = (v, gap, vl, ligne, intr) => [v / 30, clip(gap, 0, 100) / 50, (v - vl) / 10, clip(ligne, 0, 100) / 50, intr];
  function ligne_de(M, s, t) {
    const R = M.R, i = cherche(R.ints, s - 2);
    for (const j of [i, i + 1]) { if (j >= R.inters.length) break; const I = R.inters[j], d = I.s - 3; if (d < s - 1) continue; if ((I.type === 'feu' && feu(I, t)[0] !== 'vert') || I.type === 'stop') return d; }
    return s + 100;
  }

  // ---------------------------------------------------------------- l'état appris, par voiture
  const ECH = [30, 3, 3, .07];
  const neuf = () => ({ K: new KCell(), KA: new KCellG(5, 1, 11.0705, 512), vus: { dv: [], e: [], a: [] }, XtX: new Float64Array(16), Xty: new Float64Array(4), nvt: 0, trajets: 0 });
  const KS = { ve: neuf(), essence: neuf() }; let VEH = 've', S_ = KS.ve, EY = [1, 20], CONSO_REF = 160;
  function vehicule(v) { VEH = v; EY = v === 've' ? [1, 20] : [1, 40]; CONSO_REF = v === 've' ? 160 : 500; S_ = KS[v]; }
  const entree = (v, up, u, p) => [v / ECH[0], up / ECH[1], u / ECH[2], p / ECH[3]];
  function pas(v, up, u, p, eps0) {
    const { y, sig, dmin: dm } = S_.K.predit(entree(v, up, u, p)), g = Math.exp(-Math.max(dm - S_.K.seuil, 0) / S_.K.seuil), x = v + g * y[0] * EY[0];
    return { v: x > 0 ? x : (Math.exp(5 * x) - 1) / 5, e: g * y[1] * EY[1], ev: (g * sig[0] + (1 - g) * eps0[0]) * EY[0], g };
  }
  const quantile = (a, p) => { if (a.length < 40) return null; const b = [...a].sort((x, y) => x - y); return b[Math.floor(p * (b.length - 1))]; };
  function eps0() { const dv = quantile(S_.vus.dv, .95), e = quantile(S_.vus.e, .95); return [dv === null ? 1 : dv / EY[0], e === null ? 1 : e / EY[1]]; }
  const epsa = () => { const q = quantile(S_.vus.a, .95); return q === null ? 1 : q; };
  function vt() {
    if (S_.nvt < 80) return [0, 0]; const A = Float64Array.from(S_.XtX); for (let i = 0; i < 4; i++) A[i * 4 + i] += 1e-6; const Ai = inverse(A, 4), c = [0, 0, 0, 0];
    for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) c[i] += Ai[i * 4 + j] * S_.Xty[j]; return [Math.max(c[0], 0), Math.max(c[1], 0)];
  }
  function observeVt(v, v2, z1, z2, e) {
    S_.vus.dv.push(Math.abs(v2 - v)); S_.vus.e.push(Math.abs(e)); if (S_.vus.dv.length > 6000) { S_.vus.dv.shift(); S_.vus.e.shift(); }
    const x = [v2 * v2 - v * v, z2 - z1, DT, ((v + v2) / 2) ** 3 * DT]; for (let i = 0; i < 4; i++) { for (let j = 0; j < 4; j++) S_.XtX[i * 4 + j] += x[i] * x[j]; S_.Xty[i] += x[i] * e; } S_.nvt++;
  }
  // les transitions des usagers vus d'un pas à l'autre : ce qu'apprend l'agent des autres (conseil.observe)
  function observeAutres(M, avant) {
    const ap = new Map(M.autour().map(O => [O.id, O])), [vus, s_e, cible_e, k_e, t, v_e] = avant;
    for (const O of vus) {
      if (!ap.has(O.id) || O.arret) continue; const ko = masque(O.k, O.cible); let gap = 200, vl = O.v;
      for (const P of [...vus, { id: -1, k: k_e, cible: cible_e, s: s_e, L: LONG, v: v_e }]) if (P.id !== O.id && (masque(P.k, P.cible) & ko) && P.s > O.s && P.s - P.L - O.s < gap) { gap = P.s - P.L - O.s; vl = P.v; }
      const intr = cible_e !== null && (ko & bit(cible_e)) && !(ko & bit(k_e)) && s_e - O.s > 0 && s_e - O.s < 40 ? 1 : 0, y = (ap.get(O.id).v - O.v) / EYO;
      S_.KA.apprend(x_autre(O.v, gap, vl, ligne_de(M, O.s, t) - O.s, intr), [y]); S_.vus.a.push(Math.abs(y)); if (S_.vus.a.length > 6000) S_.vus.a.shift();
    }
  }

  // ---------------------------------------------------------------- le conseil : agents contraintes, plans échantillonnés, choix de la voie
  const NOEUDS = [0, 2, 5, 10, 19];
  function deplie(k) { const U = new Float64Array(T); for (let i = 0; i < T; i++) { let j = 0; while (j < NOEUDS.length - 2 && i > NOEUDS[j + 1]) j++; const f = (i - NOEUDS[j]) / (NOEUDS[j + 1] - NOEUDS[j]); U[i] = clip(k[j] * (1 - f) + k[j + 1] * f, ULO, UHI); } return U; }
  class Conseil {
    constructor(L) { this.L = L; this.k = [0, 0, 0, 0, 0]; this.bloque = null; this.immobile = 0; this.clign = null; this.t_clign = 0; this.rng = new Rng(L.R.graine + 77); this.crit = { progres: 0, energie: 0, confort: 0, gene: 0 }; }
    manoeuvres() {
      const M = this.L.M, v = M.etat[0];
      if (M.cible !== null) { const reste = Math.ceil(Math.max(DUREE - (M.t - M.tc), 0) / DT); return [['continue', null, Array.from({ length: T }, (_, k) => k < reste ? masque(M.k, M.cible) : bit(M.cible))]]; }
      const out = [['reste', null, new Array(T).fill(bit(M.k))]], [lo, hi] = voies(M.R, M.s);
      for (const [c, nom] of [[M.k + 1, 'gauche'], [M.k - 1, 'droite']]) if (c >= lo && c <= hi && voie_ok(M.R, c, M.s - LONG, M.s + Math.max(v, 5) * DUREE + 20)) out.push([nom, c, Array.from({ length: T }, (_, k) => k < NCHG ? masque(M.k, c) : bit(c))]);
      return out;
    }
    deroule(U, v0, up0, s0) {
      const L = this.L, V = new Float64Array(T), S = new Float64Array(T), E = new Float64Array(T), Mv = new Float64Array(T), Ms = new Float64Array(T), g = new Float64Array(T);
      let v = v0, up = up0, s = s0, mv = 0, ms = 0;
      for (let k = 0; k < T; k++) { const r = pas(v, up, U[k], interp(L.R.pente, s), L.eps0); s += (v + r.v) / 2 * DT; v = r.v; up = U[k]; mv += r.ev; ms += mv * DT; V[k] = v; S[k] = s; E[k] = r.e; Mv[k] = mv; Ms[k] = ms; g[k] = r.g; }
      return { U, V, S, E, Mv, Ms, g };
    }
    // les usagers qui comptent pour une manœuvre, prévus sur l'horizon par l'agent des autres (conseil.autres) ; ref : le plan d'avant
    autres(occ, ref) {
      const M = this.L.M, vois = M.autour(), tout = occ.reduce((p, q) => p | q, 0), entre = tout & ~M.egoMsk(), objs = [];
      for (const O of vois) {
        let ko = masque(O.k, O.cible); if (O.clign !== null && O.s > M.s) ko |= bit(O.clign);
        if (!(ko & tout)) continue; const devant = O.s - O.L > M.s - 1; if (!devant && !(ko & entre)) continue;
        const ls = new Float64Array(T).fill(O.s + 200), lv = new Float64Array(T).fill(O.v), intr = new Float64Array(T), li = new Float64Array(T);
        for (const P of vois) if (P.id !== O.id && (masque(P.k, P.cible) & ko) && P.s > O.s) for (let k = 0; k < T; k++) { const pl = P.s - P.L + P.v * DT * (k + 1); if (pl < ls[k]) { ls[k] = pl; lv[k] = P.v; } }
        if (!devant) for (let k = 0; k < T; k++) if ((occ[k] & ko) && ref.S[k] - LONG > O.s + O.v * DT * (k + 1) - 5) { if (ref.S[k] - LONG < ls[k]) { ls[k] = ref.S[k] - LONG; lv[k] = ref.V[k]; } intr[k] = (ko & entre) ? 1 : 0; }
        for (let k = 0; k < T; k++) li[k] = ligne_de(M, O.s + O.v * DT * k, M.t + DT * (k + 1));
        const Vp = new Float64Array(T), Sp = new Float64Array(T), Mv = new Float64Array(T), Ms = new Float64Array(T); let v = O.v, s = O.s, gm = 0, mv = 0, ms = 0;
        for (let k = 0; k < T; k++) {
          const { y, sig, dmin: dm } = S_.KA.predit(x_autre(v, ls[k] - s, lv[k], li[k] - s, intr[k])), g = Math.exp(-Math.max(dm - S_.KA.seuil, 0) / S_.KA.seuil);
          const v2 = Math.max(v + g * y[0] * EYO, 0); s += (v + v2) / 2 * DT; v = v2; mv += (g * sig[0] + (1 - g) * this.L.epsa) * EYO; ms += mv * DT; Vp[k] = v; Sp[k] = s; Mv[k] = mv; Ms[k] = ms; gm += g / T;
        }
        const Vlo = new Float64Array(T), Slo = new Float64Array(T), Shi = new Float64Array(T), tb = O.v / BLEAD;
        for (let k = 0; k < T; k++) { const t = DT * (k + 1); Vlo[k] = Math.max(O.v - BLEAD * t, 0); Slo[k] = O.s + (t < tb ? O.v * t - BLEAD * t * t / 2 : O.v * tb - BLEAD * tb * tb / 2); Shi[k] = O.s + O.v * t + AMAX_AUTRE * t * t / 2; }
        // ce qu'on apprend des autres peut resserrer une contrainte, jamais la relâcher au-delà de l'a priori (conseil.BORNE)
        const Vb = Float64Array.from(Vp); for (let k = 0; k < T; k++) { const sc = O.s + O.v * DT * (k + 1); if (devant) { Sp[k] = Math.min(Sp[k], sc); Vp[k] = Math.min(Vp[k], O.v); } else { Sp[k] = Math.max(Sp[k], sc); Vp[k] = Math.max(Vp[k], O.v); } }
        objs.push({ O, ko, devant, intr, V: Vp, Vbrut: Vb, S: Sp, Mv, Ms, Vlo, Slo, Shi, g: gm });
      }
      return objs;
    }
    // le jeu de chaque agent contrainte pour un plan, avec la fraction a des marges (conseil.contraintes, sans linéariser) ;
    // det : le jeu par agent ; renvoie le pire jeu et la pire criticité normalisée (pour « intenable »)
    jeux(p, a, ctx, det) {
      const M = this.L.M, { V, S, Mv, Ms } = p, { occ, objs, fins, conf, inters } = ctx; let min = 10, pire = 0;
      const row = (b, nom) => { if (b < min) min = b; if (-b / ECHELLE[nom] > pire) pire = -b / ECHELLE[nom]; if (det && (!(nom in det) || b < det[nom])) det[nom] = b; };
      const Mf = new Float64Array(T); for (let k = 0; k < T; k++) Mf[k] = Math.min(Ms[k], Ms[Math.min(Math.ceil(Math.max(V[k], 0) / (BEGO / 2) / DT) + 2, T - 1)]);
      for (let k = 0; k < T; k++) row(fen(this.L.Rg.vmax, (k ? S[k - 1] : M.s) - a * Ms[k], S[k] + a * Ms[k] + 5) - V[k] - a * Mv[k], 'vitesse');
      for (const I of inters) {
        const q = I.s - 3; if (q < M.s - 1) continue;
        if (I.type === 'stop' && M.ego_marque < I.j) for (let k = 0; k < T; k++) row(q - S[k] - a * Mf[k], 'stop');
        else if (I.type === 'feu' && I.rouge.length) { const kr = I.rouge[0]; if (kr > 0 && S[kr] - a * Ms[kr] >= q + 1) row(S[kr - 1] - a * Ms[kr - 1] - q, 'feu'); else for (const k of I.rouge) row(q - S[k] - a * Mf[k], 'feu'); }
        if (I.voie_tourne !== null) for (let k = 0; k < T; k++) if (occ[k] !== bit(I.voie_tourne)) row(q - 8 - S[k] - a * Mf[k], 'voie');
      }
      for (const c of conf) { const kr = c.oc[0]; if (kr > 0 && S[kr - 1] - a * Ms[kr - 1] >= c.p_out - .5) row(S[kr - 1] - a * Ms[kr - 1] - c.p_out, 'cede'); else for (const k of c.oc) row(c.pin - S[k] - a * Mf[k], 'cede'); }
      for (const [kk, fv] of fins) for (let k = 0; k < T; k++) if (occ[k] & bit(kk)) row(fv - 2 - S[k] - a * Mf[k], 'voie');
      for (const d of objs) {
        const O = d.O;
        if (d.devant) for (let k = 0; k < T; k++) {
          if (!(occ[k] & d.ko)) continue; let Lk;
          if (k === 0) Lk = O.s - O.L + O.v ** 2 / (2 * BLEAD) - D0;
          else if (k === 1) Lk = d.Slo[0] - O.L + d.Vlo[0] ** 2 / (2 * BLEAD) - D0;
          else { const vo = Math.max(d.V[k - 1], d.Vlo[k - 1]); Lk = Math.max(d.S[k - 1], d.Slo[k - 1]) - O.L + vo * vo / (2 * BLEAD) - D0; }
          const vv = V[k] + a * Mv[k]; row(Lk - (S[k] + a * Ms[k] + REACTION * vv + vv * vv / (2 * BEGO)), 'devant');
          if (k >= REPRISE) row(Math.max(d.S[k], d.Slo[k]) - O.L - S[k] - a * Ms[k] - dmin(V[k]), 'distance');
        } else for (let k = 1; k < T; k++) {
          if (!(occ[k] & d.ko)) continue; const t = (k + 1) * DT, vo = O.v, so = O.s, tb = Math.max(t - INS_B, 0), tst = vo / INS_A;
          const sR = so + vo * Math.min(t, INS_B) + (tb < tst ? vo * tb - INS_A * tb * tb / 2 : vo * tst / 2), sf = Math.max(sR, Math.min(d.S[k], d.Shi[k]));
          const dv = Math.max(Math.min(d.V[k], vo + AMAX_AUTRE * t) - V[k], 0);   // il doit pouvoir se caler derrière nous à INS_A au plus
          row(S[k] - a * Ms[k] - LONG - sf - INS_C * Math.max(V[k], 0) - dv * dv / (2 * INS_A), 'insertion');
        }
      }
      return [min, pire];
    }
    cout(p, up, w) {
      const L = this.L, { U, V, S, E } = p; let c = 0, e = 0;
      for (let k = 0; k < T; k++) { const d = at(L.Rg.vdes, S[k]) - V[k]; if (d > 0) c += w.progres * d * d; e += E[k]; c += w.confort * U[k] * U[k] / 4 + w.acoups * (U[k] - (k ? U[k - 1] : up)) ** 2 / 4; }
      const [al, be] = L.vt; e -= al * V[T - 1] ** 2 + be * interp(L.R.z, S[T - 1]); return c + w.energie * e / 10;
    }
    // une manœuvre : le meilleur plan de vitesse sous tous les agents (garanti d'abord, puis replis, puis aider le plus critique)
    planifie(occ, v, up, w, nombre) {
      const L = this.L, M = L.M, ref = this.deroule(deplie(this.k), v, up, M.s), objs = this.autres(occ, ref);
      const tout = occ.reduce((p, q) => p | q, 0), fins = []; for (let kk = 0; kk < 8; kk++) if (tout & bit(kk)) { const fv = fin_voie(M.R, kk, M.s, 300); if (fv !== null) fins.push([kk, fv]); }
      const ctx = { occ, objs, fins, conf: L.conf, inters: L.inters };
      const juge = k => {
        const p = this.deroule(deplie(k), v, up, M.s); p.k = k; p.cout = this.cout(p, up, w);
        [p.jeu1] = this.jeux(p, 1, ctx); p.niveau = p.jeu1 >= -1e-3 ? 0 : this.jeux(p, .5, ctx)[0] >= -1e-3 ? 1 : (p.j0 = this.jeux(p, 0, ctx))[0] >= -1e-3 ? 2 : 3;
        if (p.niveau === 3) p.pire = p.j0[1];
        p.score = p.niveau * 1e6 + (p.niveau === 3 ? p.pire * 1e3 : 0) + p.cout; return p;
      };
      const prec = [...this.k], cands = [];
      for (const c of [-4, -3, -2, -1.5, -1, -.6, -.3, 0, .3, .6, 1, 1.5, 2]) cands.push([c, c, c, c, c]);
      for (const b of [-1, -2, -3]) cands.push([b, b, 0, 0, 0]);
      cands.push([.8, .8, .4, 0, 0], prec);
      for (let i = 0; i < nombre; i++) cands.push(prec.map(x => x + this.rng.normal(0, i % 3 ? .6 : .15)));
      if (v < 1 && at(L.Rg.vdes, M.s) > 3) cands.push([.8, .8, .8, .5, 0], [1.2, 1, .6, .2, 0]);
      let P = cands.map(juge).sort((a, b) => a.score - b.score), n = P.length;
      const el = P.slice(0, 5); for (let i = 0; i < nombre; i++) P.push(juge(el[i % el.length].k.map(x => clip(x + this.rng.normal(0, .25), ULO, UHI))));
      n += nombre; P.sort((a, b) => a.score - b.score); let best = P[0];
      if (best.g[0] < .5 && best.niveau === 0) for (const f of [.75, .5, .25, 0]) { const q = juge([f * best.k[0] + (1 - f) * up, ...best.k.slice(1)]); n++; if (q.g[0] >= .5 && q.niveau === 0) { best = q; break; } }
      best.statut = ['garanti', 'repli 0.5', 'repli 0', 'intenable'][best.niveau]; best.det = {}; this.jeux(best, 1, ctx, best.det);
      // la gêne causée : le freinage prévu de celui qu'on coupe
      let gene = 0; for (const d of objs) if (!d.devant) for (let k = 0; k < T; k++) if (d.intr[k]) gene = Math.max(gene, -(d.Vbrut[k] - (k ? d.Vbrut[k - 1] : d.O.v)) / DT);
      best.gene = gene; best.gamma_autres = objs.length ? objs.reduce((p, d) => p + d.g, 0) / objs.length : 1; best.essais = n; best.garantis = P.filter(p => p.niveau === 0).length;
      return best;
    }
    decide(v, up) {
      const L = this.L, M = L.M, R = M.R, w = {}; for (const k in POIDS) w[k] = POIDS[k] * (1 + 2 * (this.crit[k === 'acoups' ? 'confort' : k] || 0));
      // ce qui ne dépend pas du plan : zones à céder, feux sur l'horizon
      L.conf = M.conflits(M.s, v).filter(c => M.s <= c.p_in + 1).map(c => ({ ...c, pin: Math.max(c.p_in, M.s), oc: [...Array(T).keys()].filter(k => { const tk = M.t + (k + 1) * DT; return tk >= c.t0 - MARGE_T && tk <= c.t1 + MARGE_T; }) })).filter(c => c.oc.length);
      L.inters = R.inters.filter(I => I.s - M.s > -5 && I.s - M.s < 300).map(I => ({ s: I.s, type: I.type, j: I.j, voie_tourne: I.voie_tourne, rouge: I.type === 'feu' ? [...Array(T).keys()].filter(k => feu(I, M.t + (k + 1) * DT)[0] !== 'vert') : [] }));
      const [lo] = voies(R, M.s); let besoin = null; const i = cherche(R.ints, M.s);
      if (i < R.inters.length && R.inters[i].voie_tourne !== null && R.inters[i].s - M.s < 300) besoin = R.inters[i].voie_tourne;
      const plans = new Map(); let best = null;
      for (const [nom, c, occ] of this.manoeuvres()) {
        const P = this.planifie(occ, v, up, w, nom === 'reste' || nom === 'continue' ? 30 : 12); plans.set(c, P);
        const kf = Math.log2(occ[T - 1]) | 0; let place = 0;
        if (besoin !== null) place += Math.abs(kf - besoin) * (1 - (R.inters[i].s - M.s) / 300);
        const fv = fin_voie(R, kf, M.s, 400); if (fv !== null) place += 1 - (fv - M.s) / 400;
        const cout = P.cout + w.gene * P.gene ** 2 + (c !== null ? w.changement : 0) + w.droite * (kf - lo) + w.place * place * 10;
        const cle = [RANG[P.statut], P.statut === 'intenable' ? P.pire : 0, cout];
        if (!best || cle[0] < best[0][0] || (cle[0] === best[0][0] && (cle[1] < best[0][1] || (cle[1] === best[0][1] && cle[2] < best[0][2])))) best = [cle, nom, c, P];
      }
      let [, nom, c, P] = best, oblige = null;
      if (M.cible === null) {
        const [lo2, hi2] = voies(R, M.s);
        if (besoin !== null && besoin !== M.k && R.inters[i].s - M.s < 150) oblige = M.k + (besoin > M.k ? 1 : -1);
        else if (fin_voie(R, M.k, M.s, 150) !== null) oblige = M.k + 1 <= hi2 ? M.k + 1 : M.k - 1;
        if (oblige !== null && !(oblige >= lo2 && oblige <= hi2)) oblige = null;
      }
      if (c !== null) {
        if (this.clign !== c) { this.clign = c; this.t_clign = M.t + CLIGNOTANT; }
        if (M.t < this.t_clign) { P = plans.get(null); P.manoeuvre = 'clignote ' + nom; c = null; } else { this.clign = null; P.manoeuvre = nom; }
      } else if (oblige !== null) { if (this.clign !== oblige) { this.clign = oblige; this.t_clign = M.t + CLIGNOTANT; } P.manoeuvre = 'attend ' + (oblige > M.k ? 'gauche' : 'droite'); }
      else { this.clign = null; P.manoeuvre = nom; }
      this.k = NOEUDS.map(q => P.U[Math.min(q + 1, T - 1)]);
      return { P, voie: c };
    }
  }

  // ---------------------------------------------------------------- la sûreté réalisée (conseil.violations), et le contrefactuel
  function violations(M, Rg, s_av, men, v2) {
    const viol = []; if (v2 > fen(Rg.vmax, s_av, M.s) + .3) viol.push('vitesse');
    const m = Monde.meneur(M.tous(), M.s, M.egoMsk()), coupe = !!m && m[2] instanceof Veh && m[2].dernier > M.t - 8 && (M.egoMsk() & bit(m[2].k));
    if (m && m[0] < Math.max(v2 * .5, 2)) viol.push(coupe ? 'coupé' : 'devant');
    M._sous = m && m[0] < dmin(v2) && v2 > .5 && !coupe ? M._sous + DT : 0; if (M._sous > 3) viol.push('distance');
    M.R.inters.forEach((I, j) => { const p = I.s - 3; if (s_av <= p && p < M.s) { if (I.type === 'feu' && feu(I, M.t)[0] === 'rouge') viol.push('feu rouge'); if (I.type === 'stop' && M.ego_marque < j) viol.push('stop'); } });
    if (M.cible !== null || M.t - M.tc < DUREE + 2) { const f = Monde.suiveur(M.tous(), M.s, LONG, M.egoMsk()); if (f && f[2] instanceof Veh && (f[0] < INS_C * v2 || (f[2].a < -INS_A - .1 && M.t - M.tc > INS_B))) viol.push('insertion'); }
    viol.push(...M.occupe(s_av, M.s, M.t - DT, M.t)); return viol;
  }
  function contrefactuel(M0, Rg, U) {
    const M = M0.clone();
    for (let k = 0; k < Math.min(8, U.length); k++) { const s_av = M.s; M.step(U[k]); if (violations(M, Rg, s_av, null, M.etat[0]).some(x => x !== 'coupé')) return true; if (M.fini) break; }
    return false;
  }

  // ---------------------------------------------------------------- un trajet
  let L = null;
  const vide = mode => ({ mode, t: [], s: [], v: [], u: [], a: [], e: [], qui: [], statut: [], viol: [], k: [], cible: [], manoeuvre: [], gamma: [], gamma_autres: [], jeux: [], crit: [], demandes: [], scene: [], changements: 0, essais: [] });
  const tmax = R => Math.max(900, R.n * .3);
  function affichage(R, Rg) {
    const pick = a => { const r = []; for (let i = 0; i < R.n; i += 2) r.push(a[i]); return r; };
    return { n: R.n, x: pick(R.x), y: pick(R.y), z: pick(R.z), cap: pick(R.cap), vlim: pick(R.vlim), vmax: pick(Rg.vmax), imin: pick(R.imin), imax: pick(R.imax),
             inters: R.inters, passages: R.passages.map(P => P.s), arrets: R.arrets, zones: R.zones };
  }
  function enregistre(J, M, x) { for (const k in x) J[k].push(x[k]); }
  // le même trajet, le conducteur seul (les agents ne regardent pas) ; calculé par morceaux, budget en ms, pour ne pas figer la page
  function conducteurSeul(R, Rg, graine) { return { M: new Monde(R, graine, VEH), J: vide('conducteur'), cond: new Conducteur(new Rng(graine + 1)), R, Rg }; }
  function avanceConducteur(budget = 12) {
    if (!L || !L.C0) return false; const { M, J, cond, R, Rg } = L.C0, t0 = performance.now();
    while (!M.fini && M.t < tmax(R) && performance.now() - t0 < budget) {
      const [u, voie] = cond.decide(M), s_av = M.s; if (voie !== null) J.changements++;
      const [E, aeff] = M.step(u, voie), v2 = M.etat[0];
      enregistre(J, M, { t: M.t, s: M.s, v: v2, u, a: aeff, e: E / 1e3, qui: 'conducteur', statut: 'conducteur', viol: violations(M, Rg, s_av, null, v2), k: M.k, cible: M.cible, manoeuvre: null, gamma: 1, gamma_autres: 1, jeux: {}, crit: {}, scene: M.scene(null), essais: null });
    }
    if (M.fini || M.t >= tmax(R)) { L.C0 = null; return false; }
    return true;
  }
  function nouvelle(graine, km = 4, veh = VEH) {
    vehicule(veh);
    const R = route(graine, km * 1000), Rg = carte(R), M = new Monde(R, graine, veh);
    L = { R, Rg, M, graine, cond: new Conducteur(new Rng(graine + 1)), J: vide('partage'), up: 0, ap: 0, conso: .94 * CONSO_REF, rendu: 99, eps0: eps0(), epsa: epsa(), vt: vt() };
    L.C = new Conseil(L); L.C0 = conducteurSeul(R, Rg, graine); L.Jc = L.C0.J;
    L.D = { route: affichage(R, Rg), dt: DT, T, LV, echelle: ECHELLE, graine, vehicule: veh, conducteur: L.Jc, partage: L.J, direct: true };
    S_.trajets++; return L.D;
  }
  function avance() {   // un pas du trajet partagé
    const { M, C, J, cond, Rg } = L; if (fini()) return false;
    if (J.t.length % 40 === 0) { L.eps0 = eps0(); L.epsa = epsa(); L.vt = vt(); }
    const v = M.etat[0], [ud, vd] = cond.decide(M), { P, voie: voie_sys } = C.decide(v, L.up);
    let sait = P.statut !== 'intenable' && P.g[0] >= .5;
    C.immobile = v < .5 ? C.immobile + DT : 0;
    const dvt = M.devant(), tient = M.R.inters.some(I => { const d = I.s - 3 - M.s; return d > -1 && d < 40 && ((I.type === 'feu' && feu(I, M.t)[0] !== 'vert') || I.type === 'stop'); }) || (dvt && dvt[0] < 15) || M.conflits(M.s, v).some(c => c.p_in - M.s < 15 && c.t0 - M.t < 8);
    if (C.immobile > 3 && !tient && C.bloque === null) C.bloque = 'marge'; if (C.bloque !== null && v > 3) C.bloque = null;
    sait = sait && C.bloque === null;
    const reprend = sait && Math.min(P.g[0], P.g[1], P.g[2]) >= .5 && L.rendu >= 4; let u, voie, qui;
    if (sait && (!J.qui.length || J.qui.at(-1) === 'systeme' || reprend)) { u = P.U[0]; voie = voie_sys; qui = 'systeme'; L.rendu = 0; cond.clign = null; M.clign = C.clign; }
    else { u = ud; voie = vd; qui = 'conducteur'; L.rendu++; }
    const demande = qui === 'conducteur' && J.qui.length && J.qui.at(-1) === 'systeme', M0 = demande ? M.clone() : null, bloc = C.bloque !== null;
    const avant = [M.autour(), M.s, M.cible, M.k, M.t, v], pente = M.pente(), s_av = M.s, z1 = interp(L.R.z, M.s), prev = pas(v, L.up, u, pente, L.eps0);
    if (voie !== null) J.changements++;
    const [E, aeff] = M.step(u, voie), v2 = M.etat[0];
    S_.K.apprend(entree(v, L.up, u, pente), [(v2 - v) / EY[0], E / 1e3 / EY[1]]); observeVt(v, v2, z1, interp(L.R.z, M.s), E / 1e3); observeAutres(M, avant);
    const viol = violations(M, Rg, s_av, null, v2);
    if (demande) J.demandes.push({ i: J.t.length, blocage: bloc, utile: contrefactuel(M0, Rg, P.U) });
    L.conso = .98 * L.conso + .02 * (E / 3.6 / Math.max(M.s - s_av, .05));
    const crit = { progres: clip(1 - v2 / Math.max(at(Rg.vdes, M.s), 1), 0, 1), energie: clip(L.conso / CONSO_REF - .5, 0, 1), confort: clip(Math.max(Math.abs(aeff) / 2, Math.abs(aeff - L.ap) / DT / 3), 0, 1),
                   gene: clip(P.gene / 4, 0, 1), connaissance: clip(1 - prev.g, 0, 1) }; L.ap = aeff; C.crit = crit;
    const det = {}; for (const k in P.det) det[k] = +P.det[k].toFixed(2);
    enregistre(J, M, { t: M.t, s: M.s, v: v2, u, a: aeff, e: E / 1e3, qui, statut: P.statut, viol, k: M.k, cible: M.cible, manoeuvre: P.manoeuvre, gamma: prev.g, gamma_autres: P.gamma_autres,
      jeux: det, crit, scene: M.scene(P.V), essais: { n: P.essais, garantis: P.garantis } });
    L.up = u; return true;
  }
  const fini = () => !L || L.M.fini || L.M.t >= tmax(L.R);
  function bilan(J) {
    const n = J.t.length || 1, hs = J.viol.map((v, i) => v.some(x => x !== 'coupé') ? i : -1).filter(i => i >= 0), D = J.demandes || [], dist = J.s.at(-1) || 1, E = J.e.reduce((p, q) => p + q, 0);
    return { duree: J.t.at(-1) || 0, distance: dist, kwh100: E / 3.6 / dist * 1e2, l100: E * 1e3 / PCI / dist * 1e5, systeme: J.qui.filter(q => q === 'systeme').length / n, garantis: J.statut.filter(s => s === 'garanti').length / n,
             hors_surete: hs.length, hors_surete_systeme: hs.filter(i => J.qui[i] === 'systeme').length, changements: J.changements,
             demandes: D.length, utiles: D.filter(d => d.utile).length, fausses: D.filter(d => !d.utile && !d.blocage).length, blocages: D.filter(d => d.blocage).length };
  }
  return { nouvelle, avance, avanceConducteur, conducteurFini: () => !L || !L.C0, fini, bilan, etat: () => L, vehicule: () => VEH, trajets: () => S_.trajets, agents: () => [S_.K.A.length, S_.KA.A.length], oublie: () => { KS[VEH] = neuf(); S_ = KS[VEH]; } };
})();
