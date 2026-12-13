"""Résume essai_aide.py : quand le volant perd sa garantie alors que le système conduit, quelle aide la rétablit (essai à blanc) ?"""
import json, glob, os, numpy as np, collections as co
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../donnees/'); E = []
for f in sorted(glob.glob(D + 'essai-aide-[0-9]*.json')):
    J = json.load(open(f)); t = np.array(J['t'])
    for e in J['log']:
        i = int(np.argmin(np.abs(t - (e['t'] + .1))))   # J['t'] est l'instant d'après le pas
        e['sys'] = i > 0 and J['qui'][i - 1] == 'systeme'; e['perte'] = bool(e['avant'] and e['avant']['statut'] == 'garanti'); e['route'] = J['route']; E.append(e)
if __name__ == '__main__':
    for nom, S in (('tous les pas non garantis', E), ('le système conduisait', [e for e in E if e['sys']]), ('… et premier pas de la perte', [e for e in E if e['sys'] and e['perte']])):
        n = len(S); print(f'\n{nom} : {n}'); ok = lambda x: x['statut'] == 'garanti'
        for k in S[0]['essais']: print(f'  {k:14} rétablit {sum(ok(e["essais"][k]) for e in S):5} ({100 * sum(ok(e["essais"][k]) for e in S) / n:3.0f} %)')
        print('  un freinage au moins', sum(any(ok(e['essais'][k]) for k in e['essais'] if 'frein' in k) for e in S), '; frein ou autre départ', sum(any(ok(x) for x in e['essais'].values()) for e in S))
    S = [e for e in E if e['sys'] and e['perte']]
    m = lambda e, k: e['base'][k] / max(e['avant'][k] or 1e-3, 1e-3)
    print('\npremiers pas : marge du tube', co.Counter((e['avant']['marge'], e['base']['marge']) for e in S)); print('marge latérale max avant → après (médianes)', np.median([e['avant']['Mey'] for e in S]), np.median([e['base']['Mey'] for e in S]))
    print('marge ay max avant → après', np.median([e['avant']['May'] or 0 for e in S]), np.median([e['base']['May'] for e in S])); print('marge × plus de 1,5 :', sum(m(e, 'Mey') > 1.5 or m(e, 'May') > 1.5 for e in S), 'sur', len(S))
