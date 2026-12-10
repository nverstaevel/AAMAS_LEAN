"""Agents contexte pour la dynamique inverse SARCOS, appris en ligne (même cadre que scripts/series/agents2.py).

Chaque agent contexte : un hyper-rectangle de la situation (les 21 entrées normalisées) et un modèle linéaire local des 7 couples,
appris par moindres carrés récursifs à oubli. Il naît copie du modèle linéaire global (la « source »), puis se spécialise.
Criticité d'un agent = son erreur glissante / celle de la source dans sa zone : au-dessus de DETR (après 3·NMIN mises à jour),
il est détruit. Coopération (SNC) : situation couverte → les agents actifs apprennent, ceux qui se trompent trop (TAU) se
rétractent ; incompétence → le meilleur voisin s'étend s'il convient, sinon un agent naît. Prédiction : les agents actifs utiles
(pondérés par 1/erreur), sinon les voisins utiles, sinon la source (repli).

usage : ../series/venv/bin/python contexte.py reglage|reserve [graines]   ; réglages par variables d'environnement."""
import os, sys, json, time, numpy as np
from donnees import charge, lignes, nmse, REGLAGE_APP, REGLAGE_VAL, RESERVE, L, NT
E = lambda k, v: type(v)(os.environ.get(k, v))
P = dict(R=E('R', 1.0), VOIS=E('VOIS', 0.25), LAM=E('LAM', 0.999), EMA=E('EMA', 0.05), TAU=E('TAU', 2.0), NMIN=E('NMIN', 10),
         CAP=E('CAP', 4096), DETR=E('DETR', 1.0), RIDGE=E('RIDGE', 1.0), PASSES=E('PASSES', 1), SOURCE=E('SOURCE', 'lineaire'))
# SOURCE='noyau' (généralisation) : la source est le noyau gaussien de references.py ; les agents apprennent son résidu
# (cible = couple − noyau, modèle local né à zéro, repli = le noyau). Sur les trajectoires d'apprentissage, le noyau est
# prédit en validation croisée par trajectoires (5 plis) pour que les résidus ressemblent à ceux de trajectoires nouvelles.
STATUTS = ('actif', 'voisin', 'repli')


