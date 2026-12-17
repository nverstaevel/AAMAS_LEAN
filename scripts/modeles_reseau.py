# Réseau d'agents de chaque modèle : tous les types d'agents, leur criticité, et ce qu'ils s'échangent.
# Rôles : 'A' agit, 'R' est aidé, 'AR' agit et est aidé, 'P' entité passive.
# Liens (i, j, nature, contenu) : i envoie à j ; i == j pour un échange entre agents du même type.
# Natures : 'aide' (une action qui aide), 'msg' (un message direct), 'voit' (une perception), 'trace' (par l'environnement).
N = {}
N['patrouille'] = ([('Robot', 'A', "vise une case dont il est responsable, et y va", "aucune propre : il aide les cases"),
                    ('Case du terrain', 'R', "n'agit pas", "oisiveté : cycles depuis le dernier passage")],
                   [(1, 0, 'voit', "oisiveté des cases à portée ρ"), (0, 1, 'aide', "la visite : son oisiveté revient à 0"),
                    (0, 0, 'voit', "position et rang des robots perçus : qui est responsable")])
N['recharge'] = ([('Véhicule', 'AR', "demande à charger, apprend ses créneaux ; cède sa place s'il ne peut plus réussir", "1 s'il est critique et sans place (simulation : sa laxité)"),
                  ('Agrégateur', 'A', "attribue les places, coupe d'abord les moins critiques", "aucune propre"),
                  ('Transformateur', 'P', "fixe le nombre de places par créneau", "—")],
                 [(0, 1, 'msg', "demande et marge restante"), (1, 0, 'aide', "une place de charge, ou une coupure"),
                  (2, 1, 'voit', "capacité du créneau"), (0, 0, 'aide', "dans la preuve : céder sa place à un véhicule critique")])
N['edt'] = ([('Ressources', 'P', "salle, créneau, enseignant, groupe : un cours à la fois", "—"),
             ('Cours', 'AR', "se place, ou se reloge pour céder sa place", "0 s'il est placé, sinon 1 + une difficulté")],
            [(0, 1, 'voit', "occupations et contraintes"), (1, 1, 'msg', "demande à un cours gênant de se reloger"),
             (1, 1, 'aide', "la cession : le cours gênant se reloge et libère la place")])
N['feux'] = ([('Carrefour', 'A', "met au vert une phase compatible", "aucune propre"),
              ("Voie d'approche", 'R', "n'agit pas", "attente : décisions depuis son dernier vert"),
              ('Véhicule', 'P', "suit son trajet de voie en voie", "—")],
             [(1, 0, 'voit', "files, attentes, place libre en sortie"), (0, 1, 'aide', "le vert à la phase la plus critique"),
              (2, 1, 'trace', "arrive, attend, repart"), (0, 0, 'trace', "remplit ou vide les voies du carrefour voisin")])
N['symbiose'] = ([('Stock', 'P', "déborde vers l'enfouissement", "—"),
                  ('Lot de matière', 'AR', "choisit un preneur, ou attend un plus exigeant", "qualité restante (simulation : place et âge)"),
                  ('Entreprise preneuse', 'R', "accepte un lot assez bon, dans la limite de son besoin", "la quantité qui lui manque")],
                 [(0, 1, 'voit', "remplissage du stock : urgence de partir"), (2, 1, 'voit', "besoin et qualité exigée"),
                  (1, 2, 'aide', "livre de la matière recyclée"), (2, 2, 'msg', "dans la preuve : céder ce qu'elle a en trop")])
N['secours'] = ([('Équipe', 'A', "se déplace hors du feu, extrait une victime", "aucune propre ; se replie si sa case devient dangereuse"),
                 ('Victime', 'R', "n'agit pas ; son état se dégrade", "urgence vitale puis attente (preuve : attente)"),
                 ('Ambulance', 'A', "embarque, transporte à l'hôpital compatible", "aucune propre"),
                 ('Feu, hôpital', 'P', "le feu se propage ; l'hôpital offre des lits", "—")],
                [(1, 0, 'voit', "urgence et position"), (0, 1, 'aide', "extraction, par un chemin sûr"),
                 (2, 1, 'aide', "évacuation de la plus critique"), (3, 2, 'voit', "lits et niveaux de soins"),
                 (3, 0, 'voit', "cases en feu et leur voisinage : interdites"), (0, 0, 'msg', "attribution : pas deux équipes pour une victime"),
                 (2, 2, 'msg', "partage des lits")])
