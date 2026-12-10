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
