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


def agents(Z, y, Ze, source='lineaire', ech=2.0, ridge_k=1e-4, graine=0, **reg):
    import contexte as CX
    for a, v in reg.items(): CX.P[a] = type(CX.P[a])(v)
    r = np.random.default_rng(graine); c = CX.Collectif(Z.shape[1], 1, CX.P['CAP']); A = np.c_[Z, np.ones(len(Z))]; Ae = np.c_[Ze, np.ones(len(Ze))]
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


METHODES = dict(lineaire=lineaire, voisins=voisins, noyau=noyau, agents=agents)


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
    reg = {k: (float(v) if v.replace('.', '').replace('e-', '').isdigit() else v) for k, v in (a.split('=') for a in sys.argv[4:])}
    for k in ('k', 'm', 'PASSES', 'NMIN', 'CAP', 'graine'):
        if k in reg: reg[k] = int(reg[k])
    t = time.time(); dec = range(5) if mode == 'reglage' else range(20)
    R = [une(jeu, i, methode, reg, mode == 'reglage') for i in dec]; r = np.array([x[0] for x in R])
    out = dict(mode=mode, jeu=jeu, methode=methode, reglages=reg, rmse=float(r.mean()), erreur_type=float(r.std(ddof=1) / np.sqrt(len(r))),
               par_decoupe=[round(x, 5) for x in r], detail=[x[1] for x in R][:3], secondes=round(time.time() - t, 1))
    print(json.dumps(out, ensure_ascii=False))
    if mode == 'mesure':
        os.makedirs(os.path.join(ICI, 'resultats'), exist_ok=True)
        json.dump(out, open(os.path.join(ICI, 'resultats', f'{jeu}-{methode}{"-" + str(reg.get("source")) if "source" in reg else ""}.json'), 'w'), indent=1, ensure_ascii=False)
