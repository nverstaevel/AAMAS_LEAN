"""Concurrents du banc « vie longue » (PROTOCOLE.md, section 5). Interface commune, pas à pas :
    predire(x) -> float ; apprendre(x, y)
et, pour ceux qui ont une organisation lisible :
    qui(Xq) -> étiquette de la « zone » qui répond en chaque point (0 = personne / repli)
    pertinence() -> {étiquette: vecteur de pertinence des entrées} (None si sans objet)
    zones() -> {étiquette: centre} (pour localiser naissances et morts, O5)
Budget commun : B points stockés au plus (fenêtre, mémoires locales)."""
import numpy as np
from scipy.optimize import minimize


# ------------------------------------------------------------------ GP sur fenêtre, ARD ------------------------
def ard_vraisemblance(X, t, ech0=0.5, iters=60):
    """Échelles par entrée, variance du signal et bruit par maximum de vraisemblance (GP exact sur X, t centrée)."""
    n, d = X.shape; D = [(X[:, j, None] - X[None, :, j]) ** 2 for j in range(d)]

    def nll(p):
        ls, sf2, sn2 = np.exp(p[:d]), np.exp(p[d]), np.exp(p[d + 1]) + 1e-6
        Kf = sf2 * np.exp(-0.5 * sum(D[j] / ls[j] ** 2 for j in range(d))); K = Kf + sn2 * np.eye(n)
        L = np.linalg.cholesky(K); a = np.linalg.solve(L.T, np.linalg.solve(L, t)); Ki = np.linalg.solve(L.T, np.linalg.solve(L, np.eye(n)))
        W = np.outer(a, a) - Ki
        g = [-0.5 * np.sum(W * Kf * D[j]) / ls[j] ** 2 for j in range(d)] + [-0.5 * np.sum(W * Kf), -0.5 * np.trace(W) * (sn2 - 1e-6)]
        return 0.5 * t @ a + np.log(np.diag(L)).sum(), np.array(g)
    p0 = np.r_[np.full(d, np.log(ech0)), np.log(t.var() + 1e-9), np.log(0.1 * t.var() + 1e-9)]
    r = minimize(nll, p0, jac=True, method='L-BFGS-B', options=dict(maxiter=iters), bounds=[(-5, 4)] * d + [(-8, 4), (-12, 2)])
    return np.exp(r.x[:d]), np.exp(r.x[d]), np.exp(r.x[d + 1]) + 1e-6


class GPFenetre:
    """GP global sur les W derniers exemples (W = B), réappris tous les PAS : hyperparamètres ARD par vraisemblance sur
    NSUB points de la fenêtre, puis Nyström à M centres. Boîte noire (pas d'organisation)."""
    lisible = False

    def __init__(self, d, W=20000, PAS=5000, M=500, NSUB=800, ech0=0.5, graine=0):
        self.d, self.W, self.PAS, self.M, self.NSUB, self.ech0 = d, int(W), int(PAS), int(M), int(NSUB), ech0
        self.X = np.zeros((self.W, d)); self.y = np.zeros(self.W); self.n = 0; self.t = 0; self.C = None
        self.rng = np.random.default_rng(graine); self.ls = np.full(d, ech0)

    def _k(self, A, B):
        return np.exp(-0.5 * (((A[:, None] - B[None]) / self.ls) ** 2).sum(-1))

    def predire_lot(self, Xq):
        if self.C is None:
            return np.full(len(Xq), self.y[:self.n].mean() if self.n else 0.0)
        return self._k(Xq, self.C) @ self.w + self.mu

    def predire(self, x):
        return float(self.predire_lot(x[None])[0])

    def apprendre(self, x, y):
        i = self.t % self.W; self.X[i] = x; self.y[i] = y; self.n = min(self.n + 1, self.W); self.t += 1
        if self.t % self.PAS == 0:
            Z, t = self.X[:self.n], self.y[:self.n]; self.mu = t.mean()
            s = self.rng.choice(self.n, min(self.NSUB, self.n), replace=False)
            self.ls, sf2, sn2 = ard_vraisemblance(Z[s], t[s] - self.mu, self.ech0)
            C = Z[self.rng.choice(self.n, min(self.M, self.n), replace=False)]; Kc = self._k(Z, C)
            self.w = np.linalg.solve(Kc.T @ Kc + (sn2 / sf2) * self._k(C, C) + 1e-8 * np.eye(len(C)), Kc.T @ (t - self.mu)); self.C = C


