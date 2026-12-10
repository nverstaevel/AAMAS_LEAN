#!/bin/zsh
# Chariot, graines neuves 11–15 (modèles tube2), 8 votants au lieu de 4 (piste trouvée sur le réglage), départs 3000–3009.
# À comparer à chariot2-bouclier-$g-tube2-final2.json. Reprenable.
cd "$(dirname "$0")"
D=$(seq 3000 3009 | paste -sd, -)
for g in 11 12 13 14 15; do (
  [ -f donnees/chariot2-bouclier-$g-tube2-final2-k8.json ] || TUBE2=1 MODELE=-tube2 KCELL='{"k":8}' DEPARTS=$D NOM=final2-k8 nice venv/bin/python chariot2.py evalue $g bouclier > donnees/chariot2-final2-k8-$g.log 2>&1
  echo "graine $g finie $(date +%H:%M)" >> donnees/nuit4-chariot.log ) &
done
wait; echo "mesure 8 votants finie $(date +%H:%M)" >> donnees/nuit4-chariot.log
