"""Le conducteur seul, sur des routes de réglage (graines 900000+), sans le système. usage : essai_conducteur.py VARIANTE N"""
import os, sys, json, functools, collections as co, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grand as G, conducteur as CO
W = G.W; C = G.C; C.charge_v5 = functools.lru_cache(C.charge_v5); nom, n = sys.argv[1], int(sys.argv[2]); a = int(sys.argv[3]) if len(sys.argv) > 3 else 900000
class Monde(G.Monde):
    def step(self, u, dc):
        r = super().step(u, dc)
        if self.man is None and self.etat[0] > 8 and abs(self.kappa()) < 1e-3: Y.append(self.y - self.k * W.LV)
        return r
class Cond(CO.Conducteur):
    def __init__(s, *a, **k): super().__init__(*a, **k); CS.append(s)
OPT = dict(sans=dict(REGARD=False), partout=dict(CONTEXTE=False), regard={}, bruit5=dict(BRUIT=.005), bruit6=dict(BRUIT=.006))
Y, CS, R, SD = [], [], [], []; W.Monde = Monde
old = W.Monde.sortie
def sortie(M):
    x = (round(M.t, 1), round(float(M.etat[0]), 1), round(float(M.y), 2), round(float(M.epsi), 2), round(float(M.kappa()), 3), round(M.mu(), 2), 'change' if M.man else '', 'ailleurs' if CS and M.t < CS[-1].fin_ailleurs else '')
    r = old(M)
    if r: X.append(x)
    return r
Monde.sortie = sortie; X = []
if nom != 'ancien':
    for k, v in OPT[nom].items(): setattr(Cond, k, v)
    W.Conducteur = Cond
for g in range(a, a + n):
    Y.clear(); R.append(G.joue(g, 'conducteur')); SD.append(np.std(Y) if len(Y) > 100 else np.nan)
km = sum(r['km'] for r in R); e = co.Counter((x['n'] + ' ' + x['quoi']) for r in R for x in r['ev']); T = sum(r['duree'] for r in R)
print('contacts et dangers', [(g + a, x['quoi'], x['t'], x.get('avec'), x['v'], x.get('va')) for g, r in enumerate(R) for x in r['ev'] if 'contact' in x['quoi']])
print(f"{nom:8s} {n} routes {km:.0f} km | écart-type latéral (ligne droite, médiane) {np.nanmedian(SD):.2f} m | par 100 km :", {k: round(float(v / km * 100), 1) for k, v in sorted(e.items())}, '| regards ailleurs',
      f"{100 * sum(t for c in CS for _, t in c.regards) / T:.0f} % du temps" if CS else '', flush=True)
for x in X[:30]: print('   sortie t,v,y,cap,courbure,adhérence', x)
