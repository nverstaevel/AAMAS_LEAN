import json, glob, os, collections as c
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../donnees/'); E = []
for f in glob.glob(D + 'regle-aide-avec-*.json'): E += json.load(open(f))['aide_v']
print(len(E), 'demandes, acceptées', sum(e['b'] is not None for e in E)); print('par état du plan lent', c.Counter((e['lent'], e['b'] is not None) for e in E))
print('meilleure étape atteinte, si refus', c.Counter(next((str(x[1:]) for k in ('règle', 'volant sur le plan refait', 'plan lent', 'volant') for x in e['refus'] if x[1] == k), '') if any(x[1] != 'volant' for x in e['refus']) else 'aucun frein ne suffit au volant' for e in E if e['b'] is None))
