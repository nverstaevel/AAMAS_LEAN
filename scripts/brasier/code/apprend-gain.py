# python3 apprend-gain.py [graine] : apprend la criticité « gain » d'une option de camion (ce que sa venue baisse la perte d'un foyer),
# et mesure son écart à la vraie, et la qualité des choix qu'elle fait. Cartes 0-199 pour apprendre, 200-299 pour mesurer.
# Données : ../donnees/gain-<graine>.jsonl (collecte.js … gain). Écrit ../resultats/gain-appris.txt et gain.json (lu par classique.js, gain:'gain.json').
import json, sys, os, numpy as np
from apprentissage import iso, entree, entraine, bilan_choix
graine = sys.argv[1] if len(sys.argv) > 1 else '404'
ici = os.path.dirname(os.path.abspath(__file__))
L0 = open(os.path.join(ici, f'../donnees/gain-{graine}.jsonl')).read().splitlines()
tete = json.loads(L0[0]); R = [json.loads(l) for l in L0[1:]]; T = tete['traits']
X = np.array([r['x'] for r in R], float); Y = np.array([r['G'] for r in R]); GP = np.array([r['Gp'] for r in R]); SD = np.array([r['sd'] for r in R])
carte = np.array([r['c'] for r in R]); grp = np.array([r['c'] * 100000 + r['s'] for r in R]); vrai = np.array([r['vrai'] for r in R], float)
app, mes = carte < 200, carte >= 200
out = []
def dit(*a): s = ' '.join(str(x) for x in a); print(s); out.append(s)
G = {}
for i in np.where(mes)[0]: G.setdefault(grp[i], []).append(i)
choix = [g for g in G.values() if len(g) > 1]
def bilan(nom, l, cal=True): return bilan_choix(nom, l, Y, app, mes, choix, dit, cal)
dit(f'Criticité « gain » des options de camion, graine {graine} : {len(R)} options (camion, foyer), {app.sum()} pour apprendre, {mes.sum()} pour mesurer ; {len(choix)} choix entre au moins deux foyers sur les cartes de mesure.')
dit(f'Vrai gain d’une venue : moyenne {Y.mean():.2f} point, médiane {np.median(Y):.2f}, 90 % {np.quantile(Y,.9):.2f}, négatif {np.mean(Y<0)*100:.0f} % ; bruit de la cible (écart type de la moyenne de {tete["S"]} futurs) : médiane {np.median(SD/np.sqrt(tete["S"])):.2f}.')
dit('Écarts |criticité calibrée - vrai gain| en points ; paires, meilleur choix et regret : entre les foyers d’un même camion au même instant.')
E = T.index('ecrite'); res = {}
res['ecrite'] = bilan('écrite (Σ exp(-d/3) / (1+n) / distance)', X[:, E] / (2 + X[:, T.index('autres')]) / (1 + X[:, T.index('dist')] / 20))
res['simule'] = bilan('gain simulé depuis la perception (8 futurs)', GP, cal=False)
Z = entree(X); mu, sg = Z[app].mean(0), Z[app].std(0) + 1e-9; Zn = (Z - mu) / sg; ym, ys = Y[app].mean(), Y[app].std(); yn = (Y - ym) / ys
va = app & (carte >= 160); ap = app & (carte < 160)
net = entraine(Zn[ap], yn[ap], Zn[va], yn[va]); gn = net.f(Zn)[0] * ys + ym
res['appris'] = bilan('gain appris, petit réseau (2 × 32)', gn, cal=False)
Zo = np.c_[Zn, (np.log1p(vrai) - np.log1p(vrai[app]).mean()) / np.log1p(vrai[app]).std()]
neto = entraine(Zo[ap], yn[ap], Zo[va], yn[va]); res['triche'] = bilan('réseau qui voit aussi les vraies cases (triche)', neto.f(Zo)[0] * ys + ym, cal=False)
json.dump({'traits': T, 'mu': mu.tolist(), 'sg': sg.tolist(), 'ym': float(ym), 'ys': float(ys), 'W1': net.W1.tolist(), 'b1': net.b1.tolist(), 'W2': net.W2.tolist(), 'b2': net.b2.tolist(), 'W3': net.W3.tolist(), 'b3': float(net.b3)},
          open(os.path.join(ici, 'gain.json'), 'w'))
open(os.path.join(ici, '../resultats/gain-appris.txt'), 'w').write('\n'.join(out) + '\n')
json.dump(res, open(os.path.join(ici, '../resultats/gain-appris.json'), 'w'), indent=1)
