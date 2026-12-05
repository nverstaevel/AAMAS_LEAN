# python3 apprend-criticite.py [graine] : apprend une criticité locale de foyer, et mesure son écart ε à la vraie perte.
# Données : ../donnees/criticite-<graine>.jsonl (collecte.js). Cartes 0-199 pour apprendre, 200-299 pour mesurer.
# Écrit ../resultats/criticite-apprise.txt et ../code/criticite.json (les poids, lus par classique.js, cf:'appris').
import json, sys, os, numpy as np
graine = sys.argv[1] if len(sys.argv) > 1 else '404'
ici = os.path.dirname(os.path.abspath(__file__))
L0 = open(os.path.join(ici, f'../donnees/criticite-{graine}.jsonl')).read().splitlines()
tete = json.loads(L0[0]); R = [json.loads(l) for l in L0[1:]]
X = np.array([r['x'] for r in R], float); Y = np.array([r['L'] for r in R]); SD = np.array([r['sd'] for r in R])
carte = np.array([r['c'] for r in R]); snap = np.array([r['c'] * 10000 + r['s'] for r in R]); vrai = np.array([r['vrai'] for r in R], float); LP = np.array([r['Lp'] for r in R])
app, mes = carte < 200, carte >= 200
traits = tete['traits']; E = traits.index('ecrite')

from apprentissage import iso, entree, Reseau, entraine

out = []
def dit(*a): s = ' '.join(str(x) for x in a); print(s); out.append(s)

def bilan(nom, l):  # l : la criticité, prédite pour tous les foyers ; calibrée de façon croissante sur l'apprentissage
    c = iso(l[app], Y[app]); e = np.abs(c(l[mes]) - Y[mes]); ym = Y[mes]
    # ordre au sein d'un même instant : paires de foyers vus au même moment, sur les cartes de mesure
    bons = []; dl = []
    idx = np.where(mes)[0]; grp = {}
    for i in idx: grp.setdefault(snap[i], []).append(i)
    for g in grp.values():
        for a in range(len(g)):
            for b in range(a + 1, len(g)):
                i, j = g[a], g[b]
                if Y[i] == Y[j]: continue
                dl.append(abs(Y[i] - Y[j])); bons.append(1. if (l[i] - l[j]) * (Y[i] - Y[j]) > 0 else .5 if l[i] == l[j] else 0.)
    bons, dl = np.array(bons), np.array(dl)
    q = np.quantile(e, [.5, .9, .95])
    tr = lambda lo, hi: (bons[(dl >= lo) & (dl < hi)].mean() if ((dl >= lo) & (dl < hi)).any() else float('nan'), int(((dl >= lo) & (dl < hi)).sum()))
    r = 1 - np.mean((c(l[mes]) - ym) ** 2) / np.var(ym)
    dit(f'{nom:<42} écart médian {q[0]:5.2f}  90 % {q[1]:5.2f}  95 % {q[2]:5.2f}  R² {r:5.2f}  paires bien rangées {bons.mean()*100:5.1f} %'
        + '  (écart de perte <2 : {:.0f} %, 2-5 : {:.0f} %, 5-10 : {:.0f} %, ≥10 : {:.0f} %)'.format(*[100 * tr(a, b)[0] for a, b in [(0, 2), (2, 5), (5, 10), (10, 1e9)]]))
    return dict(q50=q[0], q90=q[1], q95=q[2], R2=r, paires=bons.mean(), npaires=len(bons))

dit(f'Criticité apprise des foyers de BRASIER, graine {graine} : {len(R)} foyers, {app.sum()} pour apprendre (cartes 0-199), {mes.sum()} pour mesurer (cartes 200-299).')
dit(f'Vraie perte d’un foyer laissé à lui-même : moyenne {Y.mean():.2f} points, médiane {np.median(Y):.2f}, 90 % {np.quantile(Y,.9):.2f} ; fausses alertes (aucun vrai feu) {np.mean(vrai==0)*100:.1f} %.')
dit(f'Bruit de la cible (écart type de la moyenne de {tete["S"]} futurs) : médiane {np.median(SD/np.sqrt(tete["S"])):.2f} point.')
dit('Écarts |criticité calibrée - vraie perte| sur les cartes de mesure, en points de score ; paires = foyers vus au même instant.')
res = {}
res['ecrite'] = bilan('écrite à la main (Σ exp(-d/3))', X[:, E])
res['cases'] = bilan('nombre de cases du foyer', X[:, 0])
Z = entree(X); mu, sg = Z[app].mean(0), Z[app].std(0) + 1e-9; Zn = (Z - mu) / sg; yl = np.log1p(Y)
# linéaire (crête) sur log1p(traits)
A = np.c_[Zn[app], np.ones(app.sum())]; w = np.linalg.solve(A.T @ A + 1. * np.eye(A.shape[1]), A.T @ yl[app]); lin = np.c_[Zn, np.ones(len(Y))] @ w
res['lineaire'] = bilan('apprise, linéaire', lin)
va = app & (carte >= 160); ap = app & (carte < 160)
net = entraine(Zn[ap], yl[ap], Zn[va], yl[va]); nn = net.f(Zn)[0]
res['reseau'] = bilan('apprise, petit réseau (2 × 32)', nn)
res['simulee'] = bilan('simulée depuis la perception (16 futurs)', LP)
# ce que coûte la perception : le même réseau, à qui l'on donne aussi le nombre de vraies cases en feu (caché aux agents)
Zo = np.c_[Zn, (np.log1p(vrai) - np.log1p(vrai[app]).mean()) / np.log1p(vrai[app]).std()]
neto = entraine(Zo[ap], yl[ap], Zo[va], yl[va]); res['omniscient'] = bilan('réseau qui voit aussi les vraies cases (triche)', neto.f(Zo)[0])
# l'unité commune : la criticité apprise est une perte, en points ; on garde la sortie brute expm1(réseau) pour jouer
json.dump({'traits': traits, 'mu': mu.tolist(), 'sg': sg.tolist(), 'W1': net.W1.tolist(), 'b1': net.b1.tolist(), 'W2': net.W2.tolist(), 'b2': net.b2.tolist(), 'W3': net.W3.tolist(), 'b3': float(net.b3)},
          open(os.path.join(ici, 'criticite.json'), 'w'))
open(os.path.join(ici, '../resultats/criticite-apprise.txt'), 'w').write('\n'.join(out) + '\n')
json.dump(res, open(os.path.join(ici, '../resultats/criticite-apprise.json'), 'w'), indent=1)
