"""Les références, sur notre protocole (voir donnees.py).
usage : ../series/venv/bin/python references.py reglage|reserve
  - généralisation : apprendre sur les trajectoires d'apprentissage, prédire les trajectoires évaluées (jamais vues) ;
  - en ligne : le flux dans l'ordre, chaque point prédit avant d'être appris ; score à partir de la 2e trajectoire
    (la 1re sert d'amorce, et fixe la normalisation des entrées : rien du futur n'est utilisé).
Méthodes : linéaire (moindres carrés ; en ligne : moindres carrés récursifs, identiques), k plus proches voisins,
noyau gaussien parcimonieux (régression ridge à noyau, approximation de Nyström à M centres ≈ moyenne d'un GP parcimonieux ;
en ligne : réajusté à la fin de chaque trajectoire). Réglages (k, échelle, ridge) choisis sur la validation du réglage."""
import sys, json, time, numpy as np
from donnees import charge, lignes, nmse, REGLAGE_APP, REGLAGE_VAL, RESERVE, L, NT

K = 20; ECH = 8.0; RIDGE = 1e-6; M = 2000         # fixés par « reglage » (voir resultats/references-reglage.json)


def norm(Xa): mu, sd = Xa.mean(0), Xa.std(0) + 1e-12; return lambda Z: (Z - mu) / sd


def lineaire(Xa, Ya, Xe):
    A = np.c_[Xa, np.ones(len(Xa))]; W = np.linalg.solve(A.T @ A + 1e-6 * np.eye(A.shape[1]), A.T @ Ya)
    return np.c_[Xe, np.ones(len(Xe))] @ W


def voisins(Za, Ya, Ze, k=K):
    P = np.empty((len(Ze), Ya.shape[1]))
    for a in range(0, len(Ze), 256):
        D = ((Ze[a:a + 256, None, :] - Za[None]) ** 2).sum(-1); i = np.argpartition(D, min(k, len(Za) - 1), 1)[:, :k]
        P[a:a + 256] = Ya[i].mean(1)
    return P


def noyau(Za, Ya, Ze, ech=ECH, ridge=RIDGE, m=M, graine=0):
    r = np.random.default_rng(graine); C = Za[r.choice(len(Za), min(m, len(Za)), replace=False)]
    k = lambda A, B: np.exp(-((A[:, None, :] - B[None]) ** 2).sum(-1) / (2 * ech ** 2))
    Kac = np.vstack([k(Za[a:a + 4096], C) for a in range(0, len(Za), 4096)]); mu = Ya.mean(0)
    W = np.linalg.solve(Kac.T @ Kac + ridge * len(Za) * k(C, C) + 1e-8 * np.eye(len(C)), Kac.T @ (Ya - mu))
    return np.vstack([k(Ze[a:a + 4096], C) for a in range(0, len(Ze), 4096)]) @ W + mu


def generalisation(app, ev):
    X, Y = charge(); ia, ie = lignes(app), lignes(ev); f = norm(X[ia]); Za, Ze = f(X[ia]), f(X[ie]); r = {}
    for nom, fn in (('linéaire', lambda: lineaire(Za, Y[ia], Ze)), ('voisins', lambda: voisins(Za, Y[ia], Ze)),
                    ('noyau', lambda: noyau(Za, Y[ia], Ze))):
        t = time.time(); P = fn(); r[nom] = dict(zip(('nmse', 'mse'), nmse(P, Y[ie])), secondes=round(time.time() - t, 1))
    return r


def en_ligne(trajs):
    X, Y = charge(); i = lignes(trajs); X, Y = X[i], Y[i]; f = norm(X[:L]); Z = f(X); n = len(Z); r = {}
    # linéaire récursif : à chaque instant, les moindres carrés sur tout le passé (calculés par blocs, exacts)
    P = np.zeros_like(Y); A = np.c_[Z, np.ones(n)]; G = 1e-6 * np.eye(22); B = np.zeros((22, 7))
    for a in range(0, n):
        if a >= L: P[a] = A[a] @ np.linalg.solve(G, B)
        G += np.outer(A[a], A[a]); B += np.outer(A[a], Y[a])
    r['linéaire'] = nmse(P[L:], Y[L:])
    P = np.zeros_like(Y)                                              # voisins parmi tout le passé, point par point
    for a in range(L, n, 256):
        b = min(a + 256, n); D = ((Z[a:b, None, :] - Z[None, :b]) ** 2).sum(-1)
        D[np.arange(b - a)[:, None] <= np.arange(b)[None] - a] = np.inf   # seulement le passé strict
        i = np.argpartition(D, K, 1)[:, :K]; P[a:b] = Y[i].mean(1)
    r['voisins'] = nmse(P[L:], Y[L:])
    P = np.zeros_like(Y)                                              # noyau réajusté à la fin de chaque trajectoire
    for t in range(1, len(trajs)): P[t * L:(t + 1) * L] = noyau(Z[:t * L], Y[:t * L], Z[t * L:(t + 1) * L])
    r['noyau (réajusté par trajectoire)'] = nmse(P[L:], Y[L:])
    return {k: dict(zip(('nmse', 'mse'), v)) for k, v in r.items()}


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'grille':                                              # choix de k, de l'échelle et du ridge : réglage seulement
        X, Y = charge(); ia, ie = lignes(REGLAGE_APP), lignes(REGLAGE_VAL); f = norm(X[ia]); Za, Ze = f(X[ia]), f(X[ie])
        for k in (1, 3, 5, 10, 20): print('voisins k', k, round(nmse(voisins(Za, Y[ia], Ze, k), Y[ie])[0], 4))
        for e in (1., 2., 3., 5.):
            for rd in (1e-5, 1e-4, 1e-3, 1e-2): print('noyau échelle', e, 'ridge', rd, round(nmse(noyau(Za, Y[ia], Ze, e, rd, 1000), Y[ie])[0], 4))
        sys.exit()
    app, ev, flux = ((REGLAGE_APP, REGLAGE_VAL, range(0, 53)) if mode == 'reglage' else (range(0, 53), RESERVE, range(0, NT)))
    r = dict(generalisation=generalisation(app, ev), en_ligne=en_ligne(flux), reglages=dict(K=K, ECH=ECH, RIDGE=RIDGE, M=M))
    json.dump(r, open(f'resultats/references-{mode}.json', 'w'), indent=1, ensure_ascii=False); print(json.dumps(r, indent=1, ensure_ascii=False))
