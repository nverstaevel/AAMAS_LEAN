#!/bin/sh
# Reprise du calibrage : passages avalés par xargs (ligne terminée par une espace) ; attend la première file.
cd "$(dirname "$0")"; V=../series/venv/bin/python
while kill -0 26114 2>/dev/null; do sleep 30; done
R="memory=200 radius=0.5 length_scale=0.3 noise=0.01 tau=3.0"
{ for g in 0 1 2 3 4; do echo "S2 gp-fenetre $g T=200000"; echo "S1 gp-fenetre $g T=1000000"; done
  for g in 1 2 3 4; do echo "S2 ctx-meca $g $R"; done
  for g in 0 1 2 3 4; do echo "S1 ctx-meca $g $R"; done
  for g in 0 1 2 3 4; do [ -s calib/S1-ctx-$g.json ] || echo "S1 ctx $g $R"; done; } |
while read s m g a; do echo "$s $m $g $a"; done | xargs -P 3 -L 1 sh -c 'n=$0-$1-$2; OMP_NUM_THREADS=1 CALIB=calib caffeinate -i '"$V"' banc.py "$0" "$@" > calib/$n.json 2> calib/$n.err; echo "$n fini $(date +%H:%M)"'
echo "calibrage fini $(date +%H:%M)"
