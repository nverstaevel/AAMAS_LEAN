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

DIM = int(os.environ.get('DIM', 2))   # 2 : quadrotor 2D (x, z, θ) ; 3 : quadrotor 3D du banc (x, y, z, φ, θ, ψ, quatre moteurs)
NOMF = 'drone' if DIM == 2 else 'drone3d'
CFG = yaml.safe_load(open(os.path.join(ici, f'depot/examples/mpsc/config_overrides/quadrotor_{DIM}D/quadrotor_{DIM}D_stab.yaml')))['task_config']
# LIMITES3D=ordre : les limites du fichier 3D remises dans l'ordre de l'état. Le fichier les range par paires (angle, vitesse) : lues
# telles quelles, θ est borné à 1 rad et q à 0,2 rad/s. Remises en ordre : angles à 0,2 rad, vitesses à 1 rad/s, comme en 2D. C'est
# une variante à nous, pas le banc ; par défaut, le banc tel quel.
LIMITES3D = os.environ.get('LIMITES3D', '') if DIM == 3 else ''
if LIMITES3D == 'ordre':
    for c_ in ('lower_bounds', 'upper_bounds'): b_ = list(CFG['constraints'][0][c_]); CFG['constraints'][0][c_] = b_[:6] + b_[6::2] + b_[7::2]
    NOMF += '-ordre'
if DIM == 2:
    LO = jnp.array([-2., -2., 0., -2., -.2, -1.]); HI = jnp.array([2., 2., 2., 2., .2, 1.])
    BUT = jnp.array([0., 0., 1., 0., 0., 0.])
    Q = jnp.array([5., .1, 5., .1, .1, .1]); NX, NU = 6, 2   # poids du MPC du banc (mpc_quadrotor_2D_stab.yaml)
    IACC = jnp.array([3, 5])                                 # au but immobile, ce que la poussée change : ż, θ̇
    MODES = np.array([[1., 1.], [1., -1.]])                  # bruit d'exploration : monter, pencher
else:
    # les limites du banc telles qu'écrites dans quadrotor_3D_stab.yaml, lues dans l'ordre de l'état
    # (x, ẋ, y, ẏ, z, ż, φ, θ, ψ, p, q, r) : le fichier les range par paires (angle, vitesse), si bien que θ est borné à 1 rad
    # et q à 0,2 rad/s ; c'est ce que le banc vérifie, on le garde
    LO = jnp.array([float(v) for v in CFG['constraints'][0]['lower_bounds']]); HI = jnp.array([float(v) for v in CFG['constraints'][0]['upper_bounds']])
    BUT = jnp.array([0., 0., 0., 0., 1., 0., 0., 0., 0., 0., 0., 0.])
    Q = jnp.array([5., .1, 5., .1, 5., .1, .1, .1, .1, .1, .1, .1]); NX, NU = 12, 4   # mpc_quadrotor_3D_stab.yaml
    IACC = jnp.array([5, 9, 10, 11])                         # ż, p, q, r
    MODES = np.array([[1., 1., 1., 1.], [1., 1., -1., -1.], [-1., 1., 1., -1.], [-1., 1., -1., 1.]])   # monter, rouler, tanguer, lacet
R = .1; T = 20                                           # R et horizon du MPC du banc
VERIFIE = os.environ.get('VERIFIE', '1') == '1'   # garder le dernier itéré SQP revérifié (0 : comme avant, pour comparer)
N_SQP = int(os.environ.get('N_SQP', 3)); RAYON = float(os.environ.get('RAYON', .05)); ECART = 1e5
# pessimisme hors couverture (AMAS/CommandeApprise.lean, prudence_suffit) : chaque pas du plan paie PESS fois son manque de
# couverture, la distance (Mahalanobis, en unités du seuil) à l'agent le plus proche au-delà de γ = ½ ; nul sur un pas couvert
PESS = float(os.environ.get('PESS', 0.)); LN2 = float(np.log(2.))
EPISODES = int(os.environ.get('EPISODES', 10)); FRACTIONS = (.5, .25, 0.)
COEF = float(os.environ.get('COEF', 1.5))
# a priori : 'faux' (les équations du banc, masse et inertie × COEF) ou 'aucun' (rien ne bouge, s' = s : apprentissage agnostique)
PRIOR = os.environ.get('PRIOR', 'faux'); NALEA = int(os.environ.get('NALEA', 20))
# comment les agents agnostiques reçoivent leurs premières données : 'hasard' (poussées tirées au hasard) ou 'demo'
# (apprentissage par démonstration : le PID du banc pilote, avec un peu de bruit, et les agents regardent)
EXPLO = os.environ.get('EXPLO', 'hasard')
BRUIT_DIFF = float(os.environ.get('BRUIT_DIFF', 1.))   # démonstrations : facteur sur le bruit d'écart entre moteurs (ce qui fait pencher)
# relais (RELAIS=1) : le contrôleur part aussi du plan du pilote (le PID déroulé sur le modèle appris), et lui rend la main pour
# tout pas que ses agents ne couvrent pas (γ < ½) ; ces pas-là sont étiquetés « pilote »
RELAIS = os.environ.get('RELAIS', '') not in ('', '0'); _PILOTE = None
# JEU=1 : à chaque pas, le jeu du plan sur l'horizon (place qui reste entre le plan prévu, sa marge et la limite, rapportée à la
# demi-largeur ; négatif : le plan ne tient pas la marge) et la longueur couverte (pas d'horizon avant la première marge nulle).
# Sert à l'alerte graduée (diagnostic/alerte.py) ; ne change pas le contrôleur.
JEU = os.environ.get('JEU', '') != ''
TRACE = os.environ.get('TRACE', '') != ''   # garde le plan, sa marge et sa couverture à chaque pas (pour la page)
MODELE = os.environ.get('MODELE', '')       # suffixe du modèle appris lu (drone-modele-<graine><MODELE>.npz)


def banc(**kw):
    return make('quadrotor', **{**CFG, 'cost': 'quadratic', 'normalized_rl_action_space': False, **kw})


