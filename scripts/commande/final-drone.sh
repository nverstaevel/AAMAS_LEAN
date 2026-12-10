#!/bin/zsh
# Mesure du drone 2D, entrée réduite, tube appris : graines neuves 11–15 (30 vols d'apprentissage chacune, qui reprennent
# s'ils sont interrompus), puis vols sur les départs neufs 3000–3009 : a priori seul, agents qui apprennent en vol.
cd ${0:a:h}
D=$(seq 3000 3009 | paste -sd, -)
for g in 11 12 13 14 15; do
  (
  [ -f donnees/drone-modele-$g-reduite-tube2.npz ] || TUBE2=1 ENTREE=reduite MODELE=-reduite-tube2 EPISODES=30 nice venv/bin/python drone.py apprend $g >> donnees/drone-apprend-$g-reduite-tube2.log 2>&1
  [ -f donnees/drone-apprend-$g-final-0.0.json ] || TUBE2=1 ENTREE=reduite MODELE=-reduite-tube2 DEPARTS=$D NOM=final nice venv/bin/python drone.py vole $g a_priori apprend > donnees/drone-final-$g.log 2>&1
  echo "graine $g finie"
  ) &
done
wait; echo "mesure du drone finie"
