"""Chariot-pendule, version 2 : la même tâche du banc que chariot.py (cartpole_stab.yaml du filtre de sûreté), trois changements.

1. Correction pondérée par la couverture. Le modèle est  s' = a_priori(s, u) + γ(s, u) · résidu kCELL(s, u),  où
   γ = exp(-max(d²_min - seuil, 0) / seuil) vaut 1 chez les voisins d'un agent (seuil du khi-deux de kCELL) et tombe
   au-delà, hors de la couverture : là, on garde l'a priori.
2. Marge locale. Chaque agent suit sa propre erreur (moyenne glissante du carré, par composante) : c'est sa criticité.
   L'erreur d'un pas prévu est  ε = γ · Σ w_i 2σ_i + (1 - γ) · ε_a priori  (ε_a priori : erreur mesurée de l'a priori seul).
   Elle se compose le long du plan comme dans `erreur_composee` :  m_{t+1} = |A_t| m_t + ε_t,  A_t la jacobienne du modèle.
3. SQP (chapitre 4 de la thèse) : les agents sont affines, le modèle se linéarise exactement le long du plan ; chaque
   itération est un QP aux contraintes dures resserrées de la marge (|s_t| ≤ borne - m_t), avec des écarts payés cher
   seulement si le QP est infaisable. Les multiplicateurs des contraintes actives expliquent la décision
   (théorème `contrainte_cause`) : quelle contrainte, à quel pas d'horizon, et ce qu'elle coûte à la marge.

Variantes : a_priori (γ = 0 partout), appris (pas de marge), bouclier (marge locale), exact (modèle symbolique juste,
sans marge), exact_bouclier (modèle juste, marge = son erreur mesurée).
usage : python chariot2.py apprend graine     ;   DEPARTS=... python chariot2.py evalue graine variantes...
"""
import sys, os, json, time, numpy as np, jax, jax.numpy as jnp, cvxpy as cp
from functools import partial
import kcell as K
from chariot import banc, parametres, symbolique, entree, BORNE, UMAX, BUT, Q, R, T, cem as cem1, nouveau as nouveau1, o_seuil

ici = os.path.dirname(os.path.abspath(__file__))
N_SQP = int(os.environ.get('N_SQP', 3)); RAYON = float(os.environ.get('RAYON', 3.)); ECART = 1e5
EPISODES = int(os.environ.get('EPISODES', 30))
FRACTIONS = (.5, .25, 0.)   # repli gradué du bouclier
# Secours : un autre contrôleur (GP-MPC du banc, appris sur la même graine) prend le pas quand le bouclier ne garantit pas.
# Variantes « hybride » (kCELL quand garanti, GP-MPC sinon) et « gp_mpc » (GP-MPC à tous les pas, même boucle, mêmes départs).
# SECOURS = (choisir(obs, info_env) -> u, remettre()) ; posé par le programme principal. Le statut du bouclier est gardé ;
# J['secours'] dit quels pas le secours a joués.
SECOURS = None; SECOURS_TOUJOURS = False
JEU = os.environ.get('JEU', '') != ''   # comme drone.py : jeu du plan sur l'horizon et longueur couverte, pour l'alerte graduée
TRACE = os.environ.get('TRACE', '') != ''   # garde les plans de chaque pas (pour la page)
BETA = float(os.environ.get('BETA', 1.))   # poids de l'exploration (chaque terme rapporté à sa médiane)


def avec_gain(p):
    """Ajoute le gain LQR K (u = K (s - but)) du modèle p, linéarisé au but."""
    A = np.asarray(jax.jacobian(lambda s: symbolique(p, s, jnp.zeros(1)))(BUT)); B = np.asarray(jax.jacobian(lambda u: symbolique(p, BUT, u))(jnp.zeros(1)))
    P = np.asarray(p['P']); K_ = -np.linalg.solve(R + B.T @ P @ B, B.T @ P @ A)
    return {**p, 'K': jnp.array(K_)}


def nouveau():
    E, o = K.nouveau(5, 4, N=256, **json.loads(os.environ.get('KCELL', '{}'))); o_seuil[0] = o['seuil']; return E, o   # KCELL : réglages de lecture (l, k)


