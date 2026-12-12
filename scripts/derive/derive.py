"""Flux de régression avec dérive de concept : Friedman avec dérive (Ikonomovska et al., 2011 ; river.datasets.synth.FriedmanDrift).
10 entrées uniformes sur [0,1] (5 utiles), bruit N(0,1). Trois dérives : 'lea' locale qui s'étend (3 ruptures), 'gra' globale brutale
avec retour de l'ancien concept (2 ruptures), 'gsg' globale graduelle (2 transitions de TRANS exemples).
Protocole prequentiel : chaque exemple est prédit, puis appris. Flux de N exemples ; réglage sur les graines 0 et 1, mesure unique
sur les graines 10 à 14. Mesures : RMSE sur tout le flux ; RMSE de récupération (les REC premiers exemples après chaque rupture).
Méthodes :
  - lineaire : moindres carrés récursifs avec oubli ;
  - voisins : k plus proches voisins dans une fenêtre glissante ;
  - noyau-fenetre : noyau (Nyström) réappris tous les PAS exemples sur la fenêtre des W derniers (le « global » qui suit la dérive) ;
  - arbre : HoeffdingTreeRegressor (river, feuilles linéaires, à la FIMT-DD) ; arbre-adaptatif : HoeffdingAdaptiveTreeRegressor
    (ADWIN dans les nœuds) ; amrules : AMRules (règles avec détection de dérive) ;
  - agents : agents contexte à noyaux locaux (../uci/agents_noyau.py), source = linéaire récursif ; option OUBLI : un agent qui
    échoue OUBLI fois de suite remplace sa mémoire par ces exemples récents (il se diagnostique dépassé) au lieu de se rétracter.
usage : ../series/venv/bin/python derive.py reglage|mesure"""
import os, sys, json, time, itertools, numpy as np
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'uci'))
import agents_noyau as AN
ICI = os.path.dirname(os.path.abspath(__file__))
N, REC, TRANS = 40000, 2000, 2000
POS = {'lea': (10000, 20000, 30000), 'gra': (13333, 26666), 'gsg': (13333, 26666)}


def flux(derive, graine):
    from river.datasets import synth
    kw = dict(transition_window=TRANS) if derive == 'gsg' else {}
    D = synth.FriedmanDrift(drift_type=derive, position=POS[derive], seed=graine, **kw)
    X = np.zeros((N, 10)); y = np.zeros(N)
    for i, (x, t) in enumerate(D.take(N)): X[i] = list(x.values()); y[i] = t
    return X, y


class Lineaire:
    def __init__(self, d, LAM=0.999): self.w = np.zeros(d + 1); self.P = np.eye(d + 1) * 100; self.lam = LAM
    def predire(self, x): return float(np.r_[x, 1] @ self.w)
    def apprendre(self, x, y):
        a = np.r_[x, 1]; Pa = self.P @ a; k = Pa / (self.lam + a @ Pa); self.w += k * (y - a @ self.w); self.P = (self.P - np.outer(k, Pa)) / self.lam; self.P = 0.5 * (self.P + self.P.T)  # symétrie (corrigé le 2026-12-12 : sans elle, la source diverge vers 1e4 pas)


class Voisins:
    def __init__(self, d, k=5, W=2000): self.k, self.W = int(k), int(W); self.X = []; self.y = []
    def predire(self, x):
        if not self.X: return 0.0
        X = np.array(self.X); d = ((X - x) ** 2).sum(1); i = np.argsort(d)[:self.k]; return float(np.mean(np.array(self.y)[i]))
    def apprendre(self, x, y):
        self.X.append(x); self.y.append(y)
        if len(self.X) > self.W: self.X.pop(0); self.y.pop(0)


