"""Essai 1D : le prix de la localité quand l'erreur totale doit rester sous ε.

Une fonction sur [0, 1] est approchée par une constante sur chaque cellule dyadique.
L'erreur d'une cellule est son écart quadratique (L2 au carré) ; le but est une erreur
totale ≤ ε avec le moins d'agents (de cellules) possible.

Règles comparées :
  opt     : la plus petite organisation, calculée exactement (programmation dynamique).
  glob    : coupe toujours la cellule la plus erronée de tout le système (marquage global).
  fixe    : règle du module Lean `Raffinement` au seuil ε : chaque agent se coupe si e > ε.
            Locale, mais l'erreur totale peut dépasser ε.
  densite : chaque agent se coupe si e > ε × longueur de sa cellule. Purement locale
            (l'agent connaît sa cellule) et garantit l'erreur totale ≤ ε.
  equi    : chaque agent se coupe si e > ε / N, où N est le nombre d'agents : un seul
            nombre partagé, qu'un consensus entre voisins sait calculer.

Sortie : pour chaque fonction et chaque ε, le nombre d'agents de chaque règle et le
rapport à l'optimum ; « prof » marque une règle arrêtée par la profondeur maximale.
"""
import heapq
import sys

import numpy as np

G = 22          # grille de 2^G points
H = 20          # profondeur maximale de découpe
KMAX = 1000     # nombre d agents maximal pour l optimum exact

FONCTIONS = {
    "lisse  sin(2πx)+x": lambda x: np.sin(2 * np.pi * x) + x,
    "pic    exp(-((x-0.3)/0.01)^2)": lambda x: np.exp(-((x - 0.3) / 0.01) ** 2),
    "racine sqrt(x)": lambda x: np.sqrt(x),
    "x^0.2": lambda x: x ** 0.2,
    "saut   [x>1/3]": lambda x: (x > 1 / 3).astype(float),
}


def erreurs(f):
    """err[d][i] : erreur de la cellule i au niveau d, d = 0..H."""
    n = 2 ** G
    x = (np.arange(n) + 0.5) / n
    y = f(x)
    s1 = np.concatenate([[0.0], np.cumsum(y)])
    s2 = np.concatenate([[0.0], np.cumsum(y * y)])
    err = []
    for d in range(H + 1):
        m = 2 ** (G - d)
        a = np.arange(2 ** d) * m
        b = a + m
        S1 = s1[b] - s1[a]
        S2 = s2[b] - s2[a]
        err.append(np.maximum(S2 - S1 * S1 / m, 0.0) / n)
    return err


def optimum(err):
    """F[k] : plus petite erreur totale avec k agents (k = 1..KMAX), à la racine."""
    inf = np.inf
    F = None
    for d in range(H, -1, -1):
        K = min(KMAX, 2 ** (H - d))
        cur = np.full((2 ** d, K + 1), inf)
        cur[:, 1] = err[d]
        if F is not None:
            L, R = F[0::2], F[1::2]
            KL = L.shape[1] - 1
            for k1 in range(1, KL + 1):
                k2max = min(KL, K - k1)
                if k2max < 1:
                    break
                cand = L[:, k1:k1 + 1] + R[:, 1:k2max + 1]
                np.minimum(cur[:, k1 + 1:k1 + k2max + 1], cand,
                           out=cur[:, k1 + 1:k1 + k2max + 1])
        F = cur
    return F[0]


def n_opt(F, eps):
    ok = np.nonzero(F <= eps)[0]
    return int(ok[0]) if len(ok) else None


def glob(err, eps):
    tas = [(-err[0][0], 0, 0)]
    total = err[0][0]
    n = 1
    bloque = 0.0
    while total > eps and tas:
        e, d, i = heapq.heappop(tas)
        e = -e
        if d == H:
            bloque += e
            continue
        total -= e
        n += 1
        for j in (2 * i, 2 * i + 1):
            total += err[d + 1][j]
            heapq.heappush(tas, (-err[d + 1][j], d + 1, j))
    return n, total, bool(bloque)


def local(err, critere):
    """Coupe tant qu'un agent le demande ; `critere(e, d, N)` dit s'il se coupe."""
    feuilles = [(0, 0)]
    prof = False
    while True:
        N = len(feuilles)
        nouv, coupe = [], False
        for d, i in feuilles:
            if critere(err[d][i], d, N):
                if d == H:
                    prof = True
                    nouv.append((d, i))
                else:
                    nouv += [(d + 1, 2 * i), (d + 1, 2 * i + 1)]
                    coupe = True
            else:
                nouv.append((d, i))
        feuilles = nouv
        if not coupe:
            break
    total = sum(err[d][i] for d, i in feuilles)
    return len(feuilles), total, prof


def main():
    epsilons = [1e-3, 1e-4, 1e-5, 1e-6, 1e-7]
    for nom, f in FONCTIONS.items():
        err = erreurs(f)
        F = optimum(err)
        print(f"\n## {nom}")
        print(f"{'ε':>7} | {'opt':>5} | {'glob':>12} | {'fixe (tot/ε)':>18} | "
              f"{'densite':>14} | {'equi':>12}")
        for eps in epsilons:
            no = n_opt(F, eps)
            if no is None:
                print(f"{eps:7.0e} | >{KMAX}")
                continue
            ng, tg, bg = glob(err, eps)
            nf, tf, _ = local(err, lambda e, d, N: e > eps)
            nd, td, bd = local(err, lambda e, d, N: e > eps * 2.0 ** -d)
            ne, te, be = local(err, lambda e, d, N: e > eps / N)

            def r(n, b):
                return f"{n:5d} ×{n / no:4.2f}" + (" prof" if b else "")
            print(f"{eps:7.0e} | {no:5d} | {r(ng, bg):>12} | "
                  f"{nf:5d} ×{nf / no:4.2f} {tf / eps:5.2f} | "
                  f"{r(nd, bd):>14} | {r(ne, be):>12}")
            assert tg <= eps or bg
            assert td <= eps * (1 + 1e-9) or bd
            assert te <= eps * (1 + 1e-9) or be
    sys.stdout.flush()


if __name__ == "__main__":
    main()