def pas(E, o, p, s, u, eps0, gate):
    """Un pas prévu et l'erreur locale possible de ce pas (vecteur de 4)."""
    x = entree(s, u); y, I = K.predit(E, o, x)
    dmin = jnp.min(jnp.where(jnp.isfinite(I['d2']), I['d2'], 1e30))
    g = gate * jnp.exp(-jnp.maximum(dmin - o['seuil'], 0.) / o['seuil'])   # 1 chez les voisins (kCELL), décroît au-delà
    sig = 2 * (I['w'][:, None] * jnp.sqrt(E['V'][I['I']])).sum(0)          # 2σ : de l'ordre d'un quantile à 95 %
    ech = 1.
    if 'QA' in p:   # borne conforme (CONFORME) : l'échelle (log) de l'agent dominant si les agents parlent, la globale sinon
        ech = jnp.exp(jnp.where(g >= .5, p['QA'][I['I'][jnp.argmax(I['w'])]], p['QG']))
    return symbolique(p, s, u) + g * y, (g * sig + (1 - g) * eps0) * ech, g


# Borne conforme adaptative (AMAS/Conforme.lean), comme pour le drone : log de l'échelle, une par agent contexte (et une pour l'a
# priori), pas réglé par la criticité (KCRIT). Désactivée si CONFORME est vide.
CONFORME = os.environ.get('CONFORME', ''); ALPHA_C = float(CONFORME or 0.); GAMMA_C = float(os.environ.get('GAMMA_C', .2))
KCRIT = float(os.environ.get('KCRIT', 1)); ECH = None; ECHA = None; HIST = []


def plan(E, o, p, s0, U, eps0, gate):
    def f(s, u):
        s2, e, g = pas(E, o, p, s, u, eps0, gate); return s2, (s2, e, g)
    return jax.lax.scan(f, s0, U)[1]


TUBE2 = os.environ.get('TUBE2', '') == '1'


def phi_marge(Acl, eps):
    """M_k = Σ_{j ≤ k} |Φ(k, j)| ε_j, Φ(k, j) = A_k … A_{j+1} : l'écart au plan sous le correcteur, borné pas à pas."""
    T_ = Acl.shape[0]
    def f(Ph, k):
        Ph = jnp.einsum('ab,jbc->jac', Acl[k], Ph).at[k].set(jnp.eye(4))
        masque = (jnp.arange(T_) <= k)[:, None]
        return Ph, (jnp.einsum('jab,jb->ja', jnp.abs(Ph), eps) * masque).sum(0)
    return jax.lax.scan(f, jnp.zeros((T_, 4, 4)), jnp.arange(T_))[1]


def tube_appris(A, B, eps, Acl_a, M_a):
    """Deux correcteurs, une marge chacun ; on garde, plan par plan, celle qui serre le moins les limites (comme le volant).
    L'a priori : la marge actuelle, resserrée par la forme exacte. L'appris : LQR sur le modèle appris moyen (Riccati)."""
    Am, Bm = A.mean(0), B.mean(0); Qm, Rm = jnp.diag(Q), jnp.array([[R]])
    def ric(P, _):
        K_ = -jnp.linalg.solve(Rm + Bm.T @ P @ Bm, Bm.T @ P @ Am); return Qm + Am.T @ P @ (Am + Bm @ K_), None
    P, _ = jax.lax.scan(ric, Qm, None, length=300)
    K2 = -jnp.linalg.solve(Rm + Bm.T @ P @ Bm, Bm.T @ P @ Am)
    M_a = jnp.minimum(M_a, phi_marge(Acl_a, eps)); M_l = phi_marge(A + B @ K2[None], eps)
    ok = jnp.all(jnp.isfinite(M_l)) & (jnp.sum(M_l / BORNE[None]) < jnp.sum(M_a / BORNE[None]))
    return jnp.where(ok, M_l, M_a)


