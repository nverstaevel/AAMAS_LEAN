"""La mesure de la version 5 (routes 36 à 40), lue dans donnees/vitesse5-mesure-0.json (pour assemble.py)."""
import os, json
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../donnees/')
F = D + 'vitesse5-mesure-0.json'
R = json.load(open(F)) if os.path.exists(F) else []
pc = lambda x: f'{round(100 * x)} %'
S = lambda c, k: sum(r[c][k] for r in R)

def html(): return ''

def bref():
    if not R or not R2: return ''
    return ('    <p><b>Le résultat, mesuré sur des routes neuves.</b> Une première mesure (routes 36 à 40) a montré une erreur de conception : '
            'le système reprenait la main sur une voiture arrêtée sur le marquage, qu\'il ne pouvait pas recentrer ; il faisait alors 34 pas hors sûreté. '
            'Corrigé, puis mesuré sur cinq autres routes (46 à 50) : le système conduit 87 % du temps ; sur les quatre routes comparables, '
            'les pas hors sûreté passent de 145 (conducteur seul) à 90 en partage, dont 14 quand le système conduisait, tous sur une seule route. '
            'C\'est moins bien que chaque étape prise seule, et cinq routes ne suffisent pas à le dire plus précisément. <a href="#s-mesure5">La mesure</a> le détaille.</p>\n')

F2 = D + 'vitesse5-mesure-0-corrige.json'
R2 = json.load(open(F2)) if os.path.exists(F2) else []
EXCLUES = {48}   # le conducteur seul y reste bloqué dans le trafic : pas de comparaison

def tableau(R, exclues=()):
    S = lambda c, k, Q: sum(r[c][k] for r in Q)
    Q = [r for r in R if r['route'] not in exclues]
    L = []
    for r in R:
        c, p = r['conducteur'], r['partage']
        L.append(f"<tr><td>{r['route']}{' *' if r['route'] in exclues else ''}</td><td>{c['hors_surete']} → {p['hors_surete']} ({p['hors_surete_systeme']})</td>"
                 f"<td>{c['longitudinal']} → {p['longitudinal']}</td><td>{c['lateral_pas']} → {p['lateral_pas']}</td><td>{c['sorties']} → {p['sorties']}</td>"
                 f"<td>{pc(p['systeme'])}</td><td>{pc(p['garantis'])} / {pc(p['garantis_v'])}</td><td>{p['demandes']}</td>"
                 f"<td>{p['aides_conformes'][0]} / {p['aides_conformes'][1]}</td><td>{round(c['duree'])} → {round(p['duree'])}</td></tr>")
    t = lambda k: f'{S("conducteur", k, Q)} → {S("partage", k, Q)}'
    L.append(f"<tr><td><b>Total{' hors *' if exclues else ''}</b></td><td><b>{t('hors_surete')} ({S('partage', 'hors_surete_systeme', Q)})</b></td><td>{t('longitudinal')}</td><td>{t('lateral_pas')}</td><td>{t('sorties')}</td>"
             f"<td>{pc(sum(r['partage']['systeme'] for r in Q) / len(Q))}</td><td></td><td>{S('partage', 'demandes', Q)}</td>"
             f"<td>{sum(r['partage']['aides_conformes'][0] for r in Q)} / {sum(r['partage']['aides_conformes'][1] for r in Q)}</td><td>{round(S('conducteur', 'duree', Q))} → {round(S('partage', 'duree', Q))}</td></tr>")
    return ('    <div class="table-wrap"><table>\n      <thead><tr><th>Route</th><th>Pas hors sûreté : seul → partage (système)</th><th>Longitudinaux</th><th>Latéraux</th><th>Sorties</th><th>Système conduit</th><th>Plans garantis : vitesse / volant</th><th>Demandes de main</th><th>Demandes d’aide où la règle est suivie *</th><th>Durée (s)</th></tr></thead>\n      <tbody>' + ''.join(L) + '</tbody>\n    </table></div>\n')