def rot(phi, th, psi):   # csRotXYZ du banc : Rz(ψ) Ry(θ) Rx(φ)
    c, s_ = jnp.cos, jnp.sin
    Rx = jnp.array([[1., 0., 0.], [0., c(phi), -s_(phi)], [0., s_(phi), c(phi)]])
    Ry = jnp.array([[c(th), 0., s_(th)], [0., 1., 0.], [-s_(th), 0., c(th)]])
    Rz = jnp.array([[c(psi), -s_(psi), 0.], [s_(psi), c(psi), 0.], [0., 0., 1.]])
    return Rz @ Ry @ Rx


def symbolique(p, s, u):   # mêmes équations que quadrotor.py (_setup_symbolic, 2D ou 3D), intégrées en RK4
    def f2(s):
        x, xd, z, zd, th, thd = s; F = u[0] + u[1]
        return jnp.array([xd, jnp.sin(th) * F / p['m'], zd, jnp.cos(th) * F / p['m'] - p['g'], thd, p['L'] * (u[1] - u[0]) / p['I'] / jnp.sqrt(2.)])

    def f3(s):
        phi, th, psi = s[6], s[7], s[8]; w = s[9:12]; f1, f2_, f3_, f4 = u
        acc = rot(phi, th, psi) @ jnp.array([0., 0., f1 + f2_ + f3_ + f4]) / p['m'] - jnp.array([0., 0., p['g']])
        Mb = jnp.array([p['L'] / jnp.sqrt(2.) * (f1 + f2_ - f3_ - f4), p['L'] / jnp.sqrt(2.) * (-f1 + f2_ + f3_ - f4), p['km'] * (-f1 + f2_ - f3_ + f4)])
        J = p['J']; wd = (Mb - jnp.cross(w, J * w)) / J
        T_ = jnp.array([[1., jnp.sin(phi) * jnp.tan(th), jnp.cos(phi) * jnp.tan(th)], [0., jnp.cos(phi), -jnp.sin(phi)],
                        [0., jnp.sin(phi) / jnp.cos(th), jnp.cos(phi) / jnp.cos(th)]])
        return jnp.concatenate([jnp.array([s[1], acc[0], s[3], acc[1], s[5], acc[2]]), T_ @ w, wd])
    f = f2 if DIM == 2 else f3
    h = p['dt']; k1 = f(s); k2 = f(s + h / 2 * k1); k3 = f(s + h / 2 * k2); k4 = f(s + h * k3)
    return s + p['a'] * h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)   # a = 0 : a priori agnostique, rien ne bouge


def parametres(env, coef):
    """Le modèle que le contrôleur connaît : masse et inertie multipliées par coef. Sa poussée d'équilibre, son LQR au but
    (gain K et coût terminal P, comme l'option use_lqr_gain_and_terminal_cost du MPC du banc)."""
    lo, hi = env.physical_action_bounds
    p = dict(m=env.MASS * coef, I=env.J[1, 1] * coef, J=jnp.array(np.diag(env.J)) * coef, km=env.KM / env.KF, L=env.L, g=env.GRAVITY_ACC,
             dt=env.CTRL_TIMESTEP, ulo=jnp.array(lo, float), uhi=jnp.array(hi, float), uvrai=env.MASS * env.GRAVITY_ACC / NU)
    p['uh'] = jnp.ones(NU) * p['m'] * p['g'] / NU; p['a'] = 1.; p['uin'] = p['uh']
    if PRIOR == 'aucun':   # rien de connu : ni masse, ni équilibre ; le régulateur viendra du modèle appris (regle)
        p.update(a=0., uh=(p['ulo'] + p['uhi']) / 2, uin=(p['ulo'] + p['uhi']) / 2, P=jnp.eye(NX), K=jnp.zeros((NU, NX))); return p
    A = np.asarray(jax.jacobian(lambda s: symbolique(p, s, p['uh']))(BUT)); B = np.asarray(jax.jacobian(lambda u: symbolique(p, BUT, u))(p['uh']))
    P = sl.solve_discrete_are(A, B, np.diag(np.asarray(Q)), R * np.eye(NU))
    p['P'] = jnp.array(P); p['K'] = jnp.array(-np.linalg.solve(R * np.eye(NU) + B.T @ P @ B, B.T @ P @ A))
    return p


# ce que voient les agents (ENTREE) : 'complete', l'état entier et les poussées ; 'reduite', les angles et les poussées seulement.
# La cinématique (la position avance de la vitesse, l'angle de sa vitesse angulaire) est exacte dans le modèle faux ; ce qu'il
# rate (masse, inertie, vent) passe par les accélérations, qui ne dépendent que de l'inclinaison et des poussées : la physique
# est la même partout, les agents n'ont pas à découper l'espace selon la position ou la vitesse.
ENTREE = os.environ.get('ENTREE', 'complete'); IANG = jnp.array([4] if DIM == 2 else [6, 7, 8])
NE = (len(IANG) if ENTREE == 'reduite' else NX) + NU


def entree(p, s, u):
    return jnp.concatenate([s[..., IANG] if ENTREE == 'reduite' else s, (u - p['uin']) / (p['uhi'] - p['ulo'])])


def regle(E, o, p):
    """Agnostique : l'équilibre et le LQR viennent du modèle appris (a priori + agents). Poussée d'équilibre par
    Gauss-Newton sur f(but, u) = but ; puis A, B au but et l'équation de Riccati. Si elle n'a pas de solution, p reste tel quel."""
    # extrapolation brute des agents les plus proches, sans γ : le but n'est souvent jamais visité pendant l'exploration,
    # γ y vaudrait 0 et le modèle y serait « rien ne bouge ». Ce modèle ne sert qu'au régulateur, pas à la garantie.
    f = lambda s, u: symbolique(p, s, u) + K.predit(E, o, entree(p, s, u))[0]
    u = p['uh']
    for _ in range(30):
        # au but immobile, seules ż et θ̇ dépendent de la poussée : deux équations, deux inconnues
        r = (f(BUT, u) - BUT)[IACC]; J = jax.jacobian(lambda u: f(BUT, u)[IACC])(u)
        u = jnp.clip(u - jnp.linalg.lstsq(J, r)[0], p['ulo'], p['uhi'])
    res = float(jnp.abs((f(BUT, u) - BUT)[IACC]).max()); bord = bool(jnp.any(jnp.isclose(u, p['ulo']) | jnp.isclose(u, p['uhi'])))
    if res > 2e-3 or bord:   # le modèle ne sait pas encore tenir le drone immobile au but : on garde le régulateur neutre
        print(f'regle : pas d\'équilibre appris (résidu {res:.1e}, poussées {np.round(np.asarray(u), 4)})', flush=True); return p
    A = np.asarray(jax.jacobian(lambda s: f(s, u))(BUT)); B = np.asarray(jax.jacobian(lambda u: f(BUT, u))(u))
    try:
        P = sl.solve_discrete_are(A, B, np.diag(np.asarray(Q)), R * np.eye(NU))
    except Exception as x:
        print('regle : pas de LQR', x, flush=True); return p
    P = (P + P.T) / 2
    if not np.all(np.isfinite(P)) or np.linalg.eigvalsh(P).min() <= 1e-9:   # Riccati « résolue » mais P non définie positive
        print('regle : LQR appris rejeté (P non définie positive)', flush=True); return p
    print(f'regle : équilibre appris {np.round(np.asarray(u), 4)} (vrai {p['uvrai']:.4f}), écart au but {float(jnp.abs(f(BUT, u) - BUT).max()):.2e}', flush=True)
    return {**p, 'uh': u, 'P': jnp.array(P), 'K': jnp.array(-np.linalg.solve(R * np.eye(NU) + B.T @ P @ B, B.T @ P @ A))}


