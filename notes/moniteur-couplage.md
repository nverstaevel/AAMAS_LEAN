# Surveiller le couplage à l'exécution

## Question

`Couplage` suppose que la criticité locale `l` approche la vraie perte globale `L` à `ε`
près, pour toute option, et en tire ses garanties (un choix local perd au plus `2ε` ; avec
une marge `m > 2ε`, chaque changement fait baisser la vraie perte). Rien ne dit comment
connaître `ε`. Peut-on remplacer cette hypothèse par ce qu'un système observe ?

## Modèle (`AMAS/Moniteur.lean`)

Le long de la trace `f` des options choisies, le système compare à chaque pas la baisse
**prévue** par sa criticité locale à la baisse **observée** de la perte (un retour de
l'environnement). L'**écart** d'un pas est la variation observée moins la variation prévue.

## Résultats

| | Théorème | Énoncé |
|---|---|---|
| M1 | `ecart_borne`, `alarme_sure` | si `Proches ε`, l'écart de chaque pas est entre `−2ε` et `2ε` ; un écart plus grand réfute l'hypothèse : l'alarme n'est jamais fausse |
| M2 | `pas_locaux_finis_trace` | les garanties de `Couplage` n'ont besoin de la proximité que sur les options visitées |
| M3 | `silence_ne_prouve_rien`, `ecart_minore_epsilon` | une trace sans alarme est compatible avec une criticité fausse d'autant qu'on veut ailleurs ; le plus grand écart observé minore seulement `2ε` |
| M4 | `hausses_au_plus_rates`, `hausses_bornees` | si l'agent n'agit que lorsque la baisse prévue dépasse une marge conforme, les pas où la vraie perte ne baisse pas sont au plus les ratés de la marge ; sur `n` pas, au plus `(b n + R + a + b) / (a + b)`, sur toute suite, sans connaître `ε` |
| M5 | `marge_plafonnee`, `marge_haute_alarme` | la marge ne dépasse `ρ + a` que si un écart a dépassé `ρ` ; une marge au-dessus de `2ε + a` réfute la proximité à `ε` sur la trace |

M4 est une instance de `Conforme.violations_au_plus_rates` : une hausse de la perte est
une violation de la limite « baisser d'au moins 1 ». Le taux de ratés ne mesure pas la
qualité du couplage (la marge rate au taux `α` quel que soit `ε`) ; c'est son **niveau**
qui la mesure (M5).

## Essai (`scripts/moniteur/`)

20 agents sur un anneau ; chacun tient son état près d'une cible qui dérive, sa criticité
locale est son écart pondéré à la cible. Au tour 2000 (sur 4000), une interaction cachée
entre voisins entre dans la vraie perte : le couplage se rompt. Perte observée avec un bruit
borné (`e0`). Graines 100 à 129, aucun paramètre réglé dessus (`a = 19`, `b = 1` pour
`α = 5 %` ; marge fixe `2 e0` d'après `Couplage.pas_local_baisse`).

| Politique | Pas nuisibles après la rupture | Perte moyenne avant | après |
|---|---|---|---|
| marge fixe | 500,9 | 133,8 | 7 248 |
| marge conforme | 108,4 | 158,7 | 8 623 |
| conforme + escalade (vue élargie à l'alarme) | 2,2 | 158,7 | 6 739 |
| vue de rayon 1 dès le départ (référence) | 0 | 133,8 | 6 730 |

* Aucune fausse alarme avant la rupture (30 × 2000 tours). Alarme d'écart 1 tour après la
  rupture, alarme de marge 14 tours après (médianes, 30 graines sur 30).
* La marge conforme rate environ 201 fois sur 4000 (5 %). Les hausses observées restent sous
  les ratés sur toutes les graines.
* **L'escalade rejoint la référence** : élargir la vue après l'alarme rétablit le couplage
  (la spécification se vérifie localement au rayon 1, `Emergence`).
* **La marge conforme seule fait pire que la marge fixe sur la perte** : elle divise par cinq
  les pas nuisibles, mais bloque aussi les pas utiles pendant que les cibles dérivent. Elle
  coûte 19 % de perte en régime normal.
* Ici la rupture est franche, et l'alarme d'écart suffisait. L'intérêt propre de la marge
  conforme (une dégradation lente) n'est pas testé.

Deux choix de forme ont été faits en regardant les graines de mesure : la marge reçoit un
retour à chaque tour, même sans action (sinon elle se figeait), et les pertes sont en
dixièmes (sinon le pas `a` dépassait toute baisse possible). Les tours sans action ne
satisfont donc pas l'hypothèse de `hausses_au_plus_rates` ; on vérifie seulement sa
conclusion.

## Ce que ça apporte

* L'hypothèse de couplage, jusqu'ici invérifiable, devient un **moniteur** : une alarme
  sûre, et un niveau de marge qui dit quand le couplage s'est dégradé.
* La réaction utile à l'alarme n'est pas d'être plus prudent, mais d'**élargir la vue** ou de
  partager une information : c'est ce que dit `Emergence`, et c'est ce que montre l'essai.
* Pour l'ingénierie : un second moniteur embarqué, à côté de `aideVerifiee` (qui surveille
  la règle d'aide). L'échec de la vitesse v5 relevait de ce dernier.

## Précédent

* Sokolsky, Zhang, Lee, McDougall, *Monitoring assumptions in assume-guarantee contracts*
  (2016) : la garantie se prouve avant le déploiement, l'hypothèse sur l'environnement se
  surveille à l'exécution.
* Gibbs et Candès (2021), déjà dans `Conforme` : borne adaptative garantie sur toute suite.
* Détecter l'écart entre un proxy et le vrai objectif : Pan et al. (2022), Shihab et al.
  (2025), pour un seul agent pendant l'entraînement.

Pas trouvé : un moniteur qui compare la baisse prévue par des criticités locales à la baisse
observée de la perte globale, avec une garantie sans statistique. **Verdict** : passerelle,
pas avancée mathématique ; les preuves sont courtes.

## Limites

* `hausses_bornees` suppose l'écart majoré par un `R` connu.
* La perte globale doit être observée après chaque pas, même bruitée ; un retour retardé ou
  agrégé sur plusieurs pas n'est pas traité.
* Un seul décideur à la fois ; plusieurs agents qui agissent ensemble se partagent l'écart.
* L'essai est synthétique, avec une rupture franche ; pas encore rejoué sur une application.
