# Atelier flexible

Des pièces passent sur des machines : qui fait quoi, dans quel ordre, et que faire
quand une machine tombe en panne ou qu'une commande urgente arrive ?
Preuves : [`AMAS/Atelier.lean`](../../AMAS/Atelier.lean).

## Le modèle

- **Agents** : les opérations et les machines ; avec des échéances, la criticité
  globale compare les pièces.
- **Criticité d'une opération** : durée du plus long chemin qui passe par elle
  (`tête + durée + queue`), lue chez ses voisins. D'une **pièce** : son retard prévu.
  D'une **machine** : part de son temps déjà prise par du travail.
- **Acte** : une entente entre un ou plusieurs agents, négociée à blanc, appliquée
  seulement si la criticité globale (la liste triée, la plus haute d'abord) baisse.
- **Groupes** : huit négociations simultanées autour d'un plan commun. Chaque
  proposition est revérifiée sur le plan commun avant d'être appliquée.

La façon de mener la négociation (qui est sollicité, combien de temps il tient
parole) ressemble à une recherche tabou. Elle n'entre pas dans la garantie.
En pratique les mesures s'arrêtent au temps imparti, pas au blocage.

## Protocole

- Mise au point : Brandimarte (mk01 à mk15) et Dauzère ; avec aléas, graines 201 à 205.
- Réservées : Behnke, Barnes, Hurink « edata », « rdata » et « vdata » (la01 à la40),
  201 instances ; avec aléas, graines 401 à 420 sur huit instances de Brandimarte.
- Écarts mesurés aux meilleures valeurs connues de ScheduleOpt, téléchargées le
  3 décembre 2026.
- Machine : 10 cœurs. AMAS, recherche tabou et solveur en utilisent huit sans aléas.
  Avec aléas, l'AMAS et la recherche tabou en utilisent un (0,1 s par décision),
  le solveur huit (1 s au plus).
- La recherche tabou a le même moteur et la même criticité de machine que l'AMAS.

## Résultats

| 5 s, instances réservées | AMAS | tabou | CP-SAT, même départ |
|---|---|---|---|
| Behnke (60) | 1,70 % | 2,34 % | 11,02 % |
| Barnes (21) | 0,15 % | 0,18 % | 0,08 % |
| edata (40) | 0,32 % | 0,19 % | 0,86 % |
| rdata (40) | 0,40 % | 0,59 % | 1,62 % |
| vdata (40) | 0,12 % | 0,21 % | 0,28 % |
| **les 201** | **0,69 %** | 0,91 % | 3,85 % |

Avec aléas (160 scénarios), l'AMAS bat toutes les règles de priorité. Contre la
recherche tabou, les écarts de pire retard et de durée totale sont dans le bruit.
Contre CP-SAT (80 scénarios), il gagne avec des pannes seules et fait jeu égal avec
des commandes urgentes en plus.

**Essayé sans gain mesurable :** mémoire des négociations sans issue, médiation entre
groupes bloqués, criticité qui anticipe par le travail restant.

## La page

`docs/atelier.html` contient une copie de `page/coeur.js` (extrait du moteur) et de
`page/jeu.js` (l'atelier tiré au hasard). `page/mesure.js` mesure cent de ces ateliers,
résultats dans `page/mesure.txt`.

## Rejouer

```bash
./prepare.sh
node code/final.js      # sans aléas, ~75 min
node code/temoins.js    # contrôles d'équité, ~35 min
python3 -I code/bilan.py && python3 -I code/bilan2.py
```

`code/dyn.js` et `code/dynsolv.js` mesurent les scénarios avec aléas (à lancer
depuis `code/`). `code/banc.js` et `code/bancpar.js` ont servi à la mise au point ;
`profondeur.json` donne l'effet de la taille des ententes.
