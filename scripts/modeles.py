# Modèles AMAS des vingt-quatre applications : schéma commun et fiches d'agents.
# Usage, depuis la racine du dépôt : python3 scripts/modeles.py
#  - insère la section « Le modèle AMAS » dans chaque page d'application ;
#  - écrit la page d'ensemble docs/modeles.html ;
#  - exporte chaque schéma en SVG autonome dans docs/modeles/.
# Pour modifier un modèle : changer M (textes) ou modeles_dessin.py (dessins), puis relancer.
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modeles_dessin import schema, fige
from modeles_reseau import N
B = 'https://nverstaevel.github.io/AAMAS_LEAN/'
AG, AI, EP = 'Agent coopératif', 'Agent aidé', 'Entité passive'
def carte(typ, nom, **k): return (typ, nom, k)
PE, RE, CO, AP, IN, CP = 'Perceptions', 'Représentations', 'Compétences', 'Aptitude', 'Interactions', 'Coopération'
def c(typ, nom, pe=None, re=None, co=None, ap=None, inte=None, cp=None):
    return (typ, nom, [(a, b) for a, b in [(PE, pe), (RE, re), (CO, co), (AP, ap), (IN, inte), (CP, cp)] if b])
M = {}
M['patrouille'] = dict(page='simulation.html', titre='Patrouille multi-robot',
 env="Un terrain découpé en cases, avec des obstacles.", adequat="aucune case n'est délaissée au-delà d'un seuil.",
 acteur='Robot', a=[('Perçoit', "les cases et les robots jusqu'à une distance ρ"), ('Décide', 'la case à visiter, puis son prochain pas'), ('Agit', "avance d'une case si elle est libre")],
 aide='Case du terrain', b=[('En SNC', 'quand elle est délaissée trop longtemps'), ('Criticité', 'oisiveté : cycles depuis le dernier passage')],
 percoit='oisiveté des cases proches', aidepar='visite la case : son oisiveté revient à 0',
 regle="Viser la case la plus délaissée parmi celles dont on est responsable, c'est-à-dire pour lesquelles on est mieux placé que les robots perçus.",
 forme='Permanente : les attentes restent sous une borne.', loc='Locale : rayon de perception ρ.', ecart='Mêmes règles. La borne explicite demande que ρ couvre tout le terrain.',
 aria="Modèle AMAS de la patrouille : des robots perçoivent les cases proches et visitent la plus délaissée dont ils sont responsables.",
 cartes=[c(AG, 'Robot', "Cases et robots à une distance d'au plus ρ.", "Oisiveté des cases perçues ; cases dont il est responsable.", "Se déplacer d'une case ; calculer un plus court chemin.", "Choisir la case la plus oisive dont il est responsable.", "Indirectes : il tient compte de la position et du rang des robots perçus.", "<b>Concurrence</b> : deux robots pour une même case, évitée par la responsabilité. <b>Conflit</b> : deux robots pour un même pas, tranché par le rang."),
  c(AI, 'Case', cp="Elle n'agit pas. Son oisiveté monte d'un par cycle et retombe à 0 quand un robot l'occupe.")])
M['recharge'] = dict(page='recharge.html', titre='Recharge de véhicules électriques',
 env="Un transformateur de capacité limitée, une journée en créneaux, le soleil.", adequat="la capacité est tenue et chaque véhicule critique charge.",
 acteur='Agrégateur', a=[('Perçoit', 'les demandes du créneau et la marge de chaque véhicule'), ('Décide', 'quels véhicules couper'), ('Agit', 'attribue les places de charge')],
 aide='Véhicule', b=[('En SNC', "quand il ne peut plus attendre et n'a pas de place"), ('Criticité', '1 si critique et sans place, 0 sinon')],
 percoit='demande et marge restante', aidepar='donne une place de charge',
 regle="S'il n'y a pas assez de places, couper d'abord les véhicules qui ont le plus de marge. Ceux qui ne peuvent plus atteindre leur cible cèdent leur place.",
 forme="Réparation : elle s'arrête dans chaque créneau.", loc="Centralisée : l'agrégateur voit toutes les demandes du créneau.", ecart="La preuve fait aussi céder les places entre véhicules, sans agrégateur.",
 aria="Modèle AMAS de la recharge : l'agrégateur donne les places de charge aux véhicules qui ont le moins de marge.",
 cartes=[c(AG, 'Agrégateur', "Véhicules demandeurs, créneaux restants et besoin de chacun, capacité.", "Marge (laxité) de chaque demandeur.", "Attribuer ou couper une place.", "Classer les demandeurs par marge croissante.", "Reçoit les demandes, renvoie les coupures.", "<b>Conflit</b> : plus de demandes que de places, résolu par la coupure des moins critiques."),
  c(AG + ' et aidé', 'Véhicule', "Son état de charge, ses créneaux restants, les récompenses passées.", "Valeur estimée de chaque créneau, apprise jour après jour.", "Demander à charger.", "Choisir les meilleurs créneaux pour son besoin.", "Demande à l'agrégateur ; dans la preuve, cède sa place à un véhicule critique.", "Un véhicule qui ne peut plus réussir cède sa place (<b>inutilité</b>)."),
  c(EP, 'Transformateur', cp="Fixe le nombre de places par créneau.")])
M['edt'] = dict(page='emploi-du-temps.html', titre='Emploi du temps',
 env="Créneaux, salles, enseignants et groupes, avec leurs contraintes.", adequat="tous les cours sont placés (la preuve laisse ce jugement neutre).",
 acteur='Cours', a=[('Perçoit', 'les créneaux et salles occupés, et ses contraintes'), ('Décide', 'un placement, ou une place à obtenir'), ('Agit', 'se place, ou se déplace pour céder sa place')],
 aide='Cours non placé', b=[('En SNC', "tant qu'il n'a pas de place dans un emploi du temps cohérent"), ('Criticité', '1 + une difficulté quelconque ; 0 une fois placé')],
 percoit='cours non placé et ses options', aidepar='cède sa place en se relogeant',
 regle="Traiter d'abord le cours le plus critique. Il se place s'il le peut ; sinon, un seul cours gênant se reloge ailleurs et lui laisse sa place.",
 forme="Réparation : elle s'arrête, parfois avant que tout soit placé.", loc="Globale : les occupations de tous les créneaux et salles.", ecart="Mêmes actions. La simulation utilise une criticité plus riche que la preuve.",
 t1='QUI AGIT', t2='QUI EST AIDÉ (même type)',
 aria="Modèle AMAS de l'emploi du temps : un cours placé se déplace pour céder sa place à un cours non placé.",
 cartes=[c(AG + ' et aidé', 'Cours', "Occupation des salles, des enseignants et des groupes par créneau.", "Nombre de réservations encore possibles, pour lui et pour les autres cours non placés.", "Se placer, se retirer, vérifier la compatibilité.", "Préférer le placement qui gêne le moins les autres cours non placés.", "Demande à un cours gênant de se reloger.", "<b>Conflit</b> : deux cours pour une même ressource, résolu par une cession. <b>Incompétence</b> : aucune option, signalée."),
  c(EP, 'Salle, créneau, enseignant, groupe', cp="Portent les contraintes : capacité, disponibilité, un cours à la fois.")])
