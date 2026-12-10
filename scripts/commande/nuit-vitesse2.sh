#!/bin/zsh
# Plus de puissance : routes neuves 56–65, mêmes deux versions que 51–55. Règle fixée avant la mesure : un trajet qui n'arrive
# pas au bout (arrêté à 1 200 s) est compté à part, pour les deux versions, et sorti des totaux. Reprenable.
cd ${0:a:h}
R=$(seq 56 65 | paste -sd, -)
( ETIQUETTE=-base-56 ROUTES=$R nice venv/bin/python vitesse5/conseil.py mesure >> donnees/vitesse5-base-56.log 2>&1 ) &
( CONFORME=0.05 CONF0=donnees/vitesse5-conf-calib-r4.json ETIQUETTE=-conf-56 ROUTES=$R nice venv/bin/python vitesse5/conseil.py mesure >> donnees/vitesse5-conf-56.log 2>&1 ) &
wait; echo "mesure vitesse 56-65 finie" >> donnees/nuit-vitesse.log
