"""Écrit page/donnees.js : un trajet rejoué (ETTh2, TCN, H = 24, graine 0, réglage), depuis donnees/v2-ETTh2-TCN-24-0.npz
(venv/bin/python agents2.py ETTh2 TCN 24 0 avec SAUVE=1).
- la série vraie de chaque variable sur tout le test ;
- par jour : l'erreur (MSE) du modèle, de la dernière valeur et des agents, la part de chaque statut, la criticité des sources ;
- toutes les 6 heures : la prévision complète (24 pas) du modèle, des agents, leur demi-intervalle, le statut et les agents consultés,
  et ce qui avait été prévu une heure plus tôt pour l'instant présent (p1 ± d1) ;
- heure par heure : la surprise à un pas de chaque variable."""
import os, json
import numpy as np

S = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(S, '..', 'donnees')
d = np.load(os.path.join(D, 'v2-ETTh2-TCN-24-0.npz'))
y, mo, nf, pr, de = d['y'], d['modele'], d['naif'], d['pred'], d['demi']
st, qui, na, viv, cs = d['statut'], d['qui'], d['nact'], d['vivants'], d['crit_src']
sp = np.nan_to_num(d['surprise'], nan=0., posinf=99.)                 # surprise à un pas, heure par heure
N, H, C = y.shape; PAS = 6; JOUR = 24
r2 = lambda a: np.round(np.asarray(a, float), 2).tolist()
serie = y[:, 0, :]                                   # la valeur vraie à chaque heure (premier pas de chaque échantillon)
jours = []
for a in range(0, N - JOUR + 1, JOUR):
    s = slice(a, a + JOUR)
    m = lambda p: ((p[s] - y[s]) ** 2).mean((0, 1))   # par variable
    jours.append(dict(modele=r2(m(mo)), naif=r2(m(nf)), agents=r2(m(pr)),
                      parts=[r2((st[s] == i).mean(0)) for i in range(4)], crit=r2(cs[s].mean(0)), vivants=int(viv[a])))
instants = list(range(0, N, PAS))
prev = dict(k=instants, modele=[r2(mo[k].T) for k in instants], agents=[r2(pr[k].T) for k in instants],
            demi=[r2(de[k].T) for k in instants], statut=[st[k].tolist() for k in instants], qui=[qui[k].tolist() for k in instants],
            nact=[na[k].tolist() for k in instants], surprise=[r2(np.minimum(sp[k], 99)) for k in instants],
            p1=[r2(pr[k - 1, 0]) if k else None for k in instants], d1=[r2(de[k - 1, 0]) if k else None for k in instants], vivants=[int(viv[k]) for k in instants])
tot = lambda p: float(((p - y) ** 2).mean())
resume = dict(N=N, H=H, C=C, variables=['HUFL', 'HULL', 'MUFL', 'MULL', 'LUFL', 'LULL', 'OT'], debut=dict(jour=int(d['jour'][0]), heure=int(d['heure'][0])),
              mse=dict(modele=tot(mo), naif=tot(nf), agents=tot(pr)), couverture=float((np.abs(pr - y) <= de).mean()),
              parts=[float((st == i).mean()) for i in range(4)])
heure = dict(surprise=[np.round(np.minimum(sp[:, c], 99), 1).tolist() for c in range(C)])
out = 'const SERIES = ' + json.dumps(dict(resume=resume, serie=r2(serie.T), jours=jours, prev=prev, heure=heure), separators=(',', ':')) + ';\n'
open(os.path.join(S, 'donnees.js'), 'w').write(out)
print('ok', len(out) // 1024, 'Ko', resume['mse'])
