"""À quoi tient l'élargissement de la marge ? On la recalcule en remplaçant un ingrédient à la fois (le plan, lui, ne change pas)."""
import os, sys, json, glob, numpy as np, collections as co
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import conseil as C
EY = np.asarray(C.CV.EY); eps0 = np.asarray(C.charge_v5(0)['epsv']); R = []
def marge(e, eps=None, A=None, B=None):
    ep = np.concatenate([e['z'][1:, 4], e['z'][-1:, 4]]); (Mey, May, _), q = C.marges_v(e['eps'] if eps is None else eps, e['Vk'], e['A'] if A is None else A, e['B'] if B is None else B, e['ay'], ep, e['Mvk'])
    jeu = min(np.min(e['yhi'] - e['y'] - Mey), np.min(e['y'] - e['ylo'] - Mey), np.min(C.ALAT - np.abs(e['ay']) - May)); return float(np.max(Mey)), float(np.max(May)), float(jeu), q
dec = lambda a: np.concatenate([a[1:], a[-1:]])   # le pas k d'avant est le pas k−1 de maintenant
for f in sorted(glob.glob(C.DONNEES + '/diag-marge-*.npz')):
    Z = np.load(f); m = json.loads(str(Z['meta'])); D = {k: Z[k] for k in Z.files if k != 'meta'}
    for i, x in enumerate(m):
        if not x['sys'] or x['v'] < 1: continue
        a, b = ({k[3:]: v[i] for k, v in D.items() if k.startswith(q)} for q in ('av_', 'ap_'))
        sans_couv = (2 * (b['w'][:, :, None] * b['sig']).sum(1)) * EY
        o = dict(route=f.split('-')[-1][:-4], **x, avant=marge(a), apres=marge(b), eps_avant=marge(b, eps=dec(a['eps'])), AB_avant=marge(b, A=dec(a['A']), B=dec(a['B'])), poids_figes=marge(b, A=b['Af'], B=b['Bf']), couverture_parfaite=marge(b, eps=sans_couv), plan_avant=marge({**b, 'y': dec(a['y']), 'ay': dec(a['ay'])}),
                 gmin=float(b['g'].min()), g0=float(b['g'][0]), gmin_av=float(a['g'].min()), eps=float((b['eps'] / EY).max()), eps_av=float((a['eps'] / EY).max()), fA=float(np.abs(b['A'] - b['Af']).max()), fA_av=float(np.abs(a['A'] - a['Af']).max()),
                 nmin=float(b['n'][:, 0].min()), rho=float(max(np.abs(np.linalg.eigvals(q)).max() for q in b['A'])), rho_f=float(max(np.abs(np.linalg.eigvals(q)).max() for q in b['Af'])), desac=float(np.max(b['yi'].std(1))), desac_av=float(np.max(a['yi'].std(1))), dU=float(np.max(np.abs(b['U'] - dec(a['U'])))), ida=len(set(b['id'][:, 0].tolist()) - set(a['id'][:, 0].tolist())))
        R.append(o)
if __name__ == '__main__':
    P = [r for r in R if r['perte']]; G = [r for r in R if not r['perte'] and r['statut'] == 'garanti']; med = lambda L, f: round(float(np.median([f(r) for r in L])), 3)
    print('eps0', eps0.round(3), '| pertes', len(P), '| pas garantis', len(G)); print('la marge recalculée redonne la marge du trajet (jeu < 0) :', sum(r['apres'][2] < 1e-3 for r in P), 'sur', len(P))
    print('\nmédianes                        garantis | pertes (avant) | pertes (après)')
    for n, g, a, b in (('marge couloir (m)', lambda r: r['apres'][0], lambda r: r['avant'][0], lambda r: r['apres'][0]), ('marge latérale (m/s²)', lambda r: r['apres'][1], lambda r: r['avant'][1], lambda r: r['apres'][1]), ('erreur annoncée max', lambda r: r['eps'], lambda r: r['eps_av'], lambda r: r['eps']),
                       ('couverture min', lambda r: r['gmin'], lambda r: r['gmin_av'], lambda r: r['gmin']), ('désaccord entre agents', lambda r: r['desac'], lambda r: r['desac_av'], lambda r: r['desac']), ('dérivée due aux poids', lambda r: r['fA'], lambda r: r['fA_av'], lambda r: r['fA'])):
        print(f'{n:30} {med(G, g):8} | {med(P, a):8} | {med(P, b):8}')
    print('rayon spectral A (pertes)', med(P, lambda r: r['rho']), 'poids figés', med(P, lambda r: r['rho_f'])); print('couverture min < 0,5 : pertes', sum(r['gmin'] < .5 for r in P), '; garantis', sum(r['gmin'] < .5 for r in G)); print('couverture min < 0,99 : pertes', sum(r['gmin'] < .99 for r in P), '; garantis', sum(r['gmin'] < .99 for r in G))
    print('tube', co.Counter((r['avant'][3], r['apres'][3]) for r in P))
    print('\nun ingrédient remplacé : pertes dont le même plan redevient garanti | marge couloir médiane')
    for k in ('eps_avant', 'AB_avant', 'poids_figes', 'couverture_parfaite', 'plan_avant'): print(f'  {k:22} {sum(r[k][2] >= -1e-3 for r in P):4} sur {len(P)} | {med(P, lambda r: r[k][0])}')
    print('  union couverture/poids ', sum(r['couverture_parfaite'][2] >= -1e-3 or r['poids_figes'][2] >= -1e-3 for r in P)); B = [r for r in P if r['gmin'] < .5]; H = [r for r in P if r['gmin'] >= .5]
    for n, L in (('mal couvertes', B), ('bien couvertes', H)): print(' ', n, len(L), {k: sum(r[k][2] >= -1e-3 for r in L) for k in ('eps_avant', 'AB_avant', 'poids_figes', 'couverture_parfaite')})
