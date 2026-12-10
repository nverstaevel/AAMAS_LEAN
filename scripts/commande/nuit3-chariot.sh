#!/bin/zsh
# Chariot, graines neuves 11–15 (modèles tube2) : borne conforme (log, par agent, KCRIT=4),
# calibrée sur 540–559 figé, mesurée sur 3000–3009 comme la seconde mesure. Reprenable.
cd "$(dirname "$0")"
D=$(seq 3000 3009 | paste -sd, -); C=$(seq 540 559 | paste -sd, -)
for g in 11 12 13 14 15; do (
  [ -f donnees/chariot2-ech-$g-tube2-calib.json ] || TUBE2=1 MODELE=-tube2 CONFORME=0.05 KCRIT=4 DEPARTS=$C NOM=calib nice venv/bin/python chariot2.py evalue $g bouclier > donnees/chariot2-calib-$g.log 2>&1
  [ -f donnees/chariot2-bouclier-$g-tube2-final2-conf.json ] || TUBE2=1 MODELE=-tube2 CONFORME=0.05 KCRIT=4 ECH0=donnees/chariot2-ech-$g-tube2-calib.json ECHA0=donnees/chariot2-echa-$g-tube2-calib.json DEPARTS=$D NOM=final2-conf nice venv/bin/python chariot2.py evalue $g bouclier > donnees/chariot2-final2-conf-$g.log 2>&1
  echo "graine $g finie $(date +%H:%M)" >> donnees/nuit3-chariot.log ) &
done
wait; echo "mesure conforme du chariot finie $(date +%H:%M)" >> donnees/nuit3-chariot.log
