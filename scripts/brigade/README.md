# Une cuisine à N cuisiniers

La page `docs/brigade.html` contient une copie de `cuisine.js` et `equipes.js`.

Énoncés : `AMAS/Brigade.lean`.

* `cuisine.js` : les gestes et la cuisson d'Overcooked, pour N cuisiniers, sur des cartes extensibles
  (deux couloirs d'une case de large). Les chocs sont réglés deux à deux : ce n'est plus le jeu d'origine.
* `equipes.js` : l'AMAS à enchères (`AmasEnchere`), sa version à vue locale (`AmasLocal`), le chef rapide
  (`Chef` : affectation hongroise et trajets réservés), le chef qui simule, et l'AMAS sans partage du
  travail ou sans céder le passage.
* `mesures.js n partie` : réglage sur les graines 1 à 20, mesures sur 5001 et suivantes, dans `res/`.

**Écarts avec l'énoncé.** Le programme refait les enchères à chaque tour ; seul le plus critique garde son
besoin jusqu'à l'avoir servi (sans cela, l'équipe peut tourner en rond). Le passage est négocié par héritage
de priorité, pas par le chemin construit dans la preuve. Une panne peut couper la salle : `SansCoupure` ne
tient alors plus.
