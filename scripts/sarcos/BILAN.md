# SARCOS : forces et faiblesses des agents contexte (2026-12-10)

Jeu public GPML (`brut/`, non versionné). Le test public est à 99,5 % contenu dans l'apprentissage (le plus proche voisin y fait
NMSE 0) : non utilisé. Protocole (donnees.py) : 66 trajectoires de 674 points dans l'ordre du temps ; réglage sur 0–52, mesure
unique sur 53–65. Résultats : `resultats/*.json`.

## Mesure unique sur la réserve (trajectoires 53–65)

Coordination de deux sources, point par point (cooperation.py ; R=1, VOIS=0,5, LAM=0,99, AS=0,5, le reste comme la v2 des séries) :

| | NMSE |
|---|---|
| persistance | 0,073 |
| noyau réajusté par trajectoire | 0,047 |
| bascule vers la source la plus juste | 0,046 |
| mélange pondéré 1/erreur | 0,037 |
| **agents contexte** (330 agents, repli 3 %) | **0,035** |

Réglage (trajectoires 2–52) : agents 0,012, mélange 0,014, persistance 0,034. L'avance sur le mélange passe de 13 % au réglage
à 7 % sur la réserve.

Généralisation à des trajectoires jamais vues (apprendre sur 0–52, prédire 53–65) :
linéaire 0,468 ; 20 voisins 0,203 ; noyau (≈ GP parcimonieux) 0,117 ; agents contexte (contexte.py, R=3, RIDGE=100, 3 passes)
0,156 / 0,370 / 0,295 selon l'ordre des trajectoires (moyenne 0,274).

## Avis
- Force : coordonner des sources dans le temps (quand se fier à laquelle, comment la corriger), avec peu d'agents.
- Faiblesse : approximer une fonction en 21 dimensions avec des hyper-rectangles ; résultat instable selon l'ordre.
- Piège évité : en ligne sans sources, la persistance seule égale les agents (flux très lisse).

## Essai complémentaire : le noyau comme source des agents (réglage seulement, 2026-12-10)
`SOURCE=noyau` dans contexte.py : les agents apprennent le résidu du noyau (prédit en validation croisée par trajectoires sur
l'apprentissage). Validation (trajectoires 43–52) : noyau seul 0,116 ; agents + noyau 0,117 à 0,130 selon les réglages, jamais
mieux. Raison : en validation croisée sur l'apprentissage, le noyau ne fait que 0,017 ; sur les trajectoires nouvelles, 0,116,
et la moitié de son erreur vient du quart des points les plus éloignés de toute donnée d'apprentissage (distance normalisée
> 1,3). L'erreur de généralisation est de l'extrapolation : des agents locaux n'y ont rien appris. Il faudrait de la structure
a priori (modèle physique du corps rigide, linéaire dans les paramètres inertiels) plutôt qu'un meilleur découpage.
