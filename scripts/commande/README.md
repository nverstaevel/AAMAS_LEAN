# Commander ce qu'on apprend (application 22)

Des agents contexte (kCELL, réécrit en JAX d'après la thèse de Clément Blanco-Volles) corrigent un modèle faux
d'un chariot-pendule ; un contrôleur prédictif (SQP sur 20 pas) garde une marge, composée des erreurs des
agents, avant chaque limite. Banc : safe-control-gym, tâche du filtre de sûreté (`cartpole_stab.yaml`),
sans modification. Page : `docs/commande.html`. Preuves : `AMAS/CommandeApprise.lean`.

## Fichiers

| Fichier | Rôle |
|---|---|
| `kcell.py` | Les agents contexte : régions (Welford), modèles affines (moindres carrés récursifs), erreur propre `V` |
| `chariot.py` | Première version (marge globale), le banc, le modèle a priori faux d'un facteur 1,5 |
| `chariot2.py` | Le contrôleur retenu : correction pondérée par la couverture, marge locale composée, SQP, repli, revérification du plan sur le modèle, exploration (désaccord ou criticité) |
| `gpmpc.py` | Le GP-MPC du banc, avec trois contournements de défauts du banc (le banc n'est pas modifié) |
| `pendule.py` | L'expérience 4.2.3 de la thèse refaite (exploration du pendule de Gymnasium) |
| `resume.py`, `final.py` | Résumés des évaluations ; `final.py` écrit la mesure finale |
| `page/` | La page : `trace.py` rejoue des épisodes et écrit `donnees.js`, `assemble.py` écrit `docs/commande.html` |
| `resultats/` | Les résultats retenus : `final.txt`, `final.json` (mesure finale), `reglage.txt` (réglage) |

## Refaire

Installer le banc dans `depot/` (safe-control-gym) et un environnement Python dans `venv/`, puis, depuis ce
dossier :

```
EPISODES=30 venv/bin/python chariot2.py apprend 0                         # apprendre (graine 0)
DEPARTS=500,502 NOM=essai venv/bin/python chariot2.py evalue 0 appris bouclier
venv/bin/python page/trace.py && python3 page/assemble.py               # la page
```

puis, depuis la racine du dépôt : `python3 scripts/criticite.py`, `python3 scripts/modeles.py`,
`python3 scripts/menu.py` (en dernier).

## Protocole

Réglage sur la seule graine 0 et ses départs 500 à 519. Mesure finale une seule fois : graines neuves 6 à 10
(apprentissage de 30 épisodes, sans exploration), départ du banc et départs neufs 2000 à 2009, les mêmes pour
GP-MPC (`gpmpc.py g banc`, `gpmpc.py g 2000,…,2009`) et pour nous (`chariot2.py evalue g a_priori appris
bouclier`). Chaque variante voit les mêmes tirages aléatoires.

## Tube appris (déc. 2026)

`TUBE2=1` : le correcteur du tube est un LQR sur le modèle appris (et non l'a priori faux), la marge est Σ_j |Φ(k, j)| ε_j ;
plan par plan, la plus petite des marges (a priori ou appris). Réglé sur la graine 0 (départs 500–519). Mesure finale
neuve : `./final2.sh` (graines 11–15, départs 3000–3009 et banc ; reprend où elle s'est arrêtée). Essayé et écarté :
`REPLI=continu` (la plus grande part de marge tenable, exacte sur la tangente : 28 % de garantis au lieu de 43 %).
Drone : même `TUBE2=1` dans drone.py (réglage graine 0, départs 500–509, entrée réduite : garantis ~73 % → ~93 %, violations
21 → 5). Mesure neuve : `./final-drone.sh` (graines 11–15, départs 3000–3009 ; reprend où elle s'est arrêtée).