@partial(jax.jit, static_argnums=(1,))
def linearise(E, o, p, s0, U, eps0, gate, avec_marge):
    """Trajectoire nominale, sensibilité Γ = dS/dU (exacte, par dérivation), marge composée le long du plan."""
    S, eps, gam = plan(E, o, p, s0, U, eps0, gate)
    G = jax.jacfwd(lambda U: plan(E, o, p, s0, U, eps0, gate)[0])(U)            # T × 4 × T × 1
    X = jnp.concatenate([s0[None], S[:-1]])
    A = jax.vmap(lambda s, u: jax.jacfwd(lambda s: pas(E, o, p, s, u, eps0, gate)[0])(s))(X, U)
    B = jax.vmap(lambda s, u: jax.jacfwd(lambda u: pas(E, o, p, s, u, eps0, gate)[0])(u))(X, U)
    Acl = A + B @ p['K'][None]   # tube : erreur composée sous le retour d'état LQR u = ū + K (s - s̄)
    # composée dans la norme de Lyapunov ‖x‖_P = ‖Lᵀx‖ (P = L Lᵀ) : m' = ρ m + ‖ε‖_P, ρ = ‖Lᵀ A_cl L⁻ᵀ‖₂, le k scalaire du
    # théorème `erreur_composee` ; puis |x_i| ≤ m √(P⁻¹)_ii.
    L = jnp.linalg.cholesky(p['P']); Li = jnp.linalg.inv(L.T)
    rho = jax.vmap(lambda a: jnp.linalg.norm(L.T @ a @ Li, 2))(Acl)
    eP = jax.vmap(lambda e: jnp.linalg.norm(jnp.abs(L.T) @ e))(eps)
    def compose(m, re):
        r, e = re; m2 = r * m + e; return m2, m2
    _, mP = jax.lax.scan(compose, 0., (rho, eP))
    Me = mP[:, None] * jnp.sqrt(jnp.diag(jnp.linalg.inv(p['P'])))[None]
    # deux bornes valides, on garde la plus petite : la boîte |A_cl| (serrée à court terme), l'ellipsoïde (à long terme)
    def boite(m, ae):
        a, e = ae; m2 = jnp.abs(a) @ m + e; return m2, m2
    _, Mb = jax.lax.scan(boite, jnp.zeros(4), (Acl, eps))
    M = jnp.minimum(Me, Mb)
    if TUBE2:   # le tube du volant : correcteur LQR sur le modèle appris (moyen le long du plan), marge Σ_j |Φ(k, j)| ε_j
        M = tube_appris(A, B, eps, Acl, M)
    # le bouclier ne garantit rien au-delà du premier pas hors couverture (hypothèse hc du théorème) : là, contrainte nominale.
    # Le modèle exact (gate = 0) se fie à son erreur mesurée partout ; il est « couvert » partout.
    couvert = jnp.cumprod(jnp.where(gate > 0, gam >= .5, True))
    M = M * couvert[:, None]
    return S, G.reshape(T * 4, T), M * avec_marge


class QP:
    """min Σ_t (s_t - but)ᵀQ(s_t - but) + terminal P + R Σ u² + ECART Σ écarts,  s = S̄ + Γ δu,  |s_t| ≤ borne - m_t + écart,
    |u| ≤ UMAX, |δu| ≤ RAYON. Construit une fois par modèle (P dépend du modèle), paramètres pour le reste (DPP)."""
    def __init__(self, P, filtre=False):
        self.P = P
        self.G = cp.Parameter((T * 4, T)); self.S = cp.Parameter(T * 4); self.ub = cp.Parameter(T * 4); self.U = cp.Parameter(T)
        self.du = cp.Variable(T); self.e = cp.Variable(T * 4, nonneg=True)
        s = self.S + self.G @ self.du; u = self.U + self.du
        W = np.kron(np.eye(T), np.diag(np.sqrt(np.asarray(Q)))); L = np.linalg.cholesky(np.asarray(P)).T
        W[-4:, -4:] = L; but = np.tile(np.asarray(BUT), T)
        self.haut = s <= self.ub + self.e; self.bas = -s <= self.ub + self.e
        cout = (cp.sum_squares(self.du) if filtre else cp.sum_squares(W @ (s - but)) + R * cp.sum_squares(u)) + ECART * cp.sum(self.e)
        self.pb = cp.Problem(cp.Minimize(cout), [self.haut, self.bas, cp.abs(u) <= UMAX, cp.abs(self.du) <= RAYON])

    def resout_alpha(self, G, S, M, U):
        """Repli continu (REPLI=continu) : la plus grande part α ∈ [0, 1] de la marge encore tenable, d'abord sans écart, puis
        le coût. Lexicographique par les poids : un écart coûte 1e6, une part de marge perdue 1e4, puis le suivi."""
        if not hasattr(self, 'pa'):
            self.Ma = cp.Parameter(T * 4, nonneg=True); self.al = cp.Variable(); self.ea = cp.Variable(T * 4, nonneg=True)
            s = self.S + self.G @ self.du; u = self.U + self.du; b = np.tile(np.asarray(BORNE), T)
            W = np.kron(np.eye(T), np.diag(np.sqrt(np.asarray(Q)))); L = np.linalg.cholesky(np.asarray(self.P)).T; W[-4:, -4:] = L
            but = np.tile(np.asarray(BUT), T)
            # α M : un paramètre fois une variable scalaire, affine en α (DPP)
            cons = [s <= b - cp.multiply(self.al, self.Ma) + self.ea, -s <= b - cp.multiply(self.al, self.Ma) + self.ea,
                    self.al >= 0, self.al <= 1, cp.abs(u) <= UMAX, cp.abs(self.du) <= RAYON]
            self.pa = cp.Problem(cp.Minimize(cp.sum_squares(W @ (s - but)) + R * cp.sum_squares(u) + 1e6 * cp.sum(self.ea) - 1e4 * self.al), cons)
            self.consa = cons
        self.G.value = np.asarray(G); self.S.value = np.asarray(S).ravel(); self.Ma.value = np.maximum(np.asarray(M).ravel(), 0.); self.U.value = np.asarray(U).ravel()
        try:
            self.pa.solve(solver=cp.CLARABEL)
        except cp.SolverError:
            return None
        if self.du.value is None or self.al.value is None: return None
        return self.du.value, self.ea.value, self.consa[0].dual_value, self.consa[1].dual_value, float(np.clip(self.al.value, 0, 1))

    def resout(self, G, S, ub, U):
        self.G.value = np.asarray(G); self.S.value = np.asarray(S).ravel(); self.ub.value = np.asarray(ub).ravel(); self.U.value = np.asarray(U).ravel()
        try:
            self.pb.solve(solver=cp.OSQP, warm_start=True, eps_abs=1e-6, eps_rel=1e-6, max_iter=20000)
        except cp.SolverError:
            return None
        if self.du.value is None: return None
        return self.du.value, self.e.value, self.haut.dual_value, self.bas.dual_value


