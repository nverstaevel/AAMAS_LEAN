# Banc « vie longue » : protocole (projet, à valider avant toute mesure)

Rédigé le 2026-12-11. Rien n'a été lancé. Ce document fixe **avant** la mesure ce qu'on mesure, contre quoi, sur
quelles graines, et ce qui compterait comme un échec. Toute modification après la première mesure sera datée et justifiée
ici.

## 1. Ce que le banc doit juger

Les agents contexte ne sont pas d'abord conçus pour approximer. Ils servent à **comprendre et contrôler** un système
complexe :

- les données sont nombreuses et arrivent en ligne, pendant toute la vie du système ;
- les régimes changent et peuvent revenir ;
- on n'a pas d'a priori sur la dynamique.

Le banc juge donc d'abord **ce que l'organisation des agents apprend du système** : zones, sensibilités et
criticités. Il le compare à une vérité connue. La précision et le coût forment un second volet, demandé par les
relecteurs. Il est mesuré avec le même sérieux, mais il ne fonde pas la conclusion principale.

Pour que l'organisation puisse être jugée, il faut connaître la vérité (régimes, entrées pertinentes, instants de
changement). Les systèmes sont donc **simulés**. Un jeu réel peut s'ajouter plus tard, mais seulement pour le volet
précision.

## 2. Systèmes

Chaque système produit un flux de \(T\) pas \((x_t, y_t)\). La vérité enregistrée pour chaque pas comprend :

- le régime actif \(r_t\) ;
- l'ensemble \(E_r\) des entrées dont dépend la sortie dans ce régime ;
- les instants de changement.

### S1, régimes qui reviennent

C'est la propriété centrale, absente de nos bancs actuels.

- **Entrées :** \(d = 6\).
- **Régimes :** 4, chacun dépendant de 2 entrées différentes.
- **Deux causes de changement de régime :**
  - l'espace : deux régimes séparés par une frontière alignée sur un axe, et deux séparés par une frontière
    **oblique** (notre point faible connu, inclus volontairement) ;
  - le temps : un mode caché bascule entre phases A, B, A, C, A, B, etc. Chaque phase revient plusieurs fois.
- **Longueur :** \(T = 10^6\) pas. Une phase dure entre \(2\cdot10^4\) et \(10^5\) pas.

### S2, dérive locale dans un monde stable

- **Entrées :** \(d = 4\).
- **Dérive :** une seule région (20 % du volume) dérive lentement, puis brusquement. Le reste ne change pas.
- **Question posée :** l'organisation ne se modifie-t-elle que là où le monde change ?

### S3, boucle fermée

- **Système :** le quadrotor 2D du cycle « commande apprise », avec les perturbations natives du banc (vent, charge).
- **Modèle et commande :** les agents modélisent la dynamique, et la commande (MPC) utilise leur modèle.
- **Données :** elles ne sont pas i.i.d., puisque le contrôleur choisit où elles tombent.
- **Vérité :** les zones de vent et les instants de changement de charge, connus du simulateur.

## 3. Mesures de l'organisation (volet principal)

Chaque mesure est calculée sur les graines de test, avec des définitions fixées ici.

| Code | Question | Mesure |
|---|---|---|
| O1 | Les zones retrouvent-elles les régimes ? | indice de Rand ajusté (ARI) entre « agent qui répond » et régime vrai, sur une grille d'évaluation, toutes les \(10^4\) pas |
| O2 | Les sensibilités désignent-elles les bonnes entrées ? | pour chaque agent utile : AUC du classement des \(1/\ell_{a,j}\) contre \(E_{r(a)}\), avec \(r(a)\) le régime majoritaire dans sa mémoire |
| O3 | La criticité détecte-t-elle les changements ? | délai entre un changement vrai et le pic de criticité dans la région touchée ; fausses alarmes par \(10^5\) pas hors changement |
| O4 | Un régime qui revient est-il reconnu ? | sur les 2 000 premiers pas d'un retour : part des prédictions faites par des agents nés avant ce retour, et erreur de ces pas comparée à celle du premier passage |
| O5 | L'organisation est-elle stable quand le monde l'est ? | créations, destructions, rétractations et extensions par \(10^4\) pas, dans les zones qui ne changent pas (S2) |
| O6 | L'agent sait-il où il est compétent ? | erreur quand les agents répondent, erreur quand ils passent la main à la source ; corrélation de rang entre criticité et erreur à venir |
| O7 | L'organisation est-elle compacte ? | nombre d'agents utiles rapporté au nombre de régimes ; part du volume couverte |

