#!/usr/bin/env bash
# Vérifie que chaque résultat listé dans Verification.lean ne dépend que des
# trois axiomes standard de Lean (propext, Classical.choice, Quot.sound) :
# pas de sorryAx, pas d'axiome ajouté. Vérifie aussi que chaque module de
# AMAS/ est importé par AMAS.lean (donc compilé par lake build).
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== Modules importés par AMAS.lean"
manquants=0
while IFS= read -r f; do
  m="${f%.lean}"; m="${m//\//.}"
  if ! grep -qx "import $m" AMAS.lean; then echo "Module non importé : $m"; manquants=1; fi
done < <(find AMAS -name '*.lean' | sort)
[ "$manquants" -eq 0 ] || exit 1

echo "== Axiomes des résultats principaux"
sortie="$(lake env lean Verification.lean 2>&1)"
attendus=$(grep -c '^#print axioms' Verification.lean)
obtenus=$(printf '%s\n' "$sortie" | grep -cE "depends on axioms|does not depend on any axioms" || true)
if [ "$attendus" -ne "$obtenus" ]; then
  printf '%s\n' "$sortie"
  echo "Attendu $attendus résultats, obtenu $obtenus (erreur de compilation ou nom inconnu ?)"
  exit 1
fi
mauvais=$(printf '%s\n' "$sortie" | grep "depends on axioms" \
  | sed -E 's/.*\[(.*)\].*/\1/' | tr ',' '\n' | sed 's/^ *//' \
  | grep -vxE 'propext|Classical.choice|Quot.sound' || true)
if [ -n "$mauvais" ]; then
  printf '%s\n' "$sortie" | grep -E "$(printf '%s\n' "$mauvais" | sort -u | paste -sd'|' -)"
  echo "Axiomes non standard détectés : $(printf '%s\n' "$mauvais" | sort -u | paste -sd' ' -)"
  exit 1
fi
echo "OK : $obtenus résultats, uniquement propext, Classical.choice et Quot.sound."
