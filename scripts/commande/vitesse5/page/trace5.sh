#!/bin/zsh
# Rejoue pour la page les dix routes de la dernière mesure (66 à 75) : quatre processus, les mêmes que ceux de mesure-preavis.sh.
cd "$(dirname "$0")/../.."
for l in 66 71; do for v in ref pv; do
  LOT=$l VARIANTE=$v nice venv/bin/python vitesse5/page/trace5.py > donnees/trace5-$v-$l.log 2>&1 &
done; done; wait
echo "conduites rejouées : $(ls donnees/trace5-*-*.json | wc -l) sur 30"; grep -h -o "DIFF.*" donnees/trace5-{ref,pv}-*.log