M['feux'] = dict(page='feux-toulouse.html', titre='Feux coopératifs à Toulouse',
 env="Six carrefours, des voies de capacité limitée, des arrivées de véhicules.", adequat="aucune voie n'attend le vert au-delà d'un seuil.",
 acteur='Carrefour', a=[('Perçoit', 'ses files et la place libre en sortie'), ('Décide', 'garder ou changer de phase'), ('Agit', 'met au vert des voies compatibles')],
 aide="Voie d'approche", b=[('En SNC', 'quand ses véhicules attendent trop longtemps'), ('Criticité', 'attente : décisions depuis le dernier vert')],
 percoit='files et attentes', aidepar='donne le vert',
 regle="Donner le vert à la phase qui contient la voie la plus critique. Ne pas servir une voie dont la sortie est pleine.",
 forme='Permanente, plus un partage du temps de vert.', loc='Locale : ses voies et celles où elles débouchent.', ecart='La simulation ajoute la longueur de file et un vert minimal : borne non transférée.',
 aria="Modèle AMAS des feux : chaque carrefour donne le vert à la phase qui contient la voie la plus critique.",
 cartes=[c(AG, 'Carrefour', "Files de ses voies, attente du premier véhicule, remplissage des voies en sortie.", "Criticité de chaque voie, donc de chaque phase.", "Changer de phase sans mettre au vert deux mouvements incompatibles.", "Comparer la phase en cours et l'autre, après un vert minimal.", "Indirectes : il remplit ou vide les voies de ses voisins.", "<b>Conflit</b> : deux mouvements incompatibles, évité par construction. <b>Inutilité</b> : un vert vers une sortie pleine, écarté."),
  c(AI, "Voie d'approche", cp="Elle n'agit pas. Sa criticité monte tant que des véhicules attendent."),
  c(EP, 'Véhicule', cp="Suit son trajet de voie en voie.")])
M['symbiose'] = dict(page='symbiose.html', titre='Symbiose industrielle',
 env="Dix-huit entreprises, des distances, des stocks limités, l'enfouissement.", adequat="les besoins sont couverts par de la matière recyclée.",
 acteur='Lot de matière', a=[('Perçoit', 'les preneurs de sa matière : qualité exigée, besoin, distance'), ('Décide', 'un preneur, ou attendre'), ('Agit', "va chez le preneur ; sa qualité baisse à l'usage")],
 aide='Entreprise preneuse', b=[('En SNC', "tant que son besoin n'est pas couvert"), ('Criticité', 'la quantité qui lui manque'), ('Le lot aussi est critique', "par la qualité qu'il lui reste à valoriser")],
 percoit='besoins et qualité exigée', aidepar='livre de la matière recyclée',
 regle="Les lots les plus critiques choisissent d'abord. Chacun va au preneur le plus exigeant qu'il peut satisfaire, puis au plus en manque, puis au plus proche.",
 forme="Réparation (cascades), et partage d'une ressource.", loc="Globale : tous les preneurs de la matière.", ecart="La simulation attribue les lots un par un ; la preuve fait céder entre preneurs.",
 aria="Modèle AMAS de la symbiose : des lots de matière cherchent un preneur et perdent de la qualité à chaque usage.",
 cartes=[c(AG + ' et aidé', 'Lot de matière', "Preneurs de sa matière, remplissage du stock où il se trouve.", "Sa qualité, son âge, l'urgence de quitter son stock.", "Être livré ; attendre un preneur plus exigeant.", "Éviter d'être dégradé trop tôt.", "Avec les preneurs, par leurs besoins restants.", "<b>Improductivité</b> : aucun preneur, il attend ou il est enfoui. <b>Inutilité</b> : un usage trop peu exigeant, évité si possible."),
  c(AI, 'Entreprise preneuse', "Ses besoins du jour.", co="Accepter un lot de qualité suffisante, dans la limite de son besoin.", inte="Dans la preuve, cède à une autre ce qu'elle a en trop.", cp="<b>Incompétence</b> : besoin non couvert, comblé par de la matière neuve."),
  c(EP, 'Stock', cp="Déborde vers l'enfouissement.")])
M['secours'] = dict(page='secours.html', titre='Secours sur un incendie',
 env="Un site, un feu qui se propage, des hôpitaux aux lits limités.", adequat="chaque urgence a une place ; aucune attente ne dépasse un seuil.",
 acteur='Équipe, ambulance', a=[('Perçoit', 'les victimes, leur urgence, le feu, les lits'), ('Décide', 'la victime à extraire ou à embarquer'), ('Agit', 'se déplace hors du feu, porte, évacue')],
 aide='Victime', b=[('En SNC', "tant qu'elle attend trop longtemps ou sans place"), ('Criticité (preuve)', "attente, en départs d'ambulance"), ('Criticité (simulation)', 'urgence vitale, puis attente')],
 percoit='urgence et position', aidepar='extrait puis évacue la victime',
 regle="La victime la plus critique est aidée par l'équipe libre la plus proche. Une équipe ne va jamais dans une case en feu ni voisine du feu, quelle que soit l'urgence.",
 forme='Permanente, plus un partage des places.', loc='Globale : positions et état de toutes les victimes.', ecart="La preuve sert la plus longue attente ; la simulation, la plus urgente.",
 aria="Modèle AMAS des secours : l'équipe libre la plus proche aide la victime la plus urgente, sans entrer dans la zone du feu.",
 cartes=[c(AG, 'Équipe', "Victimes sur le site, cases en feu et leur voisinage, autres équipes libres.", "Urgence des victimes, zone sûre.", "Se déplacer d'une case, porter une victime.", "Rejoindre la victime attribuée par un chemin sûr.", "Pas deux équipes pour une même victime.", "<b>Concurrence</b> : évitée par l'attribution. Une équipe dont la case devient dangereuse se replie."),
  c(AG, 'Ambulance', "Victimes au poste médical, niveaux de soins et lits des hôpitaux.", "Criticité des victimes en attente.", "Embarquer, transporter.", "Prendre la plus critique et l'hôpital compatible le plus proche.", "Partage les lits avec les autres ambulances.", "<b>Incompétence</b> : aucun hôpital compatible, la victime attend."),
  c(AI, 'Victime', cp="Elle n'agit pas. Son état se dégrade avec le temps, plus vite près du feu."),
  c(EP, 'Feu, hôpital', cp="Le feu se propage de proche en proche ; l'hôpital offre un niveau de soins et des lits.")])
M['tarif'] = dict(page='pricing.html', titre='Tarification B2B',
 env="Des clients qui demandent des devis, des coûts qui changent.", adequat="la grille est cohérente : planchers, plafonds, pas d'inversion.",
 acteur='Palier de prix', a=[('Perçoit', 'son plancher, son plafond, le prix du palier suivant'), ('Décide', "s'il est en défaut"), ('Agit', 'remonte au plancher, ou au prix du suivant')],
 aide='Palier en défaut', b=[('En SNC', "sous son plancher, ou moins cher qu'un plus gros volume"), ('Criticité', '2k + 1 ou 2k + 2, où k est le rang du palier ; 0 sans défaut')],
 percoit='prix du palier suivant', aidepar='corrige le défaut',
 regle="Tout palier en défaut remonte son prix, dans n'importe quel ordre. La correction se propage vers les plus petits volumes, jamais dans l'autre sens.",
 forme="Réparation : elle s'arrête sur une grille cohérente.", loc='Locale : le palier et son voisin de plus gros volume.', ecart='Même réparation. Le choix des prix rentables est hors de ce modèle.',
 t2='QUI EST AIDÉ (lui-même)',
 aria="Modèle AMAS de la tarification : un palier de prix en défaut remonte au prix du palier suivant.",
 cartes=[c(AG + ' et aidé', 'Palier de prix', "Plancher, plafond, prix du palier de volume supérieur ; devis gagnés et perdus.", "Courbe de demande apprise à partir des devis.", "Fixer son prix.", "Ajuster son prix, par petits pas, vers le plus rentable.", "Une hausse entraîne les plus petits volumes, une baisse les plus gros.", "<b>Conflit</b> : inversion de prix entre paliers, réparée. <b>Inutilité</b> : vente sous le plancher, impossible dans une grille cohérente."),
  c(AG, 'Capacité', "Rythme des ventes d'un produit.", "Tension entre ventes et capacité.", "Renchérir le produit pour les paliers.", "Monter quand les ventes dépassent la cible.", "Avec tous les paliers du produit.", "Présente dans la simulation, absente de la preuve."),
  c(EP, 'Client', cp="Accepte ou refuse un devis.")])
