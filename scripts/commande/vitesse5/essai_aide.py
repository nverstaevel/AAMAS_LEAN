"""Une aide de l'accélérateur pourrait-elle rétablir la garantie du volant ? Essai à blanc : la conduite est inchangée ; à chaque
pas où le système conduit et où le volant n'est pas garanti, une copie du volant refait son plan avec une vitesse réduite (freinage
constant b, en m/s²), ou sans la bande de vitesse du plan lent. On note le statut, les jeux et la marge obtenus.
Les trajets des routes 4, 5000 et 5007 sont identiques à ceux sans essai ; celui de 5004 s'en écarte (d'abord de 0,001 m/s au pas 149), cause non établie.
usage : ROUTE=4 venv/bin/python vitesse5/essai_aide.py   -> donnees/essai-aide-<route>.json"""
import os, sys, json, copy, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import conseil as C
FREINS = (0.5, 1., 2., 3.); LOG = []; _appel = C.Volant.__call__; PREC = {}
def court(i): return dict(statut=i['statut'], jeux={k: round(float(x), 3) for k, x in i['jeux'].items()}, marge=i.get('marge'), Mey=round(float(np.max(i['Mey'])), 3) if len(i.get('Mey', [])) else None,
                          May=round(float(np.max(i['May'])), 3) if 'May' in i else None, kMey=int(np.argmax(i['Mey'])), ayn=round(float(np.max(np.abs(i['ay']))), 3) if 'ay' in i else None)
def appel(self, Vl, Sl, Mvl=None):
    U0 = self.U; r = _appel(self, Vl, Sl, Mvl); info = r[1]; M = self.M
    if info['statut'] != 'garanti':
        U1 = self.U; v0 = float(M.etat[0]); t = C.DTL * np.arange(1, C.TL + 1); essais = {}
        for b in FREINS:
            V = np.maximum(np.minimum(np.asarray(Vl), v0 - b * t), .5); S = M.s + np.cumsum((np.concatenate([[v0], V[:-1]]) + V) / 2 * C.DTL)
            self.U = U0; essais[f'frein {b}'] = court(_appel(self, V, S, Mvl)[1])
        self.U = U0; essais['sans bande'] = court(_appel(self, Vl, Sl, np.zeros(C.TL))[1])
        self.U = 0 * U0 + M.da; essais['autre départ'] = court(_appel(self, Vl, Sl, Mvl)[1])   # même plan lent, SQP repartie de l'angle des roues
        self.U = U1; LOG.append(dict(t=round(M.t, 3), v=v0, avant=PREC.get('i'), base=court(info), essais=essais, kappa=round(float(np.max(np.abs([M.kappa(s) for s in np.asarray(Sl)[:5]]))), 5), man=M.man is not None))
    PREC['i'] = court(info); return r
C.Volant.__call__ = appel
r = int(os.environ['ROUTE']); mod = C.charge_v5(0); C.cf_charge()
_, J = C.trajet(r, mod, 'partage', apprend=True, rng=np.random.default_rng(r)); print(C.resume(J), flush=True)
json.dump(dict(route=r, log=LOG, t=J['t'], qui=J['qui'], statut_v=J['statut_v'], v=J['v']), open(f'{C.DONNEES}/essai-aide-{r}.json', 'w'), default=float)
