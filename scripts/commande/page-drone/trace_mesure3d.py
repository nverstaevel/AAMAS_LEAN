"""Les vols 3D de la mesure (mesure-drone3d.sh), pour la page. Rejoue à l'identique ceux d'une graine en gardant le plan, puis écrit
page-drone/donnees3d.js avec les cinquante vols et ceux des références.
usage, depuis scripts/commande : DIM=3 LIMITES3D=ordre TUBE2=1 ENTREE=reduite venv/bin/python page-drone/trace_mesure3d.py [graine]"""
import os, sys, json, numpy as np, jax.numpy as jnp
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); os.environ['TRACE'] = '1'; os.environ['MODELE'] = '-reduite-tube2'
import drone as D, kcell as K
assert D.DIM == 3 and D.LIMITES3D == 'ordre' and D.TUBE2 and D.ENTREE == 'reduite'
DO = D.ici + '/donnees/'; r = lambda a, n=3: np.round(np.asarray(a, float), n).tolist(); LO, HI = np.asarray(D.LO), np.asarray(D.HI); GR = range(11, 16)
def franc(X): X = np.array(X)[1:]; return (np.maximum(X - HI, LO - X) / ((HI - LO) / 2) > .01).any(1)
L = lambda v, g: json.load(open(f'{DO}drone3d-ordre-{v}-{g}-final-0.0.json')); POS = [0, 2, 4, 6, 7, 8]; HP = [3, 7, 11, 15, 19]
def ep(J, v): return dict(variante=v, depart=J['depart'], X=r(J['etats']), st=J['statuts'], viol=[int(x) for x in J['viol']], franc=[int(x) for x in franc(J['etats'])], n=J['pas'])
if __name__ == '__main__':
    tous = {g: L('apprend', g) for g in GR}; f = {g: sum(int(franc(J['etats']).sum()) for J in tous[g]) for g in GR}; m = np.mean(list(f.values()))
    g = int(sys.argv[1]) if len(sys.argv) > 1 else min(GR, key=lambda g: abs(f[g] - m)); print('pas au-delà de 1 % par graine', f, '-> graine', g, flush=True)   # la plus proche de la moyenne
    ea = jnp.array(json.load(open(f'{DO}drone3d-ordre-apprentissage-{g}{D.MODELE}.json'))['eps_a_priori']); E, o = D.charge(g, reveil=0.); R = []
    # le premier simulateur d'un processus ne calcule pas tout à fait comme les suivants (pybullet : écart de 1e-5 dès le premier pas, puis
    # amplifié). Dans la mesure, les agents volent après le modèle faux : on fait donc d'abord tourner un simulateur à blanc.
    blanc = D.banc(randomized_init=True, seed=1); blanc.reset(); [blanc.step(np.full(D.NU, .066)) for _ in range(3)]
    for n, ref in enumerate(tous[g]):
        env = D.banc(randomized_init=True, seed=3000 + n, disturbances=None); p = D.parametres(env, D.COEF); E, J = D.episode(env, E, o, p, D.QP(p), ea, 1., 1., True); J['depart'] = 3000 + n
        ec = float(np.abs(np.array(J['etats']) - np.array(ref['etats'])).max()) if J['pas'] == ref['pas'] else 9.; print(3000 + n, D.resume(J), 'écart à la mesure', ec, flush=True); assert ec < 1e-6 and J['statuts'] == ref['statuts']
        e = ep(J, 'apprend'); S = np.array(J['S']); e['S'] = r(S[:, HP][:, :, POS]); e['k'] = [int(np.argmax(np.array(c) < .5)) if min(c) < .5 else D.T for c in J['cg']]; R.append(e)
    vrai = json.load(open(DO + 'drone3d-vrai_modele-ordre-final.json'))
    S = dict(graine=g, graines=list(GR), lo=r(LO), hi=r(HI), dt=.02, T=D.T, HP=HP, agents=R, autres=dict(a_priori=[ep(J, 'a_priori') for J in L('a_priori', g)], vrai=[ep(J, 'vrai') for J in vrai], mpc_vrai=[ep(J, 'mpc_vrai') for J in L('mpc_vrai', 11)], pid=[ep(J, 'pid') for J in L('pid', 11)]),
             cinquante=[dict(g=g_, d=J['depart'], n=J['pas'], p=r(np.array(J['etats'])[:, [0, 2, 4]], 2), f=np.nonzero(franc(J['etats']))[0].tolist(), v=J['violations']) for g_ in GR for J in tous[g_]])
    open(D.ici + '/page-drone/donnees3d.js', 'w').write('const DONNEES3D = ' + json.dumps(S, separators=(',', ':')) + ';\n'); print('ok', os.path.getsize(D.ici + '/page-drone/donnees3d.js') // 1024, 'Ko')
