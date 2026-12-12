"""Certificat a posteriori (AMAS/Certificat.lean) sur l'essai 1D.

Pour chaque fonction et chaque ε : l'organisation `equi` (se couper si N e > ε) est
construite, puis le système calcule lui-même, sur les cellules qu'il a évaluées, un minorant
certifié K de l'optimum (élagage optimal, erreur supposée nulle sous les feuilles explorées).
Le rapport certifié N / K majore le vrai rapport N / N*, qu'on connaît ici par l'optimum exact.

  +0 : explore exactement les cellules de `equi` ;
  +1, +2 : évalue aussi un ou deux niveaux sous ses feuilles (`opt_mono` : ne peut qu'aider).

On compare à la borne a priori de `equi_niveaux` (decroissance.log). Aucun réglage.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from essai1d import FONCTIONS, H, KMAX, erreurs, local, n_opt, optimum  # noqa: E402

A_PRIORI = {"lisse": "16", "pic": "8,6e9", "racine": "4", "x^0.2": "8", "saut": "16"}


def feuilles_equi(err, eps):
    feuilles = [(0, 0)]
    while True:
        N = len(feuilles)
        nouv, coupe = [], False
        for d, i in feuilles:
            if err[d][i] > eps / N and d < H:
                nouv += [(d + 1, 2 * i), (d + 1, 2 * i + 1)]
                coupe = True
            else:
                nouv.append((d, i))
        feuilles = nouv
        if not coupe:
            return feuilles


def minorant(err, feuilles, eps, extra, cap):
    """Plus petit k tel que l'erreur optimiste à au plus k agents passe sous ε."""
    fe = set()
    for d, i in feuilles:  # feuilles de l'arbre exploré : `extra` niveaux plus bas
        for j in range(2 ** extra):
            if d + extra <= H:
                fe.add((d + extra, i * 2 ** extra + j))
            else:
                fe.add((d, i))
    interne = set()
    for d, i in fe:
        while d > 0:
            d, i = d - 1, i // 2
            if (d, i) in interne:
                break
            interne.add((d, i))

    def G(d, i):
        """G[k] : plus petite erreur optimiste avec au plus k agents, k = 0..cap."""
        if (d, i) not in interne:
            g = np.zeros(min(cap, 2) + 1)
            g[0] = np.inf
            g[1] = err[d][i]
            return g
        L, R = G(d + 1, 2 * i), G(d + 1, 2 * i + 1)
        K = min(cap, len(L) - 1 + len(R) - 1)
        g = np.full(K + 1, np.inf)
        g[1] = err[d][i]
        for k1 in range(1, len(L)):
            k2 = min(len(R) - 1, K - k1)
            if k2 < 1:
                break
            np.minimum(g[k1 + 1:k1 + k2 + 1], L[k1] + R[1:k2 + 1], out=g[k1 + 1:k1 + k2 + 1])
        return np.minimum.accumulate(g)

    sys.setrecursionlimit(10000)
    g = G(0, 0)
    ok = np.nonzero(g <= eps)[0]
    return int(ok[0]) if len(ok) else None


def main():
    epsilons = [1e-3, 1e-4, 1e-5, 1e-6, 1e-7]
    for nom, f in FONCTIONS.items():
        err = erreurs(f)
        F = optimum(err)
        cle = nom.split()[0]
        print(f"\n## {nom}   (borne a priori : {A_PRIORI[cle]} × optimum)")
        print(f"{'ε':>7} | {'N':>5} | {'N*':>5} | {'N/N*':>5} | "
              f"{'K+0':>5} {'N/K':>5} | {'K+1':>5} {'N/K':>5} | {'K+2':>5} {'N/K':>5}")
        for eps in epsilons:
            fe = feuilles_equi(err, eps)
            N = len(fe)
            no = n_opt(F, eps)
            ligne = f"{eps:7.0e} | {N:5d} | " + (f"{no:5d} | {N / no:5.2f} | " if no else f">{KMAX:4d} |   -   | ")
            for extra in (0, 1, 2):
                K = minorant(err, fe, eps, extra, N)
                if K is None:  # equi bloquée par la profondeur maximale : erreur > ε
                    ligne += f"{'-':>5} {'-':>5} | "
                    continue
                assert no is None or K <= no, (K, no)
                ligne += f"{K:5d} {N / K:5.2f} | "
            print(ligne.rstrip(" |"))


if __name__ == "__main__":
    main()
