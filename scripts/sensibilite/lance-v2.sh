#!/bin/sh
# Reprise de la campagne de dérive avec la source corrigée (V2=1) : réglage graines 0-1, mesure unique graines neuves 30-34.
cd "$(dirname "$0")"; V=../series/venv/bin/python
V2=1 TACHES=6 caffeinate -i $V campagne.py derive reglage > resultats/derive-reglage-v2.log 2>&1 || exit 1
echo "réglage v2 fini $(date +%H:%M)" >> resultats/derive-reglage-v2.log
V2=1 TACHES=6 caffeinate -i $V campagne.py derive mesure > resultats/derive-mesure-v2.log 2>&1 || exit 1
echo "mesure v2 finie $(date +%H:%M)"
