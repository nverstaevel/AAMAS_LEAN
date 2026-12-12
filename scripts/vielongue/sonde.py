"""Sonde de CONCEPTION (graines 0 à 4 seulement) pour les deux mécanismes ajoutés après lecture de l'organisation :
découpe sur frontière cachée (boundary_split) et mise en sommeil (dormancy). Rien ici n'est une mesure de test.

    python sonde.py <graine> <T> [k=v ...]   ->  une ligne JSON

Rapporte, en fin de flux et en moyenne sur les cartes après la moitié :
  O1 homogénéité et ARI (alignés, obliques), O2 AUC des pertinences, part de pertinence donnée aux entrées de
  frontière (« sélecteurs », plus bas = mieux), découpes sur frontière, sommeils, réveils, réveils dans les 5000 pas
  qui suivent un retour de phase, naissances après changement contre ailleurs, RMSE préquentielle."""
import sys, json, time
import numpy as np
import ctxlearn as cl
import systemes as SY
from banc import verite_grille, mesures_carte, frontieres

g = int(sys.argv[1]); T = int(sys.argv[2])
assert g < 10, 'graines de conception seulement'
reg = {}
for a in sys.argv[3:]:
    k, v = a.split('=')
    reg[k] = (v == 'True') if v in ('True', 'False') else (int(v) if v.isdigit() else float(v))
X, y, v = SY.s1(T, g)
d = X.shape[1]
src = cl.sources.RecursiveLinear(d, lam=0.999); S = np.empty(T)
poids = {}
for i in range(T):
    if i % 10000 == 0:
        poids[i] = src.w.copy()
    S[i] = src.predict_one(X[i]); src.learn_one(X[i], y[i])
p = cl.Params(**dict(dict(capacity=100, memory=200, radius=0.5, length_scale=0.3, noise=0.01, tau=3.0,
                          overflow='forget', n_min=10, destroy=100.0, zone_follows=False, adapt_every=50,
                          adapt_steps=5), **reg))
c = cl.Collective(d, p)
G = np.random.default_rng(1000 + g).uniform(0, 1, (4000, d))
t0 = time.time(); P = np.empty(T); cartes = []; prec = None; evts = []
for a in range(0, T, 2000):
    P[a:a + 2000] = c.learn(X[a:a + 2000], y[a:a + 2000], S[a:a + 2000])[0]
    o = c.snapshot(); b = a + 2000
    if prec is not None:
        nes = len(set(o['id'].tolist()) - set(prec['id'].tolist()))
        dz = wk = 0
        if 'dormancies' in o:                      # par agent : un agent remplacé ne fait pas baisser le compte
            av = {int(i): (int(dd), int(w)) for i, dd, w in zip(prec['id'], prec['dormancies'], prec['wakes'])}
            for i, dd, w in zip(o['id'], o['dormancies'], o['wakes']):
                a0 = av.get(int(i), (0, 0)); dz += int(dd) - a0[0]; wk += int(w) - a0[1]
        evts.append((b, nes, dz, wk))
    prec = o
    if b % 10000 == 0 and b >= T // 2:
        Sg = np.c_[G, np.ones(len(G))] @ poids[b - 10000]
        yh, st, who = c.predict(G, Sg)
        r, f, E, obl = verite_grille('S1', v, G, b - 1, T)
        pert = {int(i): 1.0 / l for i, l in zip(o['id'], o['ls'])}
        m = mesures_carte(who.astype(np.int64), yh, st, r, f, E, obl, pert)
        # part de pertinence sur les entrées de frontière, pondérée par les points auxquels l'agent répond
        Fr = frontieres('S1', set(r.tolist())); parts = []; poids_p = []
        for lab in set(who[who != 0].tolist()):
            mm = who == lab
            rr = np.bincount(r[mm]).argmax(); rel = pert[int(lab)] ** 2
            parts.append(rel[list(Fr[rr])].sum() / rel.sum()); poids_p.append(mm.sum())
        m['part_selecteurs'] = float(np.average(parts, weights=poids_p)) if parts else None
        cartes.append(m)
ch = v['changements']
apres = lambda b: any(0 < b - c0 <= 6000 for c0 in ch)
retours = [a for (ph, a) in v['phases'][1:] if ph == 'A']
out = dict(graine=g, T=T, reglages=reg, secondes=round(time.time() - t0, 1),
           rmse=float(np.sqrt(np.mean((P - y) ** 2))),
           rmse_seconde_moitie=float(np.sqrt(np.mean((P[T // 2:] - y[T // 2:]) ** 2))),
           decoupes_frontiere=int(o.get('boundary_splits', 0)), agents=int(len(o['id'])),
           dormants=int(o['dormant'].sum()) if 'dormant' in o else 0,
           sommeils=int(sum(e[2] for e in evts)), reveils=int(sum(e[3] for e in evts)),
           reveils_au_retour=int(sum(e[3] for e in evts if any(0 < e[0] - r0 <= 6000 for r0 in retours))),
           naissances_apres_changement=float(np.mean([e[1] for e in evts if apres(e[0])] or [0])),
           naissances_ailleurs=float(np.mean([e[1] for e in evts if not apres(e[0])] or [0])))
for k in cartes[0]:
    vals = [m[k] for m in cartes if m.get(k) is not None]
    if vals and isinstance(vals[0], float):
        out['moy_' + k] = float(np.mean(vals))
print(json.dumps(out))
