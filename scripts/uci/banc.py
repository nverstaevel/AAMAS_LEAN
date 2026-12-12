"""Banc UCI (découpes de Hernández-Lobato et Adams, brut/<jeu>/) : les agents contexte comme approximateurs, face à des références.
Protocole : pour chaque découpe, normalisation par les statistiques d'apprentissage ; RMSE de test dans l'unité de la cible.
RÉGLAGE : sur les découpes 0 à 4, une validation = 20 % de l'apprentissage tiré au sort (graine 0) ; le test n'est pas lu.
MESURE : réglages figés, apprentissage complet, test des 20 découpes, une seule fois.
Méthodes : linéaire (ridge), k plus proches voisins, noyau gaussien (ridge à noyau, Nyström 2000 centres ≈ moyenne de GP
parcimonieux, échelle isotrope), agents contexte de scripts/sarcos/contexte.py (source linéaire ; ou source = le noyau, résidu).
usage : ../series/venv/bin/python banc.py reglage <jeu> <méthode> [k=v ...]   |   banc.py mesure <jeu> <méthode> [k=v ...]"""
import os, sys, json, time, numpy as np
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(ICI, '..', 'sarcos'))


def charge(jeu, i):
    b = os.path.join(ICI, 'brut', jeu); D = np.loadtxt(os.path.join(b, 'data.txt'))
    f = np.loadtxt(os.path.join(b, 'index_features.txt'), dtype=int); t = int(np.loadtxt(os.path.join(b, 'index_target.txt')))
    tr = np.loadtxt(os.path.join(b, f'index_train_{i}.txt'), dtype=int); te = np.loadtxt(os.path.join(b, f'index_test_{i}.txt'), dtype=int)
    return D[tr][:, f], D[tr, t], D[te][:, f], D[te, t]


def lineaire(Z, y, Ze, ridge=1e-3):
    A = np.c_[Z, np.ones(len(Z))]; return np.c_[Ze, np.ones(len(Ze))] @ np.linalg.solve(A.T @ A + ridge * np.eye(A.shape[1]), A.T @ y)


def voisins(Z, y, Ze, k=10):
    P = np.empty(len(Ze))
    for a in range(0, len(Ze), 512):
        D = ((Ze[a:a + 512, None] - Z[None]) ** 2).sum(-1); i = np.argpartition(D, min(k, len(Z) - 1), 1)[:, :k]; P[a:a + 512] = y[i].mean(1)
    return P


def noyau(Z, y, Ze, ech=2.0, ridge=1e-4, m=2000):
    C = Z[np.random.default_rng(0).choice(len(Z), min(m, len(Z)), replace=False)]
    k = lambda A, B: np.exp(-((A[:, None] - B[None]) ** 2).sum(-1) / (2 * ech ** 2)); Kc = k(Z, C); mu = y.mean()
    W = np.linalg.solve(Kc.T @ Kc + ridge * len(Z) * k(C, C) + 1e-8 * np.eye(len(C)), Kc.T @ (y - mu)); return k(Ze, C) @ W + mu


def agents(Z, y, Ze, source='lineaire', ech=2.0, ridge_k=1e-4, graine=0, version=1, **reg):
    import contexte as CX, collectif as C2
    for a, v in reg.items():
        if a in C2.Q: C2.Q[a] = type(C2.Q[a])(v)
        else: CX.P[a] = type(CX.P[a])(v)
    r = np.random.default_rng(graine); c = (C2.Collectif2 if int(version) == 2 else CX.Collectif)(Z.shape[1], 1, CX.P['CAP']); A = np.c_[Z, np.ones(len(Z))]; Ae = np.c_[Ze, np.ones(len(Ze))]
    Y = y[:, None]
    if source == 'noyau':                                             # résidu du noyau, prédit en validation croisée (5 plis)
        pl = r.permutation(len(Z)) % 5; S = np.zeros(len(Z))
        for f in range(5): S[pl == f] = noyau(Z[pl != f], y[pl != f], Z[pl == f], ech, ridge_k)
        Y = (y - S)[:, None]; base = noyau(Z, y, Ze, ech, ridge_k)
    else:                                                             # source linéaire : moindres carrés sur tout l'apprentissage
        for k in range(len(Z)): c.apprendre_source(A[k], Y[k])
        c.fige_source(); base = 0
    for p in range(CX.P['PASSES']):
        for k in r.permutation(len(Z)): c.apprendre(Z[k], A[k], Y[k])
    out = [c.predire(Ze[k], Ae[k]) for k in range(len(Ze))]
    return base + np.array([o[0][0] for o in out]), dict(agents=int(c.vivant.sum()), repli=float(np.mean([o[1] == 2 for o in out])))


def agents_noyau(Z, y, Ze, graine=0, **reg):
    import agents_noyau as AN
    return AN.apprendre_et_predire(Z, y, Ze, reg, graine)


def gp_locaux(Z, y, Ze, nc=30, ech=2.0, sig2=0.01, **_):
    """Témoin : découpage fixe (k-means en nc cellules) et un noyau (moyenne de GP) par cellule ; chaque point de test va à sa cellule."""
    from sklearn.cluster import KMeans
    km = KMeans(int(nc), n_init=3, random_state=0).fit(Z); la, le = km.labels_, km.predict(Ze); P = np.zeros(len(Ze))
    for c in range(int(nc)):
        m = la == c; X, t = Z[m], y[m]; mu = t.mean(); k = lambda A, B: np.exp(-((A[:, None] - B[None]) ** 2).sum(-1) / (2 * ech ** 2))
        al = np.linalg.solve(k(X, X) + sig2 * np.eye(len(X)), t - mu); q = le == c
        if q.any(): P[q] = k(Ze[q], X) @ al + mu
    return P


