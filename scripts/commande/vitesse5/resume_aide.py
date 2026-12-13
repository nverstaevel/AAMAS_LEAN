"""Classe les aides testées (donnees/diag-aide-*.json, écrits par diag_aide.py) selon l'action faite, qui conduisait et la cause de l'échec."""
import json, glob, os, collections as co, numpy as np
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../donnees/'); NL = 5
n = lambda c: int(np.floor(10 * min(max(c, 0.), 1.) + 1e-9))
def evenements(J):
    """Refait le découpage de trajet() : une aide commence au premier pas demandé, se teste NL pas plus tard."""
    E = []; fin = -1; N = len(J['t'])
    for i, a in J['aide_i']:
        if i <= fin: continue
        if i + NL >= N: break
        fin = i + NL; av, ap = J['crit'][i], J['crit'][fin]; t0 = round(J['t'][i], 3)
        ok_a = n(ap[a]) < n(av[a]); autres = [b for b in ap if b != a and not (n(ap[b]) <= n(av.get(b, 0)) or n(ap[b]) < n(av[a]))]
        # J['t'] est l'instant après le pas ; les actions sont datées avant : fenêtre ]t0 − 0,15 ; t0 + 0,35] (avant le test)
        act = [x for x in J['actions'] if t0 - .15 <= x[0] <= t0 + .35]
        E.append(dict(route=J['route'], i=i, a=a, av=av, ap=ap, ok=ok_a and not autres, ok_a=ok_a, autres=autres, qui=J['qui'][i:fin + 1],
                      plafond=any(x[1] == 'plafond' and x[2] for x in act), contraint=any(x[1] == 'plafond' and x[2] and x[3] > -.1 for x in act), annule=any(x[1] == 'annule' for x in act),
                      attente=next((k for k in range(0, NL + 1) if k and J['lent'][i + k - 1]), None), v=J['v'][i], man=J['man'][i]))
    return E
if __name__ == '__main__':
    JJ = [json.load(open(f)) for f in sorted(glob.glob(D + 'diag-aide-[0-9]*.json'))]; E = []
    for J in JJ:
        e = evenements(J); assert [x['ok'] for x in e] == J['verif'], (J['route'], len(e), len(J['verif'])); E += e
    print(len(JJ), 'trajets,', len(E), 'aides testées,', sum(e['ok'] for e in E), 'conformes ; découpage identique au journal')
    def ligne(nom, S): print(f"{nom:46} {len(S):4}  conformes {sum(e['ok'] for e in S):4} ({100 * sum(e['ok'] for e in S) / max(len(S), 1):3.0f} %)")
    def action(e): return 'annule' if e['annule'] else 'plafond qui touche le plan' if e['contraint'] else 'plafond sans effet sur le plan' if e['plafond'] else 'aucune action'
    for a in ('couloir', 'lateral'):
        S = [e for e in E if e['a'] == a]; ligne('AIDÉ : ' + a, S)
        for x in ('annule', 'plafond qui touche le plan', 'plafond sans effet sur le plan', 'aucune action'): ligne('   ' + x, [e for e in S if action(e) == x])
    for q, f in (('système tout du long', lambda e: set(e['qui']) == {'systeme'}), ('conducteur tout du long', lambda e: set(e['qui']) == {'conducteur'}), ('la main change', lambda e: len(set(e['qui'])) > 1)):
        ligne(q, [e for e in E if f(e)])
    ech = [e for e in E if not e['ok']]
    print('échecs : aidé pas moins critique', sum(not e['ok_a'] for e in ech), '; seulement une autre trop haute', sum(e['ok_a'] for e in ech), co.Counter(b for e in ech if e['ok_a'] for b in e['autres']))
    print('aidé pas moins critique : niveau avant', sorted(co.Counter(n(e['av'][e['a']]) for e in ech if not e['ok_a']).items()), '; resté égal', sum(n(e['ap'][e['a']]) == n(e['av'][e['a']]) for e in ech if not e['ok_a']))
    U = [e for e in E if set(e['qui']) == {'systeme'} and action(e) in ('annule', 'plafond qui touche le plan')]; ligne('VRAIES AIDES (système conduit, action réelle)', U)
