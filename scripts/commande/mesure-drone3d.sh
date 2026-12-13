#!/bin/zsh
# Mesure du drone 3D, limites du fichier remises dans l'ordre de l'état (LIMITES3D=ordre) : la recette du 2D, figée (entrée réduite,
# tube appris, 30 vols d'apprentissage), graines neuves 11–15, départs neufs 3000–3009, sans vent. Reprenable.
# Références, une fois chacune (elles n'apprennent pas) : le modèle faux seul, par graine ; notre contrôleur avec le vrai modèle ; le MPC
# (vrai modèle) et le PID du banc.
cd ${0:a:h}
export DIM=3 TUBE2=1 ENTREE=reduite LIMITES3D=ordre D=$(seq 3000 3009 | paste -sd, -)
graine() {
  g=$1; export MODELE=-reduite-tube2
  grep -q '"episodes": 30' donnees/drone3d-ordre-apprentissage-$g-reduite-tube2.json 2>/dev/null || EPISODES=30 venv/bin/python drone.py apprend $g >> donnees/drone3d-ordre-apprend-$g.log 2>&1
  [ -f donnees/drone3d-ordre-apprend-$g-final-0.0.json ] || DEPARTS=$D NOM=final venv/bin/python drone.py vole $g a_priori apprend > donnees/drone3d-ordre-final-$g.log 2>&1
  echo "graine $g finie"
}
[ -n "$1" ] && { graine $1; exit; }
printf '%s\n' 11 12 13 14 15 | xargs -P 3 -I{} zsh $0:a {}
COEF=1 DEPARTS=$D ETIQUETTE=-ordre-final venv/bin/python diagnostic/drone3d_faisable.py > donnees/drone3d-ordre-vrai-final.log 2>&1
MODELE=-reduite-tube2 DEPARTS=$D NOM=final venv/bin/python drone.py vole 11 mpc_vrai pid > donnees/drone3d-ordre-bases-final.log 2>&1
echo "mesure du drone 3D finie"