M['gp'] = dict(page='processus-gaussiens.html', titre='Processus gaussiens locaux',
 env="Une fonction inconnue, observée point par point avec du bruit.", adequat="non défini dans la preuve, qui porte sur l'arrêt.",
 acteur='Zone', a=[('Perçoit', 'ses points et le nombre de points de sa voisine'), ('Décide', 'se couper, fusionner, ou rester'), ('Agit', 'se remplace par deux zones, ou fusionne')],
 aide='Zone mal dimensionnée', b=[('En SNC', 'plus de N points, ou assez peu pour fusionner'), ('Criticité', 'points − N + 1 si surchargée ; 1 si petite ; 0 sinon')],
 percoit='nombre de points', aidepar='se coupe en deux, ou absorbe sa voisine',
 regle="Une zone surchargée se coupe là où deux modèles expliquent mieux les données qu'un seul. Deux petites zones voisines fusionnent.",
 forme="Agents créés et supprimés : la réorganisation s'arrête.", loc='Locale : sa zone et sa voisine.', ecart='Mêmes pas. La simulation ne fusionne que des modèles qui se ressemblent.',
 t2='QUI EST AIDÉ (elle-même)',
 aria="Modèle AMAS des processus gaussiens locaux : une zone qui porte trop de points se coupe en deux zones.",
 cartes=[c(AG + ' et aidé', 'Zone', "Les points qui tombent dans son intervalle ; la taille de ses voisines.", "Un processus gaussien ajusté à ses propres points.", "Prédire, se couper, fusionner.", "Choisir le point de coupe qui explique le mieux les données.", "Avec ses deux voisines.", "<b>Surcharge</b> : se coupe. <b>Inutilité</b> : trop petite, elle fusionne. La cardinalité du système change."),
  c(EP, 'Observation', cp="Arrive une à une et revient à la zone qui la contient.")])
M['classif'] = dict(page='classifieur.html', titre='Classifieur par agents contexte',
 env="Des exemples étiquetés, présentés un par un.", adequat="l'exemple présenté est bien classé.",
 acteur='Agent contexte', a=[('Perçoit', "l'exemple et sa classe, sa zone, ses contre-exemples"), ('Décide', "s'il se trompe, ou s'il peut couvrir l'exemple"), ('Agit', "se rétracte, s'étend, ou un agent est créé")],
 aide='Exemple présenté', b=[('En SNC', "si un agent valide se trompe de classe, ou si aucun n'est valide"), ('Criticité', 'pas de valeur graduée : en défaut ou non')],
 percoit="l'exemple et sa classe", aidepar="couvre l'exemple avec la bonne classe",
 regle="Tout agent valide d'une autre classe se rétracte pour exclure l'exemple. Si personne de la bonne classe ne le couvre, un agent s'étend ou un nouveau est créé.",
 forme='Un épisode par exemple : un seul pas suffit.', loc='Locale, sauf le choix de l\'agent le plus proche.', ecart='Mêmes règles. Rien n\'est démontré sur l\'ensemble des exemples.',
 aria="Modèle AMAS du classifieur : un agent contexte d'une autre classe se rétracte pour exclure l'exemple présenté.",
 cartes=[c(AG, 'Agent contexte', "L'exemple présenté et sa classe.", "Sa zone de validité, sa classe, les contre-exemples qui l'ont fait se rétracter.", "Proposer sa classe, se rétracter, s'étendre.", "Choisir la coupe qui garde la plus grande zone.", "Vote avec les autres agents valides.", "<b>Conflit</b> : il se rétracte. <b>Incompétence</b> : le plus proche s'étend, ou un agent est créé. <b>Inutilité</b> : zone trop petite, il disparaît."),
  c(AI, 'Exemple', cp="Il n'agit pas. Il révèle qui se trompe.")])
M['ctx'] = dict(page='contextes-gp.html', titre='Agents contexte à processus gaussien',
 env="Une fonction de deux variables, observée avec du bruit.", adequat="l'observation est couverte et bien prédite par chaque agent valide.",
 acteur='Agent contexte', a=[('Perçoit', "l'observation, sa zone, sa prédiction et son incertitude"), ('Décide', 'si son erreur est acceptable'), ('Agit', "se rétracte, s'étend, se coupe, apprend")],
 aide='Observation présentée', b=[('En SNC', "si un agent valide se trompe trop, ou si aucun n'est valide"), ('Criticité', 'pas de valeur graduée : en défaut ou non')],
 percoit="l'observation", aidepar='la couvre avec une prédiction acceptable',
 regle="Un agent dont l'erreur dépasse trois écarts-types se rétracte. Si personne n'est valide, un agent s'étend ou est créé. Les agents valides combinent leurs prédictions.",
 forme='Un épisode par observation : un seul pas suffit.', loc="Locale, sauf le choix de l'agent le plus proche.", ecart="Mêmes règles de zone. La coupe des agents surchargés n'est pas dans la preuve.",
 aria="Modèle AMAS des agents contexte à processus gaussien : un agent juge son erreur à l'aune de sa propre incertitude.",
 cartes=[c(AG, 'Agent contexte', "L'observation présentée.", "Sa zone rectangulaire, son processus gaussien, les points où il s'est trompé.", "Prédire une valeur et une incertitude ; se rétracter, s'étendre, se couper.", "Accepter une erreur d'au plus trois écarts-types.", "Ses prédictions sont combinées à celles des autres, pondérées par leur précision.", "<b>Inexactitude</b> : il se rétracte. <b>Incompétence</b> : un agent s'étend ou est créé. <b>Surcharge</b> : il se coupe. La <b>concurrence</b> est traitée par la fusion des prédictions."),
  c(AI, 'Observation', cp="Elle n'agit pas. Elle révèle qui se trompe.")])
M['entrepot'] = dict(page='entrepot.html', titre='Entrepôt robotisé',
 env="Des allées d'une case de large, des postes, des commandes, des pannes.", adequat="aucune commande n'attend au-delà d'un seuil.",
 acteur='Robot', a=[('Perçoit', 'le plan, les autres robots et leur criticité'), ('Décide', 'son prochain pas, ou s\'écarter'), ('Agit', 'avance, suit, pousse, porte')],
 aide='Commande', b=[('En SNC', 'quand elle attend trop longtemps'), ('Criticité', 'son attente'), ('Le robot en hérite', "puis la transmet à ceux qui le gênent")],
 percoit='la commande la plus ancienne', aidepar="prélève l'article et le livre",
 regle="Le robot le plus critique passe d'abord. Celui qui le gêne hérite de sa criticité et s'écarte, jusqu'à une case libre au bout de la file.",
 forme='Permanente, plus un partage du temps des robots.', loc='Globale : plan et positions de toute la flotte.', ecart="Mêmes règles de déplacement. Le délai de service des commandes est supposé.",
 aria="Modèle AMAS de l'entrepôt : le robot le plus critique pousse une file de robots jusqu'à une case libre.",
 cartes=[c(AG + ' et aidé', 'Robot', "Plan de l'entrepôt, positions et criticités des autres robots, robots en panne.", "Sa commande, son but, la criticité dont il hérite.", "Avancer d'une case, suivre, pousser, prélever, déposer.", "Choisir un pas sur un plus court chemin, ou s'écarter.", "Transmet sa criticité au robot qui le gêne, de proche en proche.", "<b>Conflit</b> : deux robots pour une case, tranché par la criticité. <b>Concurrence</b> : une commande, un seul robot."),
  c(AI, 'Commande', cp="Elle n'agit pas. La plus ancienne est servie d'abord, par le robot libre le plus proche."),
  c(EP, 'Rayonnage, poste, robot en panne', cp="Obstacles ou lieux de passage.")])
