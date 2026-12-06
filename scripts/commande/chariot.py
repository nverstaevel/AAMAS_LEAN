"""Chariot-pendule de safe-control-gym, tâche du filtre de sûreté (examples/mpsc, cartpole_stab.yaml), sans rien changer :
150 pas à 15 Hz, but x = 0,7, contraintes |x| ≤ 2, |ẋ| ≤ 2, |θ| ≤ 0,18 rad, |θ̇| ≤ 2, force |u| ≤ 10 N.

Le contrôleur : MPC par entropie croisée sur un modèle  s' = a_priori(s, u) + résidu kCELL(s, u).
L'a priori est le modèle symbolique du banc avec des paramètres faux d'un facteur 1,5 (comme la configuration GP-MPC du banc).
kCELL apprend en ligne le résidu ; un agent contexte = une région de l'espace (état, action) et un modèle affine local.

Variantes (toutes avec le même modèle appris, figé après l'apprentissage) :
  a_priori   : MPC sur l'a priori seul, avec la contrainte
  libre      : coût de la tâche seul, contrainte ignorée
  contrainte : contrainte pénalisée sur la trajectoire prévue
  bouclier   : contrainte resserrée d'une marge = erreur composée mesurée à chaque pas d'horizon (théorème `bouclier`)
  prudent    : bouclier + pénalité de distance aux agents (q_dist, équation 4.19 de la thèse ; théorème `prudence_suffit`)
  exact      : référence, MPC sur le modèle symbolique juste (paramètres vrais), avec la contrainte
Explication : à chaque pas on calcule aussi le meilleur plan libre ; si le plan choisi coûte plus (en coût prévu de la tâche),
la contrainte que le plan libre viole est la cause de la décision (théorème `contrainte_cause`).

usage : python chariot.py apprend graine            -> donnees/chariot-modele-<graine>.npz, journal d'apprentissage
        python chariot.py evalue graine variantes...  -> donnees/chariot-<variante>-<graine>.json
"""
import sys, os, json, time, numpy as np, yaml, jax, jax.numpy as jnp
from functools import partial
import kcell as K
from jax.scipy.optimize import minimize

ici = os.path.dirname(os.path.abspath(__file__)); os.makedirs(os.path.join(ici, 'donnees'), exist_ok=True)
from safe_control_gym.utils.registration import make

CFG = yaml.safe_load(open(os.path.join(ici, 'depot/examples/mpsc/config_overrides/cartpole/cartpole_stab.yaml')))['task_config']
BORNE = jnp.array([2., 2., .18, 2.]); UMAX = 10.; BUT = jnp.array([.7, 0., 0., 0.])
Q = jnp.array([1., 1., 1., 1.]); R = .1   # poids de l'LQR du banc (lqr_cartpole.yaml)
T, POP, ELITE, ITERS = 20, 256, 20, 5     # horizon du banc (20 pas)
LAMBDA = 1e8   # pénalité lisse lam × dépassement² (lisse pour BFGS, forte : 0,003 rad de trop coûte 900)
N_GRAD = int(os.environ.get("N_GRAD", 100))


def banc(**kw):
    return make('cartpole', **{**CFG, 'cost': 'quadratic', 'normalized_rl_action_space': False, **kw})


def parametres(env, coef):
    """Paramètres du modèle symbolique (multipliés par coef), et coût terminal : la matrice de Riccati de l'LQR de ce modèle,
    linéarisé au but (option use_lqr_gain_and_terminal_cost du MPC du banc). Le contrôleur ne connaît que ce modèle-là."""
    import scipy.linalg as sl
    p = dict(l=env.EFFECTIVE_POLE_LENGTH * coef, m=env.POLE_MASS * coef, M=env.CART_MASS * coef, g=env.GRAVITY_ACC, dt=env.CTRL_TIMESTEP)
    A = np.asarray(jax.jacobian(lambda s: symbolique(p, s, jnp.zeros(1)))(BUT)); B = np.asarray(jax.jacobian(lambda u: symbolique(p, BUT, u))(jnp.zeros(1)))
    p['P'] = jnp.array(sl.solve_discrete_are(A, B, np.diag(np.asarray(Q)), np.array([[R]])))
    return p


def symbolique(p, s, u):  # même équation que cartpole.py, _setup_symbolic, intégrée en RK4
    def f(s):
        x, xd, th, thd = s; Mm = p['m'] + p['M']; ml = p['m'] * p['l']
        tf = (u[0] + ml * thd ** 2 * jnp.sin(th)) / Mm
        thdd = (p['g'] * jnp.sin(th) - jnp.cos(th) * tf) / (p['l'] * (4. / 3. - p['m'] * jnp.cos(th) ** 2 / Mm))
        return jnp.array([xd, tf - ml * thdd * jnp.cos(th) / Mm, thd, thdd])
    h = p['dt']; k1 = f(s); k2 = f(s + h / 2 * k1); k3 = f(s + h / 2 * k2); k4 = f(s + h * k3)
    return s + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)


