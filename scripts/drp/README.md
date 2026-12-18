# DRP Challenge (application 24) : étude des cartes

D'après https://github.com/DrpChallenge/main (MIT, 4ᵉ édition, AAMAS 2027), cloné dans
`depot/` au commit `9987c07` (15 décembre 2026).

## Installation

    /usr/bin/python3 -m venv venv              # Python 3.9 : NumPy 1.26.4 exigé
    venv/bin/pip install -r depot/requirements.txt
    venv/bin/python cartes.py                  # écrit resultats/cartes.json (40 s)

NumPy 2 casse l'environnement officiel : `get_avail_action_fun` compare des positions
converties en texte, et `str(np.float64)` a changé. Un drone posé sur un nœud passe alors
pour un drone sur une arête. Il faut garder les versions du dépôt.

## Ce que dit le code de l'environnement

- **Collision :** deux drones à moins de 5 l'un de l'autre, en distance euclidienne, testée
  **seulement en fin de pas** (`collision_detect`). Une collision met fin à l'épisode et
  coûte 100 à chaque drone.
- **Positions finies :** un drone avance de 5 par pas. En arrivant à moins de 5 d'un nœud,
  il s'y pose. Ses positions possibles sont donc les nœuds plus, pour chaque arête
  parcourue dans un sens, la suite fixe de ses points d'arrêt. `cartes.py` obtient ces
  points en faisant rouler l'environnement lui-même.
- **Pas de demi-tour :** au milieu d'une arête, la seule action possible est d'aller au bout
  (ou d'attendre). Deux drones de sens opposés sur la même arête sont bloqués pour de bon.
- **Un drone arrivé ne repart plus :** il n'a plus qu'une action possible, rester sur son
  but. Il reste pourtant compté dans les collisions. Vérifié en faisant tourner
  l'environnement : un second drone qui s'approche de ce nœud provoque une collision.

## Résultats (`resultats/cartes.json`)

| | `map_3x3` | `map_aoba01` | `map_shibuya` |
|---|---|---|---|
| nœuds / arêtes | 9 / 12 | 18 / 22 | 28 / 39 |
| cycles indépendants | 4 | 5 | 12 |
| impasses, coupures | aucune | aucune | aucune |
| pas par arête | 3 à 6 | 5 à 35 | 4 à 28 |
| points de position | 91 | 548 | 1 028 |
| plus long trajet seul (pas) | 17 | 88 | **103** |
| trajet seul moyen (pas) | 8,5 | 36,8 | 48,1 |

**Géométrie, sur les trois cartes :**
- aucun nœud à moins de 5 d'un autre ;
- aucune arête qui en croise une autre ;
- aucun point d'arête à moins de 5 d'un nœud qui n'est pas une extrémité de cette arête ;
- aucun croisement de face qui passerait entre deux tests de collision.

Tout conflit entre arêtes différentes se produit autour d'un nœud qu'elles partagent.
**Les conflits sont donc locaux** : un point n'en a jamais plus de 7. Deux pièges :
- le dernier point avant un nœud est toujours à moins de 5 de ce nœud ;
- à cause des arrondis, deux drones qui se suivent à un pas d'écart sur la même arête
  peuvent être à 4,99 l'un de l'autre, donc en collision.

**Problèmes tirés comme le générateur officiel** (2 000 par configuration, graines d'étude
qui commencent à 1000, jamais utilisées pour mesurer) :

| carte, drones | coût plancher moyen (chacun seul) | trajet seul ≥ 100 pas | plus court chemin passant par un autre but | drones bloqués si tous les autres sont déjà arrivés | problèmes concernés |
|---|---|---|---|---|---|
| 3x3, 2 | 17,1 | 0 % | 14 % | 0 % | 0 % |
| 3x3, 4 | 34,0 | 0 % | 38 % | 19 % | 59 % |
| aoba01, 4 | 145,7 | 0 % | 38 % | 15 % | 45 % |
| aoba01, 8 | 293,1 | 0 % | 64 % | 56 % | 99 % |
| shibuya, 8 | 385,3 | 3,7 % | 52 % | 21 % | 75 % |
| shibuya, 12 | 575,1 | 6,1 % | 67 % | 54 % | 100 % |

Dans le tableau, un problème est « concerné » si au moins un de ses drones est bloqué. Un
but seul ne coupe jamais la carte : aucune ne contient de coupure, et aucun problème n'est
rendu impossible par un seul but. Les buts réunis coupent souvent la carte.

## Ce qui en découle pour l'AMAS et les preuves

1. **Une case, c'est un point de position, et le conflit est une relation.** Les deux sont
   calculés une fois pour chaque carte. W1 (Entrepôt) se généralise de « jamais la même
   case » à « jamais deux points en conflit ». Ce n'est pas encore démontré.
2. **Une arête ne se parcourt que dans un sens à la fois.** Sans demi-tour, entrer sur une
   arête occupée en sens inverse mène à un blocage certain. C'est une situation non
   coopérative à éviter avant d'entrer.
3. **La difficulté principale est l'ordre des arrivées.** Un drone arrivé se comporte comme
   un robot en panne (W2) : il ne bouge plus, et la sûreté tient, mais la vivacité de la
   poussée (W6) tombe dès que les buts occupés coupent la carte. La criticité doit inclure
   « mon arrivée bloquerait un autre drone », ce qui pousse à attendre avant le dernier
   nœud.
4. **Sans buts occupés, les cartes vérifient `SansCoupure` (Brigade) et `SansImpasse`
   (Cuisine).** L'hypothèse de la poussée tient donc tant que les buts occupés ne coupent
   pas le chemin.
5. **Limite de 100 pas :** sur `shibuya`, 4 à 6 % des problèmes contiennent un trajet
   impossible même pour un drone seul (coût 100 inévitable). La marge moyenne est d'environ
   50 pas d'attente.

## Le module Lean `AMAS/Drones.lean`

| | énoncé | théorèmes |
|---|---|---|
| D1 | la règle de réservation ne met jamais deux drones en conflit | `surete`, `surete_execution` |
| D2 | quand le conflit est l'égalité, c'est exactement l'arbitrage de l'entrepôt (W1) | `entrepot_cas_particulier` |
| D3 | un drone arrivé ne bouge plus ; personne n'entre jamais en conflit avec son but | `arrive_fige`, `but_occupe` |
| D4 | un groupe où chacun ne peut avancer que vers la position d'un autre est bloqué pour toujours (face à face sur une arête) | `interblocage`, `jamais_arrive` |
| D5 | un drone que les buts déjà occupés coupent de son but n'arrive jamais | `hors_d_atteinte` |

**La règle de réservation.** Un drone avance seulement si le point qu'il vise n'est en
conflit avec la position d'aucun autre drone, et s'il gagne (rang plus élevé) contre tout
autre drone qui vise un point en conflit avec le sien.

Les théorèmes n'utilisent que les trois axiomes standard (`scripts/verifier-axiomes.sh`).
Ce qui n'est pas démontré :
- la table des points, des pas et des conflits, calculée en Python ;
- la vivacité, c'est-à-dire qui arrive et quand ;
- la criticité qui ordonne les arrivées ;
- la limite de 100 pas.

## Le modèle confronté à l'environnement (`reseau.py`, `resultats/reseau.json`)

`venv/bin/python reseau.py 100` fait rouler la règle de réservation dans l'environnement
officiel. Chaque drone propose le pas suivant d'un plus court chemin, sans criticité.
Les graines d'étude commencent à 2000, et ce n'est pas une mesure du coût.

| carte, drones | pas écartés du modèle | collisions | drones arrivés qui bougent | drones arrivés | épisodes bloqués |
|---|---|---|---|---|---|
| 3x3, 2 | 0 | 0 | 0 | 88,5 % | 14 / 100 |
| 3x3, 4 | 0 | 0 | 0 | 64,5 % | 74 / 100 |
| aoba01, 4 | 0 | 0 | 0 | 64,2 % | 77 / 100 |
| aoba01, 8 | 0 | 0 | 0 | 39,8 % | 100 / 100 |
| shibuya, 8 | 0 | 0 | 0 | 51,9 % | 98 / 100 |
| shibuya, 12 | 0 | 0 | 0 | 38,8 % | 99 / 100 |

Sur 900 épisodes, la position de chaque drone, à chaque pas, est exactement celle que
prévoit le modèle (`deplacer`), et l'environnement ne signale aucune collision. Comme
l'annoncent D4 et D5, la sûreté seule bloque presque tout : les face-à-face sur une arête
et les buts occupés arrêtent les drones. C'est le travail de la criticité.

## Criticité (`AMAS/Drones.lean` D6-D7, `politique.py`, `essai.py`), état au 16 décembre 2026

**En Lean.**
- **D6 :** des drones qui bougent ensemble restent sans conflit si l'ensemble qui bouge est
  valide. Un drone peut donc céder le passage pendant le pas même où le plus critique avance.
- **D7 :** la criticité d'un drone est ce qui lui reste à parcourir. Si toute hausse de
  criticité reste sous celle d'un drone qui progresse pendant le même pas, la règle d'aide
  au plus critique est respectée. Il s'ensuit :
  - les réparations sont en nombre fini ;
  - tous les drones arrivent, **si** une réparation reste toujours possible (le progrès,
    non démontré) ;
  - aucun drone n'est jamais coupé de son but : la situation de D5 est évitée.

**En Python.** `politique.py` applique ces conditions et les vérifie à chaque pas dans
l'environnement officiel. Sur 90 épisodes d'étude (graine 2000, 10 problèmes par
configuration), on obtient 0 collision, 0 écart au modèle et 0 écart aux conditions de D6
et D7. **Mais peu de drones arrivent :**

| carte, drones | réservation seule, sans criticité (`reseau.py`, 100 problèmes) | AMAS, criticité = reste | AMAS, reste + P si un moins critique barre la route |
|---|---|---|---|
| 3x3, 2 | 88,5 % | 100 % | 90 % |
| 3x3, 4 | 64,5 % | 70 % | 42,5 % |
| aoba01, 8 | 39,8 % | 2,5 % | 2,5 % |
| shibuya, 12 | 38,8 % | 1,7 % | 2,5 % |

**L'obstacle.** Avec la criticité « reste à parcourir », un détour fait monter la
criticité de celui qui cède. D7 ne le permet que si sa nouvelle criticité reste sous celle
d'un drone qui progresse pendant le même pas. Entre deux drones de criticités voisines
(échange de places entre deux nœuds, croisement de face à un carrefour), aucun détour n'est
permis, et les drones attendent sans fin. Ajouter un bonus P au drone gêné rend le détour
permis une fois le blocage installé, mais la même règle interdit alors tout pas qui
l'installe. Le système se fige un pas plus tôt. Le progrès (`Progres`) manque, comme l'avait
annoncé D4.

## Forme de l'entrepôt et de la brigade (`AMAS/Drones.lean` D8, `pousse.py`), état au 16 décembre 2026

**En Lean (D8).** Si, à chaque pas, le plus critique peut avancer d'un point sur un plus
court chemin en poussant ceux qui le gênent (un ensemble valide, D6), il arrive en autant de
pas que sa distance, sans conflit. C'est la transposition de W6. L'existence de la poussée
est une hypothèse : `Brigade.peut_pousser` ne s'applique pas, faute de demi-tour sur les
arêtes. Elle est vérifiée à chaque pas.

**En Python (`pousse.py`).**
- Le **servi** est le drone qui a le plus de chemin à faire, parmi ceux dont le but ne coupe
  personne. Il est servi jusqu'à son arrivée et pousse ceux qui le gênent.
- Les autres avancent sans entrer sur sa route proche, sans prendre une arête occupée ou
  qu'il prendra en sens inverse, et en respectant un verrou par nœud. Ils ne s'engagent vers
  leur but que si ce but ne coupe personne.
- Les buts occupés interdisent toute leur zone. Un but engagé (y compris celui du servi)
  n'interdit que le nœud et ses points d'approche.

**30 problèmes d'étude par configuration** (graine 2000), avec la réservation seule sur les
mêmes problèmes :

| carte, drones | arrivés, poussée | arrivés, réservation seule | coût moyen, poussée | coût moyen, réservation seule | pas sans poussée possible |
|---|---|---|---|---|---|
| 3x3, 2 | 93 % | 88 % | 29,8 | 37,9 | 187 |
| 3x3, 3 | 98 % | 72 % | 37,6 | 98,9 | 94 |
| 3x3, 4 | 91 % | 69 % | 77,1 | 144,5 | 548 |
| aoba01, 4 | 73 % | 66 % | 226,1 | 213,1 | 450 |
| aoba01, 6 | 64 % | 62 % | 360,6 | 334,3 | 934 |
| aoba01, 8 | 37 % | 43 % | 612,2 | 549,2 | 1 344 |
| shibuya, 8 | 72 % | 55 % | 535,0 | 545,2 | 52 |
| shibuya, 10 | 59 % | 46 % | 714,6 | 718,7 | 456 |
| shibuya, 12 | 48 % | 36 % | 911,3 | 926,1 | 557 |
| **total des coûts moyens** | | | **3 504** | **3 568** | |

Aucune collision et aucun écart au modèle dans les deux cas. La poussée fait arriver plus de
drones, mais plus tard : le coût total ne baisse que de 2 %. Sur `aoba01` (longues arêtes,
peu de carrefours), elle fait moins bien. L'hypothèse de D8 manque à de nombreux pas, même
avec 2 drones sur `3x3`. C'est le défaut à comprendre en premier.

### Examen des échecs de poussée (16 décembre 2026)

À 2 drones sur `3x3`, deux défauts expliquaient tous les échecs.
- **Le but du servi était interdit au drone poussé devant lui.** Un drone poussé sur la
  dernière arête du servi doit traverser ce but avant lui. Corrigé : un drone poussé peut
  traverser le but du servi.
- **La poussée ne regardait qu'un pas.** Quand le point visé par le servi est occupé par un
  drone qui ne peut le libérer qu'au pas suivant, le servi attend un pas pendant que ce drone
  avance (« attente d'un pas », comptée à part : D8 ne la couvre pas, la distance du servi
  ne baisse pas ce pas-là).

Deux règles ont aussi été mises sous une seule forme :
- **un invariant** : aucun pas, poussé ou libre, ne coupe un drone de plus de son but, sur la
  carte seule, si les buts des drones arrivés, engagés, et celui du servi, sont occupés pour
  toujours ;
- **une route sûre** : le servi évite les buts des autres quand il le peut (sans effet mesurable :
  3 607 contre 3 601 au total, option `SURE=0`).

Résultats sur les mêmes 30 problèmes par configuration :

| carte, drones | arrivés, avant | arrivés, après | coût moyen, avant | coût moyen, après |
|---|---|---|---|---|
| 3x3, 2 | 93 % | 100 % | 29,8 | 18,7 |
| 3x3, 3 | 98 % | 98 % | 37,6 | 37,5 |
| 3x3, 4 | 91 % | 87 % | 77,1 | 91,3 |
| aoba01, 4 | 73 % | 76 % | 226,1 | 222,5 |
| aoba01, 6 | 64 % | 58 % | 360,6 | 389,4 |
| aoba01, 8 | 37 % | 38 % | 612,2 | 622,6 |
| shibuya, 8 | 72 % | 66 % | 535,0 | 546,9 |
| shibuya, 10 | 59 % | 56 % | 714,6 | 726,9 |
| shibuya, 12 | 48 % | 42 % | 911,3 | 944,8 |
| **total** | | | **3 504** | **3 601** |

Aucune collision. Les petits cas sont réglés ; les grands sont un peu moins bons, parce que
l'invariant compte le but du servi comme déjà occupé et refuse donc plus de pas.

Ce qui reste, vu sur les traces à 4 drones sur `3x3` :
- **ordre imposé par la carte** : un but entouré par les buts de deux autres (le nœud 0 entre
  1 et 3) doit être atteint avant eux ; le servi part par la route où un autre attend et s'y
  trouve bloqué au pas suivant ;
- **échange** : deux drones dont chacun vise la position de l'autre, sans détour libre ; aucune
  poussée ne le résout.

Ces deux cas demandent de choisir l'ordre des arrivées, ce que ni D7 ni D8 ne disent.

## D9 : l'ordre des arrivées comme criticité (`AMAS/Drones.lean`)

Un rang `o` sans ex aequo fixe l'ordre des arrivées. Il est **sûr** pour des positions `x` si
chaque drone restant peut atteindre son but sans croiser les buts des drones de rang
inférieur (ceux qui arriveront avant lui).

| résultat | énoncé |
|---|---|
| `accessible_mono` | moins de buts interdits, plus de points accessibles |
| `jamais_coupe_en_ordre` | ordre sûr et arrivés tous de rang inférieur aux restants : aucun restant n'est coupé par un but occupé (la situation de D5 n'arrive pas) |
| `arrivees_en_ordre_pas` | cette seconde condition se maintient si un drone n'arrive qu'une fois arrivés tous ceux de rang inférieur |
| `sans_ordre_sur` | si le but de chacun de deux drones coupe l'autre, aucun ordre n'est sûr |