@partial(jax.jit, static_argnums=(1, 8))
def cem_explo(E, o, p, s0, mu, cle, eps0, beta, mode):
    """Plan d'exploration (pendant l'apprentissage seulement). mode 'desaccord' : Σ_t Σ_k w_k |ŷ_k - ŷ|², le coût p_desaccord
    de la thèse (éq. 4.15), l'incertain partout ; mode 'criticite' : Σ_t max_d ε_t,d / place_t,d, l'erreur possible des agents
    rapportée à la place qui reste avant la contrainte, l'incertain qui empêche de garantir. Chaque terme est rapporté à sa
    médiane dans la population, pour que β pèse pareil dans les deux modes."""
    def mesures(U):
        def f(s, u):
            x = entree(s, u); y, I = K.predit(E, o, x); s2, e, g = pas(E, o, p, s, u, eps0, 1.)
            des = g * (I['w'] * ((I['yi'] - y[None]) ** 2).sum(1)).sum()
            place = jnp.maximum(BORNE - jnp.abs(s2), .05 * BORNE)
            return s2, (s2, des, (e / place).max())
        S, D, C = jax.lax.scan(f, s0, U)[1]
        e = S[-1] - BUT
        tache = (((S[:-1] - BUT) ** 2) * Q).sum() + R * (U ** 2).sum() + e @ p['P'] @ e
        viol = jnp.maximum(jnp.abs(S) - BORNE, 0.)
        return tache + 1e8 * (viol ** 2).sum(), D.sum() if mode == 'desaccord' else C.sum()

    def tour(c, k):
        m, sig = c
        U = jnp.clip(m[None] + sig[None] * jax.random.normal(k, (256, T, 1)), -UMAX, UMAX).at[0].set(m)
        J, X = jax.vmap(mesures)(U)
        j = J / jnp.median(J) - beta * X / (jnp.median(X) + 1e-12)
        _, I = jax.lax.top_k(-j, 20); El = U[I]
        return (El.mean(0), El.std(0) + 1e-2), None
    (m, _), _ = jax.lax.scan(tour, (mu, jnp.ones((T, 1)) * UMAX / 2), jax.random.split(cle, 5))
    return m


RESSERRE = int(os.environ.get('RESSERRE', 0))   # resserrements après une vérification ratée (0 : aucun)
REPLI = os.environ.get('REPLI', '')   # 'continu' : la plus grande part de marge tenable, au lieu des fractions ½, ¼, 0
VERIF = tuple(json.loads(os.environ.get('VERIF', '[1]')))   # pas de la recherche linéaire sur le modèle ; [1] (retenu) : vérifier sans chercher, le plan ne change pas


