"""Données du chapitre « apprendre en regardant un pilote » : on rejoue l'apprentissage par démonstration de drone.py
(mêmes graines, même pilote, même bruit), et on valide le modèle des agents en deux temps.

1. Le modèle seul, avant tout MPC. Après k vols de démonstration, sur 5 vols du pilote jamais vus (départs 900 à 904) :
   - l'erreur d'un pas, par variable, comparée à l'a priori « rien ne bouge » et au modèle faux (× 1,5) ;
   - l'honnêteté de l'erreur annoncée : la part des pas où l'erreur réelle reste sous l'erreur annoncée ε ;
   - la couverture γ des pas du pilote ;
   - l'erreur sur l'horizon du MPC : la trajectoire prévue sur 20 pas, avec les poussées du pilote, contre la vraie ;
   - l'équilibre que le modèle propose (regle), contre le vrai.
   Et une photographie des agents (centre et ellipse, projetés sur deux plans), avec leur erreur propre.
2. Son usage dans le MPC : les courbes d'apprentissage des vols pilotés par le contrôleur, lues dans les journaux
   d'apprentissage, pour le modèle faux, l'exploration au hasard et la démonstration.

usage, depuis scripts/commande :  venv/bin/python page-drone/apprentissage.py   (DIM=3 pour le 3D ; NDEMO=30)
-> page-drone/apprentissage.js (2D) ou page-drone/apprentissage3d.js (3D)
"""
import os, sys, re, json, numpy as np, jax, jax.numpy as jnp
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import drone as D, kcell as K
from safe_control_gym.utils.registration import make  # noqa: F401  (charge le banc)
from safe_control_gym.controllers.pid.pid import PID

ici = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = int(os.environ.get('GRAINE', 0)); NDEMO = int(os.environ.get('NDEMO', 30))
TESTS = [900, 901, 902, 903, 904]
INSTANTS = [0, 1, 2, 3, 5, 7, 10, 15, 20, 25, 30]
PLANS = [(0, 2), (4, 5)] if D.DIM == 2 else [(0, 4), (7, 10)]   # (x, z), (θ, θ̇) ; en 3D (x, z), (θ, q)
r = lambda a, n=4: np.round(np.asarray(a, float), n).tolist()


def vol_pilote(env, pilote, rng, p, apprendre=None):
    """Un vol du PID du banc, bruité comme dans drone.demontre ; renvoie états, poussées, sorties de limite."""
    for _ in range(100):
        s, info = env.reset(); s = np.asarray(s, float)
        if bool(((s >= np.asarray(D.LO)) & (s <= np.asarray(D.HI))).all()): break
    pilote.reset(); lo, hi = np.asarray(p['ulo']), np.asarray(p['uhi']); e = (hi - lo)[0] / .2404
    b = np.zeros(len(D.MODES)); sig = e * np.array([.004] + [.0004] * (len(D.MODES) - 1)); X, U, V = [s], [], []
    for t in range(300):
        b = .9 * b + rng.normal(0, sig); u = np.clip(np.asarray(pilote.select_action(s, info), float) + b @ D.MODES, lo, hi)
        s, _, fini, info = env.step(u); s = np.asarray(s, float); X.append(s); U.append(u); V.append(bool(info.get('constraint_violation', 0)))
        if fini: break
    return np.array(X), np.array(U), V


def courbes(nom):
    """Les vols pilotés par le contrôleur, lus dans un journal d'apprentissage de drone.py."""
    f = os.path.join(ici, 'donnees', nom)
    if not os.path.exists(f): return None
    L = []
    for l in open(f):
        m = re.match(r'apprend (\d+) pas (\d+) violations (\d+) garantis (\d+)% dépassée (\d+)% γ ([\d.]+) coût ([\d.]+) agents (\d+)', l)
        if m: L.append(dict(zip(['vol', 'pas', 'violations', 'garantis', 'depassee', 'gamma', 'cout', 'agents'], [float(x) for x in m.groups()])))
    return L


