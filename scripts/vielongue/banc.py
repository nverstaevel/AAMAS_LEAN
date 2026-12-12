"""Banc « vie longue » : un passage = un système, une méthode, une graine, un réglage (PROTOCOLE.md).
Produit les mesures d'organisation (O1 à O7), de précision et de coût, et des cartes de l'organisation.
usage : ../series/venv/bin/python banc.py <S1|S2> <methode> <graine> [T=...] [k=v ...]
méthodes : ctx (ctxlearn, zone fixe), gp-fenetre (+ BOCPD sur ses résidus), gp-locaux, arbre."""
import os, sys, json, time, numpy as np
from sklearn.metrics import adjusted_rand_score, roc_auc_score, homogeneity_score
from scipy.stats import spearmanr
import systemes as SY, concurrents as CO, explications as EX

ICI = os.path.dirname(os.path.abspath(__file__))
SNAP, EVAL, NGRILLE, FEN, FEN_RETOUR = 500, 10000, 4000, 2000, 2000
T_DEFAUT = dict(S1=1_000_000, S2=200_000)
B = 20000                                                   # budget de points stockés (section 4)


# ------------------------------------------------------------------ vérité sur une grille --------------------
def verite_grille(sys_, v, G, t, T):
    """Régime vrai, f sans bruit, entrées pertinentes, et masque « frontière oblique » des points G à l'instant t."""
    if sys_ == 'S1':
        r = v['regime_de'](G, t); f = SY.s1_f(G, r)
        return r, f, {k: v['pertinentes'][k] for k in set(r.tolist())}, np.isin(r, list(v['obliques']))
    dans = v['region'](G); periode = 0 if t < T // 4 else (1 if t < 3 * T // 4 else 2)
    r = np.where(dans, 1 + periode, 0); f = v['f'](G, t)
    E = {0: {0, 1}, 1: {0, 1}, 2: {0, 1, 3}, 3: {3}}
    return r, f, {k: E[k] for k in set(r.tolist())}, np.zeros(len(G), bool)


def frontieres(sys_, regimes):
    """Entrées qui CHOISISSENT le régime (frontières de sa région), par régime."""
    if sys_ == 'S1':
        return {g: ({0, 3} if g < 4 else {0, 4, 5}) for g in regimes}
    return {g: {2} for g in regimes}


def mesures_carte(qui, pred, statut, r, f, E, obl, pertinence, crit_de=None):
    """O1, O2, O6, O7 sur une carte (une grille, un instant)."""
    out = {}
    for nom, m in (('tout', np.ones(len(r), bool)), ('alignes', ~obl), ('obliques', obl)):
        if m.sum() > 50 and len(set(r[m].tolist())) > 1:
            out[f'O1_ari_{nom}'] = float(adjusted_rand_score(r[m], qui[m]))
            out[f'O1_homogeneite_{nom}'] = float(homogeneity_score(r[m], qui[m]))   # chaque zone dans un seul régime
    out['O7_couverture'] = float((qui != 0).mean())
    out['O7_zones_qui_repondent'] = int(len(set(qui[qui != 0].tolist())))
    if pertinence is not None:
        auc = {'alignes': [], 'obliques': []}
        for lab in set(qui[qui != 0].tolist()):
            m = qui == lab
            if m.sum() < 20 or lab not in pertinence:
                continue
            rr = np.bincount(r[m]).argmax(); vrai = np.array([j in E.get(rr, set()) for j in range(len(pertinence[lab]))])
            if 0 < vrai.sum() < len(vrai):
                auc['obliques' if obl[m].mean() > 0.5 else 'alignes'].append((roc_auc_score(vrai, pertinence[lab]), m.sum()))
        for k, L in auc.items():
            if L:
                out[f'O2_auc_{k}'] = float(np.average([a for a, _ in L], weights=[w for _, w in L]))
    e2 = (pred - f) ** 2
    rep = statut != 2
    if rep.any():
        out['O6_err_repond'] = float(np.sqrt(e2[rep].mean()))
    if (~rep).any():
        out['O6_err_repli'] = float(np.sqrt(e2[~rep].mean()))
    if crit_de is not None and rep.sum() > 50:
        c = np.array([crit_de.get(int(q), np.nan) for q in qui]); m = rep & np.isfinite(c)
        if m.sum() > 50:
            out['O6_spearman_crit_erreur'] = float(spearmanr(c[m], e2[m]).statistic)
    return out


