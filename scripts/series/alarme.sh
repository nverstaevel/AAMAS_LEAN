#!/bin/zsh
# Retards par pas et alarme à un pas, réglage sur ETTh2 seulement, 3 graines.
cd "$(dirname "$0")"; F=${F:-agents2.py}
for v in "ALARME=0" "ALARME=3" "ALARME=5" "ALARME=3 DUREE=6" "ALARME=3 DUREE=72" "ALARME=3 TAU=1.5"; do
  ( echo "$v : $(env OMP_NUM_THREADS=2 $=v venv/bin/python $F ETTh2 TCN 24 2>&1 | tail -1)" >> donnees/alarme.log ) &
done; wait; echo fini >> donnees/alarme.log
