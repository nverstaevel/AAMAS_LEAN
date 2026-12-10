#!/bin/zsh
# Mesure de la borne conforme sur la vitesse (v5 corrigée), routes neuves 51–55 : sans calibration (référence) et avec la borne
# conforme en logarithme (α = 5 %), partant de l'échelle calibrée sur la route de réglage 4. Reprenable (les routes faites sont gardées).
cd ${0:a:h}
R=51,52,53,54,55
( ETIQUETTE=-base-51 ROUTES=$R nice venv/bin/python vitesse5/conseil.py mesure >> donnees/vitesse5-base-51.log 2>&1 ) &
( CONFORME=0.05 CONF0=donnees/vitesse5-conf-calib-r4.json ETIQUETTE=-conf-51 ROUTES=$R nice venv/bin/python vitesse5/conseil.py mesure >> donnees/vitesse5-conf-51.log 2>&1 ) &
wait; echo "mesure vitesse conforme finie" >> donnees/nuit-vitesse.log
