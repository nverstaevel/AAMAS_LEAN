#!/bin/zsh
# Plus de puissance : graines neuves 16–20, même protocole que 11–15. Apprentissage (tube appris, 30 vols), puis sur les départs
# neufs 3000–3009 : la référence (vols qui apprennent) et la borne conforme (log, par agent, KCRIT=4 ; calibrée sur 520–529). Reprenable.
cd ${0:a:h}
D=$(seq 3000 3009 | paste -sd, -); C=$(seq 520 529 | paste -sd, -)
CONF=(TUBE2=1 CONFORME=0.05 CLOG=1 CAGENT=1 GAMMA_C=0.2 KCRIT=4 ENTREE=reduite MODELE=-reduite-tube2)
for g in 16 17 18 19 20; do
  (
  [ -f donnees/drone-modele-$g-reduite-tube2.npz ] && [ -f donnees/drone-apprentissage-$g-reduite-tube2.json ] && grep -q '"episodes": 30' donnees/drone-apprentissage-$g-reduite-tube2.json || TUBE2=1 ENTREE=reduite MODELE=-reduite-tube2 EPISODES=30 nice venv/bin/python drone.py apprend $g >> donnees/drone-apprend-$g-reduite-tube2.log 2>&1
  [ -f donnees/drone-apprend-$g-final-0.0.json ] || TUBE2=1 ENTREE=reduite MODELE=-reduite-tube2 DEPARTS=$D NOM=final nice venv/bin/python drone.py vole $g apprend > donnees/drone-final-$g.log 2>&1
  [ -f donnees/drone-ech-$g-calib.json ] || env $CONF DEPARTS=$C NOM=calib nice venv/bin/python drone.py vole $g fige > donnees/drone-calib-$g.log 2>&1
  [ -f donnees/drone-apprend-$g-final-conf-0.0.json ] || env $CONF ECH0=donnees/drone-ech-$g-calib.json ECHA0=donnees/drone-echa-$g-calib.json DEPARTS=$D NOM=final-conf nice venv/bin/python drone.py vole $g apprend > donnees/drone-final-conf-$g.log 2>&1
  echo "graine $g finie" >> donnees/nuit2-drone.log
  ) &
done
wait; echo "mesure du drone 16-20 finie" >> donnees/nuit2-drone.log
