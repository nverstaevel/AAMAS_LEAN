"""Quadrotor 2D de safe-control-gym, tâche du filtre de sûreté (examples/mpsc, quadrotor_2D_stab.yaml), sans rien changer :
50 Hz, 6 s (300 pas), but x = 0, z = 1 ; limites |x|, |ẋ|, |ż| ≤ 2, 0 ≤ z ≤ 2, |θ| ≤ 0,2 rad, |θ̇| ≤ 1 rad/s ; deux poussées
bornées par le banc. Le contrôleur est celui du chariot (chariot2.py), transposé :

- le modèle faux : les équations du drone du banc (quadrotor.py, _setup_symbolic, 2D), avec une masse et une inertie fausses
  d'un facteur 1,5, comme le chariot ; intégrées en RK4 sur un pas ;
- les agents kCELL apprennent l'écart entre la vraie physique et ce modèle, en ligne, y compris pendant la mesure ;
- la marge composée, la SQP (QP résolus par OSQP), le repli, la revérification, l'étiquette « non couvert ».

Perturbations : le vent du banc (perturbation « step » sur la dynamique : une force [fx, fz] constante à partir d'un pas).
usage : python drone.py apprend graine     -> donnees/drone-modele-<graine>.npz
        python drone.py vole graine variantes...   (VENT=fx, DEBUT=pas, DEPARTS=..., NOM=...)
"""
import sys, os, json, time, numpy as np, yaml, jax, jax.numpy as jnp, cvxpy as cp, scipy.linalg as sl
from functools import partial
import kcell as K

ici = os.path.dirname(os.path.abspath(__file__)); os.makedirs(os.path.join(ici, 'donnees'), exist_ok=True)
from safe_control_gym.utils.registration import make

CFG = yaml.safe_load(open(os.path.join(ici, 'depot/examples/mpsc/config_overrides/quadrotor_2D/quadrotor_2D_stab.yaml')))['task_config']
LO = jnp.array([-2., -2., 0., -2., -.2, -1.]); HI = jnp.array([2., 2., 2., 2., .2, 1.])
BUT = jnp.array([0., 0., 1., 0., 0., 0.])
Q = jnp.array([5., .1, 5., .1, .1, .1]); R = .1           # poids du MPC du banc (mpc_quadrotor_2D_stab.yaml)
T = 20; NX, NU = 6, 2                                    # horizon du MPC du banc
N_SQP = int(os.environ.get('N_SQP', 3)); RAYON = float(os.environ.get('RAYON', .05)); ECART = 1e5
EPISODES = int(os.environ.get('EPISODES', 10)); FRACTIONS = (.5, .25, 0.)
COEF = float(os.environ.get('COEF', 1.5))


def banc(**kw):
    return make('quadrotor', **{**CFG, 'cost': 'quadratic', 'normalized_rl_action_space': False, **kw})


def symbolique(p, s, u):   # mêmes équations que quadrotor.py (2D), intégrées en RK4
    def f(s):
        x, xd, z, zd, th, thd = s; F = u[0] + u[1]
        return jnp.array([xd, jnp.sin(th) * F / p['m'], zd, jnp.cos(th) * F / p['m'] - p['g'], thd, p['L'] * (u[1] - u[0]) / p['I'] / jnp.sqrt(2.)])
    h = p['dt']; k1 = f(s); k2 = f(s + h / 2 * k1); k3 = f(s + h / 2 * k2); k4 = f(s + h * k3)
    return s + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)


def parametres(env, coef):
    """Le modèle que le contrôleur connaît : masse et inertie multipliées par coef. Sa poussée d'équilibre, son LQR au but
    (gain K et coût terminal P, comme l'option use_lqr_gain_and_terminal_cost du MPC du banc)."""
    lo, hi = env.physical_action_bounds
    p = dict(m=env.MASS * coef, I=env.J[1, 1] * coef, L=env.L, g=env.GRAVITY_ACC, dt=env.CTRL_TIMESTEP, ulo=jnp.array(lo, float), uhi=jnp.array(hi, float))
    p['uh'] = jnp.ones(NU) * p['m'] * p['g'] / 2
    A = np.asarray(jax.jacobian(lambda s: symbolique(p, s, p['uh']))(BUT)); B = np.asarray(jax.jacobian(lambda u: symbolique(p, BUT, u))(p['uh']))
    P = sl.solve_discrete_are(A, B, np.diag(np.asarray(Q)), R * np.eye(NU))
    p['P'] = jnp.array(P); p['K'] = jnp.array(-np.linalg.solve(R * np.eye(NU) + B.T @ P @ B, B.T @ P @ A))
    return p