M['fourmis'] = dict(page='fourmis.html', titre='Fourmis fourrageuses',
 env="Un terrain inconnu, des sources qui apparaissent et disparaissent.", adequat="toute la nourriture est rapportée au nid.",
 acteur='Fourmi', a=[('Perçoit', 'sa case et ses voisines : nourriture, marques, jetons'), ('Décide', 'récolter, suivre une piste, ou chercher'), ('Agit', 'se déplace, porte, marque, dépose des jetons')],
 aide='Case, nid', b=[('En SNC', "tant qu'il reste de la nourriture à récolter ou à livrer"), ('Criticité', 'travail restant'), ('La fourmi chargée aussi', 'par le trajet qui lui reste')],
 percoit='traces et nourriture proches', aidepar='récolte et livre au nid',
 regle="Aider si l'on sait où : récolter, rentrer, déposer. Sinon apprendre : aller vers la case la moins marquée, ou suivre une piste en consommant un jeton.",
 forme="Réparation : aider ou apprendre.", loc='Locale : sa case, ses voisines, la direction du nid.', ecart="Mêmes règles. Le contrôleur appris choisit ses pas dans une enveloppe prouvée.",
 aria="Modèle AMAS des fourmis : une fourmi récolte et rentre, ou cherche en laissant des marques sur le terrain.",
 cartes=[c(AG + ' et aidé', 'Fourmi', "Nourriture, marques et jetons de sa case et de ses voisines ; direction du nid.", "Presque aucune : sa charge et la quantité laissée à la source. La mémoire est dans le terrain.", "Se déplacer, récolter, porter, marquer.", "Choisir la case la moins marquée, ou la piste la plus fournie.", "Indirectes, par les traces (stigmergie).", "<b>Improductivité</b> : elle ne trouve rien, elle marque pour les autres. <b>Inutilité</b> : trop de fourmis pour une source, évitée en limitant les jetons."),
  c(AI, 'Case, nid', cp="Ils n'agissent pas. Ils portent la nourriture, les marques et les jetons."),
  c(EP, 'Obstacle', cp="Limite les déplacements.")])
M['essaim'] = dict(page='essaim.html', titre='Essaim qui se répare',
 env="Un terrain, une forme à remplir, des robots qui disparaissent.", adequat="chaque place de la forme est occupée.",
 acteur='Robot', a=[('Perçoit', "les cases voisines et leur distance à la réserve"), ('Décide', "avancer, entrer, ou se décaler"), ('Agit', "se déplace d'une case")],
 aide='Place, robot en trop', b=[('En SNC', "une place vide ; un robot en trop tant qu'un trou appelle"), ('Criticité', "place : 1 + distance à la réserve"), ('Le robot en trop', "est plus critique que tous les trous")],
 percoit='trous voisins et leur distance à la réserve', aidepar='bouche le trou, qui recule vers la réserve',
 regle="Boucher un trou voisin plus éloigné que soi de la réserve. Un robot en trop avance vers la forme et entre dès qu'il touche un trou.",
 forme="Réparation : elle s'arrête, forme remplie s'il y a assez de robots.", loc="Locale, sauf l'appel : un robot en trop sait qu'un trou existe.", ecart="Mêmes gestes. Distances supposées à jour ; le rétrécissement n'est pas prouvé.",
 aria="Modèle AMAS de l'essaim : des robots se décalent pour boucher un trou, qui recule vers les robots en trop.",
 cartes=[c(AG + ' et aidé', 'Robot', "Cases voisines, distances à la réserve, appel d'un trou.", "Le plan de la forme et sa position. Aucune place attitrée.", "Se déplacer d'une case vers une case libre.", "Choisir le trou voisin qu'il doit boucher.", "Transmission des distances de voisin à voisin.", "<b>Inutilité</b> : il est en trop alors qu'un trou appelle. <b>Conflit</b> : deux robots pour un même trou, un seul y va."),
  c(AI, 'Place de la forme', cp="Elle n'agit pas. <b>Improductivité</b> tant qu'elle est vide. Sa criticité augmente avec sa distance à la réserve.")])
M['cache'] = dict(page='cache-cache.html', titre='Cache-cache',
 env="Une carte, des caisses, une rampe, et des chercheurs lâchés au tour 44.", adequat="le fort est fermé avant le lâcher : personne n'est vu.",
 acteur='Cacheur', a=[('Perçoit', "la carte, les objets et son coéquipier"), ('Décide', "quelle tâche servir, avec quelle caisse"), ('Agit', "marche, prend, pose, verrouille")],
 aide='Tâche du fort', b=[('En SNC', "une ouverture libre, une rampe ou une caisse utilisable contre le fort"), ('Criticité', "le travail qui lui reste")],
 percoit='ce qui manque au fort', aidepar='bouche, rentre ou verrouille',
 regle="Servir d'abord la tâche qui finirait le plus tard. Ne pas fermer la dernière ouverture tant qu'un coéquipier est dehors.",
 forme="Réparation, puis un fort qui tient contre tout adversaire.", loc="Globale : toute la carte est connue des deux cacheurs.", ecart="Mêmes règles du jeu. Le plan est vérifié à chaque partie, pas démontré.",
 aria="Modèle AMAS du cache-cache : deux cacheurs bouchent les ouvertures d'une pièce, rentrent la rampe et s'enferment avant l'arrivée des chercheurs.",
 cartes=[c(AG, 'Cacheur', "Carte, objets, verrous, coéquipier, temps restant.", "Le plan commun : la file de tâches de chacun.", "Se déplacer, prendre, poser, verrouiller un objet.", "Faire la première tâche non finie de sa file.", "Indirectes, par l'état du fort ; le plan est calculé de la même façon par les deux.", "<b>Concurrence</b> : deux cacheurs pour une même caisse, évitée par le plan. <b>Conflit</b> : enfermer un coéquipier dehors, évité en l'attendant."),
  c(AI, 'Tâche du fort', cp="Elle n'agit pas. <b>Improductivité</b> tant qu'elle n'est pas finie. Sa criticité baisse d'un à chaque tour de travail utile."),
  c(EP, 'Chercheur', cp="Adversaire, hors de la coopération. La preuve ne lui suppose aucune stratégie.")])
M['cuisine'] = dict(page='cuisine.html', titre='Cuisine coopérative',
 env="Une cuisine étroite, des marmites, des clients qui attendent sans fin.", adequat="aucune commande n'attend au-delà d'un seuil.",
 acteur='Cuisinier', a=[('Perçoit', "la cuisine, les marmites et son coéquipier"), ('Décide', "quelle commande servir, ou s'écarter"), ('Agit', "avance, prend, pose, sert")],
 aide='Commande', b=[('En SNC', "quand elle attend trop longtemps"), ('Criticité', "les tours écoulés depuis que sa marmite s'est vidée")],
 percoit='attente et besoin de chaque commande', aidepar='apporte oignons et assiette, sert la soupe',
 regle="Servir la commande qui attend le plus, si l'on est le mieux placé. Laisser le passage à celui qui sert la plus critique. Ne rien faire trop tôt.",
 forme="Permanente : les attentes restent sous une borne.", loc="Globale : toute la cuisine est visible des deux, comme dans le jeu d'origine.", ecart="Même criticité. La preuve suit un service à la fois et suppose que l'autre cède.",
 aria="Modèle AMAS de la cuisine : deux cuisiniers servent la commande qui attend le plus et se cèdent le passage.",
 cartes=[c(AG, 'Cuisinier', "Positions, objets, marmites, ce que porte l'autre.", "L'attente de chaque commande ; le retard éventuel de son partenaire.", "Se déplacer, prendre, poser, servir ; passer un objet par un comptoir.", "Choisir la commande la plus critique qu'il peut aider au plus tôt.", "Indirectes : chacun voit ce que l'autre porte et où il va.", "<b>Conflit</b> : deux cuisiniers pour une même case, le moins critique s'écarte. <b>Concurrence</b> : un même oignon visé deux fois, évitée par la répartition. <b>Inutilité</b> : préparer trop tôt, évitée par une criticité nulle."),
  c(AI, 'Commande', cp="Elle n'agit pas. Son attente monte d'un par tour et disparaît quand la soupe est servie.")])