Non couvert : le maintien de l'ordre sûr quand les drones bougent. C'est une condition sur
chaque pas, à vérifier en Python comme la poussée de D8. Le calcul de l'ordre n'est pas
démontré non plus. Une construction par la fin est naturelle : le dernier drone doit atteindre
son but en évitant tous les autres buts ; on le retire, et on recommence.

### L'ordre sûr dans `pousse.py` (option `ORDRE`, active par défaut)

- **Construction par la fin** à chaque pas : le dernier drone doit atteindre son but en
  évitant les buts de tous les autres ; on le retire et on recommence (le plus loin de son
  but passe en dernier). Les drones arrivés **et engagés** sur leur dernière arête passent
  avant tous : ils ne peuvent plus faire demi-tour. C'est plus prudent que D9, donc couvert
  (`accessible_mono`). Seule exception : un drone qui précède un engagé sur la même arête
  atteint le nœud avant lui et peut le traverser.
- **Servi** : le premier de l'ordre sûr.
- **Invariant** : tout pas, du servi, d'un poussé ou d'un autre drone, doit garder un ordre
  sûr s'il y en avait un. Il remplace l'invariant de coupure précédent.

Sur les mêmes 30 problèmes par configuration :

| carte, drones | coût moyen, réservation seule | coût moyen, poussée (16 déc., invariant de coupure) | coût moyen, ordre sûr | arrivés, ordre sûr |
|---|---|---|---|---|
| 3x3, 2 | 37,9 | 18,7 | 18,0 | 100 % |
| 3x3, 3 | 98,9 | 37,5 | 29,2 | 100 % |
| 3x3, 4 | 144,5 | 91,3 | 73,5 | 90 % |
| aoba01, 4 | 213,1 | 222,5 | 199,5 | 81 % |
| aoba01, 6 | 334,3 | 389,4 | 350,1 | 64 % |
| aoba01, 8 | 549,2 | 622,6 | 572,5 | 47 % |
| shibuya, 8 | 545,2 | 546,9 | 519,8 | 68 % |
| shibuya, 10 | 718,7 | 726,9 | 706,1 | 53 % |
| shibuya, 12 | 926,1 | 944,8 | 899,9 | 46 % |
| **total** | **3 568** | **3 601** | **3 369** | |

Aucune collision. Pas sans ordre sûr (problèmes qui n'en ont pas au départ, ou qui le
perdent) : 436 sur `aoba01` à 8 drones, 83 sur `shibuya` à 12, aucun ailleurs. Deux essais
écartés : compter les engagés comme non arrivés (D9 à la lettre) donne 3 533 ; les compter
comme arrivés sans l'exception bloque deux problèmes à 2 drones (3 405).

Reste à comprendre : les nombreux pas sans poussée possible, et `aoba01` à 6 et 8 drones, où la
réservation seule fait mieux.

### Étude des poussées impossibles (16 décembre 2026)

Classement des pas où le servi ne peut pas avancer, sur 30 problèmes par configuration :

| carte, drones | servi coupé | chaîne bloquée | refusé par l'ordre sûr |
|---|---|---|---|
| 3x3, 4 | 1 | 251 | 238 |
| aoba01, 6 | 724 | 292 | 13 |
| aoba01, 8 | 487 | 337 | 0 |
| shibuya, 8 | 106 | 43 | 53 |
| shibuya, 12 | 411 | 108 | 66 |

« Servi coupé » dominait sur les grandes cartes. Deux causes, deux incohérences avec l'ordre
sûr :
- **devant un engagé** : le servi précède sur la même arête un drone engagé et doit traverser
  son but. L'ordre sûr le permettait, pas la distance du servi. Même exception désormais ;
- **sur le but d'un engagé** : le servi, posé sur le but d'un drone engagé qui arrive en
  face, l'attendait, et l'engagé attendait le servi. L'ordre sûr fait passer les engagés
  avant tous : un drone engagé devient donc le servi, et pousse celui qui occupe son but.

Coût total : **3 312** (contre 3 369) ; seul `3x3` à 4 drones recule (73,5 → 79,2).

| carte, drones | coût moyen | arrivés |
|---|---|---|
| 3x3, 2 | 18,0 | 100 % |
| 3x3, 3 | 28,8 | 100 % |
| 3x3, 4 | 79,2 | 88 % |
| aoba01, 4 | 197,8 | 83 % |
| aoba01, 6 | 346,2 | 64 % |
| aoba01, 8 | 571,0 | 47 % |
| shibuya, 8 | 500,8 | 72 % |
| shibuya, 10 | 685,6 | 58 % |
| shibuya, 12 | 884,3 | 48 % |

Ce qui reste :
- **attentes sur les longues arêtes** (`aoba01`) : le servi attend qu'un drone venant en face
  ait fini une arête de 12 à 35 points. Ce n'est pas un blocage, mais c'est long ;
- **servi trop loin** : le premier de l'ordre sûr peut avoir une route de près de 100 pas
  (96 dans un exemple, un but voisin étant occupé). Le servir occupe tout l'épisode. La limite
  de 100 pas n'est pas dans la théorie ;
- **chaînes bloquées** et **refus de l'ordre sûr** à `3x3` à 4 drones, carte serrée.

### Drones qui ne peuvent plus arriver (option `PERDUS`, active par défaut)

Sur les grandes cartes, 23 à 35 % des pas de service allaient à un drone qui ne pouvait plus
arriver avant le pas 100 (mesure avec la distance du servi). Un tel drone coûte 100 quoi
qu'on fasse : le servir ne rapporte rien.

**Règle.** Un drone est *perdu* si, même seul sur la carte avec les buts déjà occupés, il lui
faut plus de pas qu'il n'en reste. Cette borne est optimiste : un drone déclaré perdu ne peut
vraiment plus arriver. Il sort de l'ordre sûr et ne peut plus être servi ; il reste un
obstacle que l'on pousse.

**Théorie.** `jamais_coupe_pour` (D9 restreint) : l'ordre n'a à être sûr que pour les drones
d'un ensemble `V`, ceux qui peuvent encore arriver, et aucun d'eux n'est coupé. La limite de
100 pas, qui définit `V`, n'est pas dans la théorie.

| carte, drones | coût moyen, réservation seule | coût moyen, avant | coût moyen, perdus écartés | arrivés |
|---|---|---|---|---|
| 3x3, 2 | 37,9 | 18,0 | 18,0 | 100 % |
| 3x3, 3 | 98,9 | 28,8 | 28,8 | 100 % |
| 3x3, 4 | 144,5 | 79,2 | 65,4 | 93 % |
| aoba01, 4 | 213,1 | 197,8 | 197,7 | 83 % |
| aoba01, 6 | 334,3 | 346,2 | 323,0 | 76 % |
| aoba01, 8 | 549,2 | 571,0 | 524,8 | 63 % |
| shibuya, 8 | 545,2 | 500,8 | 495,2 | 76 % |
| shibuya, 10 | 718,7 | 685,6 | 661,7 | 67 % |
| shibuya, 12 | 926,1 | 884,3 | 855,1 | 56 % |
| **total** | **3 568** | **3 312** | **3 170** | |

Aucune collision. La règle fait mieux que la réservation seule dans toutes les configurations,
`aoba01` compris.

## Mesure sur graines réservées (16 décembre 2026, `mesure.py`)

Une seule mesure, après le commit `21554fe`, sans réglage ensuite. Graine **7000**, jamais
utilisée avant (1000 : étude des cartes ; 2000 : développement). 100 problèmes par
configuration, tirés comme le générateur officiel ; les mêmes problèmes pour les quatre
politiques. Références : `AI_Baseline` (`example/ai_baseline_policy.py` du dépôt officiel),
la politique au hasard du dépôt (`policy/policy.py`), et la réservation seule (D1).

| carte, drones | AMAS (`pousse.py`) | AI_Baseline | réservation seule | hasard |
|---|---|---|---|---|
| 3x3, 2 | 19,6 (99,5 %) | **19,1** (100 %) | 32,8 (91 %) | 130,6 (43 %) |
| 3x3, 3 | **31,5** (99 %) | 34,3 (99 %) | 73,3 (82 %) | 257,4 (16 %) |
| 3x3, 4 | **71,5** (92,5 %) | 73,4 (92,5 %) | 147,3 (68 %) | 369,9 (8 %) |
| aoba01, 4 | **196,2** (86,5 %) | 205,2 (84 %) | 213,9 (68 %) | 368,0 (11 %) |
| aoba01, 6 | **340,9** (73 %) | 356,8 (66,5 %) | 371,7 (53,5 %) | 570,9 (6 %) |
| aoba01, 8 | **534,6** (60 %) | 541,7 (54 %) | 561,7 (40 %) | 780,5 (3 %) |
| shibuya, 8 | **492,2** (75,6 %) | 523,0 (67 %) | 535,6 (54 %) | 780,7 (3 %) |
| shibuya, 10 | **643,4** (70 %) | 700,0 (57 %) | 706,7 (48 %) | 986,8 (1,5 %) |
| shibuya, 12 | **799,1** (64 %) | 888,8 (47 %) | 893,1 (40 %) | 1 189,4 (1 %) |
| **total des coûts moyens** | **3 129** | 3 342 | 3 536 | 5 434 |

Coût moyen par problème (part des drones arrivés). L'AMAS coûte 6,4 % de moins
qu'`AI_Baseline` au total, et fait mieux dans 8 configurations sur 9 ; à 2 drones sur `3x3`,
un drone sur 200 n'arrive pas. Le gain croît avec le nombre de drones (−10 % à 12 drones sur
`shibuya`). Aucune collision pour l'AMAS, ni pour les deux autres politiques réglées ; la
politique au hasard entre en collision presque à chaque épisode.