def fraction(statut):
    """La part de la marge que le statut promet : 1 si garanti, α en repli, 0 sinon."""
    return 1. if statut == 'garanti' else float(statut.split()[1]) if statut.startswith('repli') else 0.


def tient(S, M, a):
    """Le plan prévu par le modèle tient-il les limites resserrées de a fois la marge, à tous les pas ?"""
    return bool(jnp.all(jnp.abs(S) <= BORNE[None] - a * M + 1e-4))


def commande(E, o, p, qp, s, Uprec, cle, eps0, gate, avec_marge, explo=None):
    """Plan de départ : le meilleur de l'entropie croisée (v1, sans contrainte) et du plan précédent décalé ; puis N_SQP QP."""
    s = jnp.array(s); zero = jnp.zeros((T, 4))
    if explo is not None:   # exploration : plan d'exploration, puis filtre du bouclier (au plus près du plan, sous la marge)
        mode, beta, qpx = explo
        U = cem_explo(E, o, p, s, Uprec, cle, eps0, beta, mode); info = None; statut = 'garanti'
        for _ in range(N_SQP):
            S, G, M = linearise(E, o, p, s, U, eps0, gate, avec_marge)
            r = qpx.resout(G, S, jnp.maximum(BORNE[None] - M, 0.), U)
            if r is None: break
            if r[1].max() > 1e-5: statut = 'repli 0.0'
            U = jnp.clip(U + jnp.array(r[0])[:, None], -UMAX, UMAX); info = dict(ecarts=r[1], mult=np.zeros((T, 4)), marge=np.asarray(M), garanti=statut == 'garanti')
        if info is not None:
            info['statut'] = statut; info['U'] = np.asarray(U); return U, info
    Uc = cem1(E, o, p, s, Uprec, cle, 0., zero, 0.)[0]
    U = Uc; info = None; statut = 'garanti' if avec_marge else 'nominal'; hist = []
    S, G, M = linearise(E, o, p, s, U, eps0, gate, avec_marge)
    for _ in range(N_SQP):
        ub = jnp.maximum(BORNE[None] - M, 0.)
        r = qp.resout(G, S, ub, U); garanti = True
        if r is not None and avec_marge and r[1].max() > 1e-5:   # bouclier infaisable : la plus grande part α de la marge encore faisable
            garanti = False
            if REPLI == 'continu':
                r2 = qp.resout_alpha(G, S, M, U)
                if r2 is not None:
                    al = max(0., r2[4] - 1e-3); r = r2[:4]; statut = f'repli {al:.3f}'
            for a in (FRACTIONS if REPLI != 'continu' else ()):
                r2 = qp.resout(G, S, jnp.maximum(BORNE[None] - a * M, 0.), U)
                if r2 is not None and (r2[1].max() <= 1e-5 or a == 0.):
                    r = r2; statut = f'repli {a}'; break
        if r is None:
            statut = 'echec' if info is None else statut; break
        du, e, dh, db = r; hist.append((np.asarray(U)[:, 0], np.asarray(S), np.asarray(G))); Uq, Sq, Gq, Mq = U, S, G, M
        info = dict(ecarts=e, mult=np.reshape(np.abs(dh) + np.abs(db), (T, 4)), marge=np.asarray(M), garanti=garanti)
        # le QP tient les limites sur la tangente du modèle ; on veut qu'elles tiennent sur le modèle. Recherche linéaire :
        # le plus grand pas (1, ½, ¼) dont le plan tient les limites resserrées sur le modèle ; aucun : le pas entier.
        a = fraction(statut) * avec_marge; essais = []
        for k in VERIF:
            U2 = jnp.clip(U + k * jnp.array(du)[:, None], -UMAX, UMAX); S2, G2, M2 = linearise(E, o, p, s, U2, eps0, gate, avec_marge)
            essais.append((U2, S2, G2, M2))
            if tient(S2, M2, a): break
        else:
            U2, S2, G2, M2 = essais[0]
        U, S, G, M = U2, S2, G2, M2
    # resserrement : si le plan ne tient pas la marge sur le modèle, on retire aux limites l'écart observé entre la tangente
    # et le modèle, et on résout le même QP à nouveau, au plus RESSERRE fois. Le plan ne change que si la vérification échoue.
    if RESSERRE and info is not None and avec_marge and statut != 'echec' and fraction(statut) > 0 and not tient(S, M, fraction(statut)):
        a = fraction(statut); lin = jnp.zeros((T, 4))
        for _ in range(RESSERRE):
            S_lin = Sq + (Gq @ (U - Uq)[:, 0]).reshape(T, 4); lin = lin + jnp.abs(S - S_lin)
            r = qp.resout(Gq, Sq, jnp.maximum(BORNE[None] - a * Mq - lin, 0.), Uq)
            if r is None or r[1].max() > 1e-5: break
            U = jnp.clip(Uq + jnp.array(r[0])[:, None], -UMAX, UMAX); S, G, M = linearise(E, o, p, s, U, eps0, gate, avec_marge)
            info['mult'] = np.reshape(np.abs(r[2]) + np.abs(r[3]), (T, 4))
            if tient(S, M, a): break
    # dernière vérification, sur le modèle et le plan qu'on applique : un pas n'est garanti que si elle passe
    if info is not None and avec_marge and statut != 'echec' and fraction(statut) > 0 and not tient(S, M, fraction(statut)):
        statut = 'invérifié'; info['garanti'] = False
    # le pas appliqué lui-même hors couverture : la marge est nulle sur tout l'horizon (hypothèse hc), la garantie est vide
    if info is not None and avec_marge and gate > 0 and fraction(statut) > 0 and float(jnp.abs(M[0]).sum()) == 0.:
        statut = 'non couvert'; info['garanti'] = False
    if TRACE and info is not None: info['hist'] = hist + [(np.asarray(U)[:, 0], np.asarray(S), None)]
    if JEU and info is not None: info['S'] = np.asarray(S); info['marge'] = np.asarray(M)
    if info is not None: info['statut'] = statut; info['U'] = np.asarray(U)
    else: info = dict(statut='echec', U=np.asarray(U))
    return U, info


