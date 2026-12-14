#!/bin/zsh
setopt null_glob
# La grande mesure, reprenable : zsh vitesse5/grand.sh DEBUT FIN [PROCESSUS] [conducteur]. L'ordinateur reste éveillé pendant le calcul.
cd "$(dirname "$0")/.."; a=$1; b=$2; n=${3:-8}; s=$4; mkdir -p donnees/grand; rm -f donnees/grand/*.pris
export XLA_FLAGS="--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=1" VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 RAYON_NUM_THREADS=1
for i in $(seq 1 $n); do
  ( k=3; while [ $k = 3 ]; do nice caffeinate -i venv/bin/python vitesse5/grand.py $a $b $s 2>> donnees/grand/erreurs.log; k=$?; done ) &
done; wait; echo "grande mesure $a–$b $s : $(ls donnees/grand | grep -c "^${s:+cond-}[0-9].*json$") routes"