class Collectif:
    def __init__(self, d, s, cap):
        self.d, self.s, self.q, self.cap = d, s, d + 1, cap
        self.lo, self.hi = np.zeros((cap, d)), np.zeros((cap, d)); self.vivant = np.zeros(cap, bool)
        self.W = np.zeros((cap, self.q, s)); self.Pm = np.zeros((cap, self.q, self.q))
        self.err = np.zeros(cap); self.err_src = np.zeros(cap); self.n = np.zeros(cap); self.nes = self.morts = 0
        self.Gs = np.eye(self.q) * 1e-3; self.Bs = np.zeros((self.q, s)); self.Ws = np.zeros((self.q, s))   # la source

    def source(self, a): return a @ self.Ws

    def apprendre_source(self, a, y):
        self.Gs += np.outer(a, a); self.Bs += np.outer(a, y)

    def fige_source(self): self.Ws = np.linalg.solve(self.Gs, self.Bs)

    def crit(self, I): return self.err[I] / np.maximum(self.err_src[I], 1e-12)

    def actifs(self, z): return self.vivant & ((self.lo <= z) & (z <= self.hi)).all(1)

    def voisins(self, z): return self.vivant & ((self.lo - P['VOIS'] <= z) & (z <= self.hi + P['VOIS'])).all(1)

    def utiles(self): return self.vivant & (self.n >= P['NMIN']) & (self.crit(slice(None)) < 1.)

    def maj(self, I, a, y, es):
        Wi, Pi = self.W[I], self.Pm[I]; e = y - np.einsum('q,kqs->ks', a, Wi); e2 = (e ** 2).mean(1)
        al = P['EMA']; self.err[I] = (1 - al) * self.err[I] + al * e2; self.err_src[I] = (1 - al) * self.err_src[I] + al * es
        Pa = Pi @ a; g = Pa / (P['LAM'] + Pa @ a)[:, None]
        self.W[I] = Wi + g[:, :, None] * e[:, None, :]; self.Pm[I] = (Pi - g[:, :, None] * Pa[:, None, :]) / P['LAM']; self.n[I] += 1
        return e2

    def creer(self, z, a, y, es):
        libres = np.flatnonzero(~self.vivant)
        i = libres[0] if len(libres) else int(np.where(self.vivant, self.crit(slice(None)), -1).argmax())
        self.lo[i], self.hi[i] = z - P['R'] / 2, z + P['R'] / 2; self.vivant[i] = True; self.nes += 1
        self.W[i] = self.Ws; self.Pm[i] = np.eye(self.q) / P['RIDGE']; self.err[i] = self.err_src[i] = es; self.n[i] = 0
        self.maj(np.array([i]), a, y, es)

    def etendre(self, i, z):
        m = 0.05 * (self.hi[i] - self.lo[i]); self.lo[i] = np.minimum(self.lo[i], z - m); self.hi[i] = np.maximum(self.hi[i], z + m)

    def retracter(self, i, z):
        lo, hi = self.lo[i], self.hi[i]; c = np.maximum(hi - lo, 1e-9); dlo, dhi = (z - lo) / c, (hi - z) / c
        j = int(np.minimum(dlo, dhi).argmin())
        if dlo[j] <= dhi[j]: self.lo[i, j] = z[j] + 1e-6 * c[j]
        else: self.hi[i, j] = z[j] - 1e-6 * c[j]
        if self.hi[i, j] <= self.lo[i, j]: self.vivant[i] = False; self.morts += 1

    def predire(self, z, a):
        u = self.utiles()
        for st, S in ((0, self.actifs(z) & u), (1, self.voisins(z) & u)):
            if S.any():
                w = 1. / np.maximum(self.err[S], 1e-12); w /= w.sum()
                return np.einsum('k,q,kqs->s', w, a, self.W[S]), st, int(S.sum())
        return self.source(a), 2, 0

    def apprendre(self, z, a, y):
        es = ((y - self.source(a)) ** 2).mean(); A = self.actifs(z)
        if A.any():
            I = np.flatnonzero(A); e2 = self.maj(I, a, y, es)
            for i in I[(e2 > P['TAU'] ** 2 * self.err[I]) & (self.n[I] >= P['NMIN'])]: self.retracter(i, z)
        else:
            V = np.flatnonzero(self.voisins(z))
            if len(V):
                q = ((y - np.einsum('q,kqs->ks', a, self.W[V])) ** 2).mean(1); j = int(q.argmin()); i = V[j]
                if q[j] <= P['TAU'] ** 2 * self.err[i]: self.etendre(i, z); self.maj(np.array([i]), a, y, es)
                else: self.creer(z, a, y, es)
            else: self.creer(z, a, y, es)
        mort = self.vivant & (self.n >= 3 * P['NMIN']) & (self.crit(slice(None)) > P['DETR'])
        self.morts += int(mort.sum()); self.vivant &= ~mort


def normaliseurs(X, Y):
    mx, sx, my, sy = X.mean(0), X.std(0) + 1e-12, Y.mean(0), Y.std(0) + 1e-12
    return (lambda Z: (Z - mx) / sx), (lambda Z: (Z - my) / sy), (lambda Z: Z * sy + my)


def generalisation(app, ev, graine):
    """Apprend en ligne sur les trajectoires d'apprentissage (dans l'ordre ; graine > 0 : ordre des trajectoires tiré au sort),
    puis, figé, prédit les trajectoires évaluées."""
    X, Y = charge(); r = np.random.default_rng(graine); app = list(app)
    if graine: r.shuffle(app)
    ia, ie = lignes(app), lignes(ev); fx, fy, inv = normaliseurs(X[ia], Y[ia])
    Za, Ta, Ze = fx(X[ia]), fy(Y[ia]), fx(X[ie]); Aa, Ae = np.c_[Za, np.ones(len(Za))], np.c_[Ze, np.ones(len(Ze))]
    c = Collectif(21, 7, P['CAP'])
    if P['SOURCE'] == 'noyau': return residus_noyau(c, Za, Ta, Ze, Ae, inv, Y[ie], len(app))
    # la source : moindres carrés sur le passé, refigés à chaque trajectoire ; la 1re trajectoire sert d'amorce
    for p in range(P['PASSES']):
        for t in range(0, len(Za), L):
            c.fige_source() if (p or t) else None
            for k in range(t, t + L):
                if p == 0: c.apprendre_source(Aa[k], Ta[k])
                if p or t: c.apprendre(Za[k], Aa[k], Ta[k])
    c.fige_source()
    out = [c.predire(Ze[k], Ae[k]) for k in range(len(Ze))]; Pr = inv(np.array([o[0] for o in out])); st = np.array([o[1] for o in out])
    res = dict(zip(('nmse', 'mse'), nmse(Pr, Y[ie])), agents=int(c.vivant.sum()), nes=c.nes, morts=c.morts,
               nmse_source=nmse(inv(Ae @ c.Ws), Y[ie])[0])
    for i, s in enumerate(STATUTS):
        m = st == i; res[f'part_{s}'] = float(m.mean())
        if m.any(): res[f'nmse_{s}'] = nmse(Pr[m], Y[ie][m])[0] if m.sum() > 1 else None
    return res