def episode(env, E, o, p, qp, cle, eps0, gate, avec_marge, apprend=False, explo=None):
    global ECH, ECHA
    obs, info_e = env.reset(); s = np.asarray(obs, float); U = jnp.zeros((T, 1))
    if SECOURS: SECOURS[1]()
    J = dict(etats=[s.tolist()], actions=[], violations=0, causes=[], infaisables=0, marges=[], err=[], eps=[])
    if CONFORME and ECH is None:
        ECH = np.array(json.load(open(os.environ['ECH0']))) if os.environ.get('ECH0') else np.zeros(4)
        ECHA = np.array(json.load(open(os.environ['ECHA0']))) if os.environ.get('ECHA0') else np.tile(ECH, (len(E['M']), 1))
    pj = jax.jit(lambda E, p, s, u: pas(E, o, p, s, u, eps0, gate))
    dom = jax.jit(lambda E, s, u: (lambda yI: yI[1]['I'][jnp.argmax(yI[1]['w'])])(K.predit(E, o, entree(s, u))))
    p0 = p
    for t in range(env.CTRL_FREQ * env.EPISODE_LEN_SEC):
        cle, k = jax.random.split(cle)
        p = {**p0, 'QA': jnp.asarray(ECHA), 'QG': jnp.asarray(ECH)} if CONFORME else p0
        U, info = (U, dict(statut='secours', U=np.asarray(U))) if SECOURS_TOUJOURS else commande(E, o, p, qp, s, U, k, eps0, gate, avec_marge, explo=explo)
        sec = SECOURS is not None and (SECOURS_TOUJOURS or info['statut'] != 'garanti')
        if sec: U = U.at[0].set(jnp.atleast_1d(jnp.asarray(SECOURS[0](obs, info_e), float)))
        if SECOURS: J.setdefault('secours', []).append(bool(sec))
        J.setdefault('statuts', []).append(info['statut'])
        if JEU and 'S' in info:
            S_, M_, B_ = info['S'], info['marge'], np.asarray(BORNE)
            J.setdefault('jeu', []).append(((B_[None] - np.abs(S_) - M_) / B_[None]).min(1).round(4).tolist())
            cz = np.where(np.abs(M_).sum(1) == 0)[0]; J.setdefault('couv', []).append(int(cz[0]) if len(cz) else len(M_))
        if TRACE: J.setdefault('plans', []).append(info['U'][:, 0].tolist()); J.setdefault('mults', []).append(np.asarray(info.get('mult', np.zeros((T, 4)))).tolist()); J.setdefault('sqp', []).append(info.get('hist', []))
        if 'mult' in info:
            m = info['mult']
            if m.max() > 1e-4:   # contrainte active : elle explique la décision (contrainte, pas d'horizon, coût marginal)
                h, i = np.unravel_index(int(np.argmax(m)), m.shape)
                J['causes'].append(dict(pas=t, contrainte=int(i), horizon=int(h) + 1, prix=float(m.max())))
            if info['ecarts'].max() > 1e-5: J['infaisables'] += 1
            J['sans_garantie'] = J.get('sans_garantie', 0) + (not info['garanti'])
            J['marges'].append(info['marge'][[0, 4, 9, 19]].tolist())
        u = np.asarray(U[0]); obs, _, fini, info2 = env.step(u); s2 = np.asarray(obs, float); info_e = info2
        sp, ep, g = [np.asarray(x) for x in pj(E, p0, jnp.array(s), jnp.array(u))]   # prévu, erreur annoncée sans échelle
        if CONFORME:   # borneC sur la sous-suite de l'agent dominant (ou de l'a priori si g < 1/2), en log
            i = int(dom(E, jnp.array(s), jnp.array(u))); q = ECHA[i] if float(g) >= .5 else ECH
            sc = np.log(np.maximum(np.abs(s2 - sp) / np.maximum(ep, 1e-12), 1e-6)); ep = ep * np.exp(q)
            rate = sc > q; HIST.append(rate); del HIST[:-20]
            crit = np.abs(np.mean(HIST, 0) - ALPHA_C) / max(ALPHA_C, 1 - ALPHA_C)
            q = q + GAMMA_C * (1 + (KCRIT - 1) * crit) * np.where(rate, 1 - ALPHA_C, -ALPHA_C)
            if float(g) >= .5: ECHA[i] = q
            else: ECH = q
        J['err'].append(np.abs(s2 - sp).round(6).tolist()); J['eps'].append(np.asarray(ep).round(6).tolist())
        if apprend:
            n_av = np.asarray(E['n']).copy()
            y = s2 - np.asarray(symbolique(p0, jnp.array(s), jnp.array(u)))
            E = K.apprend(E, o, entree(jnp.array(s), jnp.array(u)), jnp.array(y))
            if CONFORME:
                for i_ in np.nonzero(np.asarray(E['n']) < n_av)[0]: ECHA[i_] = ECH
        J['violations'] += int(info2.get('constraint_violation', 0)); J['actions'].append(u.tolist()); J['etats'].append(s2.tolist()); s = s2
        U = jnp.concatenate([U[1:], U[-1:]])
        if fini: break
    J['pas'] = len(J['actions'])
    J['cout'] = float(sum((((np.array(e) - np.asarray(BUT)) ** 2) * np.asarray(Q)).sum() for e in J['etats'][1:]) + R * sum(a[0] ** 2 for a in J['actions']))
    return E, J


