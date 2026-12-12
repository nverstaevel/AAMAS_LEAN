"""Vérifie les hypothèses de décroissance du module Lean sur les fonctions de l'essai 1D.

Pour L niveaux : rapport (erreur totale des 2^L descendants au niveau L) / (erreur de la
cellule). L = 1 est `DecroitSomme` ; L > 1 est `DecroitNiveaux`. On ignore les cellules
d'erreur < 1e-12 (bruit numérique) et on donne aussi la pire cellule parmi celles qu'on
découpe vraiment (erreur > ε / N pour la règle equi à ε = 1e-6)."""
import numpy as np

from essai1d import FONCTIONS, H, erreurs


def rapports(err, L):
    pire, toutes, ou = 0.0, [], None
    for d in range(H - L + 1):
        par = err[d]
        desc = err[d + L].reshape(len(par), 2 ** L).sum(axis=1)
        ok = par > 1e-12
        r = np.where(ok, desc / np.where(ok, par, 1), 0)
        i = int(np.argmax(r))
        if r[i] > pire:
            pire, ou = r[i], (d, i, par[i])
        toutes.append(r[ok])
    return pire, np.quantile(np.concatenate(toutes), .99), ou


for nom, f in FONCTIONS.items():
    err = erreurs(f)
    print(f"\n{nom}")
    for L in (1, 2, 3, 4):
        pire, q, (d, i, e) = rapports(err, L)
        print(f"  L={L}  pire {pire:.3f}  (niveau {d}, cellule {i}, erreur {e:.1e})"
              f"   99e centile {q:.3f}   (1/4)^L = {0.25 ** L:.3f}")


def borne_prouvee(err):
    """Plus petite borne de `equi_niveaux` : 2^(k L + 1), k minimal avec
    2 L r^k ≤ 1 - r, r le pire rapport sur L niveaux (Raffine vérifiée à part)."""
    meilleure = None
    for L in (1, 2, 3, 4):
        r = rapports(err, L)[0]
        if r >= 1:
            continue
        k = 0
        while 2 * L * r ** k > 1 - r:
            k += 1
        b = 2 ** (k * L + 1)
        if meilleure is None or b < meilleure[0]:
            meilleure = (b, L, k, r)
    return meilleure


print("\nBorne prouvée (equi_niveaux) et vérification de Raffine :")
for nom, f in FONCTIONS.items():
    err = erreurs(f)
    raff = max(((err[d + 1][0::2] + err[d + 1][1::2]) - err[d]).max() for d in range(H))
    b, L, k, r = borne_prouvee(err)
    print(f"  {nom:32s} ≤ {b:4d} × optimum  (L={L}, k={k}, r={r:.3f})"
          f"   Raffine : pire excès {raff:.1e}")