La mesure O1 reste exigeante pour la frontière oblique : on rapportera séparément les régimes à frontière alignée et
ceux à frontière oblique.

## 4. Volet relecteurs : précision et coût

- **Précision :** RMSE préquentielle globale, et RMSE dans les fenêtres qui suivent chaque changement et chaque retour.
- **Coût :** temps par pas (médiane et 99e centile) et mémoire.
- **Budget commun :** tous les modèles en ligne ont le même nombre de points stockés, \(B = 20\,000\), et un temps
  par pas plafonné.

## 5. Concurrents

Les concurrents sont choisis pour le même cadre (en ligne, non stationnaire), et, autant que possible, parmi ceux qui
produisent eux aussi une organisation lisible. Ainsi, le volet principal compare les agents à d'autres organisations
mesurées de la même façon, et pas seulement à des modèles opaques.

| Concurrent | Lisible ? | Pourquoi l'inclure |
|---|---|---|
| GP sur fenêtre glissante, au budget \(B\), ARD | non | meilleur concurrent sur nos bancs de dérive |
| GP parcimonieux en flux (SVGP en ligne, ou SOGP de Csató–Opper) | non | référence GP en ligne |
| GP locaux en ligne (Nguyen-Tuong et al., 2009) | oui (centres) | le plus proche des agents |
| LWPR (Vijayakumar et al., 2005) | oui (champs récepteurs + projections) | partition et pertinence des entrées |
| Arbre de Hoeffding adaptatif (river, ADWIN) | oui (feuilles) | partition interprétable avec détection de dérive |
| BOCPD sur résidus d'un GP global | oui (instants de changement) | référence pour O3 seulement |
| ctxlearn, `zone_follows=False` | oui | la variante retenue par la campagne de sensibilité |

Pour chaque concurrent lisible, on définit avant la mesure comment calculer O1 à O7 : feuilles, centres ou champs
récepteurs jouent le rôle des zones. Une mesure qu'on ne sait pas définir pour un concurrent sera notée « sans objet »,
jamais mise à zéro.

## 5 bis. Explicabilité intrinsèque contre explicabilité post hoc

**La question.** Les agents donnent une explication **intrinsèque** : leur organisation (zones, sensibilités,
criticités) *est* le modèle. La pratique courante est différente : on apprend une boîte noire, puis on l'explique
**après coup** avec SHAP ou LIME. Laquelle des deux dit le plus juste sur le système, à quel coût, et avec quelle
stabilité ?

**Les explications comparées.** Toutes sont évaluées sur les mêmes points, aux mêmes instants (toutes les
\(10^4\) pas), contre la même vérité.

| Code | Explication | Modèle expliqué |
|---|---|---|
| X0 | organisation des agents (zones, \(1/\ell_{a,j}\)) | ctxlearn |
| X1 | KernelSHAP | GP sur fenêtre (la meilleure boîte noire de nos bancs de dérive) |
| X2 | LIME (tabulaire) | GP sur fenêtre |
| X3 | SHAP | ctxlearn lui-même : un contrôle, pour voir si SHAP retrouve ce que les agents disent d'eux-mêmes |
| X4 | TreeSHAP | arbre de Hoeffding adaptatif : une explication post hoc exacte et bon marché |

**Comment on passe d'une attribution locale aux mêmes questions que O1 et O2.**
- **Entrées pertinentes (comme O2) :** pour chaque régime vrai \(r\), on calcule la moyenne des
  \(|\phi_j(x)|\) sur les points de ce régime. Puis on mesure l'AUC du classement obtenu contre \(E_r\).
- **Régimes (comme O1) :** les vecteurs d'attribution \(\phi(x)\) sont regroupés par k-means, avec \(k\) choisi par
  silhouette et non égal au nombre vrai de régimes. On mesure ensuite l'ARI de ces groupes contre les régimes vrais.
  C'est la procédure qu'un analyste suivrait faute de mieux, et elle est fixée ici, avant la mesure.

