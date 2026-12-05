# État de l'art : nos trois idées sont-elles nouvelles ?

Recherche du 2 décembre 2026, complétée le 3 pour l'atelier et Gridcraft. Elle est large mais pas exhaustive : quelques heures, surtout en anglais,
sans accès aux articles payants. « Lu » veut dire que j'ai lu les définitions et les énoncés dans le texte ;
« en partie » que je n'en ai lu qu'un bout ou un résumé automatique ; « repéré » que je n'ai vu que des extraits.

## En bref

| Idée | Nouveauté | Pourquoi |
|---|---|---|
| 1. La criticité donne une preuve générique de convergence | **Faible en mathématiques, réelle pour les AMAS** | Le critère de terminaison existe en Coq depuis 2016-2017, et il est équivalent au nôtre |
| 2. La garantie survit à une criticité apprise | **Moyenne** | Le principe est déjà publié en ordonnancement, preuves Lean annoncées. La version multi-agent, avec souvenirs échangés, n'a pas été retrouvée |
| 3. Preuve, simulation et référence qui se corrigent | **Moyenne, à présenter comme une étude de cas** | Les boucles LLM et vérificateur sont nombreuses. Celle-ci ajoute la comparaison à l'état de l'art |

**Conséquence :** un article ne peut pas s'appuyer d'abord sur le théorème de convergence. L'angle le plus
défendable est *ce que la théorie des AMAS garantit vraiment, une fois formalisée, et ce que cela donne sur
vingt et une applications*, défauts compris.

## 1. Une preuve générique de convergence

