# Gridcraft : s'abriter ensemble, d'après une seule criticité

Jeu d'origine : <https://github.com/julien6/Gridcraft> (licence MIT, voir `LICENSE-Gridcraft`).
Page : `docs/survie.html`. Preuves : `AMAS/Abri.lean`.

## Code (`code/`)

* `monde.js` : le jeu, porté en JavaScript. `verifie.py` puis `verifie.js` le comparent à l'original,
  tour par tour. Pour le relancer, cloner le jeu dans `depot/` et installer numpy, gymnasium et pettingzoo.
* `abri.js` : recherche des zones ayant le moins de portes.
* `equipe.js` : récolte, repli, gardes, placement ; version à seuils réglés à la main. `partie` joue une partie.
* `unique.js` : les mêmes actes décidés par une seule criticité (repli, relais, chasse).
* `local.js` : une mémoire par agent, et des échanges limités à une portée `R`.
* `duel.cpp` : coût exact d'un combat à découvert, par itération sur les valeurs.
* `confronte.js` : vérifie, tour par tour, les hypothèses et les conclusions de `AMAS/Abri.lean`.

## Mesures

Depuis `code/`, en Node, sans dépendance :

    node mesure-criticite.js 2401 400    # resultats/criticite.txt
    node mesure-portee.js 2801 400       # resultats/portee.txt
    node mesure-sans-abri.js             # resultats/sans-abri.txt
    node confronte.js                    # resultats/confrontation.txt
    node portes.js                       # resultats/portes.txt
    node diagnostic-depart-groupe.js 101 160 '8m,16m,8m 2000,20m 1000'

Mise au point : cartes 101 à 340. Réservées : 1001 à 1400 (version à seuils), 2001 à 2400 (première
criticité, moins bonne que les seuils), 2401 à 2800 (criticité finale), 2801 à 3200 (portée).

Les essais abandonnés restent dans le code, désactivés par défaut : `vivres` (sortir chercher des
pommes), `rejoindre` (ressortir chercher les autres), `bande` (rester groupés après une rencontre),
`tard` (retarder le repli).

`page/coeur.py code` assemble le moteur embarqué dans la page.