def section():
    if not R: return ''
    return ('''
  <section class="props" aria-labelledby="s-mesure5">
    <h2 id="s-mesure5">Les premières mesures</h2>
    <p>Deux mesures, chacune une seule fois sur des routes neuves : la première a montré une erreur de conception, corrigée ensuite ; la seconde mesure la version corrigée.</p>
    <h3>Première mesure : routes 36 à 40</h3>
    <p>Une seule fois, après l'apprentissage, sur cinq routes réservées neuves, 36 à 40 : chaque route conduite par le conducteur seul, puis en partage, avec les mêmes agents au départ de chaque route. Un pas de 0,5 s est hors sûreté si une règle y est franchie ; il est imputé au système si le système conduisait quand elle l'a été (au pas de 0,1 s pour les règles latérales).</p>
''' + tableau(R) + '''    <p><b>Ce que dit la mesure.</b> Le partage retire la moitié des pas longitudinaux du conducteur seul (40 → 20), comme à l'étape 2 ; il ne retire rien des pas latéraux (95 → 96), alors que le volant seul, à l'étape 3, en retirait presque tous (311 → 5). Le système, quand il conduit, fait 34 pas hors sûreté ; aux étapes précédentes, il en faisait de 0 à quelques-uns. Les trajets sont plus lents (2258 s → 2635 s), et le système rend la main 145 fois. <b>Ensemble, les deux AMAS font moins bien que chacun seul.</b></p>
    <h3>Pourquoi : un diagnostic, sans réglage</h3>
    <p>On a rejoué le trajet partagé des deux routes où le système fait le plus de pas hors sûreté (37 et 39), pour voir où, et sous quel statut. Rien n'a été réglé sur ces routes : une correction sera mesurée sur des routes neuves. Le rejeu ne redonne pas exactement les mêmes chiffres (route 39 : 36 pas au lieu de 51, dont 18 du système au lieu de 20) : l'apprentissage en route et les calculs parallèles ne sont pas reproductibles au bit près, et un trajet entier en garde la trace. La cause, elle, est la même sur les deux routes : <b>33 des 34 pas du système rejoués ont lieu à moins de 1,5 m/s</b>, presque tous à l'arrêt, roue sur le marquage.</p>
    <ul>
      <li><b>Le volant ne sait rien faire en dessous de 1 m/s.</b> Ses agents n'apprennent pas à l'arrêt (le modèle bicyclette n'y a pas de sens), et le volant y garde son angle. Mais l'AMAS volant se déclarait alors « garanti » sans juger son couloir : un plan figé sur le marquage passait pour sûr.</li>
      <li><b>Le système reprend la main sur une voiture déjà hors de sa voie.</b> Le conducteur, au moment où on lui a rendu la main, a souvent fini à l'arrêt de travers (dans une file, au milieu d'un changement de voie). Dès que les deux AMAS « savent », le système reprend ; il hérite d'une voiture sur le marquage qu'il ne peut pas recentrer avant de rouler, et chaque pas à l'arrêt lui est compté.</li>
      <li><b>Un seul pas du système est d'une autre nature</b> : un piéton à 19 m/s (route 39), le seul cas où la garantie, sur un plan garanti, a cédé.</li>
    </ul>
    <p>C'est donc d'abord une erreur de conception du relais, pas de la garantie : le statut « garanti » du volant ne devait pas être donné sans juger le couloir, et le système ne devrait pas reprendre une voiture qu'il ne peut pas remettre dans sa voie. Les pas latéraux du conducteur s'expliquent en partie de la même façon : les mains lui sont rendues dans les moments difficiles (145 demandes), et il en hérite.</p>
    <p>* <b>L'aide entre les deux AMAS n'a pas encore été mesurée.</b> Cette colonne compte toutes les demandes d'aide du volant (43 sur 186 suivent la règle sur ces routes 36 à 40 ; 173 sur 597 sur les routes 51 à 65), pas des aides. Rejouées sur neuf routes de réglage et d'apprentissage, 357 demandes ne contiennent que 5 aides réelles, c'est-à-dire faites pendant que le système conduit et qui touchent le plan ; une seule suit la règle. Dans 202 cas, le conducteur conduit du début à la fin. Dans tous les cas, la demande part quand la criticité de l'agent aidé est déjà au maximum. La convergence prouvée ne couvre que les aides qui passent le test.</p>
    <h3>Le correctif, et la seconde mesure : routes 46 à 50</h3>
    <p>Deux changements, rien d'autre : à l'arrêt, l'AMAS volant n'est garanti que si la voiture est dans son couloir ; et le système ne reprend la main qu'avec un plan de volant garanti, sur une voiture ni sur le marquage ni hors de la chaussée. Vérifié sur la route de réglage 4 (en partage, 22 pas hors sûreté dont 6 du système avant, 16 dont 0 après), puis mesuré une seule fois sur cinq routes neuves, 46 à 50.</p>
''' + tableau(R2, EXCLUES) + '''    <p class="etat">* Route 48 : le conducteur seul y reste bloqué dans le trafic (1238 m en 1200 s) ; elle ne compte pas dans la comparaison, comme la route 28 à l'étape 2.</p>
    <p><b>Ce que dit la seconde mesure.</b> Sur les quatre routes comparables, le partage passe de 145 à 90 pas hors sûreté (−38 %) : le latéral de 94 à 65, le longitudinal de 51 à 32 ; les trajets sont un peu plus longs (2042 s → 2210 s). Le système conduit 87 % du temps et ne fait aucun pas hors sûreté sur trois des cinq routes. Il en fait 21 sur les deux autres (7 sur la 48, 14 sur la 50). C'est bien mieux que la première mesure, et moins bien que chaque étape seule : avec le volant seul, il ne restait que 5 pas sur 311.</p>
    <p><b>Ce qu'on ne sait pas dire.</b> Rejouées, les routes 48 et 50 ne redonnent pas ces pas : 1 pas du système sur la 48 (« devant », à 0,4 m/s), aucun sur la 50. Un trajet partagé dépend de très peu : le solveur garde sa dernière solution d'un trajet à l'autre, et rejouer une route seule, hors de l'ordre de la mesure, suffit à changer la suite (constaté depuis sur les routes 67 à 69). Or l'écart entre deux passages d'une même route est du même ordre que ce qu'on mesure : cinq routes ne suffisent pas à distinguer 0 de 20 pas du système. La mesure enregistre désormais quelles règles le système a franchies ; elle ne l'enregistrait pas ici.</p>
  </section>
''')
