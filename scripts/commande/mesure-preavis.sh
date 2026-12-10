#!/bin/zsh
# Mesure, une fois, sur les routes neuves 66–75 : la v5 telle quelle (référence) et la règle « prévenir et rendre la main au bout
# de 2 s quand le plan n'est plus garanti » (PREAVIS=1, mode courant, réglé sur la route 4). Reprenable (routes faites gardées).
cd "$(dirname "$0")"
for R in 66,67,68,69,70 71,72,73,74,75; do
  n=${R%%,*}
  ( JOURNAL=1 ETIQUETTE=-ref-$n ROUTES=$R nice venv/bin/python vitesse5/conseil.py mesure 2>&1 | grep -v Warn >> donnees/vitesse5-ref-$n.log ) &
  ( PREAVIS=1 PREAVIS_MODE=courant PREAVIS_TR=2 JOURNAL=1 ETIQUETTE=-pv-$n ROUTES=$R nice venv/bin/python vitesse5/conseil.py mesure 2>&1 | grep -v Warn >> donnees/vitesse5-pv-$n.log ) &
done
wait; echo "mesure du préavis finie $(date +%H:%M)" >> donnees/mesure-preavis.log
