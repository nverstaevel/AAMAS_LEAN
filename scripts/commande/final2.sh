#!/bin/zsh
# Mesure finale du chariot avec le tube appris (TUBE2=1) : graines neuves 11–15, départs neufs 3000–3009 et le départ du banc.
# Reprend où elle s'est arrêtée (chaque fichier déjà écrit n'est pas refait).
cd ${0:a:h}
D=$(seq 3000 3009 | paste -sd, -)
for g in 11 12 13 14 15; do
  (
  [ -f donnees/chariot2-modele-$g-tube2.npz ] || { TUBE2=1 EPISODES=30 venv/bin/python chariot2.py apprend $g > donnees/chariot2-apprend-$g-tube2.log 2>&1 &&
      mv donnees/chariot2-modele-$g.npz donnees/chariot2-modele-$g-tube2.npz && mv donnees/chariot2-apprentissage-$g.json donnees/chariot2-apprentissage-$g-tube2.json; }
  [ -f donnees/chariot2-bouclier-$g-tube2-final2.json ] || TUBE2=1 MODELE=-tube2 DEPARTS=$D NOM=final2 venv/bin/python chariot2.py evalue $g a_priori appris bouclier > donnees/chariot2-final2-$g.log 2>&1
  [ -f donnees/chariot2-bouclier-$g-tube2-banc.json ] || TUBE2=1 MODELE=-tube2 venv/bin/python chariot2.py evalue $g a_priori appris bouclier >> donnees/chariot2-final2-$g.log 2>&1
  [ -f donnees/gpmpc-$g-banc.json ] || venv/bin/python gpmpc.py $g > donnees/gpmpc-$g.log 2>&1
  ls donnees/gpmpc-$g-3000* >/dev/null 2>&1 || venv/bin/python gpmpc.py $g $D >> donnees/gpmpc-$g.log 2>&1
  echo "graine $g finie"
  ) &
done
wait; echo "mesure finale 2 finie"
