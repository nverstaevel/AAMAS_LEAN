# Reprendre le travail (version 5 et la suite)

Ce fichier dit où en est le travail et comment le relancer si la machine s'est éteinte.
Toutes les commandes se lancent depuis `scripts/commande`. Mis à jour au fil du travail.

## État (9 décembre 2026)

Fait, non commité :
- Volant, étape 1 : mesuré sur les routes 41–45 ; tableau et verdict sur la page (`volant/page/`).
- Plein écran sur toutes les figures du site (`scripts/plein-ecran.js`, `scripts/plein-ecran.css`, insérés par `scripts/menu.py`).
- Lean : `AMAS/Tube.lean` (tube, garanties croisées, test de la règle d'aide), compile sans `sorry`.
- Version 5 : `vitesse5/monde.py`, `vitesse5/conseil.py`, page `vitesse5/page/` (trace5.py, page5.js, corps5.html), branchée dans `vitesse/page/assemble.py`.

Corrigé le 9 décembre : l'égo avançait à 1 m/s à l'arrêt (plancher de vitesse dans le pas latéral de `vitesse5/monde.py`).
L'apprentissage fait avant est rangé dans `donnees/v5-monde-fautif/` ; il a été relancé de zéro.
Accéléré (résultats identiques à 10⁻⁷ près) : QP du volant et du plan lent compilés une fois (`PARAM=0` pour l'ancienne
construction), marges du tube vectorisées, Riccati par SciPy.

En cours, dans l'ordre :
1. Apprentissage v5 (routes 5000–5007 : 2 trajets du conducteur, 6 partagés). Reprend tout seul après le dernier trajet fini.
2. Réglage sur la route 4 seulement (jamais sur une route de mesure). Points ouverts :
   - les pas hors sûreté sous le système (14 sur la route 5003 à l'apprentissage) ;
   - l'aide de l'accélérateur au volant ne respecte le test `aideVerifiee` qu'une fois sur deux à 1 s.
3. Mesure, une seule fois, sur les routes neuves 36–40. Reprend tout seul : les routes déjà mesurées sont gardées.
4. Trajet complet de la page (route 4), puis réécriture de toute la page vitesse (récit unique : problème, théorie prouvée, système complet, mesure, historique condensé, limites).
5. Reprendre le chariot et les drones avec la méthode de la vitesse.

## Commandes

Apprentissage (reprend après le dernier trajet sauvé) :

    nohup venv/bin/python vitesse5/conseil.py apprend > donnees/vitesse5-apprend-0.log 2>&1 &

Suivre : `grep -v Warn donnees/vitesse5-apprend-0.log`

Essai de réglage sur la route 4 (scripts de travail jetables) : `trajet(4, charge_v5(), 'partage', ...)` dans `vitesse5/conseil.py`.

Mesure (reprend sur les routes manquantes) :

    ROUTES=36,37,38,39,40 nohup venv/bin/python vitesse5/conseil.py mesure > donnees/vitesse5-mesure-0.log 2>&1 &

Trajet de la page, puis assemblage et menu :

    zsh vitesse5/page/trace5.sh && python3 vitesse5/page/range5.py
    python3 vitesse/page/assemble.py && cd ../.. && python3 scripts/menu.py

Lean : `lake build AMAS.Tube` depuis la racine.

## Règles

- Mesurer une seule fois sur des routes réservées, ne jamais régler dessus. Routes neuves suivantes pour la vitesse : 36+ (36–40 pour la v5) ; le volant a utilisé 41–45.
- Ne commiter qu'avec l'accord de l'utilisateur ; jamais `.DS_Store`, `.claude/`, les venv.

## Page réécrite (9 déc.)
Le récit est dans `vitesse/page/recit-tete.html` (en bref, problème, les AMAS : l'AMAS générique puis les deux AMAS vitesse/volant, criticités, comment il décide), `recit-etapes.html` (étapes 1–3, mesures repliées), `recit-fin.html` (limites). `assemble.py` y insère les chapitres des anciens corps (`chapitre()`), et `mesure5.py` (à écrire : fonctions `bref()` et `section()`) pour la mesure v5.

## Mesure v5 faite (routes 36–40), décevante
134 → 116 pas hors sûreté, dont 34 du système ; latéral 95 → 96. Diagnostic par rejeu (37, 39 ; script dans le scratchpad, `diag5.py`) : 33/34 pas du système à v < 1,5 m/s, à l'arrêt sur le marquage. Cause : branche `else` de `trajet` (v ≤ 1) déclare le volant « garanti » sans juger le couloir, et le système reprend une voiture déjà hors voie. Correctif à faire, vérifier sur route 4, mesurer sur routes neuves 46–50 (jamais 36–40). Rejeu non reproductible au bit près.
Correctif appliqué (relais à l'arrêt + reprise seulement avec volant garanti et voiture dans son couloir). Route 4 : partage 22 (6 système) → 16 (0). Mesure lancée sur 46–50 : `ROUTES=46,47,48,49,50 ETIQUETTE=-corrige venv/bin/python vitesse5/conseil.py mesure` → `donnees/vitesse5-mesure-0-corrige.json` (reprend où elle s'est arrêtée).
Mesure corrigée faite (46–50) : hors 48 (conducteur bloqué), 145 → 90, système 14 (route 50, non reproduit au rejeu). Page à jour (mesure5.py : deux mesures). `chiffres` enregistre maintenant `regles_systeme`. Suite : chariot et drones.

## Prédiction conforme (9 déc.)
`AMAS/Conforme.lean` (sans sorry, compile) : borne conforme adaptative en entiers (+a après un raté, −b sinon), `borne_telescope`,
`borne_bornee`, `rates_proches` (|(a+b)·ratés − b·n| ≤ R+a+b sur toute suite), `pas_sur`, `violations_au_plus_rates`,
`violations_bornees`. Suite : borne conforme par agent dans kCELL (option), essai sur le drone graine 0, après les mesures
chariot/drone en cours.

## Chariot suspendu (9 déc.)
final2.sh et ses chariot2.py suspendus par kill -STOP pour les essais conformes ; reprendre : xargs kill -CONT < scripts/commande/donnees/chariot-suspendu-pids.txt (si la machine a redémarré, relancer final2.sh, il est reprenable).

## Nuit du 9 au 10 déc. : borne conforme
- Lean : AMAS/Conforme.lean, + borneK/ratesK_taux (pas réglé par la criticité). Compile, sans sorry.
- Drone, réglage graine 0 (départs 500–509, figé) : log + par agent + KCRIT=4 retenu (t-combo : 91 % garantis, ratés ≤ ~5 % après rodage).
  Mesure : ./nuit-drone.sh (KCRIT_OPT="KCRIT=4"), calib 520–529 puis apprend sur 3000–3009, NOM=final-conf ; fin : donnees/nuit-drone.log.
  Référence (même agents, sans borne conforme) : drone-apprend-{11..15}-final-0.0.json : 35 violations / 50 vols, 2 sur pas garantis.
- Vitesse : borne conforme log α=5 % (CONFORME=0.05) réglée route 4 (calib : donnees/vitesse5-conf-calib-r4.json ; α=1 % essayé, moins bon).
  Mesure : ./nuit-vitesse.sh, routes 51–55, base (-base-51) et conforme (-conf-51). Prochaines routes neuves : 56.
- Chariot : suspendu (kill -STOP) ; ./nuit-chariot.sh le reprend après le drone (donnees/nuit-chariot.log).
- Vitesse 56–65 lancée (nuit-vitesse2.sh) ; trajets non finis comptés à part. Prochaines routes neuves : 66.

## Chariot, borne conforme (nuit du 10 décembre)
- Réglage graine 0, départs 500–519 (calibration 540–559) : référence tube2 306 violations (6 dans les limites), 60 % garantis, ratés 12–15 % ;
  conforme (log, par agent, KCRIT=4) 253 violations (12 dans les limites), 61 % garantis, ratés 3,0–4,8 %. Aucune violation sur un pas garanti dans les deux cas.
- Mesure neuve lancée à 03:40 : `nuit3-chariot.sh` (graines 11–15, modèles tube2, calibration 540–559, mesure 3000–3009, NOM=final2-conf),
  à comparer à `chariot2-bouclier-$g-tube2-final2.json` (seconde mesure). Journal : donnees/nuit3-chariot.log.

## Drone, borne conforme, graines 11–20 (fini 04:27)
- Référence 88 pas hors limite (37/100 vols), 90,0 % garantis, 5 hors limite sur garantis (sur ~6 600), pire taux de ratés 9,6 %.
- Conforme 81 (40/100), 89,7 %, 3, pire 3,8 %. Appariés : pire 17, mieux 21, p = 0,63 (11–15 : 12/5 ; 16–20 : 5/16, p = 0,03).
- Page drone : section #s-mesure ; vitesse : phrase DRONE-CONF remplie. Analyse : venv/bin/python <scratch>/drone_an.py 11,...,20

## Chariot, borne conforme, graines neuves 11–15 (fini 04:22)
- Comparé à la seconde mesure (mêmes graines, départs 3000–3009) : dans les limites 0,17 → 0,17 ; tous 0,72 → 0,52 ; coût médian 225 → 173 (apparié : écart médian −1, p = 0,48) ;
  garantis 70,3 → 70,7 % ; sorties sur garantis 1 → 0 ; ratés 3,2–5,1 %. Appariés violations : pire 7, mieux 9, p = 0,80. Page : page/suite.html #s-conforme.
- Lancé ensuite `nuit4-chariot.sh` : 8 votants (KCELL='{"k":8}', lecture seulement), graines 11–15, 3000–3009, NOM=final2-k8. Journal donnees/nuit4-chariot.log.
- 8 votants (fini 04:40) : garantis 70,0 % (contre 70,3), dans les limites 0,83 (contre 0,17 ; 15 sur un épisode), tous 0,98 (0,72), coût méd 172 ; appariés pire 10 mieux 9. Gain du réglage non confirmé ; page mise à jour.

## Alerte graduée (10 décembre, matin)
- Diagnostic sur les données mesurées (`diagnostic/demande.py`) : 94–100 % des sorties sur un pas non garanti, mais demandes utiles 14–17 % (drone),
  5 % (chariot), avance médiane 0–1 pas. Demander la main sur « non garanti » : trop souvent, trop tard.
- JEU=1 (drone.py, chariot2.py) enregistre à chaque pas le jeu du plan sur l'horizon et la longueur couverte ; ne change pas le contrôleur.
- `diagnostic/alerte.py drone|chariot NOM[,NOM2] [graines]` : alerte c = max(θ − min_{h<H} jeu, hc − couv) > 0, front avance / temps en alerte.
- Réglage graine 0 (NOM=jeu : chariot 500–519, drone 500–509) : H=3, θ=0 annonce à temps (≥ 3 pas) 3/4 (chariot), 3/7 (drone),
  demandes utiles ~41 %, 2–4 % du temps en alerte ; « non garanti » : 4/4 et 3/7, 15–17 % utiles, 9–21 % du temps. Trop peu de sorties
  pour choisir : réglage élargi lancé (NOM=jeu2 : chariot 540–559, drone 520–529).
- Si la machine s'éteint : `./reprise-alerte.sh` (relance ce qui manque, écrit donnees/alerte-reglage.txt).
- Réglage élargi fini (09:53, donnees/alerte-reglage.txt) : chariot 8 sorties, drone 14. Le gain se réduit. Chariot : « non garanti » annonce à temps 6/8
  avec 21 % du temps en alerte (16 % utiles) ; H=3 θ=0 couv<1 : 6/8 avec 12 % (22 % utiles). Drone : « non garanti » 4/14, 8 %, 16 % utiles ;
  H=10 θ=0 : 5/14, 4 %, 24 % ; aucune règle ne dépasse 6/14 à temps. Limite : la plupart des sorties du drone ne sont pas vues 3 pas avant par le plan.

## Secours GP-MPC (10 décembre)
- chariot2.py : variantes `hybride` (kCELL si garanti, GP-MPC du banc sinon) et `gp_mpc` (GP-MPC seul, même boucle). GP-MPC appris dans le processus (~8–25 min).
- Réglage graine 0, départs 500–519 : dans les limites, bouclier 0,60 / GP-MPC 0 / hybride 0 sortie par épisode ; tous départs 15,3 / 4,15 / 4,15 ;
  coût médian 210 / 186 / 182 ; l'hybride laisse 72 % des pas à kCELL.
- Mesure : `mesure-secours.sh` (graines 16–20, modèles tube2, départs 3000–3009, bouclier gp_mpc hybride ; reprenable). Journal donnees/mesure-secours.log.
- Mesure secours faite (graines 16, 17, 19, 20 ; GP-MPC ne s'apprend pas sur la 18, deux fois, matrice singulière) : dans les limites bouclier 0,54 /
  GP-MPC 0 / hybride 0 ; tous 1,93 / 0,10 / 0,12 ; coût méd 189 / 169 / 162 (hybride moins cher que GP-MPC sur 40/40 : arrive au but en 98 pas contre 132) ;
  GP-MPC joue 45 % des pas. Bouclier seul graine 18 : 0,17 dans les limites. Page chariot : #s-secours, lede.
- Vitesse : les mesures n'enregistrent que des résumés par trajet, pas les statuts pas à pas : diagnostic à refaire sur la route 4 (réglage) avec trace.

## Vitesse : diagnostic des pas du système et préavis (10 décembre, après-midi)
- Rejeu fidèle des mesures sans borne conforme (JOURNAL=1, ETIQUETTE=-diag-51 : 51–55, -diag-56 : 56–63) : 13 résumés identiques à la mesure.
  Journaux : donnees/journal-vitesse5-diag-*-<route>.json (copiés en diag-vitesse-<route>-rejeu.json).
- 21 pas hors sûreté imputés au système : 18 sur un plan lent non garanti (12 invérifié, 6 repli), 2 sur garanti/garanti (piéton), sur 9 355 pas
  garanti/garanti. 19 viennent d'une seule situation, route 53, de 51 à 73 s (« devant »), plan non garanti pendant des secondes avant.
- Préavis possible en suivant le dernier plan garanti (diagnostic/vitesse_preavis.py) : 246 demandes ; médiane 2,3 s ; ≥ 2 s pour 70 % ;
  ~0 s pour ~17 %. Le volant (2,5 s d'horizon) borne tout ; le plan lent seul laisserait ~9,9 s.

## Préavis (PREAVIS=1), réglage route 4
- Mode « ancien » (suivre les derniers plans garantis en boucle ouverte) : 47 hors sûreté (11 système) contre 16 (0) : écarté. Un plan cesse
  d'être garanti quand le monde sort des prévisions ; l'ancien plan reposait sur elles. Et le volant garantit souvent avec un correcteur (tube).
- Mode « courant » (replanifier, prévenir, rendre la main au bout de PREAVIS_TR ; échec/intenable rendu tout de suite) : TR=2 s 16 (1),
  22 demandes, préavis médian 0,6 s, ≥ 1 s pour 41 % ; TR=3 s 15 (0), 24 demandes. Sûreté inchangée sur la route 4 (qui n'a pas de longue
  conduite sur plan non garanti, contrairement à la route 53).

## Pourquoi la garantie tombe (vitesse v5), réglage : route 4 + routes d'apprentissage 5000–5007 (JOURNAL=1, ETIQUETTE=-crit-1..3)
- `diagnostic/vitesse_pertes.py -crit-1,-crit-2,-crit-3` : 148 pertes de garantie du plan lent (système au volant) sur 6 473 pas lents garantis.
  Contrainte qui lâche : devant 111, cède 16, vitesse 10, stop 6, feu 5. Devant : usager nouveau 11, déjà là et sorti de sa marge 41, dans sa marge 59.
- Signaux (allumé à un pas garanti 1,5–5 s avant une perte « devant ») : surprise du meneur > 1 : allumé 9,7 % du temps, précision 28 %
  (taux de base ~10 %), annonce 62 % (hasard ~51 %). Jeu « devant » < 3 : allumé 30 %, précision 19 %, annonce 75 % (hasard ~92 %).
  Baisse du jeu > 1 en 1 s : allumé 4,5 %, annonce 32 % (hasard ~28 %). Jeu min toutes contraintes : allumé 86–98 % du temps, inutile.
- Conclusion provisoire : la surprise du meneur est un signal réel mais faible (précision ×2,8 sur le hasard) ; aucun signal ne donne un préavis fiable.

## Aider l'usager critique (AIDE=1), réglage mêmes 9 routes (ETIQUETTE=-aide-1..3)
- Surprise > 1 → usager critique 3 s ; pire cas (freinage à fond) sur 4 pas lents au lieu d'un. Résultat, total des 9 trajets :
  hors sûreté 105 → 211, dont système 10 → 10 ; demandes 223 → 204 ; pertes de garantie 148 → 191 (devant 111 → 138) ; durée +5 %.
  Écarté (réglage seulement, rien mesuré sur routes neuves). Les trajets divergent vite (trafic), les écarts par route sont bruités,
  mais rien ne va dans le bon sens.

## Préavis courant, mesuré une fois, routes neuves 66–75 (ETIQUETTE=-ref-66/-71 et -pv-66/-71, mesure-preavis.sh)
- Total hors sûreté 529 (système 59) sans → 185 (23) avec ; mais route 71 sans préavis : voiture arrêtée sur le marquage, conducteur au volant,
  316 pas (trajet divergent, pas l'effet du préavis). Sans la 71 : 205 → 172. Route par route : pire sur 7, mieux sur 3 (p = 0,34).
  Demandes 242 → 366. Système : 59 → 23, surtout route 74 (53 → 16, situation de la route 53). Préavis médian 1,0 s ; ≥ 2 s 44 %.
- Écrit sur la page (vitesse5/page/bilan5.py, VERDICT). Routes neuves suivantes : à partir de 76.

## Page : les dix trajets de la dernière mesure (13 décembre)
- `vitesse5/page/trace5.sh` rejoue 66–75 (conducteur, sans et avec préavis), puis `range5.py` (index donnees5.js + docs/trajets/vitesse-<route>.js,
  compressés, copiés par pages.yml), puis `vitesse/page/assemble.py` et les scripts du menu.
- Un trajet partagé ne se rejoue à l'identique que dans l'ordre de la mesure, dans un seul processus par lot : le solveur du volant (cvxpy, `_QP`)
  est gardé d'un trajet à l'autre. Rejouées seules, 67, 68 et 69 donnaient d'autres chiffres ; dans l'ordre, les mêmes. Corrigé ensuite :
  `solveurs_neufs()` au début de chaque trajet (solveurs du volant et du plan lent) ; `SOLVEUR_GARDE=1` rend l'ancien comportement (trace5.sh s'en sert).
- Vérifié (`verifie_ordre.py`, routes de réglage 5001 et 5002) : même trajet au bit près, seule ou après l'autre. Avec l'ancien solveur, la 5001
  donne 1 pas hors sûreté seule, 18 après la 5002 : une route isolée ne prouve rien, toujours comparer beaucoup de trajets appariés.
- Caches de cartes (`_CARTES`, `_CACHE`) rangés par id(R), adresse que Python réutilise : corrigés (comparaison à la route elle-même). Aucune mesure v5 touchée :
  les 35 trajets du conducteur seul (36–40, 46–75), rejoués chacun dans son processus, redonnent les chiffres mesurés. Idem pour la v4 (26–29, 31–35).
  Non vérifiable pour le partage v4 « a priori » : le code de la v4 a changé depuis, ses trajets partagés ne se rejouent plus à l'identique.

## Corrections du 14 décembre 2026 (défauts vus sur 100 km)

- Compteur (`vitesse4/conseil.py: violations, coupe_qui`) : la v5 ne reconnaissait aucun véhicule (deux copies de la classe Vehicule) ; un clignotant ne
  compte plus comme une voie occupée ; insertion à qui a lancé le changement. Ancien : COMPTEUR_ANCIEN=1. Carte : CARTE_ANCIENNE=1.
  Les pas hors sûreté des mesures 36–75 viennent de l'ancien compteur : à recompter.
- Système (`vitesse5/conseil.py`) : contrainte « insertion » tenue du clignotant à la fin ; départ seulement si garanti ; avance au pas vers un stop
  (CHANGE_ANCIEN=1 pour l'ancien) ; place gardée dans la mauvaise voie, changement fini, main rendue à l'arrêt sans raison (PLACE=0 sans).
- Conducteur réaliste : `vitesse5/conducteur.py` (W.Conducteur = conducteur.Conducteur).
- Essayés et laissés de côté : RAPPROCHE_V (reprises du volant, −8 %), horizons (HORIZON_V, HORIZON_L : gardés à 2,5 s et 10 s).
- Comparaison sur 48 routes neuves 910336–910383 : `donnees/corrections/`, page `corrections5.py`. Routes d'essai vues jusqu'à 910383.
- Conformité à la règle d'aide (Criticite.lean, test aideVerifiee), revue le même jour : l'avance au pas est une aide à « progrès », testée avant d'agir
  (criticités prévues, 100 niveaux) ; l'attente est un agent avec sa criticité (mêmes trajets qu'avec le minuteur) ; les changements de voie sont comptés, pas
  contraints (48 sur 134 dans la règle) ; l'aide du volant est constatée après coup (30 réelles sur 1745 demandes, 11 dans la règle). Le choix ordinaire d'un
  plan est une optimisation sous contraintes : la convergence n'en dit rien. Fichiers `<route>-regle.json` : la version finale (8 trajets sur 48 diffèrent de `place`).
- Reste : reprises en main (~550 pour 100 km), plans introuvables presque à l'arrêt dans les bouchons, main rendue en virage, recompte, mesure finale (76+ ou 1000024+).

## Des aides qui respectent la théorie (14–15 décembre 2026)

- Diagnostic : la règle d'aide échouait d'abord à cause des criticités. Une règle dure tenue avec toute sa marge affichait 0,95–0,98 (1 − jeu ÷ échelle,
  le plan roulant au plus près de TOL), contre `nul_ssi_coop`. REGLE=1 (défaut) : `manque(jeu, échelle)` = 0 si jeu ≥ 0, sinon −jeu ÷ échelle ; niveaux
  entiers (`niveau`) : molles 0–100 (sous 1 % : nulle), dures 101–200 ; test `aide(avant, apres, a=None)` = AideCritique sur ces niveaux. REGLE=0 :
  la version publiée (commit 0e6e5ab).
- Imposé avant d'agir : changements de voie (`Lent.aide_change`, plan « rester » contre « changer », agents place et droite, `molles`), l'aide au
  savoir de la v4 (`aide_savoir`), l'avance au pas, l'aide du volant (AIDE_V, freinages 0,5–3 m/s², défaut avec REGLE=1 ; le plafond non vérifié est coupé).
  L'adhérence n'est plus un agent (montrée seulement). Lean : `aideExiste`, `aideExiste_potentiel`, `aideExiste_meilleur`, `satisfaits_ne_bloquent_pas` (Tube.lean).
- Essayé et laissé : le plafond de virage (vitesse_plafond) proposé comme aide vérifiée : plus bas que le plan 34 fois sur 225 demandes, jamais accepté.
- Simulateur corrigé (pour toutes les versions) : conducteur à cheval sur deux voies qui se croyait dans la voisine (BLOCAGE_ANCIEN=1), conducteur
  qui renonce à se placer après 10 s arrêté hors de la voie de son tournant (RENONCE), son choix de voie v5 enfin appelé par `decide`, panne qui
  n'apparaît plus sous les roues de l'égo (PANNE_ANCIENNE=1, `vitesse5/monde.py: _entrees`). Reste à voir : route 910293, 27 changements du conducteur à l'arrêt.
- Faux départ : la mesure lancée trop tôt a été arrêtée ; 910384–910387 comptent comme vues. Essai sur 910288–910335 : plus d'accidents
  (6 contre 1) ; deux autres tirages du conducteur (TIRAGE, graine [route, tirage]) : 4 contre 8 → le hasard des regards.
- Mesure unique, 48 routes neuves 910388–910435 (`donnees/corrections/<route>-{publiee,theorie}.json`) : fautes du système 5 → 1 (p 0,22),
  hors sûreté système 23 → 8 (p 0,06), changements du système 135 → 99 (p 0,02), accidents 2 → 5 (4 conducteur seul), reprises 1077 → 1035
  (~514 pour 100 km), aides du volant jouées 73 sur 1185. Page : section `theorie()` de corrections5.py, trajets 910388–910397.
- Routes vues jusqu'à 910435. Reste : reprises en main ; aide du volant qui ne trouve presque jamais de freinage garanti ; recompte 36–75 ; mesure finale.
