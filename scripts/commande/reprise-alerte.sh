#!/bin/zsh
# Réglage élargi de l'alerte graduée (graine 0) : relance ce qui manque, puis l'analyse. Reprenable.
cd "$(dirname "$0")"
C=$(seq 540 559 | paste -sd, -); DC=$(seq 520 529 | paste -sd, -)
( [ -f donnees/chariot2-bouclier-0-jeu2.json ] || JEU=1 TUBE2=1 DEPARTS=$C NOM=jeu2 nice venv/bin/python chariot2.py evalue 0 bouclier > donnees/chariot2-jeu2.log 2>&1 ) &
( [ -f donnees/drone-apprend-0-jeu2-0.0.json ] || JEU=1 TUBE2=1 ENTREE=reduite MODELE=-reduite DEPARTS=$DC NOM=jeu2 nice venv/bin/python drone.py vole 0 apprend > donnees/drone-jeu2.log 2>&1 ) &
wait
{ venv/bin/python diagnostic/alerte.py chariot jeu,jeu2; venv/bin/python diagnostic/alerte.py drone jeu,jeu2; } 2>&1 | grep -v Warn > donnees/alerte-reglage.txt
