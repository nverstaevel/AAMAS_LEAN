"""Le volant, étape 1 : des agents kCELL apprennent comment la voiture répond au volant, un MPC planifie 2,5 s d'angle de
roues, des agents contraintes gardent une marge, composée des erreurs que les agents annoncent.

Le modèle appris, par pas de 0,1 s : (v, vy, r, angle des roues, consigne) -> (Δvy, Δr, Δangle). L'a priori est « rien ne
bouge » : aucune physique n'est donnée (ni empattement, ni pneus, ni direction). La géométrie, elle, est donnée, comme la
pente l'était pour la vitesse : la courbure de la voie, et comment l'écart à la voie suit du cap et de la vitesse latérale.

Agents contraintes (règlement ONU n° 79, fonction de maintien de voie, ACSF de catégorie B1), sur tout l'horizon, avec la
marge :
  - voie : ne pas franchir le marquage (|écart| ≤ 0,85 m, la voiture faisant 1,8 m dans une voie de 3,5 m) ;
  - latéral : |accélération latérale| ≤ 3 m/s² ;
  - à-coup : la moyenne sur 0,5 s de l'à-coup latéral ≤ 5 m/s³ (sans marge : une borne de confort, pas un danger).
Coût, pesé par les criticités (explicites, rendues dans le journal) : centrage, confort (accélération latérale), volant
(les variations de consigne).

usage, depuis scripts/commande :
  venv/bin/python volant/conseil.py apprend    (DEMOS=5, PARTAGES=10, GRAINE=0)  -> donnees/volant-modele-*.npz, journal
  venv/bin/python volant/conseil.py mesure     (ROUTES=…)
"""
import scipy.linalg
import os, sys, json, time, copy, numpy as np, jax, jax.numpy as jnp, cvxpy as cp
ici = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(ici)); sys.path.insert(0, ici)
import kcell as K, monde as W

T = int(os.environ.get('HORIZON_V', 25)); DT = W.DT;   # HORIZON_V : l'horizon du volant, en pas de 0,1 s
DMAX = W.DMAX; YMAX = W.YMAX; ALAT = 3.; SECOUSSE = 5.
ECH = jnp.array([20., .5, .2, .1, .1]); EY = jnp.array([.3, .05, .06])
POIDS = {**dict(centrage=1., confort=.05, volant=200.), **json.loads(os.environ.get('POIDS', '{}'))}
FRACTIONS = (.5, 0.); N_SQP = 2; RAYON = .05
TOL = dict(voie=.02, lateral=.05)
RANG = {'garanti': 0, 'invérifié': 1, 'repli 0.5': 2, 'repli 0.0': 3, 'intenable': 4, 'echec': 5}
DONNEES = os.path.join(os.path.dirname(ici), 'donnees')


def nouveau(**kw): return K.nouveau(5, 3, **{'N': 512, **json.loads(os.environ.get('KCELL', '{}')), **kw})
def entree(v, vy, r, da, dc): return jnp.stack([v, vy, r, da, dc]) / ECH


def pas(E, o, v, vy, r, da, dc, eps0):
    """Un pas prévu : (vy, r, angle) suivants, erreur annoncée sur chacun, couverture γ."""
    y, I = K.predit(E, o, entree(v, vy, r, da, dc))
    dmin = jnp.min(jnp.where(jnp.isfinite(I['d2']), I['d2'], 1e30))
    g = jnp.exp(-jnp.maximum(dmin - o['seuil'], 0.) / o['seuil'])
    sig = 2 * (I['w'][:, None] * jnp.sqrt(E['V'][I['I']])).sum(0)
    d = g * y * EY
    return vy + d[0], r + d[1], da + d[2], (g * sig + (1 - g) * eps0) * EY, g


