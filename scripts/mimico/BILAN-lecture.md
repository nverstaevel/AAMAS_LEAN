# Lire les interactions dans l'organisation des agents : bilan au 2026-12-12

Ce bilan couvre le travail fait après le recadrage sur l'explication intrinsèque. Il dit ce qui a été essayé, ce qui
est mesuré, ce qui a échoué et pourquoi. Il se termine par une reformulation AMAS du seul mécanisme qui a marché.
Tous les essais sont exploratoires. Ils ont été faits sur des mondes synthétiques, sur MIMICo v1 (données de
conception) et sur les plis de réglage 0 et 1 de v2. Les plis de test 2 à 9 n'ont pas été touchés. Le code du conflit interne
(section 7) est dans `conflit/`. Les essais intermédiaires des sections 2 à 4 sont restés hors du dépôt.

## 1. La question

Au-delà de 8 entrées, on veut savoir si l'organisation des agents dit quelles entrées interagissent dans le système
cible. L'information doit venir de ce que les agents sont devenus : leurs zones, leurs sensibilités, leurs criticités.
Elle ne doit pas venir d'un test posé par-dessus eux.

Sur MIMICo, une contrainte s'ajoute : une simulation multi-agent coûte cher, et quelques milliers de runs, c'est déjà
beaucoup.

## 2. Ce qui est établi

**Lecture par la position des zones.** On compare les pentes des agents selon l'endroit où se trouvent leurs zones.
Elle ne marche que si l'organisation compte beaucoup d'agents bien répartis.

| monde (13 entrées) | agents GP actuels, 10 000 runs | 1 500 runs |
|---|---|---|
| clairsemé (régimes choisis par x0, x1) | AUC 0,95–0,99 | 0,63–0,80 |

**Le vrai frein est la différenciation, pas le modèle local.** À 1 500 runs, les quatre modèles locaux essayés
finissent avec 0 à 7 agents :
- GP ;
- linéaire ;
- linéaire puis GP ;
- GP sur 3 entrées.

Un agent ne se coupe aujourd'hui que s'il échoue nettement par rapport à sa propre erreur. Un agent médiocre partout
ne déclenche donc aucune situation non coopérative, et l'organisation reste indifférenciée.

**Ce qui a débloqué : l'agent regarde sa propre mémoire.** Il compare un modèle pour toute sa zone à deux modèles
séparés le long d'une entrée. Une coupe le long de j qui fait changer la pente de i révèle une interaction i×j.
C'est la **lecture par les coupes**.

AUC des interactions, lues par les coupes à 1 500 runs, 3 graines, plan au hasard (meilleur réglage obtenu) :

| monde | AUC | remarque |
|---|---|---|
| continu (x0·x1, x2·x3) | **1,00** dès 500–750 runs | les deux vraies paires en tête, sur les 3 graines |
| clairsemé | **0,90–0,92** | x4·x5, interne à un régime, est enfin lue |
| oblique (x0 + x1 < 1, x1 > x2) | 0,60–0,70 | les entrées de frontière arrivent en tête sur 2 graines sur 3 |

Les entrées inutiles ne reçoivent presque pas de coupes (0 ou 1 chacune).

**Plan d'expériences guidé par l'organisation.** Les runs sont placés là où les agents sont en désaccord, doutent, ne
couvrent rien, ou manquent de points. Le plan guidé divise l'erreur de prédiction par deux à 1 500 runs. Il ne fait
pas lire la structure plus tôt que le plan au hasard.

**MIMICo v1 (650 configurations, 5 ordres de présentation).** Les agents font 3 à 7 coupes par ordre. Deux constats
reviennent d'un ordre à l'autre :
- PH est coupé dans 4 ordres sur 5, entre 25 et 44 ;
- l'interaction PH×BG apparaît dans 4 ordres sur 5. C'est la même paire que la première fusion de l'analyse
  combinatoire abandonnée, retrouvée ici par un autre chemin. Elle concorde avec le resserrement de PH et de BG que
  fait l'article ; ce n'est pas une découverte indépendante.

BR×BH apparaît dans 3 ordres sur 5. Le reste varie d'un ordre à l'autre.

## 3. Ce qui a échoué

- **Plis de réglage de v2 (133 configurations) :** aucune coupe. Les agents se dispersent à 2–4 points chacun.
- **Les mêmes plis vus simulation par simulation (2 660 points) :** les agents coupent sur toutes les entrées.
  Trois artefacts expliquent ce résultat illisible :
  - les 20 répliques d'une configuration sont comptées comme des observations indépendantes ;
  - une moitié pure donne une variance nulle, donc un saut de niveau infini ;
  - des coupes obliques portent sur 6 à 8 entrées.
- **Les coupes obliques** n'aident presque pas sur le monde oblique.

## 4. La dérive

Chaque essai corrigeait un défaut du précédent en ajoutant de la statistique dans l'agent :
- un critère BIC ;
- une sélection pas à pas des pentes ;
- un prix pour la recherche ;
- un partage itératif des points pour les coupes obliques ;
- un regroupement des répliques avec un plancher de variance.

À la fin, l'agent n'est plus un agent AMAS : c'est un nœud d'arbre de régression. C'est la même dérive que les tests
combinatoires abandonnés, déplacée à l'intérieur des agents. Ces mécanismes ne sont pas à garder en l'état.

## 5. Ce qu'il faut garder, formulé en AMAS