# ------------------------------------------------------------------ régions touchées par un changement --------
def regions_touchees(sys_, v, i):
    """Pour le i-e changement : liste des régions (cellules S1, ou 'D' pour S2) dont la fonction change."""
    if sys_ == 'S2':
        return ['D']
    ph = [p for p, _ in v['phases']]; a, b = ph[i], ph[i + 1]
    return sorted({c for p in (a, b) if p != 'A' for c in ((0, 1) if p == 'B' else (2, 3))})


def region_de_centre(sys_, C):
    if sys_ == 'S2':
        return np.where(C[:, 2] > 0.8, 'D', 'hors')
    return SY.s1_cellule(C)


# ------------------------------------------------------------------ un passage -------------------------------
def passage(sys_, methode, graine, T=None, **reg):
    T = int(T or T_DEFAUT[sys_]); X, y, v = SY.SYSTEMES[sys_](T, graine); d = X.shape[1]
    expl = bool(reg.pop('EXPL', 0)); t_expl = {int(np.ceil(t / SNAP) * SNAP) for t in EX.instants(T, v['changements'])} if expl else set()
    explications = []; Xe = None
    G = np.random.default_rng(10_000 + graine).uniform(0, 1, (NGRILLE, d))
    t0 = time.time(); P = np.empty(T); statut = np.full(T, 2, np.uint8)
    cartes, serie_crit, evenements, retours, alarmes, idmax = [], [], [], [], [], {}
    serie_calib = []; retour_debuts = {}
    if sys_ == 'S1':
        vus = set()
        for p, a in v['phases']:
            if p in vus and a + FEN_RETOUR <= T:
                retour_debuts[a] = p
            vus.add(p)
    prem = {}
    if sys_ == 'S1':
        for p, a in v['phases']:
            prem.setdefault(p, a)

    if methode == 'ctx-meca':                   # variante ajoutée le 2026-12-12 (PROTOCOLE 9 bis), avant toute mesure
        reg = dict(dict(boundary_split=0.05, dormancy=True), **reg)
    if methode in ('ctx', 'ctx-meca'):
        import ctxlearn as cl
        src = cl.sources.RecursiveLinear(d, lam=float(reg.pop('lam', 0.999))); S = np.empty(T)
        poids = np.empty((T // SNAP + 1, d + 1))
        for i in range(T):
            if i % SNAP == 0:
                poids[i // SNAP] = src.w
            S[i] = src.predict_one(X[i]); src.learn_one(X[i], y[i])
        p = cl.Params(**dict(dict(capacity=B // int(reg.get('memory', 200)), overflow='forget', n_min=10, destroy=100.0,
                                  zone_follows=False, adapt_every=50, adapt_steps=5), **reg))
        c = cl.Collective(d, p); precedent = None; hist_err = []
        for a in range(0, T, SNAP):
            b = min(a + SNAP, T)
            ret = [r for r in retour_debuts if a <= r < b or (r < a < r + FEN_RETOUR)]
            if ret:                                            # pas à pas : qui répond pendant un retour
                for i in range(a, b):
                    if i in retour_debuts:
                        idmax[i] = int(max(c.snapshot()['id'], default=0))
                    yh, st, who = c.predict(X[i:i + 1], S[i:i + 1]); P[i], statut[i] = yh[0], st[0]
                    for r in ret:
                        if r <= i < r + FEN_RETOUR:
                            retours.append((r, i, int(who[0])))
                    c.learn(X[i:i + 1], y[i:i + 1], S[i:i + 1])
            else:
                P[a:b], statut[a:b] = c.learn(X[a:b], y[a:b], S[a:b])
            o = c.snapshot()
            C = 0.5 * (o['lo'] + o['hi']); reg_c = region_de_centre(sys_, C); crit = o['err'] / np.maximum(o['errsrc'], 1e-12)
            serie_crit.append((b, signal_regions(sys_, o, precedent, hist_err, SEUILS.get(methode, SEUIL)['recul'])))
            if CALIB:                                           # calibrage des seuils (graines de conception) : autres reculs
                serie_calib.append((b, {R: signal_regions(sys_, o, precedent, hist_err, R) for R in RECULS_CALIB}))
            hist_err.append({int(i): float(e) for i, e in zip(o['id'], o['err'])})
            if precedent is not None:
                evenements.append(evenements_entre(precedent, o, reg_c, b))
            precedent = dict(o, reg_c=reg_c)
            if b % EVAL == 0 or b == T:
                Sg = np.c_[G, np.ones(len(G))] @ poids[min(b // SNAP, len(poids) - 1)]
                yh, st, who = c.predict(G, Sg)
                r, f, E, obl = verite_grille(sys_, v, G, b - 1, T)
                pert = {int(i): 1.0 / l for i, l in zip(o['id'], o['ls'])}
                crit_de = {int(i): float(k) for i, k in zip(o['id'], crit)}
                m = mesures_carte(who.astype(np.int64), yh, st, r, f, E, obl, pert, crit_de)
                m.update(t=b, agents=int(len(o['id'])), utiles=int(o['useful'].sum()))
                cartes.append(m)
                if b in (T // 2, T) or b == EVAL:
                    sauver_carte(sys_, methode, graine, b, o, who, G, r)
            if b in t_expl:
                w = poids[min(b // SNAP, len(poids) - 1)]; Xe = G[:EX.N_EXPL]
                fm = lambda Z, w=w: c.predict(np.asarray(Z, float), np.c_[Z, np.ones(len(Z))] @ w)[0]
                _, _, who_e = c.predict(Xe, np.c_[Xe, np.ones(len(Xe))] @ w)
                r, f, E, obl = verite_grille(sys_, v, Xe, b - 1, T)
                explications.append(EX.carte_explications(b, 'ctx', Xe, r, E, obl, fm, fond_de(X[max(0, b - 2000):b]), who_e, o, graine, frontieres(sys_, set(r.tolist()))))
                Xr, yr = X[b - EX.N_ARBRE:b], y[b - EX.N_ARBRE:b]          # arbres de règles (X5, T1, T2)
                rA, fA, EA, _ = verite_grille(sys_, v, Xr, b - 1, T)
                explications[-1].update(EX.arbres(b, Xr, yr, rA, fA, EA, collective=c, f_modele=fm))
        cout = dict(agents_fin=int(len(precedent['id'])), crees=int(precedent['created']), detruits=int(precedent['destroyed']))
    else:
        mod = {'gp-fenetre': CO.GPFenetre, 'gp-locaux': CO.GPLocaux, 'arbre': CO.ArbreAdaptatif}[methode](d, **reg)
        bo = CO.BOCPD(**BOCPD_REGLAGE) if methode == 'gp-fenetre' else None
        zones_prec = None
        for i in range(T):
            P[i] = mod.predire(X[i]); statut[i] = 0
            if bo is not None and i >= mod.PAS and bo.observer(y[i] - P[i]):
                alarmes.append(i)
            if mod.lisible and i in retour_debuts and hasattr(mod, 'ids'):
                idmax[i] = max(mod.ids, default=0)
            if i in retour_debuts or any(r <= i < r + FEN_RETOUR for r in retour_debuts):
                for r in retour_debuts:
                    if r <= i < r + FEN_RETOUR and mod.lisible:
                        retours.append((r, i, int(mod.qui(X[i:i + 1])[0])))
            mod.apprendre(X[i], y[i])
            b = i + 1
            if b % SNAP == 0 and mod.lisible and mod.zones() is not None:
                z = mod.zones(); ids = np.array(list(z.keys())); C = np.array(list(z.values()))
                reg_c = region_de_centre(sys_, C)
                if zones_prec is not None:
                    nes = set(ids.tolist()) - set(zones_prec); evenements.append(dict(t=b, naissances_par_region=compte(
                        [reg_c[k] for k, j in enumerate(ids) if j in nes])))
                zones_prec = ids.tolist()
            if b in t_expl and methode == 'gp-fenetre' and mod.C is not None:
                Xe = G[:EX.N_EXPL]; r, f, E, obl = verite_grille(sys_, v, Xe, b - 1, T)
                explications.append(EX.carte_explications(b, methode, Xe, r, E, obl, mod.predire_lot, fond_de(X[max(0, b - 2000):b]), graine=graine, F=frontieres(sys_, set(r.tolist()))))
                Xr, yr = X[b - EX.N_ARBRE:b], y[b - EX.N_ARBRE:b]          # T3 : arbre distillé de SHAP
                rA, fA, EA, _ = verite_grille(sys_, v, Xr, b - 1, T)
                phiA, _ = EX.kernel_shap(mod.predire_lot, fond_de(X[max(0, b - 2000):b]), Xr)
                explications[-1].update(EX.arbres(b, Xr, yr, rA, fA, EA, phi=phiA))
            if b % EVAL == 0 or b == T:
                yh = np.array([mod.predire(g) for g in G]) if not hasattr(mod, 'predire_lot') else mod.predire_lot(G)
                r, f, E, obl = verite_grille(sys_, v, G, b - 1, T)
                if mod.lisible:
                    who = mod.qui(G).astype(np.int64); m = mesures_carte(who, yh, np.zeros(len(G), int), r, f, E, obl, mod.pertinence())
                else:
                    m = dict(O6_err_repond=float(np.sqrt(((yh - f) ** 2).mean())))
                m.update(t=b); cartes.append(m)
        cout = {}
    secondes = time.time() - t0
    if CALIB:                                                # signaux bruts pour régler les seuils hors ligne
        os.makedirs(CALIB, exist_ok=True); base = os.path.join(CALIB, f'{sys_}-{methode}-{graine}')
        json.dump(dict(serie=serie_calib, changements=[int(c) for c in v['changements']], T=T), open(base + '-serie.json', 'w'))
        if methode == 'gp-fenetre':
            np.save(base + '-residus.npy', (y - P).astype(np.float32))
    return dict(systeme=sys_, methode=methode, graine=graine, T=T, reglages=reg, secondes=round(secondes, 1),
                us_par_pas=round(1e6 * secondes / T, 1), precision=precision(sys_, v, P, y, T, prem),
                cartes=cartes, O3=detection(sys_, v, serie_crit, alarmes if methode == 'gp-fenetre' else None, T, SEUILS.get(methode, SEUIL)), O4=mesure_retours(retours, retour_debuts, idmax, P, y, prem),
                O5=activite(sys_, evenements, T) if evenements else None, cout=cout, explications=explications,
                part_repli=float((statut == 2).mean()))


def compte(L):
    out = {}
    for k in L:
        out[str(k)] = out.get(str(k), 0) + 1
    return out


def evenements_entre(a, b, reg_c, t):
    """Entre deux instantanés : naissances, morts, rétractations et extensions, par région du centre de la zone."""
    ia = {int(i): k for k, i in enumerate(a['id'])}; ib = {int(i): k for k, i in enumerate(b['id'])}
    nes = [reg_c[ib[i]] for i in ib if i not in ia]; morts = [a['reg_c'][ia[i]] for i in ia if i not in ib]
    retr, ext = {}, {}
    for i, k in ib.items():
        if i in ia:
            g = str(reg_c[k]); retr[g] = retr.get(g, 0) + int(b['retractions'][k] - a['retractions'][ia[i]])
            ext[g] = ext.get(g, 0) + int(b['extensions'][k] - a['extensions'][ia[i]])
    return dict(t=t, naissances_par_region=compte(nes), morts_par_region=compte(morts), retractions_par_region=retr,
                extensions_par_region=ext, agents_par_region=compte([str(x) for x in reg_c]))


def precision(sys_, v, P, y, T, prem):
    e2 = (P - y) ** 2; out = dict(rmse=float(np.sqrt(e2.mean())), rmse_derniere_moitie=float(np.sqrt(e2[T // 2:].mean())))
    ch = [c for c in v['changements'] if c + FEN <= T]
    if ch:
        out['rmse_apres_changement'] = float(np.sqrt(np.concatenate([e2[c:c + FEN] for c in ch]).mean()))
    return out


CALIB = os.environ.get('CALIB'); RECULS_CALIB = (5, 10, 20)
# Seuils d'alarme figés par calib.py sur les graines de conception 0 à 4 (calib/choix.json, 2026-12-12)
SEUILS = {'ctx': dict(recul=10, rapport=2.0, naissances=5, sommeils=None),
          'ctx-meca': dict(recul=5, rapport=2.0, naissances=5, sommeils=3)}
BOCPD_REGLAGE = dict(LAMBDA=100000, COURT=10, LONG=500)       # aucun réglage sous 2 fa/1e5 : le moins de fausses alarmes
SEUIL = SEUILS['ctx']; RECUL = SEUIL['recul']


def touche(sys_, lo, hi, region):
    """La boîte [lo, hi] rencontre-t-elle la région (cellule S1, ou 'D' / 'hors' pour S2) ?"""
    if sys_ == 'S2':
        return hi[:, 2] > 0.8 if region == 'D' else lo[:, 2] <= 0.8
    g = lo[:, 0] < 0.5; dr = hi[:, 0] >= 0.5
    return {0: g & (lo[:, 3] < 0.5), 1: g & (hi[:, 3] >= 0.5), 2: dr & (lo[:, 4] + lo[:, 5] < 1.0),
            3: dr & (hi[:, 4] + hi[:, 5] >= 1.0)}[region]


def signal_regions(sys_, o, precedent, hist, recul=None):
    """Signal de changement par région, à partir de l'organisation seule : pour les agents dont la boîte touche la
    région, rapport médian de leur erreur actuelle à leur erreur RECUL instantanés plus tôt (« je me trompe plus
    qu'avant »), et nombre de naissances dans la région depuis l'instantané précédent (incompétence)."""
    regions = ('D', 'hors') if sys_ == 'S2' else (0, 1, 2, 3)
    recul = recul or RECUL
    ref = hist[-recul] if len(hist) >= recul else None; out = {}
    anciens = set(int(i) for i in precedent['id']) if precedent is not None else set()
    for g in regions:
        m = touche(sys_, o['lo'], o['hi'], g); ids = o['id'][m]; err = o['err'][m]
        rap = [e / max(ref[int(i)], 1e-12) for i, e in zip(ids, err) if ref is not None and int(i) in ref]
        nes = sum(1 for i in ids if int(i) not in anciens) if precedent is not None else 0
        dz = 0                                      # variante ctx-meca : agents endormis depuis l'instantané précédent
        if 'dormancies' in o and precedent is not None:
            av = {int(i): int(d) for i, d in zip(precedent['id'], precedent['dormancies'])}
            dz = sum(int(d) - av.get(int(i), 0) for i, d in zip(ids, o['dormancies'][m]))
        out[str(g)] = dict(rapport=float(np.median(rap)) if rap else 1.0, naissances=int(nes), sommeils=int(dz))
    return out


def alarme(s, q=SEUIL):
    return (s['rapport'] > q['rapport'] or s['naissances'] >= q['naissances']
            or (q['sommeils'] is not None and s.get('sommeils', 0) >= q['sommeils']))


def detection(sys_, v, serie, alarmes, T, q=SEUIL):
    """O3. Agents : alarme par région (voir signal_regions et alarme). BOCPD : ses alarmes (globales, non localisées).
    Délai = première alarme dans une région touchée, au plus 20 000 pas après le changement ; fausse alarme = front
    montant d'alarme hors de ces fenêtres."""
    ch = [c for c in v['changements'] if c < T]; fenetre = 20000
    out = {}
    if serie:
        delais, fausses, tstable = [], 0, 0
        for i, c in enumerate(ch):
            regs = [str(r) for r in regions_touchees(sys_, v, i)]
            d = next((t - c for t, s in serie if c < t <= c + fenetre and any(alarme(s[r], q) for r in regs if r in s)), None)
            delais.append(d)
        haut = {}
        for t, s in serie:
            stable = all(not (c <= t <= c + fenetre) for c in ch)
            for r, val in s.items():
                a = alarme(val, q)
                if stable and a and not haut.get(r, False):
                    fausses += 1
                haut[r] = a
            tstable += SNAP if stable else 0
        out['agents'] = dict(delais=delais, detectes=float(np.mean([d is not None for d in delais])) if delais else None,
                             delai_median=float(np.median([d for d in delais if d is not None])) if any(d is not None for d in delais) else None,
                             fausses_alarmes_par_1e5=1e5 * fausses / max(tstable, 1), localise=True)
    if alarmes is not None and (alarmes or not serie):
        delais = [next((a - c for a in alarmes if c < a <= c + fenetre), None) for c in ch]
        hors = [a for a in alarmes if all(not (c <= a <= c + fenetre) for c in ch)]
        tstable = T - sum(min(fenetre, T - c) for c in ch)
        out['bocpd'] = dict(delais=delais, detectes=float(np.mean([d is not None for d in delais])) if delais else None,
                            delai_median=float(np.median([d for d in delais if d is not None])) if any(d is not None for d in delais) else None,
                            fausses_alarmes_par_1e5=1e5 * len(hors) / max(tstable, 1), localise=False)
    return out


def mesure_retours(retours, debuts, idmax, P, y, prem):
    """O4 : sur les FEN_RETOUR premiers pas d'un retour, part des prédictions (hors repli) faites par des zones nées
    avant le retour (id <= plus grand id existant au début du retour ; les ids sont des numéros de naissance), et
    erreur rapportée à celle des FEN_RETOUR premiers pas du premier passage de la même phase."""
    if not debuts:
        return None
    e2 = (P - y) ** 2; out = []
    for r, p in sorted(debuts.items()):
        L = [w for (rr, i, w) in retours if rr == r and w > 0]
        part = (sum(1 for w in L if w <= idmax[r]) / len(L)) if (L and r in idmax) else None
        a0 = prem[p]
        out.append(dict(debut=r, phase=p, part_anciens=part,
                        rapport_erreur=float(np.sqrt(e2[r:r + FEN_RETOUR].mean() / max(e2[a0:a0 + FEN_RETOUR].mean(), 1e-12)))))
    return out


def activite(sys_, ev, T):
    """O5 : activité de l'organisation (naissances, morts, rétractations, extensions) par 1e4 pas, par période et
    par région (S2 : 'D' qui dérive, 'hors' stable)."""
    if sys_ != 'S2':
        return None
    periodes = dict(stable=(0, T // 4), lente=(T // 4, T // 2), apres_lente=(T // 2, 3 * T // 4), saut=(3 * T // 4, T))
    out = {}
    for nom, (a, b) in periodes.items():
        E = [e for e in ev if a < e['t'] <= b]; dur = max(b - a, 1) / 1e4
        for reg in ('D', 'hors'):
            out[f'{nom}_{reg}'] = {k: sum(e.get(k + '_par_region', {}).get(reg, 0) for e in E) / dur
                                   for k in ('naissances', 'morts', 'retractions', 'extensions')}
    return out


def fond_de(Xr):
    """Données de fond des explications post hoc : 20 centres k-means des 2 000 derniers exemples (SHAP), et ces
    exemples eux-mêmes pour LIME (qui en tire ses statistiques)."""
    from sklearn.cluster import KMeans
    return KMeans(EX.FOND, n_init=3, random_state=0).fit(Xr).cluster_centers_


def sauver_carte(sys_, methode, graine, t, o, who, G, r):
    dos = os.path.join(ICI, 'cartes'); os.makedirs(dos, exist_ok=True)
    np.savez_compressed(os.path.join(dos, f'{sys_}-{methode}-{graine}-{t}.npz'), who=who, G=G, regime=r,
                        **{k: o[k] for k in ('id', 'lo', 'hi', 'ls', 'err', 'errsrc', 'useful')})


if __name__ == '__main__':
    sys_, methode, graine = sys.argv[1], sys.argv[2], int(sys.argv[3])
    def nombre(s):
        try:
            return int(s)
        except ValueError:
            try:
                return float(s)
            except ValueError:
                return s
    reg = {k: nombre(v) for k, v in (a.split('=') for a in sys.argv[4:])}
    T = reg.pop('T', None)
    out = passage(sys_, methode, graine, T, **reg)
    print(json.dumps(out, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o)))
