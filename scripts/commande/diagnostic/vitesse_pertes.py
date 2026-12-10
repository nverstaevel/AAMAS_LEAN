"""Pourquoi la garantie du plan lent tombe (vitesse v5), et l'aurait-on vu venir ?

Sur les journaux JOURNAL=1 (jeux du plan lent par contrainte, usagers en cause, surprise de chaque usager vu), à chaque pas
lent où le plan passe de « garanti » à non garanti pendant que le système conduit :
- la contrainte qui lâche (le plus petit jeu) ;
- sa famille : usager (devant, distance, insertion), croisement (cède : voitures qui croisent, piétons), infrastructure
  (vitesse, feu, stop, voie) ;
- pour un usager : nouveau (absent du plan au pas lent d'avant) ou déjà là ; et sa surprise (|Δv réel − prévu| ÷ erreur
  annoncée) : > 1, il est sorti de sa marge ;
- l'avance de deux signaux possibles : la surprise d'un usager en cause (> 1) et la criticité instantanée de la contrainte
  (son jeu sous un seuil), mesurée comme le temps depuis lequel le signal est allumé sans interruption avant la perte.
usage : venv/bin/python diagnostic/vitesse_pertes.py ETIQUETTE-1,ETIQUETTE-2,...   (fichiers donnees/journal-vitesse5<ETIQUETTE>-<route>.json)"""
import sys, glob, json, collections, numpy as np
FAM = dict(devant='usager', distance='usager', insertion='usager', cede='croisement', vitesse='infrastructure', feu='infrastructure',
           stop='infrastructure', voie='infrastructure')
fichiers = [f for e in sys.argv[1].split(',') for f in sorted(glob.glob(f'donnees/journal-vitesse5{e}-*.json'))]
ev = []; n_gar = 0; AL = {th: [0, 0] for th in (1., 3., 5.)}   # pas lents garantis en alerte (jeu min < th) : total, suivis d'une perte sous 3 s
for f in fichiers:
    J = json.load(open(f)); L = J.get('lent_j', []); Z = {d['i']: {int(k): v for k, v in d['z'].items()} for d in J.get('surprise', [])}; t = J['t']
    for j in range(1, len(L)):
        a, b = L[j - 1], L[j]; i = b['i']
        if J['qui'][min(i, len(J['qui']) - 1)] != 'systeme': continue
        if a['statut'] == 'garanti': n_gar += 1
        if a['statut'] == 'garanti' and a['jeux']:
            perte = any(L[jj - 1]['statut'] == 'garanti' and L[jj]['statut'] != 'garanti' for jj in range(j, min(j + 6, len(L))))
            for th in AL:
                if min(a['jeux'].values()) < th: AL[th][0] += 1; AL[th][1] += perte
        if not (a['statut'] == 'garanti' and b['statut'] != 'garanti'): continue
        nom = min(b['jeux'], key=b['jeux'].get) if b['jeux'] else '?'; fam = FAM.get(nom, '?')
        ids_av = {o[0] for o in a['objs']}; ids = [o[0] for o in b['objs']]; nouveaux = [x for x in ids if x not in ids_av]
        zmax = max([Z.get(i, {}).get(x, 0.) for x in ids] + [Z.get(a['i'], {}).get(x, 0.) for x in ids] + [0.])
        # avance : depuis combien de pas lents consécutifs (avant la perte) le signal est allumé
        def avance(allume):
            k = 0
            while j - 1 - k >= 0 and allume(L[j - 1 - k]): k += 1
            return k * .5
        av_sur = avance(lambda d: max([Z.get(d['i'], {}).get(x, 0.) for x in ids] + [0.]) > 1.)
        av_jeu = {th: avance(lambda d, th=th: d['jeux'].get(nom, 10.) < th) for th in (1., 3., 5.)}
        ev.append(dict(f=f.split('-')[-1][:-5], t=round(t[min(i, len(t) - 1)], 1), nom=nom, fam=fam, nouveau=bool(nouveaux), zmax=zmax, av_sur=av_sur, av_jeu=av_jeu))
print(f'{len(fichiers)} trajets ; {len(ev)} pertes de garantie du plan lent (système au volant), sur {n_gar} pas lents garantis')
c = collections.Counter((e['fam'], e['nom']) for e in ev)
print('contrainte qui lâche :', dict(c.most_common()))
U = [e for e in ev if e['fam'] == 'usager']
if U:
    print(f"usagers : {len(U)} pertes ; usager nouveau dans le plan {sum(e['nouveau'] for e in U)} ; déjà là et sorti de sa marge (surprise > 1) "
          f"{sum((not e['nouveau']) and e['zmax'] > 1 for e in U)} ; déjà là, dans sa marge {sum((not e['nouveau']) and e['zmax'] <= 1 for e in U)}")
for nomsig, cle in (('surprise > 1', 'av_sur'),):
    a = np.array([e[cle] for e in ev]); print(f'avance de « {nomsig} » : ≥ 1 s {np.mean(a >= 1):.0%}, ≥ 2 s {np.mean(a >= 2):.0%} des pertes')
for th in (1., 3., 5.):
    a = np.array([e['av_jeu'][th] for e in ev]); print(f'avance de « jeu de la contrainte < {th:g} » : ≥ 1 s {np.mean(a >= 1):.0%}, ≥ 2 s {np.mean(a >= 2):.0%}')
for th, (n, p) in AL.items():
    print(f'alerte « jeu min < {th:g} » sur les pas garantis : allumée {n / max(n_gar, 1):.0%} du temps, suivie d\'une perte sous 3 s {p / max(n, 1):.0%} du temps')
if '-v' in sys.argv:
    for e in ev: print(e)
