"""Les dernières sections de la page vitesse : où le système se trompe et s'il peut prévenir (mesure du préavis, routes neuves
66–75), pourquoi la garantie tombe (diagnostic sur le réglage), et le bilan du cycle."""
import os, json, statistics
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'donnees')


def charge(v):
    R = {}
    for a in ('66', '71'):
        f = os.path.join(D, f'vitesse5-mesure-0-{v}-{a}.json')
        if os.path.exists(f):
            for q in json.load(open(f)): R[q['route']] = q
    return R


A, P = charge('ref'), charge('pv')
ROUTES = sorted(set(A) & set(P))
pc = lambda x: f'{x:.0%}'.replace('%', ' %')
dec = lambda x, n=1: format(x, f'.{n}f').replace('.', ',')
finie = lambda q: q['partage']['duree'] < 1199

# Le verdict, écrit à la main après lecture de la mesure (rien n'est réglé sur ces routes)
VERDICT = ('    <p><strong>Mesuré.</strong> Le total baisse de 529 à 185 pas hors sûreté, mais ce chiffre trompe. Sur la route 71, sans préavis, la voiture '
           's\'arrête à cheval sur le marquage, conducteur au volant, et y reste : 316 des 324 pas viennent de là. Avec préavis, le trajet a pris un autre '
           'chemin dans le trafic et ne s\'y est pas trouvé : un trajet change vite pour très peu, et une seule route ne dit pas que le préavis l\'a évité. Sans cette route, 205 contre 172. '
           'Route par route, le préavis fait un peu plus d\'écarts sur 7 routes sur 10 (p = 0,34) : rendre la main plus souvent (366 demandes contre 242) '
           'met plus souvent au volant un conducteur imparfait.</p>\n'
           '    <p>Ce qu\'il fait bien : les pas hors sûreté <em>du système</em> passent de 59 à 23. L\'essentiel se joue sur la route 74, qui reproduit '
           'la situation de la route 53 (le système conduit des secondes sur un plan de vitesse non garanti, derrière un véhicule qui freine) : 53 pas '
           'du système sans préavis, 16 avec. Le préavis est plus long que sur le réglage : 1 s en médiane, au moins 2 s dans 44 % des remises de main, '
           'presque rien dans les autres.</p>\n'
           '    <p><strong>Ce qu\'on en retient.</strong> Rendre la main quand la garantie ne revient pas est juste du côté du système : il ne conduit plus '
           'longtemps sur un plan qu\'il ne garantit pas. Mais le conducteur prévenu ne fait pas mieux que le système non garanti, et sur une mesure de '
           '10 routes, rien ne départage les deux pour la sûreté totale. Un préavis d\'une seconde ne suffit pas à un vrai conducteur.</p>\n')


def signes(a, b):
    """Test des signes bilatéral, apparié : (plus, moins, p)."""
    from math import comb
    plus = sum(x > y for x, y in zip(a, b)); moins = sum(x < y for x, y in zip(a, b)); n = plus + moins
    if n == 0: return plus, moins, 1.
    k = min(plus, moins); p = min(1., 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)
    return plus, moins, p


