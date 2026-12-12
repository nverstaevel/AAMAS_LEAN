"""Réglage sur les validations (découpes 0 à 4) : chaque méthode, chaque jeu, une grille ; le meilleur réglage → resultats/reglages.json.
Les agents « source noyau » reprennent l'échelle et le ridge du meilleur noyau du jeu. usage : ../series/venv/bin/python grille.py"""
import os, json, itertools, subprocess
from concurrent.futures import ThreadPoolExecutor
ICI = os.path.dirname(os.path.abspath(__file__)); JEUX = ['power-plant', 'kin8nm', 'concrete', 'energy', 'naval-propulsion-plant']
PY = os.path.join(ICI, '..', 'series', 'venv', 'bin', 'python')


def lance(jeu, m, reg):
    o = subprocess.run([PY, 'banc.py', 'reglage', jeu, m] + [f'{k}={v}' for k, v in reg.items()], cwd=ICI, capture_output=True, text=True)
    try: return jeu, m, reg, json.loads(o.stdout.strip().splitlines()[-1])['rmse']
    except Exception: print('échec', jeu, m, reg, o.stderr[-300:]); return jeu, m, reg, float('inf')


def grille(taches):
    with ThreadPoolExecutor(int(os.environ.get("TACHES", 6))) as ex: return list(ex.map(lambda a: lance(*a), taches))


AG = [dict(R=R, RIDGE=Rd, PASSES=p, VOIS=v) for R, Rd, p, v in itertools.product((0.25, 0.5, 1.0, 2.0), (1.0, 100.0), (1, 3), (0.25, 0.5))]
if __name__ == '__main__':
    best = {}; tout = []
    t1 = [(j, 'voisins', dict(k=k)) for j in JEUX for k in (1, 3, 5, 10, 20, 40)]
    t1 += [(j, 'noyau', dict(ech=e, ridge=r)) for j in JEUX for e in (0.5, 1.0, 2.0, 4.0, 8.0) for r in (1e-6, 1e-4, 1e-2)]
    t1 += [(j, 'lineaire', {}) for j in JEUX] + [(j, 'agents', dict(a, source='lineaire')) for j in JEUX for a in AG]
    for j, m, reg, r in grille(t1):
        tout.append((j, m, reg, r)); k = (j, m if m != 'agents' else 'agents-lineaire')
        if r < best.get(k, (None, float('inf')))[1]: best[k] = (reg, r)
    t2 = [(j, 'agents', dict(a, source='noyau', ech=best[(j, 'noyau')][0]['ech'], ridge_k=best[(j, 'noyau')][0]['ridge'])) for j in JEUX for a in AG]
    for j, m, reg, r in grille(t2):
        tout.append((j, m, reg, r)); k = (j, 'agents-noyau')
        if r < best.get(k, (None, float('inf')))[1]: best[k] = (reg, r)
    os.makedirs(os.path.join(ICI, 'resultats'), exist_ok=True)
    json.dump({f'{j}|{m}': dict(reglages=reg, rmse_validation=r) for (j, m), (reg, r) in best.items()},
              open(os.path.join(ICI, 'resultats', 'reglages.json'), 'w'), indent=1, ensure_ascii=False)
    json.dump(tout, open(os.path.join(ICI, 'resultats', 'grille.json'), 'w'), ensure_ascii=False)
    for (j, m), (reg, r) in sorted(best.items()): print(f'{j:24s} {m:16s} {r:.4f} {reg}')
