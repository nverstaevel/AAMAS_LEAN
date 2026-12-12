"""Suite B : des agents contexte dont le modèle local est un petit noyau gaussien (régression ridge à noyau = moyenne de GP),
appris sur les points que l'agent a acceptés. Le collectif garde l'organisation AMAS :
  - situation couverte : chaque agent actif prédit le point AVANT de l'apprendre (erreur honnête, glissante) ; s'il se trompe
    trop (erreur² > TAU² × son erreur, après NMIN points), il se rétracte et ne prend pas le point ; sinon il le garde ;
  - incompétence : le meilleur voisin s'étend s'il prédit bien le point, sinon un agent naît (boîte de côté R) ;
  - surcharge : un agent qui atteint MPTS points se divise en deux le long de sa dimension la plus étendue (médiane) ;
  - criticité : son erreur / celle de la source (linéaire global) dans sa zone ; au-dessus de DETR (après 3·NMIN), il meurt ;
  - prédiction : les agents actifs utiles pondérés par 1/erreur, sinon les voisins utiles, sinon la source (repli).
Réglages : R, VOIS, TAU, NMIN, DETR, EMA, MPTS, ECH (échelle du noyau), SIG2 (bruit), PASSES ; CAP (agents au plus)."""
import numpy as np

D = dict(R=2.0, VOIS=0.25, TAU=2.0, NMIN=10, DETR=1.0, EMA=0.05, MPTS=200, ECH=2.0, SIG2=0.01, PASSES=1, CAP=2000)


class Agent:
    def __init__(self, lo, hi, err, err_src):
        self.lo, self.hi = lo, hi; self.X = []; self.y = []; self.err = err; self.err_src = err_src; self.n = 0
        self.alpha = None; self.sale = True; self.vivant = True

    def ajuster(self, P):
        if not self.sale: return
        X = np.array(self.X); d2 = ((X[:, None] - X[None]) ** 2).sum(-1); K = np.exp(-d2 / (2 * P['ECH'] ** 2))
        self.mu = float(np.mean(self.y)); self.Xa = X
        self.alpha = np.linalg.solve(K + P['SIG2'] * np.eye(len(X)), np.array(self.y) - self.mu); self.sale = False

    def predire(self, z, P):
        self.ajuster(P); k = np.exp(-((self.Xa - z) ** 2).sum(1) / (2 * P['ECH'] ** 2)); return self.mu + k @ self.alpha

    def ajouter(self, z, y): self.X.append(z); self.y.append(y); self.n += 1; self.sale = True


