"""Explicabilité intrinsèque contre post hoc (PROTOCOLE.md, section 5 bis).
X0 : organisation des agents (sensibilité 1/ℓ de l'agent qui répond) ; X1 : KernelSHAP et X2 : LIME sur le GP-fenêtre ;
X3 : KernelSHAP sur le modèle des agents (contrôle). Chaque explication rend une attribution par point et par entrée
(phi, NaN quand rien n'est dit, p. ex. la source répond), que l'on juge contre la vérité de la même façon pour toutes."""
import time, numpy as np
from sklearn.metrics import adjusted_rand_score, roc_auc_score, silhouette_score, homogeneity_score
from sklearn.cluster import KMeans

N_EXPL, NSAMPLES_SHAP, NSAMPLES_LIME, FOND = 200, 500, 1000, 20
ATTENTE = (2000, 10000)                 # cartes supplémentaires après chaque changement (pas)
PERIODE = 100_000                       # et une carte tous les PERIODE pas


def instants(T, changements):
    t = set(range(PERIODE, T + 1, PERIODE))
    for c in changements:
        t |= {c + a for a in ATTENTE if c + a <= T}
    return sorted(t)


def x0_agents(qui, snapshot):
    """X0 : pour chaque point, 1/ℓ de l'agent qui répond (normalisé à somme 1) ; NaN si la source répond."""
    L = {int(i): 1.0 / l for i, l in zip(snapshot['id'], snapshot['ls'])}
    phi = np.full((len(qui), snapshot['ls'].shape[1]), np.nan)
    for k, q in enumerate(qui):
        if int(q) in L:
            v = L[int(q)]; phi[k] = v / v.sum()
    return phi, dict(fidelite_ecart=0.0)


def kernel_shap(f, fond, Xe):
    import shap
    ex = shap.KernelExplainer(f, fond, silent=True) if 'silent' in shap.KernelExplainer.__init__.__code__.co_varnames else shap.KernelExplainer(f, fond)
    phi = np.asarray(ex.shap_values(Xe, nsamples=NSAMPLES_SHAP, silent=True))
    ecart = np.abs(phi.sum(1) + ex.expected_value - f(Xe))           # E2 : additivité (efficacité) de SHAP
    return phi, dict(fidelite_ecart=float(ecart.mean()))


def lime(f, fond, Xe, graine=0, repetitions=1):
    from lime.lime_tabular import LimeTabularExplainer
    d = Xe.shape[1]; phis, scores = [], []
    for rep in range(repetitions):
        ex = LimeTabularExplainer(fond, mode='regression', discretize_continuous=False, random_state=graine + rep)
        phi = np.zeros((len(Xe), d)); sc = []
        for k, x in enumerate(Xe):
            e = ex.explain_instance(x, f, num_features=d, num_samples=NSAMPLES_LIME)
            for j, w in e.as_map()[1]:
                phi[k, j] = w
            sc.append(e.score)
        phis.append(phi); scores.append(np.mean(sc))
    out = dict(fidelite_r2_local=float(np.mean(scores)))
    if repetitions > 1:                                                # E3 : instabilité d'un tirage à l'autre
        A = np.abs(np.array(phis)); A /= A.sum(-1, keepdims=True) + 1e-12
        out['instabilite_tirages'] = float(A.std(0).sum(-1).mean())
    return phis[0], out


