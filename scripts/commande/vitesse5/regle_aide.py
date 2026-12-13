"""Réglage de l'aide vérifiée (AIDE_V) sur les routes 4 et 5000–5007 : un trajet partagé par processus, avec ou sans l'option.
usage : AIDE_V=1 ROUTE=4 TIRAGE=0 venv/bin/python vitesse5/regle_aide.py   (TIRAGE : autre suite de hasards du conducteur)"""
import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import conseil as C
r, k = int(os.environ['ROUTE']), int(os.environ.get('TIRAGE', 0)); mod = C.charge_v5(0); C.cf_charge()
_, J = C.trajet(r, mod, 'partage', apprend=True, rng=np.random.default_rng(r if k == 0 else [r, k])); print(C.resume(J), flush=True)
json.dump(dict(route=r, tirage=k, aide=C.AIDE_V, chiffres=C.chiffres(J), aide_v=J.get('aide_v', []), verif=J['verif_aide'], reelle=J['aide_reelle'], **{x: J[x] for x in ('t', 'qui', 'statut', 'statut_v', 'v', 'ax')}),
          open(f"{C.DONNEES}/regle-aide-{'avec' if C.AIDE_V else 'sans'}-{r}-{k}{os.environ.get('ETIQUETTE','')}.json", 'w'), default=float)
