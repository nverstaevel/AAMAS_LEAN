# Conflit interne (conflit.py) sur MIMICo v1 : 650 configurations, cible logit de la part de coexistence.
# 5 ordres de présentation (graines 100 à 104). Exploratoire, données de conception.
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import donnees as D, mondes as I, conflit as C
N = D.NOMS; B = D.BORNES['v1']
Xb, X, reg, conf, S = D.charger('v1'); y = (reg == 2).astype(float)
k = np.bincount(conf, y)[conf]; m = np.bincount(conf)[conf]; z = np.log((k + .5) / (m - k + .5))
_, first = np.unique(conf, return_index=True); Xc, zc = X[first], z[first]
brut = lambda j, v: v * (B[N[j]][1] - B[N[j]][0]) + B[N[j]][0]
print(f'{len(zc)} configurations')
tot = np.zeros((13, 13)); cedees = np.zeros(13)
iu = np.triu_indices(13, 1)
for o in range(5):
    idx = np.random.default_rng(100 + o).permutation(len(zc))
    c = C.Agents(13, I.params(noise=0.1, tau=1.5, capacity=300)); c.learn(Xc[idx], zc[idx], np.zeros(len(idx)))
    M, Nn = c.lecture(); tot += M / max(M.max(), 1e-9); cedees += Nn > 0
    print(f'\nordre {o} : {c.n_agents} agents, {len(c.journal)} cessions')
    for e in c.journal:
        ba, bb = e['pentes']; dlt = np.abs(ba - bb) / max(e['sy'], 1e-9); top = np.argsort(-dlt)[:3]
        print(f'   cède le long de {N[e["j"]]} à {brut(e["j"], e["coupe"]):.1f} (sur {e["n"]} points, criticité {e["criticite"]:.2f}) ; '
              f'pentes qui changent le plus : ' + ', '.join(f'{N[q]} ({dlt[q]:.2f})' for q in top))
    s = M[iu]; t = np.argsort(-s)[:5]
    print('   paires en tête :', [(N[iu[0][q]], N[iu[1][q]], round(float(s[q]), 2)) for q in t if s[q] > 0])
s = tot[iu]; t = np.argsort(-s)[:8]
print('\nsur les 5 ordres (score normalisé cumulé) :', [(N[iu[0][q]], N[iu[1][q]], round(float(s[q]), 2)) for q in t if s[q] > 0])
print('entrées cédées (nombre d\'ordres) :', {N[j]: int(cedees[j]) for j in range(13) if cedees[j]})