Écarts aux théorèmes, pour l'AMAS : aucune collision, aucun pas infidèle au modèle. Les pas
où la poussée de D8 est impossible (le servi attend) restent nombreux (5 827 sur les 900
épisodes), et 50 pas sur `aoba01` à 8 drones n'ont pas d'ordre sûr (D9) : ces pas-là ne sont
pas couverts par les théorèmes, seule la sûreté (D1, D6) l'est. Temps : 0,28 s par épisode au
plus (`shibuya`, 12 drones), en Python.

Le jeu de problèmes caché de la compétition peut différer (cartes, nombres de drones) ; cette
mesure ne porte que sur les trois cartes et les configurations publiques.

## D10 : une seule criticité, le rang dans l'ordre sûr (`AMAS/Drones.lean`)

Tous les drones suivent la même règle, servi ou non. Leur criticité est leur rang dans un
ordre sûr (D9). Chaque drone propose un pas qui garde son propre accès à son but en évitant
les buts de ceux qui le précèdent, et n'entre sur son but que si tous ceux-là sont arrivés.
Les conflits se règlent par la règle de D1, avec ce rang comme priorité.

| résultat | énoncé |
|---|---|
| `ordre_local` | l'ordre sûr ne porte, pour chaque drone, que sur sa propre position : des propositions sûres chacune donnent un ordre sûr, quel que soit l'arbitrage |
| `arrivees_locales` | des arrivées proposées dans l'ordre restent dans l'ordre |
| `plus_critique_avance` | le plus critique avance dès que son point visé est libre (« aider le plus critique ») |
| `une_seule_criticite` | un pas de la règle garde l'absence de conflit, l'ordre sûr et les arrivées dans l'ordre ; aucun drone qui peut encore arriver n'est coupé |

Ce que cela remplace dans `pousse.py` : l'ordre de passage des drones non servis (par
distance restante) et le rang au hasard de la réservation. Les règles écrites à la main
(route proche du servi, sens, verrou de nœud) ne sont pas dans D10 : elles servent le
progrès, pas la sûreté, et devront être soit retirées, soit écrites comme des situations non
coopératives réglées par ce rang.

Non couvert : le progrès (le plus critique peut attendre derrière un drone bloqué, D4 ; la
poussée de D8 reste le moyen de le faire avancer), le calcul de l'ordre, la limite de 100 pas.

### D10 dans `pousse.py` (option `D10=1`, essai, non retenue par défaut)

- **Criticité** : le rang dans l'ordre sûr (arrivés, engagés, ordre sûr, perdus).
- **Servi** : le plus critique, à chaque pas ; la poussée de D8 le fait avancer.
- **Les autres** proposent un pas sur un plus court chemin qui évite les buts de ceux qui les
  précèdent, et n'entrent sur leur but qu'après eux. Les conflits se règlent par D1 avec le
  rang.
- **Les règles écrites à la main**, retirées puis réécrites comme situations non coopératives
  réglées par le rang :
  - *face-à-face à venir* (D4 sur une arête) : ne pas entrer sur une arête occupée en sens
    inverse, ni visée en sens inverse par un plus critique, ni prise en sens inverse par la
    route du servi ;
  - *carrefour* (D4 sur un nœud) : n'entrer dans la zone d'un nœud que si personne n'y est ni
    n'y entre avant soi, et si l'arête de sortie n'est pas occupée en sens inverse.
  Ces règles ne font que restreindre les propositions (attendre est toujours sûr) : D10 tient.
  La route proche du servi n'a pas été remise.

Sur les 30 problèmes d'étude par configuration :

| version | total des coûts moyens | écarts à D10 |
|---|---|---|
| règle retenue (D9, sans D10) | **3 170** | (non vérifiés) |
| D10 sans les règles à la main | 3 263 sur 10 problèmes, face-à-face nombreux | — |
| D10, avec engagement seulement après ceux qui précèdent (`ENGAGE=1`) | 3 394 | quelques-uns |
| D10, poussées non vérifiées par D10 | 3 244 | 43 propositions non sûres (toutes de drones poussés), 13 arrivées hors ordre |
| **D10 à la lettre** (poussées vérifiées, arrivées après ceux qui précèdent) | 3 348 | **aucun** |

Aucune collision dans tous les cas.

**Bilan.** La règle D10 à la lettre fonctionne, est entièrement couverte (aucun écart), mais
coûte 6 % de plus que la règle retenue, surtout sur `3x3` (2 drones : 29,0 contre 18,0). La
cause est dans la théorie : `Accessible` interdit de **traverser** le but d'un drone qui
précède, même avant qu'il y soit arrivé. Un drone poussé devant le servi ne peut donc pas
passer par le but du servi, ce que la règle retenue autorise (c'était le premier défaut corrigé
à 2 drones). Pour que D10 ne coûte rien, il faut affiner D9 : permettre de traverser un but
encore libre quand on y passe avant son propriétaire.

## D11 : traverser un but avant son propriétaire (`AMAS/Drones.lean`)

D9 fait éviter à chaque drone, dès maintenant, les buts de tous ceux qui le précèdent. Or un
but ne coupe un chemin qu'une fois occupé (D5). D11 ne regarde que les buts occupés et les
arrivées annoncées.

