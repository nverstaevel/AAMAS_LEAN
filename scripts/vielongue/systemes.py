"""Systèmes simulés du banc « vie longue » (PROTOCOLE.md, section 2), avec leur vérité.
Chaque système rend (X, y, verite) ; verite contient, pour chaque pas : le régime actif, et de quoi recalculer le régime
de n'importe quel point à n'importe quel instant (pour les grilles d'évaluation), les entrées pertinentes de chaque
régime, et les instants de changement."""
import numpy as np

TAU2PI = 2 * np.pi

# ------------------------------------------------------------------ S1 : régimes qui reviennent ---------------
# 4 cellules d'espace. Frontières alignées : x0 = 0.5, x3 = 0.5 ; frontière oblique : x4 + x5 = 1 (pour x0 >= 0.5).
# Le mode caché suit A B A C A B A C ... ; en phase B les cellules 0 et 1 changent de fonction, en phase C les cellules
# 2 et 3. Régime = 2 * cellule + version (8 régimes), chacun dépend de 2 entrées (aucune n'est une entrée de frontière
# de sa cellule). Les cellules ont des niveaux différents : les frontières sont aussi des sauts.
S1_D = 6
S1_PAIRES = {0: (1, 2), 1: (4, 5), 2: (2, 5), 3: (1, 4), 4: (1, 2), 5: (2, 3), 6: (1, 3), 7: (2, 3)}
S1_OBLIQUE = {4, 5, 6, 7}         # régimes des cellules séparées par la frontière oblique
S1_NIVEAU = np.array([0.0, 1.0, -1.0, 0.5])


def s1_cellule(X):
    g = X[:, 0] < 0.5
    return np.where(g, np.where(X[:, 3] < 0.5, 0, 1), np.where(X[:, 4] + X[:, 5] < 1.0, 2, 3))


def s1_regime(X, phase):
    """Régime de chaque ligne de X quand le mode caché vaut phase ('A', 'B' ou 'C')."""
    c = s1_cellule(X); v = np.where(c < 2, phase == 'B', phase == 'C').astype(int)
    return 2 * c + v


def s1_f(X, r):
    x = X; out = np.empty(len(X))
    F = {0: lambda x: np.sin(TAU2PI * x[:, 1]) + 2 * (x[:, 2] - 0.5),
         1: lambda x: 1.5 * np.cos(TAU2PI * x[:, 4]) * x[:, 5],
         2: lambda x: 2 * x[:, 2] * x[:, 5] - 0.5,
         3: lambda x: 0.8 * np.sin(3 * np.pi * x[:, 1]) + x[:, 4],
         4: lambda x: 1.2 * np.sin(TAU2PI * (x[:, 1] + x[:, 2])),
         5: lambda x: 2 * (x[:, 2] - x[:, 3]),
         6: lambda x: 2 * np.exp(-8 * ((x[:, 1] - 0.5) ** 2 + (x[:, 3] - 0.5) ** 2)) - 1,
         7: lambda x: np.sin(TAU2PI * x[:, 2]) * np.cos(TAU2PI * x[:, 3])}
    for k in range(8):
        m = r == k
        if m.any():
            out[m] = F[k](x[m]) + S1_NIVEAU[k // 2]
    return out


def s1(T, graine, duree=(20000, 100000), bruit=0.1):
    rng = np.random.default_rng(graine)
    phases, debuts, t, motif = [], [], 0, 'ABAC'
    while t < T:
        phases.append(motif[len(phases) % 4]); debuts.append(t); t += int(rng.integers(duree[0], duree[1] + 1))
    phase = np.empty(T, dtype='<U1')
    for p, a, b in zip(phases, debuts, debuts[1:] + [T]):
        phase[a:b] = p
    X = rng.uniform(0, 1, (T, S1_D)); r = s1_regime_par_pas(X, phase); y = s1_f(X, r) + bruit * rng.normal(size=T)
    return X, y, dict(systeme='S1', phase=phase, regime=r, changements=debuts[1:], phases=list(zip(phases, debuts)),
                      pertinentes={k: set(v) for k, v in S1_PAIRES.items()}, obliques=S1_OBLIQUE,
                      regime_de=lambda Xq, t: s1_regime(Xq, phase[min(t, T - 1)]), bruit=bruit)


def s1_regime_par_pas(X, phase):
    r = np.empty(len(X), int)
    for p in 'ABC':
        m = phase == p
        r[m] = s1_regime(X[m], p)
    return r


# ------------------------------------------------------------------ S2 : dérive locale dans un monde stable ----
# 4 entrées ; f = sin(2π x0) + 2 (x1 - 0.5)^2 partout. Région D : x2 > 0.8 (20 % du volume). Dans D, de T/4 à T/2 une
# dérive lente ajoute a(t) * 1.5 cos(2π x3) (a : 0 → 1), puis à 3T/4 un saut brusque : f_D = 0.5 - 2 (x3 - 0.5).
S2_D = 4


def s2_f(X, t, T):
    base = np.sin(TAU2PI * X[:, 0]) + 2 * (X[:, 1] - 0.5) ** 2
    dans = X[:, 2] > 0.8; t = np.broadcast_to(t, len(X))
    a = np.clip((t - T / 4) / (T / 4), 0, 1)
    derive = base + a * 1.5 * np.cos(TAU2PI * X[:, 3])
    saut = 0.5 - 2 * (X[:, 3] - 0.5)
    return np.where(dans, np.where(t >= 3 * T / 4, saut, derive), base)


def s2(T, graine, bruit=0.1):
    rng = np.random.default_rng(graine); X = rng.uniform(0, 1, (T, S2_D)); t = np.arange(T)
    y = s2_f(X, t, T) + bruit * rng.normal(size=T)
    dans = X[:, 2] > 0.8
    return X, y, dict(systeme='S2', dans_region=dans, changements=[T // 4, 3 * T // 4], debut_lent=T // 4, fin_lent=T // 2,
                      saut=3 * T // 4, region=lambda Xq: Xq[:, 2] > 0.8, f=lambda Xq, t: s2_f(Xq, t, T),
                      pertinentes={'hors': {0, 1}, 'dans': {0, 1, 3}, 'saut': {3}}, bruit=bruit)


SYSTEMES = dict(S1=s1, S2=s2)
