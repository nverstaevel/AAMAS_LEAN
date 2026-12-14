"""Met en forme pour la page les trajets rejoués par trace5.py : un index (la forme de chaque route, qui conduit, les pas hors
sûreté ; donnees5.js, dans la page) et un fichier compressé par route (docs/trajets/vitesse-<route>.js), chargé quand on le choisit.
usage, depuis scripts/commande : python3 vitesse5/page/range5.py"""
import os, json, gzip, base64, glob
ici = os.path.dirname(os.path.abspath(__file__)); DON = os.path.join(ici, '../../donnees/'); DOCS = os.path.join(ici, '../../../../docs/trajets/'); os.makedirs(DOCS, exist_ok=True)
index = []
for r in range(910336, 910346):
    F = [f'{DON}trace5-{r}-{m}.json' for m in ('conducteur', 'ancien', 'corrige')]
    if not all(map(os.path.exists, F)): print('manque', r); continue
    D = {}; [D.update(json.load(open(f))) for f in F]; brut = json.dumps(D, separators=(',', ':')); R = D['route']
    x, y = R['x'][::10], R['y'][::10]; modes = {}   # un point tous les 20 m
    for m in ('corrige', 'ancien', 'conducteur'):
        J = D[m]; qui = [0] * len(x); b = J['bilan']
        for s, q in zip(J['s'], J['qui']): qui[min(int(s / 20), len(x) - 1)] += 1 if q == 'systeme' else -1
        viol = sorted({round(s / 10) * 10 for s, v in zip(J['s'], J['viol']) if v})
        modes[m] = dict(qui=''.join('1' if q > 0 else '0' for q in qui), viol=viol, hs=b['hors_surete'], hss=b['hors_surete_systeme'], sys=round(b['systeme'], 3), dem=b['demandes'], duree=round(b['duree']), identique=b.get('identique', J.get('identique')))
    index.append(dict(route=r, x=[round(v) for v in x], y=[round(v) for v in y], modes=modes))
    z = base64.b64encode(gzip.compress(brut.encode(), 9, mtime=0)).decode(); open(f'{DOCS}vitesse-{r}.js', 'w').write(f"(window.V5T = window.V5T || {{}})[{r}] = '{z}';\n"); print(r, len(brut) // 1024, '->', len(z) // 1024, 'Ko', {m: (v['hs'], v['hss'], v['identique']) for m, v in modes.items()})
open(os.path.join(ici, 'donnees5.js'), 'w').write('const VITESSE5_TRAJETS = ' + json.dumps(index, separators=(',', ':')) + ';\n')