def entree(p, s, u): return jnp.concatenate([s, (u - p['uh']) / (p['uhi'] - p['ulo'])])


def nouveau(**kw):
    return K.nouveau(NX + NU, NX, N=512, **{**json.loads(os.environ.get('KCELL', '{}')), **kw})


def charge(g, **kw):
    E, o = nouveau(**kw); z = np.load(os.path.join(ici, f'donnees/drone-modele-{g}.npz'))
    return {k: jnp.array(z[k]) if k in z else E[k] for k in E}, o


def pas(E, o, p, s, u, eps0, gate):
    """Un pas prévu (modèle faux + γ · correction des agents) et l'erreur possible de ce pas (ε, par composante)."""
    y, I = K.predit(E, o, entree(p, s, u))
    dmin = jnp.min(jnp.where(jnp.isfinite(I['d2']), I['d2'], 1e30))
    g = gate * jnp.exp(-jnp.maximum(dmin - o['seuil'], 0.) / o['seuil'])
    sig = 2 * (I['w'][:, None] * jnp.sqrt(E['V'][I['I']])).sum(0)
    return symbolique(p, s, u) + g * y, g * sig + (1 - g) * eps0, g


def plan(E, o, p, s0, U, eps0, gate):
    def f(s, u):
        s2, e, g = pas(E, o, p, s, u, eps0, gate); return s2, (s2, e, g)
    return jax.lax.scan(f, s0, U)[1]


@partial(jax.jit, static_argnums=(1,))
def linearise(E, o, p, s0, U, eps0, gate, avec_marge):
    """Trajectoire prévue, sensibilité exacte Γ = dS/dU, marge composée sous le retour LQR (comme chariot2.linearise)."""
    S, eps, gam = plan(E, o, p, s0, U, eps0, gate)
    G = jax.jacfwd(lambda U: plan(E, o, p, s0, U, eps0, gate)[0])(U)            # T × NX × T × NU
    X = jnp.concatenate([s0[None], S[:-1]])
    A = jax.vmap(lambda s, u: jax.jacfwd(lambda s: pas(E, o, p, s, u, eps0, gate)[0])(s))(X, U)
    B = jax.vmap(lambda s, u: jax.jacfwd(lambda u: pas(E, o, p, s, u, eps0, gate)[0])(u))(X, U)
    Acl = A + B @ p['K'][None]
    L = jnp.linalg.cholesky(p['P']); Li = jnp.linalg.inv(L.T)
    rho = jax.vmap(lambda a: jnp.linalg.norm(L.T @ a @ Li, 2))(Acl)
    eP = jax.vmap(lambda e: jnp.linalg.norm(jnp.abs(L.T) @ e))(eps)
    _, mP = jax.lax.scan(lambda m, re: (re[0] * m + re[1],) * 2, 0., (rho, eP))
    Me = mP[:, None] * jnp.sqrt(jnp.diag(jnp.linalg.inv(p['P'])))[None]
    _, Mb = jax.lax.scan(lambda m, ae: (jnp.abs(ae[0]) @ m + ae[1],) * 2, jnp.zeros(NX), (Acl, eps))
    M = jnp.minimum(Me, Mb) * jnp.cumprod(jnp.where(gate > 0, gam >= .5, True))[:, None]
    return S, G.reshape(T * NX, T * NU), M * avec_marge, gam


def limites(M, a):
    """Les limites resserrées de a fois la marge ; si la marge mange toute la place, on garde le milieu."""
    c = (HI + LO) / 2; return jnp.minimum(LO[None] + a * M, c), jnp.maximum(HI[None] - a * M, c)


class QP:
    """min Σ (s - but)ᵀQ(s - but) + terminal P + R Σ |u - u_h|² + ECART Σ écarts,  s = S̄ + Γ δu,
    lo - écart ≤ s ≤ hi + écart,  u_min ≤ u ≤ u_max,  |δu| ≤ RAYON."""
    def __init__(self, p):
        n, m = T * NX, T * NU
        self.G = cp.Parameter((n, m)); self.S = cp.Parameter(n); self.lo = cp.Parameter(n); self.hi = cp.Parameter(n); self.U = cp.Parameter(m)
        self.du = cp.Variable(m); self.e = cp.Variable(n, nonneg=True)
        s = self.S + self.G @ self.du; u = self.U + self.du
        W = np.kron(np.eye(T), np.diag(np.sqrt(np.asarray(Q)))); W[-NX:, -NX:] = np.linalg.cholesky(np.asarray(p['P'])).T
        but = np.tile(np.asarray(BUT), T); uh = np.tile(np.asarray(p['uh']), T)
        self.haut = s <= self.hi + self.e; self.bas = -s <= -self.lo + self.e
        cout = cp.sum_squares(W @ (s - but)) + R * cp.sum_squares(u - uh) + ECART * cp.sum(self.e)
        self.pb = cp.Problem(cp.Minimize(cout), [self.haut, self.bas, u >= np.tile(np.asarray(p['ulo']), T), u <= np.tile(np.asarray(p['uhi']), T),
                                                 cp.abs(self.du) <= RAYON])

    def resout(self, G, S, lo, hi, U):
        self.G.value = np.asarray(G); self.S.value = np.asarray(S).ravel(); self.lo.value = np.asarray(lo).ravel(); self.hi.value = np.asarray(hi).ravel()
        self.U.value = np.asarray(U).ravel()
        try:
            self.pb.solve(solver=cp.OSQP, warm_start=True, eps_abs=1e-6, eps_rel=1e-6, max_iter=20000)
        except cp.SolverError:
            return None
        if self.du.value is None: return None
        return self.du.value.reshape(T, NU), self.e.value, self.haut.dual_value, self.bas.dual_value