def un_pas(E, o, Rg, z, s, dc, eps0):
    """Un pas du plan depuis z = (vy, r, angle, écart, cap) : la réponse de la voiture (apprise), puis la géométrie
    (donnée) : écart et cap par rapport à la voie, d'après la courbure de la carte ; la vitesse suit le profil imposé."""
    vy, r, da, ey, ep = z; v = jnp.interp(s, Rg['grille'], Rg['v']); k = jnp.interp(s, Rg['grille'], Rg['kappa'])
    vy2, r2, da2, eps, g = pas(E, o, v, vy, r, da, dc, eps0)
    ep2 = ep + ((r + r2) / 2 - k * v) * DT
    ey2 = ey + (v * jnp.sin((ep + ep2) / 2) + (vy + vy2) / 2) * DT
    ay = (vy2 - vy) / DT + v * (r + r2) / 2
    return jnp.stack([vy2, r2, da2, ey2, ep2]), ay, eps, g, v


def plan(E, o, Rg, x0, U, eps0):
    """Le plan pas à pas, et autour de lui le modèle linéarisé (A, B) dont le tube a besoin."""
    def f(c, dc):
        z, s = c
        z2, ay, eps, g, v = un_pas(E, o, Rg, z, s, dc, eps0)
        A = jax.jacfwd(lambda z: un_pas(E, o, Rg, z, s, dc, eps0)[0])(z); B = jax.jacfwd(lambda u: un_pas(E, o, Rg, z, s, u, eps0)[0])(dc)
        return (z2, s + v * DT), (z2[3], z2[4], ay, eps, g, v, A, B)
    return jax.lax.scan(f, (jnp.stack(x0[:5]), x0[5]), U)[1]


def lin(E, o, Rg, x0, U, eps0):
    ey, ep, ay, eps, g, v, A, B = plan(E, o, Rg, x0, U, eps0)
    J = jax.jacfwd(lambda U: plan(E, o, Rg, x0, U, eps0)[:3])(U)
    return ey, ep, ay, eps, g, v, J[0], J[1], J[2], A, B
lin = jax.jit(lin, static_argnums=1)


def carte(R):
    n = len(R['kappa']); return dict(grille=jnp.arange(n, dtype=jnp.float64), kappa=jnp.array(R['kappa']), v=jnp.array(R['v']))


TUBE = os.environ.get('TUBE', '1') == '1'
QK = np.diag([1., 10., 1., 4., 40.]); RK = 400.


def correcteur(A, B):
    """Le correcteur du tube : un LQR sur le modèle appris linéarisé, moyen sur l'horizon (u = K z), et sa matrice P."""
    Am, Bm = A.mean(0), B.mean(0)[:, None]
    try:   # le point fixe de la récurrence de Riccati, directement (la boucle d'avant : 500 itérations de cette récurrence)
        P = scipy.linalg.solve_discrete_are(Am, Bm, QK, np.array([[RK]]))
        K = -np.linalg.solve(RK + Bm.T @ P @ Bm, Bm.T @ P @ Am)
        if not np.all(np.isfinite(K)): raise ValueError
    except (ValueError, np.linalg.LinAlgError):
        P = QK.copy()
        for _ in range(500):
            K = -np.linalg.solve(RK + Bm.T @ P @ Bm, Bm.T @ P @ Am); P = QK + Am.T @ P @ (Am + Bm @ K)
    return K[0], P