N['tarif'] = ([('Client', 'P', "accepte ou refuse un devis", "—"),
               ('Palier de prix', 'AR', "remonte au plancher, ou au prix du palier suivant", "0 sans défaut, sinon 2k + 1 ou 2k + 2 (k : rang)"),
               ('Capacité', 'A', "renchérit le produit quand les ventes dépassent la cible", "tension entre ventes et capacité (simulation)")],
              [(0, 1, 'voit', "devis gagnés et perdus"), (2, 1, 'msg', "prix de la capacité"),
               (1, 1, 'aide', "une hausse entraîne les plus petits volumes")])
N['gp'] = ([('Observation', 'P', "arrive une à une", "—"),
            ('Zone', 'AR', "prédit ; se coupe en deux, ou fusionne", "points − N + 1 si surchargée ; 1 si trop petite")],
           [(0, 1, 'voit', "le point tombe dans son intervalle"), (1, 1, 'voit', "taille de ses deux voisines"),
            (1, 1, 'aide', "se couper, ou absorber sa voisine")])
N['classif'] = ([('Agent contexte', 'A', "propose sa classe, se rétracte, s'étend", "aucune graduée ; disparaît si sa zone est trop petite"),
                 ('Exemple présenté', 'R', "n'agit pas ; révèle qui se trompe", "en défaut s'il est mal classé ou non couvert")],
                [(1, 0, 'voit', "l'exemple et sa classe"), (0, 1, 'aide', "se rétracter, s'étendre, ou créer un agent"),
                 (0, 0, 'msg', "vote entre agents valides")])
N['ctx'] = ([('Agent contexte', 'A', "prédit valeur et incertitude ; se rétracte, s'étend, se coupe", "aucune graduée ; erreur au-delà de 3 écarts-types"),
             ('Observation présentée', 'R', "n'agit pas ; révèle qui se trompe", "en défaut si mal prédite ou non couverte")],
            [(1, 0, 'voit', "l'observation"), (0, 1, 'aide', "la couvrir avec une prédiction acceptable"),
             (0, 0, 'msg', "prédictions combinées, pondérées par la précision")])
N['entrepot'] = ([('Rayonnage, poste, panne', 'P', "obstacles et lieux de passage", "—"),
                  ('Robot', 'AR', "avance, suit, pousse, prélève, livre", "hérite de la criticité de sa commande, ou de celui qu'il gêne"),
                  ('Commande', 'R', "n'agit pas", "son attente")],
                 [(0, 1, 'voit', "plan et robots en panne"), (2, 1, 'voit', "la commande la plus ancienne"),
                  (1, 2, 'aide', "prélève l'article et le livre"), (1, 1, 'msg', "transmet sa criticité au robot qui le gêne : il s'écarte")])
N['fourmis'] = ([('Obstacle', 'P', "limite les déplacements", "—"),
                 ('Fourmi', 'AR', "récolte, rentre, marque, suit une piste", "chargée : le trajet qui lui reste"),
                 ('Case, nid', 'R', "porte nourriture, marques et jetons", "travail restant")],
                [(0, 1, 'voit', "cases franchissables"), (2, 1, 'voit', "nourriture, marques, jetons voisins"),
                 (1, 2, 'aide', "récolte et livre au nid"), (1, 1, 'trace', "marques et jetons : la mémoire est dans le terrain")])
N['essaim'] = ([('Robot', 'AR', "se décale d'une case vers un trou", "en trop : plus critique que tous les trous"),
                ('Place de la forme', 'R', "n'agit pas", "vide : 1 + distance à la réserve")],
               [(1, 0, 'voit', "trous voisins et leur distance"), (0, 1, 'aide', "bouche le trou, qui recule vers la réserve"),
                (0, 0, 'msg', "distances transmises de voisin à voisin ; appel d'un trou")])
