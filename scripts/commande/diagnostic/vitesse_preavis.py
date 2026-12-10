"""Le préavis que donnerait le dernier plan garanti (vitesse v5), à chaque demande de reprise de main.

Aujourd'hui le système rend la main au pas même où il ne sait plus (préavis nul). Un plan garanti tient sur tout son horizon
(bouclier) : si l'on continuait à suivre le dernier plan garanti, il couvrirait encore le reste de son horizon. À une demande
au temps t, le préavis possible est
    min(10 s − (t − t_lent), 2,5 s − (t − t_volant)),
où t_lent et t_volant sont les derniers instants où le plan lent (10 s d'horizon) et le plan du volant (2,5 s) étaient garantis,
pendant que le système conduisait. C'est une borne : elle suppose que le monde reste dans ce que les agents ont prévu, et
qu'on puisse suivre un plan déjà calculé. usage : venv/bin/python diagnostic/vitesse_preavis.py 52,53,... rejeu"""
import sys, json, numpy as np
H_LENT, H_VOLANT = 10., 2.5
routes = [int(x) for x in sys.argv[1].split(',')]; k = sys.argv[2]
P = []; PL = []; PV = []; causes = {}
for r in routes:
    J = json.load(open(f'donnees/diag-vitesse-{r}-{k}.json')); t = J['t']
    for d in J.get('demandes', []):
        i = d['i']; tl = tv = None
        for j in range(i - 1, -1, -1):
            if J['qui'][j] != 'systeme': break
            if tl is None and J['statut'][j] == 'garanti': tl = t[j]
            if tv is None and J['statut_v'][j] == 'garanti': tv = t[j]
            if tl is not None and tv is not None: break
        pl = max(0., H_LENT - (t[i] - tl)) if tl is not None else 0.
        pv = max(0., H_VOLANT - (t[i] - tv)) if tv is not None else 0.
        P.append(min(pl, pv)); PL.append(pl); PV.append(pv)
        c = (d['lent'].split()[0], d['volant'].split()[0]); causes[c] = causes.get(c, 0) + 1
P, PL, PV = map(np.array, (P, PL, PV))
q = lambda x: f'médiane {np.median(x):.1f} s, 10 % {np.quantile(x, .1):.1f} s, 90 % {np.quantile(x, .9):.1f} s'
print(f'{len(P)} demandes sur {len(routes)} routes')
print('  préavis possible (les deux plans) :', q(P))
print('  borné par le plan lent seul      :', q(PL))
print('  borné par le volant seul         :', q(PV))
for s in (0.5, 1., 1.5, 2.):
    print(f'  préavis ≥ {s:.1f} s : {np.mean(P >= s):.0%} des demandes')
print('  statuts au moment de la demande (lent, volant) :', dict(sorted(causes.items(), key=lambda x: -x[1])))