def marges(eps, v, A=None, B=None):
    """La marge composée, pas à pas. Sans tube : les erreurs annoncées s'additionnent en boucle ouverte, puis s'intègrent en
    cap et en écart (personne ne corrige pendant 2,5 s). Avec le tube : l'écart au plan est corrigé par le correcteur K.
    L'écart au pas k vaut Σ_j Φ(k, j) w_j, où Φ est le produit des matrices en boucle fermée A_i + B_i K entre j et k, et
    w_j l'erreur du pas j, dans la boîte annoncée par les agents ; la borne prend la valeur absolue de chaque Φ(k, j) (les
    compensations à l'intérieur d'un produit restent). Le plan décalé d'un pas, plus ce correcteur, reste un candidat au
    pas suivant. Marges : sur l'écart à la voie, l'accélération latérale et l'angle (|K| · l'écart)."""
    T_ = len(eps)
    if not TUBE or A is None:
        Mvy = np.cumsum(eps[:, 0]); Mr = np.cumsum(eps[:, 1]); Mp = np.cumsum(Mr) * DT
        return np.cumsum(Mvy + v * Mp) * DT, eps[:, 0] / DT + v * Mr, np.zeros(T_), 0.
    K, _ = correcteur(A, B); Acl = A + B[:, :, None] * K[None, None, :]
    W_ = np.zeros((T_, 5)); W_[:, :3] = eps
    Mey, May, Mu = np.zeros(T_), np.zeros(T_), np.zeros(T_)
    # Phis[j] : la transition de l'erreur du pas j jusqu'au pas courant (après le pas k)
    # (calcul vectorisé : Phis[j] pour tous les j à la fois ; même calcul que la boucle sur j)
    Phis = np.zeros((0, 5, 5))
    for k in range(T_):
        W_k = W_[:len(Phis)]
        Mu[k] = float(np.sum(np.abs(np.einsum('i,jik->jk', K, Phis)) * W_k)) if len(Phis) else 0.
        avant = np.concatenate([Phis, np.zeros((1, 5, 5))])
        Phis = np.concatenate([np.einsum('ab,jbc->jac', Acl[k], Phis), np.eye(5)[None]])
        W_k = W_[:len(Phis)]
        Mey[k] = float(np.sum(np.abs(Phis[:, 3, :]) * W_k))
        c2 = np.array([1 / DT, v[k] / 2, 0., 0., 0.]); c1 = np.array([-1 / DT, v[k] / 2, 0., 0., 0.])   # ay = (vy' − vy)/DT + v (r + r')/2
        May[k] = float(np.sum(np.abs(np.einsum('a,jab->jb', c2, Phis) + np.einsum('a,jab->jb', c1, avant)) * W_k))
    return Mey, May, Mu, float(max(np.abs(np.linalg.eigvals(Acl[k])).max() for k in range(T_)))


def criticites(e):
    """Chaque critère dit à quel point il est mal servi, entre 0 et 1."""
    return dict(centrage=float(np.clip(abs(e['ey']) / YMAX, 0, 1)), confort=float(np.clip(max(abs(e['ay']) / ALAT, abs(e['j']) / SECOUSSE), 0, 1)),
                surete=float(np.clip(1 - e['jeu'] / YMAX, 0, 1)), connaissance=float(np.clip(1 - e['gamma'], 0, 1)))