**Les mesures propres à cette comparaison.**

| Code | Question | Mesure |
|---|---|---|
| E1 | Justesse envers le système | AUC (O2) et ARI (O1) de chaque explication, contre la vérité |
| E2 | Fidélité au modèle expliqué | X0 est exacte par construction. Pour X1 et X2 : erreur du modèle de substitution local (LIME), ou écart de la somme des \(\phi\) à la prédiction (SHAP) |
| E3 | Stabilité | écart des attributions entre deux points voisins du même régime, et entre graines |
| E4 | Suivi dans le temps | délai entre un changement vrai et le moment où l'explication l'intègre, l'explication post hoc étant recalculée toutes les \(10^4\) pas |
| E5 | Coût | temps de calcul de l'explication, par point et par carte complète, rapporté au temps d'apprentissage |
| E6 | Ce qu'on ne peut pas dire | ce que chaque explication donne ou non : la région de validité, la confiance (criticité), les instants de changement. Ce point est qualitatif, mais rapporté pour chaque méthode |

**Les pièges connus, déclarés d'avance.**
- SHAP attribue mal quand les entrées sont corrélées. Les entrées de S1 sont indépendantes ; S3, en boucle fermée, ne
  l'est pas, et on le dira.
- LIME est instable d'un tirage à l'autre. On prendra 5 tirages par point et on rapportera leur dispersion.
- Une explication post hoc explique **le modèle**, pas le système. Si le modèle se trompe, elle se trompe aussi.
- Il en va de même pour les agents. C'est pourquoi on mesure E1 contre la vérité, pas contre le modèle.

**Hypothèse ajoutée.**

| Code | Hypothèse | Ce qui la réfuterait |
|---|---|---|
| H8 | Pour les régimes à frontière alignée, X0 est au moins aussi juste (E1) que X1 et X2, à un coût (E5) au moins 10 fois plus faible, et l'intègre plus tôt (E4) après un changement | SHAP ou LIME sur le GP-fenêtre plus justes, ou X0 pas moins coûteuse |

## 6. Graines et réglages

- **Conception et mise au point :** graines 0 à 4. On peut les regarder librement.
- **Réglage :** graines 10 à 14. Chaque méthode a une grille fixée ici avant de commencer, de même taille à un facteur 2
  près. Le critère est la RMSE préquentielle, pour ne pas régler sur les mesures d'organisation qu'on veut juger.
- **Test :** graines 100 à 109, réservées. Une seule mesure, et tout est rapporté.

## 7. Hypothèses déclarées

Chaque hypothèse est jugée à l'erreur type près, sur les 10 graines de test.

| Code | Hypothèse | Ce qui la réfuterait |
|---|---|---|
| H1 | Au retour d'un régime (S1), les agents retrouvent leur erreur du premier passage plus vite que le GP sur fenêtre | récupération pas meilleure que celle de la fenêtre |
| H2 | ARI(agents) ≥ ARI des autres organisations lisibles, pour les régimes à frontière alignée | un concurrent lisible meilleur |
| H3 | AUC des sensibilités ≥ 0,9 pour les agents de régimes à frontière alignée | AUC < 0,9 |
| H4 | La criticité détecte un changement aussi tôt que BOCPD, avec autant ou moins de fausses alarmes | délai ou fausses alarmes nettement pires |
| H5 | En S2, l'organisation ne bouge presque pas hors de la région qui dérive | activité hors région comparable à celle dans la région |
| H6 | L'erreur quand les agents répondent est plus basse que quand ils passent la main (O6) | pas de différence |
| H7 | En S3, la MPC sur le modèle des agents a un coût et des sorties de limite comparables à la MPC sur le GP-fenêtre | nettement pire |

Le volet précision ne porte pas d'hypothèse : on le rapporte tel quel.

On s'attend à ce que les frontières obliques restent mal isolées. On le mesure et on l'écrit quoi qu'il arrive.

## 8. Ce que le banc produit pour « comprendre »

En plus des chiffres, chaque passage de test produit une **carte de l'organisation**, au début, au milieu et à la fin
du flux. Elle donne, pour chaque agent :

