# Banc UCI : les agents contexte comme approximateurs (2026-12-10)

Découpes de Hernández-Lobato et Adams (20 tirages 90/10, `brut/`, non versionné). Réglage : validation = 20 % de
l'apprentissage des découpes 0–4 (grille.py, resultats/reglages.json). Mesure unique : test des 20 découpes (mesure.py).
RMSE de test, moyenne ± erreur type. Chiffres publiés : publies.py.

| Jeu (entrées) | linéaire | voisins | noyau | agents seuls | agents + noyau | meilleur publié |
|---|---|---|---|---|---|---|
| power-plant (4) | 4,61 | **3,78** | 3,86 | 4,31 | 3,88 | 4,02 (Dropout) |
| kin8nm (8) | 0,202 | 0,115 | **0,072** | 0,131 | **0,072** | 0,071 (PBP 2 couches) |
| concrete (8) | 10,31 | 8,61 | 5,37 | 7,18 | 5,37 | **5,23** (Dropout) |
| energy (8) | 3,06 | 2,25 | **0,549** | 1,63 | 0,550 | 0,676 (BP 2 couches) |
| naval (16) | 0,0059 | 0,0014 | **0,0002** | 0,0023 | **0,0002** | 0,001 (BP) |

- Agents seuls (source linéaire) : toujours mieux que le linéaire, toujours loin du noyau (×1,1 à ×11) ; au niveau des
  réseaux les plus faibles publiés (VI) sur power et concrete, en dessous de tous sur kin8nm.
- Agents qui corrigent le noyau : identiques au noyau. Ils se taisent le plus souvent (repli 42 % à 100 % du test) :
  le collectif juge qu'il ne fait pas mieux que la source, et ne la dégrade pas, mais n'apporte rien.
- Le noyau (Nyström, échelle isotrope) bat les réseaux publiés sur 4 jeux sur 5 ; plusieurs meilleurs réglages sont au bord de la
  grille (ridge le plus faible ; naval : plus petite échelle), il pourrait faire un peu mieux encore.

Verdict, cohérent avec SARCOS : les hyper-rectangles à modèles linéaires locaux sont un approximateur médiocre dès 8 entrées,
même en interpolation pure. La force des agents contexte est ailleurs : coordonner et corriger des sources selon la situation.

## Clôture : agents à noyaux locaux (agents_noyau.py, 2026-12-11)

Chaque agent garde ses points (jusqu'à MPTS) et prédit par un noyau exact sur eux ; source = linéaire global ; un agent
plein se divise à la médiane de sa dimension la plus large. Réglage sur validation (découpes 0–4) : grille2.py,
resultats/reglages2.json ; l'échelle du noyau de chaque agent est celle du meilleur noyau global du jeu. Mesure : mesure2.py.

**Jeux neufs** (jamais regardés avant cette mesure ; protéine : 5 découpes) :

| Jeu (entrées, exemples) | linéaire | voisins | noyau global | agents seuls | agents à noyau (nb) | meilleur publié |
|---|---|---|---|---|---|---|
| boston (13, 506) | 4,59 | 3,85 | **2,92** | 3,89 | 3,27 (4) | 2,97 (Dropout) |
| vin rouge (11, 1599) | 0,654 | 0,662 | **0,621** | 0,654 | 0,694 (17) | 0,62 (Dropout) |
| yacht (6, 308) | 8,97 | 7,06 | **0,90** | 6,29 | 1,56 (1) | 1,02 (PBP) |
| protéine (9, 45 730) | 5,21 | **3,86** | 4,08 | 5,09 | 3,93 (236) | 4,36 (Dropout) |

**Relecture déclarée** du test des 5 premiers jeux (déjà utilisés pour juger ; seule la ligne agents à noyau est neuve) :

| Jeu | noyau global | agents à noyau (nb) |
|---|---|---|
| power | 3,86 | **3,82** (45) |
| kin8nm | **0,072** | 0,084 (55) |
| concrete | **5,37** | 5,79 (7) |
| energy | **0,549** | 0,846 (2) — médiane 0,53, une découpe à 5,5 |
| naval | **0,00016** | 0,00085 (48) |

- Les agents à noyau sont bien meilleurs que les agents à modèles linéaires (×1,5 à ×7) : la faiblesse venait du modèle local.
- Face à un seul noyau global, ils ne gagnent que sur les deux plus grands jeux (protéine 3,93 contre 4,08 ; power 3,82 contre 3,86),
  là où un découpage permet plusieurs régimes avec assez de points chacun ; ils y restent derrière les voisins (3,86 ; 3,78).
- Sur les petits jeux, découper coûte : chaque agent voit moins de points. Yacht, avec un seul agent, perd encore contre le
  noyau global (1,56 contre 0,90) : apprentissage en ligne et réglages plus grossiers (SIG2 ≥ 1e-3) que la ridge globale.
- Instabilité : energy a une découpe sur 20 qui diverge (5,5).

Verdict de la clôture : sur des fonctions lisses de banc UCI, la localité n'apporte presque rien ; un noyau global bien réglé
reste la référence. La suite (regimes.py) teste là où la localité devrait payer : des fonctions à régimes hétérogènes.

## Suite 2 : fonctions hétérogènes, là où découper devrait payer (regimes.py, 2026-12-11)

Fonctions de Donoho et Johnstone (1D, 2048 points) et une fonction à deux régimes (x₁ < 0 lente, x₁ ≥ 0 rapide + saut) en 4 et 8
dimensions (4000 et 8000 points) ; bruit gaussien, rapport signal/bruit 7. Réglage sur une validation bruitée (2 tirages ; grilles
élargies une fois quand l'optimum touchait le bord), mesure unique sur un test sans bruit, 5 tirages. RMSE rapportée à l'écart
type de la cible (± erreur type).

| Fonction | voisins | noyau global | GP locaux (k-moyennes) | agents à noyau |
|---|---|---|---|---|
| Blocks (paliers) | 0,143 ± 0,009 | **0,128** ± 0,005 | **0,128** ± 0,005 | 0,152 ± 0,012 |
| Bumps (pics étroits) | 0,169 ± 0,010 | **0,137** ± 0,009 | 0,150 ± 0,007 | 0,245 ± 0,019 |
| HeaviSine (sauts) | 0,046 | **0,043** | 0,046 | **0,043** |
| Doppler (fréquence variable) | 0,089 | **0,081** | 0,086 | **0,081** |
| Régimes 4D | 0,363 ± 0,004 | 0,388 ± 0,004 | 0,331 ± 0,011 | **0,314** ± 0,010 |
| Régimes 8D | 0,511 ± 0,002 | **0,483** ± 0,002 | 0,583 ± 0,006 | 0,514 ± 0,006 |

- En 1D, la localité ne sert à rien : avec 2048 points, un noyau global à petite échelle suffit à suivre pics et sauts ; les agents
  font au mieux jeu égal, et perdent nettement sur Bumps (les divisions coupent les pics).
- Régimes en 4D : seul cas où les agents gagnent clairement (0,314 contre 0,388 pour le noyau global, −19 %), devant les GP
  locaux à découpage fixe (0,331) : la frontière de régime est alignée sur un axe, que les hyper-rectangles découvrent.
- Régimes en 8D : le noyau global reprend l'avantage (0,483 contre 0,514) ; 8000 points ne suffisent pas à remplir les deux
  régimes par morceaux.

Verdict : la localité paie quand il y a de vrais régimes, une frontière que les boîtes peuvent épouser et assez de points
par régime ; sinon un noyau global bien réglé reste préférable.