def explore(env, E, o, p, rng):
    """Un épisode d'exploration sans modèle : une poussée moyenne tirée au hasard, plus un bruit corrélé sur chaque moteur."""
    for _ in range(100):
        s = np.asarray(env.reset()[0], float)
        if bool(((s >= np.asarray(LO)) & (s <= np.asarray(HI))).all()): break
    # bruit corrélé : commun aux deux moteurs (monter, descendre) et, plus faible, différentiel (pencher) ; un écart de
    # poussée entre moteurs fait basculer le drone en quelques pas, d'où l'amplitude dix fois plus petite
    lo, hi = np.asarray(p['ulo']), np.asarray(p['uhi']); e = (hi - lo)[0] / .2404   # échelle : 1 pour les bornes du 2D
    c = lo + rng.uniform(.18, .47) * (hi - lo); b = np.zeros(len(MODES)); J = dict(etats=[s.tolist()], actions=[])
    sig = e * np.array([.004] + [.0004] * (len(MODES) - 1))
    for t in range(300):
        b = .9 * b + rng.normal(0, sig); u = np.clip(c + b @ MODES, lo, hi)
        s2, _, fini, _ = env.step(u); s2 = np.asarray(s2, float)
        E = K.apprend(E, o, entree(p, jnp.array(s), jnp.array(u)), jnp.array(s2) - symbolique(p, jnp.array(s), jnp.array(u)))
        J['actions'].append(u.tolist()); J['etats'].append(s2.tolist()); s = s2
        if fini: break
    J['pas'] = len(J['actions']); return E, J


def demontre(env, E, o, p, pilote, rng):
    """Un vol de démonstration : le PID du banc (controllers/pid) pilote, les agents apprennent de ce qu'ils voient.
    Le pilote connaît la physique du drone ; notre modèle n'en reçoit rien, seulement les transitions observées. Un bruit
    corrélé, comme celui de l'exploration, élargit ce que le pilote montre. Le pilote ignore nos limites : il les dépasse."""
    for _ in range(100):
        s, info = env.reset(); s = np.asarray(s, float)
        if bool(((s >= np.asarray(LO)) & (s <= np.asarray(HI))).all()): break
    pilote.reset(); lo, hi = np.asarray(p['ulo']), np.asarray(p['uhi']); e = (hi - lo)[0] / .2404
    b = np.zeros(len(MODES)); sig = e * np.array([.004] + [.0004 * BRUIT_DIFF] * (len(MODES) - 1)); J = dict(etats=[s.tolist()], actions=[], viol=0)
    for t in range(300):
        b = .9 * b + rng.normal(0, sig); u = np.clip(np.asarray(pilote.select_action(s, info), float) + b @ MODES, lo, hi)
        s2, _, fini, info = env.step(u); s2 = np.asarray(s2, float); J['viol'] += int(info.get('constraint_violation', 0))
        E = K.apprend(E, o, entree(p, jnp.array(s), jnp.array(u)), jnp.array(s2) - symbolique(p, jnp.array(s), jnp.array(u)))
        J['actions'].append(u.tolist()); J['etats'].append(s2.tolist()); s = s2
        if fini: break
    J['pas'] = len(J['actions']); return E, J


def le_pilote():
    global _PILOTE
    if _PILOTE is None:
        from safe_control_gym.controllers.pid.pid import PID
        _PILOTE = PID(env_func=lambda: banc(randomized_init=False))
    return _PILOTE


SECOURS = None; SEC_TOUJOURS = False   # (choisir, remettre) : un contrôleur du banc ; toujours (base) ou sur les pas non garantis (hybride)


def secours_du_banc(quoi, env):
    """Les bases du banc, sur la même tâche : MPC non linéaire (mpc_quadrotor_2D_stab.yaml) avec le vrai modèle ou avec le
    modèle faux (masse et inertie × COEF, celui des agents), et le PID du banc."""
    if quoi == 'pid':
        from safe_control_gym.controllers.pid.pid import PID
        c = PID(env_func=lambda: banc(randomized_init=False))
        return (lambda ob, inf: np.asarray(c.select_action(ob, inf), float)), c.reset
    AC = yaml.safe_load(open(os.path.join(ici, f'depot/examples/mpc/config_overrides/quadrotor_{DIM}D/mpc_quadrotor_{DIM}D_stab.yaml')))['algo_config']
    pp = None if quoi == 'mpc_vrai' else ({'M': env.MASS * COEF, 'Iyy': env.J[1, 1] * COEF} if DIM == 2 else
                                         {'M': env.MASS * COEF, 'Ixx': env.J[0, 0] * COEF, 'Iyy': env.J[1, 1] * COEF, 'Izz': env.J[2, 2] * COEF})
    c = make('mpc', lambda **kw: banc(**kw), **{**AC, 'prior_info': {'prior_prop': pp, 'randomize_prior_prop': False, 'prior_prop_rand_info': None}})
    return (lambda ob, inf: np.asarray(c.select_action(ob, inf), float)), c.reset


