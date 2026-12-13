#!/bin/zsh
# Bases et hybride du drone, mesure une fois : graines neuves 11–20 (modèles tube2 déjà appris), départs neufs 3000–3009.
# MPC du banc avec le vrai modèle, avec le modèle faux, PID du banc ; hybride : kCELL quand le pas est garanti, MPC à modèle faux (hybride_vrai : à vrai modèle, borne haute)
# sinon (les agents apprennent en vol, comme la référence « apprend »). Cinq graines à la fois. Reprenable.
cd ${0:a:h}
D=$(seq 3000 3009 | paste -sd, -)
lance() { g=$1
  for v in mpc_vrai mpc_faux pid hybride hybride_vrai; do
    [ -f donnees/drone-$v-$g-final-0.0.json ] || TUBE2=1 ENTREE=reduite MODELE=-reduite-tube2 DEPARTS=$D NOM=final nice venv/bin/python drone.py vole $g $v 2>&1 | grep -E "^$v |Traceback|Error" >> donnees/drone-hybride-$g.log
  done
  echo "graine $g finie $(date +%H:%M)" >> donnees/mesure-drone-hybride.log; }
for g in 11 12 13 14 15; do lance $g & done; wait
for g in 16 17 18 19 20; do lance $g & done; wait
echo "mesure finie $(date +%H:%M)" >> donnees/mesure-drone-hybride.log
