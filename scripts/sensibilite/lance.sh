#!/bin/sh
# Campagne complète : réglages sur validation, puis mesure unique, pour les trois bancs.
cd "$(dirname "$0")"; V=../series/venv/bin/python
for b in regimes uci derive; do
  TACHES=6 caffeinate -i $V campagne.py $b reglage > resultats/$b-reglage.log 2>&1 || exit 1
  TACHES=6 caffeinate -i $V campagne.py $b mesure > resultats/$b-mesure.log 2>&1 || exit 1
done
echo "campagne finie"