| résultat | énoncé |
|---|---|
| `garde_sans_piege` | si chaque drone qui peut encore arriver, depuis sa position comme depuis son point visé, atteint son but en évitant les buts des drones arrivés ou qui annoncent leur arrivée à ce pas, alors aucun n'est coupé après le pas, quel que soit le choix de ceux qui bougent |
| `d10_suffit` | les propositions de D10 (ordre sûr, arrivées dans l'ordre) vérifient cette règle : D9 et D10 en sont un cas particulier, plus prudent |

Lecture en situations non coopératives : un drone qui annonce son arrivée la soumet aux
autres ; un drone que cette arrivée couperait la refuse, et l'arrivée attend. Le rang de
l'ordre sûr reste la criticité qui dit qui sert en premier, mais n'interdit plus de traverser
un but libre. Non couvert : qui doit céder quand une arrivée est refusée (le progrès).

### D11 dans `pousse.py` (option `D10=1 D11=1`, essai)

Chaque décision qui fixe le point d'un drone (pas du servi, drone poussé, autres drones) passe
par `d11_ok` : un pas ordinaire doit garder l'accès du drone à son but en évitant les buts des
arrivants ; une arrivée annoncée est refusée si elle coupe un drone de `V`, depuis son point
ou son point déjà fixé (NCS « arrivée qui coupe » : l'arrivée attend). Chaque couple (point,
arrivant) est vérifié au plus tard des deux décisions, donc le pas entier vérifie
`PasSansPiege`. La vérification à chaque pas (`D11:piege`) le confirme sur l'état réel.

Premier essai, D11 à la lettre (arrivants = arrivés et arrivées annoncées) : **3 504**, plus
mauvais que D10. Les traces (`3x3`, 3 drones) montrent toujours le même blocage : un drone
traverse le but libre de `a` pendant que `a` s'engage sur sa dernière arête par l'autre côté.
Le traversant doit ressortir par l'arête où `a` arrive en sens inverse (face-à-face, D4) ;
`a` ne peut pas arriver, car son arrivée couperait le traversant. Aucun des deux n'avance.
`Accessible` regarde la carte seule et ne voit pas le sens des arêtes occupées.

Correction, dans la théorie : les **engagés** (sur leur dernière arête, ou qui y entrent)
comptent parmi les arrivants. S'engager est alors l'annonce soumise au veto. Éviter plus de
buts est plus prudent : `PasSansPiege` reste vraie (`accessible_mono`), donc couvert.

Sur les 30 problèmes d'étude par configuration :

| version | 3x3 2 / 3 / 4 | aoba01 4 / 6 / 8 | shibuya 8 / 10 / 12 | total |
|---|---|---|---|---|
| règle retenue (D9) | 18,0 / 28,8 / 65,4 | 197,7 / 323,0 / 524,8 | 495,2 / 661,7 / 855,1 | **3 170** |
| D10 à la lettre | 29,0 / 45,2 / 127,4 | 201,2 / 317,4 / 512,8 | 516,8 / 706,9 / 891,3 | 3 348 |
| D11 à la lettre | 24,3 / 62,5 / 131,4 | 219,1 / 326,4 / 571,5 | 531,8 / 717,4 / 919,5 | 3 504 |
| D11, engagés comptés arrivants | 18,5 / 43,8 / 79,4 | 201,2 / 318,1 / 539,5 | 507,1 / 682,0 / 888,2 | 3 278 |

Aucune collision, aucun écart `D11:piege`.

**Bilan.** D11 récupère le cas à 2 drones (18,5 contre 29,0 pour D10) et gagne 2 % sur D10, mais
reste 3 % derrière la règle retenue, surtout sur `3x3` à 3 et 4 drones. Les échecs restants
sont des face-à-face où le servi s'engage sur l'arête dont un drone, qu'il vient de pousser dans
un cul-de-sac, a besoin pour ressortir. C'est le progrès (D4), que ni D9, ni D10, ni D11 ne
couvrent : la sûreté est démontrée, la vivacité ne l'est que pour le servi poussé (D8), sous
l'hypothèse que la poussée réussit.

## Progrès (D12 : dégager la chaîne de gêne du servi)

D11 tient : sur les 30 problèmes d'étude par configuration, aucun drone n'est jamais coupé
(D5). Restent les drones qui n'arrivent pas à temps. Classés au moment où chacun devient perdu :
85 dans un groupe interbloqué (D4), 273 immobiles depuis 10 pas sans être interbloqués
(retenus par les règles carrefour et sens, par D1 ou par le veto de D11), 124 en route mais
trop loin, 66 presque immobiles.

Les pas où la poussée du servi échoue ont été rejoués en relâchant les vérifications une à
une. Presque tous les échecs sont **physiques** : aucune poussée n'existe, même sans aucune
règle. Soit le servi n'a plus de route libre, soit il est gêné par un drone qu'on ne peut pas
écarter. Le servi change aussi 553 fois sans être arrivé, alors que D8 le suppose fixe.

En Lean (`AMAS/Drones.lean`, D12) : un drone non arrivé est **gêné** par un autre si l'un de
ses pas possibles mène à un point en conflit avec la position de cet autre. La chaîne de gêne
du servi est le plus petit groupe qui contient le servi et tous ceux qui gênent l'un de ses
membres.

| résultat | énoncé |
|---|---|
| `degager` | un groupe fermé pour la gêne est interbloqué (D4), ou l'un de ses membres non arrivés a un pas libre, en conflit avec la position d'aucun autre drone |
| `seul_avance` | ce pas, fait seul, est permis et forme un ensemble valide : il est sûr (D6) |
| `degager_ou_fige` | pour la chaîne du servi : ou bien un drone de la chaîne peut bouger maintenant, ou bien toute la chaîne est figée pour toujours, quelle que soit la règle |

Lecture en situations non coopératives : quand le servi ne peut pas avancer, sa criticité
passe le long de la chaîne de gêne au premier drone qui peut bouger. Non couvert : que ces pas
finissent par faire avancer le servi, puisqu'un drone dégagé peut gêner ailleurs ou revenir.

Dans `pousse.py` (option `D10=1 D11=1 D12=1`, essai) : quand la poussée du servi échoue, le
drone de la chaîne le plus proche du servi qui a un pas libre le fait. Ce pas respecte aussi
D11 et la règle de sens. Il sort d'abord de la route du servi, sinon il va vers son but.

| version | 3x3 2 / 3 / 4 | aoba01 4 / 6 / 8 | shibuya 8 / 10 / 12 | total |
|---|---|---|---|---|
| règle retenue (D9) | 18,0 / 28,8 / 65,4 | 197,7 / 323,0 / 524,8 | 495,2 / 661,7 / 855,1 | **3 170** |
| D11, engagés comptés arrivants | 18,5 / 43,8 / 79,4 | 201,2 / 318,1 / 539,5 | 507,1 / 682,0 / 888,2 | 3 278 |
| D11 + D12 | 18,5 / 38,4 / 78,7 | 199,1 / 315,3 / 529,6 | 506,1 / 677,0 / 885,8 | 3 248 |

Aucune collision. Le pas libre sert 70 fois. Dans 686 pas d'échec du servi, sa chaîne est
**déjà figée**. Par D4, rien ne la fera plus bouger : le mal est fait plus tôt.

**Bilan.** D12 est démontré et appliqué, mais il ne répare que peu, parce que l'essentiel des
échecs est un interblocage déjà formé. Le levier suivant est la prévention : refuser le pas qui
rend un interblocage **inévitable**. Le cas typique est celui de deux drones engagés en sens
inverse sur une même arête, sans demi-tour possible : ils ne sont pas encore interbloqués au
sens de D4, mais ils le seront. Il faudrait le démontrer en Lean (trajectoires forcées) avant
de l'écrire en Python.

## D13 : prévenir l'interblocage inévitable (`AMAS/Drones.lean`)

D4 ne voit que l'interblocage présent. Deux drones engagés en sens inverse sur une même arête
ne sont pas encore interbloqués, mais ils le seront. D13 prend un groupe `S` de drones et
toutes les configurations que ses membres peuvent **joindre** en bougeant entre eux sans
conflit, comme si les autres drones n'existaient pas. Les autres drones ne peuvent que retirer
des pas.

| résultat | énoncé |
|---|---|
| `execution_valide` | une exécution de la règle de réservation (D1) est une exécution par ensembles valides (D6) : ce qui suit vaut pour les deux, donc pour la poussée |
| `reste_joignable` | dans toute exécution, les positions des membres de `S` restent joignables depuis l'état de départ |
| `condamne_jamais` | si aucune configuration joignable ne met `d` sur son but, `d` n'arrive jamais, quelle que soit la règle |

Lecture en situations non coopératives : un pas après lequel un drone devient **condamné** est
refusé (NCS « pas qui condamne »). Attendre ne condamne personne de nouveau, puisque l'état ne
change pas. Le test se calcule exactement : on explore en largeur les configurations du groupe,
qui sont en nombre fini. Les drones arrivés y sont des obstacles fixes.

D4 n'est **pas** un cas particulier de D13. Sous D6, un groupe interbloqué au sens de D4 peut
tourner en bloc, chacun prenant la place que l'autre libère au même pas. Le test de D13 tient
compte de ces rotations.

Non couvert : le choix du groupe. Le test est exact pour un groupe donné, mais un drone qu'aucun
petit groupe ne condamne peut l'être par un plus grand. En Python, il faudra borner la taille
du groupe et l'exploration. Une borne atteinte compte comme « non condamné », ce qui reste sûr
pour la théorie mais peut manquer des cas.

## D14 et la politique minimale (`minimale.py`)

Les règles s'étaient empilées : sens, carrefour, route proche du servi, route « sûre », poussée
en deux temps, exception du drone qui précède un engagé. Aucune n'est un théorème, et la règle
retenue (3 170, mesurée à 3 129) est justement la moins couverte. On repart donc de la théorie
seule.

En Lean (D14), un pas est **admissible** s'il est permis, si ceux qui bougent forment un
ensemble valide (D6), si chaque drone de `V` garde l'accès à son but en évitant les buts des
arrivants et des engagés (D11), et s'il ne condamne personne de nouveau (D13).

| résultat | énoncé |
|---|---|
| `pas_admissible` | un pas admissible garde l'absence de conflit et l'absence de piège |
| `attendre_admissible` | attendre est toujours admissible : la politique est toujours définie |
| `execution_admissible` | une exécution de pas admissibles reste sans conflit ni piège, et c'est une exécution par ensembles valides, où D13 s'applique |

`minimale.py` sépare deux choses :

- les **contraintes** (`admissible`) : exactement `PasAdmissible`, et rien d'autre ;
- les **choix** (`decide`), faits par criticité parmi les pas admissibles :
  - la criticité est le rang dans l'ordre sûr (D10) ;
  - le servi avance en poussant (D8) ;
  - sinon, le premier drone de sa chaîne de gêne fait un pas libre (D12) ;
  - puis les autres avancent, du plus critique au moins critique, sur un plus court chemin.

D14 dit que ces choix ne touchent à aucune garantie.

Hors théorie : `V` exclut les drones perdus, ce qui dépend de la limite de 100 pas. Plusieurs
grandeurs sont bornées : la profondeur des poussées (8), le nombre de poussées essayées (40),
les groupes de D13 (2 drones mobiles, plus les drones arrivés comme obstacles) et l'exploration
de D13 (400 configurations). Une borne atteinte ne refuse rien de plus.

Sur les 30 problèmes d'étude par configuration :

| version | 3x3 2 / 3 / 4 | aoba01 4 / 6 / 8 | shibuya 8 / 10 / 12 | total |
|---|---|---|---|---|
| réservation seule | | | | 3 568 |
| règle retenue (D9 et règles à la main) | 18,0 / 28,8 / 65,4 | 197,7 / 323,0 / 524,8 | 495,2 / 661,7 / 855,1 | **3 170** |
| D11 + D12 dans `pousse.py` | 18,5 / 38,4 / 78,7 | 199,1 / 315,3 / 529,6 | 506,1 / 677,0 / 885,8 | 3 248 |
| **politique minimale (D14)** | 17,8 / 34,5 / 77,3 | 212,8 / 347,7 / 579,9 | 540,0 / 714,0 / 928,6 | 3 453 |
| politique minimale sans D13 | 29,0 / 62,5 / 103,1 | 215,8 / 355,7 / 580,2 | 548,5 / 719,5 / 940,1 | 3 554 |

Aucune collision. Aucun pas non admissible : chaque pas joué est revérifié sur l'état réel.

**Bilan.** La politique minimale est entièrement couverte, à ses bornes près. Elle fait mieux
que la réservation seule et que la règle retenue à 2 drones sur `3x3` (17,8 contre 18,0). Elle
coûte 9 % de plus que la règle retenue au total, surtout sur `aoba01` et `shibuya`, où le
servi reste immobile souvent. D13 remplace bien les règles de sens et de carrefour sur `3x3` :
sans lui, le coût passe de 17,8 à 29,0 à 2 drones. Les 9 % d'écart mesurent ce qu'apportaient
les règles à la main, sans que l'on sache encore laquelle.

## Vers une forme locale : D15, verrous de but (`AMAS/Drones.lean`)

But : que chaque drone décide avec ce qu'il perçoit autour de lui sur le réseau et ce qu'il
stocke, l'information passant de drone en drone. Dans la politique minimale, la sûreté (D1,
D6), la chaîne de gêne (D12) et le test de D13 sont déjà locaux. Restent globaux la criticité
(le rang dans l'ordre sûr) et le veto de D11, qui demande au drone qui arrive de savoir s'il
coupe quelqu'un n'importe où sur la carte.

D15 remplace ce veto par une contrainte **stockée chez le propriétaire du but** :

- le propriétaire tient un registre des drones inscrits, ceux qui comptent passer par son but ;
- un dépendant tient une croyance : il a reçu l'accusé d'inscription et ne s'est pas encore
  désinscrit ;
- **dépendre** : depuis sa position comme depuis son point visé, un drone atteint son but en
  évitant le but de tout drone chez qui il ne se croit pas inscrit. Il n'a pas besoin de savoir
  qui est arrivé ;
- **arriver** : un propriétaire n'entre sur son but qu'avec un registre vide.

| résultat | énoncé |
|---|---|
| `verrous_pas`, `verrous_sans_piege` | avec les invariants du protocole, ces deux règles locales donnent la règle de D11 : aucun drone n'est coupé après le pas |
| `verrous_invariants` | le protocole garde les invariants (une croyance est couverte par le registre ; un drone arrivé n'a personne d'inscrit) si le propriétaire ne retire une inscription qu'après la désinscription, si une croyance ne naît que d'un accusé, et si un drone arrivé n'inscrit plus personne |
| `verrous_depart` | registres et croyances vides vérifient les invariants |
| `avance_locale` | la règle de réservation (D1) est locale : la décision d'un drone ne dépend que des drones en conflit avec son point visé |

Les théorèmes ne font **aucune hypothèse de délai**. Un message lent fait attendre, il ne rend
rien dangereux. Un réseau de communication coupé en deux fait attendre, sans plus.

Hypothèse : les buts de tous sont connus de tous, donnés avec la mission au départ.

Non couvert : la criticité locale, ce qu'il reste à parcourir plus ce qui est hérité, et son
échange entre voisins. Le cadre général contient `locale_globale` (aider le plus critique de
son voisinage suffit) et l'élection d'`AutoStabilisation` (agir à plusieurs en même temps),
qui restent à instancier pour les drones. Le progrès n'est pas couvert non plus.

## D16 : criticité locale, échangée et héritée (`AMAS/Drones.lean`)

Chaque drone calcule seul une **clé** de criticité, par exemple ce qu'il lui reste à parcourir,
avec un numéro pour départager. Un drone en **bloque** un autre s'il le gêne (D12) ou s'il est
inscrit chez lui (D15). Le bloqueur **hérite** de la criticité de celui qu'il bloque.
L'héritage passe par messages, de voisin en voisin : à chaque tour, chacun garde le maximum de
sa valeur et de celles des drones qu'il bloque.

| résultat | énoncé |
|---|---|
| `herite_tour` | un tour ne demande que les valeurs des drones que l'on bloque (localité), et ne fait que monter |
| `herite_atteinte` | la valeur est toujours la clé d'un drone qui atteint le drone par une chaîne de blocages : elle ne surestime jamais, un message en retard fait seulement sous-estimer |
| `herite_chaine` | si la chaîne du drone `m` jusqu'à `d` tient en `k` tours, `d` connaît au moins la clé de `m` après `k` tours |
| `heritier_gagne` | une fois sa chaîne parcourue, tout drone de la chaîne de blocage du plus critique porte sa clé, strictement plus grande que la valeur de tout drone hors de sa chaîne |
| `rang_herite` | le rang « valeur héritée, puis numéro » n'a pas d'ex aequo, et l'héritier a le plus grand rang |

Avec ce rang, la règle de réservation (D1), qui est locale (D15), donne la priorité à la chaîne
du plus critique dans chaque conflit avec un autre drone, sans que personne connaisse l'état
global. C'est la criticité de D10 et le dégagement de D12, rendus locaux.

Non couvert :

- le progrès ;
- le nombre de tours de messages par pas : si la chaîne n'est pas parcourue avant la décision,
  la priorité arrive en retard, mais sans danger, la sûreté venant de D1, D6 et D15.

## Politique locale (`localite.py`)

Chaque drone ne voit que ses voisins sur le réseau, à moins de `PERC` points pour la perception
et de `COMM` points pour la communication. Le reste lui arrive par messages, un saut par tour,
`TOURS` tours par pas. Il stocke son registre (D15), ses croyances, ses demandes, et les buts
qu'il sait occupés. Les contraintes sont celles de la théorie :

- **dépendre et arriver** (D15) ;
- **déclarations de départ** (D15) : un propriétaire n'arrive qu'après avoir reçu la
  déclaration de tous ;
- **pas sûrs** : ensemble valide (D6) ;
- **ne condamner personne** (D13).

Les choix se font par criticité héritée (D16) : clé = ce qu'il reste à faire, plus on est près
de finir plus on est critique ; à valeur égale, celui qui hérite passe avant. Un drone qui gêne
le pas voulu d'un autre se dégage par un pas libre (D12).

**Ajouté en Lean pendant l'écriture.** Au premier essai, 111 pas comptaient un drone
réellement coupé de son but. Au départ, personne n'est inscrit, et un propriétaire pouvait
arriver avant de recevoir la demande d'un drone qu'il coupait. Les **déclarations** corrigent
ce défaut, démontrées avant d'être codées : `declares_pas`, `declares_invariants`,
`declares_depart`. Chaque drone déclare au départ à chaque propriétaire s'il passera par son
but, et se croit inscrit dès l'envoi.

**Corrigé dans le code pendant l'écriture**, chaque fois après une trace :

- le groupe de D13 est le même avant et après le pas (le drone et ses 2 voisins les plus
  proches) ; c'est un choix permis, D13 valant pour tout groupe ;
- l'héritage par le registre joue dès l'inscription, comme dans `Bloque` (le code le
  restreignait au moment de l'arrivée) ;
- l'arbitrage se fait par ensemble valide dans l'ordre de criticité, et non par la règle de
  réservation (D1) ; un drone y perdait contre un voisin qui ne pouvait pas bouger lui-même ;
- le dégagement de D12 se fait aussi pour le plus critique, si son pas est refusé.

Sur les 30 problèmes d'étude par configuration :

| version | 3x3 2 / 3 / 4 | aoba01 4 / 6 / 8 | shibuya 8 / 10 / 12 | total |
|---|---|---|---|---|
| politique minimale (globale) | 17,8 / 34,5 / 77,3 | 212,8 / 347,7 / 579,9 | 540,0 / 714,0 / 928,6 | 3 453 |
| réservation seule | | | | 3 568 |
| locale, `COMM` = 10 points | 36,8 / 82,3 / 139,5 | 397,4 / 593,2 / 800,0 | 800,0 / 1000,0 / 1200,0 | 5 049 |
| locale, `COMM` = 30 points | 23,6 / 79,0 / 139,5 | 273,7 / 376,8 / 633,3 | 616,7 / 783,3 / 1005,2 | 3 931 |
| locale, communication sans limite | 23,6 / 79,0 / 139,5 | 240,2 / 363,7 / 627,8 | 576,6 / 746,4 / 991,6 | 3 788 |

Aucune collision et **aucun écart à la théorie**, dans tous les cas, y compris pour la
vérification d'en haut de D11, D13 et D15.

**Bilan.**

1. *Le prix de la communication.* Avec 10 points de portée, aucun drone n'arrive sur
   `shibuya` : le réseau des drones est coupé en morceaux, les déclarations n'atteignent pas
   tous les propriétaires, et un propriétaire n'arrive qu'après les avoir toutes. C'est le prix
   exact de la sûreté sans connaissance globale. Un drone qu'on n'a jamais entendu peut
   dépendre de vous.
2. *Le prix de la politique.* Même sur `3x3`, où la portée ne joue pas, et même sans limite de
   communication, le coût est bien plus haut que celui de la politique minimale. Les verrous
   sont plus stricts que D11. Un drone s'inscrit chez tous les propriétaires des buts sur son
   plus court chemin, même s'il pourrait passer ailleurs. Un propriétaire attend donc des
   dépendants lointains. Par ailleurs, il n'y a pas de poussée.

Non couvert : le progrès ; le choix des groupes de D13 ; la limite de 100 pas.

### Registres stockés aux nœuds-buts (`STOCKAGE=noeud`)

Le registre et les déclarations d'un propriétaire sont stockés au nœud de son but, et non chez
lui. Les nœuds du réseau relaient les messages : un nœud parle à ses voisins sur le graphe, et
aux drones à moins de `COMM` points. Le nœud-but reçoit les inscriptions, les déclarations et
les retraits, et y répond. Le propriétaire lit le registre en arrivant, puisqu'il est alors
contre le nœud. **La théorie n'a pas à changer** : `Protocole` et `ProtocoleDeclare` décrivent
comment le registre évolue, pas où il est stocké. Le graphe des nœuds est d'un seul tenant, donc
toute déclaration finit par arriver.

| version (30 problèmes d'étude) | 3x3 2 / 3 / 4 | aoba01 4 / 6 / 8 | shibuya 8 / 10 / 12 | total |
|---|---|---|---|---|
| nœuds, `COMM` = 10 points | 23,6 / 79,0 / 139,5 | 240,2 / 363,8 / 625,5 | 576,7 / 746,6 / 993,2 | 3 788 |
| nœuds, `COMM` = 30 points | identique à la communication sans limite | | | 3 788 |
| drones, communication sans limite (rappel) | 23,6 / 79,0 / 139,5 | 240,2 / 363,7 / 627,8 | 576,6 / 746,4 / 991,6 | 3 788 |

Aucune collision et aucun écart à la théorie. **Le prix de la portée disparaît** : avec 10
points, on obtient ce que donnait une communication sans limite (5 049 si les registres sont
chez les drones). Il reste le prix de la politique (3 788 contre 3 453 pour la minimale).

Non couvert, dans les deux modes : l'héritage de criticité par le registre (`Bloque`) est lu
directement. Avec les nœuds, il peut passer par eux ; chez les drones, ce raccourci n'est pas
local.

### Moins d'inscriptions (`INSCRIPTION=necessaire`)

Un drone ne s'inscrit plus chez tous les propriétaires des buts de son plus court chemin, mais
seulement chez ceux dont la zone est traversée par un chemin qui en traverse le moins possible
(puis le plus court). Il évite les zones des autres buts : son pas suit les distances hors de
ces zones. C'est exactement ce que `Dependre` demande, donc **un choix sans nouvelle théorie**.

| version (30 problèmes d'étude, nœuds, `COMM` = 10) | 3x3 2 / 3 / 4 | aoba01 4 / 6 / 8 | shibuya 8 / 10 / 12 | total |
|---|---|---|---|---|
| inscriptions sur le chemin | 23,6 / 79,0 / 139,5 | 240,2 / 363,8 / 625,5 | 576,7 / 746,6 / 993,2 | 3 788 |
| inscriptions nécessaires | 23,5 / 62,5 / 99,4 | 225,6 / 378,5 / 606,3 | 578,2 / 769,5 / 983,0 | 3 727 |
| politique minimale (globale, rappel) | 17,8 / 34,5 / 77,3 | 212,8 / 347,7 / 579,9 | 540,0 / 714,0 / 928,6 | 3 453 |

Aucune collision, aucun écart à la théorie. Le gain est net sur `3x3`, où les buts sont serrés
et les propriétaires attendaient. Sur `shibuya 10`, il est négatif : éviter les buts allonge
les chemins. Le choix entre détour et inscription n'est pas fait par criticité : le chemin
traverse toujours le moins de buts possible.

### Détour ou inscription, par criticité (`INSCRIPTION=critique`), et marques stigmergiques

**Le choix.** S'inscrire chez a, c'est le faire attendre s'il arrive avant que l'on soit sorti
de la zone de son but. Faire un détour coûte au drone lui-même. Les deux se mesurent en pas.
Traverser la zone de a et en sortir au pas l retarde a de max(0, l − r_a), s'il lui reste r_a
pas : c'est la criticité que l'on inflige à a. Le drone prend le chemin qui minimise sa propre
longueur plus ces retards, et s'inscrit chez les propriétaires des zones qu'il traverse. Ses
pas évitent les autres zones (`Dependre`).

**La stigmergie.** Chaque drone dépose là où il est une marque : ce qu'il lui reste à faire, et
quand. Les porteurs (drones, et nœuds avec `STOCKAGE=noeud`) gardent la marque la plus récente
de chaque propriétaire et la passent à leurs voisins, un saut par tour. Un drone lit les
marques de ses porteurs et les vieillit de leur âge. Une marque inconnue compte pour 0, au plus
prudent pour le propriétaire.

**La distance comme composante de la criticité.** Elle entre deux fois :

- *dans le retard infligé*, par r_a et l, qui sont des distances sur le réseau ;
- *dans la marque*, qui vieillit d'un tour par saut : un propriétaire lointain est vu avec du
  retard.

**La théorie.** Les marques ne servent qu'aux choix (où s'inscrire). Les contraintes passent
toujours par le registre et ses messages (`Protocole`, `ProtocoleDeclare`, `Dependre`,
`Arriver`). Une marque fausse ou vieille ne peut donc rien casser. Aucune nouvelle théorie.

| version (30 problèmes d'étude, `COMM` = 10) | 3x3 2 / 3 / 4 | aoba01 4 / 6 / 8 | shibuya 8 / 10 / 12 | total |
|---|---|---|---|---|
| nœuds, inscriptions sur le chemin | 23,6 / 79,0 / 139,5 | 240,2 / 363,8 / 625,5 | 576,7 / 746,6 / 993,2 | 3 788 |
| nœuds, inscriptions nécessaires | 23,5 / 62,5 / 99,4 | 225,6 / 378,5 / 606,3 | 578,2 / 769,5 / 983,0 | 3 727 |
| **nœuds, par criticité** | 23,5 / 38,4 / 94,8 | 202,6 / 363,6 / 604,6 | 543,8 / 705,3 / 966,4 | **3 543** |
| drones, par criticité | 36,6 / 38,4 / 94,8 | 398,5 / 598,3 / 800,0 | 800,0 / 1000,0 / 1200,0 | 4 967 |
| politique minimale (globale, rappel) | 17,8 / 34,5 / 77,3 | 212,8 / 347,7 / 579,9 | 540,0 / 714,0 / 928,6 | 3 453 |

Aucune collision et aucun écart à la théorie. Le choix par criticité gagne partout sur les deux
règles fixes. Avec les registres aux nœuds, il passe devant la politique minimale sur
`aoba01 4` et `shibuya 10`, et reste à 3 % d'elle au total, sans aucune vue globale. Avec les
registres chez les drones, la portée bloque toujours `shibuya`.

## Mesure sur la graine réservée 8000 (16 décembre 2026)

Une seule mesure, après le commit `d324f4a`, sans réglage ensuite. Graine **8000**, jamais
utilisée. 100 problèmes par configuration, les mêmes pour les six politiques. La politique
locale est mesurée telle que fixée dans `mesure.py` : registres aux nœuds, choix par
criticité, portée de 10 points.

| carte, drones | AMAS (`pousse.py`) | minimale | locale | AI_Baseline | réservation seule | hasard |
|---|---|---|---|---|---|---|
| 3x3, 2 | 18,8 | 18,7 | **17,9** | 19,4 | 42,5 | 140,6 |
| 3x3, 3 | **34,8** | 43,1 | 47,3 | 35,1 | 103,6 | 242,0 |
| 3x3, 4 | 74,1 | 93,4 | 104,0 | **67,2** | 173,1 | 371,4 |
| aoba01, 4 | **191,8** | 211,2 | 205,6 | 199,6 | 214,2 | 366,8 |
| aoba01, 6 | **334,9** | 375,1 | 385,7 | 353,9 | 374,4 | 567,1 |
| aoba01, 8 | **519,6** | 561,4 | 592,3 | 530,9 | 542,2 | 779,5 |
| shibuya, 8 | **503,9** | 547,4 | 548,5 | 540,2 | 555,2 | 780,2 |
| shibuya, 10 | **658,1** | 722,9 | 718,7 | 717,4 | 717,2 | 988,4 |
| shibuya, 12 | **825,8** | 903,9 | 918,9 | 904,7 | 895,6 | 1 185,8 |
| **total** | **3 162** | 3 477 | 3 539 | 3 368 | 3 618 | 5 422 |

Aucune collision, sauf pour la politique au hasard, et aucun écart à la théorie pour les
trois AMAS.

- **L'AMAS retenu** confirme la graine 7000 : 6,1 % de moins qu'`AI_Baseline` (6,4 % en 7000).
- **La politique locale** confirme l'étude (3 539 contre 3 543). Elle reste 1,8 % au-dessus de
  la minimale, qui a la vue globale, et 5 % au-dessus d'`AI_Baseline`. C'est le prix de
  règles sûres sans vue globale, et sans poussée.
- **Temps de calcul.** La politique locale est la plus lente : 1,1 s par épisode à 12 drones,
  car elle simule les messages.

## D17 : plans dans l'espace-temps, criticité temporelle (`temporelle.py`)

Les contraintes de D11, D13 et D15 sont statiques : un but est-il sur la route, un drone
peut-il encore arriver ? Elles ignorent *quand* chacun passe, et refusent des plans que
l'optimum utilise. Ici, chaque drone tient un **plan** : le point qu'il réserve à chaque pas,
jusqu'à la limite de 100 pas.

**En Lean d'abord** (`AMAS/Drones.lean`, section `Plans`) :

| résultat | énoncé |
|---|---|
| `plans_valides` | des plans permis et compatibles (aucune paire de réservations en conflit au même pas) donnent une exécution par ensembles valides (D6), sans conflit |
| `arrivee_tenue` | un plan qui atteint le but au pas T y reste : le but n'est un obstacle qu'à partir de T |
| `inserer` | remplacer son plan par un plan qui évite les réservations des autres garde la compatibilité |
| `garder_plan` | la suite du plan courant reste valide : replanifier ne peut pas échouer |
| `par_rang` | des plans qui évitent chacun ceux des plus critiques sont compatibles |

Le piège de D5 n'a plus besoin de registre ni de règle d'arrivée : un drone n'arrive au pas T
que si personne ne réserve son but à un pas ≥ T. Un autre drone peut donc traverser ce but
avant. D13 n'est plus une contrainte : un drone peut céder jusqu'à ne pas arriver, si cela coûte
moins aux autres.

**Les choix, par criticité temporelle.** Le coût d'un plan est son pas d'arrivée, ou 100. À
chaque pas :

1. *Améliorer.* Chaque drone cherche (A* dans l'espace-temps) un meilleur plan qui évite les
   réservations des autres, et le prend s'il coûte moins (`inserer`). Sinon il garde le sien
   (`garder_plan`).
2. *Demander de céder.* La criticité d'un drone est ce que les autres lui font perdre : le coût
   de son plan moins celui de son plan s'il était seul. Du plus critique au moins critique, un
   drone calcule son meilleur plan en ignorant les drones non arrivés. Ceux qu'il gêne
   replanifient autour de lui, et l'échange n'est retenu que si le coût total baisse. C'est
   « le moins critique cède », avec pour criticité le coût de céder, en pas.

Au départ, chacun reste sur place, puis planifie à son tour, du plus proche au plus loin.

Sur les 30 problèmes d'étude par configuration :

| version | 3x3 2 / 3 / 4 | aoba01 4 / 6 / 8 | shibuya 8 / 10 / 12 | total |
|---|---|---|---|---|
| AMAS retenu (`pousse.py`) | | | | 3 170 |
| politique minimale | 17,8 / 34,5 / 77,3 | 212,8 / 347,7 / 579,9 | 540,0 / 714,0 / 928,6 | 3 453 |
| temporelle, un tour de demandes par pas | 17,3 / 26,3 / 44,2 | 158,0 / 246,6 / 388,6 | 432,0 / 556,3 / 708,2 | 2 578 |
| **temporelle**, demandes jusqu'au point fixe | 17,3 / 26,2 / 44,2 | 156,8 / 246,3 / 390,2 | 431,3 / 555,2 / 704,5 | **2 572** |
| temporelle sans demande de céder (étude) | 17,3 / 27,2 / 56,9 | 166,4 / 278,8 / 448,7 | 453,6 / 604,4 / 767,4 | 2 821 |

Aucune collision, aucun pas infidèle au modèle, aucun écart à D17. Les drones arrivent bien
plus souvent : 80 % à 12 drones sur `shibuya`, contre 60 % pour l'AMAS retenu. La demande de
céder par criticité gagne 8,6 % sur la planification seule. Temps : 1,6 s par épisode au plus
(`shibuya`, 12 drones).

À chaque pas, les demandes recommencent tant qu'un échange a eu lieu. Cela s'arrête, car chaque
échange baisse le coût total, entier et positif.

**Où se perd ce qui reste.** L'écart au plancher (chaque drone seul : 2 184) vient presque tout
entier des drones qui n'arrivent pas. Par exemple, sur `shibuya` à 12 drones, 71 non-arrivées
pour un écart de 117 par problème. À la fin, la plupart sont **coupés par l'arrivée d'un autre** :
52 sur 66 à 12 drones sur `shibuya`, 45 sur 45 à 8 drones sur `aoba01`. Une arrivée est un
obstacle définitif, que rien ne fait payer à celui qui arrive. Trois essais n'y changent presque
rien :

| essai | total |
|---|---|
| première planification du plus loin au plus proche | 2 568 |
| criticité d'un drone perdu = 100 + ce qu'il lui reste | 2 587 |

**Faire payer l'arrivée** (`PRIX=1`, option d'étude). Le drone qui arrive au pas T paie, dans
sa criticité, ce que son but bloqué coûte aux autres. Pour chaque drone pas encore arrivé, on
prend la hausse de son arrivée au plus tôt depuis sa position prévue au pas T, plafonnée à 100.
L'A* minimise T plus ce prix. Résultat : 2 590 contre 2 572, **pas de gain**. Au moment de
chaque arrivée qui coupe un drone qui pouvait encore arriver (22 fois à 8 drones sur
`aoba01`), le prix était bien positif (de 2 à 46). Mais le drone coupé attend sur une arête qui
mène au but du propriétaire. Le propriétaire, lui, est au bout de sa dernière arête : il ne
peut ni faire demi-tour ni attendre sans bloquer l'autre. L'arrivée y est inévitable, et le
prix vient trop tard. La décision qui comptait était antérieure : entrer sur une arête sans
retour. C'est une affaire de plans joints, pas de prix au dernier moment.

**Négociation de groupe** (`GROUPE=1`, par défaut). Quand un drone demande de céder, le groupe
qu'il forme avec ceux qu'il gêne replanifie ensemble, dans quatre ordres :

- lui d'abord ;
- lui en dernier ;
- le plus en retard d'abord ;
- le plus avancé d'abord.

Dans un ordre, chacun évite les réservations de tous, sauf celles des membres qui viennent
après lui : chaque ordre est un `par_rang`. On retient l'ordre de moindre coût total, s'il
baisse.

| version (30 problèmes d'étude) | 3x3 2 / 3 / 4 | aoba01 4 / 6 / 8 | shibuya 8 / 10 / 12 | total |
|---|---|---|---|---|
| un seul ordre (le demandeur d'abord) | 17,3 / 26,2 / 44,2 | 156,8 / 246,3 / 390,2 | 431,3 / 555,2 / 704,5 | 2 572 |
| **groupe, quatre ordres** | 17,3 / 26,2 / 44,1 | 154,6 / 243,7 / 386,5 | 430,0 / 553,7 / 695,8 | **2 552** |

Le gain est de 0,8 %. Il n'y a aucune collision ni aucun écart à D17. Temps : 2,2 s par
épisode au plus.

Non couvert :

- **La localité.** La table des réservations est lue sans délai, comme si elle était partout à
  la fois. Il faudra la stocker aux nœuds, avec un protocole de validation des réservations
  (comme D15) avant de l'exécuter.
- **Le calcul.** Celui des plans et des criticités est fait en Python.
- **La mesure.** Rien n'est encore mesuré sur une graine réservée (prochaine : 9000).

## Mesure sur la graine réservée 9000 (16 décembre 2026)

Une seule mesure, après le commit `e8ba67c`, sans réglage ensuite. Graine **9000**, jamais
utilisée. 100 problèmes par configuration, les mêmes pour toutes les politiques. Coût moyen par
problème (part des drones arrivés).

| carte, drones | **temporelle** (D17) | AMAS retenu (`pousse.py`) | AI_Baseline | réservation seule | hasard |
|---|---|---|---|---|---|
| 3x3, 2 | **17,0** (100 %) | 19,5 (99,5 %) | 19,1 (100 %) | 40,2 | 130,8 |
| 3x3, 3 | **26,9** (99,7 %) | 31,8 (99,3 %) | 36,8 (98,3 %) | 83,8 | 241,7 |
| 3x3, 4 | **42,3** (98 %) | 70,3 (93,5 %) | 70,1 (92,7 %) | 159,5 | 366,4 |
| aoba01, 4 | **159,8** (97,3 %) | 191,7 (88 %) | 207,7 (82,8 %) | 220,3 | 370,4 |
| aoba01, 6 | **263,0** (92,5 %) | 344,1 (76,8 %) | 352,2 (70 %) | 361,1 | 573,4 |
| aoba01, 8 | **381,6** (86 %) | 530,9 (60,3 %) | 538,7 (55,4 %) | 557,9 | 772,4 |
| shibuya, 8 | **423,9** (93 %) | 487,1 (75 %) | 528,2 (64 %) | 539,9 | 781,5 |
| shibuya, 10 | **551,2** (88,6 %) | 655,7 (68,2 %) | 713,2 (55,2 %) | 725,3 | 987,1 |
| shibuya, 12 | **659,4** (86,2 %) | 807,5 (62,4 %) | 867,0 (49,8 %) | 871,0 | 1 187,1 |
| **total** | **2 525** | 3 139 | 3 333 | 3 559 | 5 411 |

La politique temporelle coûte **24 % de moins qu'`AI_Baseline`** au total, et fait mieux dans
les 9 configurations. Elle coûte 20 % de moins que l'AMAS retenu. Aucune collision, aucun écart
à D17. Sur l'étude, elle coûtait 2 552 : la mesure confirme, sans surajustement visible.

Ramené au score de la compétition (30 problèmes, répartis 3 / 4 / 3), cela donne environ
0,76 fois `AI_Baseline`, soit environ **8 630** sur l'échelle du classement public du 16
décembre. Ce serait la 7ᵉ place, à environ 4,5 % du groupe de tête (8 255). Les problèmes
cachés ne sont pas les nôtres : c'est une estimation par le rapport à `AI_Baseline`.

Temps : 1,7 s par épisode au plus (`shibuya`, 12 drones), en Python.

## D18 : la table de réservations, locale (`temporelle.py`, `LOCALE=1`)

D17 supposait une table de réservations commune. Ici, elle est répartie : chaque point a un
nœud d'attache. Réserver un point p au pas t, c'est écrire une **marque** au nœud d'attache de
chaque point en conflit avec p, *puis* lire le nœud d'attache de p. La réservation réussit si
l'on n'y trouve la marque d'aucun autre drone, et ses marques sont retirées sinon.

**En Lean d'abord** (`AMAS/Drones.lean`, section `Locale`) :

| résultat | énoncé |
|---|---|
| `ecrire_puis_lire` | deux drones ne réussissent jamais deux réservations en conflit au même pas, quels que soient les délais et l'ordre des événements. Chaque nœud répond pour lui seul ; il n'y a ni verrou global ni horloge commune |
| `reservations_locales` | des plans dont chaque point a été réservé avec succès sont compatibles : D17 s'applique |

Ce qu'un drone a lu pour calculer son plan n'entre dans aucune hypothèse. Une vue en retard ne
peut que faire échouer une réservation, et le drone garde alors son plan (`garder_plan`). Non
couvert : la vivacité (deux drones peuvent échouer tous les deux).

**La simulation.**

- *Les vues.* Chaque drone décide sur une vue des réservations des autres vieille de `RETARD`
  pas. Ses propres réservations sont à jour. Tous décident en même temps.
- *La validation.* Ses changements (son plan, et ceux du groupe qui cède) sont validés contre la
  table, comme le protocole.
- *Le refus.* Un refus renvoie les réservations en conflit, et le drone réessaie avec elles
  (`ESSAIS` = 3 fois par pas).
- *Le départ.* Pas de première planification à tour de rôle : chacun part de « rester ».

| version (30 problèmes d'étude) | 3x3 2 / 3 / 4 | aoba01 4 / 6 / 8 | shibuya 8 / 10 / 12 | total |
|---|---|---|---|---|
| table commune (D17) | 17,3 / 26,2 / 44,1 | 154,6 / 243,7 / 386,5 | 430,0 / 553,7 / 695,8 | 2 552 |
| **locale, vue d'un pas de retard** | 17,4 / 27,0 / 53,8 | 163,3 / 253,1 / 393,2 | 440,3 / 571,1 / 726,8 | **2 646** |
| locale, vue de cinq pas de retard | 17,4 / 27,0 / 59,5 | 161,8 / 253,1 / 400,9 | 444,1 / 580,9 / 754,2 | 2 699 |
| locale, un pas de retard, sans réessai après un refus (étude) | 23,1 / 49,4 / 88,4 | 172,1 / 265,4 / 405,6 | 452,8 / 585,2 / 735,3 | 2 777 |

Aucune collision, aucun pas infidèle, aucun écart à D17. Le prix de la localité est de 3,7 %
avec un pas de retard, et de 5,8 % avec cinq. C'est encore 17 % de moins que l'AMAS retenu,
qui a la vue globale. Ce que le refus apprend compte : sans réessai, le départ simultané coûte
cher (`3x3` à 4 drones : 88 contre 54). Temps : 4 à 6 s par épisode à 12 drones, en Python.

**Ne plus se garer sans négocier ?** Le diagnostic dit non. Sur 10 problèmes d'étude à 8
drones sur `aoba01` et 10 à 12 drones sur `shibuya`, les drones garés (plan sans arrivée)
demandent bien de céder : 95 demandes, par groupes de 3 à 4 drones. 33 sont acceptées, une
seule échoue faute d'ordre valide, et 61 sont refusées parce qu'elles coûtent plus au total.
Elles coûtent plus parce qu'à ce moment, le drone garé n'arriverait que tard : avec le plafond
de 100, il gagne peu, et les autres perdent davantage. C'est l'objectif de la compétition qui
tranche, pas un défaut de la négociation.

**Plusieurs ordres pour la première planification** (`ORDRES0`, option d'étude). On garde le
moins coûteux : du plus proche au plus loin, l'inverse, puis des ordres tirés au hasard.

| ordres essayés | total (30 problèmes d'étude) |
|---|---|
| 1 (par défaut) | 2 552 |
| 4 | 2 540 |
| 16 | 2 535 |

Le gain est de 0,5 à 0,7 %. Ce qui reste à gagner est réparti dans beaucoup de petites
décisions jointes, et non dans un mécanisme isolé.

Non couvert :

- **Un retard par drone.** Le retard est le même pour tous ; il devrait dépendre de la distance
  au nœud d'attache.
- **La négociation de groupe.** Elle est validée en bloc, comme si les membres du groupe
  s'accordaient sans délai.

## Mesure de la table locale sur la graine réservée 10000 (16 décembre 2026)

Une seule mesure, après le commit `168ecd7`, sans réglage ensuite. Graine **10000**, jamais
utilisée. 100 problèmes par configuration, les mêmes pour les quatre politiques. La table
locale est mesurée avec une vue d'un pas de retard.

| carte, drones | table commune (D17) | **table locale (D18)** | AMAS retenu | AI_Baseline |
|---|---|---|---|---|
| 3x3, 2 / 3 / 4 | 17,2 / 25,3 / 38,2 | 17,4 / 28,0 / 56,9 | 20,2 / 30,7 / 75,7 | 19,7 / 35,2 / 63,8 |
| aoba01, 4 / 6 / 8 | 163,9 / 267,8 / 379,2 | 168,9 / 277,5 / 397,1 | 202,8 / 342,7 / 510,6 | 208,9 / 372,1 / 530,9 |
| shibuya, 8 / 10 / 12 | 423,1 / 541,8 / 661,6 | 435,7 / 560,9 / 693,7 | 490,2 / 648,5 / 813,3 | 533,0 / 716,4 / 879,3 |
| **total** | **2 518** | **2 636** | 3 135 | 3 359 |

Aucune collision, aucun écart à D17. La table locale coûte **21,5 % de moins qu'`AI_Baseline`**
et 16 % de moins que l'AMAS retenu, qui a pourtant la vue globale. Elle coûte 4,7 % de plus que
la table commune (3,7 % sur l'étude). La table commune confirme la graine 9000 : 25 % sous
`AI_Baseline`. Le coût de la localité tient surtout au départ simultané, et il pèse le plus
sur `3x3` à 4 drones (56,9 contre 38,2). Temps : 4 s par épisode à 12 drones pour la table
locale, 1,9 s pour la commune.

## Arbre de priorités au premier pas (`ARBRE`, option)

Presque tout se décide au premier pas : sur les essais, les plans ne changent presque plus
ensuite. Au premier pas, après la négociation, un **arbre de priorités** cherche mieux
(`Temporelle.arbre`, de type PBS) :

- *Les nœuds.* Chaque nœud porte des priorités partielles (« a passe avant b »). Chaque drone
  y planifie en évitant seulement les réservations des plus prioritaires.
- *Les branches.* Au premier conflit entre a et b, deux branches : a avant b, ou b avant a. On
  replanifie le moins prioritaire et ceux qui passent après lui.
- *La recherche.* En profondeur d'abord, la branche la moins chère d'abord. Une branche qui
  coûte déjà au moins la meilleure solution connue est abandonnée : ajouter une priorité ne
  fait que monter les coûts. Au plus `ARBRE` nœuds.

Chaque branche est un `par_rang` (D17), et une feuille sans conflit est un ensemble de plans
compatibles : pas de nouvelle théorie. C'est la criticité « coût de céder », calculée en
essayant les deux réponses plutôt qu'en l'estimant.

| version (30 problèmes d'étude) | 3x3 2 / 3 / 4 | aoba01 4 / 6 / 8 | shibuya 8 / 10 / 12 | total | s / épisode (shibuya 12) |
|---|---|---|---|---|---|
| négociation seule (défaut) | 17,3 / 26,2 / 44,1 | 154,6 / 243,7 / 386,5 | 430,0 / 553,7 / 695,8 | 2 552 | 2,2 |
| arbre au départ, première feuille, gardée si moins chère (étude) | 17,3 / 25,8 / 35,6 | 156,1 / 240,8 / 379,8 | 428,3 / 549,7 / 690,2 | 2 524 | 2,3 |
| **arbre après la négociation, avec borne, 200 nœuds** | 17,3 / 25,8 / 35,5 | 153,7 / 240,1 / 370,0 | 427,4 / 546,8 / 685,7 | **2 502** | 6,5 |
| arbre après la négociation, avec borne, 1 000 nœuds | 17,3 / 25,8 / 35,5 | 153,7 / 240,1 / 370,0 | 427,4 / 546,8 / 684,3 | 2 501 | 13,2 |

Aucune collision, aucun écart à D17. L'arbre gagne 2 % avec 200 nœuds, et presque rien
au-delà. Il triple le temps de calcul à 12 drones. L'arbre est un calcul central, fait au
départ : il n'est pas encore local (D18).

## D19 : l'arbitrage par paires (17 décembre 2026)

L'arbre de priorités choisit par une recherche centrale, pas par la criticité des drones. D19
garde son idée, « a passe avant b » décidé au conflit, mais la décision revient aux deux drones
en conflit :

- *Au conflit.* Chacun calcule seul ce que lui coûterait de céder (D17), et le moins critique
  cède. Il passe sous l'autre et replanifie en évitant tous ceux qui sont au-dessus de lui.
- *La cascade.* Ceux qui étaient sous lui replanifient aussi.
- *L'arrêt.* On recommence tant qu'il reste un conflit.

Démontré en Lean (`AMAS/Drones.lean`, D19) :

- `conflit_sans_priorite` : tant que chacun évite ceux qui sont au-dessus de lui, deux drones
  en conflit n'ont aucune priorité entre eux. Chaque arbitrage ajoute une priorité nouvelle.
- `cascade_garde` : si ceux qui replanifient forment un ensemble fermé vers le bas et évitent
  chacun ceux qui sont au-dessus d'eux, chacun évite encore tous ceux qui sont au-dessus de lui.
- `arbitrage_fini` : au plus n² arbitrages pour n drones. Le processus s'arrête, sans conflit :
  `plans_valides` (D17) s'applique.

Qui cède est libre : c'est la criticité, et aucun théorème ne la contraint. Non couvert :
l'existence d'un plan qui évite tous ceux qui sont au-dessus ; le calcul des plans et des
criticités ; la qualité de la solution.

## Recadrage : la somme des criticités (D20, 17 décembre 2026)

Depuis D17, chaque mécanisme ajouté gagnait environ 1 % pour une règle de plus. Sur les 30
problèmes d'étude :

| version | total |
|---|---|
| défaut | 2 552 |
| arbitrage par paires au départ (D19, `PAIRES`) | 2 528 |
| … avec le coût de céder hérité de la cascade (`HERITE`) | 2 521 |
| … sans les quatre ordres de négociation | 2 527 |
| paires à chaque pas, sans négociation | 2 596 |

Aucune n'est fausse, mais la politique n'est plus un théorème. On repart du cadre de la
théorie : seule la criticité porte la coopération, et le progrès est la baisse, dans le temps,
de la somme des criticités.

D20 (`AMAS/Drones.lean`) écrit les drones dans la dynamique générale des AMAS (`Dynamique`).
Les agents sont les drones, et l'état local d'un drone est son plan (D17).

- *La criticité.* Celle d'un drone est son surcoût : ce que les autres lui font perdre. Par
  `somme_criticites`, leur somme est le coût total moins la somme des coûts seuls, qui ne
  dépend de personne. C'est l'objectif de la compétition, à une constante près.
- *Une réparation.* Un groupe admis replanifie, les autres gardent leur plan, et les plans
  restent permis et compatibles (D17). Elle n'est faite que si la somme des criticités baisse.
- *Une SNC.* Un drone est en SNC s'il appartient à un groupe qui a une telle réparation.
- *Les hypothèses de la dynamique.* Localité, progrès et potentiel sont vrais par
  construction (`reparations_locales`, `reparations_progres`, `reparations_potentiel`).
  `reparations_convergent` en tire, par `Dynamique.convergence`, une suite finie de
  réparations qui mène à un milieu intérieur coopératif, avec des plans valides.
- *L'optimum.* Si tout groupe peut se former, un état sans SNC a le coût total minimal
  (`stable_optimal`), et les réparations l'atteignent (`optimum_atteint`).

Non couvert :

- **Le calcul d'une réparation.** Trouver le meilleur plan joint d'un groupe est difficile en
  général. C'est là, et seulement là, qu'est le coût.
- **Les groupes qui se forment.** Le théorème vaut pour toute famille de groupes admis ;
  l'optimum demande que tout groupe puisse se former, au besoin en grandissant.
- **Le coût d'un plan.** C'est un paramètre, borné par le coût seul.

D19 reste juste, mais il n'est plus nécessaire à la politique.

## La politique temporelle réécrite autour de D20 (17 décembre 2026)

`temporelle.py` n'a plus qu'une criticité, une règle et un mécanisme :

- *La criticité.* Celle d'un drone est son surcoût : son pas d'arrivée, ou 100, moins le pas
  où il arriverait seul.
- *La règle.* Une réparation n'est faite que si la somme des criticités baisse.
- *Le groupe.* Le plus critique cherche d'abord seul. Sinon, il cherche avec ceux qui le
  gênent (leurs réservations croisent son chemin seul), puis avec tous les drones non arrivés,
  car D20 demande que tout groupe puisse se former.
- *La réparation.* Le groupe cherche son meilleur plan joint. Il part d'une première solution,
  par ordre de criticité (`par_rang`), puis une recherche par conflits l'améliore, avec au
  plus `NOEUDS` = 300 nœuds. Quand un drone est déjà sur son but, l'une des branches oblige
  l'autre à éviter ce but pour toujours (les arrivés y restent).

Supprimés : l'ordre de départ, les quatre ordres de négociation, l'arbre, les paires, le prix
des arrivées, et la table locale (D18), à refaire dans ce cadre.

| version (30 problèmes d'étude) | 3x3 2 / 3 / 4 | aoba01 4 / 6 / 8 | shibuya 8 / 10 / 12 | total | s / épisode (shibuya 12) |
|---|---|---|---|---|---|
| ancienne politique | 17,3 / 26,2 / 44,1 | 154,6 / 243,7 / 386,5 | 430,0 / 553,7 / 695,8 | 2 552 | 2,2 |
| **D20** | **17,3 / 25,8 / 35,3** | 154,7 / 244,0 / 384,5 | 429,6 / 554,2 / 696,0 | **2 541** | 16,9 |

Aucune collision, aucun écart à D17, aucun pas infidèle. Une première version, dont les
groupes ne s'étendaient pas à tous, faisait 43,7 sur 3x3 à 4 drones : les drones qui
bloquaient vraiment n'entraient jamais dans le groupe.

**Écart à l'optimum** (`optimum.py`). Pour chaque problème, on prend les plans de la politique
au premier pas. On cherche mieux avec la même recherche par conflits, sur tous les drones, avec
20 000 nœuds. La recherche va du moins coûteux au plus coûteux : le moindre coût des branches
ouvertes est une borne inférieure de l'optimum. Tout est dans le modèle des plans.

| configuration | politique | meilleur trouvé | borne inférieure | prouvés optimaux |
|---|---|---|---|---|
| 3x3, 2 / 3 / 4 | 17,3 / 25,8 / 35,3 | idem | 17,3 / 25,8 / 35,3 | 30 / 30 / 30 |
| aoba01, 4 | 154,7 | 154,7 | 147,8 | 17 / 30 |
| aoba01, 6 | 244,0 | 243,3 | 215,3 | 9 / 30 |
| aoba01, 8 | 384,5 | 384,5 | 306,2 | 0 / 30 |

- *Sur 3x3.* La politique est prouvée optimale sur les 90 problèmes.
- *Sur aoba01.* La recherche n'améliore la politique que deux fois, et de peu : 0,7 de moyenne
  à 6 drones. L'écart réel reste encadré : au plus 4,5 % à 4 drones, 12 % à 6 et 20 % à 8.
  La borne est faible quand des drones n'arrivent pas : à 100 pas, les branches ne se
  départagent plus. C'est une hypothèse, pas encore vérifiée. Sur shibuya, rien n'est mesuré.

**Une borne plus forte** (`optimum.py`, options `ZONE` et `CARDINAL`, réservées au calcul de
l'optimum). Deux changements dans la recherche :

- *La branche par zone.* Au conflit, a évite toute la zone de conflit autour de b, ou b n'est
  pas à son point. Toute solution sans conflit vérifie l'une des deux.
- *Les conflits inévitables.* Ce sont ceux dont les deux branches coûtent au moins 1. Ils sont
  traités d'abord, et ceux qui ne partagent aucun drone s'ajoutent à la borne.

| aoba01 | politique | borne avant | borne renforcée | prouvés optimaux |
|---|---|---|---|---|
| 4 | 154,7 | 147,8 | 149,4 | 17 → 18 |
| 6 | 244,0 | 215,3 | 219,4 | 9 → 11 |
| 8 | 384,5 | 306,2 | 311,9 | 0 → 1 |

Le gain est faible. Le frein principal, ce sont les couloirs : deux drones doivent prendre en
sens inverse une arête à une voie. La recherche retarde alors l'un d'eux pas par pas, au lieu
de décider qui passe d'abord. Dans un exemple à 4 drones, le but de l'un est au bout de
l'arête que l'autre doit traverser. L'ordre est donc forcé, et la politique le trouve (101),
mais la borne reste vers 90.

**Le classement par configuration** (relevé le 17 décembre 2026). Trois équipes sont
maintenant ex aequo en tête, à 8 255. Le classement donne le coût de chacun des 30 problèmes
cachés. On les regroupe par configuration, dans l'ordre d'`EVAL_SPEC` ; les totaux retombent
exactement sur 8 255 et 11 383.

| configuration | tête | AI_Baseline | tête / AI | nous / AI (graine 10000) | nous, estimé | écart estimé |
|---|---|---|---|---|---|---|
| 3x3, 2 | 37 | 54 | 0,685 | 0,873 | 47 | +10 |
| 3x3, 3 | 94 | 98 | 0,959 | 0,719 | 70 | −24 |
| 3x3, 4 | 100 | 105 | 0,952 | 0,599 | 63 | −37 |
| aoba01, 4 | 552 | 858 | 0,643 | 0,785 | 673 | +121 |
| aoba01, 6 | 854 | 1 101 | 0,776 | 0,720 | 792 | −62 |
| aoba01, 8 | 1 254 | 1 826 | 0,687 | 0,714 | 1 304 | +50 |
| shibuya, 8 | 1 430 | 1 827 | 0,783 | 0,794 | 1 450 | +20 |
| shibuya, 10 | 2 027 | 3 049 | 0,665 | 0,756 | 2 306 | +279 |
| shibuya, 12 | 1 907 | 2 465 | 0,774 | 0,752 | 1 855 | −52 |
| **total** | **8 255** | **11 383** | 0,725 | | **8 561** | **+306** |

On estime notre coût en appliquant à `AI_Baseline` notre rapport à elle, mesuré sur nos
propres problèmes. Par configuration, cette estimation ne vaut rien : avec 3 ou 4 problèmes,
`AI_Baseline` est presque optimale sur 3x3 à 3 et 4 drones, et faible sur les nôtres. Nous
« battrions » ainsi la tête sur 3x3, ce qui est impossible si la tête est optimale. Seul le
total garde un sens : environ 3,7 % au-dessus de la tête.

**Un plus grand budget de réparation** (30 problèmes d'étude) :

| `NOEUDS` | 3x3 2 / 3 / 4 | aoba01 4 / 6 / 8 | shibuya 8 / 10 / 12 | total | s / épisode (shibuya 12) |
|---|---|---|---|---|---|
| 300 (défaut) | 17,3 / 25,8 / 35,3 | 154,7 / 244,0 / 384,5 | 429,6 / 554,2 / 696,0 | 2 541,4 | 16,9 |
| 1 000 | idem | idem | 429,6 / 554,2 / 695,2 | 2 540,6 | 61,7 |
| 3 000 | idem | idem | 429,6 / 554,2 / (arrêté) | – | – |

Chercher plus profondément ne rattrape rien. Les groupes trouvent déjà, dans leur budget,
le meilleur plan qu'ils savent atteindre. L'écart restant vient donc d'ailleurs : des
groupes qui se forment, des couloirs, ou d'une différence entre notre modèle des plans et
l'environnement.

## D21 : les couloirs (17 décembre 2026)

L'environnement ne teste les collisions qu'à la fin de chaque pas (`collision_detect` :
distance < 5). Les drones avancent de 5 par pas, et deux points voisins d'une arête sont
souvent à 5 l'un de l'autre, donc hors conflit. Deux drones face à face pourraient alors
se croiser entre deux pas sans être détectés. `cartes.py` compte ces croisements de face non
détectés, avec le tracé réel des arêtes dans les deux sens. Il n'y en a aucun sur `3x3`,
`aoba01` et `shibuya` (`resultats/cartes.json`) : une arête est bien un couloir à une voie.

D21 (`couloir`, `AMAS/Drones.lean`). Deux drones parcourent une même arête en sens inverse,
chacun d'un bout à l'autre et sans demi-tour. Deux hypothèses :

- au même point, il y a conflit ;
- deux drones face à face ne se croisent pas entre deux pas sans conflit, ce qui est le
  constat de `cartes.py`.

Alors, sans conflit pendant leur fenêtre commune, l'un sort de l'arête avant que l'autre n'y
entre. Pour la recherche d'une réparation, deux branches suffisent donc : « a traverse avant
que b n'entre », et l'inverse. Elles remplacent les retards pas par pas.

Non couvert : un drone qui entre dans l'arête et s'y arrête pour toujours (il n'arrive pas,
coût 100) ; un drone qui parcourt plusieurs fois la même arête.

### Les couloirs dans la recherche (option `COULOIR`)

À un conflit de face sur une arête x–y, deux branches (D21) :

- b n'entre pas dans l'arête avant le plus tôt où a peut atteindre y ;
- a n'entre pas avant le plus tôt où b peut atteindre x.

Ce « plus tôt » est calculé sous les contraintes déjà posées sur le drone. Ces contraintes ne
font que s'ajouter plus bas dans l'arbre, c'est donc une borne sûre. La branche ne s'applique
que si le conflit a lieu avant ces deux instants, sinon on garde la division par zone.

Écart à l'optimum sur aoba01 (graine 2000, 20 000 nœuds), avant → avec couloirs :

| drones | prouvés optimaux | borne inférieure | meilleur trouvé | politique |
|---|---|---|---|---|
| 4 | 18 → 22 / 30 | 149.4 → 151.6 | 154.6 | 154.7 |
| 6 | 11 → 13 / 30 | 219.4 → 224.9 | 243.3 → 242.6 | 244.0 |
| 8 | 1 → 1 / 30 | 311.9 → 324.1 | 384.5 | 384.5 |

La politique avec couloirs (`COULOIR=1`, 300 nœuds) donne 2 536.8 sur les 30 problèmes
d'étude, contre 2 541.4 sans : aoba01 8 passe de 384.5 à 382.3, shibuya 10 de 554.2 à 554.0
et shibuya 12 de 696.0 à 693.8. Aucune collision ni écart aux théorèmes. Le temps par
épisode est de 22.4 s sur shibuya 12, contre 16.9 s sans.

L'écart restant est surtout une question de borne : sur aoba01 6, la politique est à 8,5 % au
plus de l'optimum, et sur aoba01 8 à 19 % au plus.

## Les drones qui n'arrivent pas (`diag_non_arrives.py`, 17 décembre 2026)

Sur les problèmes d'étude, presque tout le surcoût d'aoba01 8 et de shibuya 12 vient des
drones qui n'arrivent pas (coût 100 au lieu de 35 à 80). Le diagnostic les classe :

| configuration | non arrivés | coupés à plusieurs | autre | surcoût des non arrivés / problème |
|---|---|---|---|---|
| aoba01 6 | 14 | 12 | 2 | 25.1 |
| aoba01 8 | 35 | 33 | 2 | 57.8 |
| shibuya 10 | 31 | 18 | 13 | 24.2 |
| shibuya 12 | 58 | 45 | 13 | 52.1 |

- Aucun cas de buts en conflit, de départ sur un but ou de chemin coupé par un seul but :
  aucun drone n'est perdu d'avance, et une précédence entre deux drones n'aurait rien à saisir.
- « Coupé à plusieurs » : une fois les autres arrivés, leurs buts lui ferment tous les chemins.
  Il devait passer avant certains d'entre eux.
- « Autre » (surtout shibuya) : des trajets seuls de 40 à 98 pas, que l'encombrement pousse
  au-delà de 100.

Faire passer d'abord le drone coupé : une estimation optimiste (les drones qui l'ont coupé
attendent hors de leur but, rien d'autre ne gêne) le jugeait rentable dans la plupart des cas.
Un essai réel est bien plus modeste. On planifie d'abord le drone coupé, puis les autres dans
un ordre fixe. Le meilleur des ordres essayés gagne, en moyenne par problème : 0.2 sur
aoba01 6, 3.4 sur aoba01 8, 0.9 sur shibuya 10. L'ordre par criticité, celui de la première
solution de `reparer`, ne gagne rien. Les non-arrivés ne sont donc, pour la plupart, pas
récupérables par un simple changement de priorité. L'écart à la borne (60 sur aoba01 8)
reste à attribuer : borne faible, ou meilleures solutions hors de portée de ces essais.

## D22 : la borne de la recherche est une garantie (17 décembre 2026)

Pas de solveur : la qualité de la politique se garantit par la théorie. La recherche de
réparation (`reparer`) rend une borne inférieure de l'optimum. D22 (`AMAS/Drones.lean`)
démontre chacune de ses pièces.

- **Divisions complètes.** Toute solution sans conflit vérifie l'une des deux branches :
  - par points (`division_point`) ;
  - par zone (`division_zone`) ;
  - à l'arrivée, quand un drone arrivé reste sur son but (`division_arrivee`) ;
  - par couloir (`division_couloir`, à partir de `couloir_general`). Celui-ci généralise D21 :
    il suffit que l'un des deux drones ressorte de l'arête.
- **Borne d'un nœud.** Chaque drone coûte au moins son meilleur plan sous les contraintes du
  nœud. Des conflits inévitables sans drone commun ajoutent chacun au moins 1
  (`borne_cardinale`).
- **Frontière.** Toute solution est sous un nœud ouvert ou coûte au moins la meilleure
  connue. Cet invariant vaut au départ (`depart`). Développer un nœud (`developper`), l'écarter
  (`ecarter`) ou améliorer la meilleure solution (`ameliorer`) le préservent. Le minimum rendu
  minore alors l'optimum (`certificat`).

Hypothèses qui restent, côté script :

- le plan d'un drone sous contraintes est optimal (A* dans l'espace-temps, avec une
  heuristique qui ne surestime pas) ;
- `plus_tot` minore le pas où un drone atteint l'autre bout d'une arête ;
- le modèle des points et des conflits est fidèle à l'environnement (vérifié par `essai.py`) ;
- aucun croisement de face non détecté (`cartes.py`).

Non couvert, et seulement avec l'option `COULOIR` : deux drones face à face dans une arête qui
n'en sortent ni l'un ni l'autre avant la fin (tous deux à 100).

Garanties sur les problèmes d'étude (graine 2000). L'écart est majoré par
(politique − borne) / borne :

| configuration | politique | borne démontrée | écart à l'optimum, au plus | avec `COULOIR` |
|---|---|---|---|---|
| 3x3 2, 3, 4 | 17.3, 25.8, 35.3 | idem | 0 % (90/90 optimaux) | |
| aoba01 4 | 154.7 | 149.4 | 3.5 % | 2.0 % (151.6) |
| aoba01 6 | 244.0 | 219.4 | 11.2 % | 8.5 % (224.9) |
| aoba01 8 | 384.5 | 311.9 | 23.3 % | 18.6 % (324.1) |
| shibuya 8 | 429.6 | 392.7 (coûts seuls) | 9.4 % | |
| shibuya 10 | 554.2 | 490.6 (coûts seuls) | 13.0 % | |
| shibuya 12 | 696.0 | 591.4 (coûts seuls) | 17.7 % | |

Sur shibuya, la recherche longue n'a pas été lancée : la borne est la plus simple, la somme des
coûts seuls (D20), c'est-à-dire la somme des criticités comme écart.

## La page du site (`docs/drp.html`, 17 décembre 2026)

`page/` : `export.py` exporte les cartes (`cartes.js`) et les épisodes de référence de la
politique Python (`etude-2000.json`). `coeur.js` est la politique temporelle portée en
JavaScript, ligne à ligne. `essai.js` vérifie qu'elle donne les mêmes coûts que Python sur les
270 problèmes d'étude : c'est le cas, problème par problème. Avec `autres`, il mesure aussi les
politiques de comparaison (`comparaison.json`). `assemble.py` écrit la page, puis on lance
`scripts/menu.py`.

En portant le moteur, j'ai trouvé un défaut, corrigé dans les deux moteurs (`debut`) : un drone
qui n'avait jamais changé de plan, et qui en changeait à partir du pas 2, recevait un plan
décalé d'un pas. Les coûts de la politique de l'AMAS n'ont pas changé (0 problème sur 270),
et l'essai dans l'environnement officiel ne montre toujours aucune collision ni aucun écart.
Seule la variante sans groupe en était touchée.

Cartes aléatoires (page) : `construire` dans `coeur.js` refait une carte à partir de ses nœuds
et arêtes comme l'environnement (5 par pas, arrondi au centième, conflit à moins de 5). Il
redonne exactement 3x3 et shibuya ; sur aoba01 seul l'ordre des voisins diffère, sans changer
un coût sur les problèmes d'étude à 4 et 6 drones. `aleatoire(n, graine)` tire n nœuds à 14
au moins l'un de l'autre, relie le graphe de voisinage relatif plus la moitié des arêtes de
Gabriel restantes. Ce ne sont pas des cartes du concours : rien n'y est mesuré.

## D23 : ne pas couper le chemin d'un autre (17 décembre 2026)

Avec D20, un drone qui n'a pas de plan qui arrive coûte déjà 100 : quand un autre choisit un
plan qui finit sur un but placé sur son seul chemin, sa criticité ne bouge pas, et la coupure
ne coûte rien. Sur les problèmes d'étude, presque tous les drones non arrivés étaient coupés
ainsi (13 sur 14 sur aoba01 6, 34 sur 35 sur aoba01 8).

D23 (`AMAS/Drones.lean`, section `Lexico`) : une réparation baisse d'abord le nombre de drones
qui n'arrivent pas, puis la somme des criticités. C'est un seul potentiel entier
(`lex_potentiel`), la dynamique converge, et si tout groupe peut se former, l'état stable a le
moins de drones non arrivés, puis le coût minimal (`stable23_optimal`). La criticité peut
dépendre de tous les plans.

Dans `temporelle.py` (`LEXICO=1`, par défaut) : la clé est (drones dont le plan réel n'arrive
pas, coût total). Céder sa place ne compte que si l'autre arrive vraiment. Si une réparation
coupe un drone de son but (il ne pourrait plus arriver même si tous les drones en route
s'écartaient : seuls les buts des drones dont le plan arrive font obstacle, à partir de leur
arrivée), ce drone est consulté : le groupe s'élargit à lui, et sa solution est prise si elle
fait mieux. Un premier essai, qui comptait les drones coupés au sens de cette possibilité,
faisait céder pour rien (le protégé n'avait pas le temps d'arriver) : abandonné.

Sur les problèmes d'étude (graine 2000), une seule mesure :

| configuration | non arrivés D20 | D23 | coût D20 | D23 |
|---|---|---|---|---|
| 3x3 4 | 0 | 0 | 35.3 | 35.3 |
| aoba01 4 | 1 | 0 | 154.7 | 154.8 |
| aoba01 6 | 14 | 5 | 244.0 | 246.9 |
| aoba01 8 | 35 | 22 | 384.5 | 388.3 |
| shibuya 8 | 16 | 5 | 429.6 | 437.1 |
| shibuya 10 | 31 | 10 | 554.2 | 569.0 |
| shibuya 12 | 58 | 27 | 696.0 | 708.1 |

Drones laissés en route : 155 → 69 ; coût : +1,6 %. Pour le score du concours, D20 reste
meilleur ; D23 refuse de sacrifier un drone. Essai dans l'environnement officiel : aucune
collision, aucun pas infidèle, aucun écart aux théorèmes (`resultats/essai-temporelle-2000.json` ;
D20 dans `essai-temporelle-2000-d20.json`). `LEXICO=0` redonne D20.

### Les drones que D23 laisse en route (18 décembre 2026)

`diag_restants.py` : pour chacun des 69 drones non arrivés, pourquoi. Aucun n'a jamais eu de plan
qui arrive (aucun ne l'a perdu en route), et aucun n'a un seul chemin qui passe par le but d'un
autre. 5 sont trop loin même seuls ; 33 sont coupés par le but d'un seul drone, qui aurait pu
arriver plus tard ; 19 par plusieurs buts ensemble ; 12 ne sont gênés que par des drones en
route. Un budget de recherche dix fois plus grand ne change rien sur aoba01 6.

La cause : la recherche de groupe minimisait la somme, pas la clé de D23 ; elle écartait la
solution où un drone lointain arrive au pas 95 (5 points de gain) si les autres y perdaient
plus. Deux changements, par défaut avec `LEXICO=1` :

- `POIDS` : la recherche minimise le potentiel démontré, M par drone qui n'arrive pas plus la
  somme (M = 100 n + 1) ; il croît avec les contraintes, la recherche reste exacte ;
- `MARGE` : la première solution fait planifier d'abord les drones dont le plan n'arrive pas,
  par marge croissante avant la limite (100 − coût seul) ; c'est un ordre, libre pour les
  théorèmes. Avant, le plus proche de son but passait en premier.

Une seule mesure, problèmes d'étude : drones non arrivés 69 → 56 (aoba01 8 : 22 → 21 ;
shibuya 8, 10, 12 : 5 → 3, 10 → 6, 27 → 21), coût total 2582,5 → 2597,4. Essai officiel :
aucune collision, aucun pas infidèle, aucun écart aux théorèmes.