def juger(phi, r, E, obl, F=None):
    """E1 et E3 pour une attribution phi (n, d) sur des points de régimes r ; E : entrées pertinentes par régime."""
    ok = np.isfinite(phi).all(1); A = np.abs(phi[ok]); A /= A.sum(1, keepdims=True) + 1e-12; rr = r[ok]; oo = obl[ok]
    out = dict(part_expliquee=float(ok.mean()))
    auc = {'alignes': [], 'obliques': []}
    for g in set(rr.tolist()):
        m = rr == g; vrai = np.array([j in E.get(g, set()) for j in range(A.shape[1])])
        if m.sum() >= 5 and 0 < vrai.sum() < len(vrai):
            auc['obliques' if oo[m].mean() > 0.5 else 'alignes'].append((roc_auc_score(vrai, A[m].mean(0)), m.sum()))
    for k, L in auc.items():
        if L:
            out[f'E1_auc_{k}'] = float(np.average([a for a, _ in L], weights=[w for _, w in L]))
    if F is not None:                  # vérité « complète » : entrées du régime ET entrées qui choisissent le régime
        L = []
        for g in set(rr.tolist()):
            m = rr == g; vrai = np.array([j in (E.get(g, set()) | F.get(g, set())) for j in range(A.shape[1])])
            if m.sum() >= 5 and 0 < vrai.sum() < len(vrai):
                L.append((roc_auc_score(vrai, A[m].mean(0)), m.sum()))
        if L:
            out['E1_auc_complet'] = float(np.average([a for a, _ in L], weights=[w for _, w in L]))
    if len(A) >= 30 and len(set(rr.tolist())) > 1:                     # E1 : régimes retrouvés en groupant les attributions
        best = (None, -2)
        for k in range(2, 11):
            lab = KMeans(k, n_init=5, random_state=0).fit_predict(A)
            if len(set(lab)) > 1:
                s = silhouette_score(A, lab)
                if s > best[1]:
                    best = (lab, s)
        if best[0] is not None:
            out['E1_ari_groupes'] = float(adjusted_rand_score(rr, best[0])); out['E1_k_choisi'] = int(len(set(best[0])))
    return out, A, rr


def stabilite_voisins(Xe, A, rr):
    if len(A) < 10:
        return None
    D = ((Xe[:, None] - Xe[None]) ** 2).sum(-1); np.fill_diagonal(D, np.inf)
    D[rr[:, None] != rr[None]] = np.inf
    j = D.argmin(1); m = np.isfinite(D[np.arange(len(A)), j])
    return float(np.abs(A[m] - A[j[m]]).sum(1).mean()) if m.any() else None


def carte_explications(t, methode, Xe, r, E, obl, f_modele=None, fond=None, qui=None, snapshot=None, graine=0, F=None):
    """Toutes les explications disponibles pour la méthode, à l'instant t. Rend {nom: mesures}."""
    out = {}
    taches = []
    if methode == 'ctx':
        taches = [('X0_agents', lambda: x0_agents(qui, snapshot)), ('X3_shap_agents', lambda: kernel_shap(f_modele, fond, Xe))]
    elif methode == 'gp-fenetre':
        taches = [('X1_shap_gp', lambda: kernel_shap(f_modele, fond, Xe)),
                  ('X2_lime_gp', lambda: lime(f_modele, fond, Xe, graine, repetitions=1))]
    for nom, faire in taches:
        t0 = time.time(); phi, fid = faire(); dt = time.time() - t0
        m, A, rr = juger(phi, r, E, obl, F)
        m.update(fid); m['E3_ecart_voisins'] = stabilite_voisins(Xe[np.isfinite(phi).all(1)], A, rr)
        m['E5_secondes'] = round(dt, 3); m['t'] = t
        m['attribution_moyenne_par_regime'] = {str(g): A[rr == g].mean(0).round(4).tolist() for g in set(rr.tolist())}
        out[nom] = m
    if methode == 'gp-fenetre':                       # E3 pour LIME : 5 tirages sur 50 points
        out['X2_lime_gp']['E3_instabilite_tirages'] = lime(f_modele, fond, Xe[:50], graine, repetitions=5)[1]['instabilite_tirages']
    return out


# ------------------------------------------------------------------ arbres de règles (X5) et concurrents T1 à T3
N_ARBRE, FEUILLES, TAILLES = 500, 8, (3, 4, 6, 8, 12, 16, 24)


def _r2_feuilles(feuilles_de, pertinence_de, r, E):
    """R2 : AUC des pertinences de chaque feuille contre les entrées du régime majoritaire, pondérée par la part."""
    L = []
    for q in np.unique(feuilles_de):
        m = feuilles_de == q; p = pertinence_de.get(int(q))
        if p is None or m.sum() < 5:
            continue
        g = np.bincount(r[m]).argmax(); vrai = np.array([j in E.get(g, set()) for j in range(len(p))])
        if 0 < vrai.sum() < len(vrai) and np.ptp(p) > 0:
            L.append((roc_auc_score(vrai, p), m.sum()))
    return float(np.average([a for a, _ in L], weights=[w for _, w in L])) if L else None


