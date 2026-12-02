# Colonie : criticité apprise

La page `docs/colonie.html` contient une copie de `monde.js`, `agents.js` et `appris.js`,
et le réseau `nets/ppo_2.json`.

* `essai.js`, `regle.js` : essais et réglage, sur les mondes 1 à 24.
* `ppo.js graine épisodes sortie` : apprentissage d'une fonction de criticité.
* `mesures.js n` : mesures de la page, sur les mondes 5001 et suivants.
* `hors.js` : hors du domaine d'entraînement, et réseaux non entraînés.
* `borne.js` : compare l'absence observée à la borne démontrée (`oubli_borne`).
* `reserve.js n` : réserves dimensionnées par la preuve (`AMAS/Degats.lean`), calibrées sur les
  mondes 1 à n, vérifiées sur les mondes 8001 et suivants.
