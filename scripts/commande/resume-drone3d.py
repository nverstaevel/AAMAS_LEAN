"""Résume la mesure du drone 3D : sorties, vols au but, pas garantis, erreurs dépassées ; écarts appariés par graine."""
import json, numpy as np, os
DO = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'donnees/'); GR = range(11, 16); HI = np.array([2, 2, 2, 2, 2, 2, .2, .2, .2, 1, 1, 1.]); LO = -HI; LO[4] = 0.; BUT = np.zeros(12); BUT[4] = 1.
def ch(L):
    f = [(np.maximum(np.array(J['etats'])[1:] - HI, LO - np.array(J['etats'])[1:]) / ((HI - LO) / 2) > .01).any(1) for J in L]; st = [s for J in L for s in J['statuts']]; v = [x for J in L for x in J['viol']]
    but = [np.linalg.norm(np.array(J['etats'][-1]) - BUT) < .12 for J in L]   # tolérance du banc : 0,1
    return dict(vols=len(L), but=sum(but), hors=sum(v), francs=int(sum(x.sum() for x in f)), vols_francs=sum(x.any() for x in f), pas_median=float(np.median([J['pas'] for J in L])), garantis=round(np.mean([s == 'garanti' for s in st]), 3),
                hors_garanti=sum(bool(b) and a == 'garanti' for a, b in zip(st, v)), depassee=round(float(np.mean([(np.array(e) > np.array(q)).any() for J in L for e, q in zip(J['err'], J['eps'])])), 3),
                depassee_pire=round(float(np.max(np.mean([np.array(e) > np.array(q) for J in L for e, q in zip(J['err'], J['eps'])], 0))), 3), gamma=round(float(np.mean([g for J in L for g in J['gam']])), 2))
L = lambda v, g: json.load(open(f'{DO}drone3d-ordre-{v}-{g}-final-0.0.json'))
for v in ('apprend', 'a_priori'): print(v, ch([J for g in GR for J in L(v, g)])); print('   par graine, hors limite', [ch(L(v, g))['hors'] for g in GR], 'francs', [ch(L(v, g))['francs'] for g in GR])
print('vrai modèle', ch(json.load(open(DO + 'drone3d-vrai_modele-ordre-final.json'))))
for v in ('mpc_vrai', 'pid'): print(v, ch(L(v, 11)))
