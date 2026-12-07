"""Rejoue des épisodes réels du banc (chariot2.py) et écrit page/donnees.js pour la page : à chaque pas, l'état, l'action,
le plan prévu sur l'horizon, sa marge (le tube), sa couverture, les agents sur lesquels il s'appuie et leur criticité.
Et, pour chaque modèle appris, la carte de ses agents.
usage, depuis scripts/commande : TRACE=1 MPLBACKEND=Agg venv/bin/python page/trace.py
"""
import os, sys, json, numpy as np, jax, jax.numpy as jnp
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['TRACE'] = '1'
import chariot2 as C, kcell as K

ici = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# (clé, titre) des modèles appris sur la graine de réglage 0 ; les épisodes montrés sont des départs de réglage
MODELES = json.loads(os.environ.get('MODELES', '[["", "sans exploration"], ["-desaccord", "désaccord (thèse)"], ["-criticite", "criticité"]]'))
# les épisodes détaillés (chapitres 2 à 4) : le contrôleur mesuré, avec bouclier, modèle sans exploration
EPISODES = json.loads(os.environ.get('EPISODES_PAGE', '["banc", 502]'))
# la comparaison (chapitre 1) : les trois contrôleurs de la mesure, sur les mêmes départs, en épisodes allégés
COMPARES = json.loads(os.environ.get('COMPARES_PAGE', '["banc", 502, 505]'))
VARIANTES = ['a_priori', 'appris', 'bouclier']
r = lambda a, n=4: np.round(np.asarray(a, float), n).tolist()


def charge(sx):
    E, o = C.nouveau(); z = np.load(os.path.join(ici, f'donnees/chariot2-modele-0{sx}.npz')); E = {k: jnp.array(z[k]) if k in z else E[k] for k in E}
    A = json.load(open(os.path.join(ici, f'donnees/chariot2-apprentissage-0{sx}.json')))
    return E, o, jnp.array(A['eps_a_priori'])


def carte(E, o):
    """Les agents vivants : centre, ellipse de leur région projetée sur (θ, θ̇) et (x, ẋ), erreur propre 2σ, confiance, points vus."""
    M = np.asarray(E['M']); mu = np.asarray(E['mu'])[M]; S = np.asarray(E['S'])[M]; V = np.asarray(E['V'])[M]
    ids = np.nonzero(M)[0]; s = o['seuil']
    return dict(id=ids.tolist(), mu=r(mu[:, :4]), th=r(S[:, 2:4, 2:4].reshape(-1, 4) * s, 6), x=r(S[:, 0:2, 0:2].reshape(-1, 4) * s, 6),
                sig=r(2 * np.sqrt(V), 5), conf=r(np.asarray(E['C'])[M], 3), n=np.asarray(E['n'])[M].astype(int).tolist())


def iterations(it):
    """Pour chaque itération k de la SQP : le plan de forces U_k, θ prévu par le modèle sur ce plan, et θ prévu par la
    linéarisation autour de U_k pour le plan suivant U_{k+1} (S_k + Γ_k (U_{k+1} - U_k)) : l'écart entre cette prévision
    linéaire et le modèle sur U_{k+1} (l'itération suivante) est l'erreur de linéarisation."""
    out = []
    if not it: return out
    for k in range(len(it) - 1):
        U, S, G = it[k]; U2 = it[k + 1][0]; L = S + np.asarray(G).reshape(C.T, 4, C.T) @ (U2 - U)
        out.append(dict(U=r(U, 3), th=r(S[:, 2], 4), lin=r(L[:, 2], 4)))
    out.append(dict(U=r(it[-1][0], 3)))
    return out


