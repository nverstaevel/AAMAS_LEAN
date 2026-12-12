# Raffiner localement : adéquation quand le nombre d'agents change

Note de travail, décembre 2026. Module : [`AMAS/Raffinement.lean`](../AMAS/Raffinement.lean).
Essai : [`scripts/raffinement/`](../scripts/raffinement/).

## 1. La question

`Evolution` prouve que créer et supprimer des agents termine, mais pas que l'organisation atteinte
est la bonne. Quand un agent se coupe parce qu'il est en situation non coopérative et que deux
agents fusionnent parce qu'ils sont inutiles, obtient-on l'organisation la plus petite qui fait le
travail ? Combien coûte le fait que chaque agent décide sans voir les autres ?

## 2. Le modèle

Une organisation est un arbre de découpes. Chaque feuille est un agent responsable d'une cellule,
et `e p` est l'erreur de la cellule `p` ; c'est une donnée du problème. Deux situations non
coopératives font évoluer l'organisation :

* **coupe** : l'agent dépasse le seuil `τ` et se divise en deux ;
* **fusion** : deux agents frères dont la cellule commune est sous le seuil se réunissent.

C'est le marquage d'un raffinement adaptatif (éléments finis adaptatifs, arbres d'approximation),
mais **local** : aucune somme ni aucun maximum sur tout le système.

## 3. Ce qui est prouvé

| Résultat | Énoncé | Hypothèse |
|---|---|---|
| `evolution_termine` | coupes et fusions terminent, dans n'importe quel ordre | cellules de profondeur `H` sous le seuil |
| `stable_ssi_local`, `stable_optimale`, `stable_unique` | critère du maximum : l'organisation stable est la plus petite adéquate, et elle est unique | l'erreur ne remonte pas en découpant |
| `stable_pas_optimale` | sans cette hypothèse, 3 agents stables quand 1 suffit | — |
| `localite_impossible` | critère de la somme : aucune décision locale n'est optimale | — |
| `prix_de_la_localite` | règle locale au seuil `τ` : pas plus d'agents que l'optimum, mais une erreur jusqu'à `N × τ` | — |
| `equi_adequat` | règle `equi` (se couper si `N e > ε`, `N` le nombre d'agents) : erreur totale `≤ ε` | — |
| `equi_quasi_optimale` | `equi` utilise au plus `2^(J+1)` fois les agents de l'optimum | enfants `≤ r ×` parent, `r < 1` |
| `equi_niveaux` | au plus `2^(kL+1)` fois l'optimum | `Raffine`, et décroissance `r` tous les `L` niveaux |

Idée de la preuve de quasi-optimalité. Sous chaque feuille de l'optimum, les `kL` premiers niveaux
coûtent au plus `2^(kL)` agents. Plus bas, l'erreur a décru de `r^k`, et toutes les cellules
coupées dépassent `ε / N`. Il y en a donc au plus `N / 2` si `k` est choisi pour que
`2 L r^k ≤ 1 − r`. On obtient `N ≤ 2^(kL) N* + N / 2`. La preuve n'utilise pas l'inégalité de
Hölder : la borne `min(2^j, …)` est appliquée niveau par niveau, avant de sommer.

## 4. L'essai en 1D

On approche une fonction par une constante sur chaque cellule, en erreur quadratique. L'optimum est
calculé exactement par programmation dynamique (profondeur 20).

| Règle | ce que l'agent sait | rapport à l'optimum |
|---|---|---|
| marquage global | toutes les erreurs | 1,00 |
| `fixe` (seuil `ε`) | rien | erreur totale ×1,5 à ×47 |
| `densite` (`e > ε h`) | la longueur de sa cellule | 1,45 (lisse) ; croît (pic) ; ne termine pas (saut) |
| `equi` (`e > ε / N`) | un nombre partagé | 1,1 à 1,8 partout |

Constantes prouvées par `equi_niveaux`, calculées avec les rapports mesurés :

| Fonction | borne prouvée | observé |
|---|---|---|
| lisse | 16 | ≤ 1,76 |
| √x | 4 | ≤ 1,74 |
| x^0,2 | 8 | ≤ 1,70 |
| saut en 1/3 | 16 | ≤ 1,44 |
| pic étroit | 8,6·10⁹ | ≤ 1,80 |

## 5. Ce que ça vaut

* **Pour les AMAS**, c'est le premier résultat d'adéquation avec un nombre d'agents variable. Il
  dit quelle hypothèse fait tenir le cas local : l'erreur ne doit pas remonter quand on découpe.
  Il dit aussi ce que coûte la localité quand l'exigence est globale (une somme) : un seul nombre
  partagé, le nombre d'agents, que les agents savent calculer par consensus.
* **Ce qui est connu** (vérifié en décembre 2026). Pour le critère du maximum, seuiller est
  optimal ; c'est élémentaire. Pour `equi_niveaux`, **la technique de preuve est publiée** : c'est
  le comptage de Binev, Dahmen et DeVore, que Nochetto et Veeser présentent dans leur *Primer of
  AFEM* (théorème 3, §1.6). Au plus `2^j` éléments de taille `2^-j` ; chaque élément coupé
  dépasse le seuil ; on coupe au niveau où les deux bornes se croisent. Leurs énoncés sont
  d'une autre nature : seuil `δ` fixé d'avance, vitesse optimale pour une classe de régularité
  (W²ₚ, Besov ; voir aussi Cohen, Dahmen, Daubechies, DeVore, *Tree Approximation and Optimal
  Encoding*, théorème 4.1). L'optimalité pour une fonction donnée existe aussi, mais avec un
  marquage global : glouton sur une erreur modifiée de Binev et DeVore (2004), sans hypothèse de
  décroissance ; stratégie du maximum de Diening, Kreuzer et Stevenson (2016). La décroissance
  sur plusieurs niveaux rappelle l'hypothèse de saturation des estimateurs a posteriori.
* **Verdict.** Je n'ai pas trouvé la combinaison suivante : seuil local qui s'ajuste au nombre
  d'agents, comparaison à l'optimum pour la même fonction, hypothèse de décroissance au lieu
  d'une régularité. C'est au mieux une variante modeste de résultats connus, sans doute un lemme
  folklorique pour un spécialiste. C'est une **passerelle**, pas une avancée mathématique. La
  recherche a porté sur trois textes lus et des résumés ; la littérature sur la saturation n'a été
  que survolée.
* **Nuance.** Le marquage global n'a besoin, lui aussi, que d'un nombre : la somme des erreurs.
  Ce qui distingue `equi`, c'est que son nombre ne dépend pas du problème, et qu'il n'y a ni tri
  ni comparaison entre agents.

## 6. Limites et suites

* Le cas du pic étroit : la décroissance est mauvaise tant que les cellules sont plus larges que
  le pic. Il faudrait n'exiger la décroissance que sous une profondeur `d₀`, en payant `2^(d₀)` ;
  la constante dépendrait alors de la largeur du pic.
* La règle `equi` suppose `N` connu exactement. Un consensus approché (`N` à un facteur près)
  coûte au plus ce facteur dans le seuil, mais ce n'est pas prouvé.
* Le module ne prouve pas que la dynamique de `equi` (coupes avec `N` qui change) termine sur
  l'organisation `LocalM` ; l'essai le fait en coupant seulement. Couper avec `N` croissant ne
  rend jamais une coupe passée injustifiée, ce qui devrait suffire.
* Une seule dimension, des découpes en deux moitiés, cinq fonctions.
