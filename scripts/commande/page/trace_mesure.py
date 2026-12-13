"""Les épisodes de la mesure, pour la page du chariot. Rejoue à l'identique, dans l'ordre de la mesure (mesure-secours.sh), les
épisodes du bouclier puis de l'hybride d'une graine, en gardant les plans ; les forces de GP-MPC sont celles qu'on a enregistrées
(pas de réapprentissage). Vérifie que les états rejoués sont ceux de la mesure. Écrit page/donnees_mesure.js et met dans donnees.js
les épisodes détaillés de la version mesurée (les cartes de « Apprendre là où c'est critique » y restent celles du réglage).
usage, depuis scripts/commande : TUBE2=1 MPLBACKEND=Agg venv/bin/python page/trace_mesure.py"""
import os, sys, json, numpy as np, jax, jax.numpy as jnp
P = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(P)); sys.path.insert(0, P); os.environ['TRACE'] = '1'
import chariot2 as C, kcell as K, trace as TR
assert C.TUBE2
DO = os.path.join(P, '../donnees/'); G = 16; GR = [16, 17, 19, 20]; DEP = list(range(3000, 3010)); L = np.array([2, 2, .18, 2]); r = TR.r
DETAIL = [('bouclier', 3001), ('bouclier', 3003), ('hybride', 3003), ('bouclier', 3005), ('hybride', 3005)]   # dans les limites, le pire parti dedans, parti dehors
lit = lambda v, g, s='secours': json.load(open(f'{DO}chariot2-{v}-{g}-tube2-{s}.json'))
franc = lambda X: np.nonzero((np.abs(np.array(X)[1:]) / L - 1).max(1) > .01)[0].tolist()
def viol(X): return [bool(x) for x in (np.abs(np.array(X)[1:]) > np.asarray(C.BORNE)).any(1)]
def leger(v, d, J): return dict(variante=v, depart=str(d), X=r(J['etats'], 3), A=r(np.array(J['actions'])[:, 0], 2), viol=viol(J['etats']), st=J['statuts'],
                                bilan=dict(pas=J['pas'], violations=J['violations'], cout=round(J['cout'], 1)))

def detaille(E, o, ea, pf, v, d, J):
    """Comme trace.rejoue, sur un épisode déjà rejoué."""
    X = np.array(J['etats']); out = []
    for t, U in enumerate(J['plans']):
        s0 = jnp.array(X[t]); U = jnp.array(U)[:, None]; S, eps, gam = C.plan(E, o, pf, s0, U, ea, 1.); _, _, M = C.linearise(E, o, pf, s0, U, ea, 1., 1.)
        ag = []; crit = {}; place = np.maximum(np.asarray(C.BORNE) - np.abs(np.asarray(S)), .05 * np.asarray(C.BORNE)); xs = jnp.concatenate([s0[None], S[:-1]])
        for h in range(C.T):
            _, I = K.predit(E, o, C.entree(xs[h], U[h])); ii = np.asarray(I['I']); w = np.asarray(I['w']); ag.append([[int(i), round(float(wi), 3)] for i, wi in zip(ii, w) if wi > .02])
            ep = np.maximum(np.asarray(eps[h]), 1e-9); occ = np.asarray(M[h]) / place[h]
            for i, wi in zip(ii, w): crit[int(i)] = max(crit.get(int(i), 0.), float((np.minimum(float(gam[h]) * wi * 2 * np.sqrt(np.asarray(E['V'])[i]) / ep, 1) * occ).max()))
        m = np.array(J['mults'][t]); h, i = np.unravel_index(int(np.argmax(m)), m.shape)
        out.append(dict(S=r(S, 3), M=r(M, 3), g=r(gam, 2), ag=ag, crit={k: round(x, 3) for k, x in crit.items() if x > 1e-3},
                        cause=[int(h) + 1, int(i), round(float(m.max()), 3)] if m.max() > 1e-4 else None, st=J['statuts'][t], sqp=TR.iterations(J['sqp'][t])))
    e = leger(v, d, J); e.update(X=r(X), pas=out)
    if v == 'hybride': e['secours'] = J['secours']
    return e

