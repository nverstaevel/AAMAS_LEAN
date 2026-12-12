"""Données proie-prédateur de MIMICo (dépôt ANR-MIMICO/MABS2026_Preys_Predators) : lecture, normalisation par les
bornes du plan, plis groupés par configuration, ordres de flux (PROTOCOLE.md, sections 2 à 4)."""
import os, numpy as np, pandas as pd

DEPOT = os.environ.get('MIMICO_PP', '/private/tmp/claude-502/s/739934136759/scratchpad/mimico/pp')
NOMS = ['PH', 'Gr', 'PR', 'PM', 'BF', 'BG', 'BR', 'BH', 'BV', 'FR', 'FG', 'FH', 'FV']
BORNES = {   # plans d'expériences de l'article (tableau 1 et plages resserrées de l'étape 2)
    'v1': dict(PH=(0, 100), Gr=(10, 100), PR=(5, 25), PM=(50, 250), BF=(2, 10), BG=(1, 20), BR=(8, 20), BH=(0, 100),
               BV=(0, 3), FR=(12, 30), FG=(10, 50), FH=(0, 100), FV=(0, 3)),
}
BORNES['v2'] = dict(BORNES['v1'], PH=(0, 30), BH=(0, 20), BG=(5, 20))


def charger(version):
    """Rend X brut (n, 13), X normalisé dans [0, 1], régime (0, 1, 2), identifiant de configuration, graine."""
    d = pd.read_csv(os.path.join(DEPOT, 'post_procs', f'final_aggregated_results_with_regime_{version}.csv'))
    d = d.rename(columns={'PT': 'PH'})
    Xb = d[NOMS].to_numpy(float)
    lo = np.array([BORNES[version][k][0] for k in NOMS], float); hi = np.array([BORNES[version][k][1] for k in NOMS], float)
    X = (Xb - lo) / (hi - lo)
    conf = d.groupby(NOMS, sort=False).ngroup().to_numpy()
    return Xb, X, d['regime'].to_numpy(int), conf, d['S'].to_numpy(int)


def plis(conf, regime, k=10, graine=0):
    """Pli de chaque simulation : configurations réparties en k plis, stratifiés par le régime majoritaire."""
    r = np.random.default_rng(graine); cs = np.unique(conf)
    maj = np.array([np.bincount(regime[conf == c], minlength=3).argmax() for c in cs])
    pli_conf = np.empty(len(cs), int)
    for g in range(3):
        idx = r.permutation(np.where(maj == g)[0])
        pli_conf[idx] = np.arange(len(idx)) % k
    return pli_conf[np.searchsorted(cs, conf)]


def ordre(n, graine):
    """Ordre de présentation du flux (les répliques d'une configuration sont dispersées)."""
    return np.random.default_rng(1000 + graine).permutation(n)


def source_logistique(X, y, lr=0.05, l2=1e-4):
    """Source en ligne pour ctxlearn : régression logistique par gradient stochastique, préquentielle
    (S[i] est prédit avant d'apprendre l'exemple i). Rend S et la fonction de prédiction finale."""
    w = np.zeros(X.shape[1] + 1); S = np.empty(len(y))
    for i in range(len(y)):
        a = np.r_[X[i], 1.0]; p = 1 / (1 + np.exp(-a @ w)); S[i] = p
        w += lr * ((y[i] - p) * a - l2 * w)
    return S, (lambda Z, w=w.copy(): 1 / (1 + np.exp(-(np.c_[Z, np.ones(len(Z))] @ w))))