- sa zone ;
- ses entrées pertinentes, c'est-à-dire ses \(\ell_{a,j}\) les plus courts ;
- sa criticité ;
- la frise des changements détectés, superposée aux changements vrais.

C'est l'objet qu'on montrerait à un expert du système. La question qualitative à lui poser : « retrouve-t-on la
structure du système ? ».

## 9 bis. Décisions prises le 2026-12-11 (avant toute mesure de test)

L'utilisateur a validé le protocole et demandé de tout mettre en place. Choix et écarts au plan, tous faits avant de
regarder une graine de réglage ou de test :

- **S1 :** les fonctions sont celles de `systemes.py` (8 régimes, niveaux par cellule, bruit 0,1), sur
  \(T = 10^6\) pas.
- **S2 :** \(T = 2\cdot10^5\) pas.
- **S3 :** il viendra dans un second temps, après la mesure de S1 et S2. Le quadrotor a sa propre infrastructure
  (cycle « commande apprise ») et coûte cher. Faire d'abord S1 et S2 évite de retarder tout le banc.
- **Budget :** \(B = 20\,000\) points.
  - ctxlearn : capacité \(B/\)`memory` agents (100 agents de 200 points).
  - GP sur fenêtre : \(W = B\).
  - GP locaux : 100 modèles de 200 points.

  Le temps par pas est mesuré, sans plafond imposé.
- **LWPR est retiré :** il n'existe pas d'implémentation maintenue en Python, et en écrire une nous-mêmes risquerait
  d'en faire un concurrent affaibli.
- **X4 change :** TreeSHAP n'accepte pas les arbres de river. X4 devient l'explication **intrinsèque** de l'arbre,
  c'est-à-dire ses feuilles et les poids du modèle linéaire de chaque feuille. Elle est mesurée par O1 et O2, comme
  les agents.
- **O1 gagne une mesure :** l'**homogénéité** (chaque zone dans un seul régime) s'ajoute à l'ARI. L'ARI pénalise une
  partition plus fine que la vérité, alors que pour comprendre un système, des zones plus fines mais pures restent
  justes. Les deux sont rapportées.
- **Alarme d'O3 pour les agents :** le seuil « criticité > 1 » essayé sur une graine de conception ne détecte rien.
  La source (un modèle linéaire récursif) est si mauvaise que les agents la battent encore après un changement.

  La règle retenue ne lit que l'organisation. Dans une région, il y a alarme si l'erreur médiane des agents qui la
  touchent a plus que doublé en 10 instantanés (5 000 pas), ou si au moins 2 agents y naissent entre deux instantanés.
  Les seuils seront ajustés sur les graines de conception 0 à 4 seulement, puis figés.
- **Explications :**
  - les cartes sont faites tous les \(10^5\) pas, et 2 000 puis 10 000 pas après chaque changement ;
  - chaque carte porte sur 200 points ;
  - le fond est fait de 20 centres k-means des 2 000 derniers exemples ;
  - KernelSHAP utilise 500 tirages, LIME 1 000 ;
  - l'instabilité de LIME est mesurée sur 50 points, avec 5 tirages par point.
- **E1 reçoit une seconde vérité, pour être juste envers SHAP.**
  - **Ce qu'a montré la graine de conception :** SHAP attribue beaucoup aux entrées qui **choisissent** le régime
    (x₀ et x₃, ou x₀, x₄ et x₅). C'est normal : remplacer x₀ par une valeur de fond fait changer de régime. Juger
    SHAP seulement sur les entrées pertinentes *à l'intérieur* du régime le désavantagerait.
  - **Deux mesures sont donc rapportées :**
    - `E1_auc_alignes` et `E1_auc_obliques` : mécanisme local seul ;
    - `E1_auc_complet` : entrées du régime **et** entrées de ses frontières.
  - **Côté agents,** l'explication X0 (1/ℓ) ne décrit que le mécanisme local. La sélection du régime est portée par
    les zones et mesurée par O1. On le dira tel quel, sans fabriquer après coup une attribution des agents qui
    mélangerait les deux.