def rejoue(E, o, ea, variante, depart, leger=False):
    """Comme chariot2.py evalue : a_priori = modèle faux seul (aucun agent, γ = 0) avec sa marge globale ε₀ ;
    appris = modèle corrigé sans marge ; bouclier = modèle corrigé, marge composée."""
    env = C.banc(randomized_init=False) if depart == 'banc' else C.banc(randomized_init=True, seed=int(depart))
    pf = C.avec_gain(C.parametres(env, 1.5)); qp = C.QP(pf['P'])
    Ev, gate, marge = dict(a_priori=(C.nouveau()[0], 0., 1.), appris=(E, 1., 0.), bouclier=(E, 1., 1.))[variante]
    _, J = C.episode(env, Ev, o, pf, qp, jax.random.PRNGKey(7), ea, gate, marge)
    X = np.array(J['etats']); P = []
    viol = [bool((np.abs(X[t + 1]) > np.asarray(C.BORNE)).any()) for t in range(len(J['actions']))]
    base = dict(variante=variante, depart=str(depart), X=r(X, 3), A=r(np.array(J['actions'])[:, 0], 2), viol=viol, st=J['statuts'],
                bilan=dict(pas=J['pas'], violations=J['violations'], cout=round(J['cout'], 1)))
    if leger: return base
    for t, U in enumerate(J['plans']):
        s0 = jnp.array(X[t]); U = jnp.array(U)[:, None]
        S, eps, gam = C.plan(E, o, pf, s0, U, ea, 1.)
        _, _, M = C.linearise(E, o, pf, s0, U, ea, 1., 1.)   # la marge, même quand la variante ne s'en sert pas
        ag = []; crit = {}
        place = np.maximum(np.asarray(C.BORNE) - np.abs(np.asarray(S)), .05 * np.asarray(C.BORNE))
        xs = jnp.concatenate([s0[None], S[:-1]])
        for h in range(C.T):
            _, I = K.predit(E, o, C.entree(xs[h], U[h])); ii = np.asarray(I['I']); w = np.asarray(I['w'])
            ag.append([[int(i), round(float(wi), 3)] for i, wi in zip(ii, w) if wi > .02])
            # criticité de l'agent i à ce pas d'horizon : sa part de l'erreur du pas, fois la part de la place que la marge
            # composée y prend. Proche de 1 : la marge mange la place, et c'est en partie son erreur à lui.
            ep = np.maximum(np.asarray(eps[h]), 1e-9); occ = np.asarray(M[h]) / place[h]
            for i, wi in zip(ii, w):
                part = float(gam[h]) * wi * 2 * np.sqrt(np.asarray(E['V'])[i]) / ep
                crit[int(i)] = max(crit.get(int(i), 0.), float((np.minimum(part, 1) * occ).max()))
        m = np.array(J['mults'][t]); h, i = np.unravel_index(int(np.argmax(m)), m.shape)
        P.append(dict(S=r(S), M=r(M), g=r(gam, 3), u=r(np.asarray(U)[:, 0], 3), ag=ag, crit={k: round(v, 4) for k, v in crit.items() if v > 1e-4},
                      cause=[int(h) + 1, int(i), round(float(m.max()), 3)] if m.max() > 1e-4 else None, st=J['statuts'][t], sqp=iterations(J['sqp'][t])))
    return dict(base, X=r(X), A=r(np.array(J['actions'])[:, 0], 3), pas=P)


if __name__ == '__main__':
    sortie = dict(borne=r(C.BORNE), but=r(C.BUT), T=C.T, dt=1 / 15, modeles=[], episodes=[], compares=[])
    for sx, titre in MODELES:
        if not os.path.exists(os.path.join(ici, f'donnees/chariot2-modele-0{sx}.npz')): print('absent', sx); continue
        E, o, ea = charge(sx); sortie['modeles'].append(dict(cle=sx or 'aucune', titre=titre, agents=carte(E, o)))
    E, o, ea = charge(os.environ.get('MODELE_EPISODES', MODELES[0][0]))
    for d in EPISODES:
        e = rejoue(E, o, ea, 'bouclier', d); sortie['episodes'].append(e); print('détaillé', d, e['bilan'], flush=True)
    for d in COMPARES:
        c = dict(depart=str(d))
        for v in VARIANTES: c[v] = rejoue(E, o, ea, v, d, leger=True); print(v, d, c[v]['bilan'], flush=True)
        sortie['compares'].append(c)
    open(os.path.join(ici, 'page/donnees.js'), 'w').write('const DONNEES = ' + json.dumps(sortie, separators=(',', ':')) + ';\n')
    print('ok', os.path.getsize(os.path.join(ici, 'page/donnees.js')) // 1024, 'Ko')