**Altisen, Corbineau, Devismes**, *A Framework for Certified Self-Stabilization*, LMCS 2017,
[arXiv:1610.08685](https://arxiv.org/abs/1610.08685) (lu, section 4). Chaque nœud porte une mesure. Le
système termine si (a) tout nœud dont la mesure monte a un témoin qui a changé et partait de plus haut, et
(b) au moins un nœud change à chaque pas. La preuve passe par l'ordre de Dershowitz et Manna, en Coq, pour
un démon distribué et sans équité.

* **Ce qui est pareil :** tout le cœur. `AMAS/Altisen.lean` démontre que ce critère, appliqué à la criticité,
  est **équivalent** à notre `AideCritique`.
* **Ce qui diffère chez nous :** la mesure est nulle exactement quand l'agent coopère ; la règle locale « aider
  le plus critique de son voisinage » implique le critère ; le progrès se déduit d'une compétence locale ;
  l'impossibilité est un résultat ; l'adéquation s'ajoute sous couplage.
* **Ce qu'ils ont et pas nous :** des algorithmes réels certifiés, et la complexité en rondes
  ([DISC 2023](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.DISC.2023.2), repéré).

**Harks, Klimm, Möhring**, *Strong Nash Equilibria in Games with the Lexicographical Improvement Property*,
2009, [arXiv:0909.0347](https://arxiv.org/abs/0909.0347) (lu, sections 1 à 3). Chaque amélioration fait
baisser le vecteur trié des coûts. Ils donnent un potentiel explicite, la somme des coûts à la puissance M,
et une borne sur le nombre d'étapes. Notre potentiel est une somme d'exponentielles ; l'idée est la même.

**Autres repères :** le cadre [Pactole](https://arxiv.org/abs/1506.01603) certifie en Coq des protocoles de
robots mobiles (repéré). Des dynamiques d'amélioration dans les jeux à potentiel sont
[vérifiées en Coq](https://par.nsf.gov/servlets/purl/10050159) (repéré). Pour les AMAS, les travaux de
Z. Graja restent les plus proches, et portent sur un cas d'étude.

**Je n'ai pas trouvé** de formalisation mécanisée du théorème de l'adéquation fonctionnelle, ni de preuve
générique de convergence par la criticité dans la littérature AMAS.

## 2. Une garantie qui survit à l'apprentissage

**Guo, Lin, Huo, Song**, *Prediction-Driven Non-Preemptive Scheduling with Bounded Overtaking*, Mathematics
14(21), 4020, novembre 2026, [doi](https://doi.org/10.3390/math14214020) (en partie). Un garde posé sur
n'importe quelle règle, même apprise, borne l'attente en trop de chaque tâche par rapport à l'ordre
d'arrivée, quelles que soient les prédictions. L'article annonce des preuves vérifiées en Lean 4.

* **Ce qui est pareil :** le principe, l'indépendance vis-à-vis du prédicteur, et l'outil de preuve.
* **Ce qui diffère :** leur file est unique et leur garde compte le travail passé devant. Chez nous, la
  garantie vient d'une priorité plafonnée, chaque agent a sa propre estimation, et les agents s'échangent des
  souvenirs datés (`oubli_borne`). La borne porte aussi sur ce qu'on apprend (`rattrapage`).

**Jasińska, Kuszmaul, Lee**, *The Semi-Oblivious Cup Game*, février 2026,
[arXiv:2602.18610](https://arxiv.org/abs/2602.18610) (en partie). Servir le plus grand manque à une erreur
additive c près donne un arriéré d'environ (c + 1) ln n, et c'est le mieux possible. C'est très proche de
`manque_borne`. Il nous reste le travail variable et en retard, et la vérification en Lean.

**Plus ancien :** les priorités qui montent avec l'attente viennent de Kleinrock, dans les années 1960
(repéré, via [Stanford, Taylor et Ziedins, 2014](https://doi.org/10.1007/s11134-013-9382-6)).
Encadrer une politique apprise par un plan de secours (`filet`) relève des
[boucliers](https://cacm.acm.org/research/shields-for-safe-reinforcement-learning) (repéré), une littérature
abondante.

## 3. La méthode

* [TraceFix](https://arxiv.org/abs/2605.07935), mai 2026 (repéré) : un agent écrit un protocole de
  coordination et le répare grâce aux contre-exemples de TLA+.
* [Veil](https://verse-lab.org/papers/veil-cav25.pdf), CAV 2025 (repéré) : vérifier des protocoles distribués en
  Lean 4.
* Plusieurs systèmes de 2026 font écrire des preuves Lean à des LLM, par exemple
  [LeanMarathon](https://arxiv.org/abs/2606.05400) (repéré).

**Ce que je n'ai pas retrouvé :** une boucle où la simulation, face à une référence, réfute des règles déjà
démontrées. C'est notre particularité, mais elle se montre par des exemples, pas par un théorème.

## Autres résultats du projet qui ont des précédents

| Chez nous | Précédent |
|---|---|
| `enchere_presque_optimale` | Bertsekas, 1979. Une version Lean est [proposée](https://github.com/cslib-community/complexitylib/pull/3341) dans complexitylib (repéré) |
| `peut_pousser` | Okumura et coll., [PIBT](https://arxiv.org/abs/1901.11282), lemme 1. Leur théorème 1 va plus loin : chaque agent atteint son but en au plus diam(G) × le nombre d'agents (en partie) |
| `parties_ratees` | Proche des bornes d'erreurs de R-max et de ses suites (de mémoire, non vérifié) |

## Le pont avec l'auto-stabilisation

`AMAS/AutoStabilisation.lean` (3 décembre 2026) exploite l'équivalence avec le critère d'Altisen et coll.

* **Connu :** convergence depuis tout état, puis immobilité, c'est la définition d'un algorithme auto-stabilisant
  « silencieux » (Altisen et coll. en démontrent en Coq). Notre élection entre voisins est un *gestionnaire de
  conflits* : M. Gradinariu et S. Tixeuil, *Conflict Managers for Self-stabilization without Fairness Assumption*,
  2006 ([HAL](https://hal.archives-ouvertes.fr/hal-01336216), repéré). Ils s'en servent pour la même chose : passer d'un agent à la fois à plusieurs ensemble,
  sans équité.
* **Ce que nous ajoutons :** le résultat vaut pour tout AMAS dont les réparations respectent la règle, et l'état atteint
  est coopératif, donc adéquat sous couplage. Le tout est vérifié en Lean.
* **Conséquence pour l'article :** il ne faut pas présenter cela comme une nouveauté de l'algorithmique répartie, mais
  comme ce que les AMAS gagnent à parler sa langue.

## Les trois dernières applications

**L'atelier flexible** (`AMAS/Atelier.lean`). Le problème est très étudié. Nous avons comparé sur des bancs publics
(Brandimarte, Hurink) à une recherche tabou écrite par nous, à CP-SAT, et aux chiffres publiés de R. Wang et coll.,
[apprentissage par double attention](https://arxiv.org/abs/2305.05119) (en partie : la table III).

* **Connu :** s'arrêter sur un optimum local quand chaque acte fait baisser une mesure, et élargir le voisinage pour en
  sortir. Comparer des listes triées en commençant par le pire est l'ordre lexicographique de Harks et coll.
* **Ce que nous ajoutons :** la lecture par la criticité, les ententes à `k` agents, et le plan commun que des groupes
  améliorent en même temps sans se gêner (`commun_decroit`). Nous ne prétendons pas battre les meilleures recherches
  publiées, que nous n'avons pas fait tourner.

**Survivre ensemble** (`AMAS/Abri.lean`). Le jeu est [Gridcraft](https://github.com/julien6/Gridcraft), que nous n'avons
pas écrit. Nous n'avons pas trouvé de résultats publiés sur ce jeu, et nous n'avons pas entraîné d'agents (MAPPO, par
exemple). Les comparaisons portent donc sur nos propres variantes : seuils réglés, sans relais, sans abri, chacun pour soi.

* **Connu :** faire tourner la garde et bloquer un passage étroit sont des idées courantes.
* **Ce que nous ajoutons :** la preuve que la ronde fait baisser la criticité globale, et qu'un groupe peut la décider
  sans voir les autres (`Abri.locale_globale`).

**Feu, drones et camions** (`AMAS/Roles.lean`). Le banc est [BRASIER](https://github.com/julien6/BRASIER), que nous n'avons
pas écrit. Nous avons comparé l'AMAS au contrôleur fourni avec le jeu, et à une équipe que nous avons entraînée nous-mêmes
par PPO avec critique centralisé (MAPPO), sur un ordinateur portable.

* **Mesuré, sur 300 cartes réservées :** −24,64 pour l'AMAS à rôles connus, −25,38 à rôles inconnus, −26,77 pour PPO,
  −31,53 pour le contrôleur fourni. Zéro est parfait.
* **Connu :** le critique centralisé, la copie d'un contrôleur comme départ, et la comparaison de parties soumises au
  même hasard pour réduire la variance.
* **Ce que nous ajoutons :** la coopération entre rôles différents par l'effet annoncé, sans connaître les rôles. Nous ne
  prétendons pas battre MAPPO en général : un seul entraînement, et l'AMAS connaît les règles du feu.

## Ce qu'un article pourrait défendre

1. **Formaliser la théorie des AMAS**, et dire ce qui en sort : un énoncé vrai mais faible, une réciproque
   fausse sans couplage, une terminaison qui demande un critère, et une compétence collective qui équivaut à
   l'existence d'un état coopératif quand tous peuvent s'entendre, mais pas la compétence individuelle.
2. **Relier deux communautés** : la règle de criticité des AMAS est exactement un critère connu de
   l'auto-stabilisation. C'est un résultat positif, et une passerelle.
3. **Deux régimes et une criticité à choisir** : converger ou rester borné, et l'attente, le manque ou la
   proximité garantissent des choses différentes.
4. **Vingt et une applications avec leurs défaites**, et une réponse mesurée à « quand choisir un AMAS ? ».

## Avant d'écrire

* Lire en entier Guo et coll., Jasińska et coll., et les articles qui citent Altisen et coll.
* Chercher dans les actes des JFSMA et les thèses de l'équipe SMAC, où une preuve partielle peut exister.
* Demander à une personne qui connaît l'auto-stabilisation si l'équivalence est déjà remarquée ailleurs.