# ------------------------------------------------------------------ GP locaux en ligne (Nguyen-Tuong et al.) ---
class GPLocaux:
    """Local GP regression (Nguyen-Tuong, Seeger, Peters, 2009), version en ligne : un modèle local par centre ;
    un point va au modèle le plus proche (noyau) si son poids dépasse W_GEN, sinon crée un modèle (au plus K) ;
    chaque modèle garde ses MLOC derniers points (K * MLOC = B) ; prédiction : moyenne des NPRED modèles les plus
    proches, pondérée par le noyau. Échelle isotrope partagée ECH (réglée), bruit SIG2. Lisible : centres."""
    lisible = True

    def __init__(self, d, K=100, MLOC=200, ECH=0.3, SIG2=0.01, W_GEN=0.5, NPRED=3):
        self.d, self.K, self.MLOC, self.ech, self.sig2, self.wgen, self.np = d, int(K), int(MLOC), ECH, SIG2, W_GEN, int(NPRED)
        self.c = []; self.X = []; self.y = []; self.cache = []; self.ids = []; self.prochain = 1

    def _w(self, x):
        if not self.c:
            return np.zeros(0)
        return np.exp(-0.5 * ((np.array(self.c) - x) ** 2).sum(1) / self.ech ** 2)

    def _local(self, k, x):
        if self.cache[k] is None:
            X = np.array(self.X[k]); y = np.array(self.y[k]); mu = y.mean()
            K = np.exp(-0.5 * ((X[:, None] - X[None]) ** 2).sum(-1) / self.ech ** 2) + self.sig2 * np.eye(len(X))
            self.cache[k] = (X, mu, np.linalg.solve(K, y - mu))
        X, mu, a = self.cache[k]
        return mu + np.exp(-0.5 * ((X - x) ** 2).sum(1) / self.ech ** 2) @ a

    def predire(self, x):
        w = self._w(x)
        if len(w) == 0:
            return 0.0
        idx = np.argsort(-w)[:self.np]; ww = w[idx] + 1e-12
        return float(sum(wi * self._local(k, x) for wi, k in zip(ww, idx)) / ww.sum())

    def apprendre(self, x, y):
        w = self._w(x)
        if len(w) and w.max() >= self.wgen:
            k = int(w.argmax())
        elif len(self.c) < self.K:
            self.c.append(x.copy()); self.X.append([]); self.y.append([]); self.cache.append(None)
            self.ids.append(self.prochain); self.prochain += 1; k = len(self.c) - 1
        else:
            k = int(w.argmax())
        self.X[k].append(x.copy()); self.y[k].append(float(y)); self.cache[k] = None
        if len(self.X[k]) > self.MLOC:
            self.X[k].pop(0); self.y[k].pop(0)
        self.c[k] = np.mean(self.X[k], 0)          # le centre suit les points du modèle

    def qui(self, Xq):
        if not self.c:
            return np.zeros(len(Xq), int)
        C = np.array(self.c); w = np.exp(-0.5 * ((Xq[:, None] - C[None]) ** 2).sum(-1) / self.ech ** 2)
        return np.where(w.max(1) > 1e-3, np.array(self.ids)[w.argmax(1)], 0)

    def pertinence(self):
        return None                                 # échelle isotrope partagée : sans objet

    def zones(self):
        return {i: c for i, c in zip(self.ids, self.c)}