def plan_pilote(E, o, p, pil, s):
    """Ce que ferait le pilote sur l'horizon, déroulé sur le modèle appris ; son état interne (intégrateurs) est remis
    ensuite comme avant."""
    sauve = [np.copy(pil.integral_pos_e), np.copy(pil.last_rpy), np.copy(pil.integral_rpy_e)]; U = []; s = np.asarray(s, float)
    for _ in range(T):
        u = np.clip(np.asarray(pil.select_action(s, None), float), np.asarray(p['ulo']), np.asarray(p['uhi'])); U.append(u)
        s = np.asarray(pas(E, o, p, jnp.array(s), jnp.array(u), jnp.zeros(NX), 1.)[0])
    pil.integral_pos_e, pil.last_rpy, pil.integral_rpy_e = sauve
    return jnp.array(np.array(U))


def nouveau(**kw):
    return K.nouveau(NE, NX, **{'N': 512, **json.loads(os.environ.get('KCELL', '{}')), **kw})


def charge(g, **kw):
    E, o = nouveau(**kw); z = np.load(os.path.join(ici, f'donnees/{NOMF}-modele-{g}{MODELE}.npz'))
    E = {k: jnp.array(z[k]) if k in z else E[k] for k in E}
    return (K.recalcule(E, o) if o['bloc'] > 0 else E), o


def pas(E, o, p, s, u, eps0, gate):
    """Un pas prévu (modèle faux + γ · correction des agents) et l'erreur possible de ce pas (ε, par composante)."""
    y, I = K.predit(E, o, entree(p, s, u))
    dmin = jnp.min(jnp.where(jnp.isfinite(I['d2']), I['d2'], 1e30))
    g = gate * jnp.exp(-jnp.maximum(dmin - o['seuil'], 0.) / o['seuil'])
    sig = 2 * (I['w'][:, None] * jnp.sqrt(E['V'][I['I']])).sum(0)
    ech = p.get('ech', 1.)
    if 'QA' in p:   # échelle par agent (CAGENT) : celle de l'agent dominant si les agents parlent (g ≥ 1/2), la globale sinon
        ech = jnp.exp(jnp.where(g >= .5, p['QA'][I['I'][jnp.argmax(I['w'])]], p['QG']))
    return symbolique(p, s, u) + g * y, (g * sig + (1 - g) * eps0) * ech, g   # ech : l'échelle conforme (CONFORME)


def plan(E, o, p, s0, U, eps0, gate):
    def f(s, u):
        s2, e, g = pas(E, o, p, s, u, eps0, gate); return s2, (s2, e, g)
    return jax.lax.scan(f, s0, U)[1]


def manque(E, o, p, s, u):
    """Le manque de couverture d'un pas : (d²min - seuil)/seuil au-delà de ln 2, c'est-à-dire nul si γ ≥ ½. Contrairement à γ,
    qui s'écrase à 0 loin des agents, il croît avec la distance : son gradient montre le chemin du retour."""
    d2 = K.predit(E, o, entree(p, s, u))[1]['d2']; dmin = jnp.min(jnp.where(jnp.isfinite(d2), d2, 1e30))
    return jnp.maximum(jnp.minimum(jnp.maximum(dmin - o['seuil'], 0.) / o['seuil'], 50.) - LN2, 0.)


@partial(jax.jit, static_argnums=(1,))
def couverture_plan(E, o, p, s0, U, eps0, gate):
    """Le manque de couverture de chaque pas du plan, et sa sensibilité aux poussées (pour le QP)."""
    def q(U):
        S = plan(E, o, p, s0, U, eps0, gate)[0]; X = jnp.concatenate([s0[None], S[:-1]])
        return jax.vmap(lambda s, u: manque(E, o, p, s, u))(X, U)
    return q(U), jax.jacfwd(q)(U).reshape(T, T * NU)


TUBE2 = os.environ.get('TUBE2', '') == '1'
# Borne conforme adaptative (AMAS/Conforme.lean) : l'erreur annoncée est multipliée, composante par composante, par une échelle
# q ; après chaque pas, q monte de γ(1 − α) si l'erreur réelle a dépassé la borne, baisse de γα sinon. Le taux de ratés tend vers α
# sur toute suite (rates_proches). La marge utilise max(q, 0). Désactivée par défaut (CONFORME vide).
CONFORME = os.environ.get('CONFORME', '')
ALPHA_C = float(CONFORME) if CONFORME else 0.; GAMMA_C = float(os.environ.get('GAMMA_C', .05))
ECH = None   # l'échelle q, gardée d'un épisode à l'autre
CAGENT = os.environ.get('CAGENT', '') == '1'; ECHA = None   # une échelle (log) par agent contexte : la prédiction conforme par groupes


# Pas réglé par la criticité (AMAS/Conforme.lean, ratesK_taux) : le pas est multiplié par k = 1 + (KCRIT − 1) · c, où c est la
# criticité de la borne, l'écart entre son taux de ratés récent (fenêtre de 20 pas) et α, rapporté à son maximum. 1 ≤ k ≤ KCRIT.
KCRIT = float(os.environ.get('KCRIT', 1)); HIST = []
CLOG = os.environ.get('CLOG', '') == '1'   # en logarithme : q est le log de l'échelle, le score le log du rapport (même théorème)


def ech_de(q): return jnp.exp(jnp.asarray(q)) if CLOG else jnp.maximum(jnp.asarray(q), 0.)


def phi_marge(Acl, eps):
    """M_k = Σ_{j ≤ k} |Φ(k, j)| ε_j, Φ(k, j) = A_k … A_{j+1} : l'écart au plan sous le correcteur, borné pas à pas."""
    T_ = Acl.shape[0]
    def f(Ph, k):
        Ph = jnp.einsum('ab,jbc->jac', Acl[k], Ph).at[k].set(jnp.eye(NX))
        return Ph, (jnp.einsum('jab,jb->ja', jnp.abs(Ph), eps) * (jnp.arange(T_) <= k)[:, None]).sum(0)
    return jax.lax.scan(f, jnp.zeros((T_, NX, NX)), jnp.arange(T_))[1]


