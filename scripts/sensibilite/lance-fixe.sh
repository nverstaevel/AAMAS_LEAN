#!/bin/sh
# Variante ctx-sens-fixe (zone_follows=False) : UCI tout de suite, en parallèle de la campagne principale
# (2 processus) ; la dérive après la fin de la campagne principale (lance.sh, pid 60256).
cd "$(dirname "$0")"; V=../series/venv/bin/python
FIXE=1 TACHES=2 caffeinate -i $V campagne.py uci reglage > resultats/uci-reglage-fixe.log 2>&1 || exit 1
FIXE=1 TACHES=2 caffeinate -i $V campagne.py uci mesure > resultats/uci-mesure-fixe.log 2>&1 || exit 1
echo "uci fixe fini $(date +%H:%M)"
while kill -0 60256 2>/dev/null; do sleep 60; done
FIXE=1 TACHES=6 caffeinate -i $V campagne.py derive reglage > resultats/derive-reglage-fixe.log 2>&1 || exit 1
FIXE=1 TACHES=6 caffeinate -i $V campagne.py derive mesure > resultats/derive-mesure-fixe.log 2>&1 || exit 1
echo "variante fixe finie $(date +%H:%M)"
