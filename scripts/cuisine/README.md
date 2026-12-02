# Cuisine (Overcooked) : jeu, entraînement et mesures

La page `docs/cuisine.html` contient une copie de `jeu.js`, `amas.js` et `reseau.js`, et
deux réseaux par carte. `jeu.js` est réécrit d'après
<https://github.com/HumanCompatibleAI/overcooked_ai> (licence MIT, jointe).

* `verif.js` et `rejeu_amas.js` : comparent le jeu à l'original, tour par tour. Il faut un
  clone du dépôt d'origine dans `orig/` et un environnement Python `venv/` avec numpy et
  gymnasium.
* `opt.c` : meilleur score exact par programmation dynamique, **pour les comptoirs autorisés
  seulement** : c'est un minimum, dépassé depuis sur deux cartes (280 et 520 points). `./opt carte horizon comptoirs objets`.
* `ppo.js carte graine décisions sortie [humain|desordre]` : entraînement PPO.
* `humains.py` puis `imite.js` : imitateurs d'humains, à partir des parties publiées avec
  le jeu (moitié A pour entraîner, moitié B pour tester). Le fichier extrait n'est pas joint.
* `mesures.js n carte` : mesures de la page, dans `mesures_finales/`.
* `robuste.js` : départs en désordre et mauvais partenaires.