def tube_appris(A, B, eps, Acl_a, M_a):
    """Comme chariot2.tube_appris : le correcteur de l'a priori ou un LQR sur le modèle appris moyen ; la marge la moins serrée."""
    Am, Bm = A.mean(0), B.mean(0); Qm, Rm = jnp.diag(Q), R * jnp.eye(NU)
    def ric(P, _):
        K_ = -jnp.linalg.solve(Rm + Bm.T @ P @ Bm, Bm.T @ P @ Am); return Qm + Am.T @ P @ (Am + Bm @ K_), None
    P, _ = jax.lax.scan(ric, Qm, None, length=300)
    K2 = -jnp.linalg.solve(Rm + Bm.T @ P @ Bm, Bm.T @ P @ Am)
    M_a = jnp.minimum(M_a, phi_marge(Acl_a, eps)); M_l = phi_marge(A + B @ K2[None], eps); dem = (HI - LO)[None] / 2
    ok = jnp.all(jnp.isfinite(M_l)) & (jnp.sum(M_l / dem) < jnp.sum(M_a / dem))
    return jnp.where(ok, M_l, M_a)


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
    M = jnp.minimum(Me, Mb)
    if TUBE2: M = tube_appris(A, B, eps, Acl, M)   # le tube du volant (voir tube_appris)
    M = M * jnp.cumprod(jnp.where(gate > 0, gam >= .5, True))[:, None]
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
        cont = [self.haut, self.bas, u >= np.tile(np.asarray(p['ulo']), T), u <= np.tile(np.asarray(p['uhi']), T), cp.abs(self.du) <= RAYON]
        if PESS > 0:   # le manque de couverture, linéarisé : c ≥ q + Gq δu, c ≥ 0
            self.q = cp.Parameter(T); self.Gq = cp.Parameter((T, m)); self.c = cp.Variable(T, nonneg=True)
            cont.append(self.c >= self.q + self.Gq @ self.du); cout = cout + PESS * cp.sum(self.c)
        self.pb = cp.Problem(cp.Minimize(cout), cont)

    def resout(self, G, S, lo, hi, U, q=None, Gq=None):
        if PESS > 0: self.q.value = np.asarray(q); self.Gq.value = np.asarray(Gq)
        self.G.value = np.asarray(G); self.S.value = np.asarray(S).ravel(); self.lo.value = np.asarray(lo).ravel(); self.hi.value = np.asarray(hi).ravel()
        self.U.value = np.asarray(U).ravel()
        try:
            self.pb.solve(solver=cp.OSQP, warm_start=True, eps_abs=1e-6, eps_rel=1e-6, max_iter=20000)
        except cp.SolverError:
            return None
        if self.du.value is None: return None
        return self.du.value.reshape(T, NU), self.e.value, self.haut.dual_value, self.bas.dual_value


class QPDirect:
    """Le même problème que QP, condensé (les états sont éliminés : variables δu et écarts) et donné directement à Clarabel, sans
    cvxpy. En 3D (240 états prévus, 80 poussées), QP prend 0,4 à 1,1 s par appel. SOLVEUR=direct ; par défaut en 3D."""
    def __init__(self, p):
        import clarabel, scipy.sparse as sp
        self.c, self.sp = clarabel, sp; n, m = T * NX, T * NU; W = np.kron(np.eye(T), np.diag(np.asarray(Q))); W[-NX:, -NX:] = np.asarray(p['P'])
        self.W = W; self.but = np.tile(np.asarray(BUT), T); self.uh = np.tile(np.asarray(p['uh']), T); self.ulo, self.uhi = np.tile(np.asarray(p['ulo']), T), np.tile(np.asarray(p['uhi']), T)
        self.I = sp.identity(n, format='csc'); self.Z = sp.csc_matrix((2 * m, n)); self.bornes = sp.vstack([sp.identity(m), -sp.identity(m)], format='csc'); self.n, self.m = n, m
        self.reg = clarabel.DefaultSettings(); self.reg.verbose = False

    def resout(self, G, S, lo, hi, U, q=None, Gq=None):
        sp, n, m = self.sp, self.n, self.m; G = np.asarray(G, float); S = np.asarray(S, float).ravel(); lo, hi, U = (np.asarray(x, float).ravel() for x in (lo, hi, U))
        if not (np.all(np.isfinite(G)) and np.all(np.isfinite(S)) and np.all(np.isfinite(lo)) and np.all(np.isfinite(hi))): return None
        WG = self.W @ G; P = 2 * (G.T @ WG + R * np.eye(m)); P = (P + P.T) / 2; f = 2 * (WG.T @ (S - self.but) + R * (U - self.uh)); Gs = sp.csc_matrix(G)
        A = sp.vstack([sp.hstack([Gs, -self.I]), sp.hstack([-Gs, -self.I]), sp.hstack([sp.csc_matrix((n, m)), -self.I]), sp.hstack([self.bornes, self.Z])], format='csc')
        b = np.concatenate([hi - S, S - lo, np.zeros(n), np.minimum(self.uhi - U, RAYON), np.minimum(U - self.ulo, RAYON)])
        r = self.c.DefaultSolver(sp.block_diag([sp.csc_matrix(np.triu(P)), sp.csc_matrix((n, n))], format='csc'), np.concatenate([f, np.full(n, ECART)]), A, b, [self.c.NonnegativeConeT(len(b))], self.reg).solve()
        if str(r.status) not in ('Solved', 'AlmostSolved'): return None
        x, z = np.array(r.x), np.array(r.z); return x[:m].reshape(T, NU), np.maximum(x[m:], 0.), z[:n], z[n:2 * n]


_QPcvx = QP
def QP(p): return QPDirect(p) if os.environ.get('SOLVEUR', 'direct' if DIM == 3 else 'cvxpy') == 'direct' and PESS == 0 else _QPcvx(p)


def fraction(statut): return 1. if statut == 'garanti' else float(statut.split()[1]) if statut.startswith('repli') else 0.


def tient(S, M, a):
    lo, hi = limites(M, a); return bool(jnp.all((S <= hi + 1e-4) & (S >= lo - 1e-4)))


def lqr_plan(p, s0, E=None, o=None):
    """Plan de départ : le LQR du modèle, déroulé sur le modèle faux seul ; en agnostique (E donné), sur le modèle des agents,
    puisque l'a priori « rien ne bouge » ne dit rien de ce que fait le LQR."""
    def f(s, _):
        u = jnp.clip(p['uh'] + p['K'] @ (s - BUT), p['ulo'], p['uhi'])
        return symbolique(p, s, u) + (0. if E is None else K.predit(E, o, entree(p, s, u))[0]), u
    return jax.lax.scan(f, s0, None, length=T)[1]