def mesure():
    if not ROUTES:
        return '    <p><em>La mesure sur les routes neuves 66 à 75 est en cours ; elle s\'affichera ici.</em></p>\n'
    L = []; ok = [r for r in ROUTES if finie(A[r]) and finie(P[r])]; tous = []
    for r in ROUTES:
        a, p = A[r]['partage'], P[r]['partage']; pv = p.get('preavis') or []; tous += pv
        med = dec(statistics.median(pv)) + ' s' if pv else '—'
        L.append(f"<tr{'' if r in ok else ' class=\"exclue\"'}><td>{r}</td><td>{A[r]['conducteur']['hors_surete']}</td>"
                 f"<td>{a['hors_surete']} ({a['hors_surete_systeme']})</td><td>{p['hors_surete']} ({p['hors_surete_systeme']})</td>"
                 f"<td>{pc(a['systeme'])} / {pc(p['systeme'])}</td><td>{a['demandes']} / {p['demandes']}</td><td>{med}</td></tr>")
    s = lambda R, k: sum(R[r]['partage'][k] for r in ok)
    tot = (f"<tr><td><b>Total ({len(ok)} routes finies)</b></td><td>{sum(A[r]['conducteur']['hors_surete'] for r in ok)}</td>"
           f"<td>{s(A, 'hors_surete')} ({s(A, 'hors_surete_systeme')})</td><td>{s(P, 'hors_surete')} ({s(P, 'hors_surete_systeme')})</td>"
           f"<td></td><td>{s(A, 'demandes')} / {s(P, 'demandes')}</td>"
           f"<td>{dec(statistics.median(tous)) + ' s' if tous else '—'}</td></tr>")
    pl, mo, p = signes([P[r]['partage']['hors_surete'] for r in ok], [A[r]['partage']['hors_surete'] for r in ok])
    un = sum(x >= 1 for x in tous) / max(len(tous), 1); deux = sum(x >= 2 for x in tous) / max(len(tous), 1)
    return ('    <div class="table-wrap"><table>\n      <thead><tr><th>Route</th><th>Conducteur seul : pas hors sûreté</th>'
            '<th>Sans préavis : pas hors sûreté (dont système)</th><th>Avec préavis : pas hors sûreté (dont système)</th>'
            '<th>Système conduit : sans / avec</th><th>Demandes de main : sans / avec</th><th>Préavis médian</th></tr></thead>\n      <tbody>'
            + ''.join(L) + tot + '</tbody>\n    </table></div>\n'
            f'    <p class="note">Avec préavis, route par route : plus de pas hors sûreté sur {pl}, moins sur {mo} (p = {dec(p, 2)} au test des signes). '
            f'Sur {len(tous)} remises de main, le conducteur a été prévenu au moins 1 s avant dans {pc(un)} des cas, au moins 2 s avant dans {pc(deux)}.'
            + (' Une route qui n\'a pas fini dans les 20 minutes est grisée et sortie des totaux.' if len(ok) < len(ROUTES) else '') + '</p>\n'
            + VERDICT)


