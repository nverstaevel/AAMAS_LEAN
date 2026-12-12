# Mondes synthétiques à 13 entrées pour tester la lecture des interactions, et leur vérité (dérivées croisées).
#   clairseme : 4 régimes choisis par x0 et x1 (frontières droites) ; x9 à x12 ne servent à rien
#   oblique   : 4 régimes choisis par x0 + x1 < 1 et x1 > x2 ; x10 à x12 ne servent à rien
#   continu   : interactions continues x0·x1 et x2·x3, effets additifs de x4 et x5 ; x6 à x12 ne servent à rien
import os, numpy as np, ctxlearn as cl
MONDE = os.environ.get('MONDE', 'clairseme')


def params(**kw):
    """Paramètres des agents de référence utilisés dans tous les essais (modifiés par kw)."""
    p = dict(memory=200, radius=0.5, length_scale=0.3, noise=0.01, tau=3.0, zone_follows=False, adapt_every=20,
             boundary_split=0.05, capacity=100); p.update(kw); return cl.Params(**p)


def F_clairseme(X):
    """Monde localement clairsemé, 13 entrées : 4 régimes choisis par x0 et x1, chacun dépend de 1 ou 2 entrées ;
    x9 à x12 ne servent à rien."""
    r = (X[:, 0] < .5).astype(int) * 2 + (X[:, 1] < .5)
    return np.select([r == 0, r == 1, r == 2, r == 3],
                     [np.sin(6 * X[:, 2]) + X[:, 3], 2 * X[:, 4] * X[:, 5], np.cos(4 * X[:, 6]), X[:, 7] - X[:, 8] ** 2])


def F_oblique(X):
    """Comme le monde clairsemé, mais les régimes sont choisis par deux frontières obliques (x0 + x1 < 1, x1 > x2),
    qu'aucune coupe le long d'un axe n'épouse ; les régimes dépendent de x3 à x9 ; x10 à x12 ne servent à rien."""
    r = (X[:, 0] + X[:, 1] < 1).astype(int) * 2 + (X[:, 1] > X[:, 2])
    return np.select([r == 0, r == 1, r == 2, r == 3],
                     [np.sin(6 * X[:, 3]) + X[:, 4], 2 * X[:, 5] * X[:, 6], np.cos(4 * X[:, 7]), X[:, 8] - X[:, 9] ** 2])


def F_continu(X):
    """Pas de régimes : interactions continues x0·x1 et x2·x3 (cette dernière par une sinusoïde), effets additifs de
    x4 et x5 ; x6 à x12 ne servent à rien."""
    return 2 * X[:, 0] * X[:, 1] + np.sin(3 * X[:, 2]) * (2 * X[:, 3] - 1) + X[:, 4] + X[:, 5] ** 2


def F_monde(Z):
    return {'clairseme': F_clairseme, 'oblique': F_oblique, 'continu': F_continu}[MONDE](Z)


def verite(n=3000, h=0.03, graine=7):
    r = np.random.default_rng(graine); X = r.uniform(h, 1 - h, (n, 13)); T = np.zeros((13, 13))
    for i in range(13):
        for j in range(i + 1, 13):
            E = []
            for si in (1, -1):
                for sj in (1, -1):
                    Z = X.copy(); Z[:, i] += si * h; Z[:, j] += sj * h; E.append(si * sj * F_monde(Z))
            T[i, j] = T[j, i] = np.mean(np.abs(sum(E)) > 1e-6)     # part des points où la dérivée croisée est non nulle
    return T


def auc(score, vrai):
    iu = np.triu_indices(13, 1); s = score[iu]; v = vrai[iu]
    pos, neg = s[v], s[~v]
    return float(np.mean([(p > q) + 0.5 * (p == q) for p in pos for q in neg])) if len(pos) and len(neg) else None