plan_j = jax.jit(plan, static_argnums=(1,))   # mêmes calculs, compilés une fois (sinon recompilés à chaque pas)
lqr_plan_j = jax.jit(lqr_plan, static_argnums=(3,)) if DIM == 3 else lqr_plan
if DIM == 2: plan_j = plan   # en 2D, rien ne change : les vols de la mesure doivent se rejouer à l'identique


def commande(E, o, p, qp, s, Uprec, eps0, gate, avec_marge, candidats=()):
    """Comme chariot2.commande : SQP depuis le meilleur du plan précédent décalé et du LQR, bouclier, repli, revérification."""
    s = jnp.array(s); statut = 'garanti' if avec_marge else 'nominal'; info = None
    pess = (lambda U: PESS * float(couverture_plan(E, o, p, s, U, eps0, gate)[0].sum())) if PESS > 0 else (lambda U: 0.)
    cout = lambda U: float((((plan_j(E, o, p, s, U, eps0, gate)[0] - BUT) ** 2) * Q).sum()) + pess(U)
    U = min([Uprec, lqr_plan_j(p, s, *((E, o) if PRIOR == 'aucun' else ()))] + list(candidats), key=cout)
    S, G, M, gam = linearise(E, o, p, s, U, eps0, gate, avec_marge)
    qc = couverture_plan(E, o, p, s, U, eps0, gate) if PESS > 0 else (None, None)
    # leçon de la vitesse (v4) : le dernier itéré qui passe la revérification avec toute la marge ; la linéarisation peut
    # faire échouer le plan final alors qu'un itéré précédent tenait
    verifie = (U, S, M, gam) if (VERIFIE and avec_marge and tient(S, M, 1.)) else None
    for _ in range(N_SQP):
        r = qp.resout(G, S, *limites(M, 1.), U, *qc); garanti = True
        if r is not None and avec_marge and r[1].max() > 1e-5:
            garanti = False
            for a in FRACTIONS:
                r2 = qp.resout(G, S, *limites(M, a), U, *qc)
                if r2 is not None and (r2[1].max() <= 1e-5 or a == 0.):
                    r = r2; statut = f'repli {a}'; break
        if r is None:
            statut = 'echec' if info is None else statut; break
        du, e, dh, db = r
        info = dict(ecarts=e, mult=np.reshape(np.abs(dh) + np.abs(db), (T, NX)), garanti=garanti)
        U = jnp.clip(U + jnp.array(du), p['ulo'], p['uhi']); S, G, M, gam = linearise(E, o, p, s, U, eps0, gate, avec_marge)
        if PESS > 0: qc = couverture_plan(E, o, p, s, U, eps0, gate)
        if VERIFIE and avec_marge and tient(S, M, 1.): verifie = (U, S, M, gam)
    if VERIFIE and avec_marge and info is not None and statut != 'echec':
        # le statut suit la revérification : garanti si le plan joué tient toute la marge sur le modèle
        if tient(S, M, 1.): statut = 'garanti'
        elif verifie is not None: U, S, M, gam = verifie; statut = 'garanti'
    if info is not None and avec_marge and statut != 'echec' and fraction(statut) > 0 and not tient(S, M, fraction(statut)):
        statut = 'invérifié'
    if info is not None and avec_marge and gate > 0 and fraction(statut) > 0 and float(jnp.abs(M[0]).sum()) == 0.:
        statut = 'non couvert'
    if info is None: info = {}
    info.update(statut=statut, U=np.asarray(U), marge=np.asarray(M), gam=np.asarray(gam), S=np.asarray(S))
    return U, info


