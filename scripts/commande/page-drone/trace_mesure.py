"""Les vols de la mesure, pour la page. Rejoue à l'identique (même modèle, mêmes départs, dans l'ordre : les agents apprennent d'un
vol à l'autre) des vols de la mesure finale, en gardant cette fois le plan et sa marge ; vérifie que les états rejoués sont ceux
de la mesure. Avec VENT, vole les variantes sous le vent avec la même version du contrôleur.
usage, depuis scripts/commande, une graine par processus :
    TUBE2=1 ENTREE=reduite venv/bin/python page-drone/trace_mesure.py calme 16 10       (graine, nombre de départs depuis 3000)
    TUBE2=1 ENTREE=reduite venv/bin/python page-drone/trace_mesure.py vent 16 500       (graine, départ)
écrit donnees/page-drone-<calme|vent>-<graine>[-<départ>].json ; puis page-drone/donnees_mesure.py écrit les données de la page."""
import os, sys, json, numpy as np, jax.numpy as jnp
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['TRACE'] = '1'; os.environ['MODELE'] = '-reduite-tube2'
import drone as D, kcell as K
ici = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); r = lambda a, n=4: np.round(np.asarray(a, float), n).tolist()
assert D.TUBE2 and D.ENTREE == 'reduite'
def ep(J, v, d, E): return dict(variante=v, depart=d, X=r(J['etats']), A=r(J['actions']), st=J['statuts'], viol=[bool(x) for x in J['viol']], err=J['err'], eps=J['eps'],
                             gam=J['gam'], reveils=J['reveils'], S=J['S'], M=J['M'], cg=J['cg'], agents=[0, K.nb(E)], bilan=dict(pas=J['pas'], violations=J['violations'], cout=round(J['cout'], 1)))
if __name__ == '__main__':
    quoi, g, x = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    ea = jnp.array(json.load(open(f'{ici}/donnees/drone-apprentissage-{g}{D.MODELE}.json'))['eps_a_priori'])
    if quoi == 'calme':
        ref = json.load(open(f'{ici}/donnees/drone-apprend-{g}-final-0.0.json')); E, o = D.charge(g, reveil=0.); R = []
        for n in range(x):
            env = D.banc(randomized_init=True, seed=3000 + n, disturbances=None); p = D.parametres(env, D.COEF); n0 = K.nb(E)
            E, J = D.episode(env, E, o, p, D.QP(p), ea, 1., 1., True); e = ep(J, 'apprend', 3000 + n, E); e['agents'][0] = n0; R.append(e)
            m = min(len(J['etats']), len(ref[n]['etats'])); e['ecart'] = float(np.abs(np.array(J['etats'])[:m] - np.array(ref[n]['etats'])[:m]).max())
            print(g, 3000 + n, D.resume(J), 'écart à la mesure', e['ecart'], 'pas', J['pas'], ref[n]['pas'], flush=True)
            json.dump(R, open(f'{ici}/donnees/page-drone-calme-{g}.json', 'w'))
    else:
        R = []
        for v in ('fige', 'apprend', 'oubli'):
            E, o = D.charge(g, reveil=2. if v == 'oubli' else 0.); n0 = K.nb(E)
            env = D.banc(randomized_init=True, seed=x, disturbances={'dynamics': [dict(disturbance_func='step', magnitude=[.02, 0.], step_offset=20)]}); p = D.parametres(env, D.COEF)
            E, J = D.episode(env, E, o, p, D.QP(p), ea, 1., 1., v != 'fige'); e = ep(J, v, x, E); e['agents'][0] = n0; R.append(e)
            print('vent', g, x, v, D.resume(J), flush=True); json.dump(R, open(f'{ici}/donnees/page-drone-vent-{g}-{x}.json', 'w'))
