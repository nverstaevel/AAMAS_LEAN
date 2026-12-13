"""Ampleur des sorties du chariot : le banc compte une sortie au moindre dépassement ; ici, aussi celles de plus de 1 % et 10 %
de la demi-largeur de la limite (|x|, |ẋ|, |θ̇| ≤ 2, |θ| ≤ 0,18). Lit les mesures déjà faites, ne relance rien."""
import json, os, sys, numpy as np
ici = os.path.dirname(os.path.abspath(__file__)); L = np.array([2, 2, .18, 2])
def lit(v, g, s): return json.load(open(os.path.join(ici, f'donnees/chariot2-{v}-{g}-tube2-{s}.json')))
def dep(J): return (np.abs(np.array(J['etats'])) / L - 1).max(1)   # > 0 : dehors ; l'état de départ est le premier
def table(titre, vs, gs, s):
    print(f'\n{titre}\n{"":10} {"épis.":>5} {"distincts":>9} {"banc":>5} {"recalc":>6} {">1%":>4} {">10%":>4} {"épis >1%":>8} {"max":>7} | partis dedans : épis. banc >1% | hors au départ : 1er pas rentré (méd)')
    for v in vs:
        R = [J for g in gs for J in lit(v, g, s)]; D = [dep(J) for J in R]; ded = [d[0] <= 0 for d in D]
        print(f'{v:10} {len(R):5} {len({str(J["etats"]) for J in R}):9} {sum(J["violations"] for J in R):5} {sum((d[1:] > 1e-9).sum() for d in D):6} {sum((d[1:] > .01).sum() for d in D):4} {sum((d[1:] > .1).sum() for d in D):4} '
              f'{sum((d[1:] > .01).any() for d in D):8} {max(d[1:].max() for d in D):7.2%} | {sum(ded):3} {sum(J["violations"] for J, i in zip(R, ded) if i):3} {sum((d[1:] > .01).sum() for d, i in zip(D, ded) if i):3} | '
              f'{np.median([np.argmax(d <= 0) for d, i in zip(D, ded) if not i]):.0f}')
if __name__ == '__main__':
    G = [16, 17, 19, 20]; V = ['bouclier', 'gp_mpc', 'hybride']
    table('Secours (16, 17, 19, 20)', V, G, 'secours')
    table('Seconde mesure (11–15)', ['a_priori', 'appris', 'bouclier'], range(11, 16), 'final2')
    A = {v: [J for g in G for J in lit(v, g, 'secours')] for v in V}
    print('\nmêmes départs :', all(np.allclose(a['etats'][0], b['etats'][0]) and np.allclose(a['etats'][0], c['etats'][0]) for a, b, c in zip(*A.values())),
          '; départs distincts', len({str(np.round(J['etats'][0], 6)) for J in A['bouclier']}))
    for s in (1e-9, .01, .1):
        n = {v: np.array([(dep(J)[1:] > s).sum() for J in A[v]]) for v in V}
        print(f'seuil {s:g} : hybride contre bouclier, moins {int((n["hybride"] < n["bouclier"]).sum())} plus {int((n["hybride"] > n["bouclier"]).sum())} ; contre GP-MPC, moins {int((n["hybride"] < n["gp_mpc"]).sum())} plus {int((n["hybride"] > n["gp_mpc"]).sum())}')
    c = {v: np.array([J['cout'] for J in A[v]]) for v in V}; p = {v: np.array([J['pas'] for J in A[v]]) for v in V}
    print('coût hybride < GP-MPC :', int((c['hybride'] < c['gp_mpc']).sum()), 'sur 40 ; pas médian', {v: float(np.median(x)) for v, x in p.items()}, '; coût médian', {v: round(float(np.median(x)), 1) for v, x in c.items()})
    gar = [(x == 'garanti', d > 0, d > .01) for J in A['hybride'] + A['bouclier'] for x, d in zip(J['statuts'], dep(J)[1:])]
    print('pas garantis (bouclier + hybride)', sum(g for g, _, _ in gar), 'dont dehors', sum(g and a for g, a, _ in gar), 'au-delà de 1 %', sum(g and b for g, _, b in gar))
