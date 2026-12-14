"""Le bilan de la grande mesure (grand.py) : événements par 100 km, avec un intervalle à 95 % (tirage des routes avec remise), et les
écarts appariés route par route. usage : venv/bin/python vitesse5/resume_grand.py [DEBUT]   Ne lit que les routes sans trou depuis DEBUT."""
import sys, os, json, numpy as np, collections as co
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../donnees/grand/'); r = int(sys.argv[1]) if len(sys.argv) > 1 else 1_000_000; R = []
while os.path.exists(f'{D}{r}.json'): R.append(json.load(open(f'{D}{r}.json'))); r += 1
g = np.random.default_rng(0); n = len(R); T = g.integers(0, n, (4000, n)); NOMS = ('conducteur', 'partage', 'preavis')
km = {v: np.array([q[v]['km'] for q in R]) for v in NOMS}; kms = {v: np.array([q[v]['km_sys'] for q in R]) for v in NOMS}
print(f'{n} routes ;', ' ; '.join(f"{v} {km[v].sum():.0f} km (système {100 * kms[v].sum() / km[v].sum():.0f} %, {sum(not q[v]['fini'] for q in R)} trajets bloqués)" for v in NOMS))
def compte(f, v): return np.array([sum(bool(f(e)) for e in q[v]['ev']) for q in R], float)
def taux(x, k): b = x[T].sum(1) / k[T].sum(1) * 100; return f'{int(x.sum()):6d}  {x.sum() / k.sum() * 100:7.2f} [{np.quantile(b, .025):.2f} ; {np.quantile(b, .975):.2f}]'
L = {'A contact': lambda e: e['quoi'] == 'contact', 'A contact subi (arrière)': lambda e: e['quoi'] == 'contact arrière', 'A sortie de route': lambda e: e['quoi'] == 'sortie', 'A accident, tous': lambda e: e['n'] == 'A' and e['quoi'] != 'contact arrière',
     'B danger': lambda e: e['n'] == 'B', 'C autre écart': lambda e: e['n'] == 'C'}
for nom, f in L.items():
    print(nom)
    for v in NOMS: print(f'   {v:11s} nombre, par 100 km : {taux(compte(f, v), km[v])}' + ('' if v == 'conducteur' else f'   | au système, par 100 km qu\'il conduit : {taux(compte(lambda e: f(e) and e["sys"], v), kms[v])}'))
hs = {v: np.array([q[v]['hs'] for q in R], float) for v in NOMS}; hss = {v: np.array([q[v]['hss'] for q in R], float) for v in NOMS}
print('pas hors sûreté par 100 km', {v: taux(hs[v], km[v]) for v in NOMS}, '; dont système', {v: taux(hss[v], km[v]) for v in NOMS[1:]}, '; médiane par route', {v: float(np.median(hs[v])) for v in NOMS})
for a, b in (('conducteur', 'partage'), ('conducteur', 'preavis'), ('partage', 'preavis')): d = hs[b] - hs[a]; print(f'{b} contre {a} : mieux sur {(d < 0).sum()} routes, pareil {(d == 0).sum()}, pire {(d > 0).sum()}')
for v in NOMS[1:]: print(v, 'accidents du système', [(R[0]['route'] + i, e['quoi'], e['t'], e.get('avec'), e.get('v'), e.get('va')) for i, q in enumerate(R) for e in q[v]['ev'] if e['n'] == 'A' and e['quoi'] != 'contact arrière' and e['sys']][:25], '| dangers', dict(co.Counter(e['quoi'] for q in R for e in q[v]['ev'] if e['n'] == 'B' and e['sys'])))
