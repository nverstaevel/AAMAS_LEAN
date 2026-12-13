"""Un trajet partagé dépend-il des trajets joués avant lui dans le même processus ? Joue les routes données, dans l'ordre, et imprime
l'empreinte de chacune (routes de réglage seulement). usage : venv/bin/python vitesse5/verifie_ordre.py 5002 5001"""
import os, sys, hashlib, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import conseil as C
for r in map(int, sys.argv[1:]):
    _, J = C.trajet(r, C.charge_v5(0), 'partage', apprend=True, rng=np.random.default_rng(r)); c = C.chiffres(J)
    h = hashlib.sha1(np.array([J[k] for k in ('s', 'v', 'y', 'u', 'dc')], float).tobytes()).hexdigest()[:12]
    print(f"après {sys.argv[1:sys.argv.index(str(r))]} route {r} : empreinte {h} | {c['duree']:.1f} s, {c['hors_surete']} pas hors sûreté ({c['hors_surete_systeme']}), {c['demandes']} demandes", flush=True)
