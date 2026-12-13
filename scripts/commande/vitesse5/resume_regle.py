"""Compare les réglages de l'aide vérifiée : sans, avec, avec et délai ; mêmes routes, mêmes tirages (écarts appariés)."""
import json, glob, os, numpy as np, collections as co
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../donnees/')
lit = lambda m, e='': {(J['route'], J['tirage']): J for f in glob.glob(D + f'regle-aide-{m}-*.json') if (f.endswith('-delai.json')) == (e != '') for J in [json.load(open(f))]}
V = {'sans': lit('sans'), 'avec': lit('avec'), 'avec, délai 0,5 s': lit('avec', 'd')}; com = sorted(set.intersection(*[set(v) for v in V.values()])); print(len(com), 'trajets communs')
def perte(J):   # pas de 0,1 s où le volant n'est pas garanti alors que le système conduit
    return sum(q == 'systeme' and s != 'garanti' for q, s in zip(J['qui'], J['statut_v']))
M = {'système conduit (%)': lambda J: 100 * J['chiffres']['systeme'], 'remises de main': lambda J: J['chiffres']['demandes'], 'volant non garanti, système (pas)': perte,
     'hors sûreté, système': lambda J: J['chiffres']['hors_surete_systeme'], 'hors sûreté, total': lambda J: J['chiffres']['hors_surete'], 'sorties': lambda J: J['chiffres']['sorties'], 'durée (s)': lambda J: J['chiffres']['duree'],
     'demandes': lambda J: len(J['aide_v']), 'aides acceptées': lambda J: sum(a['b'] is not None for a in J['aide_v']), 'aides réelles testées': lambda J: sum(J['reelle']), '… conformes': lambda J: sum(a and b for a, b in zip(J['verif'], J['reelle']))}
for n, f in M.items():
    x = {v: np.array([f(V[v][c]) for c in com], float) for v in V}; s = x['sans']
    print(f'{n:36}', ' | '.join(f"{v} {x[v].mean():7.2f}" + ('' if v == 'sans' else f" (mieux/pire en + : {int((x[v] > s).sum())}/{int((x[v] < s).sum())})") for v in V))
for v in list(V)[1:]:
    E = [a for c in com for a in V[v][c]['aide_v']]; print(v, ': freins acceptés', co.Counter(str(a['b']) for a in E), '; refus', co.Counter(next((k for k in ('règle', 'volant sur le plan refait', 'plan lent') if any(x[1] == k for x in a['refus'])), 'volant') for a in E if a['b'] is None))
    # combien de temps la garantie tient après une aide acceptée
    d = []
    for c in com:
        J = V[v][c]
        for a in J['aide_v']:
            if a['b'] is not None: i = a['i']; d.append(next((k for k in range(0, 200) if i + k >= len(J['t']) or J['statut_v'][i + k] != 'garanti'), 200))
    print('   garantie tenue ensuite (pas de 0,1 s), quartiles', np.quantile(d, [0, .25, .5, .75, 1]) if d else None)