M['colonie'] = dict(page='colonie.html', titre='Criticité apprise',
 env="Cinq réserves qui s'épuisent à des rythmes cachés et changeants.", adequat="aucune réserve n'est oubliée au-delà d'un seuil.",
 acteur='Agent', a=[('Perçoit', "la réserve où il est, et ses voisins proches"), ('Décide', "quel besoin servir, d'après ce qu'il a appris"), ('Agit', "marche, remplit, raconte ce qu'il sait")],
 aide='Besoin', b=[('En SNC', "quand il reste trop longtemps sans visite"), ('Vraie criticité, cachée', "le risque de rupture, selon son importance"), ('Criticité', "estimée : attente + part apprise, plafonnée")],
 percoit='niveau, rythme, dégâts, vus sur place', aidepar='remplit la réserve',
 regle="Aller vers la plus grande priorité : l'attente depuis la dernière visite connue, plus la criticité apprise. Tenir l'inconnu pour critique.",
 forme="Permanente, avec une criticité estimée.", loc="Locale : ce que l'agent a vu, ou appris d'un voisin.", ecart="Même règle. Les messages sont supposés assez récents dans la preuve.",
 aria="Modèle AMAS de la colonie : des agents estiment la criticité de besoins cachés et vont vers la plus grande priorité.",
 cartes=[c(AG, 'Agent', "Niveau, rythme et dégâts de la réserve où il se trouve ; voisins proches.", "Pour chaque besoin : dernier niveau connu, rythme appris, importance constatée, sa propre habileté ; où vont les autres.", "Se déplacer, remplir une réserve, échanger ses souvenirs.", "Estimer la criticité de chaque besoin et choisir.", "Directes et locales : les voisins gardent le souvenir le plus récent.", "<b>Incompétence</b> : il ignore tout d'un besoin, il va donc le voir. <b>Concurrence</b> : trop d'agents au même endroit, évitée en comptant ceux qui y vont. <b>Improductivité</b> : sa prévision est fausse, il la corrige."),
  c(AI, 'Besoin', cp="Il n'agit pas et ne dit rien. Sa réserve baisse à un rythme qui change selon les saisons.")])
M['apprenti'] = dict(page='apprenti.html', titre='Apprendre à cuisiner',
 env="Une cuisine dont les règles sont cachées, et peuvent changer.", adequat="la partie est réussie.",
 acteur='Cuisinier', a=[('Perçoit', "la cuisine, et l'effet de chaque geste"), ('Décide', "quoi essayer, ou quelle commande servir"), ('Agit', "se déplace, prend, pose, essaie")],
 aide='Règle ou habitude', b=[('En SNC', "quand elle est inconnue, fausse, ou fait perdre du temps"), ('Criticité', "inconnue ou fausse ; temps perdu + attente")],
 percoit="effets des gestes, temps perdu", aidepar="essaie, corrige, garde si c'est mieux",
 regle="Pendant la partie, suivre un plan qui réussit d'après ce qu'on croit. Corriger ce qui surprend. Sans plan possible, tout oublier.",
 forme="Deux niveaux : la partie, et la suite des parties.", loc="Globale : les deux cuisiniers voient tout et partagent ce qu'ils apprennent.", ecart="Même principe. Le programme essaie jusqu'à trois habitudes à la fois et garde aussi à score égal.",
 aria="Modèle AMAS de l'apprentissage : les règles et les habitudes sont des agents, que les cuisiniers essaient et corrigent de partie en partie.",
 cartes=[c(AG, 'Cuisinier', "Toute la cuisine, et ce que chaque geste a changé.", "Les règles apprises, partagées avec l'autre.", "Se déplacer, prendre, poser, essayer.", "Chercher le plan le plus court vers un essai, ou appliquer la recette.", "Demander à l'autre un objet qu'il ne peut pas atteindre.", "<b>Incompétence</b> : il ignore l'effet d'un geste, il l'essaie. <b>Conflit</b> : deux cuisiniers veulent la même case, le moins critique cède. <b>Improductivité</b> : plus aucun plan, il oublie tout."),
  c(AI, 'Règle', cp="Elle prédit l'effet d'un geste dans un contexte. Une surprise la corrige."),
  c(AI, 'Habitude', cp="Elle règle un détail : quand s'avancer, qui s'en charge, par où passer. Elle est modifiée entre les parties, et le changement reste si le score ne baisse pas.")])
M['brigade'] = dict(page='brigade.html', titre='La brigade',
 env="Des commandes sans fin, dans des couloirs d'une case de large.", adequat="aucune commande n'attend au-delà d'un seuil.",
 acteur='Cuisinier', a=[('Perçoit', "ce qui est à cinq cases, et ce que disent ses voisins"), ('Décide', "quel besoin viser, d'après sa valeur et son prix"), ('Agit', "porte, sert, cède ou pousse")],
 aide='Besoin', b=[('En SNC', "quand il attend trop longtemps"), ('Criticité', "son attente, plus une proximité plafonnée")],
 percoit='attente des marmites, positions', aidepar='apporte, sort la soupe, sert',
 regle="Viser le besoin qui vaut le plus, son prix déduit. Le plus critique pousse les autres et garde son besoin jusqu'à l'avoir servi.",
 forme="Permanente, avec des enchères.", loc="Locale : cinq cases, et les souvenirs des voisins.", ecart="La preuve suppose une information commune. Le programme refait les enchères à chaque tour.",
 aria="Modèle AMAS de la brigade : des cuisiniers sans chef se répartissent les besoins par enchères, et le plus critique pousse les autres.",
 cartes=[c(AG, 'Cuisinier', "Les postes et les cuisiniers à cinq cases.", "Le dernier état connu de chaque marmite, la position et l'engagement des autres.", "Se déplacer, prendre, poser, servir.", "Estimer la valeur de chaque besoin, et enchérir.", "Directes et locales : souvenirs échangés avec ceux qu'il voit, passage négocié entre voisins.", "<b>Concurrence</b> : deux cuisiniers visent le même besoin, le prix monte. <b>Conflit</b> : la case est prise, le moins critique se décale. <b>Improductivité</b> : un cuisinier n'avance plus, on compte moins sur lui."),
  c(AI, 'Besoin', cp="Il n'agit pas. Son attente monte d'un par tour, et son prix monte quand on se le dispute.")])
M['atelier'] = dict(page='atelier.html', titre='Atelier flexible',
 env="Des machines, des pièces à échéance, des pannes et des commandes urgentes.", adequat="les retards sont aussi faibles que possible, le pire d'abord.",
 acteur='Opération', a=[('Perçoit', "ses voisins : avant et après elle, dans la pièce et sur la machine"), ('Décide', "une place, et qui solliciter"), ('Agit', "change de place ou de machine, par une entente")],
 aide='Pièce', b=[('En SNC', "quand son retard prévu peut baisser"), ('Criticité', "son retard prévu")],
 percoit='horaires des voisins, charge des machines', aidepar="avance les travaux qui la retardent",
 regle="S'entendre à blanc, à quelques-uns, en partant des plus critiques. Appliquer l'entente seulement si la criticité globale baisse. Le choix de l'entente est libre.",
 forme="Réparation : elle s'arrête après chaque ennui.", loc="Mixte : horaires lus chez les voisins, criticité globale comparée pour tous.", ecart="La preuve va jusqu'au blocage. Le programme s'arrête à l'heure dite.",
 aria="Modèle AMAS de l'atelier : des opérations s'entendent pour changer de place, seulement si la criticité globale baisse.",
 cartes=[c(AG + ' et aidé', 'Opération', "Les opérations avant et après elle.", "La durée du plus long chemin qui passe par elle.", "Changer de machine ou de place.", "Trouver les places possibles et prévoir leur effet.", "Directes : elle sollicite celles qu'elle gêne, qui tiennent parole quelque temps.", "<b>Conflit</b> : deux opérations veulent la même place, elles s'entendent à blanc. <b>Improductivité</b> : bloquée, elle sollicite plus loin."),
  c(AI, 'Pièce', cp="Elle n'agit pas. Son retard prévu suit celui de ses opérations."),
  c(AI, 'Machine', cp="Elle n'agit pas. Plus son temps est pris, plus les opérations l'évitent.")])
