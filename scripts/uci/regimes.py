"""Suite 2 : des fonctions hétérogènes, où découper devrait payer (un seul noyau stationnaire n'a qu'une échelle).
  - les quatre fonctions de Donoho et Johnstone (1994), en 1 dimension : Blocks (paliers), Bumps (pics étroits), HeaviSine
    (sinus avec sauts), Doppler (fréquence qui croît vers 0) — classiques pour la régression à régularité variable ;
  - « régimes » en d dimensions (d = 4 et 8) : x₁ < 0, une fonction lisse et lente ; x₁ ≥ 0, une fonction rapide, plus un saut.
Données : n points tirés uniformément, bruit gaussien (rapport signal/bruit 7, comme Donoho–Johnstone) ; 5 tirages (graines).
Réglage sur une validation (graine 100+g, même loi), mesure sur un test sans bruit tiré à part (graine 200+g).
usage : ../series/venv/bin/python regimes.py reglage|mesure"""
import os, sys, json, itertools, numpy as np
from concurrent.futures import ProcessPoolExecutor
import banc as B
ICI = os.path.dirname(os.path.abspath(__file__))


def blocks(x):
    t = np.array([.1, .13, .15, .23, .25, .4, .44, .65, .76, .78, .81]); h = np.array([4, -5, 3, -4, 5, -4.2, 2.1, 4.3, -3.1, 2.1, -4.2])
    return (h * (1 + np.sign(x[:, None] - t)) / 2).sum(1)
def bumps(x):
    t = np.array([.1, .13, .15, .23, .25, .4, .44, .65, .76, .78, .81]); h = np.array([4, 5, 3, 4, 5, 4.2, 2.1, 4.3, 3.1, 5.1, 4.2])
    w = np.array([.005, .005, .006, .01, .01, .03, .01, .01, .005, .008, .005]); return (h * (1 + np.abs((x[:, None] - t) / w)) ** -4).sum(1)
def heavisine(x): return 4 * np.sin(4 * np.pi * x) - np.sign(x - .3) - np.sign(.72 - x)
def doppler(x): return np.sqrt(x * (1 - x)) * np.sin(2.1 * np.pi / (x + .05))
def regimes(X):
    lent = np.sin(X[:, 1:].sum(1)); rapide = np.sin(6 * X[:, 1:].sum(1)) * np.cos(4 * X[:, 0]) + 2
    return np.where(X[:, 0] < 0, lent, rapide)

CAS = {'blocks': (blocks, 1, 2048), 'bumps': (bumps, 1, 2048), 'heavisine': (heavisine, 1, 2048), 'doppler': (doppler, 1, 2048),
       'regimes-4d': (regimes, 4, 4000), 'regimes-8d': (regimes, 8, 8000)}


def tirage(cas, graine, bruit=True):
    f, d, n = CAS[cas]; r = np.random.default_rng(graine)
    X = r.uniform(0, 1, (n, 1)) if d == 1 else r.uniform(-1, 1, (n, d)); y = f(X[:, 0] if d == 1 else X)
    if bruit: y = y + r.normal(0, y.std() / 7, n)
    return X, y


def une(cas, methode, reg, g, mode):
    X, y = tirage(cas, g); Xe, ye = tirage(cas, (100 if mode == 'reglage' else 200) + g, bruit=(mode == 'reglage'))
    mx, sx, my, sy = X.mean(0), X.std(0), y.mean(), y.std()
    out = B.METHODES[methode]((X - mx) / sx, (y - my) / sy, (Xe - mx) / sx, **reg)
    P, det = out if isinstance(out, tuple) else (out, {})
    return float(np.sqrt(np.mean((P * sy + my - ye) ** 2)) / ye.std()), det     # RMSE rapportée à l'écart type de la cible


GRILLES = {'voisins': [dict(k=k) for k in (1, 2, 3, 5, 10, 30)],
           'noyau': [dict(ech=e, ridge=r) for e in (0.005, 0.01, 0.02, 0.05, 0.1, 0.3, 1.0, 3.0) for r in (1e-6, 1e-4, 1e-2)],
           'gp_locaux': [dict(nc=c, ech=e, sig2=s) for c in (4, 16, 64) for e in (0.01, 0.02, 0.05, 0.1, 0.3, 1.0) for s in (1e-3, 1e-2)],
           'agents_noyau': [dict(ECH=e, SIG2=s, R=r, TAU=t, MPTS=300, DETR=100) for e in (0.01, 0.03, 0.1, 0.3, 1.0) for s in (1e-3, 1e-2)
                            for r in (0.1, 0.5, 2.0) for t in (2.0, 5.0)]}


def tache(a): cas, m, reg, mode = a; v = [une(cas, m, reg, g, mode)[0] for g in range(5 if mode == 'mesure' else 2)]; return cas, m, reg, float(np.mean(v)), float(np.std(v) / np.sqrt(len(v)))


if __name__ == '__main__':
    mode = sys.argv[1]; f = os.path.join(ICI, 'resultats', 'regimes-reglages.json')
    if mode == 'reglage':
        T = [(c, m, r, 'reglage') for c in CAS for m, G in GRILLES.items() for r in G] + [(c, 'lineaire', {}, 'reglage') for c in CAS]
        best = {}
        with ProcessPoolExecutor(int(os.environ.get('TACHES', 6))) as ex:
            for c, m, r, v, _ in ex.map(tache, T):
                if v < best.get(f'{c}|{m}', {}).get('v', np.inf): best[f'{c}|{m}'] = dict(reglages=r, v=v)
        json.dump(best, open(f, 'w'), indent=1); [print(k, round(b['v'], 4), b['reglages']) for k, b in sorted(best.items())]
    else:
        best = json.load(open(f)); T = [(*k.split('|'), b['reglages'], 'mesure') for k, b in best.items()]; out = {}
        with ProcessPoolExecutor(int(os.environ.get('TACHES', 6))) as ex:
            for c, m, r, v, e in ex.map(tache, T): out[f'{c}|{m}'] = dict(rmse_relative=v, erreur_type=e, reglages=r)
        json.dump(out, open(os.path.join(ICI, 'resultats', 'regimes-mesure.json'), 'w'), indent=1); [print(k, round(b['rmse_relative'], 4)) for k, b in sorted(out.items())]
