# Des cuisiniers qui apprennent les règles

La page `docs/apprenti.html` contient une copie de ce code.

Les agents ignorent l'effet de leurs gestes, la recette, le temps de cuisson et ce qui rapporte
des points. Ils apprennent une règle par contexte (poste, objet tenu, contenu du poste).
Énoncés : `AMAS/Regles.lean`.

* `base.js` : le jeu et les cuisiniers de `scripts/cuisine`, avec des règles modifiables et une
  recette lue dans ce que l'équipe a appris.
* `apprenti.js n [carte]` : l'apprentissage, avec trois variantes plus simples.
* `mesures.js` : apprentissage, transfert entre cartes, règles qui changent, comparaison à PPO.

**Donné d'avance :** les déplacements et le plan ; un geste n'a d'effet que sur le poste et l'objet
tenu ; d'où viennent les oignons et les assiettes, et où l'on sert ; la forme générale d'une recette
(n fois le même ingrédient, une attente, un contenant). Le cuisinier qui applique la recette est
celui de la page « Cuisine », écrit à la main.

## Ajuster les habitudes, entre les parties

Énoncés : `AMAS/Habitudes.lean`. Une habitude est un réglage local de la criticité ou du trajet
(part ajoutée à l'attente, quand s'avancer, à qui revient un besoin, par où passer). Après chaque
partie, un changement est essayé ; il est gardé si le score ne baisse pas.

* `habitudes.js carte parties graine1 graineN` : compare trois façons de choisir l'habitude à ajuster.
* `rmax.js`, `compare.js carte n` : R-max à plat et à objets, et l'AMAS sans coopération, sur les mêmes
  départs. Le plan exact vient de `scripts/cuisine/opt.c`.
* `change.js` : les mêmes habitudes, après un changement de règle.
* `epreuve.js carte graine` : les habitudes ajustées, testées après un départ en désordre et avec un
  partenaire qui imite des humains.

**Écarts avec l'énoncé :** le programme essaie un à trois changements à la fois, les tire en partie au
hasard, et garde aussi ceux qui laissent le score égal. `optimum_local` suppose un seul changement à
la fois, pris dans une liste finie, et gardé seulement s'il améliore.

## Symptôme, cause et relecture

Énoncés : `AMAS/Causale.lean`.

* `cause.js carte` : quelles habitudes, une fois changées, améliorent vraiment ? Compare le temps perdu (le
  symptôme) et le temps passé sur le chemin critique de la dernière soupe (la cause).
* `mesure_cause.js carte parties graine1 graineN` : apprentissage avec ou sans relecture, et selon ce que l'on
  vise. La relecture refait ses propres choix sur la partie passée, et n'essaie un changement que s'il
  aurait modifié au moins une décision.