class NoyauFenetre:
    def __init__(self, d, W=4000, PAS=500, ech=0.5, ridge=1e-4, m=500):
        self.W, self.PAS, self.ech, self.ridge, self.m = int(W), int(PAS), ech, ridge, int(m); self.X = []; self.y = []; self.C = None; self.t = 0
    def k(self, A, B): return np.exp(-((A[:, None] - B[None]) ** 2).sum(-1) / (2 * self.ech ** 2))
    def predire(self, x):
        if self.C is None: return float(np.mean(self.y)) if self.y else 0.0
        return float(self.k(x[None], self.C)[0] @ self.Wt + self.mu)
    def apprendre(self, x, y):
        self.X.append(x); self.y.append(y); self.t += 1
        if len(self.X) > self.W: self.X.pop(0); self.y.pop(0)
        if self.t % self.PAS == 0:
            Z = np.array(self.X); t = np.array(self.y); self.mu = t.mean()
            C = Z[np.random.default_rng(self.t).choice(len(Z), min(self.m, len(Z)), replace=False)]; Kc = self.k(Z, C)
            self.Wt = np.linalg.solve(Kc.T @ Kc + self.ridge * len(Z) * self.k(C, C) + 1e-8 * np.eye(len(C)), Kc.T @ (t - self.mu)); self.C = C


class River:
    def __init__(self, d, quoi='arbre', **reg):
        from river import tree, rules
        reg = {k: (int(v) if k in ('grace_period',) else v) for k, v in reg.items()}
        self.m = {'arbre': tree.HoeffdingTreeRegressor, 'arbre-adaptatif': tree.HoeffdingAdaptiveTreeRegressor, 'amrules': rules.AMRules}[quoi](**reg)
    def predire(self, x): return float(self.m.predict_one(dict(enumerate(x))) or 0.0)
    def apprendre(self, x, y): self.m.learn_one(dict(enumerate(x)), y)


class AgentInc(AN.Agent):
    """Même calcul que AN.Agent (moyenne de GP sur les points de l'agent), mais l'inverse de K + SIG2·I est mis à jour en O(n²)
    à l'ajout d'un point (complément de Schur) et au retrait du plus vieux, au lieu d'être recalculé en O(n³) ; recalcul complet
    tous les RECALC changements pour borner l'erreur d'arrondi, et après une division ou un renouvellement (sale)."""
    P = None; RECALC = 100
    def __init__(self, *a):
        super().__init__(*a); self.Ki = None; self.inc = 0; self.alpha_ok = False
    def k(self, A, z): return np.exp(-((A - z) ** 2).sum(-1) / (2 * self.P['ECH'] ** 2))
    def ajuster(self, P):
        if self.sale or self.Ki is None or self.inc >= self.RECALC:
            self.Xa = np.array(self.X); d2 = ((self.Xa[:, None] - self.Xa[None]) ** 2).sum(-1)
            self.Ki = np.linalg.inv(np.exp(-d2 / (2 * P['ECH'] ** 2)) + P['SIG2'] * np.eye(len(self.Xa))); self.sale = False; self.inc = 0; self.alpha_ok = False
        if not self.alpha_ok:
            y = np.array(self.y); self.mu = float(y.mean()); self.alpha = self.Ki @ (y - self.mu); self.alpha_ok = True
    def ajouter(self, z, y):
        self.X.append(z); self.y.append(y); self.n += 1; self.alpha_ok = False
        if self.sale or self.Ki is None: self.sale = True; return
        k = self.k(self.Xa, z); u = self.Ki @ k; s = 1.0 + self.P['SIG2'] - k @ u
        self.Ki = np.block([[self.Ki + np.outer(u, u) / s, -u[:, None] / s], [-u[None] / s, np.array([[1 / s]])]])
        self.Xa = np.vstack([self.Xa, z]); self.inc += 1
    def retirer_vieux(self):
        self.X, self.y = self.X[1:], self.y[1:]; self.n = len(self.X); self.alpha_ok = False
        if self.sale or self.Ki is None: self.sale = True; return
        e = self.Ki[0, 0]; f = self.Ki[1:, 0]; self.Ki = self.Ki[1:, 1:] - np.outer(f, f) / e; self.Xa = self.Xa[1:]; self.inc += 1


AN.Agent = AgentInc


