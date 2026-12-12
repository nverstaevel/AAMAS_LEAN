#!/bin/sh
# Passages de conception (graines 0 à 4) pour calibrer les alarmes O3 ; 3 processus en parallèle.
cd "$(dirname "$0")"; V=../series/venv/bin/python
R="memory=200 radius=0.5 length_scale=0.3 noise=0.01 tau=3.0"
for s in S2 S1; do for g in 0 1 2 3 4; do for m in ctx-meca ctx gp-fenetre; do
  if [ $m = gp-fenetre ]; then A=""; else A=$R; fi
  echo "$s $m $g $A"
done; done; done | xargs -P 3 -L 1 sh -c 'OMP_NUM_THREADS=1 CALIB=calib caffeinate -i '"$V"' banc.py $0 $1 $2 $3 $4 $5 $6 $7 > calib/$0-$1-$2.json 2> calib/$0-$1-$2.err; echo "$0 $1 $2 fini $(date +%H:%M)"'
echo "calibrage fini $(date +%H:%M)"