N['cache'] = ([('Cacheur', 'A', "marche, prend, pose, verrouille", "aucune propre"),
               ('Tâche du fort', 'R', "n'agit pas", "le travail qui lui reste"),
               ('Chercheur', 'P', "adversaire, lâché au tour 44", "—")],
              [(1, 0, 'voit', "ce qui manque au fort"), (0, 1, 'aide', "bouche, rentre la rampe, verrouille"),
               (2, 1, 'trace', "cherche une faille"), (0, 0, 'trace', "plan commun calculé de même ; attendre le coéquipier dehors")])
N['cuisine'] = ([('Cuisinier', 'A', "avance, prend, pose, sert", "aucune propre ; cède à qui sert la plus critique"),
                 ('Commande', 'R', "n'agit pas", "tours depuis que sa marmite s'est vidée")],
                [(1, 0, 'voit', "attente et besoin de chaque commande"), (0, 1, 'aide', "oignons, assiette, soupe servie"),
                 (0, 0, 'trace', "chacun voit ce que l'autre porte et où il va")])
N['colonie'] = ([('Agent', 'A', "marche, remplit, raconte ce qu'il sait", "aucune propre"),
                 ('Besoin', 'R', "n'agit pas ; sa réserve baisse à un rythme caché", "estimée : attente + part apprise, plafonnée")],
                [(1, 0, 'voit', "niveau, rythme et dégâts, vus sur place"), (0, 1, 'aide', "remplit la réserve"),
                 (0, 0, 'msg', "souvenirs les plus récents, entre voisins ; où vont les autres")])
N['apprenti'] = ([('Règle', 'R', "prédit l'effet d'un geste", "inconnue ou fausse"),
                  ('Cuisinier', 'A', "se déplace, prend, pose, essaie", "aucune propre"),
                  ('Habitude', 'R', "règle un détail du jeu", "temps perdu + attente")],
                 [(0, 1, 'voit', "effet prévu d'un geste"), (1, 0, 'aide', "essaie, corrige ce qui surprend"),
                  (1, 2, 'aide', "modifie entre deux parties, garde si pas pire"), (1, 1, 'msg', "règles partagées ; demander un objet")])
N['brigade'] = ([('Cuisinier', 'AR', "porte, sert, cède ou pousse", "celle du besoin qu'il sert : le plus critique pousse"),
                 ('Besoin', 'R', "n'agit pas", "attente + proximité plafonnée")],
                [(1, 0, 'voit', "attente des marmites à cinq cases"), (0, 1, 'aide', "apporte, sort la soupe, sert"),
                 (0, 0, 'msg', "enchères, souvenirs, passage négocié")])
N['atelier'] = ([('Machine', 'R', "n'agit pas", "plus son temps est pris, plus on l'évite"),
                 ('Opération', 'AR', "change de place ou de machine, par entente", "le retard prévu de sa pièce"),
                 ('Pièce', 'R', "n'agit pas", "son retard prévu")],
                [(0, 1, 'voit', "charge des machines"), (2, 1, 'voit', "retard prévu"),
                 (1, 2, 'aide', "avance les travaux qui la retardent"), (1, 1, 'msg', "sollicite celles qu'elle gêne ; ententes à blanc")])
N['survie'] = ([('Survivant', 'AR', "récolte, fabrique, garde une porte, chasse", "la vie qui lui manquerait au prochain assaut"),
                ('Équipe', 'R', "n'agit pas", "besoin de tuer un premier monstre")],
               [(1, 0, 'voit', "état des agents rencontrés"), (0, 1, 'aide', "s'abriter, chasser ensemble"),
                (0, 0, 'msg', "cartes, états, rendez-vous ; relais à la porte")])