def fraction(statut): return 1. if statut == 'garanti' else float(statut.split()[1]) if statut.startswith('repli') else 0.


def tient(S, M, a):
    lo, hi = limites(M, a); return bool(jnp.all((S <= hi + 1e-4) & (S >= lo - 1e-4)))


def lqr_plan(p, s0):
    """Plan de départ : le LQR du modèle, déroulé sur le modèle faux seul."""
    def f(s, _):
        u = jnp.clip(p['uh'] + p['K'] @ (s - BUT), p['ulo'], p['uhi']); return symbolique(p, s, u), u
    return jax.lax.scan(f, s0, None, length=T)[1]


def commande(E, o, p, qp, s, Uprec, eps0, gate, avec_marge):
    """Comme chariot2.commande : SQP depuis le meilleur du plan précédent décalé et du LQR, bouclier, repli, revérification."""
    s = jnp.array(s); statut = 'garanti' if avec_marge else 'nominal'; info = None
    cout = lambda U: float((((plan(E, o, p, s, U, eps0, gate)[0] - BUT) ** 2) * Q).sum())
    U = min([Uprec, lqr_plan(p, s)], key=cout)
    S, G, M, gam = linearise(E, o, p, s, U, eps0, gate, avec_marge)
    for _ in range(N_SQP):
        r = qp.resout(G, S, *limites(M, 1.), U); garanti = True
        if r is not None and avec_marge and r[1].max() > 1e-5:
            garanti = False
            for a in FRACTIONS:
                r2 = qp.resout(G, S, *limites(M, a), U)
                if r2 is not None and (r2[1].max() <= 1e-5 or a == 0.):
                    r = r2; statut = f'repli {a}'; break
        if r is None:
            statut = 'echec' if info is None else statut; break
        du, e, dh, db = r
        info = dict(ecarts=e, mult=np.reshape(np.abs(dh) + np.abs(db), (T, NX)), garanti=garanti)
        U = jnp.clip(U + jnp.array(du), p['ulo'], p['uhi']); S, G, M, gam = linearise(E, o, p, s, U, eps0, gate, avec_marge)
    if info is not None and avec_marge and statut != 'echec' and fraction(statut) > 0 and not tient(S, M, fraction(statut)):
        statut = 'invérifié'
    if info is not None and avec_marge and gate > 0 and fraction(statut) > 0 and float(jnp.abs(M[0]).sum()) == 0.:
        statut = 'non couvert'
    if info is None: info = {}
    info.update(statut=statut, U=np.asarray(U), marge=np.asarray(M), gam=np.asarray(gam))
    return U, info


