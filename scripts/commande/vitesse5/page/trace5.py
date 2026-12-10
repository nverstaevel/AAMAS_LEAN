"""Rejoue un trajet de la version 5 pour la page : la route (comme la version 4), l'environnement (plaques mouillées, vent),
le conducteur seul puis le partage, au pas de 0,1 s : la position latérale vraie, le volant, l'accélération latérale,
l'adhérence utilisée, qui conduit, les deux statuts (plan lent, volant), les criticités, le plan du volant avec sa marge,
et la scène autour (toutes les 0,5 s). Route de réglage (4), jamais une route de mesure.
usage, depuis scripts/commande :  venv/bin/python vitesse5/page/trace5.py      (ROUTE=4, GRAINE=0, AGENTS=v5 ou depart)
-> vitesse5/page/donnees5.js
"""
import os, sys, json, numpy as np
ici = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(ici))
import conseil as C
W, C4 = C.W, C.C4
G = int(os.environ.get('GRAINE', 0)); ROUTE = int(os.environ.get('ROUTE', 4))
r = lambda a, n=2: np.round(np.asarray(a, float), n).tolist()

if __name__ == '__main__':
    mod = C.charge_v5(G) if os.environ.get('AGENTS', 'v5') == 'v5' else C.charge_agents(G)
    M0 = W.Monde(ROUTE, vehicule=C4.VEHICULE); R = M0.R; Rg = C4.carte(R); p2 = slice(None, None, 2)
    inters = [{**{k: v for k, v in I.items() if k not in ('tc', 'vc')}, **({'tc': r(I['tc'][I['tc'] < 1500], 2), 'vc': r(I['vc'][I['tc'] < 1500], 2)} if 'tc' in I else {})}
              for I in R['inters']]
    route = dict(n=R['n'], x=r(R['x'][p2], 1), y=r(R['y'][p2], 1), z=r(R['z'][p2], 2), cap=r(R['cap'][p2], 4), vlim=r(R['vlim'][p2], 2), vmax=r(Rg['vmax'][p2], 2),
                 imin=np.asarray(R['imin'][p2]).tolist(), imax=np.asarray(R['imax'][p2]).tolist(), inters=inters,
                 passages=[round(P['s'], 1) for P in R['passages']], arrets=[dict(s=round(a['s'], 1), voie=a['voie'], t0=round(a['t0'], 1), t1=round(a['t1'], 1)) for a in R['arrets']],
                 zones=[dict(s0=int(z_['s0']), s1=int(z_['s1']), voies=int(z_['voies']), regime=z_['regime']) for z_ in R['zones']])
    mu = M0.Rv['mu']; d = np.diff(np.concatenate([[0], (mu < .99).astype(int), [0]])); a_, b_ = np.where(d == 1)[0], np.where(d == -1)[0]
    mouille = [[int(x), int(y), round(float(mu[x]), 2)] for x, y in zip(a_, b_) if x < R['n']]
    sortie = dict(route=route, mouille=mouille, dt=W.DT, dtl=C.DTL, T=C.T, TL=C.TL, LV=W.LV, numero=ROUTE, echelle=C4.ECHELLE)
    for mode in ('conducteur', 'partage'):
        _, J = C.trajet(ROUTE, mod, mode, apprend=mode == 'partage', rng=np.random.default_rng(ROUTE), trace=True, tmax=float(os.environ.get('TMAX', 1200)))
        print(C.resume(J), flush=True)
        sc = J['scene']; si = np.searchsorted([q['i'] for q in sc], np.arange(len(J['t'])), side='right') - 1
        lents = [i for i, l in enumerate(J['lent']) if l]; viol = [[] for _ in J['t']]
        for i in lents:   # un pas lent hors sûreté : marqué sur ses 5 pas rapides
            for j in range(max(0, i - C.NL + 1), i + 1): viol[j] = J['viol'][i] or []
        J2 = dict(t=r(J['t'], 1), s=r(J['s'], 2), v=r(J['v'], 2), y=r(J['y'], 3), epsi=r(J['epsi'], 3), da=r(J['da'], 3), ay=r(J['ay'], 2), ax=r(J['ax'], 2),
                  adh=r(J['adh'], 2), mu=r(J['mu'], 2), vent=r(J['vent'], 0), k=J['k'], clign=J['clign'], cible=[m[1] if m else None for m in J['man']],
                  qui=J['qui'], statut=J['statut'], statut_v=J['statut_v'], viol=viol, si=si.tolist(),
                  crit=[{k: round(x, 2) for k, x in c.items()} for c in J['crit']], jeux_v=J['jeux_v'],
                  demandes=J.get('demandes', []), aides=[i for i, _ in J.get('aide_i', [])],
                  scene=[{**q, 'clign': None} for q in sc], bilan=C.chiffres(J))
        if 'plan_v' in J:
            off = len(J['t']) - len(J['plan_v'])
            J2['plan_v'] = [None] * off + [dict(y=r(p['y'][::2], 2), M=r(p['Mey'][::2], 2)) for p in J['plan_v']]
        sortie[mode] = J2
    f = os.path.join(ici, 'donnees5.js'); open(f, 'w').write('const VITESSE5 = ' + json.dumps(sortie, separators=(',', ':')) + ';\n')
    print('ok', os.path.getsize(f) // 1024, 'Ko')