class Agents(AN.CollectifNoyau):
    def __init__(self, d, OUBLI=0, LAM=0.999, PLEIN='diviser', SOURCE='lineaire', S_W=2000, S_ech=1.0, S_ridge=1e-5, **P):
        super().__init__(d, P)
        # source = modèle global : linéaire récursif, ou noyau réappris sur fenêtre (complémentarité : les agents ne prennent la main
        # que là où leur erreur est sous celle de la source, criticité < 1 ; sinon repli sur la source)
        self.src = Lineaire(d, LAM) if SOURCE == 'lineaire' else NoyauFenetre(d, W=S_W, ech=S_ech, ridge=S_ridge); self.OUBLI = int(OUBLI); self.renouv = 0; self.PLEIN = PLEIN; AgentInc.P = self.P
    def diviser(self, a):
        if self.PLEIN == 'diviser': return super().diviser(a)
        a.retirer_vieux()                                              # 'oublier' : mémoire glissante, l'agent oublie son plus vieil exemple
    def source(self, z): return self.src.predire(z)
    def retracter(self, a, z):
        if not self.OUBLI: return super().retracter(a, z)
        a.echecs = getattr(a, 'echecs', []) + [(z, self._y)]
        if len(a.echecs) >= self.OUBLI:                                 # l'agent se juge dépassé : il oublie et repart des échecs
            a.X = [e[0] for e in a.echecs]; a.y = [e[1] for e in a.echecs]; a.n = len(a.X); a.sale = True; a.echecs = []
            a.err = float(np.mean([(t - self.source(u)) ** 2 for u, t in zip(a.X, a.y)])); a.err_src = a.err; self.renouv += 1
    def apprendre(self, x, y):
        self._y = y; nb = {id(a): len(getattr(a, 'echecs', [])) for a in self.A}
        super().apprendre(x, y)
        if self.OUBLI:                                                  # un succès remet le compteur d'échecs à zéro
            for a in self.A:
                if getattr(a, 'echecs', None) and len(a.echecs) == nb.get(id(a), -1) and a.X and a.X[-1] is x: a.echecs = []
        self.src.apprendre(x, y)
    def predire(self, x): return super().predire(x)[0]


def fabrique(methode, reg):
    if methode == 'lineaire': return Lineaire(10, **reg)
    if methode == 'voisins': return Voisins(10, **reg)
    if methode == 'noyau-fenetre': return NoyauFenetre(10, **reg)
    if methode == 'agents-noyau': return Agents(10, SOURCE='noyau', **{k: (int(v) if k in ('MPTS', 'S_W') else v) for k, v in reg.items()})
    if methode == 'agents': return Agents(10, **{k: (int(v) if k == 'MPTS' else v) for k, v in reg.items()})
    return River(10, methode, **reg)


def une(derive, methode, reg, graine):
    X, y = flux(derive, graine); m = fabrique(methode, reg); P = np.zeros(N); t = time.time()
    for i in range(N): P[i] = m.predire(X[i]); m.apprendre(X[i], y[i])
    e2 = (P - y) ** 2; rec = np.concatenate([e2[p:p + REC] for p in POS[derive]])
    det = dict(secondes=round(time.time() - t, 1))
    if methode.startswith('agents'): det.update(agents=len(m.A), nes=m.nes, morts=m.morts, divisions=m.divisions, renouvellements=m.renouv)
    return float(np.sqrt(e2.mean())), float(np.sqrt(rec.mean())), det