- **Défaut corrigé le 2026-12-12 : la source divergeait.**
  - **Le défaut :** la source linéaire récursive (moindres carrés récursifs avec oubli λ = 0,999) divergeait vers
    2·10⁴ pas, avec des prédictions jusqu'à 10⁶. Les erreurs d'arrondi rendaient P non symétrique, puis indéfinie,
    et l'oubli amplifiait l'écart.
  - **La correction :** P est symétrisée à chaque pas, dans `ctxlearn.sources.RecursiveLinear` et dans
    `../derive/derive.py`.
  - **Le banc vie longue n'est pas touché :** aucune de ses mesures n'avait été faite.
  - **La campagne de dérive l'est** (`../sensibilite`, agents ctx, ctx-sens et ctx-sens-fixe, et l'ancien
    agents_noyau) : leur source avait divergé, ce qui fausse la criticité, l'utilité des agents et la destruction.
    La comparaison entre sens et fixe reste à armes égales, puisque les deux avaient le même défaut. En revanche, la
    comparaison des agents avec le GP-fenêtre et le modèle linéaire seul (réglé à λ = 1, qui ne diverge pas) est à
    refaire.
- **Deux mécanismes ajoutés le 2026-12-12, après lecture de l'organisation par les outils** (`ctxlearn.inspect`), et
  avant toute mesure de test. Ils sont dans le moteur Rust de ctxlearn, désactivés par défaut.
  - **Les deux défauts vus par les outils :**
    - des zones chevauchent une frontière, et le GP absorbe le saut par une échelle courte sur l'entrée qui choisit
      le régime ;
    - un changement de régime est réappris sur place, sans trace dans l'organisation et sans réveil au retour du
      régime.
  - **Découpe sur frontière cachée** (`boundary_split`) :
    - quand : après chaque réglage des sensibilités ;
    - criticité : gain de vraisemblance marginale par exemple de deux modèles coupés le long d'une entrée, contre un
      seul. Seules les entrées dont la zone fait au moins trois échelles sont candidates. Les coupes sont tentées
      aux quantiles 20, 35, 50, 65 et 80 %, et chaque moitié repart de l'échelle de départ sur cette entrée ;
    - action : au-delà du seuil, l'agent se scinde, mais seulement dans une place libre.
  - **Mise en sommeil** (`dormancy`) :
    - criticité de conflit : moyenne glissante (taux 0,02) des échecs, mesurés par rapport à la compétence passée
      (l'erreur sur les exemples acceptés) ;
    - quand le conflit monte (au-dessus de 0,15) : l'agent ne se rétracte plus et n'apprend plus ;
    - au-dessus de 0,3 : il s'endort. Il garde sa mémoire, reprend comme zone la boîte englobante de cette mémoire, et
      un nouvel agent naît ;
    - pendant le sommeil : il écoute sa zone et se réveille sous 0,1 ;
    - quand la mémoire est pleine, les places sont reprises d'abord aux agents endormis depuis le plus longtemps.
  - **Réglage sur les graines de conception 1 et 2 seulement** (`sonde.py`, `sondes/`, S1 sur \(2\cdot10^5\) pas) :
    - seuils de découpe essayés : 0,05, 0,1 et 0,2 ;
    - retenus : **découpe à 0,05, avec mise en sommeil** ;
    - par rapport à la version classique :
      - homogénéité des zones alignées : 0,77 et 0,70 → 0,97 et 0,97 ;
      - zones obliques : 0,41 et 0,28 → 0,64 et 0,58 ;
      - pertinence donnée aux entrées qui choisissent le régime : 0,38 et 0,49 → 0,14 et 0,23 ;
      - réveils au retour d'un régime : 0 → 15 et 17 ;
      - RMSE : 0,46 → 0,32 et 0,34 ;
      - temps : × 1,4 environ.
    - deux limites restent :
      - avec la découpe seule, les zones obliques étaient plus pures (0,76 et 0,73) : les agents endormis prennent
        des places ;
      - les 100 places sont toujours remplies.
- **Écart au plan, décidé avec l'utilisateur le 2026-12-12, avant toute mesure de test : une variante mesurée de
  plus.**
  - **La variante `ctx-meca`** est `ctx` avec les deux mécanismes, la découpe à 0,05 et la mise en sommeil. Elle est
    réglée sur les mêmes grilles et mesurée sur les mêmes graines que `ctx`. Les deux variantes sont rapportées côte
    à côte.
  - **Pour la détection (O3) de cette variante,** l'alarme d'organisation compte aussi les agents qui s'endorment
    dans la région (au moins 1). Ce seuil sera ajusté avec les autres, sur les graines de conception 0 à 4.
- **Ajout décidé avec l'utilisateur le 2026-12-12, avant toute mesure de test : l'arbre de règles (X5).**
  - **Ce qu'est X5 :** `ctxlearn.inspect.distill_tree`.
    - Chaque point est étiqueté par la famille de l'agent qui y répond (profil de sensibilité et niveau), et pondéré
      par la confiance de cet agent.
    - On ajuste un arbre de classification sur ces points.
    - Chaque feuille porte une règle (chemin et entrées dont dépend la sortie) et une incertitude (confiance,
      erreur, pureté, part de la source).
  - **Quand :** aux instants des cartes d'explication, sur les 2 000 dernières entrées, pour `ctx` et `ctx-meca`.
  - **Taille de l'arbre :** 8 feuilles, fixé avant mesure (8 = nombre de régimes de S1, 2 à 4 actifs à la fois).
    Une courbe de 3 à 24 feuilles est aussi rapportée.
  - **Concurrents, à nombre de feuilles égal, sur les mêmes points :**
    - **T1 :** CART en régression sur (x, y) ;
    - **T2 :** arbre à modèles locaux, c'est-à-dire CART puis une régression linéaire par feuille, dont les
      coefficients donnent les entrées de chaque feuille ;
    - **T3 :** arbre distillé de SHAP, c'est-à-dire un arbre de classification ajusté sur les groupes k-means
      (k = 8) de |SHAP| normalisé du GP-fenêtre.
  - **Mesures :**
    - **R1, justesse du découpage :** ARI et homogénéité des feuilles contre les régimes vrais.
    - **R2, justesse des règles :** pour chaque feuille, l'AUC des entrées listées (pertinence de la feuille)
      contre les entrées du régime majoritaire de la feuille. On la moyenne, pondérée par la part de points.
    - **R3, calibration de l'incertitude :** sur les mêmes points, on calcule l'erreur vraie de chaque feuille,
      c'est-à-dire la RMSE de la prédiction du modèle contre f sans bruit. On rapporte la corrélation de Spearman
      entre (1 − confiance) et cette erreur, sur toutes les feuilles de toutes les cartes. On rapporte aussi la
      même corrélation entre (1 − pureté) et (1 − part du régime majoritaire). Seul X5 a une incertitude ; T1 à T3
      n'ont pas de R3.
    - **R3b, ajouté après l'essai sur la graine de conception 0, avant toute mesure de test :** la confiance est
      relative à la source (1 − √(err / err de la source)). Une feuille où la source est très mauvaise peut donc être
      « confiante » malgré une erreur absolue forte. Sur cet essai, la corrélation par carte était proche de 0, voire
      négative. On rapporte donc aussi la corrélation de Spearman entre l'erreur estimée de la feuille (√err des agents,
      dans l'unité de la sortie) et son erreur vraie. H10 porte sur les deux, et on dira laquelle tient.
    - **Coût :** temps de construction de l'arbre.
  - **Hypothèses :**
    - **H9 :** X5 a un R1 et un R2 supérieurs à T1 et T2.
    - **H10 :** la confiance de X5 est calibrée, avec un Spearman (1 − confiance, erreur vraie) > 0,5.
    - Rien n'est supposé sur T3.
- **Calibrage des alarmes (O3), règle fixée le 2026-12-12 avant de lancer les passages de conception.**
  - **Passages :** S1 (10⁶ pas) et S2 (2·10⁵ pas), graines de conception 0 à 4, pour `ctx`, `ctx-meca` et `gp-fenetre`.
    Réglages de conception (memory 200, radius 0,5, length_scale 0,3, noise 0,01, tau 3) et GP-fenêtre par défaut.
  - **Signaux bruts :** `CALIB=dossier` fait écrire par `banc.py` le signal par région pour les reculs 5, 10 et 20,
    ainsi que les résidus du GP-fenêtre. Les seuils sont ensuite balayés hors ligne (`calib.py`).
  - **Grilles :**
    - agents : recul ∈ {5, 10, 20}, rapport ∈ {1,5 ; 2 ; 3}, naissances ∈ {1, 2, 3, 5}, et pour `ctx-meca`
      sommeils ∈ {1, 2, 3, aucun} ;
    - BOCPD : LAMBDA ∈ {5 000 ; 20 000 ; 100 000}, COURT ∈ {10, 20, 50}, LONG ∈ {100, 200, 500}.
  - **Critère, le même pour toutes les méthodes :** sur les 10 passages (2 systèmes × 5 graines), on garde les
    réglages qui ont au plus 2 fausses alarmes par 10⁵ pas. Parmi eux, on prend le meilleur taux de détection.
    À 0,05 près, on départage par le délai médian le plus court. Si aucun réglage ne tient sous 2 fausses alarmes, on
    prend celui qui en a le moins. Les seuils sont choisis séparément pour `ctx` et `ctx-meca`, puis figés pour le
    réglage et le test.
- **Seuils figés le 2026-12-12 par `calib.py`** (graines de conception, `calib/choix.json`) ; ils ne bougent plus :

  | méthode | réglage retenu | détection | délai médian | fausses alarmes / 10⁵ pas |
  |---|---|---|---|---|
  | `ctx` | recul 10, rapport > 2, naissances ≥ 5 | 0,91 | 428 pas | 0,71 |
  | `ctx-meca` | recul 5, rapport > 2, naissances ≥ 5, sommeils ≥ 3 | 0,46 | 450 pas | 0,38 |
  | BOCPD | LAMBDA 100 000, COURT 10, LONG 500 | 0,92 | 1 169 pas | 28,5 (aucun réglage sous 2) |

  - **Ce qu'on voit déjà en conception :**
    - les fausses alarmes du BOCPD viennent surtout de S2, avec environ 100 par 10⁵ pas : les résidus du GP-fenêtre
      sautent à chaque réapprentissage. Sur S1, il en a 3 à 5 ;
    - `ctx-meca` détecte deux fois moins que `ctx` sur S1, avec 0,38 à 0,53 contre 0,88 à 1. Un agent en conflit
      s'endort au lieu de voir son erreur monter, si bien que le rapport d'erreur, le meilleur signal de `ctx`,
      s'éteint. Un seuil bas sur les endormissements donnerait trop de fausses alarmes.
- **Correction de la référence BOCPD, le 2026-12-12, pendant le calibrage et avant toute mesure de test.**
  - **Le défaut :** la longueur de course était tronquée à RMAX = 600 en jetant la plus longue hypothèse. La plus
    probable retombait donc à 0 tous les 600 pas, ce qui donnait une fausse alarme périodique, même sans changement.
  - **La correction :** la plus longue course absorbe la suivante (masse et statistiques), comme dans les
    implémentations usuelles.
  - **Validation :** `calib.py` rejoue le BOCPD sur les résidus enregistrés du GP-fenêtre. Il donne les mêmes
    alarmes que `concurrents.BOCPD`, avant comme après la correction. Les résidus ne dépendent pas du BOCPD, donc
    les passages de conception restent valables.
- **Code :** `systemes.py`, `concurrents.py`, `explications.py`, `banc.py`, `outils.py` (essai des outils de lecture).
- **ctxlearn a gagné un objet `Collective`.** Il apprend par morceaux et donne entre deux morceaux un instantané de
  l'organisation : identifiant de chaque agent, zone, sensibilités, criticité, rétractations et extensions. Il est
  testé : passé par morceaux, il redonne exactement le préquentiel.

## 9. Ce qui reste à décider avant de coder (état initial ; voir 9 bis)

1. Les formes exactes des 4 régimes de S1 : quelles fonctions, quelles paires d'entrées.
2. S3 : faut-il reprendre le quadrotor 2D du cycle commande (coûteux), ou utiliser d'abord un système plus simple
   (pendule à frottement par zones) ?
3. Le budget \(B\) et le plafond de temps par pas.
4. Les implémentations des concurrents : river (arbres de Hoeffding), une LWPR existante en Python, et les GP en ligne
   à écrire. Pour l'explication post hoc : les paquets `shap` et `lime`, à installer après accord.
5. Le nombre de points expliqués par carte pour X1 et X2. KernelSHAP est cher : 500 points par carte est une
   proposition, à confirmer selon le coût mesuré sur les graines de conception.
