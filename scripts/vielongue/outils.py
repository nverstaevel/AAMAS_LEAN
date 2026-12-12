"""Essai des outils de lecture de l'organisation (ctxlearn.inspect) sur S1, graine de CONCEPTION (0 par défaut).
Rien ici n'est une mesure : on regarde si les outils montrent ce que la vérité contient.

    python outils.py [graine] [T]   ->  figures/outils-S1-g<graine>-*.png et le livret de règles sur la sortie."""
import sys, os, json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import ctxlearn as cl
from ctxlearn import inspect as ins
import systemes as SY

g = int(sys.argv[1]) if len(sys.argv) > 1 else 0
T = int(sys.argv[2]) if len(sys.argv) > 2 else 300000
assert g < 10, 'graines de conception seulement'
PAS = 2000
os.makedirs('figures', exist_ok=True)
nom = f'figures/outils-S1-g{g}'

X, y, v = SY.s1(T, g)
d = X.shape[1]
src = cl.sources.RecursiveLinear(d, lam=0.999); S = np.empty(T)
for i in range(T):
    S[i] = src.predict_one(X[i]); src.learn_one(X[i], y[i])
p = cl.Params(capacity=100, memory=200, radius=0.5, length_scale=0.3, noise=0.01, tau=3.0, overflow='forget',
              n_min=10, destroy=100.0, zone_follows=False, adapt_every=50, adapt_steps=5)
c = cl.Collective(d, p); h = ins.History()
for a in range(0, T, PAS):
    c.learn(X[a:a + PAS], y[a:a + PAS], S[a:a + PAS]); h.record(c)
    if a % 50000 == 0:
        print('t', a, flush=True)

snap = c.snapshot(); phase = v['phase'][-1]
lab, prof = ins.families(snap)
C = 0.5 * (snap['lo'] + snap['hi'])
vrai = SY.s1_regime(C, phase)                                   # régime vrai au centre de chaque agent
u = snap['useful']
print('phase finale', phase, '| agents utiles', u.sum(), '| familles', len(prof))
for f in range(len(prof)):
    m = u & (lab == f)
    rr, nn = np.unique(vrai[m], return_counts=True)
    top = np.argsort(-prof[f])[:3]
    print(f'  famille {f}: {m.sum()} agents, entrées dominantes {top.tolist()}, régimes vrais au centre',
          dict(zip(rr.tolist(), nn.tolist())))
print('vérité : entrées par régime', SY.S1_PAIRES)
print('\nLIVRET (10 agents les plus actifs)')
print('\n'.join(ins.rulebook(snap, bounds=(np.zeros(d), np.ones(d))).splitlines()[:10]))

fam = {int(i): int(l) for i, l in zip(snap['id'], lab)}
evts = v['changements']
cell = lambda C: SY.s1_cellule(C)

# 1. atlas : cellules gauche (x0 < 0.5, coupe x3) et droite (x4 + x5 = 1)
fig, axs = plt.subplots(1, 3, figsize=(15, 5))
ins.plot_atlas(snap, (0, 3), 'family', families_=lab, ax=axs[0], bounds=(np.zeros(d), np.ones(d)))
axs[0].axvline(0.5, color='k', ls='--'); axs[0].plot([0, 0.5], [0.5, 0.5], 'k--')
axs[0].set_title('zones sur (x0, x3), couleur = famille\n(pointillés : frontières vraies)')
dr = dict(snap); m = snap['lo'][:, 0] >= 0.45
dr = {k: (vv[m] if isinstance(vv, np.ndarray) and len(vv) == len(m) else vv) for k, vv in snap.items()}
ins.plot_atlas(dr, (4, 5), 'family', families_=lab[m], ax=axs[1], bounds=(np.zeros(d), np.ones(d)))
axs[1].plot([0, 1], [1, 0], 'k--'); axs[1].set_title('agents de droite (x0 ≥ 0,45) sur (x4, x5)\nfrontière oblique x4 + x5 = 1')
ins.plot_sensitivities(snap, families_=lab, ax=axs[2]); axs[2].set_title('pertinence par agent, couleur = famille')
fig.tight_layout(); fig.savefig(nom + '-atlas.png', dpi=110); plt.close(fig)

# 2. frise : naissances et criticité par cellule vraie ; récurrence
fig, axs = plt.subplots(3, 1, figsize=(12, 10), sharex=True)
ins.plot_timeline(h, cell, 4, 'births', ax=axs[0], events=evts, region_names=['c0', 'c1', 'c2', 'c3'])
axs[0].set_title('naissances par cellule (B change c0 et c1, C change c2 et c3) — tirets : changements de phase')
ins.plot_timeline(h, cell, 4, 'criticality', ax=axs[1], events=evts, region_names=['c0', 'c1', 'c2', 'c3'])
axs[1].set_title('criticité médiane err/errsrc par cellule')
ins.plot_recurrence(h, ax=axs[2], events=evts, top=80)
axs[2].set_title('activité des 80 agents les plus actifs (par naissance) : un régime qui revient réveille ses agents')
fig.tight_layout(); fig.savefig(nom + '-frise.png', dpi=110); plt.close(fig)
for k in range(1, len(v['phases'])):
    print('phase', v['phases'][k])

# 3. fiches locales : un point par cellule, gradient exact contre le vrai gradient (différences finies sur f vraie)
fig, axs = plt.subplots(1, 4, figsize=(16, 3.6))
r = np.random.default_rng(1); pts = [np.r_[0.25, r.uniform(0, 1, 2), 0.25, r.uniform(0, 1, 2)],
                                     np.r_[0.25, r.uniform(0, 1, 2), 0.75, r.uniform(0, 1, 2)],
                                     np.r_[0.75, r.uniform(0, 1, 2), 0.5, 0.2, 0.2],
                                     np.r_[0.75, r.uniform(0, 1, 2), 0.5, 0.8, 0.8]]
for ax, x in zip(axs, pts):
    info = ins.card(c, x, bounds=(np.zeros(d), np.ones(d)))
    rg = SY.s1_regime(x[None], phase)[0]
    tg = np.array([(SY.s1_f((x + 1e-5 * e)[None], np.array([rg])) - SY.s1_f((x - 1e-5 * e)[None], np.array([rg])))[0] / 2e-5
                   for e in np.eye(d)])
    ins.plot_card(info, ax=ax, truth=tg)
    ax.set_title(f'régime vrai {rg}\n' + ax.get_title(), fontsize=8)
    print('\nFICHE régime', rg, '\n ', '\n  '.join(info['rules']))
fig.tight_layout(); fig.savefig(nom + '-fiches.png', dpi=110); plt.close(fig)

# 4. effets par morceaux de x2 (pertinente pour les régimes 0, 2, 4, 5, 7)
fig, ax = plt.subplots(figsize=(7, 4))
ins.plot_effects(c, 2, ax=ax, families_=lab); ax.set_title('effet de x2, agent par agent (couleur = famille)')
fig.tight_layout(); fig.savefig(nom + '-effets.png', dpi=110); plt.close(fig)
print('généalogie (découpes) :', len(ins.lineage(h)), 'parents')