**Le constat :** un agent peut être compétent en moyenne et pourtant mal adapté à sa zone, parce qu'une partie de
cette zone suit un autre mécanisme. Aucune des situations non coopératives actuelles ne le détecte :
- l'**incompétence** ne s'applique pas : l'agent couvre bien ses points ;
- l'**inutilité** ne s'applique pas : il fait mieux que la source ;
- le **conflit** ne s'applique pas : aucun voisin ne prétend mieux faire.

**La situation non coopérative à ajouter : un conflit à l'intérieur de la zone.** Les points d'un côté de la zone
tirent l'agent dans un sens, ceux de l'autre côté dans un autre.

**Sa criticité :** l'écart entre l'erreur actuelle de l'agent et celle qu'auraient ses deux parties séparées. C'est
une quantité qu'il connaît. Elle est comparable aux autres criticités : l'erreur relative à la source, celle de ses
voisins.

**Sa résolution coopérative :** l'agent cède la partie qui le gêne à un nouvel agent, ou à un voisin capable de la
prendre. Le seuil de décision vient de la comparaison des criticités, comme pour les autres mécanismes. Ce n'est plus
un test statistique.

**L'explication qui en découle :** ce que l'agent a cédé, le long de quelle entrée, et ce qui a changé de part et
d'autre. Une pente qui change signale une interaction ; un simple saut de niveau signale une frontière de régime.
C'est la lecture par les coupes, qui reste l'information la plus fiable obtenue.

## 6. Questions ouvertes

- Comment comparer la criticité d'un conflit interne à celle des autres situations, sans retomber dans un test ?
- Les répliques d'une simulation sont une information que l'agent devrait exploiter. Comment, dans le même cadre ?
- Faut-il conserver le plan d'expériences guidé, utile pour la prédiction mais pas pour la lecture ?
- MIMICo reste trop petit en l'état : 650 configurations en v1, 133 dans les plis de réglage de v2.

## 7. Suite : le conflit interne en AMAS (2026-12-12)

Un seul mécanisme a été ajouté aux agents de référence, avec un modèle local linéaire. Le code est dans `conflit/conflit.py`.

- **Perception.** Pour chaque entrée, l'agent garde deux moitiés fantômes : sa mémoire coupée à la médiane. Avant
  d'apprendre chaque exemple, il note son erreur et celle de la moitié fantôme du côté de l'exemple.
- **Criticité.** Le rapport entre son erreur et celle de ses fantômes.
- **Résolution.** Il cède une moitié à un nouvel agent quand la même entrée est restée sa plus critique (au-dessus
  de 1) pendant ses 20 derniers exemples. C'est une gêne qui dure, pas un incident.

Aucun critère statistique n'intervient. Deux règles plus simples avaient échoué :
- avec un seuil à 1 seul, des cessions de hasard touchaient les entrées inutiles ;
- avec un seuil à τ², il n'y avait plus aucune cession.

AUC des interactions lues dans les cessions, à 1 500 runs, 3 graines, plan au hasard :

| monde | conflit interne, persistance | version statistique (section 2) |
|---|---|---|
| clairsemé | **0,93–0,94** ; x4·x5 en tête sur 2 graines | 0,90–0,92 |
| continu | 0,62 / 0,99 / 0,99 ; x0·x1 en tête sur les 3 graines | 1,00 |
| oblique | **0,66–0,86** ; x0, x1, x2 parmi les entrées les plus cédées | 0,60–0,70 |

- **Les cessions** vont surtout aux sélecteurs et aux entrées courbes. Les entrées inutiles en reçoivent 0 ou 1.
- **L'erreur de prédiction** sur le monde clairsemé est la plus basse obtenue : 0,32 à 0,41.
- **Reste à vérifier :** une graine du monde continu (x2·x3 n'y est pas lue) et le bruit dans les paires en tête du
  monde oblique.

**MIMICo v1 avec le conflit interne** (650 configurations, 5 ordres, exploratoire) :
- **PH** est cédé dans 4 ordres sur 5, le plus souvent entre 45 et 60 ;
- **PH×BG** est la première paire cumulée sur les 5 ordres. C'est la troisième méthode qui la désigne ;
- **PH×BH** arrive en deuxième ;
- **BF** est cédé dans 4 ordres sur 5, entre 5 et 6,5 ; c'est nouveau ;
- **BR×BH** ne ressort plus.

Un artefact concerne 7 cessions sur 36 : leur criticité vaut 1,00 et aucune pente ne change. Ce sont des agents qui
couvrent des configurations sans coexistence, dont le logit est constant. Leur erreur et celle de leurs fantômes
valent presque zéro, et le rapport entre les deux n'a plus de sens.

**Après deux corrections de la perception :**
- un agent dont l'erreur reste au niveau du bruit accepté (`noise`) n'a pas de conflit ;
- seuls comptent les exemples que l'agent accepte ; ceux qu'il rejette relèvent des autres agents.

| monde | AUC à 1 500 runs | avant correction |
|---|---|---|
| clairsemé | 0,89–0,94 | 0,93–0,94 |
| continu | **0,99–1,00** ; x0·x1 et x2·x3 parmi les trois premières paires, sur les 3 graines | 0,62 / 0,99 / 0,99 |
| oblique | 0,61–0,78 | 0,66–0,86 |

Il y a moins de cessions : 14 à 23 par essai, contre 23 à 33.

MIMICo v1 : il n'y a plus de cession vide.
- PH est cédé dans les 5 ordres, entre 47 et 61.
- PH×BG est la première paire dans 4 ordres sur 5. Son score cumulé vaut 4,85 ; la paire suivante, PH×BH, est à
  2,63.
