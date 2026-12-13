"""Tableau de la mesure du drone : graines 11–20, départs 3000–3009 (mesure-drone-hybride.sh, et la référence de final-drone.sh)."""
import json, os, numpy as np
ici = os.path.dirname(os.path.abspath(__file__))
V = ['a_priori', 'apprend', 'mpc_faux', 'pid', 'hybride', 'mpc_vrai', 'hybride_vrai']
print(f"{'variante':10} {'vols':>4} {'sorties':>8} {'vols sans sortie':>16} {'pas':>6} {'coût méd':>9} {'garantis':>9} {'secours':>8} {'sorties sur pas garantis':>24}")
for v in V:
    R = [J for g in range(11, 21) if os.path.exists(f := os.path.join(ici, f'donnees/drone-{v}-{g}-final-0.0.json')) for J in json.load(open(f))]
    if not R: continue
    st = [x for J in R for x in J['statuts']]; vi = [x for J in R for x in J['viol']]
    sg = sum(a for a, x in zip(vi, st) if x == 'garanti'); ng = sum(x == 'garanti' for x in st)
    print(f"{v:10} {len(R):4} {sum(vi):8} {sum(J['violations'] == 0 for J in R):16} {len(st):6} {np.median([J['cout'] for J in R]):9.1f} {ng / len(st):9.0%} {sum(x == 'secours' for x in st) / len(st):8.0%} {f'{sg} sur {ng}':>24}")

# Sorties franches : au-delà de 1 % de la demi-largeur (le solveur d'un MPC effleure la limite) ; vols distincts (les bases sont déterministes).
LO, HI = np.array([-2, -2, 0, -2, -.2, -1.]), np.array([2, 2, 2, 2, .2, 1.])
print()
for v in V:
    R = [J for g in range(11, 21) if os.path.exists(f := os.path.join(ici, f'donnees/drone-{v}-{g}-final-0.0.json')) for J in json.load(open(f))]
    if not R: continue
    D = [[max(0., (np.maximum(np.array(e) - HI, LO - np.array(e)) / ((HI - LO) / 2)).max()) if x else 0. for e, x in zip(J['etats'][1:], J['viol'])] for J in R]
    print(f"{v:12} pas au-delà de 1 % {sum(d > .01 for L in D for d in L):5} vols {sum(max(L) > .01 for L in D):4} dépassement max {max(map(max, D)):.3%} vols distincts {len({str(J['etats'][:10]) for J in R})}")
