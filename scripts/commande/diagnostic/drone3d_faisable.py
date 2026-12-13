"""La tâche 3D du banc est-elle faisable ? Notre contrôleur (même SQP) avec le VRAI modèle (COEF=1), sans agents ni marge : une référence
idéale, sur des départs de réglage. usage : DIM=3 COEF=1 DEPARTS=500,501 venv/bin/python diagnostic/drone3d_faisable.py"""
import os, sys, json, time, numpy as np, jax.numpy as jnp
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import drone as D
R = []
for d in map(int, os.environ.get('DEPARTS', '500').split(',')):
    t0 = time.time(); env = D.banc(randomized_init=True, seed=d); p = D.parametres(env, D.COEF); E, o = D.nouveau()
    _, J = D.episode(env, E, o, p, D.QP(p), jnp.zeros(D.NX), 0., 0., False); X = np.array(J['etats'][1:]); out = (X < np.asarray(D.LO)) | (X > np.asarray(D.HI)); J['depart'] = d; R.append(J)
    print(d, D.resume(J), 'sorties par variable', out.sum(0).tolist(), 'fin', X[-1].round(2).tolist(), f'{time.time() - t0:.0f}s', flush=True)
json.dump(R, open(os.path.join(D.ici, f'donnees/drone3d-vrai_modele{os.environ.get("ETIQUETTE", "-reglage")}.json'), 'w'))
