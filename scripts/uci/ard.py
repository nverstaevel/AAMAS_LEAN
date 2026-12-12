"""Référence GP global ARD (banc.noyau_ard), ajoutée après la campagne de sensibilité (2026-12-11).
Réglage : point de départ ech des échelles sur les validations (découpes 0 à 4) -> resultats/reglages-ard.json.
Mesure : test de toutes les découpes, comme les autres méthodes. Le test des 9 jeux a déjà été lu pour d'autres
méthodes : pour CETTE méthode c'est une première mesure, mais le jugement d'ensemble reste une relecture déclarée.
usage : ../series/venv/bin/python ard.py"""
import os, json, subprocess
from concurrent.futures import ThreadPoolExecutor
import grille as G
ICI = G.ICI; PY = G.PY
JEUX = ['bostonHousing', 'concrete', 'energy', 'kin8nm', 'naval-propulsion-plant', 'power-plant', 'protein-tertiary-structure',
        'wine-quality-red', 'yacht']
if __name__ == '__main__':
    best = {}
    for j, m, reg, r in G.grille([(j, 'noyau_ard', dict(ech=e)) for j in JEUX for e in (0.5, 1.0, 2.0, 4.0)]):
        print('reglage', j, reg, round(r, 4), flush=True)
        if r < best.get(j, (None, float('inf')))[1]: best[j] = (reg, r)
    json.dump({f'{j}|noyau_ard': dict(reglages=reg, rmse_validation=r) for j, (reg, r) in best.items()},
              open(os.path.join(ICI, 'resultats', 'reglages-ard.json'), 'w'), indent=1)

    def mesure(j):
        reg = best[j][0]
        o = subprocess.run([PY, 'banc.py', 'mesure', j, 'noyau_ard'] + [f'{k}={v}' for k, v in reg.items()], cwd=ICI, capture_output=True, text=True)
        return j, (o.stdout.strip().splitlines() or [o.stderr[-300:]])[-1]
    with ThreadPoolExecutor(int(os.environ.get('TACHES', 3))) as ex:
        for j, s in ex.map(mesure, sorted(JEUX, key=lambda j: not j.startswith('protein'))): print('mesure', j, s[:300], flush=True)
