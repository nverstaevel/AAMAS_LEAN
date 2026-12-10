"""Alerte graduée : demander la main avant que la garantie ne tombe.

À chaque pas t, le bouclier a un plan sur l'horizon. JEU=1 en garde, pour chaque pas h de l'horizon, le jeu : la place qui
reste entre le plan prévu, sa marge et la limite, rapportée à la demi-largeur (1 : au milieu, 0 : la marge touche la limite,
négatif : le plan ne tient pas sa marge). Et la longueur couverte : le nombre de pas d'horizon avant le premier pas que les
agents ne couvrent plus.

La criticité de l'alerte est c_t = max(θ - min_{h<H} jeu_t[h], hc - couv_t) : elle monte quand le plan s'approche de la limite
dans les H prochains pas, ou quand la couverture raccourcit. On alerte si c_t > 0. On la compare à la règle « pas non garanti ».

Ce qu'on compte, sur les épisodes partis dans les limites :
- annoncée à temps : une sortie (première d'une série) avec une alerte active à un pas de [t-10, t-3], donc au moins 3 pas d'avance ;
- annoncée : une alerte active à un pas de [t-10, t] ;
- demandes : séries de pas en alerte ; utile si une sortie tombe pendant la série ou dans les 10 pas qui suivent ;
- pas en alerte : la part du temps où l'on demanderait la main.
usage, depuis scripts/commande : venv/bin/python diagnostic/alerte.py drone|chariot NOM [graines]"""
import json, os, sys, itertools, numpy as np
ici = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
BORNE_C = np.array([2., 2., .18, 2.])


def episodes(app, nom, graines):
    for g in graines:
        f = os.path.join(ici, f'donnees/drone-apprend-{g}-{nom}-0.0.json' if app == 'drone' else f'donnees/chariot2-bouclier-{g}-{nom}.json')
        for e in json.load(open(f)):
            if 'jeu' not in e: continue
            if app == 'drone': vi = [bool(v) for v in e['viol']]; dehors = False
            else:
                X = np.abs(np.array(e['etats'])) > BORNE_C; vi = [bool(x.any()) for x in X[1:]]; dehors = bool(X[0].any())
            if dehors: continue
            n = min(len(vi), len(e['jeu'])); yield [s != 'garanti' for s in e['statuts'][:n]], np.array(e['jeu'][:n]), np.array(e['couv'][:n]), vi[:n]


def compte(E, alerte):
    tot = ann = tem = dem = ut = pa = N = 0
    for ng, jeu, couv, vi in E:
        a = alerte(ng, jeu, couv); N += len(a); pa += a.sum()
        for t, v in enumerate(vi):
            if not v or (t > 0 and vi[t - 1]): continue
            tot += 1; ann += a[max(0, t - 10): t + 1].any(); tem += a[max(0, t - 10): max(0, t - 2)].any()
        t = 0
        while t < len(a):
            if a[t]:
                u = t
                while u < len(a) and a[u]: u += 1
                dem += 1; ut += any(vi[t: u + 10]); t = u
            else: t += 1
    return dict(sorties=tot, annoncees=ann, a_temps=tem, demandes=dem, utiles=ut, part=pa / max(N, 1), n_ep=len(E))


def ligne(nom, r):
    return (f"{nom:34s} sorties {r['sorties']:3d}  annoncées {r['annoncees']:3d}  à temps (≥3 pas) {r['a_temps']:3d}  "
            f"demandes {r['demandes']:4d} ({r['demandes'] / r['n_ep']:.1f}/ép.)  utiles {r['utiles']:3d} ({r['utiles'] / max(r['demandes'], 1):.0%})  "
            f"pas en alerte {r['part']:.0%}")


if __name__ == '__main__':
    app, nom = sys.argv[1], sys.argv[2]; graines = [int(x) for x in (sys.argv[3] if len(sys.argv) > 3 else '0').split(',')]
    E = [e for n in nom.split(',') for e in episodes(app, n, graines)]   # plusieurs NOM séparés par des virgules
    print(f'== {app} {nom}, graines {graines} : {len(E)} épisodes partis dans les limites')
    print(ligne('pas non garanti', compte(E, lambda ng, j, c: np.array(ng))))
    R = []
    for H, th, hc in itertools.product((1, 3, 5, 10, 20), (-.2, 0., .05, .1, .2, .3), (0, 1, 3, 5, 10)):
        r = compte(E, lambda ng, j, c: (th - j[:, :H].min(1) > 0) | (hc - c > 0)); R.append(((H, th, hc), r))
    # le front : pour chaque part du temps en alerte, la règle qui annonce le plus de sorties à temps
    R.sort(key=lambda x: (x[1]['part'], -x[1]['a_temps']))
    best = -1
    for (H, th, hc), r in R:
        if r['a_temps'] > best:
            best = r['a_temps']; print(ligne(f'H={H} θ={th} couv<{hc}', r))