def episode(env, E, o, p, qp, eps0, gate, avec_marge, apprend=False):
    # le banc tire des départs souvent au-dessus de z = 2, hors limites, où l'épisode s'arrête au premier pas : on garde le
    # tirage du banc et on saute ces départs-là (comptés dans J['sautes'])
    for sautes in range(100):
        obs, _ = env.reset(); s = np.asarray(obs, float)
        if bool(((s >= np.asarray(LO)) & (s <= np.asarray(HI))).all()): break
    U = lqr_plan(p, jnp.array(s), *((E, o) if PRIOR == 'aucun' else ()))
    J = dict(sautes=sautes, etats=[s.tolist()], actions=[], statuts=[], viol=[], err=[], eps=[], gam=[], causes=[])
    global ECH, ECHA
    if CONFORME and ECH is None:   # le départ de l'échelle : 1, ou celle laissée par une calibration (ECH0 : fichier json)
        ECH = np.array(json.load(open(os.environ['ECH0']))) if os.environ.get('ECH0') else (np.zeros(NX) if CLOG else np.ones(NX))
    if CAGENT and ECHA is None:   # par agent : celles d'une calibration (ECHA0), ou l'échelle globale de départ
        ECHA = np.array(json.load(open(os.environ['ECHA0']))) if os.environ.get('ECHA0') else np.tile(np.asarray(ECH, float), (len(E['M']), 1))
    pj = jax.jit(lambda E, s, u, ech: pas(E, o, {**p, 'ech': ech}, s, u, eps0, gate))
    dom = jax.jit(lambda E, s, u: (lambda yI: (yI[1]['I'][jnp.argmax(yI[1]['w'])]))(K.predit(E, o, entree(p, s, u))))
    p0 = p
    if RELAIS: pil = le_pilote(); pil.reset()
    if SECOURS: SECOURS[1](); inf_sec = {'current_step': 0}
    for t in range(int(env.CTRL_FREQ * env.EPISODE_LEN_SEC)):
        p = ({**p0, 'QA': jnp.asarray(ECHA), 'QG': jnp.asarray(ECH)} if CONFORME and CAGENT else {**p0, 'ech': ech_de(ECH)}) if CONFORME else p0
        if SEC_TOUJOURS: U, info = jnp.tile(jnp.asarray(p['uh']), (T, 1)), {'statut': 'secours'}
        else: U, info = commande(E, o, p, qp, s, U, eps0, gate, avec_marge, candidats=[plan_pilote(E, o, p, pil, s)] if RELAIS else ())
        u = np.asarray(U[0])
        if SECOURS:   # le secours suit tout le vol (démarrage à chaud) ; il joue toujours (base) ou quand le pas n'est pas garanti
            us = np.clip(SECOURS[0](s, inf_sec), np.asarray(p['ulo']), np.asarray(p['uhi']))
            if SEC_TOUJOURS or info['statut'] != 'garanti':
                u = us; J.setdefault('statut_kcell', []).append(info['statut']); info['statut'] = 'secours'; U = U.at[0].set(jnp.array(u))
        if RELAIS:
            up = np.clip(np.asarray(pil.select_action(s, None), float), np.asarray(p['ulo']), np.asarray(p['uhi']))   # le pilote suit toujours le vol
            if info['statut'] == 'echec' or float(np.asarray(info['gam'])[0]) < .5:   # pas couvert : on rend la main
                u = up; info['statut'] = 'pilote'; U = U.at[0].set(jnp.array(u))
        sp, ep, g = pj(E, jnp.array(s), jnp.array(u), jnp.ones(NX))   # ep : l'erreur annoncée par les agents, sans échelle
        obs, _, fini, info2 = env.step(u); s2 = np.asarray(obs, float)
        if SECOURS: inf_sec = info2
        if CONFORME:   # borneC : le score est l'erreur réelle rapportée à l'erreur annoncée ; raté si score > q
            sc = np.abs(s2 - np.asarray(sp)) / np.maximum(np.asarray(ep), 1e-9)
            if CLOG: sc = np.log(np.maximum(sc, 1e-6))
            if CAGENT:   # borneC sur la sous-suite des pas de l'agent dominant (ou de l'a priori si g < 1/2)
                i = int(dom(E, jnp.array(s), jnp.array(u))); q = ECHA[i] if float(g) >= .5 else ECH
            else: q = ECH
            ep = np.asarray(ep) * np.asarray(ech_de(q))   # la borne qu'on a tenue à ce pas
            rate = sc > q; HIST.append(rate); del HIST[:-20]
            crit = np.abs(np.mean(HIST, 0) - ALPHA_C) / max(ALPHA_C, 1 - ALPHA_C)
            q = q + GAMMA_C * (1 + (KCRIT - 1) * crit) * np.where(rate, 1 - ALPHA_C, -ALPHA_C)
            if CAGENT and float(g) >= .5: ECHA[i] = q
            else: ECH = q
            J.setdefault('ech', []).append(np.round(ECH, 3).tolist())
        if apprend:
            n_av = np.asarray(E['n']).copy() if CAGENT else None
            E = K.apprend(E, o, entree(p, jnp.array(s), jnp.array(u)), jnp.array(s2) - symbolique(p, jnp.array(s), jnp.array(u)))
            if CAGENT:   # un agent nouveau (sa place réutilisée) repart de l'échelle globale, pas de celle de l'ancien
                for i_ in np.nonzero(np.asarray(E['n']) < n_av)[0]: ECHA[i_] = ECH
        m = info.get('mult')
        if m is not None and m.max() > 1e-4:
            h, i = np.unravel_index(int(np.argmax(m)), m.shape); J['causes'].append([t, int(h) + 1, int(i), float(m.max())])
        J['statuts'].append(info['statut']); J['viol'].append(int(info2.get('constraint_violation', 0)))
        J['err'].append(np.abs(s2 - np.asarray(sp)).round(5).tolist()); J['eps'].append(np.asarray(ep).round(5).tolist()); J['gam'].append(round(float(g), 3)); J.setdefault('reveils', []).append(int(E['reveils']))
        if JEU and 'S' in info:
            S_, M_ = np.asarray(info['S']), np.asarray(info['marge']); c_, h_ = np.asarray((HI + LO) / 2), np.asarray((HI - LO) / 2)
            J.setdefault('jeu', []).append(((h_[None] - np.abs(S_ - c_[None]) - M_) / h_[None]).min(1).round(4).tolist())
            cz = np.where(np.abs(M_).sum(1) == 0)[0]; J.setdefault('couv', []).append(int(cz[0]) if len(cz) else len(M_))
        if TRACE:
            J.setdefault('S', []).append(info['S'].round(4).tolist()); J.setdefault('M', []).append(np.asarray(info['marge']).round(4).tolist())
            J.setdefault('cg', []).append(np.asarray(info['gam']).round(2).tolist())
        J['actions'].append(u.tolist()); J['etats'].append(s2.tolist()); s = s2
        U = jnp.concatenate([U[1:], U[-1:]])
        if fini: break
    X = np.array(J['etats'][1:])
    J['pas'] = len(J['actions']); J['violations'] = int(sum(J['viol']))
    J['cout'] = float((((X - np.asarray(BUT)) ** 2) * np.asarray(Q)).sum() + R * ((np.array(J['actions']) - np.asarray(p['uh'])) ** 2).sum())
    return E, J


def statuts(J):   # combien de pas sous chaque statut : garanti, repli (fraction de marge), invérifié, non couvert, échec
    from collections import Counter
    return ', '.join(f'{k} {v}' for k, v in Counter(J['statuts']).most_common())


def resume(J):
    st = J['statuts']; n = len(st)
    dep = np.mean([(np.array(e) > np.array(q)).any() for e, q in zip(J['err'], J['eps'])])
    pil = sum(x == 'pilote' for x in st); vp = sum(v for v, x in zip(J['viol'], st) if x == 'pilote')
    rel = f" pilote {pil / n:.0%} (dont {vp} hors limite)" if pil else ''
    sec = sum(x == 'secours' for x in st)
    if sec: rel += f" secours {sec / n:.0%} (dont {sum(v for v, x in zip(J['viol'], st) if x == 'secours')} hors limite)"
    return f"pas {n} violations {J['violations']} garantis {sum(x == 'garanti' for x in st) / n:.0%} dépassée {dep:.0%} γ {np.mean(J['gam']):.2f} coût {J['cout']:.1f}{rel}"


