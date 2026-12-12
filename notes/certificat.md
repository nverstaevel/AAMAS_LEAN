# Un certificat calculé sur l'organisation réelle

## Question

Les constantes prouvées sont souvent loin de celles mesurées. Dans `Raffinement`,
`equi_niveaux` borne la taille de l'organisation à un nombre partagé par `2^(kL+1)` fois
l'optimum : 4 à 16 sur l'essai 1D, quand on mesure 1,1 à 1,8, et 8,6·10⁹ (inutilisable) sur
le pic étroit. La borne vaut pour toute fonction qui décroît au pire rythme admis ; elle ne
peut pas être serrée pour une fonction donnée. Peut-on borner **l'instance** ?

## Idée (`AMAS/Certificat.lean`)

L'organisation a évalué l'erreur sur toutes ses cellules. Toute organisation `u` d'erreur
totale ≤ ε est faite de cellules ; là où elle descend sous une feuille explorée, on ne sait
rien, et l'on suppose par optimisme que l'erreur y tombe à zéro. Un élagage optimal par
programmation dynamique donne alors, pour chaque nombre d'agents `k`, la plus petite erreur
totale atteignable (`opt`). Le plus petit `k` où elle passe sous ε minore l'optimum.

## Résultats

| | Théorème | Énoncé |
|---|---|---|
| C1 | `opt_le_somme` | pour toute organisation `u`, `opt` à `taille u` agents ne dépasse pas son erreur totale ; aucune hypothèse sur l'erreur |
| C2 | `certificat`, `certificat_equi` | si `opt` dépasse ε pour tout `k < K`, toute organisation d'erreur ≤ ε a au moins `K` agents ; pour `equi`, erreur ≤ ε et rapport à l'optimum ≤ `N / K` |
| C3 | `opt_mono`, `certificat_mono` | explorer davantage ne peut que relever le minorant |
| C4 | `minorant`, `minorant_correct` | une fonction exécutable renvoie le plus grand `K` certifié |

Contrairement à `equi_niveaux`, rien ne suppose `Raffine` ni une décroissance à rythme fixe,
deux hypothèses invérifiables à l'exécution.

## Essai (`scripts/raffinement/certificat.py`)

Les cinq fonctions et les cinq valeurs de ε de l'essai 1D. Le système construit `equi`, puis
calcule `K` sur ses seules cellules, avec 0, 1 ou 2 niveaux d'exploration de plus. Aucun
réglage.

| Fonction | Borne a priori | Vrai rapport N/N* | Rapport certifié N/K |
|---|---|---|---|
| lisse | 16 | 1,38 à 1,76 | identique |
| pic étroit | 8,6·10⁹ | 1,22 à 1,80 | identique |
| racine | 4 | 1,44 à 1,74 | identique |
| x^0,2 | 8 | 1,55 à 1,70 | identique |
| saut | 16 | 1,11 à 1,44 | identique |

* **K = N\* dans les 22 cas où l'optimum exact est calculable** ; explorer plus ne change
  rien. La preuve ne garantit que `K ≤ N*`.
* Pour la fonction lisse à 1e-6 et 1e-7, l'optimum dépasse la limite du calcul exact (1000
  agents) ; le certificat garantit quand même un rapport ≤ 1,41 et ≤ 1,67.
* Saut à 1e-7 : `equi` atteint la profondeur maximale, son erreur dépasse ε, rien à certifier.

Lecture, non prouvée : `equi` coupe toute cellule d'erreur supérieure à ε/N, si bien que la
meilleure organisation tient presque toujours dans l'arbre exploré ; descendre sous une feuille
coûterait un agent pour gagner au plus ε/N, et l'optimisme n'y trouve jamais d'avantage.

## Ce que ça change

* Pour la théorie : une borne a priori dit ce qui vaut pour toute instance admise ; un
  certificat a posteriori dit ce qui vaut pour celle-ci. Les deux ne se remplacent pas : la
  première sert à concevoir, le second à auditer.
* Pour l'ingénierie : le système peut rendre compte, après coup, de sa distance à l'optimum,
  sans hypothèse sur le problème. C'est un troisième moniteur, à côté de `aideVerifiee` (la
  règle) et de `Moniteur` (le couplage).

## Précédent

* Chou, Lookabaugh, Gray, *Optimal pruning with applications to tree-structured source coding
  and modeling* (IEEE Trans. Inf. Theory, 1989) ; Lin, Storer, Cohn : l'élagage optimal sous
  contrainte de nombre de feuilles est polynomial.
* Estimateurs a posteriori du raffinement adaptatif : ils bornent l'erreur, pas la distance
  au nombre optimal de cellules ; pas trouvé de minorant a posteriori de ce type.

**Verdict** : passerelle, pas avancée mathématique. Les preuves sont courtes.

## Limites

* Le calcul est global : il rassemble toutes les erreurs et parcourt tout l'arbre. Il sert à
  auditer, pas à décider localement. Coût polynomial en N (20 s pour tout le banc).
* Une seule famille : 1D, constantes par morceaux, erreur qui ne remonte pas sous les
  feuilles. Ailleurs, l'optimisme pourrait rendre le minorant lâche.
* La démarche n'est appliquée qu'à `Raffinement`. Les autres bornes (délai, bouclier,
  surcharge) restent a priori.
