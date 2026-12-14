"""La section « borne conforme » de la page vitesse : mesure sur les routes neuves 51–65, sans et avec la borne conforme."""
import os, json
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'donnees')
def charge(v):
    R = []
    for a in ('51', '56'):
        f = os.path.join(D, f'vitesse5-mesure-0-{v}-{a}.json')
        if os.path.exists(f): R += json.load(open(f))
    return {q['route']: q for q in R}
B, C = charge('base'), charge('conf')
ROUTES = sorted(set(B) & set(C))
fr = lambda x: f'{x:.0%}'.replace('%', ' %')

def finie(q): return q['partage']['duree'] < 1199

def section():
    if not ROUTES: return ''
    L = []; tb = [0, 0]; tc = [0, 0]; ex = []
    for r in ROUTES:
        b, c = B[r]['partage'], C[r]['partage']; ok = finie(B[r]) and finie(C[r])
        if ok: tb[0] += b['hors_surete']; tb[1] += b['hors_surete_systeme']; tc[0] += c['hors_surete']; tc[1] += c['hors_surete_systeme']
        else: ex.append(r)
        q = C[r].get('conforme', {}); taux = max(x / max(v['n'], 1) for v in q.values() for x in v['rates']) if q else None
        L.append(f"<tr{' class=\"exclue\"' if not ok else ''}><td>{r}</td><td>{B[r]['conducteur']['hors_surete']}</td><td>{b['hors_surete']} ({b['hors_surete_systeme']})</td><td>{c['hors_surete']} ({c['hors_surete_systeme']}){'' if finie(C[r]) else ', bloquée à ' + format(c['distance'], '.0f') + ' m'}</td>"
                 f"<td>{fr(b['systeme'])} / {fr(c['systeme'])}</td><td>{b['demandes']} / {c['demandes']}</td><td>{'' if taux is None else format(100 * taux, '.1f').replace('.', ',') + ' %'}</td></tr>")
    tab = ('    <div class="table-wrap"><table>\n      <thead><tr><th>Route</th><th>Conducteur seul : pas hors sûreté</th><th>Sans calibration : pas hors sûreté (dont système)</th><th>Borne conforme : pas hors sûreté (dont système)</th><th>Système conduit : sans / avec</th><th>Demandes de main : sans / avec</th><th>Pire taux de ratés d\'un groupe (visé : 5 %)</th></tr></thead>\n      <tbody>'
           + ''.join(L) + '</tbody>\n    </table></div>\n')
    n = len(ROUTES) - len(ex)
    return f'''
  <section aria-labelledby="s-conforme">
    <h2 id="s-conforme">La borne conforme : une promesse tenue, pas moins d'écarts</h2>
    <p><b>Le maillon faible.</b> Toute la garantie repose sur l'erreur que chaque agent s'attribue : le bouclier tient si elle couvre l'erreur réelle. Elle valait jusqu'ici deux écarts-types de ses résidus, sans que personne ne vérifie qu'elle tenait. Sur le drone, elle était dépassée jusqu'à 46 % du temps sur une composante.</p>
    <p><b>La borne conforme adaptative</b> (Gibbs et Candès, 2021). Chaque groupe d'agents (la voiture : Δv et énergie ; les autres usagers ; la direction : vitesse latérale, lacet, angle du volant) multiplie son erreur annoncée par une échelle, composante par composante. Après chaque pas, il compare l'erreur réelle à sa borne : s'il l'a ratée, l'échelle monte ; sinon, elle baisse un peu. On ajuste le logarithme de l'échelle, ce qui la fait converger en une dizaine de ratés au lieu d'une centaine. C'est une criticité au sens de l'AMAS : l'écart entre la promesse d'un agent et ce qu'il tient, et l'action qui la résorbe.</p>
    <p><b>Prouvé en Lean</b> (<code>Conforme.lean</code>, sans hypothèse de probabilité) : sur <em>toute</em> suite d'erreurs bornées, même adverse, même quand la dynamique change, le nombre de ratés reste à une constante près du taux visé α (<code>rates_proches</code>) ; et un pas qui sort de la limite est forcément un pas raté (<code>violations_au_plus_rates</code>), donc les sorties sont au plus une fraction α des pas, à une constante près (<code>violations_bornees</code>). Avec un pas réglé par la criticité, la convergence est plus rapide, et le théorème dit ce que la promesse y perd (<code>ratesK_taux</code>).</p>
    <p><b>Réglé sur la route 4 seulement.</b> La calibration dit quelque chose de nouveau : la voiture <em>surestimait</em> son erreur de vitesse (échelle 0,37), la direction sous-estimait la sienne (×1,7 sur la vitesse latérale, ×1,4 sur l'angle), les autres usagers étaient justes. α = 5 %. Un essai à α = 1 % a fait moins bien sur la même route (un seul trajet, et un trajet change pour très peu) : on garde 5 %. La mesure part de l'échelle calibrée sur la route 4, et continue de l'ajuster en route.</p>
    <p><b>Mesuré une seule fois</b>, sur 15 routes neuves (51 à 65), sans et avec la borne conforme, les mêmes routes et le même conducteur.</p>
{tab}    <p><strong>Mesuré.</strong> La borne fait ce que le théorème promet : chaque groupe d'agents rate sa borne entre 4,8 % et 5,8 % du temps, sur chaque route (visé : 5 %). Mais elle ne réduit pas les écarts. Sur les {n} routes finies par les deux versions : {tb[0]} pas hors sûreté sans calibration, {tc[0]} avec ; quand le système conduit, {tb[1]} contre {tc[1]}, mais 19 des {tb[1]} sans calibration viennent de la seule route 53, et route par route la borne conforme fait moins bien sur 6 routes, mieux sur 2. Ni les plans garantis (82 % et 83 %) ni la part de conduite du système (87 % et 86 %) ne bougent.</p>
    <p><strong>Une route bloquée.</strong> Sur la route 51, la version conforme s'arrête à 1 127 m, à cheval sur le marquage, dans un bouchon dont les usagers simulés ne repartent plus jusqu'à la fin des 20 minutes : 1 351 pas hors sûreté. Le rejeu le reproduit. C'est le blocage déjà vu sur la route 48, un défaut du trafic simulé, que le trajet conforme a rencontré et l'autre non. La route est sortie des totaux ; la règle « un trajet qui n'arrive pas au bout est compté à part » a été fixée après la route 51, avant les routes 56 à 65, où aucun trajet n'a bloqué.</p>
    <p><strong>Ce qu'on en retient.</strong> Avec la borne conforme, le mot « garanti » a un taux d'erreur connu et borné. Elle reste une option : la <a href="#s-corrections">dernière comparaison</a> est faite sans elle, avec l'erreur annoncée d'origine (deux écarts-types). Mais rendre l'erreur annoncée juste n'a pas fait baisser les écarts : ils ont donc d'autres causes, que cette mesure ne départage pas (plans non garantis, reprises de main, trafic), et un trajet change pour très peu, ce qui noie les petits effets. Le drone, mesuré sur dix graines neuves, dit la même chose : la borne conforme tient ses ratés sous 4 % (contre près de 10 % sans elle), garde neuf pas sur dix garantis, et ne change pas les sorties de limite (81 contre 88 sur cent vols, p = 0,63) ; sur les cinq premières graines seules, elle semblait les aggraver. Le chariot aussi, sur cinq graines neuves : ratés de 3,2 à 5,1 %, pas garantis inchangés (70 %), sorties inchangées pour les départs dans les limites (0,17 par épisode).</p>
  </section>
'''

def bref():
    if not ROUTES: return ''
    return ('    <p><b>La borne conforme.</b> Chaque groupe d\'agents calibre maintenant son erreur annoncée en route, avec une garantie prouvée en Lean sur toute suite d\'erreurs : sur 15 routes neuves, chacun rate sa borne 5 % du temps, comme promis. Mais les écarts ne baissent pas.</p>\n')