if __name__ == '__main__':
    E, o = C.nouveau(); z = np.load(f'{DO}chariot2-modele-{G}-tube2.npz'); E = {k: jnp.array(z[k]) if k in z else E[k] for k in E}
    ea = jnp.array(json.load(open(f'{DO}chariot2-apprentissage-{G}-tube2.json'))['eps_a_priori'])
    pf = C.avec_gain(C.parametres(C.banc(randomized_init=True, seed=G), 1.5)); qp = C.QP(pf['P']); det = {}; ecarts = []
    for v in ('bouclier', 'hybride'):
        cle = jax.random.PRNGKey(G); ref = lit(v, G)
        for n, d in enumerate(DEP):
            cle, k = jax.random.split(cle)
            if v == 'hybride':
                t = [0]; A = ref[n]['actions']; sec = ref[n]['secours']; ou = iter([i for i, x in enumerate(sec) if x])
                C.SECOURS = (lambda ob, inf, A=A, ou=ou: np.atleast_1d(A[next(ou)]), lambda: None)
            else: C.SECOURS = None
            try: _, J = C.episode(C.banc(randomized_init=True, seed=d), E, o, pf, qp, k, ea, 1., 1.)
            except StopIteration: print(v, d, 'le rejeu demande la main ailleurs que la mesure', flush=True); ecarts.append(9.); continue
            a, b = np.array(J['etats']), np.array(ref[n]['etats']); m = min(len(a), len(b)); e = float(np.abs(a[:m] - b[:m]).max()) + 10 * (len(a) != len(b)); ecarts.append(e)
            print(v, d, 'pas', J['pas'], ref[n]['pas'], 'écart', e, 'statuts', J['statuts'] == ref[n]['statuts'], flush=True)
            if (v, d) in DETAIL: det[v, d] = detaille(E, o, ea, pf, v, d, J)
    print('écart max', max(ecarts))
    V = ('bouclier', 'gp_mpc', 'hybride')
    quarante = {v: [dict(g=g, d=d, n=J['pas'], x=r(np.array(J['etats'])[:, 0], 3), th=r(np.array(J['etats'])[:, 2], 3), f=franc(J['etats'])) for g in GR for d, J in zip(DEP, lit(v, g))] for v in V}
    for v in V: print(v, 'pas au-delà de 1 %', sum(len(q['f']) for q in quarante[v]), 'épisodes', sum(bool(q['f']) for q in quarante[v]))
    S = {g: sum(J['violations'] for J in lit('a_priori', g, 'final2')) for g in range(11, 16)}; gf = min(S, key=lambda g: abs(S[g] - np.mean(list(S.values())))); print('modèle faux', S, 'graine', gf)
    comp = [{**{v: leger(v, d, lit(v, G)[n]) for v in V}, 'a_priori': leger('a_priori', d, lit('a_priori', gf, 'final2')[n])} for n, d in enumerate(DEP)]
    for n in range(10):
        comp[n]['hybride']['secours'] = lit('hybride', G)[n]['secours']; comp[n]['depart'] = str(DEP[n])
        assert np.allclose(comp[n]['a_priori']['X'][0], comp[n]['hybride']['X'][0])
    open(P + '/donnees_mesure.js', 'w').write('const MESURES = ' + json.dumps(dict(graine=G, graines=GR, graine_faux=gf, quarante=quarante), separators=(',', ':')) + ';\n')
    s = open(P + '/donnees.js').read(); D = json.loads(s[s.index('= ') + 2:].rstrip().rstrip(';'))
    D['modele_mesure'] = dict(cle='mesure', titre=f'graine {G}, tube appris', agents=TR.carte(E, o)); D['episodes'] = [det[k] for k in DETAIL if k in det]; D['compares'] = comp
    if max(ecarts) < 1e-6: open(P + '/donnees.js', 'w').write('const DONNEES = ' + json.dumps(D, separators=(',', ':')) + ';\n'); print('ok', os.path.getsize(P + '/donnees.js') // 1024, 'Ko')
    else: print('rejeu différent de la mesure : donnees.js non écrit')
