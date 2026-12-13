"""Rejoue un trajet de la dernière mesure de la version 5 (routes 66 à 75) pour la page : la route, l'environnement (plaques
mouillées, vent), puis trois conduites au pas de 0,1 s : le conducteur seul, le partage, et le partage avec préavis (PREAVIS=1).
Pour chacune : la position latérale vraie, le volant, l'accélération latérale, l'adhérence utilisée, qui conduit, les deux statuts,
les criticités, le plan du volant avec sa marge, et la scène autour (toutes les 0,5 s). Chaque trajet est comparé aux chiffres de
la mesure (donnees/vitesse5-mesure-0-{ref,pv}-{66,71}.json) ; l'écart est noté dans la sortie (cle « identique »).
Les solveurs (cvxpy) gardent leur dernière solution d'un trajet à l'autre : pour retomber sur la mesure, on rejoue les cinq routes d'un
lot dans un seul processus et dans l'ordre de la mesure, les deux partages dans deux processus séparés, comme elle.
usage, depuis scripts/commande :  LOT=66 VARIANTE=ref venv/bin/python vitesse5/page/trace5.py      (tout : trace5.sh)
-> donnees/trace5-<route>-<conduite>.json, que page/range5.py met en forme pour la page.
"""
import os, sys, json, numpy as np
ici = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(ici))
import conseil as C
W, C4 = C.W, C.C4
G = int(os.environ.get('GRAINE', 0)); LOT = int(os.environ.get('LOT', 66)); VARIANTE = os.environ.get('VARIANTE', 'ref')
r = lambda a, n=2: np.round(np.asarray(a, float), n).tolist()

def rejoue(ROUTE):
    ref = next(q for q in json.load(open(f'{C.DONNEES}/vitesse5-mesure-{G}-{VARIANTE}-{LOT}.json')) if q['route'] == ROUTE)
    MODES = dict(conducteur=('conducteur', False, ref['conducteur']), partage=('partage', False, ref['partage'])) if VARIANTE == 'ref' else dict(preavis=('partage', True, ref['partage']))
    M0 = W.Monde(ROUTE, vehicule=C4.VEHICULE); R = M0.R; Rg = C4.carte(R); p2 = slice(None, None, 2)
    inters = [{**{k: v for k, v in I.items() if k not in ('tc', 'vc')}, **({'tc': r(I['tc'][I['tc'] < 1500], 2), 'vc': r(I['vc'][I['tc'] < 1500], 2)} if 'tc' in I else {})}
              for I in R['inters']]
    route = dict(n=R['n'], x=r(R['x'][p2], 1), y=r(R['y'][p2], 1), z=r(R['z'][p2], 2), cap=r(R['cap'][p2], 4), vlim=r(R['vlim'][p2], 2), vmax=r(Rg['vmax'][p2], 2),
                 imin=np.asarray(R['imin'][p2]).tolist(), imax=np.asarray(R['imax'][p2]).tolist(), inters=inters,
                 passages=[round(P['s'], 1) for P in R['passages']], arrets=[dict(s=round(a['s'], 1), voie=a['voie'], t0=round(a['t0'], 1), t1=round(a['t1'], 1)) for a in R['arrets']],
                 zones=[dict(s0=int(z_['s0']), s1=int(z_['s1']), voies=int(z_['voies']), regime=z_['regime']) for z_ in R['zones']])
    mu = M0.Rv['mu']; d = np.diff(np.concatenate([[0], (mu < .99).astype(int), [0]])); a_, b_ = np.where(d == 1)[0], np.where(d == -1)[0]
    mouille = [[int(x), int(y), round(float(mu[x]), 2)] for x, y in zip(a_, b_) if x < R['n']]
    route_ = dict(route=route, mouille=mouille, dt=W.DT, dtl=C.DTL, T=C.T, TL=C.TL, LV=W.LV, numero=ROUTE, echelle=C4.ECHELLE)
    for nom, (mode, pv, ref) in MODES.items():
        mod = C.charge_v5(G); C.cf_charge(); C.PREAVIS = pv   # comme dans la mesure : les mêmes agents au départ de chaque trajet
        _, J = C.trajet(ROUTE, mod, mode, apprend=mode == 'partage', rng=np.random.default_rng(ROUTE), trace=True)
        ch = C.chiffres(J); memes = all(abs(ch[k] - ref[k]) < 1e-9 for k in ('duree', 'distance', 'systeme', 'garantis', 'garantis_v', 'hors_surete', 'hors_surete_systeme', 'sorties', 'demandes'))
        print(nom, C.resume(J), '| identique à la mesure' if memes else f"| DIFFÉRENT de la mesure : {ref['hors_surete']} ({ref['hors_surete_systeme']}), {ref['duree']:.1f} s", flush=True)
        sc = J['scene']; si = np.searchsorted([q['i'] for q in sc], np.arange(len(J['t'])), side='right') - 1
        lents = [i for i, l in enumerate(J['lent']) if l]; viol = [[] for _ in J['t']]
        for i in lents:   # un pas lent hors sûreté : marqué sur ses 5 pas rapides
            for j in range(max(0, i - C.NL + 1), i + 1): viol[j] = J['viol'][i] or []
        J2 = dict(t=r(J['t'], 1), s=r(J['s'], 2), v=r(J['v'], 2), y=r(J['y'], 3), epsi=r(J['epsi'], 3), da=r(J['da'], 3), ay=r(J['ay'], 2), ax=r(J['ax'], 2),
                  adh=r(J['adh'], 2), mu=r(J['mu'], 2), vent=r(J['vent'], 0), k=J['k'], clign=J['clign'], cible=[m[1] if m else None for m in J['man']],
                  qui=J['qui'], statut=J['statut'], statut_v=J['statut_v'], viol=viol, si=si.tolist(),
                  crit=[{k: round(x, 2) for k, x in c.items()} for c in J['crit']],
                  demandes=J.get('demandes', []), alertes=[dict(t0=round(a['t'], 1), t1=round(a['t'] + a['duree'], 1), issue=a['issue']) for a in J.get('alertes', [])], aides=[i for i, _ in J.get('aide_i', [])],
                  scene=[{**q, 'clign': None} for q in sc], bilan=ch, identique=memes)
        if 'plan_v' in J:
            off = len(J['t']) - len(J['plan_v'])
            J2['plan_v'] = [None] * off + [dict(y=r(p['y'][::2], 2), M=r(p['Mey'][::2], 2)) for p in J['plan_v']]
        json.dump(dict(**(route_ if nom == 'conducteur' else {}), **{nom: J2}), open(f'{C.DONNEES}/trace5-{ROUTE}-{nom}.json', 'w'), separators=(',', ':'), default=lambda x: x.item() if hasattr(x, 'item') else str(x))


if __name__ == '__main__':
    for r_ in range(LOT, LOT + 5): rejoue(r_)
