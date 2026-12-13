# Insère dans chaque page d'application la section « Où est la criticité ? »
# (agents, SNC, criticité prouvée, criticité simulée, rôle, apport, limites).
# Usage, depuis la racine du dépôt : python3 scripts/criticite.py
# Pour modifier un texte : le changer dans PAGES, puis relancer le script.
import re
LEAN = 'https://github.com/nverstaevel/AAMAS_LEAN/blob/main/AMAS/'
m = lambda t: '<span class="mono">%s</span>' % t
PAGES = {
 'simulation.html': dict(
  intro="Une case du terrain devient critique quand personne n'y passe. Les robots, eux, n'ont pas de criticité propre : ils aident les cases.",
  lignes=[("Case", "son oisiveté dépasse la tolérance (n + 1) × ρ, pour n cases et un rayon de perception ρ", "son <b>oisiveté</b> : les cycles écoulés depuis le dernier passage", "la même")],
  role="Chaque robot vise la case la plus critique parmi celles qu'il perçoit et dont il est responsable, c'est-à-dire pour lesquelles il est mieux placé que les robots qu'il perçoit. Les autres cases comptent pour 0 à ses yeux : la criticité est <strong>estimée localement</strong>. Les égalités sont départagées par une priorité fixe des cases.",
  apport="La patrouille ne s'arrête jamais, donc la criticité ne tombe pas à zéro partout : "+m('patrouille_jamais_stricte')+" démontre que c'est impossible dès qu'il y a plus de cases que de robots. La bonne garantie est une <strong>borne permanente</strong>. "+m('patrouille_permanente')+" l'obtient à partir du protocole local : le service de la case la plus critique n'est pas supposé, il est déduit.",
  limite="La borne explicite demande une perception qui couvre le terrain. Avec une perception partielle, on démontre qu'une borne existe, sans valeur utilisable.",
  lean=['Patrouille', 'Permanent', 'Instances']),
 'recharge.html': dict(
  intro="Un véhicule est critique quand il ne peut plus attendre : il lui reste juste assez de créneaux pour atteindre sa cible.",
  lignes=[("Véhicule", "il est critique et n'a pas de place dans ce créneau", "1 s'il est critique et sans place, 0 sinon", "sa <b>laxité</b>, créneaux restants moins créneaux de charge nécessaires : plus elle est faible, plus il est critique")],
  role="Quand la demande dépasse la capacité, on coupe d'abord les véhicules les moins critiques. Les véhicules qui ne peuvent plus atteindre leur cible cèdent leur place : c'est une correction venue de la simulation.",
  apport="Les places d'un créneau sont une <strong>ressource à partager</strong>. "+m('recharge_converge')+" démontre que des cessions de places mènent à une attribution où tous les véhicules critiques chargent, dès qu'ils ne sont pas plus nombreux que les places. "+m('coupure_critique_cooperative')+" montre que la règle simulée atteint cet état d'un seul coup. S'il y a trop de véhicules critiques, un échec est inévitable (R3).",
  limite="Le raisonnement porte sur <strong>un créneau</strong>. Rien n'est démontré sur la journée entière : servir les plus critiques maintenant peut créer une surcharge plus tard.",
  lean=['Recharge', 'Partage', 'Instances']),
 'emploi-du-temps.html': dict(
  intro="Un cours est critique tant qu'il n'est pas placé, et d'autant plus qu'il lui reste peu de possibilités.",
  lignes=[("Cours", "il n'est pas placé dans un emploi du temps cohérent", "0 s'il est placé, sinon 1 + une difficulté <b>quelconque</b>", "9 × nombre de cours non placés + une difficulté de 0 à 8, qui croît quand ses réservations possibles se raréfient")],
  role="Elle fixe l'ordre des cours à traiter, et départage les placements : on préfère celui qui complique le moins la vie des autres cours non placés. Un cours placé peut céder sa place à un cours critique s'il se reloge ailleurs.",
  apport="Deux leçons. D'abord, une criticité purement locale bloquait tout : chaque placement rendait un autre cours aussi critique. Ajouter la pression globale (le nombre de cours restants) a levé le blocage. Ensuite, "+m('protocole_cooperatif')+" démontre que la criticité la plus simple, <strong>1 si le cours n'est pas placé</strong>, suffit : tout placement et toute cession respectent la règle, donc le protocole termine. La difficulté sert à l'efficacité, pas à la garantie.",
  limite="Le protocole peut s'arrêter avec des cours non placés. S'il n'existe aucun emploi du temps complet, c'est inévitable (E4) ; s'il en existe un, rien ne garantit qu'il soit trouvé.",
  lean=['EmploiDuTemps', 'Instances']),
 'feux-toulouse.html': dict(
  intro="Une voie devient critique quand ses véhicules attendent. C'est elle, et non le carrefour, qui a besoin d'aide.",
  lignes=[("Voie d'approche", "elle attend depuis au moins n décisions, pour n voies au carrefour", "son <b>attente</b> : les décisions écoulées depuis son dernier vert, si des véhicules attendent", "1 + attente du premier véhicule + 2 × véhicules prêts + jusqu'à 10 si la voie est remplie à plus de 60 % ; 0 si sa sortie est bloquée"),
          ("Voie, dans le partage du cycle", "son temps de vert n'écoule pas sa demande", "le temps de vert qui lui manque", "non utilisée")],
  role="Le carrefour compare la voie la plus critique de chaque phase et donne le vert à la phase qui la contient, après un temps de vert minimal.",
  apport="C'est ici que le cadre a gagné sa notion de <strong>criticité bornée</strong>. Le trafic ne s'arrête jamais : aider le plus critique ne ramène pas les attentes à zéro, mais les empêche de croître sans fin ("+m('feux_permanents')+"). Le partage du temps de vert est, lui, une ressource à partager : toutes les demandes sont écoulées quand leurs besoins tiennent dans le cycle ("+m('temps_converge')+").",
  limite="La criticité simulée ajoute à l'attente la longueur de la file et le remplissage, et le changement de phase prend du temps. La borne démontrée <strong>ne s'applique donc pas telle quelle</strong> à la simulation, où l'attente est mesurée. Le partage par cessions n'est pas simulé.",
  lean=['Feux', 'Partage', 'Instances']),
 'symbiose.html': dict(
  intro="Deux sortes d'agents ont besoin d'aide : les matières qui cherchent un usage, et les entreprises qui cherchent de la matière.",
  lignes=[("Lot de matière", "il lui reste de la qualité à valoriser", "sa <b>qualité restante</b>", "10 × remplissage du stock de son site + âge / 4 + 2 s'il est de la plus basse qualité"),
          ("Entreprise preneuse", "son besoin n'est pas couvert par de la matière recyclée", "la quantité qui lui manque", "la part de son besoin encore non couverte")],
  role="Les lots les plus critiques choisissent d'abord. Chacun va au preneur le plus exigeant qu'il peut satisfaire, puis au plus en manque, puis au plus proche. Un lot de bonne qualité peut attendre un preneur exigeant, tant que son stock n'est pas critique.",
  apport="Prendre la qualité comme criticité fait de chaque usage une aide au sens du cadre, et la cascade termine pour cette raison ("+m('cascade_aide_critique')+"). Du côté des preneurs, "+m('circularite_ssi')+" démontre que la boucle se ferme <strong>exactement</strong> quand le gisement couvre les besoins : le certificat C4 n'est pas seulement un signal d'échec, c'est la frontière du possible.",
  limite="La criticité simulée d'un lot parle de place et d'âge, pas de qualité : elle évite l'enfouissement. La simulation attribue les lots un par un, sans les cessions entre preneurs du modèle démontré.",
  lean=['Symbiose', 'Partage', 'Instances']),
 'secours.html': dict(
  intro="La criticité d'une victime est son urgence. Elle augmente avec le temps, que l'on agisse ou non.",
  lignes=[("Victime au poste médical", "elle attend plus de départs que la tolérance", "son <b>attente</b>, en départs d'ambulance", "1000 / temps de survie estimé + 0,2 × attente"),
          ("Urgence absolue", "elle n'a pas de place d'évacuation avant son délai", "1 sans place, 0 sinon", "non utilisée"),
          ("Victime sur le site", "non modélisée en Lean", "aucune", "1000 / temps de survie estimé + 2 si elle est blessée + 30 / distance au feu")],
  role="Elle décide quelle victime extraire, puis laquelle embarquer. L'urgence domine ; le terme d'attente évite d'oublier durablement une victime moins grave.",
  apport="Cette application montre que les résultats se <strong>réutilisent</strong> : l'attente bornée vient des feux, les places d'évacuation du partage d'une ressource ("+m('secours_converge')+"), et le débordement du certificat d'impossibilité. La sécurité des secouristes (S1), elle, ne dépend pas de la criticité : aucune urgence ne peut la faire céder.",
  limite="La borne sur l'attente suppose que chaque départ emmène la victime qui attend <strong>depuis le plus longtemps</strong>. La simulation emmène la plus urgente : la borne n'y est pas garantie. Choisir entre urgence et ancienneté est un arbitrage que la théorie ne tranche pas.",
  lean=['Secours', 'Partage', 'Permanent', 'Instances']),
 'pricing.html': dict(
  intro="Un prix est critique quand il rend la grille incohérente, et la position du palier dans la grille compte autant que l'erreur.",
  lignes=[("Palier de prix", "son prix est sous son plancher, ou sous celui d'un plus gros volume", "0 sans défaut ; sinon 2k + 1 avec un défaut et <b>2k + 2</b> avec les deux, où k est le rang du palier (0 = plus petit volume)", "non calculée : tout palier en défaut se répare, dans l'ordre de parcours")],
  role="Elle n'existe que dans la preuve. Remonter un prix peut mettre en défaut le palier de volume juste inférieur. Les gros volumes sont donc jugés plus critiques : les réparer peut gêner un palier moins critique, jamais un palier plus critique.",
  apport="La criticité n'a pas à être une grandeur métier. Ici, elle encode le <strong>sens de propagation</strong> des réparations. C'est ce qui permet à "+m('remonte_aide_critique')+" d'établir la règle, et à "+m('tarification_adequate')+" d'en déduire que la réparation atteint une grille cohérente, s'il en existe une au-dessus de la grille de départ. Aucun agent n'a besoin de calculer cette criticité : n'importe quel ordre de réparation convient.",
  limite="Elle ne guide que la <strong>réparation</strong> de la grille après un choc. Le choix des prix rentables relève de l'apprentissage et du prix de la capacité, sans lien démontré avec la criticité.",
  lean=['Tarification', 'Instances']),
 'processus-gaussiens.html': dict(
  intro="Une zone est critique quand elle porte trop de points, car le coût de son modèle explose. Elle l'est un peu aussi quand elle est trop petite pour se justifier.",
  lignes=[("Zone", "elle a plus de N points, ou assez peu pour pouvoir fusionner", "<b>points − N + 1</b> si elle est surchargée ; 1 si elle a au plus N / 2 points ; 0 sinon", "les mêmes seuils déclenchent coupes et fusions, sans calculer de valeur")],
  role="Dans la preuve, elle compare les zones avant et après une réorganisation. Dans la simulation, la surcharge déclenche une coupe, placée là où les deux modèles expliquent le mieux les données, et deux petites zones voisines fusionnent si leurs modèles se ressemblent.",
  apport="Le cadre supposait un ensemble fixe d'agents. Ici, des agents naissent et disparaissent : une zone est remplacée par deux zones <strong>moins critiques</strong>, ou deux zones par une seule, pas plus critique. La terminaison est démontrée pour tout système de ce type ("+m('evolution_termine')+"), et les GP locaux en sont une instance ("+m('gp_termine')+"), sans condition sur N.",
  limite="On démontre que la réorganisation s'arrête, pas que tous les agents deviennent coopératifs : une petite zone sans voisine assez petite garde une criticité de 1. La criticité ne dit rien de la qualité des prédictions.",
  lean=['ExpertsLocaux', 'Evolution', 'Instances']),
 'classifieur.html': dict(
  intro="C'est l'application où la criticité est la plus pauvre : un agent contexte est en défaut sur l'exemple présenté, ou il ne l'est pas.",
  lignes=[("Agent contexte", "<b>conflit</b> : il est valide sur l'exemple, avec une autre classe", "pas de valeur graduée : en défaut ou non", "la même"),
          ("Exemple présenté", "<b>incompétence</b> : aucun agent n'est valide sur lui", "pas de valeur graduée : en défaut ou non", "aucun agent <em>de la bonne classe</em> n'est valide")],
  role="Il n'y a pas d'ordre de priorité. Tous les agents en conflit se rétractent, puis un agent de la bonne classe s'étend ou un nouvel agent est créé. La SNC suffit à dire qui doit agir.",
  apport="Cette application montre ce que le cadre permet de dire <strong>sans criticité graduée</strong>. "+m('classifieur_ssi')+" établit que « aucune SNC pour cet exemple » équivaut à « l'exemple est bien classé », et "+m('classifieur_episode')+" qu'un seul pas d'apprentissage y mène.",
  limite="Rien n'est démontré sur l'ensemble des exemples : se rétracter peut abandonner un exemple déjà appris. Il faudrait une mesure de progrès sur tout le jeu de données, sans doute une ignorance comme pour les fourmis. C'est une question ouverte.",
  lean=['Classifieur', 'Permanent', 'Instances']),
 'contextes-gp.html': dict(
  intro="Comme pour le classifieur, un agent est en défaut ou non sur l'observation présentée. La différence est que chaque agent juge son erreur à l'aune de sa propre incertitude.",
  lignes=[("Agent contexte", "<b>inexactitude</b> : il est valide sur l'observation et sa prédiction n'est pas acceptable", "pas de valeur graduée ; « acceptable » est un critère quelconque", "acceptable si l'erreur est d'au plus 3 écarts-types prédits, ou si l'agent a moins de 8 points"),
          ("Observation présentée", "<b>incompétence</b> : aucun agent n'est valide sur elle", "pas de valeur graduée", "la même")],
  role="La SNC déclenche la rétractation, l'extension ou la création. La <strong>concurrence</strong> entre agents valides n'est pas traitée comme une SNC : leurs prédictions sont combinées en les pondérant par leur précision.",
  apport="L'incertitude du processus gaussien sert de <strong>critère de coopération</strong> : un agent incertain a le droit de se tromper davantage. "+m('contextes_episode')+" démontre qu'un pas d'apprentissage supprime toutes les SNC pour l'observation présentée, quel que soit le modèle local.",
  limite="Rien n'est démontré sur l'ensemble des observations, d'autant que les modèles sont réajustés en cours de route. Une criticité graduée, par exemple l'erreur en nombre d'écarts-types, serait naturelle ; elle n'est ni utilisée ni étudiée ici.",
  lean=['ContextesGP', 'Permanent', 'Instances']),
 'entrepot.html': dict(
  intro="La criticité naît dans les commandes, puis passe aux robots qui les portent, et de robot en robot quand ils se gênent.",
  lignes=[("Commande", "elle attend plus longtemps que la tolérance n × D", "son <b>attente</b>", "son attente"),
          ("Robot", "non modélisée : W5 et W6 sont des preuves propres à l'entrepôt", "aucune valeur ; W6 porte sur un robot désigné, prioritaire", "1000 + attente de sa commande + 500 s'il est chargé ; 0 sans commande"),
          ("Zone de prélèvement (W4)", "le temps des robots ne couvre pas son travail", "le temps de robot qui lui manque", "non utilisée : le certificat compare le travail total à la flotte")],
  role="La commande la plus ancienne prend le robot libre le plus proche. Ensuite, un robot qui en gêne un plus critique <strong>hérite de sa criticité</strong> et s'écarte, de proche en proche. Le plus critique pousse une file jusqu'à une case libre.",
  apport="Aider le plus critique devient une <strong>garantie de vivacité</strong> : "+m('vivacite_plus_critique')+" (W6) démontre qu'il atteint son but, tant qu'une file mène à une case libre. L'héritage fait circuler la criticité entre agents, alors que le cadre la suppose propre à chacun. Pour l'attente des commandes, "+m('service_permanent')+" donne une borne permanente.",
  limite="Cette borne suppose que la commande la plus ancienne est servie en au plus D cycles, ce que la simulation ne garantit pas. Le bonus de 500 d'un robot chargé peut aussi faire passer une commande devant une plus ancienne. L'héritage de criticité n'est pas formalisé comme une règle du cadre.",
  lean=['Entrepot', 'Partage', 'Permanent', 'Instances']),
 'essaim.html': dict(
  intro="Deux sortes d'agents sont critiques : les places vides de la forme, et les robots qui n'y ont pas leur place.",
  lignes=[("Place de la forme", "elle est vide : c'est un trou", "1 + sa <b>distance à la réserve</b> ; 0 si elle est occupée", "la même distance, recalculée à chaque tour ou transmise de voisin en voisin"),
          ("Robot en trop", "il est inutile alors qu'un trou appelle", "M + 1 + son éloignement de la forme, où M majore les distances dans la forme", "non calculée : tous les robots en trop qui peuvent avancer le font")],
  role="Un trou éloigné est aidé aux dépens d'un trou plus proche de la réserve. La criticité <strong>descend en se déplaçant</strong> : le robot qui se décale libère une place un peu moins critique, et ainsi de suite jusqu'au bord. Le robot inutile est au-dessus de tous les trous : quand il entre, les distances des autres trous peuvent augmenter, mais aucun ne devient aussi critique que lui.",
  apport="La règle est démontrée à partir du protocole ("+m('essaim_aide_critique')+") et donne d'un coup la terminaison, l'arrivée et la résistance aux blessures. La hiérarchie entre deux sortes d'agents y sert vraiment : sans le rang donné au robot inutile, l'entrée d'un robot violerait la règle. "+m('blocage_certifie')+" donne un <strong>certificat local dans l'état</strong> : un essaim bloqué devant un trou manque de robots.",
  limite="La preuve suppose les distances à jour. Avec une information en retard, "+m('champ_faux_sans_perte')+" garantit seulement que rien n'est perdu. La criticité d'un robot en trop dépend de l'existence d'un trou, une information globale.",
  lean=['Essaim', 'Criticite']),
 'cache-cache.html': dict(
  intro="Pendant la préparation, ce sont les <b>tâches</b> qui sont critiques : ouvertures à boucher, rampe et caisses à neutraliser.",
  lignes=[("Tâche", "il reste du travail pour la finir", "le nombre de tours de travail qui lui restent", "le tour auquel elle finirait au plus tôt, avec le cacheur et la caisse les mieux placés")],
  role="La tâche la plus critique est celle qui finirait le plus tard. Elle choisit la première son cacheur et sa caisse. Quatre plans sont comparés (rampe rentrée ou verrouillée, ordre des tâches dans un sens ou dans l'autre), et le plus court est gardé. Une règle s'ajoute : personne ne ferme la dernière ouverture tant qu'un coéquipier est dehors.",
  apport="La préparation est une instance de la théorie : "+m('chantier_aide')+" donne la règle, et "+m('chantier_progres')+" démontre que les attentes entre cacheurs ne créent jamais de blocage. L'apport est ailleurs : "+m('filet')+" permet à une politique <strong>apprise ou hostile</strong> de jouer librement tant qu'un plan de secours peut encore finir à temps. Après le lâcher, la garantie ne dépend plus de la criticité : "+m('fort_tient')+" vaut contre tout adversaire.",
  limite="L'instance prend les durées des tâches comme données : les trajets sur la grille n'y figurent pas. La garantie d'une carte vient du plan simulé d'avance par le programme, qui est vérifié à chaque partie et non démontré une fois pour toutes.",
  lean=['CacheCache', 'Criticite']),
 'cuisine.html': dict(
  intro="Les cuisiniers n'ont pas de criticité propre. Ce sont les <b>commandes</b> qui en ont une : chaque marmite qui se vide ouvre une nouvelle commande, qui attend jusqu'à ce que sa soupe soit servie.",
  lignes=[("Commande", "elle attend plus longtemps que la tolérance n × D", "son <b>attente</b>, en tours", "la même, tant que quelqu'un peut agir utilement pour elle ; 0 s'il est trop tôt ; 1 pour la commande suivante"),
          ("Cuisinier", "l'autre occupe la case dont il a besoin", "aucune : il hérite du rang de la commande qu'il sert", "la même chose ; à égalité, le premier cuisinier passe")],
  role="Trois décisions en découlent. <strong>Quoi faire</strong> : la commande qui attend le plus est servie d'abord, par le cuisinier le mieux placé ; l'autre prend la suivante. <strong>Qui passe</strong> : celui qui sert la commande la plus critique garde sa route, l'autre s'écarte de tout son trajet. <strong>Quand ne rien faire</strong> : une criticité nulle veut dire que personne n'a besoin de partir.",
  apport="C'est la même criticité que l'oisiveté de la patrouille, et la même garantie : "+m('cuisine_permanente')+" borne l'attente de toutes les commandes. Pour l'entrepôt et les secours, la durée d'un service restait supposée. Ici elle est <strong>déduite</strong> : "+m('service_borne')+" montre qu'un service dure au plus son trajet, sa cuisson et ses gestes, parce que l'autre cède le passage. Une première version utilisait des niveaux réglés à la main (soupe, service, marmite froide). L'attente seule donne des scores équivalents.",
  limite="La preuve suit un service à la fois, alors que les deux cuisiniers en avancent deux en parallèle. Elle suppose que l'autre cède ; un partenaire inconnu peut refuser. La borne n × D est très large par rapport aux attentes observées.",
  lean=['Cuisine', 'Permanent', 'Bornitude']),
 'colonie.html': dict(
  intro="Les besoins sont critiques, mais leur criticité est cachée. Chaque agent en tient une <b>estimation</b>, différente de celle des autres, faite de ce qu'il a vu et de ce qu'on lui a dit.",
  lignes=[("Besoin", "personne ne l'a visité depuis trop longtemps", "l'<b>attente</b> depuis la dernière visite connue, plus une criticité apprise quelconque, plafonnée", "la même somme. La part apprise combine le temps avant rupture, l'importance déjà constatée, le nombre d'agents en route et l'habileté de l'agent"),
          ("Besoin jamais vu", "rien n'est connu de lui", "au maximum : l'inconnu est critique", "au plafond")],
  role="Elle fait tout : chaque agent va vers le besoin dont la priorité est la plus haute à ses yeux. Le rythme d'épuisement est une moyenne de ses observations récentes. L'importance ne s'apprend qu'en assistant à une rupture. Les voisins s'échangent leurs souvenirs les plus récents.",
  apport="C'est la première application où la criticité peut être <strong>fausse</strong>. Le cadre gagne un module : "+m('apprentissage_libre')+" et "+m('oubli_borne')+" donnent une garantie qui ne dépend pas de la qualité de l'apprentissage, et "+m('sans_exploration')+" montre qu'elle disparaît si l'on suit seulement ce que l'on a appris. L'ignorance devient une situation non coopérative à part entière.",
  limite="Cette criticité garantit les visites, pas l'absence de dégâts. Pour celle-ci, il faut en changer : avec le <b>manque</b> comme criticité et des réserves assez grandes, "+m('sans_degats')+" montre que rien ne se vide, si l'erreur d'estimation est bornée. La fonction qui combine rythme, importance et habileté est écrite à la main ; seule la version PPO apprend aussi cette fonction.",
  lean=['Apprentissage', 'Degats', 'Permanent']),
 'apprenti.html': dict(
  intro="Il y a deux niveaux de criticité. Pendant une partie, celle des <b>commandes</b>, comme dans la cuisine coopérative. Entre les essais, celle de ce que l'équipe a <b>appris</b>.",
  lignes=[("Commande", "elle attend trop longtemps", "son <b>attente</b>, plus une part apprise plafonnée", "la même. La part apprise est une des habitudes que l'équipe ajuste"),
          ("Règle du jeu", "elle est inconnue, ou la partie l'a prise en défaut", "1 tant qu'elle n'a pas été vue, ou qu'elle est fausse ; 0 ensuite", "inconnue : critique, d'autant plus qu'elle est proche et que ses voisines n'ont pas déçu"),
          ("Habitude", "du temps est perdu là où elle décide", "le temps perdu, plafonné, plus l'<b>attente</b> depuis son dernier essai", "la même somme. Le changement précis est tiré au hasard")],
  role="Une règle critique fait faire un essai : les cuisiniers vont voir. Une habitude critique est modifiée à la partie suivante, et le changement reste si le score ne baisse pas. Sans la part d'attente, la même habitude serait essayée sans fin.",
  apport="La théorie s'applique à un second niveau : les agents sont les règles, et "+m('cooperatif_adequat')+" montre qu'un milieu coopératif de règles rend la partie réussie. "+m('parties_ratees')+" borne le nombre d'échecs. "+m('croyance_fausse')+" donne une situation non coopérative nouvelle : ne plus trouver de plan. "+m('essaye_bientot')+" réutilise la garantie de la colonie.",
  limite="Pour les habitudes, viser la plus critique ne fait pas mieux que choisir au hasard : le temps perdu montre le symptôme, pas la cause. Seule la part d'attente est vraiment utile.",
  lean=['Regles', 'Habitudes', 'Apprentissage']),
 'brigade.html': dict(
  intro="Ce sont toujours les <b>besoins</b> des marmites qui sont critiques : un oignon qui manque, une soupe à sortir, une soupe à servir.",
  lignes=[("Besoin", "il attend plus longtemps que la tolérance", "son <b>attente</b>, plus une part de proximité plafonnée, propre à chaque cuisinier", "la même, avec un poids de 0,2 pour l'attente ; 0 s'il est trop tôt pour y aller"),
          ("Cuisinier", "un autre veut le même besoin, ou occupe la case où il va", "aucune : il hérite du rang du besoin qu'il sert", "la même chose ; celui qui s'est engagé passe devant tous")],
  role="Elle sert trois fois. Dans l'<strong>enchère</strong>, elle donne la valeur d'un besoin, et le prix monte quand deux cuisiniers se le disputent. Dans les <strong>couloirs</strong>, le plus critique pousse les autres. Et seul le plus critique <strong>s'engage</strong> à finir avant de changer.",
  apport="La criticité ne dit plus seulement qui aider d'abord, elle répartit tout le monde. "+m('enchere_presque_optimale')+" montre que l'affectation vaut celle d'un chef, à ε près. "+m('laisse_de_cote')+" montre que cette efficacité ne fait oublier personne, parce que la proximité est plafonnée. "+m('peut_pousser')+" démontre, pour un nombre quelconque de cuisiniers, le passage que la page de l'entrepôt supposait.",
  limite="Avec une vue locale, chacun calcule avec ses propres souvenirs : deux cuisiniers peuvent se croire le plus critique. La preuve suppose une information commune.",
  lean=['Brigade', 'Cuisine', 'Apprentissage']),
 'atelier.html': dict(
  intro="Trois sortes d'agents ont une criticité : les <b>opérations</b>, les <b>pièces</b> et les <b>machines</b>.",
  lignes=[("Opération", "elle est sur la plus longue suite de travaux, celle qui fixe le pire retard", "la <b>durée du plus long chemin</b> qui passe par elle : avant elle, elle-même, après elle", "la même ; avec des échéances, elle compte le retard au bout du chemin"),
          ("Pièce", "elle finira après son échéance", "un entier quelconque, comparé en commençant par le plus haut", "son <b>retard prévu</b>, fin moins échéance"),
          ("Machine", "son temps est presque entièrement pris", "aucune : elle n'entre pas dans la garantie", "la <b>part de son temps</b> déjà prise par du travail, élevée à une puissance")],
  role="Elle sert deux fois. Les plus critiques <strong>lancent</strong> les négociations, et évitent les machines chargées. Surtout, la criticité globale <strong>décide</strong> : une entente n'est appliquée que si la liste des criticités, comparée en commençant par la plus haute, baisse.",
  apport="Ici la criticité ne peut pas toujours tomber à zéro, car un retard peut être inévitable. La question devient : où s'arrête-t-on ? "+m('choix_libre')+" montre que l'arrêt ne dépend pas de la façon de choisir. "+m('bloque_mono')+" montre que s'entendre à plus ne peut que débloquer. "+m('bloque_ssi_optimal')+" donne la limite : si tous peuvent s'entendre, bloqué veut dire optimal.",
  limite="Comparer la criticité globale demande de connaître celle de tous. Et avec des ententes limitées, rien ne borne l'écart au meilleur plan : il est seulement mesuré.",
  lean=['Atelier']),
 'survie.html': dict(
  intro="Deux sortes d'agents ont une criticité : les <b>survivants</b> et, tant qu'aucun monstre n'est tué, <b>l'équipe</b>.",
  lignes=[("Survivant", "il ne sortirait pas vivant du prochain assaut", "<b>1 + coût de l'assaut s'il garde une porte, moins sa vie</b>, jamais sous zéro", "la même, avec un assaut à 6 points ; à égalité, le plus solide d'abord"),
          ("Équipe", "attendre un monstre prendrait plus que le temps qui reste", "aucune : la chasse n'est pas dans la preuve", "le <b>retard prévu</b>, d'après les arrivées que le groupe a observées")],
  role="La même criticité décide de tout. On se replie si rester dehors coûte plus que tenir les portes ; avec une voix limitée, dès qu'un monstre est signalé. On cède la porte si l'échange fait baisser la liste des criticités prévues. On part chasser si le besoin de l'équipe dépasse ce que le chasseur risque.",
  apport="Un groupe ne voit pas les autres. "+m('Abri.locale_globale')+" montre qu'il n'en a pas besoin : s'il fait baisser ses propres criticités sans changer celles des absents, la criticité globale baisse. "+m('tient_ensemble')+" dit ce que le relais rapporte : les vies de tous s'ajoutent.",
  limite="Le coût d'un assaut est une moyenne dans le jeu, un maximum dans la preuve. Et la faim, qui empêche de guérir, n'entre dans la criticité ni de l'une ni de l'autre.",
  lean=['Abri']),
 'brasier.html': dict(
  intro="Deux <b>rôles</b>, deux criticités, une seule unité : la perte attendue, celle que compte le jeu.",
  lignes=[("Drone", "il ignore une chose qui pourrait coûter cher", "dans le petit modèle, <b>1 tant que le feu n'est pas repéré</b>", "de combien la perte prévue <b>dépend d'une case qu'il ne voit pas</b> ; en dessous d'un seuil de batterie, il rentre"),
          ("Camion", "le feu va coûter", "dans le petit modèle, <b>le nombre de cases en feu</b>", "la <b>perte prévue</b> avec son plan, moyenne sur 48 futurs simulés")],
  role="Le drone va où son regard lève le plus de doute, trajet compris. Le camion garde son plan, sauf si un autre baisse la perte prévue. Chacun tient compte des effets annoncés par les autres, sans savoir de qui ils viennent.",
  apport="C'est la première application où les agents n'ont pas les mêmes capacités. "+m('decision_baisse')+" montre que chaque décision baisse la criticité globale prévue sans connaître aucun autre rôle. "+m('competence_mixte_ssi')+" dit quand l'équipe suffit : toute difficulté peut être baissée par au moins un agent. "+m('effet_vaut_role')+" explique pourquoi annoncer un effet vaut dire qui l'on est.",
  limite="La preuve suppose une prévision commune. Dans le jeu, chacun prévoit avec sa propre idée du feu. La batterie suit une règle simple, hors de la criticité.",
  lean=['Roles']),
 'commande.html': dict(
  intro="Trois criticités. Celle des <b>agents contexte</b>, la couverture qui manque (1 − γ), est <b>locale</b>. Celle des <b>agents contraintes</b>, le jeu qui reste à une limite une fois la marge prise, est <b>globale</b> : la marge compose les erreurs de tous les agents traversés par le plan. Le <b>statut</b> de l'agent de commande (garanti, repli, intenable) décide s'il garde la main.",
  lignes=[("Agent contexte", "il se trompe sur les points qu'il couvre, ou personne ne couvre le point", "une erreur d'un pas <b>bornée</b>, ε, là où le modèle est couvert", "son <b>erreur propre</b> (2σ glissant, ou borne conforme) ; la couverture 1 − γ"),
          ("Agent contrainte (une limite, un pas de l'horizon)", "la marge composée prend toute la place qui reste avant elle", "la <b>marge</b> ε (1 + k + … + kⁿ⁻¹), ou la marge fixe du tube", "1 − jeu ÷ échelle ; à 1, le pas n'est pas garanti"),
          ("Agent de commande", "aucun plan ne tient toutes les limites avec la marge", "non modélisée", "son statut : garanti, repli (½, ¼, rien), intenable ; sur les pas non garantis, il passe la main à GP-MPC (système hybride)")],
  role="Elle sert quatre fois. La marge <strong>resserre</strong> chaque limite. Si aucun plan ne tient, le contrôleur <strong>se replie</strong> sur une part de la marge et le dit. Le multiplicateur de la limite qui pèse le plus <strong>explique</strong> la décision. Et le statut décide de <strong>passer la main</strong> à un autre contrôleur au pas même.",
  apport="C'est la première application où l'environnement est une vraie physique, apprise en marchant. "+m('erreur_composee')+" et "+m('bouclier')+" font de l'erreur propre des agents une garantie sur la vraie trajectoire ; "+m('bouclier_tube')+" la garde fixe sur tout l'horizon sous un correcteur qui contracte ; "+m('rates_proches')+" donne à chaque agent un taux de ratés connu sur toute suite. "+m('prudence_suffit')+" montre pourquoi il faut être pessimiste hors couverture, "+m('apprendre_desserre')+" qu'apprendre ne fait jamais perdre une garantie.",
  limite="La preuve suppose l'erreur bornée ; les agents l'estiment. La criticité des contraintes est globale : elle demande le plan entier. Les théorèmes portent sur un plan fixé, le contrôleur replanifie à chaque pas. La sûreté du contrôleur de secours est mesurée, pas prouvée. Envoyer les agents apprendre là où la criticité est forte n'a pas payé (mesuré).",
  lean=['CommandeApprise', 'Tube', 'Conforme'], avant='l1'),
 'drone.html': dict(
  intro="Les mêmes criticités que pour le chariot, plus une : la <b>surprise</b> d'un agent contexte, qui lui dit que le monde a changé là où il vaut.",
  lignes=[("Agent contexte", "l'écart observé dépasse durablement l'erreur qu'il s'attribue", "une erreur d'un pas bornée, ε", "sa <b>surprise</b> : moyenne glissante des pas où l'écart dépasse 2 fois son erreur ; au-delà de ½, il oublie son modèle et réapprend"),
          ("Agent contrainte", "la marge composée prend toute la place avant une limite", "la marge composée, ou celle du tube", "1 − jeu ÷ échelle"),
          ("Agent de commande", "aucun plan ne tient toutes les limites avec la marge", "non modélisée", "son statut ; avec le relais, il rend la main au pilote quand il ne se sait pas couvert")],
  role="Comme sur le chariot, la marge resserre les limites et le statut dit ce qui est garanti. La surprise ajoute une décision <strong>locale</strong> : chaque agent détecte seul que le vent s'est levé dans sa région, et oublie.",
  apport="La criticité d'un agent sur sa propre erreur sert de détecteur de changement, sans que personne ne dise aux agents que le monde a changé. Mesuré sur dix graines neuves (2D, sans vent) : 94 à 96 % des sorties de limite tombent sur un pas que le bouclier ne garantissait pas.",
  limite="L'oubli par surprise n'est pas prouvé (seulement la récupération d'une mémoire glissante, "+m('recuperation')+"). Le vent et la 3D ne sont pas mesurés. Passer la main au MPC du banc sur les pas non garantis n'aide que si ce MPC connaît la vraie physique (borne haute : 7 pas au-delà de 1 % des limites au lieu de 69) ; avec le modèle faux, 166.",
  lean=['CommandeApprise', 'Tube', 'Conforme'], avant='l1'),
}
def section(p):
    d = PAGES[p]
    rows = '\n'.join('          <tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % l for l in d['lignes'])
    liens = ' · '.join('<a href="%s%s.lean" target="_blank" rel="noopener">%s.lean</a>' % (LEAN, f, f) for f in d['lean'])
    return '''  <!-- criticite:debut -->
  <section class="props" aria-labelledby="criticite">
    <h2 id="criticite" style="scroll-margin-top: 64px">Où est la criticité ?</h2>
    <p>%s</p>
    <div class="table-wrap">
      <table>
        <thead><tr><th scope="col">Agent</th><th scope="col">En situation non coopérative quand…</th><th scope="col">Criticité dans la preuve</th><th scope="col">Criticité dans la simulation</th></tr></thead>
        <tbody>
%s
        </tbody>
      </table>
    </div>
    <div class="notes">
      <ul>
        <li><strong>Son rôle.</strong> %s</li>
        <li><strong>Son apport à la théorie.</strong> %s</li>
        <li><strong>Ce qu'elle ne dit pas.</strong> %s</li>
      </ul>
      <p class="note">Preuves : %s</p>
    </div>
  </section>
  <!-- criticite:fin -->

''' % (d['intro'], rows, d['role'], d['apport'], d['limite'], liens)
if __name__ == '__main__':
    for p in PAGES:
        f = 'docs/' + p
        s = open(f).read()
        s = re.sub(r'  <!-- criticite:debut -->.*?<!-- criticite:fin -->\n\n', '', s, flags=re.S)
        if 'avant' in PAGES[p]: i = s.index('id="%s"' % PAGES[p]['avant'])
        else: i = s.index('Ce qui est prouvé, ce qui est mesuré</h2>') if 'Ce qui est prouvé, ce qui est mesuré</h2>' in s else s.index('Ce qui est prouvé</h2>')
        i = s.rindex('<section', 0, i)
        i = s.rindex('\n', 0, i) + 1
        s = s[:i] + section(p) + s[i:]
        # lien dans l'en-tête
        if 'href="#criticite"' not in s:
            j = s.index('</header>')
            k = s.rfind('</div>', 0, j)
            a = '<a href="#criticite">Où est la criticité ?</a>'
            h = re.search(r'<header[ >]', s).start()   # <header> ou <header id="…">
            if k > h and 'class="links"' in s[h:j]:
                s = s[:k].rstrip() + '\n      ' + a + '\n    ' + s[k:]
            else:
                s = s[:j].rstrip() + '\n    <p>' + a + '</p>\n  ' + s[j:]
        open(f, 'w').write(s)
    print('ok', len(PAGES))
