"""Rejoue un trajet de la version 4 pour la page : la route (géométrie, voies, intersections, passages, livraisons), le
conducteur seul, puis le partage, avec à chaque pas la scène autour de l'égo (usagers, clignotants, piétons), la manœuvre,
le statut, le jeu de chaque agent contrainte et les criticités. Route de réglage (4), jamais une route de mesure.
usage, depuis scripts/commande :  venv/bin/python vitesse4/page/trace4.py      (ROUTE=4, GRAINE=0)
-> vitesse4/page/donnees4.js
"""
import os, sys, json, numpy as np, jax.numpy as jnp
ici = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(ici)); sys.path.insert(0, os.path.dirname(os.path.dirname(ici)))
import conseil as C, monde as W

G = int(os.environ.get('GRAINE', 0)); ROUTE = int(os.environ.get('ROUTE', 4)); NOM = os.environ.get('NOM', '')   # NOM=-essence avec VEHICULE=essence
r = lambda a, n=2: np.round(np.asarray(a, float), n).tolist()

if __name__ == '__main__':
    D = C.DONNEES
    E0, o = C.nouveau(); z = np.load(f'{D}/vitesse4-modele-{G}{NOM}.npz'); E0 = {k: jnp.array(z[k]) if k in z else E0[k] for k in E0}
    Ea0, oa = C.nouveau_autres(); z = np.load(f'{D}/vitesse4-autres-{G}{NOM}.npz'); Ea0 = {k: jnp.array(z[k]) if k in z else Ea0[k] for k in Ea0}
    A = json.load(open(f'{D}/vitesse4-apprentissage-{G}{NOM}.json'))
    R = W.route(ROUTE); Rg = C.carte(R); p2 = slice(None, None, 2)
    inters = [{**{k: v for k, v in I.items() if k not in ('tc', 'vc')}, **({'tc': r(I['tc'][I['tc'] < 1500], 2), 'vc': r(I['vc'][I['tc'] < 1500], 2)} if 'tc' in I else {})}
              for I in R['inters']]
    route = dict(n=R['n'], x=r(R['x'][p2], 1), y=r(R['y'][p2], 1), z=r(R['z'][p2], 2), cap=r(R['cap'][p2], 4), vlim=r(R['vlim'][p2], 2), vmax=r(Rg['vmax'][p2], 2),
                 imin=np.asarray(R['imin'][p2]).tolist(), imax=np.asarray(R['imax'][p2]).tolist(), inters=inters,
                 passages=[round(P['s'], 1) for P in R['passages']], arrets=[dict(s=round(a['s'], 1), voie=a['voie'], t0=round(a['t0'], 1), t1=round(a['t1'], 1)) for a in R['arrets']],
                 zones=[dict(s0=int(z_['s0']), s1=int(z_['s1']), voies=int(z_['voies']), regime=z_['regime']) for z_ in R['zones']])
    sortie = dict(route=route, dt=W.DT, T=C.T, LV=W.LV, numero=ROUTE, echelle=C.ECHELLE)
    for mode in ('conducteur', 'partage'):
        _, _, J = C.trajet(ROUTE, E0, o, Ea0, oa, A['eps_a_priori'], A['eps_autres'], mode, apprend=mode == 'partage', rng=np.random.default_rng(ROUTE), trace=True, vt=A['valeur_terminale'])
        print(C.resume(J), flush=True)
        J2 = {k: J[k] for k in ('t', 'qui', 'statut', 'viol', 'k', 'cible', 'manoeuvre')}
        J2.update(s=r(J['s'], 2), v=r(J['v'], 3), u=r(J['u'], 3), a=r(J['a'], 3), gamma=r(J['gamma'], 2), gamma_autres=r(J['gamma_autres'], 2),
                  jeux=[{k: round(float(x), 2) for k, x in j.items()} for j in J['jeux']], crit=[{k: round(x, 3) for k, x in c.items()} for c in J['crit']],
                  demandes=J.get('demandes', []), scene=J['scene'], bilan=C.chiffres(J))
        sortie[mode] = J2
    f = os.path.join(ici, f'donnees4{NOM}.js'); open(f, 'w').write(f"const VITESSE4{NOM.upper().replace('-', '_')} = " + json.dumps(sortie, separators=(',', ':')) + ';\n')
    print('ok', os.path.getsize(f) // 1024, 'Ko')