class Conseil:
    def __init__(self, E, o, M, eps0):
        self.E, self.o, self.M, self.Rg, self.eps0 = E, o, M, carte(M.R), jnp.array(eps0)
        self.U = jnp.zeros(T); self.crit = dict(centrage=0., confort=0., surete=0., connaissance=1.)

    def contraintes(self, ey, ay, Mey, May, a, Gy, Ga):
        rows = []
        for k in range(T):
            rows.append((Gy[k], YMAX - ey[k] - a * Mey[k], 'voie', k)); rows.append((-Gy[k], YMAX + ey[k] - a * Mey[k], 'voie', k))
            rows.append((Ga[k], ALAT - ay[k] - a * May[k], 'lateral', k)); rows.append((-Ga[k], ALAT + ay[k] - a * May[k], 'lateral', k))
        return rows

    def __call__(self, avec_marge=True):
        M = self.M; E, o = self.E, self.o
        x0 = tuple(jnp.float64(x) for x in (M.vy, M.r, M.da, M.ey, M.epsi, M.s))
        U = jnp.clip(jnp.concatenate([self.U[1:], self.U[-1:]]), -DMAX, DMAX)
        if float(jnp.abs(U).max()) == 0.: U = U + M.da
        w = {k: POIDS[k] * (1 + 2 * self.crit.get(k if k != 'volant' else 'confort', 0.)) for k in POIDS}
        hist = list(M.ay_hist); statut = 'echec'; ek = None
        for it in range(N_SQP):
            ey, ep, ay, eps, g, v, Gy, Gp, Ga, Ak, Bk = [np.asarray(x) for x in lin(E, o, self.Rg, x0, U, self.eps0)]
            Mey, May, Mu, lam = marges(eps, v, Ak, Bk); Mey, May, Mu = Mey * avec_marge, May * avec_marge, Mu * avec_marge
            du = cp.Variable(T); Un = np.asarray(U) + du
            ayn = ay + Ga @ du; eyn = ey + Gy @ du
            # l'à-coup : moyenne sur 0,5 s (5 pas), les premiers pas avec l'historique mesuré
            ays = cp.hstack([np.array(hist[1:]), ayn]); sec = (ays[5:] - ays[:-5]) / .5
            cout = (w['centrage'] * cp.sum_squares(eyn) + w['confort'] * cp.sum_squares(ayn)
                    + w['volant'] * cp.sum_squares(cp.diff(cp.hstack([np.array([float(M.da)]), Un]))) + 2. * cp.square(ep[-1] + Gp[-1] @ du))
            base = [Un >= -DMAX, Un <= DMAX, cp.abs(du) <= RAYON, cp.abs(cp.diff(cp.hstack([np.array([float(M.da)]), Un]))) <= W.DRATE * DT * 1.5,
                    cp.abs(sec) <= SECOUSSE]
            r = None
            for a in ((1.,) + FRACTIONS if avec_marge else (0.,)):
                rows = self.contraintes(ey, ay, Mey, May, a, Gy, Ga)
                ek = cp.Variable(len(rows), nonneg=True) if a == 0. else None
                cons = base + [Un <= DMAX - a * Mu, Un >= -DMAX + a * Mu] + [gr @ du <= b - TOL[nom] + (ek[i] if a == 0. else 0.) for i, (gr, b, nom, _) in enumerate(rows)]
                pb = cp.Problem(cp.Minimize(cout + (1e3 * cp.sum(ek) if a == 0. else 0.)), cons)
                try: pb.solve(solver=cp.CLARABEL)
                except cp.SolverError: continue
                if pb.status in ('optimal', 'optimal_inaccurate'): r = (a, du.value, rows); break
            if r is None: statut = 'echec'; break
            a, d, rows = r; U = jnp.clip(U + jnp.array(d), -DMAX, DMAX)
            statut = 'garanti' if a == 1. and avec_marge else f'repli {a}'
            if a == 0. and avec_marge and float(np.sum(ek.value)) > 1e-2: statut = 'intenable'
        ey, ep, ay, eps, g, v, Gy, Gp, Ga, Ak, Bk = [np.asarray(x) for x in lin(E, o, self.Rg, x0, U, self.eps0)]
        Mey, May, Mu, lam = marges(eps, v, Ak, Bk); Mey, May, Mu = Mey * avec_marge, May * avec_marge, Mu * avec_marge
        rows = self.contraintes(ey, ay, Mey, May, 1., Gy, Ga); jeu = min([b for _, b, nom, _ in rows if nom == 'voie'] + [YMAX])
        if statut == 'garanti' and min(b for _, b, _, _ in rows) < -1e-3: statut = 'invérifié'
        self.U = U
        return np.asarray(U), dict(statut=statut, ey=ey, ay=ay, g=g, Mey=Mey, jeu=jeu, serrees=sorted({n for _, b, n, _ in rows if b < .1}))


def contrefactuel(M0, U, n=15):
    """Une copie du monde où personne ne reprend la main : on y joue le plan du système 1,5 s, et l'on dit s'il sort de la
    sûreté. Une demande de main est utile si oui, fausse alerte sinon."""
    M = copy.deepcopy(M0)
    for k in range(min(n, len(U))):
        M.step(float(U[k]))
        if M.violations(): return True
        if M.fini: break
    return False


