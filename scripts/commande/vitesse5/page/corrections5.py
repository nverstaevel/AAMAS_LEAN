"""La section « Les corrections de décembre 2026 » de la page vitesse : ce que la mesure avait manqué, ce qui est corrigé, et la comparaison
avant / après sur les routes 910336 à 910383 (donnees/corrections/<route>-{avant,regle}.json, écrits par joue() de grand.py). « place » est la même
version avant que l'avance au pas ne passe par le test de la règle d'aide."""
import os, json, statistics
from math import comb
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'donnees', 'corrections')
ROUTES = range(910336, 910384)
dec = lambda x, n=0: format(x, f'.{n}f').replace('.', ',')


def charge(n): return [dict(json.load(open(os.path.join(D, f'{r}-{n}.json'))), route=r) for r in ROUTES]


def signes(a, b):
    pl, mo = sum(x > y for x, y in zip(a, b)), sum(x < y for x, y in zip(a, b)); n = pl + mo; k = min(pl, mo)
    return mo, pl, 1. if not n else min(1., 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def chiffres():
    A, P = charge('avant'), charge('regle')
    F = [('Fautes du système', lambda q: sum(e['sys'] and e['n'] in 'AB' for e in q['ev'])),
         ('Insertions trop serrées lancées par le système', lambda q: sum(e['quoi'] == 'insertion' for e in q['ev'])),
         ('Insertions trop serrées lancées par le conducteur', lambda q: sum(e['quoi'] == 'insertion conducteur' for e in q['ev'])),
         ('Accidents, conducteur compris (sorties de route, contacts)', lambda q: sum(e['n'] == 'A' for e in q['ev'])),
         ('Trajets non finis en 20 minutes', lambda q: int(not q['fini'])),
         ('Changements de voie lancés par le système', lambda q: sum(d[1] == 'systeme' for d in q['dep'])),
         ('Reprises en main', lambda q: q['demandes'])]
    L = []
    for nom, f in F:
        a, p = [f(q) for q in A], [f(q) for q in P]; mo, pl, pv = signes(p, a); L.append((nom, sum(a), sum(p), mo, pl, pv))
    km = [sum(q['km'] for q in Q) for Q in (A, P)]; part = [sum(q['km_sys'] for q in Q) / k for Q, k in zip((A, P), km)]
    return L, km, part, [statistics.median(q['hs'] for q in Q) for Q in (A, P)]


def section():
    L, km, part, med = chiffres()
    tab = ''.join(f'<tr><td>{n}</td><td>{a}</td><td>{p}</td><td>{mo} / {pl}</td><td>{'&lt; 0,001' if pv < .001 else dec(pv, 3) if pv < .1 else dec(pv, 2)}</td></tr>' for n, a, p, mo, pl, pv in L)
    return f'''
  <section class="props" aria-labelledby="s-corrections">
    <h2 id="s-corrections">Ce que la mesure avait manqué, et les corrections</h2>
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
    """Pour chaque décision, la règle d'aide de Criticite.lean est-elle respectée ? Compté sur les 48 trajets."""
    P = charge('regle'); som = lambda f: sum(f(q) for q in P)
    ch = [x for q in P for x in q['regle_change'] if x]; av, ref = som(lambda q: q['avances']), som(lambda q: q['refus'])
    n, reel = som(lambda q: len(q['verif'])), som(lambda q: sum(q['reelle'])); ok = som(lambda q: sum(a and b for a, b in zip(q['verif'], q['reelle'])))
    return f'''    <div class="table-wrap"><table>
      <thead><tr><th>Décision</th><th>Ce que font les criticités</th><th>La règle d'aide</th></tr></thead>
      <tbody>
        <tr><td>Choisir un plan</td><td>Les dures sont des contraintes, les molles donnent les poids du coût.</td><td>Ne s'applique pas : c'est une optimisation. La sûreté vient du bouclier, pas de la convergence.</td></tr>
        <tr><td>Avancer au pas vers un stop</td><td>Aider « progrès », quand il est le plus critique.</td><td><b>Vérifiée avant d'agir</b>, sur les criticités prévues : {av} avances jouées. Un plan qui échoue au test est écarté ({ref} fois).</td></tr>
        <tr><td>Changer de voie</td><td>Le changement part s'il est garanti et coûte moins que rester.</td><td><b>Comptée, pas imposée</b> : {sum(x[2] for x in ch)} changements sur {len(ch)} la respectent, sur les criticités prévues.</td></tr>
        <tr><td>Ralentir pour le volant, ou renoncer à un changement</td><td>Aider le couloir ou l'accélération latérale, plus critiques que tout l'AMAS vitesse.</td><td><b>Constatée après coup</b> : sur {n} demandes, {reel} ont vraiment touché le plan pendant que le système conduisait, dont {ok} dans la règle.</td></tr>
        <tr><td>Rendre la main</td><td>La connaissance ou l'attente est à bout, ou aucun plan ne tient.</td><td>Ne s'applique pas : on sort du système.</td></tr>
      </tbody>
    </table></div>
    <p class="note">Compté sur les 48 routes de la <a href="#s-corrections">dernière comparaison</a>. Le test est celui de <code>Tube.lean</code> (<code>aideVerifiee</code>) : l'agent aidé devient strictement moins critique, et aucun autre ne monte jusqu'à son niveau d'avant.</p>
'''


def bref():
    L, km, part, _ = chiffres()
    return (f'    <p><b>Où on en est.</b> Sur 48 routes et {dec(km[1])} km, le système conduit {dec(100 * part[1])} % de la distance. Les dernières corrections font passer ses fautes de {L[0][1]} à {L[0][2]}. '
            f'Il rend encore la main bien trop souvent, environ {dec(100 * L[6][2] / km[1])} fois pour 100 km. <a href="#s-corrections">Les corrections et la comparaison</a>.</p>\n'
            '    <p><b>Les mesures plus anciennes</b> (routes 36 à 75) comptaient mal certaines fautes et restent à recompter. Elles ont tout de même appris deux choses : on peut tenir le taux d\'erreur que les agents annoncent '
            '(<a href="#s-conforme">la borne conforme</a>), et la perte de la garantie ne se voit pas venir (<a href="#s-prevenir">prévenir</a>).</p>\n')


if __name__ == '__main__': print(chiffres())