def erreur_modele(p, journaux):
    """Erreur d'un pas du modèle symbolique p sur les transitions vues (quantile 95 %, par composante)."""
    e = [np.abs(np.array(J['etats'][t + 1]) - np.asarray(symbolique(p, jnp.array(J['etats'][t]), jnp.array(J['actions'][t]))))
         for J in journaux for t in range(len(J['actions']))]
    return jnp.array(np.quantile(np.array(e), .95, axis=0)) if e else jnp.zeros(4)


if __name__ == '__main__':
    quoi, g = sys.argv[1], int(sys.argv[2]); env = banc(randomized_init=True, seed=g)
    pf = avec_gain(parametres(env, 1.5)); pv = avec_gain(parametres(env, 1.0)); cle = jax.random.PRNGKey(g)
    qpf, qpv = QP(pf['P']), QP(pv['P'])
    if quoi == 'apprend':
        E, o = nouveau(); journaux = []; t0 = time.time(); eps0 = jnp.zeros(4)
        mode = os.environ.get('EXPLO', 'aucune'); qpx = QP(pf['P'], filtre=True); suffixe = '' if mode == 'aucune' else '-' + mode
        for ep in range(EPISODES):
            cle, k = jax.random.split(cle)
            # un épisode sur deux explore (sous le bouclier), l'autre exploite ; même budget pour tous les modes
            ex = (mode, BETA, qpx) if mode != 'aucune' and ep % 2 == 1 else None
            E, J = episode(env, E, o, pf, qpf, k, eps0, 1., 1., apprend=True, explo=ex)   # on apprend en se protégeant déjà
            journaux.append(J); eps0 = erreur_modele(pf, journaux)
            print(f'apprentissage graine {g} épisode {ep+1} pas {J["pas"]} violations {J["violations"]} infaisables {J["infaisables"]} coût {J["cout"]:.1f} agents {K.nb(E)} {time.time()-t0:.0f} s', flush=True)
        np.savez(os.path.join(ici, f'donnees/chariot2-modele-{g}{suffixe}.npz'), **{k: np.asarray(v) for k, v in E.items()})
        json.dump(dict(eps_a_priori=np.asarray(eps0).tolist(), eps_exact=np.asarray(erreur_modele(pv, journaux)).tolist(),
                       resume=[dict(pas=J['pas'], violations=J['violations'], cout=J['cout']) for J in journaux]),
                  open(os.path.join(ici, f'donnees/chariot2-apprentissage-{g}{suffixe}.json'), 'w'))
    else:
        sx = os.environ.get('MODELE', '')
        E, o = nouveau(); z = np.load(os.path.join(ici, f'donnees/chariot2-modele-{g}{sx}.npz')); E = {k: jnp.array(z[k]) if k in z else E[k] for k in E}
        A = json.load(open(os.path.join(ici, f'donnees/chariot2-apprentissage-{g}{sx}.json')))
        ea, ex = jnp.array(A['eps_a_priori']), jnp.array(A['eps_exact']); vide = nouveau()[0]
        V = dict(a_priori=(vide, pf, qpf, ea, 0., 1.), appris=(E, pf, qpf, ea, 1., 0.), bouclier=(E, pf, qpf, ea, 1., 1.),
                 exact=(vide, pv, qpv, ex, 0., 0.), exact_bouclier=(vide, pv, qpv, ex, 0., 1.))
        V['hybride'] = V['gp_mpc'] = V['bouclier']
        if {'hybride', 'gp_mpc'} & set(sys.argv[3:]):   # GP-MPC du banc, appris sur la graine g (gpmpc.py)
            import gpmpc; from functools import partial as _p
            tc = {**gpmpc.TC, 'cost': 'quadratic', 'normalized_rl_action_space': False, 'seed': g}
            ac = {**gpmpc.AC, 'prior_info': {'prior_prop': dict(gpmpc.AC['prior_info']['prior_prop'])}, 'parallel': False}
            sortie = os.path.join(ici, f'donnees/gpmpc-secours-{g}'); os.makedirs(sortie, exist_ok=True)
            gp = gpmpc.make('gp_mpc', _p(gpmpc.make, 'cartpole', **tc), seed=g, output_dir=sortie, **ac); t0 = time.time(); gp.learn()
            print(f'GP-MPC appris, graine {g}, {time.time() - t0:.0f} s', flush=True)
            SEC = (lambda ob, inf: np.atleast_1d(gp.select_action(ob, inf)), gp.reset)
        departs = os.environ.get('DEPARTS', 'banc'); nom = 'banc' if departs == 'banc' else os.environ.get('NOM', 'departs')
        for v in sys.argv[3:]:
            Ev, p, qp, e0, gate, am = V[v]; R_ = []; cle = jax.random.PRNGKey(g)   # mêmes tirages pour chaque variante
            SECOURS = SEC if v in ('hybride', 'gp_mpc') else None; SECOURS_TOUJOURS = v == 'gp_mpc'
            envs = [banc(randomized_init=False)] if departs == 'banc' else [banc(randomized_init=True, seed=s) for s in map(int, departs.split(','))]
            for e in envs:
                cle, k = jax.random.split(cle)
                _, J = episode(e, Ev, o, p, qp, k, e0, gate, am)
                R_.append(J); print(f'{v} graine {g} pas {J["pas"]} violations {J["violations"]} infaisables {J["infaisables"]} coût {J["cout"]:.1f} causes {len(J["causes"])}', flush=True)
            json.dump(R_, open(os.path.join(ici, f'donnees/chariot2-{v}-{g}{sx}-{nom}.json'), 'w'))
            if CONFORME:
                json.dump(np.asarray(ECH).tolist(), open(os.path.join(ici, f'donnees/chariot2-ech-{g}{sx}-{nom}.json'), 'w'))
                json.dump(np.asarray(ECHA).tolist(), open(os.path.join(ici, f'donnees/chariot2-echa-{g}{sx}-{nom}.json'), 'w'))
