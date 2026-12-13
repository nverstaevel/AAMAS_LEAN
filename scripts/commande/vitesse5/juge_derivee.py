"""Quelle dérivée dit vrai ? Le théorème erreur_corrigee demande une constante de Lipschitz de la boucle corrigée de la VRAIE voiture. On calcule
la dérivée de la voiture du simulateur (sol sec, sans vent ni dévers ; différences finies centrées) le long des plans enregistrés
par diag_marge.py, et on lui compare celle du modèle (poids entre agents compris) et celle à poids figés. Sert à juger, pas à conduire."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import resume_marge as RM, conseil as C, json, glob
W = C.W; P = W.P; DT = C.DT; n = int(round(DT / W.DTI)); MU = float(os.environ.get('MU', .9))
def vraie(z, v0, v1, kap, dc):
    vy, r, da, y, ep = z; r0, vy0, ep0 = r, vy, ep; g = W.G
    Fzf = P['m'] * g * P['lr'] / (P['lf'] + P['lr']); Fzr = P['m'] * g * P['lf'] / (P['lf'] + P['lr'])
    for i in range(n):
        vr = v0 + (v1 - v0) * (i + .5) / n; v = max(vr, 1.); da += np.clip((dc - da) / W.TAU, -W.DRATE, W.DRATE) * W.DTI
        if v < 2.: r = vr * np.tan(da) / (P['lf'] + P['lr']); vy = r * P['lr']; continue
        Ff = float(W.WV.fiala(np.arctan2(vy + P['lf'] * r, v) - da, P['Cf'], MU, Fzf)); Fr = float(W.WV.fiala(np.arctan2(vy - P['lr'] * r, v), P['Cr'], MU, Fzr))
        vy, r = vy + ((Ff * np.cos(da) + Fr) / P['m'] - v * r) * W.DTI, r + (P['lf'] * Ff * np.cos(da) - P['lr'] * Fr) / P['Iz'] * W.DTI
    ep2 = ep0 + ((r0 + r) / 2 - kap * v0) * DT; return np.array([vy, r, da, y + (v0 * np.sin((ep0 + ep2) / 2) + (vy0 + vy) / 2) * DT, ep2])
def derivee(e):
    A, B = np.zeros((C.T, 5, 5)), np.zeros((C.T, 5)); h = np.array([1e-3, 1e-4, 1e-4, 1e-3, 1e-4])
    for k in range(C.T):
        z = e['z0'] if k == 0 else e['z'][k]; v, kap, dc = float(e['Vk'][k]), float(e['Kk'][k]), float(e['U'][k])
        for j in range(5):
            d = np.zeros(5); d[j] = h[j]; A[k, :, j] = (vraie(z + d, v, v, kap, dc) - vraie(z - d, v, v, kap, dc)) / (2 * h[j])
        B[k] = (vraie(z, v, v, kap, dc + 1e-4) - vraie(z, v, v, kap, dc - 1e-4)) / 2e-4
    return A, B
S = np.array([.3, .05, .06, 1., .1])   # échelles : pour comparer des dérivées sans unité
def avec_K(e, Am, Bm, A, B):
    """La marge quand le correcteur est calculé sur (Am, Bm) et que la voiture suit (A, B)."""
    c0 = C.CV.correcteur; K = c0(Am, Bm); C.CV.correcteur = lambda *_: K
    try: return RM.marge(e, A=A, B=B)
    finally: C.CV.correcteur = c0
out = []
for f in sorted(glob.glob(C.DONNEES + '/diag-marge-*.npz')):
    Z = np.load(f); m = json.loads(str(Z['meta'])); D = {k[3:]: Z[k] for k in Z.files if k.startswith('ap_')}; gar = 0
    for i, x in enumerate(m):
        if not x['sys'] or x['v'] < 3: continue
        if not x['perte']:
            gar += 1
            if gar % 3: continue
        e = {k: v[i] for k, v in D.items()}; e['z0'] = e['z'][0]; A, B = derivee(e); nr = lambda q: float(np.median(np.abs((q - A) * S[None, None, :] / S[None, :, None]).max((1, 2)))); mx = lambda q: float(np.abs((q - A) * S[None, None, :] / S[None, :, None]).max())
        out.append(dict(perte=x['perte'], g=float(e['g'].min()), err=nr(e['A']), err_f=nr(e['Af']), mx=mx(e['A']), mx_f=mx(e['Af']), modele=RM.marge(e), fige=RM.marge(e, A=e['Af'], B=e['Bf']), vraie_Kmod=avec_K(e, e['A'], e['B'], A, B), vraie_Kfig=avec_K(e, e['Af'], e['Bf'], A, B)))
for nom, L in (('pertes bien couvertes', [o for o in out if o['perte'] and o['g'] >= .5]), ('pertes mal couvertes', [o for o in out if o['perte'] and o['g'] < .5]), ('pas garantis', [o for o in out if not o['perte']])):
    med = lambda k: round(float(np.median([o[k] for o in L])), 3); print(f'\n{nom} : {len(L)}'); print('  erreur sur la dérivée (max sur le plan, médiane) : modèle', med('mx'), '| poids figés', med('mx_f'), '| figés plus proche dans', sum(o['mx_f'] < o['mx'] for o in L))
    for k, t in (('modele', 'marge du modèle'), ('fige', 'marge à poids figés'), ('vraie_Kmod', 'vraie voiture, correcteur du modèle'), ('vraie_Kfig', 'vraie voiture, correcteur à poids figés')): print(f'  {t:42} garanti {sum(o[k][2] >= -1e-3 for o in L):4} | marge couloir médiane {np.median([o[k][0] for o in L]):.3f} | latérale {np.median([o[k][1] for o in L]):.3f}')
    c = lambda t: sum(all(o['fige'][q] >= t * o['vraie_Kfig'][q] for q in (0, 1)) for o in L); print('  la marge à poids figés couvre celle de la vraie voiture :', c(1.), '; à 10 % près :', c(.9)); print('  garanti à poids figés mais pas avec la vraie dérivée :', sum(o['fige'][2] >= -1e-3 and o['vraie_Kfig'][2] < -1e-3 for o in L))
