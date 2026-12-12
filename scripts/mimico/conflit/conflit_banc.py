# Banc du conflit interne : plan au hasard, mondes synthétiques à 13 entrées. Usage : MONDE=... python conflit_banc.py GRAINE
import sys, os, json, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mondes as I, conflit as C
BUDGETS = (300, 500, 750, 1000, 1500)
if __name__ == '__main__':
    g = int(sys.argv[1]); r = np.random.default_rng(g); vrai = I.verite() > 0.02
    Xt = np.random.default_rng(999).uniform(0, 1, (1500, 13)); ft = I.F_monde(Xt)
    X = r.uniform(0, 1, (max(BUDGETS), 13)); y = I.F_monde(X) + 0.1 * r.normal(size=len(X))
    c = C.Agents(13, I.params(noise=0.01, tau=1.5, capacity=int(os.environ.get('CAPACITE', 300)))); n = 0; t0 = time.time()
    for B in BUDGETS:
        c.learn(X[n:B], y[n:B], np.zeros(B - n)); n = B
        M, N = c.lecture(); iu = np.triu_indices(13, 1); top = np.argsort(-M[iu])[:4]
        p = c.predict(Xt, np.zeros(len(Xt)))[0]
        print(json.dumps(dict(n=B, agents=c.n_agents, cessions=len(c.journal), auc=round(I.auc(M, vrai), 2) if c.journal else None,
                              par_entree=N.astype(int).tolist(), tete=[(int(iu[0][t]), int(iu[1][t])) for t in top] if c.journal else [],
                              erreur=round(float(np.sqrt(np.mean((p - ft) ** 2))), 2), sec=round(time.time() - t0))), flush=True)
