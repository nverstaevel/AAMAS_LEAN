#!/bin/sh
# GP global ARD : attend la fin de la zone fixe sur UCI, puis réglage et mesure (3 processus).
cd "$(dirname "$0")/../uci"
while pgrep -f "campagne.py uci" > /dev/null; do sleep 60; done
OMP_NUM_THREADS=2 TACHES=3 caffeinate -i ../series/venv/bin/python ard.py > resultats/ard.log 2>&1 && echo "ard fini $(date +%H:%M)"
