"""Le tableau de la mesure de la version 4, lu dans donnees/vitesse4-mesure-0*.json (pour assemble.py)."""
import os, json
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../donnees/')
f1 = lambda x, n=1: f'{x:.{n}f}'.replace('.', ',')
pc = lambda k: (lambda x: f'{round(100 * x[k])} %')

def html():
    return tableau('vitesse4-mesure-0.json', 'vitesse4-mesure-0-apriori.json', premiere=True) + tableau('vitesse4-mesure-0-r157.json', 'vitesse4-mesure-0-r157-apriori.json', premiere=False)


def tableau(fa, fp, premiere):
    A = json.load(open(D + fa)) if os.path.exists(D + fa) else []
    P = json.load(open(D + fp)) if os.path.exists(D + fp) else []
    par = {}
    for x in A: par.setdefault(x['route'], {})['conducteur' if x['variante'] == 'conducteur' else 'v4'] = x
    for x in P: par.setdefault(x['route'], {})['apriori'] = x
    lignes = []
    for r in sorted(par):
        q = par[r]; c, a, v = q.get('conducteur'), q.get('apriori'), q.get('v4')
        bloque = any(x and x['distance'] < 3800 for x in (c, a, v))
        cell = lambda x, f: f(x) if x else 'en cours'
        hs = lambda x: f"{x['hors_surete']} ({x['hors_surete_systeme']})"
        dem = lambda x: f"{x['demandes']} ({x['utiles']} / {x['fausses']} / {x['blocages']})"
        lignes.append(f"<tr><td>{r}{' *' if bloque else ''}</td><td>{cell(c, lambda x: str(x['hors_surete']))} → {cell(a, hs)} → {cell(v, hs)}</td>"
                      f"<td>{cell(c, lambda x: f1(x['kwh100']))} → {cell(a, lambda x: f1(x['kwh100']))} → {cell(v, lambda x: f1(x['kwh100']))}</td>"
                      f"<td>{cell(a, dem)} → {cell(v, dem)}</td>"
                      f"<td>{cell(a, pc('systeme'))} → {cell(v, pc('systeme'))}</td>"
                      f"<td>{cell(a, pc('garantis'))} → {cell(v, pc('garantis'))}</td>"
                      f"<td>{cell(c, lambda x: str(round(x['duree'])))} → {cell(a, lambda x: str(round(x['duree'])))} → {cell(v, lambda x: str(round(x['duree'])))}</td></tr>")
    tete = ('    <h3>Version 4 : plusieurs voies, les contraintes comme agents</h3>\n' if premiere else
            '    <h3>Version 4, réaction apprise bornée : routes 31 à 35</h3>\n'
            '    <p>Après la première mesure, une seule correction, réglée sur la route 4 : ce qu\'on apprend des autres peut resserrer une contrainte, jamais la relâcher au-delà de l\'a priori. Celui de devant n\'est jamais crédité d\'aller plus vite qu\'à vitesse constante ; celui qu\'on coupe n\'est jamais crédité de freiner pour nous laisser entrer, et il doit pouvoir se caler derrière nous en freinant à 3 m/s² au plus (R157). Les deux variantes de partage ont cette règle d\'insertion ; seule la réaction apprise les distingue. Mesuré une fois, sur cinq routes neuves, comme la première fois.</p>\n')
    if not premiere:
        return (tete + '    <div class="table-wrap"><table>\n'
            '      <thead><tr><th>Route</th><th>Pas hors sûreté (dont système)</th><th>kWh/100 km</th><th>Demandes (utiles / fausses / blocages)</th><th>Système conduit</th><th>Plans garantis</th><th>Durée (s)</th></tr></thead>\n'
            '      <tbody>' + ''.join(lignes) + '</tbody>\n    </table></div>\n'
            '    <p><b>Ce que dit la mesure.</b> Sur les cinq routes : 141 pas hors sûreté pour le conducteur seul, 33 avec l\'a priori seul, 34 avec la réaction apprise bornée. Quand le système conduisait : 3 contre 5 (des insertions, et un pas de vitesse). <b>La borne a supprimé l\'écart</b> de la première mesure (6 contre 18), <b>mais apprendre la réaction des autres n\'apporte toujours rien à la sûreté.</b> Il garantit un peu plus souvent ses plans (87 % des pas en moyenne contre 83 %), sans moins rendre la main (54 demandes contre 52 ; dans les deux cas, presque toutes fausses ou des blocages). Le reste des pas hors sûreté est surtout de la vitesse, après que le système a rendu la main au conducteur (route 34, la plus chargée). L\'énergie est la même à 0,3 kWh/100 km près. Ce qui reste ouvert : les insertions manquées quand le système conduit (4 sur la route 32), et des demandes de main trop souvent inutiles.</p>\n')
    return (tete +
            '    <p>Une seule fois, après l\'apprentissage (30 trajets), sur cinq routes réservées neuves, 26 à 30 : chaque route conduite par le conducteur seul, puis en partage de deux façons. <b>A priori seul</b> : les agents des autres usagers supposent qu\'ils gardent leur vitesse (la logique de la version 3, avec les voies et les règles du R157). <b>Version 4</b> : leur réaction est apprise. Chaque case lit « conducteur seul → a priori seul → version 4 ». Voiture électrique.</p>\n'
            '    <div class="table-wrap"><table>\n'
            '      <thead><tr><th>Route</th><th>Pas hors sûreté (dont système)</th><th>kWh/100 km</th><th>Demandes (utiles / fausses / blocages)</th><th>Système conduit</th><th>Plans garantis</th><th>Durée (s)</th></tr></thead>\n'
            '      <tbody>' + ''.join(lignes) + '</tbody>\n    </table></div>\n'
            '    <p class="etat">* Route où le trafic se bloque, pour toutes les conduites (voir plus bas) : elle ne compte pas dans la comparaison.</p>\n'
            '    <p><b>Ce que dit la mesure</b> (routes 26, 27, 29 et 30 ; la 28 est écartée). Le partage, sous ses deux formes, retire presque tous les pas hors sûreté du conducteur seul : 157 → 6 (a priori seul) et 18 (version 4). Mais <b>apprendre la réaction des autres n\'a pas aidé : l\'a priori seul fait mieux</b>, 6 pas hors sûreté contre 18. Quand le système conduisait : 3 contre 5, tous des insertions (celui qu\'on coupe a freiné plus fort que 3 m/s², ou l\'écart est passé sous une seconde). Les 13 autres pas de la version 4 (devant, distance, vitesse, un piéton) sont venus après qu\'elle a rendu la main, surtout sur la route 29 ; l\'a priori n\'en a aucun. L\'énergie : 15,5 kWh/100 km seul, 14,3 avec l\'a priori, 14,9 avec la version 4. Le système conduit autant (de 77 à 97 % du temps selon la route) et garantit autant ses plans (53 à 89 %) dans les deux cas. Les demandes de main restent surtout fausses (31 sur 45 et 31 sur 43).</p>\n'
            '    <p>Une raison probable, pas démontrée : l\'agent des autres prévoit que celui qu\'on coupe freinera pour nous laisser entrer (c\'est ce qu\'il a vu pendant l\'apprentissage) ; il rend donc l\'insertion plus facile qu\'elle ne l\'est. L\'a priori « il garde sa vitesse » est plus prudent. Quatre routes, c\'est peu : l\'écart tient surtout à la route 29. Ce qui reste à faire : borner la réaction apprise par la règle du R157 (le suiveur ne doit jamais avoir à freiner à plus de 3 m/s², même s\'il le ferait), puis mesurer sur des routes neuves (31 et suivantes). La route 28 se bloque pour tout le monde, conducteur seul compris : un défaut du monde simulé (une file qui attend une place qui ne vient pas), à corriger sans toucher aux routes déjà mesurées.</p>\n')