N['brasier'] = ([('Drone', 'AR', "vole, voit le feu, se recharge", "le coût du doute sur une zone"),
                 ("Canal d'annonces", 'P', "anonyme : un effet, pas un émetteur", "—"),
                 ('Camion', 'AR', "roule, arrose, refait de l'eau", "la perte prévue, en futurs simulés")],
                [(0, 1, 'msg', "ce qu'il voit ; la zone qu'il va voir"), (2, 1, 'msg', "ce qu'il voit ; les cases qu'il arrosera"),
                 (1, 0, 'voit', "effets annoncés"), (1, 2, 'voit', "effets annoncés"),
                 (0, 2, 'aide', "voit pour lui, réduit son doute")])
N['commande'] = ([('Agent contexte', 'A', "apprend l'écart au modèle faux dans sa région", "connaissance : 1 − γ"),
                  ('Agent de commande', 'A', "retient un plan garanti, sinon se replie", "statut : garanti, repli, intenable"),
                  ('Agent contrainte', 'R', "une limite à un pas de l'horizon", "1 − jeu ÷ échelle"),
                  ('Secours GP-MPC', 'A', "reprend sur les pas non garantis (chariot)", "aucune propre")],
                 [(0, 1, 'msg', "prédiction et erreur annoncée"), (1, 2, 'msg', "plan et marge composée"),
                  (2, 1, 'msg', "jeu, criticité, multiplicateur"), (1, 3, 'aide', "passe la main au pas même"),
                  (0, 0, 'msg', "les quatre plus proches votent")])
N['vitesse'] = ([('Agents contexte', 'A', "voiture, usagers, direction : prédisent avec leur erreur", "connaissance : 1 − γ"),
                 ('Accélérateur, manœuvre', 'A', "choisit vitesse et voie, 10 s", "statut : garanti, repli, intenable"),
                 ('Contraintes et coûts', 'R', "vitesse permise, feu, devant, insertion, tenue ; énergie, confort", "dures : 1 − jeu ÷ échelle ; molles : 0 à 1"),
                 ('Volant', 'AR', "choisit l'angle, 2,5 s ; couloir, latéral", "1 − jeu ÷ 0,5 m ; 1 − jeu ÷ 1 m/s²")],
                [(0, 1, 'msg', "vitesse, énergie, réaction des usagers, erreurs"), (1, 2, 'msg', "plan et marge"),
                 (2, 1, 'msg', "jeu et criticité de chaque règle"), (3, 2, 'msg', "« tenue » : vitesse plafond s'il est critique"),
                 (1, 3, 'msg', "trajectoire et bande de vitesse garantie"), (0, 3, 'msg', "réponse au volant, avec son erreur"),
                 (0, 0, 'msg', "créés, fusionnés en route")])
N['drone'] = ([('Agent contexte', 'A', "apprend l'écart au modèle faux ; oublie quand sa surprise dure", "connaissance : 1 − γ ; surprise : part des pas où l'écart dépasse 2 fois son erreur"),
               ('Agent de commande', 'A', "retient un plan garanti, sinon se replie", "statut : garanti, repli, intenable"),
               ('Agent contrainte', 'R', "une limite de position ou d'angle à un pas de l'horizon", "1 − jeu ÷ échelle"),
               ('Pilote', 'P', "reprend la main quand le système ne se sait pas couvert", "—")],
              [(0, 1, 'msg', "prédiction et erreur annoncée"), (1, 2, 'msg', "plan et marge composée"),
               (2, 1, 'msg', "jeu, criticité, multiplicateur"), (1, 3, 'msg', "le relais : rend la main"),
               (0, 0, 'msg', "les plus proches votent")])
N['drp'] = ([('Réseau de couloirs', 'P', "points, arêtes, distance de sûreté : rien ne se croise à moins de 5", "—"),
             ('Drone', 'AR', "tient un plan dans l'espace-temps jusqu'au pas 100, avance d'un pas", "surcoût : coût de son plan − coût seul")],
            [(0, 1, 'voit', "chemins possibles et coût seul"), (1, 1, 'msg', "plans réservés et criticités"),
             (1, 1, 'aide', "s'écarter, attendre, céder : en groupe, si plus de drones arrivent, ou si la somme baisse")])