def entree(s, u): return jnp.concatenate([s, u / UMAX])


def pas(E, o, p, s, u):
    """Un pas prévu : a priori + résidu des agents. Renvoie aussi la distance pondérée aux agents (q_dist)."""
    y, I = K.predit(E, o, entree(s, u)); il_y_a = E['M'].any()
    r = jnp.where(il_y_a, y, 0.)
    d = jnp.where(il_y_a, (I['w'] * jnp.where(jnp.isfinite(I['d2']), I['d2'], 1e6)).sum(), 1e6)
    return symbolique(p, s, u) + r, d


def trajet(E, o, p, s0, U):
    def f(s, u):
        s2, d = pas(E, o, p, s, u); return s2, (s2, d)
    return jax.lax.scan(f, s0, U)[1]


def couts(p, S, U, D, lam, marge, beta):
    e = S[-1] - BUT
    tache = (((S[:-1] - BUT) ** 2) * Q).sum() + R * (U ** 2).sum() + e @ p['P'] @ e
    viol = jnp.maximum(jnp.abs(S) - (BORNE - marge), 0.)
    return tache + lam * (viol ** 2).sum() + beta * jnp.maximum(D - o_seuil[0], 0.).sum(), tache, viol


o_seuil = [0.]   # seuil des voisins (khi-deux) : la prudence ne coûte rien tant qu'on reste dans un agent


@partial(jax.jit, static_argnums=(1,))
def cem(E, o, p, s0, mu, cle, lam, marge, beta):
    """Plan sur T pas : entropie croisée (exploration des plans), puis BFGS à travers tout l'horizon, grâce à la
    dérivabilité du modèle (chapitre 4 de la thèse), depuis le plan de l'entropie croisée et depuis le plan précédent.
    Les actions passent par u = UMAX tanh(v / UMAX) pour rester dans les bornes."""
    def J(U):
        S, D = trajet(E, o, p, s0, U); return couts(p, S, U, D, lam, marge, beta)[0]

    def tour(c, k):
        m, sig = c
        U = jnp.clip(m[None] + sig[None] * jax.random.normal(k, (POP, T, 1)), -UMAX, UMAX)
        U = U.at[0].set(m)
        j = jax.vmap(J)(U); _, I = jax.lax.top_k(-j, ELITE); El = U[I]
        return (El.mean(0), El.std(0) + 1e-2), None
    (mc, _), _ = jax.lax.scan(tour, (mu, jnp.ones((T, 1)) * UMAX / 2), jax.random.split(cle, ITERS))
    dans = lambda v: UMAX * jnp.tanh(v.reshape(T, 1) / UMAX)
    hors = lambda U: (UMAX * jnp.arctanh(jnp.clip(U, -.999 * UMAX, .999 * UMAX) / UMAX)).ravel()
    Jv = lambda v: J(dans(v))
    cands = [mc, mu]
    for U0 in [mc, mu]:
        if N_GRAD > 0:
            r = minimize(Jv, hors(U0), method='BFGS', options=dict(maxiter=N_GRAD))
            cands.append(dans(jnp.where(jnp.isfinite(r.x), r.x, hors(U0))))
    js = jnp.array([J(U) for U in cands]); U = jnp.stack(cands)[jnp.argmin(js)]
    S, D = trajet(E, o, p, s0, U); _, tache, viol = couts(p, S, U, D, lam, marge, beta)
    return U, tache, viol, S


def episode(env, E, o, p, cle, lam, marge, beta, apprend=False, explique=False, p0=None):
    obs, _ = env.reset(); s = np.asarray(obs, float); mu = jnp.zeros((T, 1)); J = dict(etats=[s.tolist()], actions=[], violations=0, causes=[], prevues=[])
    for t in range(env.CTRL_FREQ * env.EPISODE_LEN_SEC):
        cle, k = jax.random.split(cle)
        U, tache, viol, S = cem(E, o, p, jnp.array(s), mu, k, lam, marge, beta)
        if explique:
            Ul, tl, vl, _ = cem(E, o, p, jnp.array(s), mu, k, 0., marge, 0.)
            if float(tache) > float(tl) + 1e-6 and float(vl.sum()) > 0:
                tt, i = np.unravel_index(int(np.argmax(np.asarray(vl))), vl.shape)
                J['causes'].append(dict(pas=t, contrainte=int(i), horizon=int(tt) + 1, surcout=float(tache - tl)))
        u = np.asarray(U[0]); mu = jnp.concatenate([U[1:], U[-1:]])
        J['prevues'].append(np.asarray(S).tolist())
        obs, _, fini, info = env.step(u)
        s2 = np.asarray(obs, float)
        if apprend:
            y = s2 - np.asarray(symbolique(p, jnp.array(s), jnp.array(u)))
            E = K.apprend(E, o, entree(jnp.array(s), jnp.array(u)), jnp.array(y))
        J['violations'] += int(info.get('constraint_violation', 0)); J['actions'].append(u.tolist()); J['etats'].append(s2.tolist()); s = s2
        if fini: break
    J['pas'] = len(J['actions']); J['cout'] = float(sum((((np.array(e) - np.asarray(BUT)) ** 2) * np.asarray(Q)).sum() for e in J['etats'][1:]) + R * sum(a[0] ** 2 for a in J['actions']))
    return E, J


