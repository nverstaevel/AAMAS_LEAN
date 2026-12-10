#!/bin/zsh
# Mesure de la borne conforme sur le drone : graines 11–15, mêmes agents que la mesure de référence (drone-modele-$g-reduite-tube2),
# seule la borne change. Calibration agents figés sur les départs 520–529 (jamais mesurés), puis vols qui apprennent sur les départs
# neufs 3000–3009, comme la référence. Configuration choisie sur la graine de réglage 0 : CONF (variables d'environnement). Reprenable.
cd ${0:a:h}
CONF=(TUBE2=1 CONFORME=0.05 CLOG=1 CAGENT=1 GAMMA_C=0.2 ${=KCRIT_OPT} ENTREE=reduite MODELE=-reduite-tube2)
C=$(seq 520 529 | paste -sd, -); D=$(seq 3000 3009 | paste -sd, -)
for g in 11 12 13 14 15; do
  (
  [ -f donnees/drone-ech-$g-calib.json ] || env $CONF DEPARTS=$C NOM=calib nice venv/bin/python drone.py vole $g fige > donnees/drone-calib-$g.log 2>&1
  [ -f donnees/drone-apprend-$g-final-conf-0.0.json ] || env $CONF ECH0=donnees/drone-ech-$g-calib.json ECHA0=donnees/drone-echa-$g-calib.json DEPARTS=$D NOM=final-conf nice venv/bin/python drone.py vole $g apprend > donnees/drone-final-conf-$g.log 2>&1
  echo "graine $g finie" >> donnees/nuit-drone.log
  ) &
done
wait; echo "mesure du drone conforme finie" >> donnees/nuit-drone.log