GRILLES2 = {   # 2e passe (validation) : les optima touchaient le bord, et les agents n'oubliaient rien (mémoire jamais renouvelée)
    'voisins': [dict(k=k, W=w) for k in (10, 20) for w in (6000, 10000)],
    'noyau-fenetre': [dict(W=w, ech=e, ridge=r) for w in (1000, 2000, 5000) for e in (1.0, 1.5, 2.5) for r in (1e-6, 1e-5)],
    'agents': [dict(ECH=e, R=r, TAU=3.0, MPTS=m, DETR=100, SIG2=0.01, OUBLI=0, PLEIN=p) for e in (1.0, 1.5) for r in (1.0, 2.0)
               for p, m in (('diviser', 300), ('oublier', 300), ('oublier', 600))],
}
GRILLES = {
    'lineaire': [dict(LAM=l) for l in (0.99, 0.999, 1.0)],
    'voisins': [dict(k=k, W=w) for k in (5, 10, 20) for w in (1000, 3000, 6000)],
    'noyau-fenetre': [dict(W=w, ech=e, ridge=r) for w in (2000, 5000) for e in (0.3, 0.6, 1.0) for r in (1e-5, 1e-3)],
    'arbre': [dict(grace_period=g) for g in (50, 200)],
    'arbre-adaptatif': [dict(grace_period=g) for g in (50, 200)],
    'amrules': [dict(n_min=n) for n in (50, 200)],
    'agents': [dict(ECH=e, R=r, TAU=t, MPTS=300, DETR=100, SIG2=0.01, OUBLI=o) for e in (0.3, 0.6) for r in (0.5, 1.0) for t in (2.0, 3.0) for o in (0, 10)],
}


def tache(a):
    d, m, reg, graines = a; R = [une(d, m, reg, g) for g in graines]
    return d, m, reg, [r[0] for r in R], [r[1] for r in R], [r[2] for r in R]


if __name__ == '__main__':
    mode = sys.argv[1]; F = os.path.join(ICI, 'resultats', 'reglages.json'); seules = sys.argv[2:] or list(GRILLES)
    if os.environ.get('PASSE') == '2': GRILLES.update(GRILLES2)
    if 'agents-noyau' in seules:   # la source garde les réglages du noyau sur fenêtre retenus sur validation pour chaque dérive
        B = json.load(open(F)); GR = {}
        for d in POS:
            s = B[f'{d}|noyau-fenetre']['reglages']
            GR[d] = [dict(ECH=e, R=r, TAU=3.0, MPTS=m, DETR=100, SIG2=0.01, OUBLI=0, PLEIN='oublier', S_W=s['W'], S_ech=s['ech'], S_ridge=s['ridge'])
                     for e in (1.0, 1.5) for r in (1.0, 2.0) for m in (300, 600)]
        GRILLES['agents-noyau'] = GR
    if mode == 'reglage':
        best = json.load(open(F)) if os.path.exists(F) else {}
        T = [(d, m, r, (0, 1)) for d in POS for m in seules for r in (GRILLES[m][d] if isinstance(GRILLES[m], dict) else GRILLES[m])]
        with ProcessPoolExecutor(int(os.environ.get('TACHES', 6))) as ex:
            for d, m, r, v, rc, det in ex.map(tache, T):
                print(d, m, r, round(float(np.mean(v)), 4), round(float(np.mean(rc)), 4), det[0], flush=True)
                k = f'{d}|{m}'
                if k not in best or float(np.mean(v)) < best[k]['rmse'] or best[k].get('perime'): best[k] = dict(reglages=r, rmse=float(np.mean(v)))
        json.dump(best, open(F, 'w'), indent=1)
    else:
        best = json.load(open(F)); T = [(*k.split('|'), b['reglages'], tuple(range(10, 15))) for k, b in best.items()]; out = {}
        with ProcessPoolExecutor(int(os.environ.get('TACHES', 6))) as ex:
            for d, m, r, v, rc, det in ex.map(tache, T):
                out[f'{d}|{m}'] = dict(rmse=float(np.mean(v)), et=float(np.std(v) / np.sqrt(len(v))), recuperation=float(np.mean(rc)),
                                       et_rec=float(np.std(rc) / np.sqrt(len(rc))), reglages=r, detail=det)
                print(d, m, round(out[f'{d}|{m}']['rmse'], 4), round(out[f'{d}|{m}']['recuperation'], 4), flush=True)
        json.dump(out, open(os.path.join(ICI, 'resultats', 'mesure.json'), 'w'), indent=1)