def trajet(graine, E, o, eps0, mode='partage', apprend=True, rng=None, trace=False, tmax=400.):
    """mode : 'conducteur' (le conducteur seul ; les agents regardent) ou 'partage' (le système tient le volant tant qu'il
    sait, et rend la main sinon)."""
    rng = rng or np.random.default_rng(graine); M = W.Monde(graine); cond = W.Conducteur(rng)
    C = Conseil(E, o, M, eps0) if mode == 'partage' else None; rendu = 99
    J = dict(graine=graine, mode=mode, t=[], s=[], ey=[], epsi=[], v=[], da=[], ay=[], j=[], u=[], qui=[], statut=[], gamma=[], err=[], crit=[], viol=[], sorties=0)
    pj = jax.jit(lambda E, v, vy, r, da, dc: pas(E, o, v, vy, r, da, dc, jnp.array(eps0)))
    while not M.fini and M.t < tmax:
        ud = cond(M)          # le conducteur regarde la route et prépare son geste, qu'il ait la main ou non
        if C is not None:
            U, info = C()
            sait = info['statut'] not in ('echec', 'intenable') and float(info['g'][0]) >= .5
            reprend = sait and float(np.min(info['g'][:5])) >= .5 and rendu >= 20
            if sait and (not J['qui'] or J['qui'][-1] == 'systeme' or reprend): u, qui, rendu = float(U[0]), 'systeme', 0
            else: u, qui, rendu = ud, 'conducteur', rendu + 1
        else: u, qui, info = ud, 'conducteur', None
        demande = C is not None and qui == 'conducteur' and bool(J['qui']) and J['qui'][-1] == 'systeme'
        if demande: M0, Uc = copy.deepcopy(M), np.asarray(U)
        x = (M.v, M.vy, M.r, M.da)
        vy_p, r_p, da_p, eps_p, g_p = [np.asarray(z) for z in pj(E, *[jnp.float64(z) for z in x], jnp.float64(u))]
        if qui == 'systeme': cond.d = u   # le conducteur garde les mains sur le volant : il le sent tourner
        M.step(u)
        if apprend:
            y = jnp.array([M.vy - x[1], M.r - x[2], M.da - x[3]]) / EY
            E = K.apprend(E, o, entree(*[jnp.float64(z) for z in x], jnp.float64(u)), y)
            if C is not None: C.E = E
        viol = M.violations()
        if M.sortie(): viol = viol + ['sortie']; J['sorties'] += 1
        if demande: J.setdefault('demandes', []).append(dict(i=len(J['t']), utile=bool(contrefactuel(M0, Uc)), statut=info['statut']))
        crit = criticites(dict(ey=M.ey, ay=M.ay, j=M.secousse(), jeu=info['jeu'] if info else YMAX, gamma=float(g_p)))
        if C is not None: C.crit = crit
        for k, z in (('t', M.t), ('s', M.s), ('ey', M.ey), ('epsi', M.epsi), ('v', M.v), ('da', M.da), ('ay', M.ay), ('j', M.secousse()), ('u', u), ('qui', qui),
                     ('statut', info['statut'] if info else 'conducteur'), ('gamma', float(g_p)),
                     ('err', [abs(M.vy - float(vy_p)), abs(M.r - float(r_p)), abs(M.da - float(da_p))]), ('crit', crit), ('viol', viol)):
            J[k].append(z)
        if trace and info: J.setdefault('plan', []).append(dict(ey=info['ey'].round(3).tolist(), Mey=info['Mey'].round(3).tolist(), g=info['g'].round(2).tolist()))
    J['duree'] = M.t; J['distance'] = M.s
    return E, J


def bilan_demandes(J):
    D = J.get('demandes', []); manquees = sum(1 for i, v in enumerate(J['viol']) if v and J['qui'][i] == 'systeme')
    return dict(demandes=len(D), utiles=sum(d['utile'] for d in D), fausses=sum(not d['utile'] for d in D), manquees=manquees)


def chiffres(J):
    n = len(J['t']); ey = np.abs(J['ey']); ay = np.abs(J['ay']); j = np.abs(J['j'])
    par = lambda nom, qui=None: sum(nom in v for i, v in enumerate(J['viol']) if qui is None or J['qui'][i] == qui)
    return dict(duree=J['duree'], distance=J['distance'], systeme=sum(q == 'systeme' for q in J['qui']) / n,
                garantis=J['statut'].count('garanti') / n, hors_surete=sum(bool(v) for v in J['viol']),
                hors_surete_systeme=sum(bool(v) for i, v in enumerate(J['viol']) if J['qui'][i] == 'systeme'),
                hors_voie=par('voie'), lateral=par('latéral'), sorties=J['sorties'], hors_voie_systeme=par('voie', 'systeme'),
                ey_moy=float(ey.mean()), ey_max=float(ey.max()), ay_max=float(ay.max()), secousses=int((j > SECOUSSE).sum()),
                gamma=float(np.mean(J['gamma'])), **bilan_demandes(J))