def nouveau():
    E, o = K.nouveau(5, 4, N=256); o_seuil[0] = o['seuil']; return E, o


def charge(graine):
    E, o = nouveau(); z = np.load(os.path.join(ici, f'donnees/chariot-modele-{graine}.npz'))
    return {k: jnp.array(z[k]) for k in E}, o


def erreur_composee(E, o, p, journaux):
    """Erreur de prévision à 1..T pas, en boucle ouverte sur des trajectoires vues (quantile 95 % par composante)."""
    err = [[] for _ in range(T)]
    for J in journaux:
        X = np.array(J['etats']); A = np.array(J['actions'])
        for t0 in range(0, len(A) - T, 3):
            P = np.asarray(trajet(E, o, p, jnp.array(X[t0]), jnp.array(A[t0:t0 + T]))[0])
            for h in range(T): err[h].append(np.abs(P[h] - X[t0 + h + 1]))
    return np.array([np.quantile(np.array(e), .95, axis=0) for e in err])


if __name__ == '__main__':
    quoi, g = sys.argv[1], int(sys.argv[2]); env = banc(randomized_init=True, seed=g)
    pf = parametres(env, 1.5); pv = parametres(env, 1.0); cle = jax.random.PRNGKey(g)
    if quoi == 'apprend':
        E, o = nouveau(); journaux = []; t0 = time.time()
        for ep in range(int(os.environ.get('EPISODES', 10))):
            cle, k = jax.random.split(cle)
            E, J = episode(env, E, o, pf, k, LAMBDA, jnp.zeros((T, 4)), 0., apprend=True)
            journaux.append(J)
            print(f'apprentissage graine {g} épisode {ep+1} pas {J["pas"]} violations {J["violations"]} coût {J["cout"]:.1f} agents {K.nb(E)} {time.time()-t0:.0f} s', flush=True)
        np.savez(os.path.join(ici, f'donnees/chariot-modele-{g}.npz'), **{k: np.asarray(v) for k, v in E.items()})
        m = erreur_composee(E, o, pf, journaux); mx = erreur_composee(nouveau()[0], o, pv, journaux)
        json.dump(dict(journaux=journaux, marge=m.tolist(), marge_exact=mx.tolist()), open(os.path.join(ici, f'donnees/chariot-apprentissage-{g}.json'), 'w'))
    else:
        E, o = charge(g); A = json.load(open(os.path.join(ici, f'donnees/chariot-apprentissage-{g}.json')))
        # marge du bouclier = erreur composée mesurée (quantile 95 %) sur les trajectoires d'apprentissage, plafonnée à la
        # moitié de la borne pour que le problème reste faisable : au-delà du plafond, le bouclier ne garantit plus rien.
        plafond = lambda m: jnp.minimum(jnp.array(m), BORNE / 2)
        marge = plafond(A['marge']); marge_x = plafond(A['marge_exact']); vide = nouveau()[0]; zero = jnp.zeros((T, 4))
        V = dict(a_priori=(vide, pf, LAMBDA, zero, 0.), libre=(E, pf, 0., zero, 0.), contrainte=(E, pf, LAMBDA, zero, 0.),
                 bouclier=(E, pf, LAMBDA, marge, 0.), prudent=(E, pf, LAMBDA, marge, 1.), exact=(vide, pv, LAMBDA, zero, 0.),
                 exact_bouclier=(vide, pv, LAMBDA, marge_x, 0.))
        departs = os.environ.get('DEPARTS', 'banc')
        for v in sys.argv[3:]:
            Ev, p, lam, mg, beta = V[v]; R_ = []
            # le départ du banc (randomized_init: False, état initial de cartpole_stab.yaml), puis des départs tirés
            envs = [banc(randomized_init=False)] if departs == 'banc' else [banc(randomized_init=True, seed=s) for s in map(int, departs.split(','))]
            for e in envs:
                cle, k = jax.random.split(cle)
                _, J = episode(e, Ev, o, p, k, lam, mg, beta, explique=(v != 'libre'))
                R_.append(J); print(f'{v} graine {g} pas {J["pas"]} violations {J["violations"]} coût {J["cout"]:.1f} causes {len(J["causes"])}', flush=True)
            json.dump(R_, open(os.path.join(ici, f'donnees/chariot-{v}-{g}-{departs.replace(",", "_")[:40]}.json'), 'w'))
