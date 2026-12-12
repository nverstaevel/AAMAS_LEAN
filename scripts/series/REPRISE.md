# Séries temporelles : prévision en ligne avec agents contexte

## Cadre de référence (10 décembre 2026)
- Tâche choisie par l'utilisateur : PRÉVISION en ligne. Point de départ des agents : TimeCIEL (origine/, github.com/jordanlv/TimeCIEL,
  classification ; agents = un hyper-rectangle par pas de temps).
- Banc : OnlineTSF (onlinetsf/, github.com/SJTU-DMTai/OnlineTSF, PROCEED KDD 2025) : ETTh2, ETTm1, Weather, ECL, Traffic ; découpage
  20/5/75 ; horizons 24/48/96 ; vérité terrain disponible H pas plus tard (pas de fuite) ; MSE/MAE ; 3 graines. Aucune méthode ne donne
  d'intervalles. Données dans onlinetsf/dataset (ETT : dépôt ETDataset ; autres : huggingface thuml/Time-Series-Library).
- Seule modification du dépôt : run.py, appel exp.train(...) rétabli (commenté par erreur dans le commit 0a86461 : rien n'était entraîné).
- Environnement : scripts/series/venv (torch, MPS disponible ; le dépôt ne gère que CUDA, donc CPU).

## Reproduction, TCN, ETTh2, horizon 24, 3 graines (repro-etth2.sh)
| méthode | MSE obtenu | publié | MAE obtenu | publié |
| figé    | 3,234 ± 0,13 | 3,156 | 0,741 | 0,729 |
| GD      | 3,204 ± 0,03 | 3,223 | 0,714 | 0,727 |
| PROCEED | 3,007 ± 0,06 | 2,908 | 0,662 | 0,659 |
Reproduit à la dispersion des graines près (PROCEED un peu au-dessus en MSE, MAE identique).

## Discipline
Réglage : ETTh2 seulement. Mesure une seule fois sur jeux réservés (ETTm1, Weather, ECL, Traffic), rien réglé dessus.

## Agents v1 (agents.py), réglage ETTh2, TCN figé, H = 24, 3 graines (exporte.py : prévisions du banc, MSE identique au banc)
- Agents partagés entre variables ; contexte (heure, dernière valeur, erreur moyenne et dernière erreur connues du modèle de base) ;
  RLS à oubli par agent ; erreur annoncée par pas d'horizon ; borne conforme adaptative par pas d'horizon, retard H.
- Réglages par défaut (rien encore réglé) : MSE 3,204 (base 3,234), MAE 0,733 (0,741) ; couverture 0,901 pour 0,90, largeur 3,68.
  Ablation un seul agent global (SEUL=1) : MSE 3,235 (aucun gain), largeur 4,14. Références : GD 3,204, PROCEED 3,007.
- 16–19 % des échantillons sans agent mûr et utile (statut « base ») : MSE ≈ 10, plus de la moitié de l'erreur totale.
  Les agents atteignent la capacité (512).

## Échantillons non couverts (réglage ETTh2, TCN, H = 24)
- Plafond : sans limite, ~2 400 agents (graine 0) ; MSE 3,320 → 3,316 : le plafond n'était pas le verrou.
- Sans aucun agent (5 %) : le TCN fait MSE ≈ 31 (moitié de l'erreur totale). L'agent le plus proche (TimeCIEL, PROCHE=1) fait pire (19).
- La prévision naïve (dernière valeur) : MSE 1,818, MAE 0,688 sur le test (vérifié depuis le CSV brut) : bat TCN figé, GD et TCN+PROCEED
  (3,007) ; seul PatchTST+PROCEED fait mieux (1,735, MAE 0,579). Variable LULL : MSE naïf 7.
- REPLI=1 (sans agent : dernière valeur) + CAP=8192 : MSE 1,745, MAE 0,643, couverture 0,901, largeur 3,41 (3 graines, réglage).
  La leçon du chariot : savoir qu'on ne sait pas, et passer la main à un prédicteur sûr.

## Agents v2 (agents2.py) : trois sortes d'agents, chacun sa criticité
- Sources : TCN figé, dernière valeur ; criticité = erreur glissante connue (vérité arrivée H pas plus tard), par variable et pas.
- Contexte : tube sur (heure, dernière valeur, erreur signée moyenne TCN, |erreur| TCN, |erreur| naïve) ; RLS par pas d'horizon sur
  [φ, TCN − naïf, 1], cible y − naïf ; criticité = erreur / erreur de la meilleure source. SNC : incompétence → créer, voisin bon →
  étendre, inexactitude → rétracter, nuisible durablement → détruire.
- Prévision : actifs mûrs et utiles, sinon voisins, sinon repli sur une source ; intervalle conforme adaptatif par pas (retard H).
- Repli (3 graines, réglage) : naïf MSE 1,6495 / MAE 0,6130 / couv. 0,901 / largeur 3,195 (défaut) ; repli appris (source la moins
  critique dans l'inconnu, EMA_INC 0,05 / 0,005 / 0,001) : 2,098 / 2,028 / 2,054. Le passé dit que le TCN y est meilleur en
  moyenne ; ce sont ses déraillements futurs qui coûtent. Choix de la source sûre = réglage sur ETTh2.
- ETTh2 contient des pannes de capteur (valeurs figées ; LULL bloquée à −31,46 en avril 2017, ~50 écarts-types) gardées par le banc.
- Balayage (balayage-v2.sh → donnees/balayage-v2.log), R=0,25 : 1,685 ; R=1,0 : 1,665 / MAE 0,607.

## Page (docs/series.html)
venv/bin/python agents2.py ETTh2 TCN 24 0 avec SAUVE=1 → donnees/v2-ETTh2-TCN-24-0.npz ;
venv/bin/python page/trace.py && python3 page/assemble.py ; puis python3 scripts/menu.py depuis la racine.
- Balayage complet (3 graines) : R 0,25 1,685 ; R 1,0 1,665 ; LAM 0,99 1,704 ; LAM 0,999 1,649 ; VOIS 0 1,802 ; VOIS 0,5 1,717 ;
  TAU 1,5 1,631 / MAE 0,603 (retenu) ; TAU 3 1,668 ; NMIN 10 1,665 ; NMIN 40 1,650.
- Retards par pas (RETARD='pas', défaut) : le pas h vérifié h heures après (sa valeur est dans la fenêtre) : même MSE, largeur 3,195 → 3,176.
- Surprise à un pas (|x_k − ŷ_{k−1,1}| / demi) : sauts > 5σ vus dans l'heure 22/26 au seuil 3 (0,5 % de fausses alarmes), 17/26 au
  seuil 5 (0,2 %). Le repli voit l'inconnu (73 % une heure après un saut, 19 % sinon) mais précision 5 % comme alarme.
- Alarme (ALARME=seuil, DUREE) : agir ne gagne presque rien (TAU 1,5 : 1,631 → 1,627 au seuil 5) ; défaut ALARME=0, surprise mesurée.
- Défauts actuels : 3 graines MSE 1,6306, MAE 0,6029, couverture 0,901, largeur 3,087 ; graine 0 : plafond 4 096 atteint.
- La validation du banc a 24 trous (chargeur mélangé, drop_last) ; le test est continu. L'alarme ne compare que des heures consécutives.

## MESURE sur jeux réservés (lancée le 2026-12-10) — REPRENDRE APRÈS UN ARRÊT
Depuis scripts/series :  ./mesure.sh   (sous caffeinate ; refait seulement ce qui manque).
- Étape 1, exports : TCN du banc entraîné puis prévisions exportées (donnees/base-<jeu>-TCN-<H>-<g>.npz, écrits d'un coup).
  Une graine sans export voit son point de contrôle effacé (peut-être partiel) et repart de zéro. Taux d'apprentissage repris
  des scripts du banc (ETTm1 0,0001 ; Weather 0,001 ; ECL et Traffic 0,003).
- Étape 2, agents : agents2.py avec MESURE=1, une graine à la fois (donnees/mesure/v2-<jeu>-TCN-<H>-<g>.json, écrits d'un coup ;
  réglages inclus). Sautée tant que les 3 exports du cas ne sont pas là.
- Perte maximale lors d'un arrêt : la graine en cours de chaque tâche. Avancement : donnees/logs/etat.txt ; journaux donnees/logs/.
- Réglages : ceux de la v2 fixés sur ETTh2 (TAU 1,5, RETARD par pas, ALARME 0, repli naïf, CAP 4096). NE RIEN RÉGLER sur ces jeux.
- Avant la mesure, sans changer aucun résultat sur ETTh2 (vérifié champ par champ, graine 0) : criticité des agents en cache ;
  rien de taille (N, 2, H, C) en mémoire, prévisions en tampon circulaire, mesures cumulées ; export de la seule dernière valeur de x.
  Corrigé pour les données à la minute (ETTm1, Weather) : ordre de la validation trié aussi par minute ; « consécutif » = un pas
  de temps du jeu.
- Chiffres publiés du banc (arXiv 2412.08435v5, tableaux 3 et 4) : publies.py.