def noyau_ard(Z, y, Ze, ech=1.0, nsub=2000, m=2000, iters=200, graine=0):
    """Référence ajoutée après la campagne de sensibilité (2026-12-11) : GP global à une échelle PAR ENTRÉE (ARD).
    1. Hyperparamètres (échelles, variance du signal, bruit) par maximum de vraisemblance marginale d'un GP exact sur
       nsub points tirés de l'apprentissage (L-BFGS, départ : toutes les échelles à ech).
    2. Prédiction : Nyström à m centres, comme `noyau`, sur les entrées divisées par les échelles apprises, avec le
       rapport bruit/signal appris (même formule : ridge * n = bruit / signal).
    Le seul réglage sur validation est le point de départ ech (l'optimum de vraisemblance est local)."""
    from scipy.optimize import minimize
    rng = np.random.default_rng(graine); d = Z.shape[1]
    S = rng.choice(len(Z), min(nsub, len(Z)), replace=False); X, t = Z[S], y[S] - y.mean(); n = len(t)
    D = [(X[:, j, None] - X[None, :, j]) ** 2 for j in range(d)]

    def nll(p):
        ls, sf2, sn2 = np.exp(p[:d]), np.exp(p[d]), np.exp(p[d + 1]) + 1e-6
        Kf = sf2 * np.exp(-0.5 * sum(D[j] / ls[j] ** 2 for j in range(d))); K = Kf + sn2 * np.eye(n)
        L = np.linalg.cholesky(K); a = np.linalg.solve(L.T, np.linalg.solve(L, t)); Ki = np.linalg.solve(L.T, np.linalg.solve(L, np.eye(n)))
        W = np.outer(a, a) - Ki
        g = [-0.5 * np.sum(W * Kf * D[j]) / ls[j] ** 2 for j in range(d)] + [-0.5 * np.sum(W * Kf), -0.5 * np.trace(W) * (sn2 - 1e-6)]
        return 0.5 * t @ a + np.log(np.diag(L)).sum() + 0.5 * n * np.log(2 * np.pi), np.array(g)

    p0 = np.r_[np.full(d, np.log(ech)), np.log(t.var()), np.log(0.1 * t.var())]
    r = minimize(nll, p0, jac=True, method='L-BFGS-B', options=dict(maxiter=iters), bounds=[(-5, 6)] * d + [(-8, 4), (-12, 2)])
    ls, sf2, sn2 = np.exp(r.x[:d]), np.exp(r.x[d]), np.exp(r.x[d + 1]) + 1e-6
    P = noyau(Z / ls, y, Ze / ls, ech=1.0, ridge=sn2 / sf2 / len(Z), m=m)
    return P, dict(echelles=[round(float(v), 3) for v in ls], signal=round(float(sf2), 4), bruit=round(float(sn2), 5), iterations=int(r.nit))


METHODES = dict(lineaire=lineaire, voisins=voisins, noyau=noyau, noyau_ard=noyau_ard, agents=agents, agents_noyau=agents_noyau, gp_locaux=gp_locaux)


def une(jeu, i, methode, reg, validation):
    X, y, Xe, ye = charge(jeu, i)
    if validation:
        p = np.random.default_rng(0).permutation(len(X)); nv = len(X) // 5; X, y, Xe, ye = X[p[nv:]], y[p[nv:]], X[p[:nv]], y[p[:nv]]
    mx, sx, my, sy = X.mean(0), X.std(0), y.mean(), y.std(); sx[sx == 0] = 1
    out = METHODES[methode]((X - mx) / sx, (y - my) / sy, (Xe - mx) / sx, **reg)
    P, det = out if isinstance(out, tuple) else (out, {})
    return float(np.sqrt(np.mean((P * sy + my - ye) ** 2))), det


if __name__ == '__main__':
    mode, jeu, methode = sys.argv[1:4]
    def nombre(v):
        try: return float(v)
        except ValueError: return v
    reg = {k: nombre(v) for k, v in (a.split('=') for a in sys.argv[4:])}
    for k in ('k', 'm', 'PASSES', 'NMIN', 'CAP', 'graine', 'MPTS', 'nc', 'nsub', 'iters'):
        if k in reg: reg[k] = int(reg[k])
    t = time.time(); dec = range(5) if mode == 'reglage' else range(int(open(os.path.join(ICI, 'brut', jeu, 'n_splits.txt')).read()))
    R = [une(jeu, i, methode, reg, mode == 'reglage') for i in dec]; r = np.array([x[0] for x in R])
    out = dict(mode=mode, jeu=jeu, methode=methode, reglages=reg, rmse=float(r.mean()), erreur_type=float(r.std(ddof=1) / np.sqrt(len(r))),
               par_decoupe=[round(x, 5) for x in r], detail=[x[1] for x in R][:3], secondes=round(time.time() - t, 1))
    print(json.dumps(out, ensure_ascii=False))
    if mode == 'mesure':
        os.makedirs(os.path.join(ICI, 'resultats'), exist_ok=True)
        json.dump(out, open(os.path.join(ICI, 'resultats', f'{jeu}-{methode}{"-" + str(reg.get("source")) if "source" in reg else ""}.json'), 'w'), indent=1, ensure_ascii=False)
