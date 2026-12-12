# MIMICo, étape 1 : rejouer les simulations proie-prédateur aux agents contexte

Protocole écrit le 2026-12-12, **avant toute mesure**. L'utilisateur a validé le plan (« on lance arbre, banc et
simulation agents »).

## 1. But

Le projet MIMICo explore des simulations multi-agents avec la chaîne : plan d'expériences, puis substitut, puis
explication après coup (SHAP, PDP, Sobol). L'article proie-prédateur (arXiv 2604.03350, dépôt
`ANR-MIMICO/MABS2026_Preys_Predators`) en est l'exemple le plus récent.

On veut savoir ce que l'auto-organisation des agents contexte apporte à l'**explicabilité** sur ce même cas. La
précision n'est qu'un garde-fou : il faut que le modèle soit assez juste pour que ses explications aient un sens.

Les limites que l'article écrit lui-même sont nos questions :

1. **Les explications décrivent le substitut, pas le simulateur.** Les règles des agents sont-elles vérifiables
   directement sur des simulations qu'ils n'ont pas vues ?
2. **Il faut caractériser automatiquement l'espace des comportements.** L'organisation retrouve-t-elle seule les
   régimes et les seuils (PH ≈ 15 %, BG entre 10 et 15, effet de piège métabolique BG × Gr) ?
3. **L'incertitude est ajoutée après coup** (schéma conforme à deux forêts). Celle des agents, qui vient de
   l'organisation, est-elle calibrée sur le simulateur ?
4. **La chaîne a deux étapes** (criblage sur v1, resserrement des plages, puis v2). Une seule passe en ligne sur v1
   indique-t-elle le même resserrement ?

L'apprentissage actif (étape 3 du plan : choisir les simulations à lancer avec NetLogo) et la dynamique au cours
d'une simulation (porte B : les séries de 1 000 pas sont dans le dépôt) viendront après.

## 2. Données

- **v1 :** 650 configurations par hypercube latin sur 13 paramètres, 5 graines, soit 3 250 simulations. Plages
  larges. Régimes : 60 % extinction des proies, 27 % proies seules, 13 % coexistence. Plafond 95,3 % (mode par
  configuration).
- **v2 :** 650 configurations sur les plages resserrées (PH ∈ [0, 30], BH ∈ [0, 20], BG ∈ [5, 20]), 20 graines,
  soit 13 000 simulations. Régimes : 16 %, 26 % et 58 %. Plafond 89,6 %.
- **Régime** (`data_treatment.py` du dépôt) : 0 si plus de proies au pas 999, 1 si proies sans prédateurs, 2 si
  coexistence. Le paramètre `PT` des fichiers est le `PH` de l'article.
- **Entrées :** les 13 paramètres, ramenés à [0, 1] par les bornes du plan (et non par les données).

## 3. Cible

- **Cible principale :** l'indicateur de coexistence (régime 2) de chaque simulation. La prédiction est donc une
  probabilité de coexistence, la même quantité que celle sur laquelle l'article calcule ses indices de Sobol.
- **Cible secondaire :** le codage ordinal de l'article (0 ; 0,5 ; 1), pour comparer la justesse à trois classes.

## 4. Découpage et graines

- **v1 sert à la conception.** On peut la regarder librement (réglages de départ, mise au point des outils).
  Elle sert aussi à la question 4, où l'on ne mesure qu'une chose : l'endroit des premières coupes.
- **v2 :** les configurations (et non les simulations) sont réparties en 10 plis groupés et stratifiés, avec la
  graine de découpage 0. Toutes les simulations d'une configuration sont dans le même pli.
  - **Plis 0 et 1 : réglage.** On apprend sur 8 plis et on évalue sur l'un des deux.
  - **Plis 2 à 9 : test.** Une seule mesure, en validation croisée : pour chaque pli de test, on apprend sur les 9
    autres. Tout est rapporté.
- **Ordre du flux :** les simulations d'apprentissage sont présentées dans un ordre aléatoire, les répliques d'une
  configuration dispersées. Ordres 0 et 1 au réglage, ordres 100 à 104 au test.

## 5. Méthodes

