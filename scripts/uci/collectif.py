"""Collectif d'agents contexte amélioré pour la régression (part du Collectif de scripts/sarcos/contexte.py, inchangé là-bas).

1. Pondération douce (DOUX > 0) : la prédiction combine tous les agents utiles du voisinage, pondérés par 1/erreur × un noyau de
   proximité exp(−DOUX · d²), d = distance du point à la boîte de l'agent, rapportée à la demi-largeur de la boîte, dimension par
   dimension (0 dans la boîte). Plus de saut à la frontière.
2. Dimensions propres à chaque agent (KDIM > 0) : un point qui ne sort de la boîte d'un agent que sur au plus KDIM dimensions est
   proposé à cet agent ; s'il le prédit bien (erreur ≤ TAU² × son erreur), c'est la preuve que ces dimensions-là comptent peu pour
   lui : il compte un succès par dimension, et au bout de NLIB succès la dimension est libérée (la boîte y devient illimitée).
   Une boîte n'est donc bornée que sur les dimensions où le modèle local cesse d'être valable."""
import os, sys, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sarcos'))
from contexte import Collectif, P
E = lambda k, v: type(v)(os.environ.get(k, v))
Q = dict(DOUX=E('DOUX', 0.0), KDIM=E('KDIM', 0), NLIB=E('NLIB', 5))


class Collectif2(Collectif):
    def __init__(self, d, s, cap):
        super().__init__(d, s, cap); self.succes = np.zeros((cap, d))

    def creer(self, z, a, y, es):
        avant = self.vivant.copy(); super().creer(z, a, y, es)
        nouveau = np.flatnonzero(self.vivant & ~avant)
        i = nouveau[0] if len(nouveau) else None
        if i is None:                                             # place réutilisée (l'agent le plus critique remplacé)
            i = int(np.argmin(np.abs(self.lo - (z - P['R'] / 2)).sum(1)))
        self.succes[i] = 0

    def hors(self, z):
        """Nombre de dimensions où z sort de chaque boîte, et le masque (cap, d)."""
        m = (z < self.lo) | (z > self.hi); return m.sum(1), m

    def apprendre(self, z, a, y):
        if Q['KDIM'] <= 0: return super().apprendre(z, a, y)
        es = ((y - self.source(a)) ** 2).mean(); A = self.actifs(z)
        if A.any():
            I = np.flatnonzero(A); e2 = self.maj(I, a, y, es)
            for i in I[(e2 > P['TAU'] ** 2 * self.err[I]) & (self.n[I] >= P['NMIN'])]: self.retracter(i, z)
        else:
            nh, m = self.hors(z); V = np.flatnonzero(self.vivant & (nh <= Q['KDIM']) & (self.n >= P['NMIN']))
            q = ((y - np.einsum('q,kqs->ks', a, self.W[V])) ** 2).mean(1) if len(V) else np.zeros(0)
            ok = V[q <= P['TAU'] ** 2 * self.err[V]] if len(V) else V
            if len(ok):                                           # ces agents valent aussi ici : succès sur les dimensions dépassées
                for i in ok:
                    self.succes[i] += m[i]; lib = m[i] & (self.succes[i] >= Q['NLIB'])
                    self.lo[i, lib] = -np.inf; self.hi[i, lib] = np.inf
                    reste = m[i] & ~lib
                    self.lo[i, reste] = np.minimum(self.lo[i, reste], z[reste]); self.hi[i, reste] = np.maximum(self.hi[i, reste], z[reste])
                self.maj(ok, a, y, es)
            else:
                Vv = np.flatnonzero(self.voisins(z))
                if len(Vv):
                    qv = ((y - np.einsum('q,kqs->ks', a, self.W[Vv])) ** 2).mean(1); j = int(qv.argmin()); i = Vv[j]
                    if qv[j] <= P['TAU'] ** 2 * self.err[i]: self.etendre(i, z); self.maj(np.array([i]), a, y, es)
                    else: self.creer(z, a, y, es)
                else: self.creer(z, a, y, es)
        mort = self.vivant & (self.n >= 3 * P['NMIN']) & (self.crit(slice(None)) > P['DETR'])
        self.morts += int(mort.sum()); self.vivant &= ~mort

    def etendre(self, i, z):                                      # les bornes infinies restent infinies
        c = np.where(np.isfinite(self.hi[i] - self.lo[i]), self.hi[i] - self.lo[i], 0.)
        self.lo[i] = np.minimum(self.lo[i], z - 0.05 * c); self.hi[i] = np.maximum(self.hi[i], z + 0.05 * c)

    def predire(self, z, a):
        if Q['DOUX'] <= 0: return super().predire(z, a)
        u = self.utiles(); S = self.voisins(z) & u
        if not S.any(): return super().predire(z, a)
        lo, hi = self.lo[S], self.hi[S]; demi = np.where(np.isfinite(hi - lo), (hi - lo) / 2, np.inf)
        dehors = np.maximum(lo - z, 0) + np.maximum(z - hi, 0); d2 = (np.where(np.isfinite(demi), dehors / np.maximum(demi, 1e-9), 0) ** 2).sum(1)
        w = np.exp(-Q['DOUX'] * d2) / np.maximum(self.err[S], 1e-12); w /= w.sum()
        st = 0 if (self.actifs(z) & u).any() else 1
        return np.einsum('k,q,kqs->s', w, a, self.W[S]), st, int(S.sum())