def section():
    return f'''
  <section aria-labelledby="s-prevenir">
    <h2 id="s-prevenir">Où le système se trompe, et peut-il prévenir ?</h2>
    <p><b>Le diagnostic.</b> On a rejoué à l'identique les 13 routes de la mesure sans borne conforme (les chiffres retombent exactement), en enregistrant le statut de chaque plan. Le système y fait 21 pas hors sûreté. 18 tombent sur un plan de vitesse <em>non garanti</em> (12 invérifiés, 6 en repli), 2 seulement sur un pas où les deux plans étaient garantis (un piéton), sur 9 355 pas de ce genre. Et 19 des 21 viennent d'une seule situation, sur la route 53 : le système a conduit plusieurs secondes sur un plan de vitesse qu'il ne garantissait plus, derrière un véhicule qui freinait. Comme sur le chariot et le drone, il sait où il est faible ; il ne s'en servait pas pour rendre la main.</p>
    <p><b>Combien de temps avant, le conducteur peut-il être prévenu ?</b> Tant qu'un plan est garanti, il dit ce qui va se passer sur son horizon : 10 s pour la vitesse, 2,5 s pour le volant. En suivant le dernier plan garanti, on pourrait prévenir 2,3 s avant de rendre la main (médiane), et le volant borne tout. Mais suivre ce plan en aveugle, essayé sur la route de réglage, fait pire : 47 pas hors sûreté contre 16. Un plan cesse d'être garanti justement quand le monde sort de ses prévisions, et l'ancien plan reposait sur elles. On garde donc un autre préavis : le système continue de replanifier, prévient dès que la garantie tombe, et rend la main 2 s plus tard si elle n'est pas revenue (tout de suite si aucun plan ne tient). Sur le réglage, la sûreté ne change pas, et le préavis réel est court : 0,6 s en médiane, car la garantie tombe souvent juste avant que plus rien ne tienne.</p>
    <p><b>Mesuré une seule fois</b>, sur 10 routes neuves (66 à 75), sans et avec préavis, les mêmes routes et le même conducteur.</p>
{mesure()}  </section>

  <section aria-labelledby="s-pertes">
    <h2 id="s-pertes">Pourquoi la garantie tombe, et l'agent qu'il faudrait aider</h2>
    <p>Pour prévenir plus tôt, il faudrait voir venir la chute de la garantie. On a enregistré, sur la route de réglage et 8 routes d'apprentissage, la contrainte qui lâche à chaque fois que le plan de vitesse perd sa garantie pendant que le système conduit : 148 fois sur 6 473 pas garantis.</p>
    <div class="table-wrap"><table>
      <thead><tr><th>Contrainte qui lâche</th><th>Pertes</th><th>Ce qui s'est passé</th></tr></thead>
      <tbody><tr><td>Le véhicule de devant</td><td>111</td><td>59 fois il faisait ce que son agent annonçait ; 41 fois il en est sorti (il a freiné plus fort que prévu) ; 11 fois il venait d'entrer dans le plan</td></tr>
      <tr><td>Céder le passage (croisement, piéton)</td><td>16</td><td rowspan="2">Un élément de la carte entre dans l'horizon, ou la marge s'accumule jusqu'à lui</td></tr>
      <tr><td>Limitation, stop, feu</td><td>21</td></tr></tbody>
    </table></div>
    <p><b>La criticité des autres usagers.</b> La surprise d'un usager, l'écart entre ce qu'il fait et ce que son agent annonçait, rapporté à l'erreur annoncée, est une criticité naturelle : au-delà de 1, l'agent s'est trompé sur lui. On l'a comparée, comme signal d'alerte, au jeu qui reste à la contrainte « devant ». Une perte compte comme annoncée si le signal était allumé entre 1,5 et 5 s avant ; le hasard est ce qu'annoncerait un signal allumé aussi souvent, au hasard.</p>
    <div class="table-wrap"><table>
      <thead><tr><th>Signal, sur les pas garantis</th><th>Allumé</th><th>Suivi d'une perte sous 3 s</th><th>Pertes annoncées 1,5 à 5 s avant</th><th>Au hasard</th></tr></thead>
      <tbody><tr><td>Surprise du véhicule de devant &gt; 1</td><td>10 % du temps</td><td>28 % (10 % en moyenne)</td><td>62 %</td><td>~51 %</td></tr>
      <tr><td>Jeu « devant » &lt; 3 m</td><td>30 %</td><td>19 %</td><td>75 %</td><td>~92 %</td></tr>
      <tr><td>Jeu « devant » qui baisse de plus de 1 m en 1 s</td><td>4,5 %</td><td>18 %</td><td>32 %</td><td>~28 %</td></tr></tbody>
    </table></div>
    <p>La surprise est un vrai signal, mais faible : après elle, une perte suit presque trois fois plus souvent qu'à l'ordinaire, mais elle n'annonce guère mieux que le hasard. Le jeu n'apporte rien : le plan suit le véhicule de devant au plus près de la distance permise, un jeu faible est l'état normal.</p>
    <p><b>Aider l'usager critique.</b> L'idée des AMAS : plutôt que d'annoncer la perte, l'éviter en aidant l'agent le plus critique. Quand un usager vient de surprendre, le plan de vitesse le suppose capable de freiner à fond pendant 2 s au lieu d'un demi-pas, pendant 3 s. Essayé sur les mêmes 9 routes de réglage : les pertes de garantie passent de 148 à 191, les pas hors sûreté de 105 à 211 (dont système : 10 et 10), les trajets s'allongent de 5 %. L'aide s'allume des centaines de fois par trajet : elle rend le plan plus prudent sans le rendre plus robuste. Écartée, sans mesure sur des routes neuves.</p>
    <p><strong>Ce qu'on en retient.</strong> Plus de la moitié des pertes viennent d'un usager qui fait ce qu'on attendait ou qui vient d'apparaître : rien chez lui ne les annonce. Pour prévenir plus tôt, il faudrait mieux prédire l'usager de devant lui-même (ce qu'il a devant lui, son propre freinage à venir), pas mieux réagir à ses écarts.</p>
  </section>

  <section aria-labelledby="s-bilan">
    <h2 id="s-bilan">Bilan du cycle</h2>
    <p>La recommandation de vitesse était l'idée d'origine de la thèse de Clément Blanco-Volles. Elle est devenue une conduite partagée complète : vitesse, voie et volant, dans tout le trafic, avec le conducteur.</p>
    <div class="table-wrap"><table>
      <thead><tr><th></th><th>Ce qu'on a établi</th></tr></thead>
      <tbody>
        <tr><td>Prouvé</td><td>Le bouclier et le tube (le plan garanti tient la règle tant que l'erreur annoncée couvre l'erreur réelle) ; la borne conforme (les ratés restent à une constante près du taux visé, sur toute suite d'erreurs). En Lean, sans <code>sorry</code>.</td></tr>
        <tr><td>Mesuré (ancien compteur, à recompter)</td><td>Sur 15 routes neuves (51 à 65), le partage fait 263 pas hors sûreté contre 1 223 pour le conducteur seul ; le système en fait 21, en conduisant la grande majorité du temps. Chaque règle de sûreté est un agent qui dit son jeu et sa criticité : on peut lire ce qui a compté dans chaque décision.</td></tr>
        <tr><td>Mesuré, et tenu</td><td>Avec la borne conforme, chaque groupe d'agents rate sa borne 4,8 à 5,8 % du temps pour 5 % visés : le mot « garanti » a un taux d'erreur connu. La borne reste une option, absente de la dernière comparaison. Presque tous les pas hors sûreté du système tombent sur un plan non garanti.</td></tr>
        <tr><td>Réfuté</td><td>La borne conforme ne réduit pas les écarts. Suivre le dernier plan garanti pour prévenir plus tôt fait pire. Aider l'usager qui vient de surprendre fait pire. Aucun signal trouvé n'annonce la chute de la garantie plusieurs secondes avant. Rendre la main 2 s après la chute réduit les écarts du système (59 → 23 sur 10 routes neuves), pas ceux du trajet.</td></tr>
        <tr><td>Corrigé ensuite</td><td>Le système oubliait la voiture de derrière en changeant de voie, et le compteur ne le voyait pas (<a href="#s-corrections">les corrections</a>). Les aides entre agents ne respectaient la règle de criticité qu'en partie ; elles la respectent maintenant, vérifiée avant d'agir (<a href="#s-theorie">les aides</a>).</td></tr>
        <tr><td>Ouvert</td><td>Le préavis réel est court (1 s en médiane sur routes neuves) et ne rend pas la conduite plus sûre au total ; un vrai conducteur a besoin de plus. Le simulateur est le nôtre. L'adhérence n'est pas estimée. L'aide du volant à la vitesse n'agit presque jamais, et la plupart des choix du système ne passent pas par la règle de criticité (<a href="#criticite">où elle s'applique</a>).</td></tr>
      </tbody>
    </table></div>
    <p><strong>Ce qu'on retient des trois applications.</strong> Le chariot, le drone et la voiture disent la même chose. Des agents qui apprennent la dynamique peuvent garantir une contrainte, et dire honnêtement quand ils ne le peuvent pas : c'est leur apport, plus que la performance seule. Les sorties qui restent tombent presque toutes sur les pas qu'ils ne garantissaient pas, mais on ne les voit pas venir de loin. Ce qui a marché, c'est de faire coopérer : passer la main à un autre contrôleur au pas même (le chariot), ou au conducteur (la voiture). Ce qui n'a pas marché, c'est de rendre l'agent meilleur seul : explorer, voter plus, calibrer, élargir la marge. Le cycle s'arrête là ; le suivant porte les agents contexte sur la prédiction de séries temporelles, où l'erreur annoncée et sa calibration se mesurent directement.</p>
  </section>
'''


def bref():
    return ('    <p><b>Prévenir, et le bilan.</b> Le système sait où il est faible : presque tous ses écarts tombent sur un plan qu\'il ne garantissait plus. '
            'Il prévient maintenant le conducteur dès que la garantie tombe, mais ce préavis reste court : la chute de la garantie ne se voit pas venir, '
            'ni dans le plan, ni dans la surprise des autres usagers. <a href="#s-bilan">Bilan du cycle</a>.</p>\n')
