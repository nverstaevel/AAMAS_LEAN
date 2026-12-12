# Pourquoi aider le plus critique ? Note de formalisation

Note du 12 décembre 2026. Ce qui suit fixe les définitions et les énoncés ; `AMAS/Fondement.lean` en prouve une partie
(T1 pour l'échange, T2, T3 sauf la terminaison de la règle duale, T4 : cas strict et réfutation), marquée **Prouvé**. Les vérifications « à la main » sont signalées comme telles.

## 1. La question

Dans tout le projet, la règle `Criticite.AideCritique` est une **hypothèse de conception** : on démontre ce qu'elle
garantit (terminaison, convergence, adéquation sous couplage), jamais pourquoi c'est elle qu'il faut prendre. La théorie
des AMAS dit « aider le plus critique » ; on veut savoir si c'est un choix parmi d'autres ou la seule règle possible sous
des exigences raisonnables, et **de quelle information** elle a besoin.

La règle ressemble au **leximin** du choix social (Rawls ; Hammond, 1976 ; d'Aspremont et Gevers, 1977) : améliorer le plus
mal loti sans rendre quiconque aussi mal loti. En choix social, le leximin est caractérisé par des axiomes, dont un porte
sur l'information : on peut comparer les niveaux de deux individus, mais seulement en ordre. Ce que le projet a déjà, sans
l'avoir nommé :

* `CriticiteApprise.aide_meme_ordre`, `croissante_meme_ordre` : la règle ne change pas sous une transformation croissante
  **commune** à tous les agents qui garde zéro ;
* `Couplage.aide_critique_hausse_somme` : la règle n'est pas utilitariste (la somme peut monter autant qu'on veut) ;
* `Altisen.aideCritique_ssi_altisen` et le potentiel de `Criticite` : c'est l'ordre multi-ensemble de Dershowitz et Manna,
  c'est-à-dire l'ordre lexicographique sur le vecteur des criticités trié du plus grand au plus petit.

Ce qui manque : ce qui se passe **sans** comparaison entre agents, et si la règle est la **plus grande** possible.

## 2. Le cadre

Tout se joue sur les criticités, pas sur les états : une dynamique respecte une règle si chacun de ses pas la respecte.

* `A` : un ensemble fini d'agents (`Fin n` en Lean).
* **Profil** `u : A → ℕ` : la criticité de chaque agent ; `0` veut dire « coopératif ».
* **Règle** `R : Profil → Profil → Prop` : les pas permis, de `u` (avant) à `v` (après).
* **Bien fondée** : aucune suite infinie `u₀, u₁, …` avec `R uₖ uₖ₊₁`. C'est exactement « toute dynamique dont les pas
  respectent `R` termine » : une suite infinie de profils est réalisée par la dynamique dont l'état est le profil.
* **Pas de Hammond** : un agent `a` baisse, un seul autre agent `b` monte, et reste strictement sous l'ancien niveau de `a`
  (`v a < u a`, `u b < v b < u a`, les autres inchangés). Un pas où seul `a` baisse (une réparation qui ne gêne personne)
  en est le cas `b` absent. C'est l'axiome d'équité de Hammond, lu en criticités.

### Axiomes possibles d'une règle

| Nom | Énoncé | `AideCritique` |
|---|---|---|
| **Anonymat** | `R u v ↔ R (u ∘ σ) (v ∘ σ)` pour toute permutation `σ` des agents | oui |
| **Localité** | les agents inchangés (`u c = v c`) n'interviennent pas : on peut changer leur valeur commune sans changer la décision | oui |
| **Ordinal comparable (OC)** | `R u v ↔ R (φ ∘ u) (φ ∘ v)` pour toute `φ` strictement croissante avec `φ 0 = 0`, **la même pour tous** | oui (`aide_meme_ordre`) |
| **Ordinal non comparable (ONC)** | `R u v` ne dépend, pour chaque agent, que du sens de sa variation (baisse, stable, hausse) et de la nullité de `u a` et `v a` ; de façon équivalente : invariance par une `φₐ` propre à chaque agent | **non** |
| **Équité de Hammond** | `R` permet tous les pas de Hammond | oui |
| **Terminaison** | `R` est bien fondée | oui (`Criticite.potentiel_decroit`) |

L'ONC est la situation d'agents qui ont chacun leur échelle : une criticité apprise par chaque agent seul, des rôles
différents sans unité commune (la synthèse : « Plusieurs rôles ? Une seule unité. »), deux AMAS conçus séparément
(Bouziat, thèse de 2017, chapitre 5 ; Lemouzy, 2011).

## 3. Les énoncés

### T1. Sans comparaison entre agents, aucun compromis n'est possible

**Énoncé.** Si `R` est ONC et anonyme, et permet au moins un pas où un agent baisse et un autre monte, tous de criticité
non nulle avant et après, alors `R` n'est pas bien fondée.

**Idée de la preuve** (vérifiée à la main). Soit `d ≥ 1` agents qui baissent et `i ≥ 1` qui montent dans ce pas, `m = d + i`.
Par ONC, tout pas qui a les mêmes sens de variation et aucun zéro est permis, quels que soient les montants. On fabrique un
pas qui **permute** les valeurs :
* avant : les agents qui montent valent `1, …, i`, ceux qui baissent `i + 1, …, m`, les autres gardent leur valeur ;
* après : un agent qui montait de `j` passe à `j + d`, un agent qui baissait de `j` passe à `j − i`.

Les sens et la nullité sont ceux du pas donné, donc ce pas est permis. Les valeurs après sont encore `1, …, m` : le profil
après est le profil avant composé avec une permutation `π`. Par anonymat, le pas de `w ∘ πᵏ` à `w ∘ πᵏ⁺¹` est permis
pour tout `k` : la suite est infinie (elle repasse même par `w`).

**Prouvé** (`Fondement.sans_comparaison_pas_de_compromis`) : le cas `d = i = 1` (un agent baisse, un seul monte, les
autres ne bougent pas), pour tout ensemble d'agents : `(2, 1) → (1, 2) → (2, 1)` sur les deux agents, par l'échange. Le
cas général reste à écrire (il demande de construire `π` en Lean core).

**Lecture.** Une règle ONC et bien fondée ne permet que des pas où personne ne monte (au sens de Pareto). Un AMAS qui doit
parfois gêner un agent pour en aider un autre **a besoin** que les criticités soient comparables entre agents. La
commensurabilité n'est pas une commodité de conception : c'est une condition nécessaire. C'est l'analogue, pour les AMAS,
de la place de la comparabilité dans le théorème d'Arrow.

**Variante à étudier.** Remplacer l'anonymat par « tout agent peut être aidé aux dépens d'un autre ». Sans aucune
hypothèse de ce genre, T1 est faux : la règle « `a` peut être aidé aux dépens de `b`, jamais l'inverse » est ONC et bien
fondée, car `a` ne fait que baisser.

### T2. La comparaison ordinale suffit (déjà prouvé, à rassembler)

`AideCritique` est anonyme, locale, OC, contient les pas de Hammond et termine. Tout est déjà dans le projet, sauf
l'anonymat et la localité, qui sont immédiats. `AideCritique` n'est pas ONC : contre-exemple à deux agents, avec une
`φ` qui n'agrandit que l'un des deux.

### T3. La règle est serrée

* **Prouvé** (`faible_tourne`, `faible_anonyme`, `faible_oc`, `faible_hammond`, `duale_pas_hammond`). **L'inégalité stricte est nécessaire.** La règle « faible » (`v b ≤ u a` au lieu de `<`) est OC, anonyme et contient
  Hammond, mais ne termine pas : `(2, 1) → (1, 2) → (2, 1)` (vérifié à la main).
* **Terminer ne suffit pas à caractériser la règle.** La règle duale, « la plus petite criticité parmi les agents qui
  changent baisse strictement », est OC, anonyme, locale et bien fondée (ordre lexicographique sur le vecteur trié du
  plus petit au plus grand, bien fondé sur `ℕⁿ`). Mais elle aide le **moins** critique. Elle ne contient pas les pas de
  Hammond : avec `a : 5 → 4` et `b : 1 → 3`, le minimum des agents qui changent passe de `1` à `3`.
  C'est exactement le rôle de l'équité de Hammond en choix social : séparer le leximin du leximax.

### T4. La règle des AMAS est-elle la plus grande ? Non, mais sa version anonyme l'est peut-être

**Énoncé de départ.** Toute règle anonyme, locale, OC, qui contient les pas de Hammond et qui est bien fondée, serait
contenue dans `AideCritique`.

**Prouvé : le cas strict** (`strict_pas_bien_fondee`). Un pas où un agent `s` monte strictement au-dessus de l'ancien
niveau de tous les agents qui baissent est hors de la règle (`strict_hors_aide`). Une règle OC qui contient Hammond et
permet ce pas ne termine pas.
* On étire les valeurs par `φ k = (n + 1) k`.
* Puis on revient au départ par des pas de Hammond : d'abord les autres agents qui montaient redescendent (`descend`) ;
  ensuite ceux qui baissaient remontent un par un, en aidant `s`, qui descend d'un cran à chaque pas (`remonte`).
* Un cycle empêche la terminaison (`cycle_pas_bien_fondee`).

L'anonymat n'est pas utilisé.

**Prouvé : l'énoncé de départ est faux** (`aide_pas_la_plus_grande`). Avec trois agents, le pas `(5, 5, 1) → (1, 4, 5)` :
* n'est pas dans la règle des AMAS : le troisième agent monte jusqu'à l'ancien niveau des deux qui baissent ;
* une fois les agents renommés, c'est `(5, 5, 1) → (5, 4, 1)`, où le deuxième agent est aidé.

La règle `AideAnonyme`, « il existe un renommage après lequel le pas suit la règle des AMAS », est OC, anonyme, contient
Hammond et termine : le potentiel `Σ (n + 1) ^ criticité` ne dépend pas du nom des agents. C'est faire baisser le
**multi-ensemble** des criticités (Dershowitz et Manna), c'est-à-dire le vecteur trié dans l'ordre lexicographique :
exactement le leximin du choix social, qui est anonyme par construction. La terminaison n'est prouvée que pour trois
agents (`aideAnonyme_bien_fondee`) ; le cas général demande l'invariance d'une somme par permutation, en Lean core.

**Lecture.** Ce qui est maximal, ce n'est pas « aider *cet* agent, le plus critique », mais « faire baisser le profil
trié des criticités ». La règle des AMAS en est la forme qui suit les agents un par un ; elle laisse de côté des pas
sûrs où l'aide passe par un échange de rôles.

**Prouvé (T4′)** (`anonyme_plus_grande`, `caracterisation`, avec `aideAnonyme_termine` pour tout ensemble fini
d'agents, `aligne`, `cycle_renomme`). Énoncé : Toute règle OC, anonyme, qui contient les pas de Hammond et qui est bien fondée, est
contenue dans `AideAnonyme`. La preuve en Lean suit un chemin un peu différent du plan ci-dessous : `aligne` compare
les plus hauts de chaque côté ; à égalité, il les met face à face par un échange et recommence sur les autres. On obtient,
à un renommage près, soit un pas de la règle des AMAS, soit un pas strict, soit l'égalité. Plan initial :
* Un pas hors d'`AideAnonyme` a un profil trié après qui est au moins le profil trié avant (l'ordre lexicographique est
  total).
* **Égalité** : le profil après est une permutation `π` du profil avant ; l'anonymat donne la suite infinie
  `u, u ∘ π, u ∘ π², …`.
* **Hausse** : au premier rang `k` où les profils triés diffèrent, l'agent qui tient la valeur après est plus haut que
  toutes les valeurs avant de rang `≥ k`. On l'aide pas à pas, comme `s` dans le cas strict, en mettant les autres agents
  aux valeurs avant de rang `≥ k`. On arrive à une permutation de `u`.
* Il faut alors une variante de `cycle_pas_bien_fondee` qui accepte un retour à une permutation du départ (anonymat).

**Sans anonymat**, il n'y a sans doute pas de plus grande règle unique. À deux agents, l'échange `(p, r) → (r, p)`
(avec `p > r`) ajouté aux pas de Hammond semble encore terminer, car il ne peut pas se répéter (vérifié à la main, à
confirmer). Le fondement axiomatique porte donc sur la forme anonyme. C'est d'ailleurs la forme qui convient aux AMAS
dont les agents sont interchangeables.

**Ce qu'il faut vérifier avant de prétendre à la nouveauté.** La maximalité de l'ordre multi-ensemble est peut-être
connue en réécriture (Dershowitz et Manna, 1979 ; Huet et Oppen ; Jouannaud et Lescanne). Les caractérisations du leximin
le sont certainement en choix social (Hammond ; d'Aspremont et Gevers ; Deschamps et Gevers). La nouveauté visée est le
pont : une règle de **dynamique locale** caractérisée par la **terminaison garantie** plutôt que par une préférence sociale
statique, l'impossibilité sans comparaison, et la vérification en Lean.

### T5. Hors de l'ordinal

* **Cardinal comparable.** Avec des différences comparables entre agents, la règle « la somme baisse » est bien fondée,
  mais ce n'est plus la règle des AMAS (`aide_critique_hausse_somme`). On retrouve, en termes d'information, les deux
  régimes du projet : ce qui n'oublie personne (le leximin) et ce qui optimise un total.
* **Étalonnage appris** (question ouverte). Chaque agent a une échelle inconnue `φₐ`. À quelles conditions des échanges
  locaux (situations communes, aides observées) rendent-ils les échelles comparables, à `ε` près ? Avec une
  comparabilité à `ε` près, combien la règle perd-elle ? On peut sans doute relier cela à `Couplage.choix_local` (`2ε`)
  et à `CriticiteApprise.ordre_juste`. C'est la version démontrée de l'adaptation des criticités de Bouziat.

## 4. Plan en Lean (`AMAS/Fondement.lean`, Lean core seul)

1. Définitions : `Profil n := Fin n → Nat`, `Regle`, `BienFondee`, `Anonyme` (bijection donnée par deux fonctions
   inverses, faute d'`Equiv` en Lean core), `Locale`, `OC`, `ONC` (sous la forme « ne dépend que des sens de variation »),
   `PasHammond`, `Aide` (la forme globale d'`AideCritique` sur des profils, comme `CriticiteApprise.AidePas`).
2. T3, les deux contre-exemples : la règle faible cycle (deux agents, `decide`) ; la règle duale ne contient pas Hammond.
3. T1, le cas à deux agents, puis le cas général (la suite explicite de la section 3).
4. T2 : rassembler l'existant (`aide_meme_ordre`, potentiel), plus l'anonymat et la localité.
5. T4 : le cas strict d'abord, puis l'égalité.
6. T3 bis : la règle duale est bien fondée (ordre lexicographique sur le vecteur trié), si utile.

**Ce qui serait un résultat publiable** : T1 + T4 (au moins le cas strict, et l'égalité à deux agents), avec la lecture
« la règle des AMAS est la plus grande règle locale qui garantit la terminaison sous équité de Hammond, et elle exige des
criticités comparables ». Bouziat (moyenne pondérée, échelles adaptées) et les rôles de BRASIER fournissent les exemples
où la comparabilité manque.

## 5. État de l'art (recherche du 12 décembre 2026)

**Le résultat clé existe en choix social.** N. Gravel, B. Magdalou, P. Moyes, *Hammond's Equity Principle and the
Measurement of Ordinal Inequalities*, AMSE WP 2017-03 (lu en entier, extrait localement ; version publiée dans Economic
Theory, non lue). Le cadre :
* des profils dans `ℝⁿ` ;
* des relations réflexives, transitives, pas forcément complètes ;
* l'invariance par une transformation croissante commune, c'est-à-dire notre OC.

Traduit en criticités (criticité = moins l'utilité) :

* **Théorème 4.3.** `u` domine `v` pour le leximin **si et seulement si** `u` s'obtient de `v` par une suite finie de
  permutations, de transferts de Hammond et d'augmentations.
  * Leur transfert de Hammond est plus étroit que notre `PasHammond` : l'agent qui monte reste sous le **nouveau** niveau
    de l'aidé, alors que nous demandons seulement l'ancien.
  * Une augmentation d'utilité est une réparation.
* **Théorème 5.1.** La seule relation (réflexive, transitive) anonyme, qui respecte Pareto et l'équité de Hammond, est
  le leximin. C'est la version de Hammond (1976, 1979) sans complétude.
* **Théorèmes 4.4 et 5.2.** Même chose pour l'antileximax : c'est notre règle duale.

**Conséquences pour nos énoncés :**
* **T4′ est un corollaire court de leur théorème 4.3.** Un pas hors d'`AideAnonyme` ne fait pas baisser le profil trié.
  Par 4.3, on revient de `v` à une permutation de `u` par des transferts de Hammond et des réparations, qui sont des pas
  de Hammond chez nous ; l'anonymat ferme le cycle. Il reste à vérifier le passage de `ℝ` à `ℕ`, que l'étirement par
  l'OC devrait régler comme dans le cas strict.
* **T1 traduit un fait connu.** Sous information ordinale non comparable, anonymat et Pareto ne laissent que des
  classements de type Pareto (Sen ; Gevers, 1979 ; Roberts, 1980 : dictature positionnelle). Je ne l'ai pas lu dans le
  texte.
* **La séparation leximin / antileximax par Hammond et Pareto** (notre T3) est leur théorème 4.4.
* **Réécriture** : je n'ai pas trouvé de caractérisation du multi-ensemble de Dershowitz et Manna comme plus grand ordre.
  Une note de 1982 (*On multiset orderings*, IPL, résumé seul) propose des ordres bien fondés plus grands, mais non
  monotones.

**Ce qui reste à nous :**
* le pont lui-même : la règle des AMAS est le leximin, lu comme une règle de dynamique ; le critère est la terminaison
  garantie et non une préférence ;
* la remarque que la règle des AMAS, agent par agent, est **strictement** plus petite que le leximin anonyme
  (`aide_pas_la_plus_grande`) : des aides par échange de rôles sont sûres et pourtant interdites ;
* la vérification en Lean.

C'est un résultat de **passerelle**, comme l'équivalence avec Altisen et coll., pas une avancée mathématique.

## Références à lire

* P. Hammond, *Equity, Arrow's conditions, and Rawls' difference principle*, Econometrica, 1976.
* C. d'Aspremont, L. Gevers, *Equity and the informational basis of collective choice*, Review of Economic Studies, 1977.
* A. Sen, *On weights and measures: informational constraints in social welfare analysis*, Econometrica, 1977.
* N. Dershowitz, Z. Manna, *Proving termination with multiset orderings*, CACM, 1979.
* T. Bouziat, thèse, Université Toulouse 1, 2017, chapitre 5 (adaptation des échelles de criticité).
* Caractérisations récentes du leximin, repérées seulement : [Glasgow](https://eprints.gla.ac.uk/121222/7/121222.pdf),
  [Heidelberg](https://www.awi.uni-heidelberg.de/md/awi/forschung/dp523_driesen.pdf),
  [arXiv 2303.07488](https://arxiv.org/pdf/2303.07488).
