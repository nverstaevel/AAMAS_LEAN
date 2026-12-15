"""La section « Les corrections de décembre 2026 » de la page vitesse : ce que la mesure avait manqué, ce qui est corrigé, et la comparaison
avant / après sur les routes 910336 à 910383 (donnees/corrections/<route>-{avant,regle}.json, écrits par joue() de grand.py). « place » est la même
version avant que l'avance au pas ne passe par le test de la règle d'aide."""
import os, json, statistics
from math import comb
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'donnees', 'corrections')
ROUTES = range(910336, 910384)
dec = lambda x, n=0: format(x, f'.{n}f').replace('.', ',')
mil = lambda n: format(n, ',').replace(',', '\u202f')


NEUVES = range(910388, 910436)   # la comparaison du 15 décembre : version du 14 (publiee, REGLE=0) et aides dans la règle (theorie)


def charge(n, routes=ROUTES): return [dict(json.load(open(os.path.join(D, f'{r}-{n}.json'))), route=r) for r in routes]


def signes(a, b):
    pl, mo = sum(x > y for x, y in zip(a, b)), sum(x < y for x, y in zip(a, b)); n = pl + mo; k = min(pl, mo)
    return mo, pl, 1. if not n else min(1., 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def chiffres(a='avant', p='regle', routes=ROUTES):
    A, P = charge(a, routes), charge(p, routes)
    F = [('Fautes du système', lambda q: sum(e['sys'] and e['n'] in 'AB' for e in q['ev'])),
         ('Insertions trop serrées lancées par le système', lambda q: sum(e['quoi'] == 'insertion' for e in q['ev'])),
         ('Insertions trop serrées lancées par le conducteur', lambda q: sum(e['quoi'] == 'insertion conducteur' for e in q['ev'])),
         ('Accidents, conducteur compris (sorties de route, contacts)', lambda q: sum(e['n'] == 'A' for e in q['ev'])),
         ('Trajets non finis en 20 minutes', lambda q: int(not q['fini'])),
         ('Changements de voie lancés par le système', lambda q: sum(d[1] == 'systeme' for d in q['dep'])),
         ('Reprises en main', lambda q: q['demandes'])] + ([('Changements de voie lancés par le conducteur', lambda q: sum(d[1] != 'systeme' for d in q['dep'])),
                                                             ('Pas de 0,5 s hors sûreté, le système conduisant', lambda q: q['hss'])] if a == 'publiee' else [])
    L = []
    for nom, f in F:
        a, p = [f(q) for q in A], [f(q) for q in P]; mo, pl, pv = signes(p, a); L.append((nom, sum(a), sum(p), mo, pl, pv))
    km = [sum(q['km'] for q in Q) for Q in (A, P)]; part = [sum(q['km_sys'] for q in Q) / k for Q, k in zip((A, P), km)]
    return L, km, part, [statistics.median(q['hs'] for q in Q) for Q in (A, P)]


def tableau(L):
    pv_ = lambda pv: '&lt; 0,001' if pv < .001 else dec(pv, 3) if pv < .1 else dec(pv, 2)
    return ''.join(f'<tr><td>{n}</td><td>{a}</td><td>{p}</td><td>{mo} / {pl}</td><td>{pv_(pv)}</td></tr>' for n, a, p, mo, pl, pv in L)


def section():
    L, km, part, med = chiffres()
    tab = tableau(L)
    return f'''
  <section class="props" aria-labelledby="s-corrections">
    <h2 id="s-corrections">Ce que la mesure avait manqué, et les corrections (14 décembre)</h2>
    <p>En décembre 2026, on a voulu mesurer sur beaucoup plus de kilomètres. Les cent premiers ont suffi à montrer des défauts, dans la mesure et dans le système. On les a corrigés avant d'aller plus loin.</p>
    <p><strong>Le compteur se trompait.</strong> Une erreur de programmation l'empêchait de reconnaître les autres véhicules dans deux règles : il ne voyait jamais une insertion trop serrée de notre voiture, et prenait pour une faute la voiture d'un autre qui se rabattait devant elle. Les pas hors sûreté des mesures plus bas (routes 36 à 75) viennent de ce compteur : <strong>ils sont à reprendre avec prudence, et ne sont pas encore recomptés</strong>. La carte avait aussi des tournants impossibles (9 routes sur 200), et le conducteur simulé sortait de la route bien trop souvent ; il a été refait, avec des coups d'œil hors de la route tirés d'études de conduite réelle.</p>
    <p><strong>Le système oubliait la voiture de derrière.</strong> Dès qu'il mettait son clignotant, le programme le croyait déjà dans la voie visée, et la contrainte « ne pas couper celui qui arrive » disparaissait. Le plan se disait garanti sans l'avoir vérifiée. Les théorèmes ne sont pas en cause : ils ne portent que sur les contraintes qu'on leur donne.</p>
    <p><strong>Ce qui a changé.</strong></p>
    <ul>
      <li><b>Ne plus oublier.</b> La contrainte « insertion » tient du clignotant à la fin du changement de voie.</li>
      <li><b>Partir garanti.</b> Un changement ne part que si son plan de vitesse est entièrement garanti, et s'il a la place de finir.</li>
      <li><b>Garder de la place.</b> Dans la mauvaise voie, la voiture s'arrête plus tôt : il lui reste de quoi changer de voie.</li>
      <li><b>Avancer au pas.</b> Arrêtée trop loin d'un stop, elle avance. C'est une aide à l'agent « progrès », jouée seulement si le plan est garanti et si la <a href="#criticite">règle de criticité</a> est respectée.</li>
      <li><b>Ne pas attendre pour rien.</b> Un agent « attente » devient critique quand la voiture reste arrêtée sans raison. À bout, il fait rendre la main.</li>
    </ul>
    <p><b>Avant et après</b>, sur 48 routes neuves, les mêmes agents au départ et le même conducteur ({dec(km[0])} km avant, {dec(km[1])} km après ; le système conduit {dec(100 * part[0])} % puis {dec(100 * part[1])} % de la distance). Une faute compte pour le système s'il conduisait à ce moment ou dans les 2 s d'avant.</p>
    <p class="note">La colonne « après » a été rejouée une fois sur ces mêmes routes, quand l'avance au pas est passée par le test de la règle d'aide. Rien n'a été réglé sur elles.</p>
    <div class="table-wrap"><table>
      <thead><tr><th></th><th>Avant</th><th>Après</th><th>Routes où c'est moins / plus</th><th>p (test des signes)</th></tr></thead>
      <tbody>{tab}</tbody>
    </table></div>
    <p><strong>Ce que ça dit.</strong> Le système coupe nettement moins souvent la route aux autres. Le nombre médian de pas de 0,5 s hors sûreté par trajet, conducteur compris, passe de {dec(med[0], 1)} à {dec(med[1], 1)}. Les accidents sont trop rares pour conclure, et ils n'ont pas baissé. Le système rend encore la main environ {dec(100 * L[6][2] / km[1])} fois pour 100 km, bien trop pour un vrai conducteur : c'est le principal défaut qui reste. Presque à l'arrêt dans les bouchons, il ne trouve souvent aucun plan de vitesse, et des reprises en main tombent en virage ou juste après, là où le conducteur simulé peut sortir de la route.</p>
  </section>
'''


def regle():
    """Pour chaque décision, comment la règle d'aide de Criticite.lean s'applique. Compté sur les 48 trajets de la comparaison du 15 décembre."""
    P = charge('theorie', NEUVES); som = lambda f: sum(f(q) for q in P)
    ch = [x for q in P for x in q['regle_change'] if x]; av, ref = som(lambda q: q['avances']), som(lambda q: q['refus'])
    ju, rf = som(lambda q: q['juges']), som(lambda q: q['refuses']); v = [x for q in P for x in q['aide_v']]; jo = sum(x[0] is not None for x in v)
    return f'''    <div class="table-wrap"><table>
      <thead><tr><th>Décision</th><th>Ce que font les criticités</th><th>La règle d'aide</th></tr></thead>
      <tbody>
        <tr><td>Choisir un plan</td><td>Les dures sont des contraintes, les molles donnent les poids du coût.</td><td>Ne s'applique pas : c'est une optimisation. La sûreté vient du bouclier, pas de la convergence.</td></tr>
        <tr><td>Changer de voie</td><td>Le plan « changer » est comparé au plan « rester » : place, droite, progrès, sûreté, coûts.</td><td><b>Vérifiée avant d'agir.</b> Un changement n'est proposé que s'il aide un agent sans rendre personne aussi critique que lui : sur {mil(ju)} examens (un par voie voisine et par pas de 0,5 s), {mil(ju - rf)} passent ; {len(ch)} changements partent.</td></tr>
        <tr><td>Avancer au pas vers un stop</td><td>Aider « progrès ».</td><td><b>Vérifiée avant d'agir</b> : {av} avances jouées ; un plan qui échoue au test est écarté ({ref} fois).</td></tr>
        <tr><td>Freiner pour le volant</td><td>Aider le couloir ou l'accélération latérale, quand l'un d'eux est le plus critique.</td><td><b>Vérifiée avant d'agir</b> : sur {mil(len(v))} demandes, {jo} freinages passent les vérifications et sont joués. Les autres ne changent rien.</td></tr>
        <tr><td>Renoncer à un changement annoncé</td><td>Le volant ne pourrait pas le tenir.</td><td>Ne s'applique pas : ce n'est pas une aide, aucun plan en cours ne change ({som(lambda q: q['annul'])} fois).</td></tr>
        <tr><td>Rendre la main</td><td>La connaissance ou l'attente est à bout, ou aucun plan ne tient.</td><td>Ne s'applique pas : on sort du système.</td></tr>
      </tbody>
    </table></div>
    <p class="note">Compté sur les 48 routes de la <a href="#s-theorie">dernière comparaison</a>. Le test est celui de <code>Tube.lean</code> (<code>aideVerifiee</code>), sur les criticités prévues par les deux plans : l'agent aidé devient strictement moins critique, et aucun autre ne monte jusqu'à son niveau d'avant. Ce qui n'est pas couvert : les criticités sont prévues, pas observées ; la convergence de <code>Criticite.lean</code> porte sur une suite d'aides, alors que la conduite enchaîne aussi des choix de plan qui ne sont pas des aides.</p>
'''


def theorie():
    """La section de la comparaison du 15 décembre : la version du 14, puis les aides dans la règle, sur 48 routes neuves."""
    L, km, part, med = chiffres('publiee', 'theorie', NEUVES)
    return f'''
  <section class="props" aria-labelledby="s-theorie">
    <h2 id="s-theorie">Des aides qui respectent la théorie</h2>
    <p>Jusqu'au 14 décembre 2026, la règle d'aide de <code>Criticite.lean</code> n'était imposée qu'à l'avance au pas. Les changements de voie la respectaient une fois sur trois, et elle n'était que constatée après coup pour l'aide au volant. En cherchant pourquoi, on a trouvé que la faute venait d'abord des criticités elles-mêmes : une règle de sûreté tenue avec toute sa marge affichait jusqu'à 0,98, alors que la théorie la veut nulle.</p>
    <ul>
      <li><b>Des criticités nulles quand tout va bien.</b> Une criticité dure est nulle tant que sa règle tient avec sa marge (<a href="#criticite">les criticités</a>).</li>
      <li><b>Changer de voie est une aide, ou rien.</b> Le changement doit aider un agent, comparé au plan « rester », sans rendre personne aussi critique que lui.</li>
      <li><b>L'aide au volant est vérifiée avant d'agir.</b> Un freinage n'est joué que si les deux plans restent garantis et si la règle tient.</li>
    </ul>
    <p>Trois défauts du simulateur, trouvés en chemin, sont corrigés pour les deux versions : une voiture en panne pouvait apparaître sous les roues ; le conducteur simulé, arrêté à cheval sur deux voies, se croyait dans la voisine ; et il pouvait relancer sans fin, à l'arrêt, un changement de voie impossible.</p>
    <p><b>La comparaison</b>, sur 48 routes neuves (910388 à 910435), les mêmes agents au départ et le même conducteur ({dec(km[0])} km puis {dec(km[1])} km ; le système conduit {dec(100 * part[0])} % puis {dec(100 * part[1])} % de la distance). Avant la mesure, un essai sur des routes déjà vues avait montré plus d'accidents ; deux autres tirages du conducteur ont montré que c'était le hasard de ses regards.</p>
    <div class="table-wrap"><table>
      <thead><tr><th></th><th>14 décembre</th><th>Aides dans la règle</th><th>Routes où c'est moins / plus</th><th>p (test des signes)</th></tr></thead>
      <tbody>{tableau(L)}</tbody>
    </table></div>
    <p><strong>Ce que ça dit.</strong> {CONCLUSION}</p>
  </section>
'''


CONCLUSION = ("Les aides respectent maintenant la théorie, sans perte qu'on puisse mesurer sur 200 km. Le système lance moins de changements de voie (135 puis 99) : "
              "il ne change plus quand rien ne s'en trouve mieux. Ses fautes passent de 5 à 1, et ses pas hors sûreté de 23 à 8 ; ces écarts restent à confirmer (p = 0,22 et 0,06). "
              "Les accidents passent de 2 à 5, dont 4 quand le conducteur conduisait seul depuis plus de 2 s. On n'y voit pas l'effet de la règle : sur les routes d'essai, avec deux "
              "autres tirages du conducteur, c'était 8 pour la version du 14 décembre et 4 pour celle-ci. Les accidents sont trop rares, sur 200 km, pour trancher dans un sens ou dans l'autre. "
              "Ce qui ne change pas : le système rend la main environ 514 fois pour 100 km. L'aide au volant, même vérifiée, ne passe que 73 fois sur 1 185 demandes, presque toujours "
              "parce qu'aucun freinage ne rend sa garantie au volant ; c'est le prochain défaut à corriger.")


def bref():
    L, km, part, _ = chiffres('publiee', 'theorie', NEUVES)
    return (f'    <p><b>Où on en est.</b> Sur 48 routes neuves et {dec(km[1])} km, le système conduit {dec(100 * part[1])} % de la distance. Ses aides respectent maintenant la règle de criticité, vérifiée avant d\'agir ; '
            f'ses fautes passent de {L[0][1]} à {L[0][2]} par rapport à la version du 14 décembre. '
            f'Il rend encore la main bien trop souvent, environ {dec(100 * L[6][2] / km[1])} fois pour 100 km. <a href="#s-theorie">Des aides qui respectent la théorie</a>.</p>\n'
            '    <p><b>Les mesures plus anciennes</b> (routes 36 à 75) comptaient mal certaines fautes et restent à recompter. Elles ont tout de même appris deux choses : on peut tenir le taux d\'erreur que les agents annoncent '
            '(<a href="#s-conforme">la borne conforme</a>), et la perte de la garantie ne se voit pas venir (<a href="#s-prevenir">prévenir</a>).</p>\n')


if __name__ == '__main__': print(chiffres())
