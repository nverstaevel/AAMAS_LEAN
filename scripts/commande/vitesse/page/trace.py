"""Rejoue un trajet pour la page : la route (géométrie, limitations, intersections), le conducteur seul, puis le partage
(le système recommande, le conducteur suit ou reprend la main), avec à chaque pas le plan, sa marge, sa couverture, les
criticités et les demandes de main. Les agents apprennent en route, comme en vrai.
usage, depuis scripts/commande :  VEHICULE=ve|essence venv/bin/python vitesse/page/trace.py      (ROUTE=4, GRAINE=0, NOM=)
-> vitesse/page/donnees-ve.js ou donnees-essence.js
"""
import os, sys, json, numpy as np, jax.numpy as jnp
ici = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(ici)); sys.path.insert(0, os.path.dirname(os.path.dirname(ici)))
import conseil as C, monde as W, kcell as K

G = int(os.environ.get('GRAINE', 0)); NOM = os.environ.get('NOM', ''); ROUTE = int(os.environ.get('ROUTE', 4))
r = lambda a, n=2: np.round(np.asarray(a, float), n).tolist()

if __name__ == '__main__':
    E0, o = C.nouveau(); z = np.load(os.path.join(C.DONNEES, f'vitesse-modele-{G}{NOM}.npz')); E0 = {k: jnp.array(z[k]) if k in z else E0[k] for k in E0}
    A = json.load(open(os.path.join(C.DONNEES, f'vitesse-apprentissage-{G}{NOM}.json'))); eps0 = A['eps_a_priori']; vt = A.get('valeur_terminale', [0., 0.])
    R = W.route(ROUTE); Rg = C.carte(R); pas2 = slice(None, None, 2)
    # les voitures qui croisent : leurs passages pendant le trajet seulement (la page les dessine d'après ces instants)
    inters = [{**{k: v for k, v in I.items() if k not in ('tc', 'vc')}, **({'tc': r(I['tc'][I['tc'] < 1500], 2), 'vc': r(I['vc'][I['tc'] < 1500], 2)} if 'tc' in I else {})} for I in R['inters']]
    route = dict(n=R['n'], x=r(R['x'][pas2], 1), y=r(R['y'][pas2], 1), z=r(R['z'][pas2], 2), cap=r(R['cap'][pas2], 4),
                 kappa=r(R['kappa'][pas2], 4), vlim=r(R['vlim'][pas2], 2), vmax=r(Rg['vmax'][pas2], 2), vdes=r(Rg['vdes'][pas2], 2), inters=inters,
                 passages=[round(P['s'], 1) for P in R['passages']])
    sortie = dict(route=route, dt=W.DT, T=C.T, graine=G, numero=ROUTE, vehicule=C.VEHICULE, journal=A.get('journaux', []))
    for mode in ('conducteur', 'partage'):
        _, J = C.trajet(ROUTE, E0, o, eps0, mode, apprend=mode == 'partage', rng=np.random.default_rng(ROUTE), trace=True, vt=vt)
        print(C.resume(J), flush=True)
        J2 = {k: J[k] for k in ('t', 'qui', 'statut', 'viol', 'serrees')}
        J2.update(s=r(J['s'], 2), v=r(J['v'], 3), u=r(J['u'], 3), e=r(J['e'], 3), a=r(J['a'], 3), gamma=r(J['gamma'], 2),
                  err=r(J['err'], 4), eps=r(J['eps'], 4), devant=[r(d, 2) if d else None for d in J['devant']],
                  crit=[{k: round(v, 3) for k, v in c.items()} for c in J['crit']], demandes=J.get('demandes', []), plan=J.get('plan'),
                  pietons=J['pietons'], cede=J['cede'], rapport=J['rapport'],
                  bilan=C.chiffres(J))
        sortie[mode] = J2
    f = os.path.join(ici, f'donnees-{C.VEHICULE}.js'); open(f, 'w').write(f'const VITESSE_{C.VEHICULE.upper()} = ' + json.dumps(sortie, separators=(',', ':')) + ';\n')
    print('ok', os.path.getsize(f) // 1024, 'Ko')
