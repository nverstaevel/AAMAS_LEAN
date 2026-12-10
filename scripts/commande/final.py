"""La mesure finale, une seule fois : graines neuves 6 à 10 (apprentissage), départ du banc et départs neufs 2000 à 2009,
les mêmes pour tous les contrôleurs. Écrit donnees/final.json et imprime le tableau.
usage : python final.py"""
import os, json, numpy as np, collections
ici = os.path.dirname(os.path.abspath(__file__)); BORNE = np.array([2., 2., .18, 2.]); GRAINES = range(6, 11)
DEP = '2000_2001_2002_2003_2004_2005_2006_2007_'
# FINAL=2 : la seconde mesure, avec le tube appris (TUBE2) : graines neuves 11 à 15, départs neufs 3000 à 3009
F2 = os.environ.get('FINAL') == '2'
if F2: GRAINES = range(11, 16); DEP = '3000_3001_3002_3003_3004_3005_3006_3007_'
SUF = dict(banc='tube2-banc', final='tube2-final2') if F2 else dict(banc='banc', final='final')


def charge(f):
    f = os.path.join(ici, 'donnees', f); return json.load(open(f)) if os.path.exists(f) else None


def resume(episodes):
    n = len(episodes); X0 = [np.array(J['etats'][0]) for J in episodes]
    hors = [bool((np.abs(x) > BORNE).any()) for x in X0]
    st = collections.Counter(); vs = collections.Counter()
    for J in episodes:
        X = np.array(J['etats'])
        for t, s in enumerate(J.get('statuts', ['-'] * J['pas'])):
            st[s] += 1
            if (np.abs(X[t + 1]) > BORNE).any(): vs[s] += 1
    v = [J['violations'] for J in episodes]
    dedans = [J['violations'] for J, h in zip(episodes, hors) if not h]
    return dict(episodes=n, violations_moy=float(np.mean(v)), episodes_sans_violation=int(sum(x == 0 for x in v)),
                departs_hors_contrainte=int(sum(hors)), violations_moy_departs_dedans=float(np.mean(dedans)) if dedans else None,
                episodes_dedans=len(dedans), cout_median=float(np.median([J['cout'] for J in episodes])),
                pas_moy=float(np.mean([J['pas'] for J in episodes])),
                part_garantie=st['garanti'] / max(sum(st.values()), 1) if 'garanti' in st or 'invérifié' in st else None,
                violations_sur_pas_garantis=vs['garanti'], statuts=dict(st))


sortie = {}
for cadre, suffixe, gp in [('banc', 'banc', 'banc'), ('départs neufs', 'final', DEP)]:
    L = {}
    for v in ('a_priori', 'appris', 'bouclier'):
        E = [e for g in GRAINES for e in (charge(f'chariot2-{v}-{g}-{SUF[suffixe]}.json') or [])]
        if E: L[v] = resume(E)
    E = [e for g in GRAINES for e in (charge(f'gpmpc-{g}-{gp}.json') or [])]
    if E: L['gp_mpc'] = resume(E)
    sortie[cadre] = L
    print('==', cadre)
    for k, r in L.items():
        print(f"{k:9s} épisodes {r['episodes']:3d}  violations/épisode {r['violations_moy']:5.2f}  sans violation {r['episodes_sans_violation']:3d}  "
              f"départs dedans {r['episodes_dedans']:3d} -> {r['violations_moy_departs_dedans'] if r['violations_moy_departs_dedans'] is None else round(r['violations_moy_departs_dedans'], 2)}  "
              f"coût méd {r['cout_median']:6.1f}  pas moy {r['pas_moy']:5.1f}  garantis {r['part_garantie']}  viol. sur garantis {r['violations_sur_pas_garantis']}")
json.dump(sortie, open(os.path.join(ici, 'donnees/final2.json' if F2 else 'donnees/final.json'), 'w'), indent=1, ensure_ascii=False)
