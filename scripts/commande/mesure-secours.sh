#!/bin/zsh
# Secours GP-MPC, mesure une fois : graines neuves 16–20 (modèles tube2 appris en 30 épisodes), départs 3000–3009.
# Trois variantes sur les mêmes départs : bouclier seul, GP-MPC seul, hybride (kCELL quand garanti, GP-MPC sinon). Reprenable.
cd "$(dirname "$0")"
D=$(seq 3000 3009 | paste -sd, -)
for g in 16 17 18 19 20; do (
  [ -f donnees/chariot2-modele-$g-tube2.npz ] || { TUBE2=1 EPISODES=30 nice venv/bin/python chariot2.py apprend $g > donnees/chariot2-apprend-$g-tube2.log 2>&1 &&
      mv donnees/chariot2-modele-$g.npz donnees/chariot2-modele-$g-tube2.npz && mv donnees/chariot2-apprentissage-$g.json donnees/chariot2-apprentissage-$g-tube2.json; }
  [ -f donnees/chariot2-hybride-$g-tube2-secours.json ] || TUBE2=1 MODELE=-tube2 DEPARTS=$D NOM=secours nice venv/bin/python chariot2.py evalue $g bouclier gp_mpc hybride 2>&1 | grep -E "^(bouclier|gp_mpc|hybride) graine|GP-MPC appris|Error|Traceback" > donnees/chariot2-secours-$g.log
  echo "graine $g finie $(date +%H:%M)" >> donnees/mesure-secours.log ) &
done
wait; echo "mesure du secours finie $(date +%H:%M)" >> donnees/mesure-secours.log
