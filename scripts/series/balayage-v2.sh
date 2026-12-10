#!/bin/zsh
# Balayage de réglage de la v2, sur ETTh2 seulement (jeu de réglage), 3 graines.
cd "$(dirname "$0")"
for v in "R=0.25" "R=1.0" "LAM=0.99" "LAM=0.999" "VOIS=0" "VOIS=0.5" "TAU=1.5" "TAU=3" "NMIN=10" "NMIN=40"; do
  echo "$v : $(env $v venv/bin/python agents2.py ETTh2 TCN 24 2>&1 | tail -1)"
done > donnees/balayage-v2.log
echo fini >> donnees/balayage-v2.log