def resume(J):
    c = chiffres(J)
    return (f"{J['mode']:10s} route {J['graine']:3d} | {c['distance']:5.0f} m en {c['duree']:4.0f} s | système {c['systeme']:4.0%} "
            f"(demandes {c['demandes']} : {c['utiles']} utiles, {c['fausses']} fausses ; {c['manquees']} pas manqués) | garantis {c['garantis']:4.0%} | γ {c['gamma']:.2f} | "
            f"hors sûreté {c['hors_surete']} (voie {c['hors_voie']}, latéral {c['lateral']}, sorties {c['sorties']}) | |écart| moy {c['ey_moy']:.2f} max {c['ey_max']:.2f} | "
            f"|ay| max {c['ay_max']:.2f} | à-coups > 5 : {c['secousses']}")


def eps_a_priori(journaux):
    """L'erreur de l'a priori « rien ne bouge » : le quantile 95 % de |Δvy|, |Δr|, |Δangle| d'un pas, vus en démonstration."""
    D = []
    for J in journaux:
        D.append(np.array(J['err']))   # en démonstration, l'a priori prédit 0 : l'erreur, c'est le pas lui-même (si agents vides)
    D = np.concatenate(D); return (np.quantile(D, .95, axis=0) / np.asarray(EY)).tolist()


if __name__ == '__main__':
    quoi = sys.argv[1]; G = int(os.environ.get('GRAINE', 0)); NOM = os.environ.get('NOM', '')
    fm = os.path.join(DONNEES, f'volant-modele-{G}{NOM}.npz'); fj = os.path.join(DONNEES, f'volant-apprentissage-{G}{NOM}.json')
    if quoi == 'apprend':
        E, o = nouveau(); rng = np.random.default_rng(G); journaux = []; t0 = time.time(); demos = int(os.environ.get('DEMOS', 5))
        routes = [1000 * (G + 1) + i for i in range(demos + int(os.environ.get('PARTAGES', 10)))]
        E_vide = E
        for i, r in enumerate(routes):
            mode = 'conducteur' if i < demos else 'partage'
            eps0 = json.load(open(fj))['eps_a_priori'] if i >= demos else [1., 1., 1.]
            if mode == 'conducteur':
                _, Jv = trajet(r, E_vide, o, eps0, 'conducteur', apprend=False, rng=np.random.default_rng(r))   # l'a priori seul : son erreur
                E, J = trajet(r, E, o, eps0, 'conducteur', rng=np.random.default_rng(r)); J['err0'] = Jv['err']
            else: E, J = trajet(r, E, o, eps0, 'partage', rng=np.random.default_rng(r))
            journaux.append(J)
            np.savez(fm, **{k: np.asarray(x) for k, x in E.items()})
            demo = [dict(err=j['err0']) for j in journaux if 'err0' in j]
            json.dump(dict(eps_a_priori=eps_a_priori(demo), journaux=[resume(j) for j in journaux]), open(fj, 'w'))
            print(f'{i:2d}', resume(J), f'agents {K.nb(E)} {time.time() - t0:.0f}s', flush=True)
    if quoi == 'mesure':   # une seule fois, sur des routes réservées : le conducteur seul, puis le partage (les agents apprennent en route)
        E0, o = nouveau(); z = np.load(fm); E0 = {k: jnp.array(z[k]) if k in z else E0[k] for k in E0}
        eps0 = json.load(open(fj))['eps_a_priori']; R = []
        for r in [int(x) for x in os.environ['ROUTES'].split(',')]:
            _, Jc = trajet(r, E0, o, eps0, 'conducteur', apprend=False, rng=np.random.default_rng(r))
            E, Jp = trajet(r, E0, o, eps0, 'partage', apprend=True, rng=np.random.default_rng(r))
            print(resume(Jc), flush=True); print(resume(Jp), flush=True)
            R.append(dict(route=r, conducteur=chiffres(Jc), partage=chiffres(Jp)))
        json.dump(R, open(os.path.join(DONNEES, f'volant-mesure-{G}{NOM}{os.environ.get("ETIQUETTE", "")}.json'), 'w'), indent=1)
