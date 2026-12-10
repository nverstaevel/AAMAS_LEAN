"""Diagnostic : où tombent les sorties de limite, et combien une demande de main au premier pas non garanti en aurait annoncé.
Sur les données déjà mesurées (drone graines 11–20, chariot graines 11–15, départs 3000–3009), sans nouveau calcul.
usage, depuis scripts/commande : venv/bin/python diagnostic/demande.py"""
import json, os, collections, numpy as np
ici = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
BORNE_C = np.array([2., 2., .18, 2.])


def episodes(app, nom):
    if app == 'drone':
        for g in range(11, 21):
            for e in json.load(open(os.path.join(ici, f'donnees/drone-apprend-{g}-{nom}-0.0.json'))):
                yield e['statuts'], [bool(v) for v in e['viol']], None
    else:
        for g in range(11, 16):
            for e in json.load(open(os.path.join(ici, f'donnees/chariot2-bouclier-{g}-{nom}.json'))):
                X = np.abs(np.array(e['etats'])) > BORNE_C
                yield e['statuts'], [bool(x.any()) for x in X[1:]], bool(X[0].any())


def diag(app, nom, K=(0, 3, 10)):
    par_statut = collections.Counter(); entrees = collections.Counter(); n_pas = collections.Counter()
    annoncees = {k: 0 for k in K}; total = 0; demandes = utiles = 0; pas_demande = 0; n = 0; ep_dehors = 0; v_dehors = 0
    for st, vi, dehors0 in episodes(app, nom):
        n += 1; st = st[:len(vi)]
        for s in st: n_pas[s.split()[0]] += 1
        ng = [s != 'garanti' for s in st]
        pas_demande += sum(ng)
        if dehors0: ep_dehors += 1; v_dehors += sum(vi); continue   # départs déjà hors limites : comptés à part
        for t, (s, v) in enumerate(zip(st, vi)):
            if not v: continue
            total += 1; par_statut[s.split()[0]] += 1
            if t == 0 or not vi[t - 1]: entrees[s.split()[0]] += 1
            for k in K:
                if any(ng[max(0, t - k): t + 1]): annoncees[k] += 1
        # demandes : séries de pas non garantis ; utile si une sortie tombe pendant la série ou dans les 3 pas qui suivent
        t = 0
        while t < len(ng):
            if ng[t]:
                u = t
                while u < len(ng) and ng[u]: u += 1
                demandes += 1; utiles += any(vi[t: u + 3]); t = u
            else: t += 1
    N = sum(n_pas.values())
    print(f'== {app} {nom} : {n} épisodes, {N} pas' + (f' ; {ep_dehors} départs déjà dehors ({v_dehors} sorties, à part)' if ep_dehors else ''))
    print('  pas par statut   ', dict(n_pas))
    print('  sorties par statut', dict(par_statut), ' total', total, ' dont entrées (pas précédent dedans)', dict(entrees))
    print('  sorties annoncées par une demande (pas non garanti dans les k pas avant) :',
          {k: f'{a}/{total} ({a / max(total, 1):.0%})' for k, a in annoncees.items()})
    print(f'  demandes (séries non garanties) {demandes} ({demandes / n:.1f} par épisode), utiles {utiles}, fausses alertes {demandes - utiles} ;'
          f' pas sous demande {pas_demande / N:.0%}')


for app, noms in (('drone', ('final', 'final-conf')), ('chariot', ('tube2-final2', 'tube2-final2-conf'))):
    for nom in noms: diag(app, nom)


def precision(app, nom, regles):
    """Par règle de déclenchement (statuts qui demandent la main) : demandes, utiles, sorties annoncées, avance (pas entre le
    début de la demande et la sortie)."""
    print(f'== {app} {nom}')
    for nr, R in regles.items():
        dem = ut = ann = tot = 0; av = []; P = 0
        for st, vi, dehors0 in episodes(app, nom):
            if dehors0: continue
            st = st[:len(vi)]; d = [s.split()[0] in R for s in st]; P += sum(d); tot += sum(vi)
            debut = None; t = 0
            for t in range(len(d)):
                if d[t] and (t == 0 or not d[t - 1]): debut = t; dem += 1
                if vi[t] and d[t]: ann += 1; av.append(t - debut)
            t = 0
            while t < len(d):
                if d[t]:
                    u = t
                    while u < len(d) and d[u]: u += 1
                    ut += any(vi[t: u + 3]); t = u
                else: t += 1
        av = np.array(av)
        print(f'  {nr:28s} demandes {dem:4d}  utiles {ut:3d} ({ut / max(dem, 1):.0%})  sorties annoncées {ann}/{tot}  '
              f'avance : 0 pas {np.mean(av == 0) if len(av) else 0:.0%}, ≥ 3 pas {np.mean(av >= 3) if len(av) else 0:.0%}, médiane {np.median(av) if len(av) else 0:.0f}')


REG = {'tout non garanti': {'repli', 'non', 'invérifié'}, 'repli': {'repli'}, 'non couvert': {'non'}, 'invérifié': {'invérifié'},
       'repli ou non couvert': {'repli', 'non'}}
for app, noms in (('drone', ('final', 'final-conf')), ('chariot', ('tube2-final2', 'tube2-final2-conf'))):
    for nom in noms: precision(app, nom, REG)
