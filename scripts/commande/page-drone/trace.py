"""Rejoue des vols réels du drone (drone.py) sous le vent et écrit les données de la page : à chaque pas, l'état, les
poussées, le statut, l'erreur réelle et l'erreur annoncée, la couverture, les réveils des agents, et le plan prévu avec sa
marge. Toutes les équipes partent du même départ, dans le même vent ; chacune avec son modèle appris.
Une équipe s'écrit « variante » (modèle faux), « variante:agnostique » (a priori « rien ne bouge », premières données tirées au
hasard, drone-modele-…-agnostique) ou « variante:demo » (a priori « rien ne bouge », premières données montrées par le PID du banc,
drone-modele-…-demo).
usage, depuis scripts/commande :
    venv/bin/python page-drone/trace.py            -> page-drone/donnees.js   (2D)
    DIM=3 venv/bin/python page-drone/trace.py      -> page-drone/donnees3d.js (3D)
    (DEPART=500, VENT=0.02, DEBUT=20, VARIANTES='["fige", "apprend", "oubli", "apprend:agnostique", "apprend:demo"]')
"""
import os, sys, json, numpy as np, jax.numpy as jnp
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ['TRACE'] = '1'
import drone as D, kcell as K

ici = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = int(os.environ.get('GRAINE', 0)); DEPART = int(os.environ.get('DEPART', 500))
F = float(os.environ.get('VENT', .02)); DEBUT = int(os.environ.get('DEBUT', 20))
VARIANTES = json.loads(os.environ.get('VARIANTES', '["fige", "apprend", "oubli", "apprend:agnostique", "apprend:demo"]'))
r = lambda a, n=4: np.round(np.asarray(a, float), n).tolist()
FAUX = D.MODELE   # suffixe du modèle faux appris (MODELE=-e10, par exemple)

if __name__ == '__main__':
    sortie = dict(dim=D.DIM, lo=r(D.LO), hi=r(D.HI), but=r(D.BUT), T=D.T, dt=.02, vent=dict(F=F, debut=DEBUT), depart=DEPART, graine=G,
                  modele=FAUX, episodes=[])
    for nom in VARIANTES:
        v, _, prior = nom.partition(':')
        D.PRIOR, D.MODELE = ('aucun', '-' + prior) if prior else ('faux', FAUX)
        ea = jnp.array(json.load(open(os.path.join(ici, f'donnees/{D.NOMF}-apprentissage-{G}{D.MODELE}.json')))['eps_a_priori'])
        N = len(np.load(os.path.join(ici, f'donnees/{D.NOMF}-modele-{G}{D.MODELE}.npz'))['M'])   # la taille de la population sauvée (2048 pour la démonstration 3D)
        E, o = D.charge(G, N=N, reveil=float(os.environ.get('REVEIL', 2.)) if v == 'oubli' else 0.)
        env = D.banc(randomized_init=True, seed=DEPART, disturbances={'dynamics': [dict(disturbance_func='step', magnitude=[F] + [0.] * (D.DIM - 1), step_offset=DEBUT)]})
        p = D.parametres(env, D.COEF)
        if D.PRIOR == 'aucun': p = D.regle(E, o, p)
        qp = D.QP(p); n0 = K.nb(E)
        E, J = D.episode(env, E, o, p, qp, ea, 1., 1., apprend=v != 'fige')
        sortie['episodes'].append(dict(variante=nom, X=r(J['etats']), A=r(J['actions'], 4), st=J['statuts'], viol=[bool(x) for x in J['viol']],
                                       err=J['err'], eps=J['eps'], gam=J['gam'], reveils=J['reveils'], S=J['S'], M=J['M'], cg=J['cg'],
                                       eps0=r(ea, 5), agents=[n0, K.nb(E)], bilan=dict(pas=J['pas'], violations=J['violations'], cout=round(J['cout'], 1), sautes=J['sautes'])))
        print(nom, D.resume(J), flush=True)
    sortie['eps0'] = sortie['episodes'][0]['eps0']
    f, var = ('donnees.js', 'DONNEES') if D.DIM == 2 else ('donnees3d.js', 'DONNEES3D')
    open(os.path.join(ici, 'page-drone', f), 'w').write(f'const {var} = ' + json.dumps(sortie, separators=(',', ':')) + ';\n')
    print('ok', os.path.getsize(os.path.join(ici, 'page-drone', f)) // 1024, 'Ko')
