"""Diagnostic des drones que D23 laisse en route (problèmes d'étude, graine 2000).

Pour chaque drone dont le plan final n'arrive pas :
- quand il a perdu pour de bon un plan qui arrive (`perdu`), et s'il en a jamais eu un ;
- s'il est coupé de son but (au sens de `Temporelle.coupe`) et par quels buts de drones arrivés
  (`bloqueurs` : retirer ce seul but le rend atteignable) ;
- si, sur la carte vide, tous ses chemins passent par ce but (`seul_chemin`) : le cas « un seul
  chemin » de la criticité anticipée ;
- si une consultation a eu lieu au moment où il a perdu son plan, et ce qu'elle a donné.

Usage : python3 diag_restants.py "map_aoba01 8" … ; écrit resultats/diag-restants-<carte>-<n>.json
"""
import sys, json, time
from collections import Counter
sys.path.insert(0, '.')
from reseau import Reseau
import temporelle
from temporelle import LIMITE


class Journal(temporelle.Temporelle):
    def __init__(self, R, but):
        super().__init__(R, but)
        self.consultations = []         # (t, G, coupés, résultat)

    def accepte(self, G, t, pos, r):
        if r is None or not temporelle.LEXICO:
            return super().accepte(G, t, pos, r)
        if not self.cle(self.avec(r[1])) < self.cle(self.plan):
            return None
        coupes = self.coupes(t, pos, self.avec(r[1])) - self.coupes(t, pos, self.plan) - set(G)
        if coupes:
            r2 = self.reparer(set(G) | coupes, t, pos)
            ok = r2 is not None and self.cle(self.avec(r2[1])) < self.cle(self.avec(r[1]))
            self.consultations.append((t, sorted(G), sorted(coupes),
                                       'pris' if ok else ('echec' if r2 is None else 'pas mieux')))
            if ok:
                return r2[1]
        return r[1]


def atteignable(R, depart, but, obstacles):
    """Sur la carte, sans aucun drone en route : le but est-il atteignable sans passer par les
    points `obstacles` ?"""
    g, front, vus = ('n', but), [depart], {depart}
    while front:
        p = front.pop()
        if p == g:
            return True
        for q in R.succ[p]:
            if q not in vus and q not in obstacles:
                vus.add(q); front.append(q)
    return False


def episode(R, l):
    A = Journal(R, l['but'])
    pos = [('n', s) for s in l['depart']]
    n = len(pos)
    histo = []                          # par pas : (pos, coûts, coupés)
    for t in range(LIMITE):
        if all(pos[d] == ('n', l['but'][d]) for d in range(n)):
            break
        y, _, _, _ = A.decide(pos)
        c = [A.cout(d) for d in range(n)]
        histo.append((pos, c, A.coupes(A.t - 1, pos, A.plan)))
        pos = y
    final = [A.cout(d) for d in range(n)]
    res = []
    for d in range(n):
        if final[d] < LIMITE:
            continue
        arrive = [h[1][d] < LIMITE for h in histo]
        perdu = max((i for i, a in enumerate(arrive) if a), default=None)
        perdu = None if perdu is None else perdu + 1        # premier pas sans plan qui arrive
        coupe = [d in h[2] for h in histo]
        t_coupe = next((i for i in range(len(coupe)) if all(coupe[i:])), None)
        # bloqueurs : buts des drones arrivés à la fin, dont le retrait seul le rend atteignable
        # depuis sa position au moment où il a été coupé (ou à la fin)
        i = t_coupe if t_coupe is not None else len(histo) - 1
        p0 = histo[i][0][d]
        arrives = [e for e in range(n) if e != d and final[e] < LIMITE]
        tous = set().union(*[R.conf[('n', l['but'][e])] for e in arrives]) if arrives else set()
        statique_coupe = not atteignable(R, p0, l['but'][d], tous)
        bloqueurs = []
        if statique_coupe:
            for e in arrives:
                reste = set().union(*[R.conf[('n', l['but'][f])] for f in arrives if f != e]) \
                    if len(arrives) > 1 else set()
                if atteignable(R, p0, l['but'][d], reste):
                    bloqueurs.append(e)
        seul = [e for e in bloqueurs
                if not atteignable(R, ('n', l['depart'][d]), l['but'][d], R.conf[('n', l['but'][e])])]
        cons = [c for c in A.consultations if d in c[2] and perdu is not None and abs(c[0] - perdu) <= 1]
        res.append({
            'drone': d, 'jamais_arrive': perdu is None, 'perdu': perdu, 'coupe_au_pas': t_coupe,
            'coupe_par_les_buts': statique_coupe, 'bloqueurs': bloqueurs,
            'arrivee_bloqueurs': [final[e] for e in bloqueurs],
            'seul_chemin_par': seul, 'seul_sur_carte': A.seul(d, [('n', s) for s in l['depart']], 0),
            'consultations': cons,
        })
    return final, res


E = json.load(open('page/etude-2000.json'))
for k in sys.argv[1:]:
    carte, n = k.rsplit(' ', 1)
    R = Reseau(carte)
    t0, tout = time.time(), []
    for j, l in enumerate(E[k]):
        final, res = episode(R, l)
        assert final == l['couts'], (k, j, final, l['couts'])
        for r in res:
            r['probleme'] = j
        tout += res
    json.dump(tout, open(f'resultats/diag-restants-{carte}-{n}.json', 'w'), indent=1)
    s = Counter()
    for r in tout:
        if r['jamais_arrive']:
            s['jamais de plan qui arrive'] += 1
        if r['coupe_par_les_buts']:
            s['coupé par des buts'] += 1
            s['dont un seul bloqueur suffit' if r['bloqueurs'] else 'dont plusieurs buts ensemble'] += 1
            if r['seul_chemin_par']:
                s['dont son seul chemin passe par ce but'] += 1
        else:
            s['pas coupé'] += 1
        for c in r['consultations']:
            s['consultation : ' + c[3]] += 1
    print(k, len(tout), 'non arrivés |', dict(s), '|', round(time.time() - t0), 's', flush=True)