M['survie'] = dict(page='survie.html', titre='Survivre ensemble',
 env="Une carte inconnue, de quoi tailler des épées, et des monstres sans fin.", adequat="tous les agents sont vivants à la fin.",
 acteur='Survivant', a=[('Perçoit', "ce qui est à trois cases, et ce que disent ses voisins"), ('Décide', "récolter, se replier, garder, chasser"), ('Agit', "marche, coupe, fabrique, frappe, mange")],
 aide='Garde', b=[('En SNC', "quand il ne tiendrait pas le prochain assaut"), ('Criticité', "la vie qui lui manquerait")],
 percoit='vie, position, abri convenu', aidepar="prend sa place à la porte",
 regle="Se replier à plusieurs dans une zone qui a peu de portes. Ne céder une porte que si la liste des criticités prévues baisse, en commençant par la plus haute.",
 forme="Réparation entre deux assauts : un nombre fini de relais.", loc="Locale : sa mémoire, et celle des voisins à portée de voix.", ecart="La preuve suppose les portes tenues. Dans le jeu, elles le sont dans 96 à 99 % des tours.",
 aria="Modèle AMAS de la survie : des agents s'abritent ensemble, des gardes tiennent les portes et le plus solide relaie le plus critique.",
 cartes=[c(AG + ' et aidé', 'Survivant', "Sa fenêtre de sept cases sur sept, sa vie, sa faim et son sac.", "Sa carte, l'abri convenu, l'état des agents rencontrés.", "Se déplacer, couper, fabriquer, attaquer, manger.", "Trouver une zone à peu de portes, prévoir ce que coûtent un assaut et une attente.", "Directes et locales : cartes, états et rendez-vous échangés à portée, de proche en proche.", "<b>Concurrence</b> : deux agents visent la même place, ils échangent leurs buts. <b>Improductivité</b> : seul, il cherche les autres avant l'arrivée des monstres."),
  c(AI, 'Équipe', cp="Elle n'agit pas. Son besoin de tuer un premier monstre devient critique quand attendre ne suffit plus.")])
M['brasier'] = dict(page='brasier.html', titre='Feu, drones et camions',
 env="Une carte connue, un feu caché par le brouillard, du vent, des maisons.", adequat="le feu coûte le moins possible, surtout aux maisons.",
 acteur='Drone', a=[('Perçoit', "le feu à trois cases autour de lui"), ('Décide', "quelle zone aller voir, quand se recharger"), ('Agit', "vole, et fait reculer l'ignorance")],
 aide='Camion', b=[('En SNC', "quand le feu va coûter"), ('Criticité', "la perte prévue, en futurs simulés"), ('Il agit aussi', "il roule, arrose, refait de l'eau")],
 percoit='effets annoncés, sans émetteur', aidepar="voit pour lui, et réduit son doute",
 regle="Choisir l'acte qui baisse le plus la perte attendue, d'après ce que l'on croit du feu et les effets que les autres annoncent.",
 forme="Révision de plans : chaque décision baisse la criticité prévue.", loc="Vues partagées, croyance propre à chacun, rôles inconnus.", ecart="La preuve suppose une prévision commune ; dans le jeu, chacun a la sienne.",
 aria="Modèle AMAS de la lutte contre le feu : des drones lèvent le doute, des camions éteignent, et chacun annonce l'effet de ses actes sans dire qui il est.",
 cartes=[c(AG + ' et aidé', 'Drone', "Le feu dans un carré de sept cases, le vent, sa batterie.", "Quarante-huit mondes possibles du feu ; les zones que d'autres vont voir.", "Voler d'une ou deux cases, se recharger à la station.", "Estimer ce que coûte un doute.", "Directes et anonymes : ce qu'il voit, et la zone qu'il va voir.", "<b>Concurrence</b> : une zone déjà annoncée ne vaut plus rien pour lui. <b>Improductivité</b> : il va voir là où le doute coûte le plus."),
  c(AG + ' et aidé', 'Camion', "Le feu à une case de lui, le vent, son eau.", "Les mêmes mondes possibles, tirés pour lui ; les arrosages annoncés.", "Rouler selon le terrain, arroser, remplir sa cuve.", "Simuler le feu avec chacun de ses plans.", "Directes et anonymes : ce qu'il voit, et les cases qu'il arrosera.", "<b>Concurrence</b> : un feu que d'autres vont éteindre baisse peu sa perte, il va ailleurs. <b>Incompétence</b> : sans voir le feu, il compte sur ce que les autres voient.")])
M['commande'] = dict(page='commande.html', titre="Commander ce qu'on apprend",
 env="Un chariot qui porte un pendule, une vraie physique inconnue, quatre limites à tenir.", adequat="le chariot va au but sans jamais sortir des limites.",
 acteur='Agent contexte', a=[('Perçoit', "l'état et la force, le résidu observé après chaque pas"), ('Décide', "s'il est voisin du point, et ce qu'il prévoit"), ('Agit', "corrige le modèle faux, apprend, annonce son erreur")],
 aide='Limite sur l\'horizon', b=[('En SNC', "quand l'erreur composée des agents prend la place qui reste"), ('Criticité', "la part de la place que la marge prend"), ('Elle décide', "par son multiplicateur, quelle limite pèse")],
 percoit="la marge et la place restante", aidepar="tient la limite resserrée, ou dit qu'il ne peut pas",
 regle="Le plan tient chaque limite resserrée de la marge composée des erreurs des agents ; revérifié sur le modèle, il est garanti. Sinon, le contrôleur garde une part de la marge, et le dit ; dans le système hybride, il passe la main à GP-MPC au pas même.",
 forme="Bouclier : une erreur composée, une limite resserrée.", loc="Locale pour les agents, globale pour le plan sur l'horizon.", ecart="La preuve suppose une erreur bornée ; les agents l'estiment (2σ). Composée en norme, pas prouvée équivalente.",
 aria="Modèle AMAS de la commande apprise : des agents contexte corrigent un modèle faux et annoncent leur erreur ; le plan garde une marge avant chaque limite.",
 cartes=[c(AG, 'Agent contexte', "Le point (état, force) qu'on lui présente, puis le résidu observé.", "Sa région (centre, covariance), un modèle affine local, son erreur propre.", "Prédire une correction, apprendre (moindres carrés récursifs), se créer.", "Voter si le point est dans sa région, selon la distance de Mahalanobis.", "Les quatre plus proches votent, pondérés par la distance.", "<b>Inexactitude</b> : son erreur grandit, la marge aussi, le plan s'écarte. <b>Incompétence</b> : hors de toute région, le modèle faux reprend, avec son erreur mesurée."),
  c(AI, 'Limite sur l\'horizon', cp="Elle n'agit pas. Elle est critique quand la marge ne laisse plus de place : le plan n'est plus garanti, et son multiplicateur désigne ce qui décide."),
  c(AG, 'Agent de commande', "Les prédictions et erreurs des agents contexte ; le jeu et le multiplicateur de chaque contrainte.", "Le plan en cours et son statut : garanti, repli, intenable.", "Résoudre le problème de commande resserré, se replier sur une part de la marge, passer la main.", "Comparer le statut obtenu à ce qu'il faut pour garantir le pas.", "Avec les agents contexte et les contraintes, à chaque pas ; avec GP-MPC dans le système hybride.", "<b>Incompétence</b> : aucun plan ne tient avec toute la marge ; il le dit et se replie, ou rend la main.")])