# ------------------------------------------------------------------ arbre de Hoeffding adaptatif (river) ------
class ArbreAdaptatif:
    """HoeffdingAdaptiveTreeRegressor (ADWIN dans les nœuds, feuilles linéaires adaptatives). Lisible : feuilles ;
    pertinence intrinsèque d'une feuille = |poids| de son modèle linéaire (entrées normalisées sur [0, 1])."""
    lisible = True

    def __init__(self, d, grace_period=200, graine=0):
        from river import tree
        self.d = d; self.m = tree.HoeffdingAdaptiveTreeRegressor(grace_period=int(grace_period), seed=graine)

    def predire(self, x):
        return float(self.m.predict_one(dict(enumerate(x))) or 0.0)

    def apprendre(self, x, y):
        self.m.learn_one(dict(enumerate(x)), float(y))

    def _feuille(self, x):
        L = self.m._root.traverse(dict(enumerate(x)), until_leaf=True)
        return L[0] if isinstance(L, list) else L

    def qui(self, Xq):
        return np.array([id(self._feuille(x)) % (2 ** 62) for x in Xq])

    def pertinence(self):
        out = {}
        for f in self.m._root.iter_leaves():
            w = getattr(getattr(f, '_leaf_model', None), 'weights', None)
            if w:
                out[id(f) % (2 ** 62)] = np.array([abs(w.get(j, 0.0)) for j in range(self.d)])
        return out

    def zones(self):
        return None                                 # les feuilles n'ont pas de centre simple


# ------------------------------------------------------------------ BOCPD sur des résidus ---------------------
class BOCPD:
    """Détection bayésienne en ligne de ruptures (Adams et MacKay, 2007) sur un flux scalaire (résidus d'un modèle) :
    observations gaussiennes, moyenne et précision inconnues (Normal-Gamma), risque constant 1/LAMBDA, longueur de
    course tronquée à RMAX. Alarme quand la longueur de course la plus probable tombe sous COURT après avoir dépassé
    LONG. Ne localise pas le changement dans l'espace (seulement dans le temps)."""

    def __init__(self, LAMBDA=20000, RMAX=600, COURT=20, LONG=200):
        self.h = 1.0 / LAMBDA; self.R = int(RMAX); self.court, self.long = COURT, LONG
        self.p = np.array([1.0]); self.mu0, self.k0, self.a0, self.b0 = 0.0, 1.0, 1.0, 1.0
        self.mu = np.array([self.mu0]); self.k = np.array([self.k0]); self.a = np.array([self.a0]); self.b = np.array([self.b0])
        self.arme = False; self.t = 0

    def observer(self, z):
        from scipy.stats import t as student
        sc = np.sqrt(self.b * (self.k + 1) / (self.a * self.k))
        pr = student.pdf(z, 2 * self.a, self.mu, sc)
        croit = self.p * pr * (1 - self.h); rupt = (self.p * pr * self.h).sum()
        p = np.r_[rupt, croit]; p /= p.sum()
        mu = np.r_[self.mu0, (self.k * self.mu + z) / (self.k + 1)]; k = np.r_[self.k0, self.k + 1]
        a = np.r_[self.a0, self.a + 0.5]; b = np.r_[self.b0, self.b + self.k * (z - self.mu) ** 2 / (2 * (self.k + 1))]
        if len(p) > self.R:                         # troncature : la plus longue course absorbe la suivante (sinon
            p[self.R - 1] += p[self.R]              # l'hypothèse « longue course » disparaît tous les RMAX pas)
            mu[self.R - 1], k[self.R - 1], a[self.R - 1], b[self.R - 1] = mu[self.R], k[self.R], a[self.R], b[self.R]
            p, mu, k, a, b = p[:self.R], mu[:self.R], k[:self.R], a[:self.R], b[:self.R]
        self.p, self.mu, self.k, self.a, self.b = p, mu, k, a, b; self.t += 1
        r = int(p.argmax()); alarme = False
        if r >= self.long:
            self.arme = True
        elif r < self.court and self.arme:
            alarme = True; self.arme = False
        return alarme
