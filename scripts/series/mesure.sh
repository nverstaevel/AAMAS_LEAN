#!/bin/zsh
# Mesure unique de la v2 sur les jeux réservés (ETTm1, Weather, ECL, Traffic ; horizons 24, 48, 96 ; 3 graines), rien réglé dessus.
# REPRENABLE : après un arrêt de la machine, relancer simplement  ./mesure.sh  depuis scripts/series ; tout ce qui est fini est sauté.
#  - étape 1, exports : le TCN du banc est entraîné puis ses prévisions exportées, graine par graine (donnees/base-*.npz,
#    écrits d'un coup). Une graine sans export a son point de contrôle effacé (il peut être partiel) et repart de zéro.
#  - étape 2, agents : agents2.py, une graine à la fois (donnees/mesure/v2-*.json, écrits d'un coup).
# Perte maximale lors d'un arrêt : la graine en cours de chaque tâche. Journaux : donnees/logs/. Avancement : donnees/logs/etat.txt
# usage : ./mesure.sh [tout|exports|agents]
setopt null_glob
cd "$(dirname "$0")"; mkdir -p donnees/logs donnees/mesure
cas() { for H in 24 48 96; do for j in ETTm1 Weather ECL Traffic; do echo "$j $H"; done; done }
case ${1:-tout} in
  un-export)
    j=$2; H=$3; manque=0
    for g in 0 1 2; do
      if [[ ! -f donnees/base-$j-TCN-$H-$g.npz ]]; then manque=1; rm -rf onlinetsf/checkpoints/${j}_60_${H}_TCN_RevIN_online_ftM_*_test_$g; fi
    done
    (( manque )) && OMP_NUM_THREADS=2 venv/bin/python -u exporte.py $j TCN $H >> donnees/logs/export-$j-$H.log 2>&1
    echo "$(date '+%d/%m %H:%M') export $j $H : $(ls donnees/base-$j-TCN-$H-*.npz 2>/dev/null | wc -l | tr -d ' ')/3" >> donnees/logs/etat.txt ;;
  un-agents)
    j=$2; H=$3
    [[ $(ls donnees/base-$j-TCN-$H-*.npz 2>/dev/null | wc -l) -eq 3 ]] || { echo "$(date '+%d/%m %H:%M') agents $j $H : exports incomplets, sauté" >> donnees/logs/etat.txt; exit 0 }
    MESURE=1 OMP_NUM_THREADS=2 venv/bin/python -u agents2.py $j TCN $H >> donnees/logs/agents-$j-$H.log 2>&1
    echo "$(date '+%d/%m %H:%M') agents $j $H : $(ls donnees/mesure/v2-$j-TCN-$H-*.json 2>/dev/null | wc -l | tr -d ' ')/3" >> donnees/logs/etat.txt ;;
  exports) cas | xargs -P 4 -L 1 ./mesure.sh un-export ;;
  agents)  cas | xargs -P 3 -L 1 ./mesure.sh un-agents ;;
  tout)    caffeinate -i ./mesure.sh exports; caffeinate -i ./mesure.sh agents; echo "$(date '+%d/%m %H:%M') mesure finie" >> donnees/logs/etat.txt ;;
esac