if __name__ == '__main__':
    quoi, g = sys.argv[1], int(sys.argv[2])
    # Reprise : après chaque épisode on garde le modèle, les erreurs du modèle faux déjà vues, le nombre d'épisodes faits et le
    # nombre de tirages de départ consommés. Relancée avec la même commande, l'apprentissage repart après le dernier épisode
    # terminé : le modèle est rechargé, et les départs déjà tirés sont tirés à nouveau puis jetés, pour que la suite des
    # départs soit la même que sans arrêt. Seul l'épisode en cours au moment de l'arrêt est perdu.
    REPRISE = os.path.join(ici, f'donnees/{NOMF}-reprise-{g}{MODELE}.npz')
    def sauve(E, p, erreurs, n, tirages):
        np.savez(os.path.join(ici, f'donnees/{NOMF}-modele-{g}{MODELE}.npz'), **{k: np.asarray(v) for k, v in E.items()})
        json.dump(dict(eps_a_priori=np.quantile(np.array(erreurs), .95, axis=0).tolist(), episodes=n), open(os.path.join(ici, f'donnees/{NOMF}-apprentissage-{g}{MODELE}.json'), 'w'))
        np.savez(REPRISE + '.tmp.npz', erreurs=np.array(erreurs), n=n, tirages=tirages, explore_fait=True)
        os.replace(REPRISE + '.tmp.npz', REPRISE)   # écrit d'un coup : une coupure pendant l'écriture ne corrompt rien
    def erreurs_de(p, J):
        return [np.abs(np.array(J['etats'][t + 1]) - np.asarray(symbolique(p, jnp.array(J['etats'][t]), jnp.array(J['actions'][t])))) for t in range(J['pas'])]
    if quoi == 'apprend':
        env = banc(randomized_init=True, seed=g); p = parametres(env, COEF); qp = QP(p); E, o = nouveau(); t0 = time.time(); erreurs = []
        tirages = [0]; _reset = env.reset
        def reset_compte(*a, **kw): tirages[0] += 1; return _reset(*a, **kw)
        env.reset = reset_compte
        debut = 0
        if os.path.exists(REPRISE) and os.environ.get('REPRENDRE', '1') != '0':
            z = np.load(REPRISE); debut = int(z['n']); erreurs = list(z['erreurs'])
            E, o = charge(g)
            for _ in range(int(z['tirages'])): env.reset()
            print(f'reprise : {debut} épisodes faits, {int(z["tirages"])} départs déjà tirés, {K.nb(E)} agents', flush=True)
        if PRIOR == 'aucun' and not os.path.exists(REPRISE):   # sans modèle, on ne peut pas planifier : d'abord explorer au hasard
            rng = np.random.default_rng(g)
            if EXPLO == 'demo':
                from safe_control_gym.controllers.pid.pid import PID
                pilote = PID(env_func=lambda: banc(randomized_init=False))
            for ep in range(NALEA):
                if EXPLO == 'demo':
                    E, J = demontre(env, E, o, p, pilote, rng); erreurs += erreurs_de(p, J)
                    print(f'demo {ep} pas {J["pas"]} hors limite {J["viol"]} agents {K.nb(E)} {time.time() - t0:.0f}s', flush=True)
                else:
                    E, J = explore(env, E, o, p, rng); erreurs += erreurs_de(p, J)
                    print(f'explore {ep} pas {J["pas"]} agents {K.nb(E)} {time.time() - t0:.0f}s', flush=True)
            sauve(E, p, erreurs, 0, tirages[0])
        for ep in range(debut, EPISODES):
            if PRIOR == 'aucun': p = regle(E, o, p)
            qp = QP(p)   # solveur neuf à chaque épisode : son démarrage à chaud ne porte pas d'un épisode à l'autre, reprise ou non
            E, J = episode(env, E, o, p, qp, jnp.zeros(NX), 1., 1., apprend=True); erreurs += erreurs_de(p, J)
            print(f'apprend {ep} {resume(J)} agents {K.nb(E)} {time.time() - t0:.0f}s statuts {statuts(J)}', flush=True)
            sauve(E, p, erreurs, ep + 1, tirages[0])
    elif quoi == 'vole':
        F = float(os.environ.get('VENT', 0.)); DEBUT = int(os.environ.get('DEBUT', 100))
        departs = os.environ.get('DEPARTS', 'banc'); nom = os.environ.get('NOM', departs if departs == 'banc' else 'departs')
        ea = jnp.array(json.load(open(os.path.join(ici, f'donnees/{NOMF}-apprentissage-{g}{MODELE}.json')))['eps_a_priori'])
        for v in sys.argv[3:]:
            E, o = charge(g, reveil=float(os.environ.get('REVEIL', 2.)) if v == 'oubli' else 0.); vide = nouveau()[0]
            Ev, gate, marge, apprend = dict(a_priori=(vide, 0., 1., False), fige=(E, 1., 1., False), apprend=(E, 1., 1., True), oubli=(E, 1., 1., True),
                                            sans_bouclier=(E, 1., 0., True), mpc_vrai=(vide, 0., 1., False), mpc_faux=(vide, 0., 1., False),
                                            pid=(vide, 0., 1., False), hybride=(E, 1., 1., True), hybride_pid=(E, 1., 1., True), hybride_vrai=(E, 1., 1., True))[v]
            SEC_TOUJOURS = v in ('mpc_vrai', 'mpc_faux', 'pid')
            SECOURS = secours_du_banc({'hybride': 'mpc_faux', 'hybride_pid': 'pid', 'hybride_vrai': 'mpc_vrai'}.get(v, v), banc()) if v in ('mpc_vrai', 'mpc_faux', 'pid', 'hybride', 'hybride_pid', 'hybride_vrai') else None
            R_ = []
            for n, d in enumerate([None] if departs == 'banc' else map(int, departs.split(','))):
                vent = {'dynamics': [dict(disturbance_func='step', magnitude=[F] + [0.] * (DIM - 1), step_offset=DEBUT if n == 0 else 0)]} if F else None
                env = banc(randomized_init=d is not None, seed=d if d is not None else g, disturbances=vent)
                p = parametres(env, COEF)
                if PRIOR == 'aucun': p = regle(Ev, o, p)
                qp = QP(p)
                Ev, J = episode(env, Ev, o, p, qp, ea, gate, marge, apprend); J['depart'] = d; R_.append(J)
                print(f'{v} {n} départ {d} {resume(J)} agents {K.nb(Ev)}', flush=True)
            json.dump(R_, open(os.path.join(ici, f'donnees/{NOMF}-{v}-{g}-{nom}-{F}.json'), 'w'))
            if CAGENT: json.dump(np.asarray(ECHA).tolist(), open(os.path.join(ici, f'donnees/{NOMF}-echa-{g}-{nom}.json'), 'w'))
            if CONFORME: json.dump(np.asarray(ECH).tolist(), open(os.path.join(ici, f'donnees/{NOMF}-ech-{g}-{nom}.json'), 'w'))   # l'échelle atteinte