| Méthode | Ce qu'elle est | Explication |
|---|---|---|
| **ctx** | ctxlearn, zone fixe, sensibilités apprises, source = régression logistique en ligne | intrinsèque : zones, sensibilités, arbre de règles (X5) avec incertitude |
| **ctx-meca** | ctx + coupure aux frontières cachées (boundary_split 0,05) | idem |
| **MLP** | celui de l'article : 2 × 128, ReLU, alpha 0,01, adam, max_iter 5 000, entrées min-max | Sobol (SALib, N = 32 768 comme le dépôt), PDP et ICE, KernelSHAP |
| **RF** | forêt aléatoire (base du schéma conforme de l'article) | importance, SHAP par arbre |
| **CART** | arbre de régression de l'article, 6 feuilles | intrinsèque : ses feuilles |
| **GP** | GP à longueurs ARD (sklearn), 2 000 points tirés | longueurs, KernelSHAP |

`ctx-meca` n'utilise pas la mise en sommeil : les données sont rejouées sans ordre temporel, il n'y a pas de régime
qui revient.

**Grilles de réglage, de même taille à un facteur 2 près, critère = perte logarithmique sur les plis 0 et 1 :**

- ctx et ctx-meca : length_scale ∈ {0,1 ; 0,2 ; 0,4}, radius ∈ {0,3 ; 0,6}, memory ∈ {200, 400}, noise 0,01,
  tau 3 ;
- MLP : alpha ∈ {0,001 ; 0,01 ; 0,1}, avec ou sans arrêt précoce (le réglage de l'article est dans la grille) ;
- RF : profondeur ∈ {aucune limite, 10}, feuilles minimales ∈ {1, 5, 20} ;
- CART : 6 feuilles (article), sans réglage ;
- GP : sans réglage (vraisemblance marginale).

## 6. Mesures

**M1, précision (garde-fou) :** perte logarithmique, score de Brier, et justesse à trois classes contre le régime
observé de chaque simulation de test. Références : MLP de l'article 80,1 %, plafond 89,6 %.

**M2, régimes et seuils retrouvés.** La vérité n'est pas analytique. On la construit à partir des seules données de
test :

- **Seuil de PH :** estimé par une régression logistique segmentée de la coexistence en fonction de PH, sur les
  configurations de test, séparément pour BG haut et BG bas (coupure à la médiane de BG).
- **Piège métabolique :** dans les données de test, l'effet de Gr sur la coexistence est-il nul pour BG bas et
  fort pour BG haut ? On le mesure par la pente logistique de Gr dans chaque moitié.
- **Ce qu'on juge :** pour X5, la position des coupes sur PH, BG et Gr, et si l'arbre coupe Gr sous la condition BG
  haut. Pour le MLP, les seuils lus sur ses PDP et ICE (méthode de l'article). Pour CART, ses coupes.

**M3, règles vérifiables sur le simulateur.** C'est la mesure principale.

- Pour chaque feuille de X5 et de CART, on compare la probabilité de coexistence que la feuille annonce à la
  fréquence observée dans les simulations de test qui tombent dans la feuille.
- On rapporte l'écart absolu moyen, pondéré par la part de simulations.
- On rapporte aussi la justesse des entrées listées par chaque feuille de X5 : une entrée annoncée influente l'est-
  elle vraiment sur les données de test de la feuille ? On le mesure par l'information mutuelle entre l'entrée et la
  coexistence, et par l'AUC des pertinences annoncées contre cette information mutuelle, binarisée à sa médiane.

**M4, calibration de l'incertitude.**

- **Par feuille :** Spearman entre l'incertitude annoncée (1 − confiance, et l'erreur estimée) et l'écart
  observé de M3.
- **Par point :** même calcul avec l'incertitude des agents au point. Pour le schéma de l'article (deux forêts), on
  prend σ_total.
- **Contre la stochasticité :** corrélation entre l'incertitude annoncée par configuration et la variance observée
  entre les 20 répliques (p(1 − p)).

**M5, importance et interactions.** La vérité n'est pas connue, on rapporte donc des accords et non des justesses :

- NDCG entre l'importance globale des agents (pertinences pondérées par la part de points), les indices de Sobol
  totaux du MLP et l'importance de la RF ;
- paires d'entrées que les zones séparent ensemble, contre les indices de Sobol d'ordre 2 de l'article.

**M6, coût et efficacité :** temps d'apprentissage et d'explication. Courbe de M1 et de M3 en fonction du nombre de
simulations vues : 500, 1 000, 2 000, 5 000 et toutes. Le MLP est réappris à chaque budget.

**M7, question 4 (v1, conception) :** les premières coupes de X5 appris en une passe sur v1, contre l'arbre de
l'article (PH ≈ 31 %, puis BH > 18 %, BG < 4) et le resserrement retenu (PH < 30, BH < 20, BG > 5).

## 7. Hypothèses

Jugées sur les plis de test, à l'erreur type près sur les 8 plis × 5 ordres.

| Code | Hypothèse | Ce qui la réfuterait |
|---|---|---|
| HM1 | X5 coupe PH à moins de 3 points du seuil estimé sur les données de test, et coupe Gr sous la condition BG haut | coupe à plus de 3 points, ou pas de coupe Gr conditionnée par BG |
| HM2 | Les feuilles de X5 sont vérifiables : écart moyen annoncé/observé ≤ 0,10, et pas pire que CART à nombre de feuilles égal | écart > 0,10 ou pire que CART |
| HM3 | L'incertitude de X5 est calibrée : Spearman (incertitude, écart observé) > 0,5 par feuille | ≤ 0,5 |
| HM4 | La précision de ctx est à moins de 3 points de justesse du MLP | écart > 3 points |

Rien n'est supposé sur M5 ni sur M6. On s'attend à une précision un peu inférieure au MLP (13 entrées : les agents
contexte sont médiocres comme approximateurs dès 8 entrées, voir le bilan SARCOS et UCI). On le rapporte quoi qu'il
arrive.

## 8. Code

- `donnees.py` : lecture des deux jeux, normalisation, plis, ordres de flux.
- `rejeu.py` : réglage et mesure.
- Données : le dépôt cloné dans le scratchpad. Il n'est pas versionné ici (dépôt public, licence BSD-3).
