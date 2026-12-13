"""Écrit page-drone/donnees_mesure.js (les 100 vols de la mesure, les vols des autres contrôleurs et les vols rejoués avec leur plan)
et met dans donnees.js les vols sous le vent de la version finale. usage : venv/bin/python page-drone/donnees_mesure.py
(après trace_mesure.py calme 16 10, calme 19 4 et vent 16 500)"""
import os, json, numpy as np
P = os.path.dirname(os.path.abspath(__file__)); DO = os.path.join(P, '../donnees/'); G = 16; PIRE = (19, 3003)
LO = np.array([-2, -2, 0, -2, -.2, -1.]); HI = np.array([2, 2, 2, 2, .2, 1.]); r = lambda a, n=4: np.round(np.asarray(a, float), n).tolist()
L = lambda v, g: json.load(open(f'{DO}drone-{v}-{g}-final-0.0.json'))
def franc(X): X = np.array(X)[1:]; return (np.maximum(X - HI, LO - X) / ((HI - LO) / 2) > .01).any(1)   # au-delà de 1 % de la demi-largeur
def allege(e):   # le plan est borné au nécessaire : 3 décimales
    e = dict(e); e['S'] = r(e['S'], 3); e['M'] = r(e['M'], 3); e['franc'] = franc(e['X']).tolist(); e['calme'] = True; e.pop('err'); e.pop('eps'); e.pop('ecart'); return e
if __name__ == '__main__':
    cent = []
    for g in range(11, 21):
        for J in L('apprend', g):
            f = franc(J['etats']); cent.append(dict(g=g, d=J['depart'], n=J['pas'], x=r(np.array(J['etats'])[:, 0], 3), z=r(np.array(J['etats'])[:, 2], 3), f=np.nonzero(f)[0].tolist(), gar=sum(s == 'garanti' for s in J['statuts'])))
    assert len(cent) == 100 and sum(len(c['f']) for c in cent) == 69, sum(len(c['f']) for c in cent)
    calme = json.load(open(f'{DO}page-drone-calme-{G}.json')); pire = [e for e in json.load(open(f'{DO}page-drone-calme-{PIRE[0]}.json')) if e['depart'] == PIRE[1]][0]
    assert max(len(c['f']) for c in cent) == sum(franc(pire['X']))
    assert len(calme) == 10 and max(e['ecart'] for e in calme + [pire]) < 1e-6, [e['ecart'] for e in calme + [pire]]   # rejoués à l'identique
    autres = {v: [dict(variante=v, depart=J['depart'], calme=True, X=r(J['etats']), A=r(J['actions']), st=J['statuts'], viol=[bool(x) for x in J['viol']], franc=franc(J['etats']).tolist()) for J in L(v, G)]
              for v in ('hybride', 'mpc_faux', 'mpc_vrai', 'pid')}
    M = dict(graine=G, cent=cent, agents=[allege(e) for e in calme], pire={**allege(pire), 'graine': PIRE[0]}, autres=autres)
    open(P + '/donnees_mesure.js', 'w').write('const MESURES = ' + json.dumps(M, separators=(',', ':')) + ';\n')
    f = P + '/donnees.js'; s = open(f).read(); D = json.loads(s[s.index('= ') + 2:].rstrip().rstrip(';')); neufs = json.load(open(f'{DO}page-drone-vent-{G}-500.json'))
    D['episodes'] = neufs + [e for e in D['episodes'] if ':' in e['variante']]; D['graine'] = G; D['modele'] = '-reduite-tube2'
    open(f, 'w').write('const DONNEES = ' + json.dumps(D, separators=(',', ':')) + ';\n')
    print(os.path.getsize(P + '/donnees_mesure.js') // 1024, 'Ko,', os.path.getsize(f) // 1024, 'Ko')