M['drone'] = dict(page='drone.html', titre='Voler dans un monde qui change',
 env="Un quadrotor plan, un modèle de départ faux, un monde qui peut changer en vol (vent).", adequat="le drone suit sa trajectoire sans sortir des limites de position et d'angle.",
 acteur='Agent contexte', a=[], aide='Agent contrainte', b=[('Criticité', "1 − jeu ÷ échelle")],
 percoit='', aidepar='', regle="Comme pour le chariot : le plan tient chaque limite resserrée de la marge composée. En plus, un agent contexte dont la surprise dure (plus d'un pas sur deux où l'écart dépasse deux fois son erreur) oublie et réapprend ; le système rend la main au pilote quand il ne se sait pas couvert.",
 forme="Bouclier, plus un oubli local par surprise.", loc="Locale pour l'oubli, globale pour le plan sur l'horizon.", ecart="L'oubli par surprise et le relais sont mesurés, pas prouvés. Les agents sortent moins que le MPC à modèle faux, bien plus que le MPC à vrai modèle.",
 aria="Modèle AMAS du drone : les agents contexte détectent seuls que le monde a changé et oublient ; le plan garde une marge avant chaque limite.",
 cartes=[c(AG, 'Agent contexte', "Le point (état, poussées) qu'on lui présente, puis le résidu observé.", "Sa région, un modèle affine local, son erreur propre, sa surprise.", "Prédire une correction, apprendre, oublier, se créer.", "Voter si le point est dans sa région.", "Les plus proches votent, pondérés par la distance.", "<b>Inexactitude durable</b> : sa surprise dépasse ½, il oublie et réapprend. <b>Incompétence</b> : hors de toute région, le modèle faux reprend."),
  c(AG, 'Agent de commande', "Prédictions et erreurs ; jeu de chaque contrainte.", "Le plan et son statut.", "Planifier, se replier, rendre la main au pilote.", "Comparer le statut obtenu à ce qu'il faut pour garantir le pas.", "Avec les agents contexte et les contraintes, à chaque pas.", "<b>Incompétence</b> : aucun plan ne tient ; il le dit."),
  c(AI, 'Agent contrainte', cp="Une limite de position ou d'angle à un pas de l'horizon. Critique quand la marge composée ne laisse plus de jeu.")])
M['vitesse'] = dict(page='vitesse.html', titre='Conduite partagée',
 env="Une route avec feux, stops, insertions et autres usagers ; un conducteur qui garde la main.", adequat="aucune règle de sûreté violée ; trajet, énergie et confort bons.",
 acteur='Accélérateur', a=[], aide='Contraintes', b=[('Criticité', "dures : 1 − jeu ÷ échelle ; molles : de 0 à 1")],
 percoit='', aidepar='', regle="Chaque AMAS retient un plan qui tient toutes les dures avec la marge, au meilleur coût mou. Sinon, il aide la contrainte la plus critique. Le volant, critique et plus critique que l'AMAS vitesse, impose une vitesse plafond (« tenue »). Quand la couverture manque ou qu'aucun plan ne tient, le système rend la main.",
 forme="Deux AMAS de commande apprise, garanties croisées avec un pas de décalage.", loc="Locale pour la connaissance, globale pour chaque plan sur son horizon.", ecart="Garanties croisées et borne conforme prouvées ; l'aide entre AMAS ne réussit que 43 fois sur 186, les coûts mous sont pondérés et non lexicographiques.",
 aria="Modèle AMAS de la conduite partagée : agents contexte, AMAS vitesse avec ses contraintes et coûts, AMAS volant, et ce qu'ils s'échangent.",
 cartes=[c(AG, 'Agents contexte', "La voiture, les usagers, la direction : ce qui s'est passé après chaque pas.", "Leur région, un modèle local, leur erreur (borne conforme).", "Prédire, apprendre, se créer, fusionner.", "Dire s'ils couvrent le point présenté.", "Répondent aux deux AMAS, avec leur erreur.", "<b>Incompétence</b> : personne ne couvre le point ; au-delà de ½, le système rend la main."),
  c(AG, 'Accélérateur, manœuvre', "Prédictions, jeu et criticité de chaque règle, bande du volant.", "Le plan sur 10 s et son statut.", "Choisir vitesse et voie.", "Comparer les plans par leurs criticités.", "Avec les contraintes, les coûts et le volant, à chaque pas.", "<b>Incompétence</b> : aucun plan ne tient les dures ; il aide la plus critique."),
  c(AG + ' et aidé', 'Volant', "Trajectoire et bande de vitesse de l'AMAS vitesse ; réponse au volant.", "Son plan sur 2,5 s, la marge du tube.", "Choisir l'angle ; imposer une vitesse plafond.", "Comparer sa criticité à celle de l'AMAS vitesse.", "Avec l'AMAS vitesse, un pas de décalage.", "<b>Incompétence</b> : il ne garantit plus son couloir ; il demande de ralentir."),
  c(AI, 'Contraintes et coûts', cp="Vitesse permise, feu, stop, céder, devant, insertion, tenue ; énergie, confort, progrès, gêne. Critiques quand le plan ne leur laisse plus de jeu, ou les sert mal.")])
M['drp'] = dict(page='drp.html', titre='Drones livreurs',
 env="Un réseau de couloirs (3x3, aoba01, shibuya) ; chaque drone a un départ et un but.", adequat="aucun conflit, et la somme des pas d'arrivée la plus basse.",
 acteur='Drone', a=[], aide='Drone', b=[('Criticité', "surcoût : coût du plan − coût seul")],
 percoit='', aidepar='',
 regle="Un groupe ne change ses plans que s'ils restent sans conflit et font arriver plus de drones, ou autant avec une somme de criticités plus basse. Le plus critique répare d'abord seul, puis avec ses gêneurs, puis avec tous les drones en route ; un drone qu'une réparation couperait est consulté.",
 forme="Descente : d'abord les drones qui n'arrivent pas, puis la somme des criticités, un seul potentiel entier.", loc="Globale : la table des plans est commune, le dernier groupe compte tous les drones en route.",
 ecart="La preuve suppose que tout groupe peut se former et trouver son meilleur plan ; la recherche est bornée, et son écart à l'optimum est borné par un certificat (D22).",
 aria="Modèle AMAS des drones livreurs : chaque drone tient un plan dans l'espace-temps, sa criticité est son surcoût, et un groupe ne change ses plans que si la somme des criticités baisse.",
 avant='  <section class="props" aria-labelledby="exemple-title">', lien='<a href="#exemple-title">',
 cartes=[c(AG + ' et aidé', 'Drone', "Sa position, son but, le réseau de couloirs ; les plans réservés des autres.", "Son plan : où il sera à chaque pas jusqu'au pas 100 ; son coût seul.", "Avancer d'un point, attendre ; planifier dans l'espace-temps en évitant les plans réservés.", "Chercher un plan moins coûteux, seul ou en groupe, par une recherche par conflits dont chaque division est démontrée complète.", "Directes : il lit les plans et les criticités de tous, et forme un groupe avec ceux qui le gênent.", "<b>Conflit</b> : deux plans au même endroit au même pas, interdit ; la recherche en ouvre deux branches. <b>Concurrence</b> : un autre drone occupe son chemin ou va le couper en arrivant ; il est consulté, et ils réparent ensemble si plus de drones arrivent ou si la somme baisse. <b>Improductivité</b> : sans plan qui arrive, il garde sa criticité la plus haute et répare le premier."),
  c(EP, 'Réseau de couloirs', cp="Il n'agit pas. Il fixe les chemins possibles, et les points trop proches l'un de l'autre pour être occupés en même temps.")])
for _k in M: M[_k]['net'] = N[_k]
ORDRE = ['patrouille', 'recharge', 'edt', 'feux', 'symbiose', 'secours', 'tarif', 'gp', 'classif', 'ctx', 'entrepot', 'fourmis', 'essaim', 'cache', 'cuisine', 'colonie', 'apprenti', 'brigade', 'atelier', 'survie', 'brasier', 'commande', 'drone', 'vitesse', 'drp']
CSS = '''<style id="modele-style">
/* Modèle AMAS : schéma commun et fiches d'agents */
.modele-fig { margin: 0; display: flex; flex-direction: column; gap: 8px; }
.modele-fig .defile { overflow-x: auto; border-radius: 12px; }
.modele-fig svg { display: block; width: 100%; min-width: 760px; height: auto; }
.modele-fig figcaption { font-size: 0.85rem; color: var(--muted); display: flex; flex-wrap: wrap; gap: 4px 16px; }
.fiches { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 290px), 1fr)); gap: 12px; align-items: start; }
.fiche { border: 1px solid var(--line); border-radius: 10px; background: var(--surface); overflow: hidden; min-width: 0; }
.fiche-tete { padding: 10px 14px; border-bottom: 1px solid var(--line); display: flex; flex-direction: column; gap: 2px; }
.fiche-tete span { font-size: 0.75rem; font-weight: 600; color: var(--muted); }
.fiche-tete b { font-family: var(--font-display); font-weight: 600; font-size: 1.05rem; }
.fiche.agit .fiche-tete span { color: var(--series-1); } .fiche.aide .fiche-tete span { color: var(--contra); }
.fiche dl { margin: 0; padding: 10px 14px 12px; display: flex; flex-direction: column; gap: 8px; font-size: 0.88rem; }
.fiche dt { font-size: 0.75rem; font-weight: 600; color: var(--muted); } .fiche dd { margin: 0; overflow-wrap: anywhere; }
</style>
'''
def fiches(k):
    o = ''
    for typ, nom, champs in M[k]['cartes']:
        cl = 'agit' if typ.startswith(AG) else 'aide' if typ == AI else 'passif'
        o += '<article class="fiche %s"><div class="fiche-tete"><span>%s</span><b>%s</b></div><dl>%s</dl></article>\n' % (cl, typ, nom, ''.join('<div><dt>%s</dt><dd>%s</dd></div>' % (a if cl == 'agit' else 'Comportement' if a == CP and len(champs) == 1 else a, b) for a, b in champs))
    return '<div class="fiches">\n' + o + '</div>'
