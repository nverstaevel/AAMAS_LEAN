"""Clôture de la suite B. Réglage sur les validations (découpes 0 à 4 ; protéine n'a que 5 découpes) :
  - jeux neufs (boston, vin, yacht, protéine) : toutes les références et les agents linéaires, comme grille.py ;
  - agents à noyau (agents_noyau.py) sur les 9 jeux, échelle = celle du meilleur noyau du jeu.
Écrit resultats/reglages2.json (reglages.json reste tel qu'il a servi à la 1re mesure)."""
import os, json, itertools
import grille as G
NEUFS = ['bostonHousing', 'wine-quality-red', 'yacht', 'protein-tertiary-structure']; TOUS = G.JEUX + NEUFS
ICI = G.ICI
AN = [dict(SIG2=s, R=r, TAU=t, MPTS=m, DETR=100) for s, r, t, m in itertools.product((1e-3, 1e-2), (4.0, 8.0), (3.0, 5.0), (300, 500))]
AN_GROS = [dict(SIG2=s, R=8.0, TAU=5.0, MPTS=m, DETR=100) for s, m in itertools.product((1e-3, 1e-2), (300, 500))]
if __name__ == '__main__':
    best = {k: tuple(v.values()) for k, v in json.load(open(os.path.join(ICI, 'resultats', 'reglages.json'))).items()}
    best = {tuple(k.split('|')): (v['reglages'], v['rmse_validation']) for k, v in json.load(open(os.path.join(ICI, 'resultats', 'reglages.json'))).items()}
    t1 = [(j, 'voisins', dict(k=k)) for j in NEUFS for k in (1, 3, 5, 10, 20, 40)]
    t1 += [(j, 'noyau', dict(ech=e, ridge=r)) for j in NEUFS for e in (0.5, 1.0, 2.0, 4.0, 8.0) for r in (1e-6, 1e-4, 1e-2)]
    t1 += [(j, 'lineaire', {}) for j in NEUFS] + [(j, 'agents', dict(a, source='lineaire')) for j in NEUFS for a in G.AG]
    tout = []
    for j, m, reg, r in G.grille(t1):
        tout.append((j, m, reg, r)); k = (j, m if m != 'agents' else 'agents-lineaire')
        if r < best.get(k, (None, float('inf')))[1]: best[k] = (reg, r)
    t2 = [(j, 'agents_noyau', dict(a, ECH=best[(j, 'noyau')][0]['ech'])) for j in TOUS
          for a in (AN_GROS if j == 'protein-tertiary-structure' else AN)]
    for j, m, reg, r in G.grille(t2):
        tout.append((j, m, reg, r)); k = (j, 'agents_noyau')
        if r < best.get(k, (None, float('inf')))[1]: best[k] = (reg, r)
    json.dump({f'{j}|{m}': dict(reglages=reg, rmse_validation=r) for (j, m), (reg, r) in best.items()},
              open(os.path.join(ICI, 'resultats', 'reglages2.json'), 'w'), indent=1, ensure_ascii=False)
    json.dump(tout, open(os.path.join(ICI, 'resultats', 'grille2.json'), 'w'), ensure_ascii=False)
    for (j, m), (reg, r) in sorted(best.items()): print(f'{j:28s} {m:16s} {r:.4f} {reg}')
