"""Compare la marge à poids figés (FIGE=1) et la marge actuelle : mêmes routes de réglage, mêmes tirages (écarts appariés), puis le juge."""
import json, glob, os, numpy as np
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../donnees/')
lit = lambda m: {(J['route'], J['tirage']): J for f in glob.glob(D + f'regle-fige-{m}-*.json') for J in [json.load(open(f))]}
S, A = lit('sans'), lit('avec'); com = sorted(set(S) & set(A)); print(len(com), 'paires :', com)
c = lambda k, f=1: lambda J: f * J['chiffres'][k]
M = {'système conduit (%)': c('systeme', 100), 'volant garanti (%)': c('garantis_v', 100), 'remises de main': c('demandes'), 'volant non garanti, système (pas)': lambda J: sum(q == 'systeme' and s != 'garanti' for q, s in zip(J['qui'], J['statut_v'])),
     'hors sûreté, système': c('hors_surete_systeme'), 'hors sûreté, total': c('hors_surete'), 'sorties': c('sorties'), 'durée (s)': c('duree')}
for n, f in M.items():
    s, a = (np.array([f(V[k]) for k in com], float) for V in (S, A)); print(f'{n:36} sans {s.mean():7.2f} avec {a.mean():7.2f}  écart médian {np.median(a - s):+.2f}  (hausse {int((a > s).sum())}, égal {int((a == s).sum())}, baisse {int((a < s).sum())})')
for n, V in (('sans', S), ('avec', A)):
    L = [e for k in com for e in V[k]['juge']]
    for q, E in (('toutes', L), ('système au volant', [e for e in L if e['sys']]), ('système, adhérence normale', [e for e in L if e['sys'] and e['mu'] > .95])):
        d = np.array([e['depasse'] for e in E]); print(f"{n} | {q} : {len(E)} promesses jugées, marge dépassée {int((d > 1e-3).sum())} ({100 * (d > 1e-3).mean():.1f} %), de plus de 5 cm {int((d > .05).sum())}, pire {d.max():.3f} m ; hors couloir {sum(e['hors'] > 1e-3 for e in E)}, latéral dépassé {sum(e['lat'] > .01 for e in E)}")
    print('   dépassements par trajet', [sum(e['depasse'] > 1e-3 for e in V[k]['juge'] if e['sys']) for k in com])