def episode(env, E, o, p, qp, eps0, gate, avec_marge, apprend=False):
    # le banc tire des départs souvent au-dessus de z = 2, hors limites, où l'épisode s'arrête au premier pas : on garde le
    # tirage du banc et on saute ces départs-là (comptés dans J['sautes'])
    for sautes in range(100):
        obs, _ = env.reset(); s = np.asarray(obs, float)
        if bool(((s >= np.asarray(LO)) & (s <= np.asarray(HI))).all()): break
    U = lqr_plan(p, jnp.array(s))
    J = dict(sautes=sautes, etats=[s.tolist()], actions=[], statuts=[], viol=[], err=[], eps=[], gam=[], causes=[])
    pj = jax.jit(lambda E, s, u: pas(E, o, p, s, u, eps0, gate))
    for t in range(int(env.CTRL_FREQ * env.EPISODE_LEN_SEC)):
        U, info = commande(E, o, p, qp, s, U, eps0, gate, avec_marge)
        u = np.asarray(U[0]); sp, ep, g = pj(E, jnp.array(s), jnp.array(u))
        obs, _, fini, info2 = env.step(u); s2 = np.asarray(obs, float)
        if apprend:
            E = K.apprend(E, o, entree(p, jnp.array(s), jnp.array(u)), jnp.array(s2) - symbolique(p, jnp.array(s), jnp.array(u)))
        m = info.get('mult')
        if m is not None and m.max() > 1e-4:
            h, i = np.unravel_index(int(np.argmax(m)), m.shape); J['causes'].append([t, int(h) + 1, int(i), float(m.max())])
        J['statuts'].append(info['statut']); J['viol'].append(int(info2.get('constraint_violation', 0)))
        J['err'].append(np.abs(s2 - np.asarray(sp)).round(5).tolist()); J['eps'].append(np.asarray(ep).round(5).tolist()); J['gam'].append(round(float(g), 3))
        J['actions'].append(u.tolist()); J['etats'].append(s2.tolist()); s = s2
        U = jnp.concatenate([U[1:], U[-1:]])
        if fini: break
    X = np.array(J['etats'][1:])
    J['pas'] = len(J['actions']); J['violations'] = int(sum(J['viol']))
    J['cout'] = float((((X - np.asarray(BUT)) ** 2) * np.asarray(Q)).sum() + R * ((np.array(J['actions']) - np.asarray(p['uh'])) ** 2).sum())
    return E, J


def resume(J):
    st = J['statuts']; n = len(st)
    dep = np.mean([(np.array(e) > np.array(q)).any() for e, q in zip(J['err'], J['eps'])])
    return f"pas {n} violations {J['violations']} garantis {sum(x == 'garanti' for x in st) / n:.0%} dépassée {dep:.0%} γ {np.mean(J['gam']):.2f} coût {J['cout']:.1f}"


if __name__ == '__main__':
    quoi, g = sys.argv[1], int(sys.argv[2])
    if quoi == 'apprend':
        env = banc(randomized_init=True, seed=g); p = parametres(env, COEF); qp = QP(p); E, o = nouveau(); t0 = time.time(); journaux = []
        for ep in range(EPISODES):
            E, J = episode(env, E, o, p, qp, jnp.zeros(NX), 1., 1., apprend=True); journaux.append(J)
            print(f'apprend {ep} {resume(J)} agents {K.nb(E)} {time.time() - t0:.0f}s', flush=True)
        np.savez(os.path.join(ici, f'donnees/drone-modele-{g}.npz'), **{k: np.asarray(v) for k, v in E.items()})
        e = [np.abs(np.array(J['etats'][t + 1]) - np.asarray(symbolique(p, jnp.array(J['etats'][t]), jnp.array(J['actions'][t])))) for J in journaux for t in range(J['pas'])]
        json.dump(dict(eps_a_priori=np.quantile(np.array(e), .95, axis=0).tolist()), open(os.path.join(ici, f'donnees/drone-apprentissage-{g}.json'), 'w'))
    elif quoi == 'vole':
        F = float(os.environ.get('VENT', 0.)); DEBUT = int(os.environ.get('DEBUT', 100))
        departs = os.environ.get('DEPARTS', 'banc'); nom = os.environ.get('NOM', departs if departs == 'banc' else 'departs')
        ea = jnp.array(json.load(open(os.path.join(ici, f'donnees/drone-apprentissage-{g}.json')))['eps_a_priori'])
        for v in sys.argv[3:]:
            E, o = charge(g, reveil=float(os.environ.get('REVEIL', 2.)) if v == 'oubli' else 0.); vide = nouveau()[0]
            Ev, gate, marge, apprend = dict(a_priori=(vide, 0., 1., False), fige=(E, 1., 1., False), apprend=(E, 1., 1., True), oubli=(E, 1., 1., True),
                                            sans_bouclier=(E, 1., 0., True))[v]
            R_ = []
            for n, d in enumerate([None] if departs == 'banc' else map(int, departs.split(','))):
                vent = {'dynamics': [dict(disturbance_func='step', magnitude=[F, 0.], step_offset=DEBUT if n == 0 else 0)]} if F else None
                env = banc(randomized_init=d is not None, seed=d if d is not None else g, disturbances=vent)
                p = parametres(env, COEF); qp = QP(p)
                Ev, J = episode(env, Ev, o, p, qp, ea, gate, marge, apprend); J['depart'] = d; R_.append(J)
                print(f'{v} {n} départ {d} {resume(J)} agents {K.nb(Ev)}', flush=True)
            json.dump(R_, open(os.path.join(ici, f'donnees/drone-{v}-{g}-{nom}-{F}.json'), 'w'))
