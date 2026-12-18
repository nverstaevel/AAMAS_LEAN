// Moteur de la page DRP : la politique temporelle (D17, D20) portée de scripts/drp/temporelle.py,
// ligne à ligne, avec les options par défaut (NOEUDS = 300, sans ZONE, CARDINAL ni COULOIR).
// Vérifié contre Python sur les 270 problèmes d'étude (page/essai.js). Utilisable dans la page,
// dans un fil de calcul (Worker) ou sous node.
const DRP = (() => {
  const LIMITE = 100, K = 1e6, NOEUDS = 300;

  // --- le réseau d'une carte ----------------------------------------------------------------
  function reseau(C) {
    const n = C.points.length, pred = Array.from({ length: n }, () => []);
    C.succ.forEach((qs, p) => qs.forEach(q => pred[q].push(p)));
    const confSet = C.conf.map(l => new Set(l)), dist = new Map();
    function distVers(g) {          // pas jusqu'au point g (Infinity si jamais) : BFS à rebours
      if (!dist.has(g)) {
        const d = new Float64Array(n).fill(Infinity); d[g] = 0; const f = [g];
        for (let i = 0; i < f.length; i++) for (const p of pred[f[i]]) if (d[p] === Infinity) { d[p] = d[f[i]] + 1; f.push(p); }
        dist.set(g, d);
      }
      return dist.get(g);
    }
    return { C, n, succ: C.succ, conf: C.conf, confSet, distVers, pointDuNoeud: k => C.point_du_noeud[String(k)] };
  }

  // tas binaire (le moindre d'abord) ; les clés sont toutes distinctes (compteur), l'ordre de
  // sortie est donc celui de heapq
  class Tas {
    constructor(moins) { this.a = []; this.moins = moins; }
    get length() { return this.a.length; }
    push(x) { const a = this.a; a.push(x); let i = a.length - 1; while (i > 0) { const j = (i - 1) >> 1; if (!this.moins(a[i], a[j])) break; [a[i], a[j]] = [a[j], a[i]]; i = j; } }
    pop() {
      const a = this.a, r = a[0], x = a.pop();
      if (a.length) { a[0] = x; let i = 0; for (;;) { const l = 2 * i + 1, rr = l + 1; let m = i; if (l < a.length && this.moins(a[l], a[m])) m = l; if (rr < a.length && this.moins(a[rr], a[m])) m = rr; if (m === i) break; [a[i], a[m]] = [a[m], a[i]]; i = m; } }
      return r;
    }
    get premier() { return this.a[0]; }
  }
  // les pas 0 … t − 1 d'un plan, prolongé par son dernier point s'il est plus court
  const debut = (plan, t) => { const r = plan.slice(0, t); while (r.length < t) r.push(plan[plan.length - 1]); return r; };
  const lex = (x, y) => { for (let i = 0; i < x.length; i++) { if (x[i] < y[i]) return true; if (x[i] > y[i]) return false; } return false; };

  // --- la politique temporelle ---------------------------------------------------------------
  class Temporelle {
    constructor(R, but) {          // but : points des buts
      this.R = R; this.but = but; this.n = but.length; this.t = 0; this.plan = null;
      this.lexico = true;           // D23 ; false : D20
      this.version = 0; this.tente = new Map(); this.journal = []; this.noeuds = 0;
      this.B = new Uint8Array((LIMITE + 1) * R.n); this.marques = [];
    }
    ou(d, t, plan) { const p = plan || this.plan[d]; return t < p.length ? p[t] : p[p.length - 1]; }
    cout(d, plan) {
      const p = plan || this.plan[d], g = this.but[d];
      if (p[p.length - 1] !== g) return LIMITE;
      let T = p.length - 1; while (T > 0 && p[T - 1] === g) T--;
      return Math.min(T, LIMITE);
    }
    seul(d, pos, t) { const v = this.R.distVers(this.but[d])[pos[d]]; return Math.min(t + (v === Infinity ? K : v), LIMITE); }
    crit(d, pos, t) { return this.cout(d) - this.seul(d, pos, t); }
    // --- D23 : ne pas couper le chemin d'un autre --------------------------------------------
    // coupé : son plan n'arrive pas, et il ne pourrait plus atteindre son but avant la limite
    // même si tous les drones en route s'écartaient (seuls les buts des drones dont le plan
    // arrive font obstacle, à partir de leur pas d'arrivée). Sert à savoir qui consulter.
    coupe(d, t, pos, plans) {
      if (this.cout(d, plans[d]) < LIMITE) return false;
      const R = this.R, arr = [];
      for (let e = 0; e < this.n; e++) if (e !== d) { const a = this.cout(e, plans[e]); if (a < LIMITE) arr.push([a, this.but[e]]); }
      arr.sort((x, y) => x[0] - y[0] || x[1] - y[1]);
      const cle = d + '|' + t + '|' + pos[d] + '|' + arr.join(';');
      if (!this._coupe) this._coupe = new Map();
      if (this._coupe.has(cle)) return this._coupe.get(cle);
      let front = new Set([pos[d]]), res = true;
      for (let u = t; u <= LIMITE; u++) {
        if (front.has(this.but[d])) { res = false; break; }
        if (!front.size) break;
        const s = new Set(); for (const [a, b] of arr) if (a <= u + 1) for (const q of R.confSet[b]) s.add(q);
        const f2 = new Set(); for (const p of front) { if (!s.has(p)) f2.add(p); for (const q of R.succ[p]) if (!s.has(q)) f2.add(q); }
        front = f2;
      }
      this._coupe.set(cle, res); return res;
    }
    coupes(t, pos, plans) { const c = new Set(); for (let d = 0; d < this.n; d++) if (this.coupe(d, t, pos, plans)) c.add(d); return c; }
    // la clé de D23 : (drones dont le plan réel n'arrive pas, coût total)
    cle(plans) { let na = 0, s = 0; for (let d = 0; d < this.n; d++) { const c = this.cout(d, plans[d]); if (c >= LIMITE) na++; s += c; } return [na, s]; }
    avec(nouveaux) { const p = this.plan.slice(); for (const [x, q] of nouveaux) p[x] = q; return p; }
    // la réparation r du groupe G, ou mieux : r si elle baisse la clé ; si elle coupe des drones
    // de leur but, ils sont consultés (le groupe s'élargit à eux), et leur solution est prise si
    // elle fait mieux encore. Renvoie les nouveaux plans, ou null.
    accepte(G, t, pos, r) {
      if (r === null) return null;
      if (!this.lexico) { let av = 0; for (const x of G) av += this.cout(x); return r[0] < av ? r[1] : null; }
      const lt = (a, b) => a[0] < b[0] || (a[0] === b[0] && a[1] < b[1]);
      const p1 = this.avec(r[1]), k1 = this.cle(p1);
      if (!lt(k1, this.cle(this.plan))) return null;
      const avant = this.coupes(t, pos, this.plan), cc = [];
      for (const d of this.coupes(t, pos, p1)) if (!avant.has(d) && !G.has(d)) cc.push(d);
      if (cc.length) {
        const G2 = new Set([...G, ...cc]), r2 = this.reparer(G2, t, pos);
        if (r2 !== null && lt(this.cle(this.avec(r2[1])), k1)) return r2[1];
      }
      return r[1];
    }

    // meilleur plan permis de d depuis p0 au pas t0, sans conflit avec les réservations des
    // autres ni ses points interdits ; A* dans l'espace-temps (planifier en Python)
    planifier(d, t0, p0, autres, interdits) {
      const R = this.R, N = R.n, g = this.but[d], B = this.B, W = LIMITE + 1;
      for (const i of this.marques) B[i] = 0;
      this.marques.length = 0;
      const met = (t, q) => { const i = t * N + q; if (!B[i]) { B[i] = 1; this.marques.push(i); } };
      for (let t = t0; t <= LIMITE; t++) {
        for (const e of autres) for (const q of R.conf[this.ou(e, t)]) met(t, q);
        if (interdits && interdits.has(t)) for (const q of interdits.get(t)) met(t, q);
      }
      const dans = (t, q) => B[t * N + q] === 1;
      // apres[t] (pour le but seulement) : le but est-il réservé à un pas ≥ t ?
      const apresG = new Uint8Array(W + 1);
      for (let t = LIMITE; t >= t0; t--) apresG[t] = apresG[t + 1] || dans(t, g) ? 1 : 0;
      if (dans(t0, p0)) return null;
      const dist = R.distVers(g), h = p => (dist[p] === Infinity ? K : dist[p]);
      const cle = (p, t) => p * W + t, pere = new Map();
      const depart = cle(p0, t0); pere.set(depart, -1);
      const tas = new Tas(lex); tas.push([t0 + h(p0), t0, 0, p0]);
      let num = 0, mfin = [p0, t0], mh = h(p0);
      while (tas.length) {
        const [, t, , p] = tas.pop();
        if (p === g) return this.reconstruire(pere, cle(g, t), W);
        const hp = h(p);
        if (hp < mh || (hp === mh && t > mfin[1])) { mfin = [p, t]; mh = hp; }
        if (t === LIMITE) continue;
        const cand = [p, ...R.succ[p]];
        for (const q of cand) {
          const s = cle(q, t + 1);
          if (pere.has(s) || dans(t + 1, q)) continue;
          if (q === g && apresG[t + 1]) continue;
          pere.set(s, cle(p, t)); num++;
          tas.push([t + 1 + h(q), t + 1, num, q]);
        }
      }
      let fin = mfin;
      const libreDepuis = (p, t) => { for (let u = t; u <= LIMITE; u++) if (dans(u, p)) return false; return true; };
      if (!libreDepuis(fin[0], fin[1])) {
        const etats = [...pere.keys()].map(k => [Math.floor(k / W), k % W]);
        etats.sort((a, b) => b[1] - a[1]);   // tri stable, comme sorted en Python
        fin = etats.find(([p, t]) => libreDepuis(p, t)) || null;
      }
      return fin ? this.reconstruire(pere, cle(fin[0], fin[1]), W) : null;
    }
    reconstruire(pere, fin, W) {
      const c = []; let s = fin;
      while (s !== -1) { c.push(Math.floor(s / W)); s = pere.get(s); }
      return c.reverse();
    }

    // meilleur plan joint du groupe G sous les réservations des autres (reparer en Python)
    reparer(Gset, t, pos) {
      const G = [...Gset].sort((a, b) => a - b), n = this.n, Rr = this.R;
      const autres = []; for (let e = 0; e < n; e++) if (!Gset.has(e)) autres.push(e);
      const sauve = new Map(G.map(x => [x, this.plan[x]]));
      const planDe = (x, inter) => { const p = this.planifier(x, t, pos[x], autres, inter); return p === null ? null : debut(sauve.get(x), t).concat(p); };
      let meilleur = null;
      // première solution, par rang de criticité
      // D23 : un drone dont le plan n'arrive pas passe d'abord, d'autant plus tôt qu'il lui reste
      // peu de marge avant la limite (criticité anticipée) ; sinon par criticité décroissante
      const cleRang = x => {
        const c = this.cout(x), s = this.seul(x, pos, t);
        if (this.lexico && c >= LIMITE) return [0, LIMITE - s];
        return [this.lexico ? 1 : 0, -(c - s)];
      };
      const ordre = G.slice().sort((a, b) => { const ka = cleRang(a), kb = cleRang(b); return ka[0] - kb[0] || ka[1] - kb[1] || a - b; });
      // D23 : la recherche minimise le potentiel démontré (M par drone qui n'arrive pas, plus la somme)
      const poids = c => c + (this.lexico && c >= LIMITE ? LIMITE * n + 1 : 0);
      const faits = [];
      for (const x of ordre) {
        const p = this.planifier(x, t, pos[x], autres.concat(faits), null);
        if (p === null) break;
        this.plan[x] = debut(sauve.get(x), t).concat(p); faits.push(x);
      }
      if (faits.length === G.length) meilleur = [G.reduce((s, x) => s + poids(this.cout(x)), 0), new Map(G.map(x => [x, this.plan[x]]))];
      for (const x of G) this.plan[x] = sauve.get(x);
      // recherche par conflits
      const racine = new Map();
      for (const x of G) { const p = planDe(x, null); if (p === null) return meilleur; racine.set(x, p); }
      const conflits = plans => {
        for (let u = t; u <= LIMITE; u++) {
          const q = G.map(x => this.ou(x, u, plans.get(x)));
          for (let i = 0; i < G.length; i++) for (let j = i + 1; j < G.length; j++)
            if (Rr.confSet[q[i]].has(q[j])) return [G[i], G[j], u, q[i], q[j]];
        }
        return null;
      };
      const branches = (k, plans) => {
        const [a, b, u, qa, qb] = k, arrA = this.cout(a, plans.get(a)) <= u, arrB = this.cout(b, plans.get(b)) <= u;
        const zone = q => { const m = new Map(); for (let v = u; v <= LIMITE; v++) m.set(v, Rr.conf[q]); return m; };
        if (arrB && !arrA) return [[b, new Map([[u, [qb]]])], [a, zone(qb)]];
        if (arrA && !arrB) return [[a, new Map([[u, [qa]]])], [b, zone(qa)]];
        return [[a, new Map([[u, [qa]]])], [b, new Map([[u, [qb]]])]];
      };
      const enfants = (k, inter, plans) => branches(k, plans).map(([x, ajout]) => {
        const inter2 = new Map(inter), ix = new Map();
        for (const [v, s] of inter.get(x)) ix.set(v, new Set(s));
        for (const [v, s] of ajout) { if (!ix.has(v)) ix.set(v, new Set()); for (const q of s) ix.get(v).add(q); }
        inter2.set(x, ix);
        const p = planDe(x, ix);
        if (p === null) return null;
        const plans2 = new Map(plans); plans2.set(x, p);
        return [G.reduce((s, y) => s + poids(this.cout(y, plans2.get(y))), 0), inter2, plans2];
      });
      let num = 0;
      const c0 = G.reduce((s, x) => s + poids(this.cout(x, racine.get(x))), 0);
      const tas = new Tas((x, y) => lex([x[0], x[1], x[2]], [y[0], y[1], y[2]]));
      tas.push([c0, c0, num, new Map(G.map(x => [x, new Map()])), racine]);
      let noeuds = 0;
      while (tas.length && noeuds < NOEUDS) {
        const [f, c, , inter, plans] = tas.pop();
        if (meilleur !== null && f >= meilleur[0]) break;
        noeuds++;
        const k = conflits(plans);
        if (k === null) { meilleur = [c, plans]; break; }
        for (const e of enfants(k, inter, plans)) { if (!e) continue; num++; tas.push([e[0], e[0], num, e[1], e[2]]); }
      }
      this.noeuds += noeuds;
      return meilleur;
    }

    // ceux dont les réservations croisent le plan qu'aurait seul (sous les arrivés) un membre
    geneurs(G, t, pos, fixes) {
      const R = this.R, gene = new Set(), fx = [...fixes];
      for (const x of G) {
        let p = this.planifier(x, t, pos[x], fx, null);
        if (p === null) continue;
        p = debut(this.plan[x], t).concat(p);
        for (let e = 0; e < this.n; e++) {
          if (G.has(e) || fixes.has(e) || gene.has(e)) continue;
          for (let u = t; u <= LIMITE; u++) if (R.confSet[this.ou(x, u, p)].has(this.ou(e, u))) { gene.add(e); break; }
        }
      }
      return gene;
    }

    decide(pos) {
      const n = this.n, t = this.t;
      if (this.plan === null) { this.plan = pos.map(p => [p]); this.solo0 = pos.map((p, d) => this.seul(d, pos, 0)); }
      const fixes = new Set(); for (let d = 0; d < n; d++) if (pos[d] === this.but[d]) fixes.add(d);
      // pour le journal : la somme des criticités de D20 (coût du plan moins coût seul au départ)
      const somme = () => { let s = 0; for (let d = 0; d < n; d++) s += this.cout(d) - this.solo0[d]; return s; };
      for (;;) {
        const crit = new Map(); for (let d = 0; d < n; d++) if (!fixes.has(d)) crit.set(d, this.cout(d) - this.seul(d, pos, t));
        const ordre = [...crit.keys()].sort((a, b) => crit.get(b) - crit.get(a) || a - b);
        let repare = false;
        for (const d of ordre) {
          if (crit.get(d) <= 0) continue;
          const nv = this.accepte(new Set([d]), t, pos, this.reparer(new Set([d]), t, pos));
          if (nv !== null) {
            const avant = somme(), na0 = this.cle(this.plan)[0]; for (const [x, p] of nv) this.plan[x] = p; this.version++; repare = true;
            this.journal.push({ t, groupe: [...nv.keys()].sort((a, b) => a - b), avant, apres: somme(), par: d, na: [na0, this.cle(this.plan)[0]] });
            break;
          }
        }
        if (repare) continue;
        for (const d of ordre) {
          if (crit.get(d) <= 0 || this.tente.get(d) === this.version) continue;
          this.tente.set(d, this.version);
          const G = new Set([d]);
          for (;;) {
            const nv = this.accepte(G, t, pos, this.reparer(G, t, pos));
            if (nv !== null) {
              const s0 = somme(), na0 = this.cle(this.plan)[0]; for (const [x, p] of nv) this.plan[x] = p;
              this.version++; repare = true;
              this.journal.push({ t, groupe: [...new Set([...G, ...nv.keys()])].sort((a, b) => a - b), avant: s0, apres: somme(), par: d, na: [na0, this.cle(this.plan)[0]] });
              break;
            }
            let nouveaux = this.geneurs(G, t, pos, fixes);
            if (!nouveaux.size) { nouveaux = new Set(); for (let e = 0; e < n; e++) if (!fixes.has(e) && !G.has(e)) nouveaux.add(e); }
            if (!nouveaux.size) break;
            for (const e of nouveaux) G.add(e);
          }
          if (repare) break;
        }
        if (!repare) break;
      }
      const y = []; for (let d = 0; d < n; d++) y.push(this.ou(d, t + 1));
      this.t++;
      return y;
    }
  }

  // --- les autres politiques de la page ------------------------------------------------------
  // seul : chacun ne répare que seul (pas de groupe)
  // D20 : une seule somme (le coût total), sans l'ordre des arrivées ni la consultation
  class SommeSeule extends Temporelle { constructor(R, but) { super(R, but); this.lexico = false; } }
  class Seul extends Temporelle {
    constructor(R, but) { super(R, but); this.lexico = false; }   // la règle de D20, sans groupe
    decide(pos) {
      const n = this.n, t = this.t;
      if (this.plan === null) { this.plan = pos.map(p => [p]); this.solo0 = pos.map((p, d) => this.seul(d, pos, 0)); }
      const fixes = new Set(); for (let d = 0; d < n; d++) if (pos[d] === this.but[d]) fixes.add(d);
      for (;;) {
        const ordre = []; for (let d = 0; d < n; d++) if (!fixes.has(d)) ordre.push(d);
        const cr = d => this.cout(d) - this.seul(d, pos, t);
        ordre.sort((a, b) => cr(b) - cr(a) || a - b);
        let repare = false;
        for (const d of ordre) {
          if (cr(d) <= 0) continue;
          const r = this.reparer(new Set([d]), t, pos);
          if (r !== null && r[0] < this.cout(d)) { let s0 = 0; for (let e = 0; e < n; e++) s0 += this.cout(e) - this.solo0[e]; this.plan[d] = r[1].get(d); let s1 = 0; for (let e = 0; e < n; e++) s1 += this.cout(e) - this.solo0[e]; this.journal.push({ t, groupe: [d], avant: s0, apres: s1, par: d }); repare = true; break; }
        }
        if (!repare) break;
      }
      const y = []; for (let d = 0; d < n; d++) y.push(this.ou(d, t + 1));
      this.t++;
      return y;
    }
  }
  // priorités fixes : chacun planifie une fois, dans l'ordre des numéros, en évitant ceux d'avant
  class Priorites extends Temporelle {
    decide(pos) {
      const n = this.n, t = this.t;
      if (this.plan === null) {
        this.plan = pos.map(p => [p]); const faits = [];
        for (let d = 0; d < n; d++) { const p = this.planifier(d, 0, pos[d], faits, null); if (p) this.plan[d] = p; faits.push(d); }
      }
      const y = []; for (let d = 0; d < n; d++) y.push(this.ou(d, t + 1));
      this.t++;
      return y;
    }
  }
  // réservation : chacun propose le pas suivant de son plus court chemin ; un pas n'est fait
  // que s'il n'entre pas en conflit (règle de D1, rang = numéro). Sûr, sans criticité.
  class Reservation extends Temporelle {
    decide(pos) {
      const R = this.R, n = this.n;
      if (this.plan === null) this.plan = pos.map(p => [p]);
      const prop = pos.map((p, d) => {
        if (p === this.but[d]) return p;
        const dv = R.distVers(this.but[d]); let m = null;
        for (const q of R.succ[p]) if (m === null || dv[q] < dv[m]) m = q;
        return m;
      });
      const avance = d => {
        for (let e = 0; e < n; e++) if (e !== d && R.confSet[prop[d]].has(pos[e])) return false;
        for (let e = 0; e < n; e++) if (e !== d && R.confSet[prop[d]].has(prop[e]) && !(e < d)) return false;
        return true;
      };
      const y = pos.map((p, d) => (avance(d) ? prop[d] : p));
      for (let d = 0; d < n; d++) this.plan[d] = this.plan[d].slice(0, this.t + 1).concat([y[d]]);
      this.t++;
      return y;
    }
  }
  const POLITIQUES = { amas: Temporelle, amas20: SommeSeule, seul: Seul, priorites: Priorites, reservation: Reservation };

  // --- un épisode, pas à pas -----------------------------------------------------------------
  const reseaux = {};
  function episode(carte, depart, but, mode) {
    if (!reseaux[carte]) reseaux[carte] = reseau(DRP_CARTES[carte]);
    const R = reseaux[carte], pd = depart.map(R.pointDuNoeud), pb = but.map(R.pointDuNoeud);
    const A = new POLITIQUES[mode](R, pb), n = pb.length;
    let pos = pd.slice(), t = 0;
    const solo = pd.map((p, d) => { const v = R.distVers(pb[d])[p]; return Math.min(v, LIMITE); });
    const arrivee = new Array(n).fill(null);
    const planifie = mode !== 'reservation';
    function image(ms) {
      const plans = A.plan ? A.plan.map(p => p.slice(t)) : pos.map(p => [p]);
      // coût prévu : le plan pour les politiques qui planifient ; sinon, l'arrivée si elle a eu
      // lieu, ou rien (inconnu avant la fin)
      const prevu = pos.map((p, d) => arrivee[d] !== null ? arrivee[d] : planifie && A.plan ? A.cout(d) : null);
      // criticité (D20) : coût prévu moins coût seul au départ ; sans plan, le retard déjà pris
      // (pas écoulés + distance restante − coût seul au départ)
      const crit = pos.map((p, d) => {
        if (prevu[d] !== null) return prevu[d] - solo[d];
        const v = R.distVers(pb[d])[p]; return Math.min(t + v, LIMITE) - solo[d];
      });
      const coll = collision();
      return { t, pos: pos.slice(), plans, prevu, crit, solo, arrivee: arrivee.slice(), journal: A.journal.splice(0), noeuds: A.noeuds, ms,
        planifie, fini: t >= LIMITE || coll || pos.every((p, d) => p === pb[d]), collision: coll };
    }
    function collision() { for (let a = 0; a < n; a++) for (let b = a + 1; b < n; b++) if (R.confSet[pos[a]].has(pos[b])) return true; return false; }
    function pas() {
      const t0 = Date.now();
      const y = A.decide(pos);
      pos = y; t++;
      for (let d = 0; d < n; d++) if (arrivee[d] === null && pos[d] === pb[d]) arrivee[d] = t;
      return image(Date.now() - t0);
    }
    function premier() {        // décision au pas 0 sans bouger : les plans de départ
      return image(0);
    }
    return { pas, premier, n, R, but: pb, depart: pd, A };
  }

  // --- une carte à partir de ses nœuds et de ses arêtes, comme l'environnement officiel -------
  // Un drone va en ligne droite de 5 par pas, position arrondie au centième, jusqu'à être à 5 au
  // plus du nœud visé : ses positions de fin de pas sont les points de l'arête. Deux points sont
  // en conflit à moins de 5 l'un de l'autre. Même ordre des points que l'export Python.
  const r2 = v => Math.round(v * 100) / 100;
  function construire(noeuds, aretes) {
    const pos = noeuds.map(p => [r2(p[0]), r2(p[1])]), N = pos.length;
    const points = pos.map(p => p.slice()), noeud_de = pos.map((_, i) => i), arete_de = pos.map(() => null);
    const voisins = pos.map(() => []), trace = new Map();
    for (const [u, v] of aretes) { voisins[u].push(v); voisins[v].push(u); }
    for (const [u, v] of aretes) for (const [a, b] of [[u, v], [v, u]]) {
      const ids = []; let [x, y] = pos[a]; const [gx, gy] = pos[b];
      for (let k = 0; k < 1000; k++) {
        const dx = gx - x, dy = gy - y, d = Math.sqrt(dx * dx + dy * dy);
        if (d <= 5) break;
        x = r2(x + 5 * dx / d); y = r2(y + 5 * dy / d);
        ids.push(points.length); points.push([x, y]); noeud_de.push(-1); arete_de.push([a, b]);
      }
      trace.set(a + ',' + b, ids);
    }
    const succ = points.map(() => []);
    for (let n = 0; n < N; n++) for (const v of voisins[n]) { const t = trace.get(n + ',' + v); succ[n].push(t.length ? t[0] : v); }
    for (const [key, ids] of trace) { const b = +key.split(',')[1]; ids.forEach((p, k) => succ[p].push(k + 1 < ids.length ? ids[k + 1] : b)); }
    const conf = points.map(p => { const c = []; points.forEach((q, j) => { if (Math.hypot(p[0] - q[0], p[1] - q[1]) < 5) c.push(j); }); return c; });
    const point_du_noeud = {}; for (let n = 0; n < N; n++) point_du_noeud[n] = n;
    return { noeuds: pos, aretes, points, noeud_de, arete_de, point_du_noeud, succ, conf, drones: [] };
  }

  // --- une carte aléatoire de nN nœuds, reproductible par sa graine ---------------------------
  // Nœuds tirés dans un carré, à 14 au moins l'un de l'autre ; arêtes du graphe de voisinage
  // relatif (connexe, sans croisement, comme un réseau de rues), plus la moitié des arêtes de
  // Gabriel restantes, pour qu'il y ait des boucles et donc des choix de chemin.
  function alea(graine) {
    let s = graine >>> 0;
    return () => { s = (s + 0x6D2B79F5) >>> 0; let x = s; x = Math.imul(x ^ (x >>> 15), x | 1); x ^= x + Math.imul(x ^ (x >>> 7), x | 61); return ((x ^ (x >>> 14)) >>> 0) / 4294967296; };
  }
  function aleatoire(nN, graine) {
    const rnd = alea(graine), L = 24 * Math.sqrt(nN), P = [];
    let dmin = 14;
    while (P.length < nN) {
      let ok = false;
      for (let essai = 0; essai < 2000 && !ok; essai++) {
        const p = [rnd() * L, rnd() * L];
        if (P.every(q => Math.hypot(p[0] - q[0], p[1] - q[1]) >= dmin)) { P.push(p); ok = true; }
      }
      if (!ok) dmin *= 0.9;
    }
    const d2 = (a, b) => (P[a][0] - P[b][0]) ** 2 + (P[a][1] - P[b][1]) ** 2, aretes = [];
    for (let a = 0; a < nN; a++) for (let b = a + 1; b < nN; b++) {
      let rng = true, gab = true; const dab = d2(a, b), mx = (P[a][0] + P[b][0]) / 2, my = (P[a][1] + P[b][1]) / 2;
      for (let c = 0; c < nN && (rng || gab); c++) {
        if (c === a || c === b) continue;
        if (Math.max(d2(a, c), d2(b, c)) < dab) rng = false;
        if ((P[c][0] - mx) ** 2 + (P[c][1] - my) ** 2 < dab / 4) gab = false;
      }
      if (rng || (gab && rnd() < 0.5)) aretes.push([a, b]);
    }
    const C = construire(P, aretes); C.graine = graine; return C;
  }

  // tirer un problème comme le générateur officiel : 2n nœuds distincts, départs puis buts
  function tirer(carte, n, alea) {
    const C = DRP_CARTES[carte], N = C.noeuds.length, noeuds = [...Array(N).keys()];
    for (let i = 0; i < 2 * n; i++) { const j = i + Math.floor(alea() * (N - i)); [noeuds[i], noeuds[j]] = [noeuds[j], noeuds[i]]; }
    return { depart: noeuds.slice(0, n), but: noeuds.slice(n, 2 * n) };
  }
  return { LIMITE, episode, tirer, reseau, POLITIQUES, construire, aleatoire };
})();

// fil de calcul : un épisode par fil, une image par pas
if (typeof window === 'undefined' && typeof importScripts === 'function') {
  let ep = null;
  self.onmessage = e => {
    const m = e.data;
    if (m.cartes) { self.DRP_CARTES = m.cartes; return; }
    if (m.ouvre) { if (m.ouvre.def) self.DRP_CARTES[m.ouvre.carte] = m.ouvre.def; ep = DRP.episode(m.ouvre.carte, m.ouvre.depart, m.ouvre.but, m.ouvre.mode); self.postMessage({ id: m.id, im: ep.premier() }); return; }
    if (m.pas && ep) self.postMessage({ id: m.id, im: ep.pas() });
  };
}
