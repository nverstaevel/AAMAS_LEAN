# BRASIER : coopérer entre rôles différents

Jeu d'origine : <https://github.com/julien6/BRASIER> (licence MIT, voir `LICENSE-BRASIER`), commit 2b59c91.
Page : `docs/brasier.html`. Preuves : `AMAS/Roles.lean`.

## Code (`code/`)

* `alea.js` : le générateur aléatoire de JAX (threefry), pour avoir les mêmes feux que l'original.
* `monde.js` : le jeu, porté en JavaScript. `verifie.js` le compare à l'original, état par état.
* `scripted.js` : le contrôleur fourni avec le jeu, porté à l'identique. L'option `corrige` évite un
  défaut de l'original : un drone qui voit un feu à plus de 12 cases de toute maison part vers le coin (0,0).
* `croyance.js` : ce qu'un agent croit du feu, en mondes possibles.
* `futur.js` : la perte prévue, en simulant le feu et les plans des camions.
* `equipe.js` : les deux rôles. Options `obs` (ce que les agents se disent de ce qu'ils voient) et
  `autres` (ce qu'ils savent de ce que feront les autres : `plans`, `effets`, `rien`).
* `rendu.js` : le rendu pixel art d'origine, porté à l'identique avec le générateur aléatoire de NumPy.
  `verifie-rendu.js` le compare aux images d'origine, pixel par pixel.
* `brouillard.js` : brouille le feu que personne ne voit pendant les décisions ; aucune ne doit changer.

* `classique.js` : un AMAS classique, à criticités locales, sans futur simulé.
* `appris.js` : l'équipe apprise (PPO), portée à l'identique. Ses poids sont dans `ppo/reseau.json`.

## L'équipe apprise (`ppo/`)

* `jeu.py` : le jeu d'origine en paquets de parties, avec une destination par agent tous les 4 tours.
* `reseau.py` : l'acteur et le critique (MLX, donc un Mac à puce Apple). `trajets.c` : les trajets des camions.
* `imite.py` : le départ, une copie du contrôleur officiel. `entraine.py` : PPO à parties jumelles.
* `verifie.py` et `code/verifie-ppo.js` : compare les parties de l'original et du portage.
* `resultats/apprentissage.json` : la courbe et les réglages de chaque étape.

L'entraînement publié, dans `ppo/` (il faut aussi `pip install mlx`, et `clang`). Les noms de dossier sont libres :

    python imite.py copie 160                                           # 20 min
    CFG='{"B":1024,"M":1,"T":32,"epoques":3,"lam":0.95,"ent":0.002,"entf":0.0003,"chauffe":15,"graine":70001}' \
      python entraine.py etape1 2 copie/acteur.safetensors              # M=1 : sans parties jumelles
    CFG='{"ent":0.002,"entf":0.0003,"graine":70003}' python entraine.py etape2 2.5 etape1/acteur.safetensors
    CFG='{"ent":0.002,"entf":0.0003,"graine":70004}' python entraine.py etape3 8 etape2/acteur.safetensors
    python ../code/exporte-reseau.py etape3/acteur.safetensors reseau.json
    python verifie.py etape3/acteur.safetensors 101 150 > scores.json
    cd ../code && node verifie-ppo.js ../ppo/scores.json 101

L'étape 1 a été faite avec une version antérieure de `entraine.py`, et arrêtée à 1 h 09 sur 2 h prévues. L'étape 2 a été arrêtée à 1 h 19 sur 2 h 30 prévues. Refaire ces commandes donne donc un entraînement
proche, pas le même réseau.

## Refaire les mesures

Cloner le jeu dans `depot/`, l'installer avec JAX dans `venv/`, puis depuis `scripts/brasier/` :

    venv/bin/python code/exporte.py default 303 300 donnees      # cartes réservées
    venv/bin/python code/exporte.py small 303 200 donnees
    venv/bin/python code/exporte.py large 303 60 donnees
    venv/bin/python code/exporte.py default 0 64 donnees 24      # avec traces, pour verifie.js
    venv/bin/python code/exporte-rendu.py default 0 3 donnees    # images d'origine, pour verifie-rendu.js
    cd code
    node verifie.js default 0
    node verifie-rendu.js default 0
    node mesure.js default 303 300 roles       # resultats/roles.txt
    node mesure.js default 303 300 ablation    # resultats/ablation.txt
    node mesure.js default 303 300 ppo         # resultats/ppo.txt
    node mesure.js default 303 300 classique   # resultats/classique.txt
    node mesure.js small 303 200 tailles       # resultats/petite.txt
    node mesure.js large 303 60 tailles        # resultats/grande.txt

Mise au point : graine 101 (`resultats/mise-au-point.txt`). Résultats publiés : graine 303.
Une première version, à croyance unique, avait été mesurée sur la graine 202.

## La page

Depuis `scripts/brasier/` : `python3 page/coeur.py && python3 page/assemble.py`, puis, depuis la racine,
`scripts/criticite.py`, `scripts/modeles.py` et `scripts/menu.py`. `node page/essai.js` joue huit parties
avec le moteur embarqué. La page simule 24 futurs par décision, les mesures 48.
