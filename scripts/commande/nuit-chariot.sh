#!/bin/zsh
# Reprend la mesure du chariot (suspendue pendant les essais conformes) quand les mesures du drone sont finies.
cd ${0:a:h}
until grep -q "mesure du drone conforme finie" donnees/nuit-drone.log 2>/dev/null && grep -q "mesure du drone finie" donnees/final-drone.log 2>/dev/null; do sleep 60; done
xargs kill -CONT < donnees/chariot-suspendu-pids.txt
echo "chariot repris $(date +%H:%M)" >> donnees/nuit-chariot.log
