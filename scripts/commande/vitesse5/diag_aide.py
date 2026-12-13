"""Pourquoi une aide entre les deux AMAS échoue-t-elle au test aideVerifiee ? Rejoue des trajets partagés (le contrôleur est
inchangé) sur des routes de réglage ou d'apprentissage, en notant pour chaque aide testée : qui conduisait, quelle action a
vraiment été faite (vitesse plafond, changement de voie annulé, rien), et les criticités avant et après.
usage : ROUTES=4,5000 venv/bin/python vitesse5/diag_aide.py    -> donnees/diag-aide-<route>.json"""
import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import conseil as C
ACTIONS = []
_vp = C.vitesse_plafond
def plafond(M, info_l):
    cap = _vp(M, info_l); V = np.asarray(info_l['V'])[:len(cap)]; f = np.isfinite(cap)
    ACTIONS.append((round(M.t, 3), 'plafond', bool(f.any()), float(np.max((V - cap)[f])) if f.any() else None))   # > 0 : il contraint le plan
    return cap
C.vitesse_plafond = plafond
def _set(self, x):
    self.__dict__['_interdit'] = x
    if x is not None: ACTIONS.append((round(x - 3., 3), 'annule', True, None))
C.Lent.interdit = property(lambda self: self.__dict__.get('_interdit'), _set)
for r in [int(x) for x in os.environ['ROUTES'].split(',')]:
    ACTIONS.clear(); mod = C.charge_v5(0); C.cf_charge()
    _, J = C.trajet(r, mod, 'partage', apprend=True, rng=np.random.default_rng(r)); print(C.resume(J), flush=True)
    json.dump(dict(route=r, aide_i=J.get('aide_i', []), verif=J['verif_aide'], reelle=J.get('aide_reelle'), crit=J['crit'], t=J['t'], v=J['v'], qui=J['qui'], statut=J['statut'], statut_v=J['statut_v'],
                   jeux_v=J['jeux_v'], lent=J['lent'], man=[m is not None for m in J['man']], imp=J.get('imp_sys', {}), viol=J['viol'], actions=ACTIONS), open(f'{C.DONNEES}/diag-aide{os.environ.get("ETIQUETTE", "")}-{r}.json', 'w'), default=float)