def figure(k, lien=True):
    return '<figure class="modele-fig"><div class="defile" tabindex="0" role="group" aria-label="Schéma, défilable sur petit écran">%s</div><figcaption><span>Bleu : qui agit. Rouge : qui est aidé, avec sa criticité. Pointillés : entités passives. Les échanges sont numérotés sous les agents.</span><a href="%smodeles/%s.svg" target="_blank" rel="noopener">Image SVG</a><a href="%smodeles/%s.png" target="_blank" rel="noopener">Image PNG pour diapositive</a></figcaption></figure>' % (schema(k, M[k]), B, k, B, k)
NOTE = "Le schéma distingue <strong>qui agit</strong> et <strong>qui est aidé</strong>. Dans les preuves Lean, les deux sont des agents, au sens où ils peuvent être en situation non coopérative. Une présentation AMAS classique rangerait les agents aidés qui n'agissent pas dans l'environnement. Chaque boîte donne ce que fait l'agent et sa criticité ; chaque flèche numérotée, ce qui passe d'un type d'agent à l'autre : une aide, un message, une perception, ou une trace laissée dans l'environnement."
def section(k):
    return '''  <!-- modele:debut -->
%s  <section class="props" aria-labelledby="modele">
    <h2 id="modele" style="scroll-margin-top: 64px">Le modèle AMAS</h2>
    %s
    <p>%s</p>
    <h3>Fiches d'agents</h3>
    <p>Présentation inspirée de la méthode ADELFE : perceptions, représentations, compétences, aptitude, interactions, et coopération avec les situations non coopératives. Le nom donné à chaque situation est une lecture proposée.</p>
    %s
  </section>
  <!-- modele:fin -->

''' % (CSS, figure(k), NOTE, fiches(k))
def inserer(k):
    f = 'docs/' + M[k]['page']; s = open(f).read()
    s = re.sub(r'  <!-- modele:debut -->.*?<!-- modele:fin -->\n\n', '', s, flags=re.S)
    if 'avant' in M[k]: i = s.index(M[k]['avant'])
    elif '<!-- criticite:debut -->' in s: i = s.index('  <!-- criticite:debut -->')
    else: i = s.rindex('\n', 0, s.rindex('<section', 0, s.index('id="criticite"'))) + 1
    s = s[:i] + section(k) + s[i:]
    lien = M[k].get('lien', '<a href="#criticite">')
    if 'href="#modele"' not in s: s = s.replace(lien, '<a href="#modele">Le modèle AMAS</a>\n      ' + lien, 1)
    open(f, 'w').write(s)
def ensemble():
    src = open('docs/entrepot.html').read(); css = src[:src.index('<style id="site-nav-style">')]
    css = css.replace('<title>Entrepôt coopératif prouvé</title>', '<title>Modèles AMAS des applications</title>')
    css = re.sub(r'/\* Layout :.*?\*/', '/* Layout : comment lire un modèle, tableau de comparaison, puis les schémas avec leurs fiches dépliables. */', css, count=1, flags=re.S)
    css = css.replace('</style>\n\n', '''.sommaire { display: flex; flex-wrap: wrap; gap: 6px 14px; font-size: 0.9rem; }
.mod { display: flex; flex-direction: column; gap: 12px; scroll-margin-top: 64px; }
.mod-tete { display: flex; flex-wrap: wrap; gap: 4px 16px; align-items: baseline; }
.mod-tete a { font-size: 0.9rem; }
details > summary { cursor: pointer; font-weight: 500; padding: 6px 0; } details[open] > summary { margin-bottom: 8px; }
</style>

''', 1)
    lignes = '\n'.join('<tr><td><a href="#m-%s">%s</a></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (k, M[k]['titre'], M[k]['acteur'], M[k]['aide'], dict(M[k]['b']).get('Criticité') or dict(M[k]['b'])['Criticité (preuve)'], M[k]['forme'].split(' :')[0].rstrip('.'), M[k]['loc'].split(' :')[0].split(',')[0].rstrip('.')) for k in ORDRE)
    mods = '\n'.join('''  <section class="mod" id="m-%s" aria-labelledby="t-%s">
    <div class="mod-tete"><h2 id="t-%s">%s</h2><a href="%s%s">Ouvrir la simulation</a><a href="%s%s#criticite">Où est la criticité ?</a></div>
    %s
    <details><summary>Fiches d'agents</summary>%s</details>
  </section>''' % (k, k, k, M[k]['titre'], B, M[k]['page'], B, M[k]['page'], figure(k), fiches(k)) for k in ORDRE)
    body = '''<div class="page">
  <header>
    <span class="eyebrow">Théorie des AMAS · vingt-quatre applications</span>
    <h1>Le modèle AMAS de chaque application</h1>
    <p class="lede">Le même gabarit pour les vingt-quatre applications (le drone, qui prolonge la commande apprise, a son propre schéma) : ce que juge l'environnement, tous les agents avec leur criticité, ce qu'ils s'échangent, la règle coopérative, et l'écart entre ce qui est démontré et ce qui est simulé.</p>
    <nav class="sommaire" aria-label="Applications">%s</nav>
  </header>
  <section class="props" aria-labelledby="lire">
    <h2 id="lire">Comment lire un schéma</h2>
    <p>%s</p>
    <p>L'environnement juge la fonction que le système réalise, et ce jugement lui revient : c'est le couplage de la théorie. Dans les preuves, un agent particulier le perçoit quand ce jugement est défini : un observateur, ou le nid des fourmis. À l'intérieur, une situation non coopérative rend un agent critique ; la règle dit qui l'aide, et comment. Les modèles ne sont pas tous au même niveau : la ligne « Information utilisée » dit quels agents décident vraiment localement.</p>
  </section>
  <section class="props" aria-labelledby="comp">
    <h2 id="comp">Les modèles en un tableau</h2>
    <div class="table-wrap"><table><thead><tr><th scope="col">Application</th><th scope="col">Qui agit</th><th scope="col">Qui est aidé</th><th scope="col">Criticité dans la preuve</th><th scope="col">Forme dans le cadre</th><th scope="col">Information</th></tr></thead><tbody>
%s
    </tbody></table></div>
  </section>
%s
</div>
''' % (''.join('<a href="#m-%s">%s</a>' % (k, M[k]['titre']) for k in ORDRE), NOTE, lignes, mods)
    open('docs/modeles.html', 'w').write(css + CSS + body)
if __name__ == '__main__':
    os.makedirs('docs/modeles', exist_ok=True)
    for k in ORDRE:
        g = fige(schema(k, M[k])); h = int(re.search(r'viewBox="0 0 1000 (\d+)"', g).group(1))
        open('docs/modeles/%s.svg' % k, 'w').write(g.replace('<svg ', '<svg width="1920" height="%d" ' % round(h * 1.92), 1))
        inserer(k)
    ensemble()
    print('ok', len(ORDRE))