def residus_noyau(c, Za, Ta, Ze, Ae, inv, Ye, nt):
    from references import noyau
    plis = np.arange(nt) % 5; Ka = np.zeros_like(Ta); Aa = np.c_[Za, np.ones(len(Za))]
    for f in range(5):
        te = np.concatenate([np.arange(t * L, (t + 1) * L) for t in range(nt) if plis[t] == f]); tr = np.setdiff1d(np.arange(len(Za)), te)
        Ka[te] = noyau(Za[tr], Ta[tr], Za[te])
    Ke = noyau(Za, Ta, Ze); Ra = Ta - Ka                               # les résidus du noyau, appris par les agents
    for p in range(P['PASSES']):
        for k in range(len(Za)): c.apprendre(Za[k], Aa[k], Ra[k])
    out = [c.predire(Ze[k], Ae[k]) for k in range(len(Ze))]; Pr = inv(Ke + np.array([o[0] for o in out])); st = np.array([o[1] for o in out])
    res = dict(zip(('nmse', 'mse'), nmse(Pr, Ye)), agents=int(c.vivant.sum()), nes=c.nes, morts=c.morts, nmse_source=nmse(inv(Ke), Ye)[0],
               nmse_source_validation_croisee=nmse(inv(Ka), inv(Ta))[0])
    for i, s in enumerate(STATUTS):
        m = st == i; res[f'part_{s}'] = float(m.mean())
        if m.sum() > 1: res[f'nmse_{s}'] = nmse(Pr[m], Ye[m])[0]; res[f'nmse_source_{s}'] = nmse(inv(Ke[m]), Ye[m])[0]
    return res


def en_ligne(trajs):
    """Le flux dans l'ordre : chaque point prédit, puis appris. La 1re trajectoire sert d'amorce (source et normalisation)."""
    X, Y = charge(); i = lignes(trajs); X, Y = X[i], Y[i]; fx, fy, inv = normaliseurs(X[:L], Y[:L])
    Z, T = fx(X), fy(Y); A = np.c_[Z, np.ones(len(Z))]; c = Collectif(21, 7, P['CAP'])
    for k in range(L): c.apprendre_source(A[k], T[k])
    c.fige_source(); Pr = np.zeros_like(T); st = np.zeros(len(T), int); vivants = np.zeros(len(T), int)
    for k in range(L, len(T)):
        Pr[k], st[k], _ = c.predire(Z[k], A[k]); c.apprendre(Z[k], A[k], T[k]); c.apprendre_source(A[k], T[k])
        if (k + 1) % L == 0: c.fige_source()
        vivants[k] = c.vivant.sum()
    Pr = inv(Pr); res = dict(zip(('nmse', 'mse'), nmse(Pr[L:], Y[L:])), agents=int(c.vivant.sum()), nes=c.nes, morts=c.morts)
    for j, s in enumerate(STATUTS): res[f'part_{s}'] = float((st[L:] == j).mean())
    res['nmse_par_trajectoire'] = [round(nmse(Pr[t * L:(t + 1) * L], Y[t * L:(t + 1) * L])[0], 4) for t in range(1, len(trajs))]
    return res


if __name__ == '__main__':
    mode = sys.argv[1]; graines = [int(g) for g in (sys.argv[2] if len(sys.argv) > 2 else '0').split(',')]
    app, ev, flux = ((REGLAGE_APP, REGLAGE_VAL, range(0, 53)) if mode == 'reglage' else (range(0, 53), RESERVE, range(0, NT)))
    t = time.time(); r = dict(reglages=P, generalisation=[generalisation(app, ev, g) for g in graines])
    r['secondes_generalisation'] = round(time.time() - t, 1)
    if os.environ.get('EN_LIGNE', '1') == '1': t = time.time(); r['en_ligne'] = en_ligne(flux); r['secondes_en_ligne'] = round(time.time() - t, 1)
    print(json.dumps({k: v for k, v in r.items() if k != 'en_ligne'} | ({'en_ligne': {k: v for k, v in r['en_ligne'].items() if k != 'nmse_par_trajectoire'}} if 'en_ligne' in r else {}), ensure_ascii=False))
    if os.environ.get('SORTIE'): json.dump(r, open(os.environ['SORTIE'], 'w'), indent=1, ensure_ascii=False)