class CollectifNoyau:
    def __init__(self, d, P):
        self.P = dict(D, **P); self.d = d; self.A = []; self.nes = self.morts = self.divisions = 0
        self.Ws = None

    def boites(self):
        if not self.A: return np.zeros((0, self.d)), np.zeros((0, self.d))
        return np.array([a.lo for a in self.A]), np.array([a.hi for a in self.A])

    def source(self, z): return float(np.r_[z, 1] @ self.Ws)

    def crit(self, a): return a.err / max(a.err_src, 1e-12)

    def utile(self, a): return a.n >= self.P['NMIN'] and self.crit(a) < 1

    def actifs(self, z, marge=0.0):
        lo, hi = self.boites()
        if not len(lo): return []
        m = ((lo - marge <= z) & (z <= hi + marge)).all(1); return [self.A[i] for i in np.flatnonzero(m)]

    def creer(self, z, y, es):
        P = self.P; a = Agent(z - P['R'] / 2, z + P['R'] / 2, es, es); a.ajouter(z, y); self.A.append(a); self.nes += 1
        if len(self.A) > P['CAP']:                                  # trop d'agents : le plus critique cède sa place
            j = int(np.argmax([self.crit(b) for b in self.A[:-1]])); self.A.pop(j); self.morts += 1

    def diviser(self, a):
        X = np.array(a.X); y = np.array(a.y); j = int(np.argmax(X.max(0) - X.min(0))); s = np.median(X[:, j])
        g = X[:, j] <= s
        if g.all() or (~g).all(): a.X, a.y = a.X[-self.P['MPTS'] // 2:], a.y[-self.P['MPTS'] // 2:]; a.sale = True; return
        b = Agent(a.lo.copy(), a.hi.copy(), a.err, a.err_src); a.hi = a.hi.copy(); a.hi[j] = s; b.lo[j] = s
        a.X, a.y = list(X[g]), list(y[g]); b.X, b.y = list(X[~g]), list(y[~g]); a.sale = b.sale = True; b.n = len(b.X); a.n = len(a.X)
        self.A.append(b); self.divisions += 1

    def apprendre(self, z, y):
        P = self.P; es = (y - self.source(z)) ** 2; al = P['EMA']; Ac = self.actifs(z)
        if Ac:
            for a in Ac:
                e2 = (y - a.predire(z, P)) ** 2
                if a.n >= P['NMIN'] and e2 > P['TAU'] ** 2 * a.err:
                    self.retracter(a, z)
                else:
                    a.err = (1 - al) * a.err + al * e2; a.err_src = (1 - al) * a.err_src + al * es; a.ajouter(z, y)
                    if a.n >= P['MPTS']: self.diviser(a)
        else:
            V = self.actifs(z, P['VOIS'])
            q = [(y - a.predire(z, P)) ** 2 for a in V]
            if V and min(q) <= P['TAU'] ** 2 * V[int(np.argmin(q))].err:
                a = V[int(np.argmin(q))]; m = 0.05 * (a.hi - a.lo); a.lo = np.minimum(a.lo, z - m); a.hi = np.maximum(a.hi, z + m)
                a.err = (1 - al) * a.err + al * min(q); a.err_src = (1 - al) * a.err_src + al * es; a.ajouter(z, y)
            else: self.creer(z, y, es)
        mort = [a for a in self.A if a.n >= 3 * P['NMIN'] and self.crit(a) > P['DETR']]
        for a in mort: self.A.remove(a); self.morts += 1

    def retracter(self, a, z):
        c = np.maximum(a.hi - a.lo, 1e-9); dlo, dhi = (z - a.lo) / c, (a.hi - z) / c; j = int(np.minimum(dlo, dhi).argmin())
        if dlo[j] <= dhi[j]: a.lo = a.lo.copy(); a.lo[j] = z[j] + 1e-6 * c[j]
        else: a.hi = a.hi.copy(); a.hi[j] = z[j] - 1e-6 * c[j]
        if a.hi[j] <= a.lo[j]: self.A.remove(a); self.morts += 1

    def predire(self, z):
        for st, S in ((0, self.actifs(z)), (1, self.actifs(z, self.P['VOIS']))):
            S = [a for a in S if self.utile(a)]
            if S:
                w = np.array([1 / max(a.err, 1e-12) for a in S]); w /= w.sum()
                return float(sum(wi * a.predire(z, self.P) for wi, a in zip(w, S))), st
        return self.source(z), 2


def apprendre_et_predire(Z, y, Ze, P, graine=0):
    c = CollectifNoyau(Z.shape[1], P); A = np.c_[Z, np.ones(len(Z))]
    c.Ws = np.linalg.solve(A.T @ A + 1e-3 * np.eye(A.shape[1]), A.T @ y)
    r = np.random.default_rng(graine)
    for p in range(int(c.P['PASSES'])):
        for k in r.permutation(len(Z)): c.apprendre(Z[k], y[k])
    out = [c.predire(z) for z in Ze]; st = np.array([o[1] for o in out])
    return np.array([o[0] for o in out]), dict(agents=len(c.A), nes=c.nes, morts=c.morts, divisions=c.divisions,
                                                actif=float((st == 0).mean()), repli=float((st == 2).mean()))
