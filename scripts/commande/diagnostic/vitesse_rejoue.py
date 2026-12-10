"""Rejoue un trajet de vitesse v5 déjà mesuré (mêmes agents de départ, même tirage), en gardant les statuts pas à pas.
Diagnostic seulement : on ne règle rien sur ces routes. usage, depuis scripts/commande :
R=53 K=base venv/bin/python diagnostic/vitesse_rejoue.py   (CONFORME=0.05 CONF0=... pour la variante conforme)"""
import os, sys, json, numpy as np, importlib.util
sys.argv = ['x']; sys.path.insert(0, 'vitesse5')
sp = importlib.util.spec_from_file_location('c5', 'vitesse5/conseil.py'); C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C)
r = int(os.environ['R']); k = os.environ['K']
mod = C.charge_v5(0); C.cf_charge()
_, J = C.trajet(r, mod, 'partage', apprend=True, rng=np.random.default_rng(r))
print(C.resume(J), flush=True)
keep = {x: J[x] for x in ('t', 's', 'v', 'qui', 'statut', 'statut_v', 'viol', 'lent', 'demandes', 'jeux_v') if x in J}
keep['imp_sys'] = {str(i): bool(b) for i, b in J.get('imp_sys', {}).items()}
json.dump(keep, open(f'donnees/diag-vitesse-{r}-{k}.json', 'w'))