if __name__ == '__main__':
    D.PRIOR = 'aucun'
    env = D.banc(randomized_init=True, seed=G); p = D.parametres(env, D.COEF)
    D.PRIOR = 'faux'; pf = D.parametres(env, D.COEF); D.PRIOR = 'aucun'
    E, o = D.nouveau(**({'N': 2048} if D.DIM == 3 else {}))
    pilote = PID(env_func=lambda: D.banc(randomized_init=False)); rng = np.random.default_rng(G)   # comme drone.py apprend

    # les vols de test : le même pilote, d'autres départs, un autre bruit ; jamais appris
    rt = np.random.default_rng(10_000 + G); tests = []
    for d in TESTS:
        X, U, _ = vol_pilote(D.banc(randomized_init=True, seed=d), pilote, rt, p); tests.append((X, U))
    St = jnp.array(np.concatenate([X[:-1] for X, _ in tests])); Ut = jnp.array(np.concatenate([U for _, U in tests]))
    S2 = np.concatenate([X[1:] for X, _ in tests])
    err_apriori = np.abs(S2 - np.asarray(St))
    sym = jax.jit(jax.vmap(lambda s, u: D.symbolique(pf, s, u)))
    err_faux = np.abs(S2 - np.asarray(sym(St, Ut)))
    faux_agents = None
    if os.path.exists(os.path.join(ici, f'donnees/{D.NOMF}-modele-{G}.npz')):   # le modèle faux et ses agents appris (réglage actuel)
        D.MODELE = ''; Ef, of = D.charge(G); D.PRIOR = 'faux'
        pjf = jax.jit(jax.vmap(lambda s, u: D.pas(Ef, of, pf, s, u, jnp.zeros(D.NX), 1.)[0]))
        faux_agents = np.abs(S2 - np.asarray(pjf(St, Ut))); D.PRIOR = 'aucun'
    debuts = [(i, t) for i, (X, _) in enumerate(tests) for t in range(0, len(X) - 1 - D.T, 10)]

    @jax.jit
    def evalue(E, eps0):
        y, e, g = jax.vmap(lambda s, u: D.pas(E, o, p, s, u, eps0, 1.))(St, Ut); return y, e, g
    plan = jax.jit(lambda E, s0, U, eps0: D.plan(E, o, p, s0, U, eps0, 1.)[0])

    demos, instants, vus = [], [], []
    def photographie(k):
        eps0 = jnp.array(np.quantile(np.concatenate(vus), .95, axis=0)) if vus else jnp.array(err_apriori.max(0))
        y, e, g = evalue(E, eps0); err = np.abs(S2 - np.asarray(y)); e = np.asarray(e); g = np.asarray(g)
        H = []   # l'erreur sur l'horizon : |vrai - prévu| au pas h du plan, moyennée sur les départs
        for i, t in debuts:
            X, U = tests[i]; Sp = np.asarray(plan(E, jnp.array(X[t]), jnp.array(U[t:t + D.T]), eps0)); H.append(np.abs(X[t + 1:t + 1 + D.T] - Sp))
        q = D.regle(E, o, p); eq = r(q['uh'], 4) if q is not p else None
        M = np.asarray(E['M']); ag = []
        for a, b in PLANS:
            mu = np.asarray(E['mu'])[M][:, [a, b]]; S = np.asarray(E['S'])[M][:, [a, b]][:, :, [a, b]]
            ag.append(np.round(np.c_[mu, S[:, 0, 0], S[:, 0, 1], S[:, 1, 1]], 5).tolist())
        instants.append(dict(k=k, agents=K.nb(E), V=np.round(np.sqrt(np.asarray(E['V'])[M]).mean(1), 5).tolist(), carte=ag,
                             err=r(np.median(err, 0), 6), err95=r(np.quantile(err, .95, 0), 6), honnete=r((err <= e + 1e-12).mean(0), 3),
                             gamma=r(g.mean(), 3), couverts=r((g >= .5).mean(), 3), horizon=r(np.median(np.array(H), 0), 5), equilibre=eq))
        print(f'après {k} démonstrations : agents {K.nb(E)}, γ {g.mean():.2f}, honnête {(err <= e).mean():.0%}, équilibre {eq}', flush=True)

    photographie(0)
    for k in range(1, NDEMO + 1):
        E, J = D.demontre(env, E, o, p, pilote, rng)   # exactement comme drone.py apprend (EXPLO=demo)
        X = np.array(J['etats']); A = np.array(J['actions'])
        vus.append(np.abs(X[1:] - X[:-1]))
        demos.append(dict(X=r(X, 3), viol=J['viol'], pas=J['pas'], agents=K.nb(E)))
        if k in INSTANTS: photographie(k)

    sortie = dict(dim=D.DIM, lo=r(D.LO), hi=r(D.HI), but=r(D.BUT), noms=['x', 'ẋ', 'z', 'ż', 'θ', 'θ̇'] if D.DIM == 2 else ['x', 'ẋ', 'y', 'ẏ', 'z', 'ż', 'φ', 'θ', 'ψ', 'p', 'q', 'r'],
                  plans=PLANS, T=D.T, uvrai=float(p['uvrai']), tests=dict(departs=TESTS, pas=int(len(S2))),
                  err_apriori=r(np.median(err_apriori, 0), 6), err_faux=r(np.median(err_faux, 0), 6),
                  err_faux_agents=r(np.median(faux_agents, 0), 6) if faux_agents is not None else None,
                  demos=demos, instants=instants,
                  courbes={k: courbes(f'{D.NOMF}-apprend-{G}{s}.log') for k, s in [('faux', ''), ('hasard', '-agnostique'), ('demo', '-demo')]})
    f, var = ('apprentissage.js', 'APP2') if D.DIM == 2 else ('apprentissage3d.js', 'APP3')
    open(os.path.join(ici, 'page-drone', f), 'w').write(f'const {var} = ' + json.dumps(sortie, separators=(',', ':')) + ';\n')
    print('ok', os.path.getsize(os.path.join(ici, 'page-drone', f)) // 1024, 'Ko')
