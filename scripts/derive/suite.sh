#!/bin/zsh
# attend la fin de la 2e passe, puis règle la combinaison agents + noyau sur fenêtre (validation)
while pgrep -f "derive.py reglage" >/dev/null; do sleep 30; done
PASSE=2 TACHES=6 caffeinate -i ../series/venv/bin/python derive.py reglage agents-noyau > resultats/reglage-3.log 2>&1
echo "réglage combinaison fini" >> resultats/reglage-3.log
