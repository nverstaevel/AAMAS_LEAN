# Conflit interne : lire les interactions dans les cessions des agents

Ce dossier contient un seul mécanisme ajouté aux agents contexte de référence (`ctxlearn.reference`) : la situation
non coopérative « conflit interne ». Le bilan et les résultats sont dans `../BILAN-lecture.md`, section 7.

- `conflit.py` : les agents.
  - **Perception :** pour chaque entrée, l'agent garde deux moitiés fantômes et compare son erreur à la leur, sur les
    exemples qu'il accepte.
  - **Criticité :** le rapport entre ces deux erreurs.
  - **Résolution :** l'agent cède une moitié quand la même entrée reste la plus critique pendant 20 exemples.
  - **Lecture :** les changements de pente d'une moitié à l'autre.
- `mondes.py` : les trois mondes synthétiques (clairsemé, oblique, continu) et leur vérité.
- `conflit_banc.py` : le banc synthétique.
  ```
  MONDE=clairseme python conflit_banc.py GRAINE
  ```
- `mimico_conflit.py` : la lecture sur MIMICo v1 (données de conception, 5 ordres).
  ```
  python mimico_conflit.py
  ```
  Le dépôt des données se règle avec `MIMICO_PP` (voir `../donnees.py`).