def arbres(t, Xr, yr, r, f, E, collective=None, f_modele=None, phi=None):
    """X5 (si collective) et T1, T2 (sur les données), ou T3 (si phi : SHAP du GP-fenêtre sur Xr). Rend {nom: mesures}."""
    from sklearn.tree import DecisionTreeRegressor, DecisionTreeClassifier
    from sklearn.linear_model import LinearRegression
    from sklearn.cluster import KMeans
    from scipy.stats import spearmanr
    from ctxlearn import inspect as ins
    out = {}

    def r1(fe):
        return dict(R1_ari=float(adjusted_rand_score(r, fe)), R1_homogeneite=float(homogeneity_score(r, fe)))
    if collective is not None:
        t0 = time.time(); rt = ins.distill_tree(collective, Xr, max_leaves=FEUILLES); dt = time.time() - t0
        fe = rt.leaf_of(Xr); m = r1(fe)
        m['R2_auc'] = _r2_feuilles(fe, {L['node']: L['relevance'] for L in rt.leaves}, r, E)
        pred = f_modele(Xr) if f_modele is not None else collective.predict(Xr, np.zeros(len(Xr)))[0]
        conf, errv, pur, maj = [], [], [], []
        for L in rt.leaves:
            q = fe == L['node']
            if q.sum() < 5:
                continue
            conf.append(L['confidence']); errv.append(float(np.sqrt(np.mean((pred[q] - f[q]) ** 2))))
            pur.append(L['purity']); maj.append(np.bincount(r[q]).max() / q.sum())
        est = [L['error'] for L in rt.leaves if (fe == L['node']).sum() >= 5]
        m['feuilles_R3'] = dict(confiance=conf, erreur_estimee=est, erreur_vraie=errv, purete=pur, part_majoritaire=maj)
        if len(conf) > 2:                    # par carte (bruité, 8 feuilles) ; la mesure R3 agrège toutes les feuilles
            m['R3_spearman_carte'] = float(spearmanr(1 - np.array(conf), errv).statistic)
            m['R3b_spearman_carte'] = float(spearmanr(est, errv).statistic)
        m.update(fidelite=rt.fidelity, secondes=round(dt, 3), regles=rt.text(), t=t)
        m['courbe_R1_ari'] = {L: float(adjusted_rand_score(r, ins.distill_tree(collective, Xr, max_leaves=L).leaf_of(Xr)))
                              for L in TAILLES}
        out['X5_arbre_regles'] = m
        # T1, T2 : sur les données (indépendants de la méthode ; calculés une fois, dans le passage ctx)
        t0 = time.time(); cart = DecisionTreeRegressor(max_leaf_nodes=FEUILLES, random_state=0).fit(Xr, yr); fe = cart.apply(Xr)
        out['T1_cart'] = dict(r1(fe), secondes=round(time.time() - t0, 3), t=t,
                              courbe_R1_ari={L: float(adjusted_rand_score(r, DecisionTreeRegressor(max_leaf_nodes=L, random_state=0)
                                                                          .fit(Xr, yr).apply(Xr))) for L in TAILLES})
        pert = {}
        for q in np.unique(fe):
            mm = fe == q
            if mm.sum() > Xr.shape[1] + 2:
                pert[int(q)] = np.abs(LinearRegression().fit(Xr[mm], yr[mm]).coef_) * Xr[mm].std(0)
        out['T2_arbre_modeles'] = dict(r1(fe), R2_auc=_r2_feuilles(fe, pert, r, E), secondes=round(time.time() - t0, 3), t=t)
    if phi is not None:
        t0 = time.time()
        Z = np.abs(phi) / np.maximum(np.abs(phi).sum(1, keepdims=True), 1e-12)
        lab = KMeans(FEUILLES, n_init=10, random_state=0).fit_predict(Z)
        tr = DecisionTreeClassifier(max_leaf_nodes=FEUILLES, random_state=0).fit(Xr, lab); fe = tr.apply(Xr)
        pert = {int(q): Z[fe == q].mean(0) for q in np.unique(fe)}
        out['T3_arbre_shap'] = dict(r1(fe), R2_auc=_r2_feuilles(fe, pert, r, E), secondes=round(time.time() - t0, 3), t=t)
    return out
