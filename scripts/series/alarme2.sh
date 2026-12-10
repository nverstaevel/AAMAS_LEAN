#!/bin/zsh
cd "$(dirname "$0")"
for v in "TAU=1.5 ALARME=0" "TAU=1.5 ALARME=5" "TAU=1.5 ALARME=5 DUREE=6" "TAU=1.5 ALARME=3 DUREE=6"; do
  ( echo "$v : $(env OMP_NUM_THREADS=2 $=v venv/bin/python agents2.py ETTh2 TCN 24 2>&1 | tail -1)" >> donnees/alarme2.log ) &
done; wait; echo fini >> donnees/alarme2.log
