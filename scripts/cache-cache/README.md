# Cache-cache : entraînement et mesures

La page `docs/cache-cache.html` contient une copie de `jeu.js`, `amas.js`, `reseau.js` et
`filet.js`, et deux réseaux (`duel_1` pour les cacheurs, `brM_2` pour les chercheurs).

* `ppo.js` : apprentissage par renforcement (PPO), sans dépendance.
  Arguments : sortie, graine, nombre de décisions, cacheurs, chercheurs, réseau de départ,
  récompense de construction, options du jeu. Un camp vaut `net` (il apprend), `amas`,
  `script`, un fichier de réseau, ou `filet:<fichier>`.
* Étapes : école (`ecole_*`), chercheurs de départ, duels (`duel_*`), puis chercheurs
  spécialisés contre l'équipe des duels (`brD`), l'AMAS (`brA`), l'équipe mixte (`brM`) et
  l'équipe sous filet (`brF`, arrêtés après 5 760 parties).
* `mesures.js nom équipe n` : pire chercheur choisi sur les cartes 200001 et suivantes,
  mesuré sur les cartes 300001 et suivantes. Résultats dans `resultats/`.
* `verif.js` : actions au hasard contre des forts fermés, regard comparé aux chemins.

Exemple : `node mesures.js amas amas 1000` depuis ce dossier.
