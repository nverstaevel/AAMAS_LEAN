#!/bin/zsh
# Rejoue pour la page les dix premières routes neuves de la comparaison des corrections, trois conduites chacune (huit à la fois).
cd "$(dirname "$0")/../.."
export XLA_FLAGS="--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1" VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
for r in $(seq 910388 910397); do for c in conducteur ancien corrige; do echo $r $c; done; done |
  caffeinate -i xargs -P 8 -L 1 sh -c 'venv/bin/python vitesse5/page/trace5.py $0 $1 > donnees/trace5-$0-$1.log 2>&1'
echo "conduites rejouées : $(ls donnees/trace5-9103[89]*.json | wc -l) sur 30"; grep -l "DIFF" donnees/trace5-9103[89]*.log
