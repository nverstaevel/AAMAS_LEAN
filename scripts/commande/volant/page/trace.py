"""Rejoue un trajet du volant pour la page : la route (géométrie, courbure, plaques mouillées, dévers), le conducteur seul,
puis le partage, avec à chaque pas l'écart à la voie, le cap, l'angle des roues, l'accélération latérale, qui conduit, le
statut, les criticités, et le plan (écarts prévus et leur marge). Route de réglage (4), jamais une route de mesure.
usage, depuis scripts/commande :  venv/bin/python volant/page/trace.py      (ROUTE=4, GRAINE=0)  -> volant/page/donnees-volant.js
"""
import os, sys, json, numpy as np, jax.numpy as jnp
ici = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(ici)); sys.path.insert(0, os.path.dirname(os.path.dirname(ici)))
import conseil as C, monde as W

G = int(os.environ.get('GRAINE', 0)); ROUTE = int(os.environ.get('ROUTE', 4))
r = lambda a, n=2: np.round(np.asarray(a, float), n).tolist()

if __name__ == '__main__':
    D = C.DONNEES
    E0, o = C.nouveau(); z = np.load(f'{D}/volant-modele-{G}.npz'); E0 = {k: jnp.array(z[k]) if k in z else E0[k] for k in E0}
    A = json.load(open(f'{D}/volant-apprentissage-{G}.json'))
    R = W.route(ROUTE); n = R['n'] + 200; cap = np.concatenate([[0.], np.cumsum(R['kappa'][:n - 1])])
    x = np.cumsum(np.cos(cap)); y = np.cumsum(np.sin(cap)); p2 = slice(0, n, 2)
    route = dict(n=R['n'], x=r(x[p2], 2), y=r(y[p2], 2), cap=r(cap[p2], 4), kappa=r(R['kappa'][:n][p2], 5), mu=r(R['mu'][:n][p2], 2),
                 devers=r(R['devers'][:n][p2], 3), v=r(R['v'][:n][p2], 2))
    sortie = dict(route=route, dt=W.DT, T=C.T, voie=W.VOIE, largeur=W.LARGEUR, ymax=W.YMAX, alat=C.ALAT, secousse=C.SECOUSSE, numero=ROUTE)
    for mode in ('conducteur', 'partage'):
        _, J = C.trajet(ROUTE, E0, o, A['eps_a_priori'], mode, apprend=mode == 'partage', rng=np.random.default_rng(ROUTE), trace=True)
        print(C.resume(J), flush=True)
        J2 = dict(t=r(J['t'], 1), s=r(J['s'], 2), ey=r(J['ey'], 3), epsi=r(J['epsi'], 4), v=r(J['v'], 2), da=r(J['da'], 4), u=r(J['u'], 4),
                  ay=r(J['ay'], 2), j=r(J['j'], 2), qui=J['qui'], statut=J['statut'], viol=J['viol'], gamma=r(J['gamma'], 2),
                  crit=[{k: round(v, 3) for k, v in c.items()} for c in J['crit']], demandes=J.get('demandes', []), bilan=C.chiffres(J))
        if 'plan' in J: J2['plan'] = [dict(ey=r(p['ey'], 3), Mey=r(p['Mey'], 3)) for p in J['plan']]
        sortie[mode] = J2
    f = os.path.join(ici, 'donnees-volant.js'); open(f, 'w').write('const VOLANT = ' + json.dumps(sortie, separators=(',', ':')) + ';\n')
    print('ok', os.path.getsize(f) // 1024, 'Ko')
