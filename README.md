# Formalisation de la théorie des AMAS en Lean 4

Formalisation, en Lean 4, du théorème de l'adéquation fonctionnelle de la
théorie des AMAS (*Adaptive Multi-Agent Systems*), de sa réciproque, et
d'une dynamique d'auto-organisation fondée sur la criticité.

Toutes les preuves sont complètes : aucun `sorry`, aucun axiome ajouté.

Le travail a été mené en trois jours avec un LLM (Claude Code), dans une
boucle où le LLM propose les définitions, les règles coopératives, les
preuves et les simulations ; Lean vérifie chaque preuve ; la simulation
compare à l'état de l'art et réfute les règles qui ne marchent pas ; le
chercheur oriente et juge. Rien de ce qu'écrit le LLM n'est cru sur parole :
la vérification automatique (`lake build --wfail`, audit des axiomes)
tourne à chaque modification du dépôt.

**Synthèse** : ce qui est garanti, ce qui ne l'est pas, et quand choisir un AMAS :
<https://nverstaevel.github.io/AAMAS_LEAN/synthese.html> (source : `docs/synthese.html`).

**Présentation de la théorie et de la démarche** (pour une première lecture) :
<https://nverstaevel.github.io/AAMAS_LEAN/presentation.html> (source :
`docs/presentation.html`).

**Représentation graphique de la preuve** :
<https://nverstaevel.github.io/AAMAS_LEAN/> (source :
`docs/chaine-de-preuve.html`).

**Démonstration phare : un entrepôt robotisé dont la coopération est prouvée**
(AMAS comparé à PIBT et à des robots sans coopération, avec ou sans moniteur
tiré des preuves) : <https://nverstaevel.github.io/AAMAS_LEAN/entrepot.html>
(source : `docs/entrepot.html`).

**Présentation des vingt-trois applications et de leur apport à la théorie** :
<https://nverstaevel.github.io/AAMAS_LEAN/applications.html> (source :
`docs/applications.html`).

**Simulation de la patrouille multi-robot** (AMAS comparé à un glouton et à
une marche aléatoire, propriétés prouvées affichées en direct) :
<https://nverstaevel.github.io/AAMAS_LEAN/simulation.html> (source :
`docs/simulation.html`).

**Simulation de la recharge de véhicules électriques** (coupure aléatoire de
l'article comparée à la coupure AMAS par criticité) :
<https://nverstaevel.github.io/AAMAS_LEAN/recharge.html> (source :
`docs/recharge.html`).

**Simulation de l'emploi du temps** (AMAS comparé à min-conflicts) :
<https://nverstaevel.github.io/AAMAS_LEAN/emploi-du-temps.html> (source :
`docs/emploi-du-temps.html`).

**Simulation des feux sur les boulevards de Toulouse** (AMAS comparé à
max-pressure et à un plan fixe) :
<https://nverstaevel.github.io/AAMAS_LEAN/feux-toulouse.html> (source :
`docs/feux-toulouse.html`).

**Simulation de la symbiose industrielle** (AMAS comparé à un plan centralisé
et à une bourse aux déchets) :
<https://nverstaevel.github.io/AAMAS_LEAN/symbiose.html> (source :
`docs/symbiose.html`).

**Simulation de la coordination des secours sur un incendie** (AMAS comparé
à une affectation au plus proche et à un plan par secteurs) :
<https://nverstaevel.github.io/AAMAS_LEAN/secours.html> (source :
`docs/secours.html`).

**Simulation de la tarification B2B** (AMAS comparé au Thompson sampling
logistique avec programme linéaire de capacité) :
<https://nverstaevel.github.io/AAMAS_LEAN/pricing.html> (source :
`docs/pricing.html`).

**Simulation des processus gaussiens locaux** (AMAS de GP locaux comparé à un
processus gaussien global) :
<https://nverstaevel.github.io/AAMAS_LEAN/processus-gaussiens.html> (source :
`docs/processus-gaussiens.html`).

**Simulation du classifieur par agents contexte** (comparé à XCSF) :
<https://nverstaevel.github.io/AAMAS_LEAN/classifieur.html> (source :
`docs/classifieur.html`).

**Simulation des agents contexte à processus gaussien local** (comparés au
rBCM, à SGPR/SVGP, à LGPR et à XCSF) :
<https://nverstaevel.github.io/AAMAS_LEAN/contextes-gp.html> (source :
`docs/contextes-gp.html`).

**Simulation des fourmis fourrageuses** (cas d'étude de Z. Graja, comparé à
CPFA, DDSA et un contrôleur appris) :
<https://nverstaevel.github.io/AAMAS_LEAN/fourmis.html> (source : `docs/fourmis.html`).

**Essaim qui prend une forme et se répare** (comparé à l'échange de buts) :
<https://nverstaevel.github.io/AAMAS_LEAN/essaim.html> (source : `docs/essaim.html`,
mesures : `scripts/essaim-mesures.js`).

**Cache-cache face à des agents appris** (d'après Baker et coll., 2019) :
<https://nverstaevel.github.io/AAMAS_LEAN/cache-cache.html> (source : `docs/cache-cache.html`,
entraînement et mesures : `scripts/cache-cache/`).

**Cuisine coopérative, sur le banc d'essai Overcooked** :
<https://nverstaevel.github.io/AAMAS_LEAN/cuisine.html> (source : `docs/cuisine.html`,
entraînement et mesures : `scripts/cuisine/`).

**Colonie qui apprend ce qui est critique** :
<https://nverstaevel.github.io/AAMAS_LEAN/colonie.html> (source : `docs/colonie.html`,
entraînement et mesures : `scripts/colonie/`).

**Deux cuisiniers qui découvrent les règles du jeu** :
<https://nverstaevel.github.io/AAMAS_LEAN/apprenti.html> (source : `docs/apprenti.html`,
code et mesures : `scripts/apprenti/`).

**Une brigade de cuisiniers, avec ou sans chef** :
<https://nverstaevel.github.io/AAMAS_LEAN/brigade.html> (source : `docs/brigade.html`,
code et mesures : `scripts/brigade/`).

**Un atelier flexible qui se réorganise** :
<https://nverstaevel.github.io/AAMAS_LEAN/atelier.html> (source : `docs/atelier.html`,
code et mesures : `scripts/atelier/`).

**Survivre ensemble dans Gridcraft** :
<https://nverstaevel.github.io/AAMAS_LEAN/survie.html> (source : `docs/survie.html`,
code et mesures : `scripts/gridcraft/`).

**Feu, drones et camions, sur le banc BRASIER** :
<https://nverstaevel.github.io/AAMAS_LEAN/brasier.html> (source : `docs/brasier.html`,
code et mesures : `scripts/brasier/`).

**Commander ce qu'on apprend, sur le banc safe-control-gym** :
<https://nverstaevel.github.io/AAMAS_LEAN/commande.html> (source : `docs/commande.html`,
produite par `scripts/commande/page/` ; code et mesures : `scripts/commande/`, mesure finale
dans `scripts/commande/resultats/final.txt`).

Les pages sont publiées par `.github/workflows/pages.yml`. Le menu commun
et le sommaire de chaque page sont insérés par `python3 scripts/menu.py` (pages
rangées par thème dans le script). Il se lance en dernier.
Chaque page d'application a une section « Où est la criticité ? » : agents,
situations non coopératives, criticité prouvée et criticité simulée, rôle, apport
et limites. Elle est produite par `python3 scripts/criticite.py` (sauf celle des
fourmis, écrite dans la page).

**Les vingt-trois modèles AMAS en schémas** :
<https://nverstaevel.github.io/AAMAS_LEAN/modeles.html> (source : `docs/modeles.html`).
Chaque page d'application contient aussi son schéma et ses fiches d'agents. Le tout
est produit par `python3 scripts/modeles.py` (contenu) et `scripts/modeles_dessin.py`
(gabarit et dessins). Les images pour diapositives sont dans `docs/modeles/` : SVG
écrits par le script, PNG par `swift scripts/svg2png.swift docs/modeles/*.svg` (macOS).

## Compiler

```bash
lake build                      # compile la bibliothèque AMAS
lake env lean Verification.lean # affiche les axiomes de chaque résultat
./scripts/verifier-axiomes.sh   # échoue si un résultat dépend d'un axiome non standard (sorryAx…)
```

Le workflow `.github/workflows/lean.yml` refait ces vérifications à chaque
push : compilation sans avertissement (`lake build --wfail`, donc sans
`sorry`), puis audit des axiomes.

Version de Lean : `leanprover/lean4:v4.36.0` (voir `lean-toolchain`).
Le projet n'utilise que Lean core, sans Mathlib, et compile en quelques
secondes.

## Organisation

| Module | Contenu |
|---|---|
| `AMAS/Statique.lean` | Environnement, système, SNC, milieu intérieur coopératif ; **théorème de l'adéquation fonctionnelle** |
| `AMAS/Reciproque.lean` | Réciproque naïve réfutée ; réciproque sous **couplage** ; caractérisation |
| `AMAS/Dynamique.lean` | Réparation locale des SNC ; **terminaison** et **convergence** sous potentiel |
| `AMAS/Outils.lean` | Sommes et maximum sur les listes |
| `AMAS/Criticite.lean` | Criticité ; règle d'aide au plus critique ⇒ **potentiel** |
| `AMAS/Altisen.lean` | La règle d'aide au plus critique est équivalente au critère d'Altisen, Corbineau et Devismes |
| `AMAS/Vitesse.lean` | Au plus `n × M` réparations si l'on aide un plus critique **global** ; contre-exemples pour le maximum seul et pour la règle générale |
| `AMAS/Ignorance.lean` | Extension : **aider ou apprendre** (criticité et ignorance) ⇒ terminaison, convergence, adéquation |
| `AMAS/Partage.lean` | Partage d'une ressource par cessions : règle démontrée, convergence, certificat |
| `AMAS/Permanent.lean` | Régime permanent : coopératif à une tolérance près |
| `AMAS/Apprentissage.lean` | Criticité apprise : ce qui reste garanti quand elle est estimée, fausse ou hostile |
| `AMAS/Degats.lean` | Rattrapage d'un monde qui change ; servir le plus grand manque ⇒ réserves jamais vides |
| `AMAS/Regles.lean` | Apprendre les règles d'un jeu de partie en partie : nombre borné de parties ratées (`docs/apprenti.html`) |
| `AMAS/Habitudes.lean` | Ajuster son comportement entre les parties : jamais pire, optimum local en temps borné |
| `AMAS/AutoStabilisation.lean` | Toute exécution devient coopérative, sans équité ; retour après perturbation ; agir tous ensemble grâce à une élection entre voisins |
| `AMAS/Exemples/Coloration.lean` | Des voisins de couleurs différentes : auto-stabilisant avec l'élection, oscille sans (mesures : `scripts/stabilisation`) |
| `AMAS/Causale.lean` | Qui souffre et qui est en cause : le symptôme trompe, la relecture écarte sans rejouer ce qui n'est en cause dans rien (essais : `scripts/apprenti/cause.js`) |
| `AMAS/Brigade.lean` | Cuisine à N cuisiniers sans chef : enchères presque optimales, le plus critique avance toujours (`docs/brigade.html`) |
| `AMAS/Atelier.lean` | Atelier flexible : ententes de toute taille, choix libre, plan commun à plusieurs groupes (`docs/atelier.html`) |
| `AMAS/Abri.lean` | Abri gardé, baisse locale et globale, relais (`docs/survie.html`) |
| `AMAS/Roles.lean` | Coopérer entre rôles différents : effets annoncés, compétence mixte (`docs/brasier.html`) |
| `AMAS/Couplage.lean` | Le couplage à ε près : ce que coûte une criticité locale qui n'approche que la perte |
| `AMAS/CriticiteApprise.lean` | Apprendre une criticité : l'ordre et le zéro suffisent ; ce qu'aucun apprentissage ne corrige |
| `AMAS/Fondement.lean` | Pourquoi aider le plus critique : sans échelle commune, pas de compromis ; la version anonyme de la règle est la plus grande qui termine (le leximin) |
| `AMAS/CommandeApprise.lean` | Commander avec un modèle appris : erreur composée, bouclier, prudence hors couverture, explication par les contraintes (`docs/commande.html`) |
| `AMAS/Tube.lean` | Le tube : marge fixe sous une boucle corrigée qui contracte ; deux plans qui se garantissent l'un l'autre avec un pas de décalage ; test de la règle d'aide pendant le trajet (`docs/vitesse.html`) |
| `AMAS/Conforme.lean` | Borne conforme adaptative : un agent rate sa borne une fraction α des pas, à une constante près, sur toute suite d'erreurs ; les sorties de limite sont des ratés |
| `AMAS/ContextesDynamiques.lean` | Agents contexte dans un monde qui change (formalisme A) : mémoire glissante, récupération en `cap` exemples, localité |
| `AMAS/Complementarite.lean` | Agents contexte en complément d'un modèle source (formalisme B) : jamais pire que la source, à `2ε` près de la meilleure source de chaque zone |
| `AMAS/NoyauLocal.lean` | Le modèle à noyau d'un agent : identités exactes de l'ajout et du retrait d'un exemple (implémentation `ctxlearn`) |
| `AMAS/Evolution.lean` | Agents créés et supprimés : terminaison |
| `AMAS/Raffinement.lean` | Agents qui se coupent et fusionnent : adéquation, prix de la localité, un nombre partagé suffit |
| `AMAS/Emergence.lean` | Fonction calculée à partir des agents : quelles spécifications des criticités locales garantissent ; le couplage devient un théorème |
| `AMAS/Moniteur.lean` | Surveiller le couplage à l'exécution : alarme sûre, marge conforme, niveau de marge comme criticité du couplage |
| `AMAS/Certificat.lean` | Certificat a posteriori : minorant de l'optimum calculé sur l'organisation réelle, sans hypothèse sur l'erreur |
| `AMAS/Instances.lean` | Le lien de chaque application avec le cadre |
| `AMAS/Parallele.lean` | Réparations parallèles à **zones d'influence disjointes** |
| `AMAS/Progres.lean` | **Compétence locale** ⇒ progrès ; résultat négatif |
| `AMAS/Coalitions.lean` | **Compétence collective** (coalitions de voisins) |
| `AMAS/Exemples/Consensus.lean` | Consensus : oscillation synchrone, convergence asynchrone |
| `AMAS/Exemples/Conflit.lean` | Conflit irréductible : aucun état coopératif |
| `AMAS/Exemples/Cerf.lean` | Chasse au cerf : minimum local |
| `AMAS/Bornitude.lean` | Criticité bornée avec délai de service (généralise T3) |
| `AMAS/Patrouille.lean` | Application : patrouille multi-robot (sûreté, non-redondance, absence de blocage, oisiveté bornée) |
| `AMAS/PatrouillePartielle.lean` | Oisiveté bornée avec perception partielle (périodicité, couverture) |
| `AMAS/Recharge.lean` | Application : recharge de véhicules électriques sous contrainte réseau (congestion, coupure par criticité) |
| `AMAS/EmploiDuTemps.lean` | Application : construction d'un emploi du temps (cohérence, terminaison, cession, conflit irréductible) |
| `AMAS/Feux.lean` | Application : feux coopératifs sur un réseau urbain (sûreté, conservation, attente bornée, saturation) |
| `AMAS/Symbiose.lean` | Application : symbiose industrielle (conservation de matière, qualité, cascades bornées, limite de la circularité) |
| `AMAS/Entrepot.lean` | Démonstration phare : entrepôt robotisé (sûreté sans collision ni échange, pannes, latence bornée, renforts nécessaires, déplacement en file, vivacité du plus critique) |
| `AMAS/Fourmis.lean` | Application : fourmis fourrageuses de Graja (limites des règles d'origine, récolte complète et résilience bornées, sans équité, enveloppe pour une politique quelconque) |
| `AMAS/FourmisAmas.lean` | Les fourmis comme instance de la théorie (SNC, criticité explicite, ignorance, couplage) |
| `AMAS/Essaim.lean` | Application : essaim qui remplit une forme et se répare (règle démontrée, adéquation, borne polynomiale, certificat de manque) |
| `AMAS/CacheCache.lean` | Application : cache-cache (fort qui tient contre tout adversaire, surf, filet pour une politique quelconque) |
| `AMAS/Cuisine.lean` | Application : cuisine coopérative (passage cédé au plus critique, durée de service déduite, attentes bornées, plafond) |
| `AMAS/ContextesGP.lean` | Application : agents contexte à processus gaussien local (apprentissage dans la tolérance, points mémorisés, rétractations bornées, fusion des experts) |
| `AMAS/Classifieur.lean` | Application : classifieur par agents contexte (apprentissage immédiat, contre-exemples, rétractations bornées, données contradictoires) |
| `AMAS/ExpertsLocaux.lean` | Application : processus gaussiens locaux auto-organisés (partition, interpolation conservée, terminaison avec création et suppression d'agents, charge bornée) |
| `AMAS/Tarification.lean` | Application : tarification B2B (grille cohérente, plancher de marge, réparation minimale, corridor vide) |
| `AMAS/Secours.lean` | Application : secours sur incendie (préservation des secouristes, orientation, pas d'abandon, renforts) |
| `Verification.lean` | `#print axioms` des résultats principaux |
| `archive/` | Version d'origine en un seul fichier (non compilée par `lake build`) |

## Résultats

### 1. Théorème de l'adéquation fonctionnelle (`Statique`)

> Pour tout système fonctionnellement adéquat, il existe un système à milieu
> intérieur coopératif qui réalise une fonction équivalente dans le même
> environnement. — `adequation_fonctionnelle`

Le témoin est un système à **un seul agent**. Le théorème est vrai mais
presque vide : il établit la cohérence des notions, pas l'intérêt de la
décomposition en agents.

### 2. Réciproque (`Reciproque`)

* `reciproque_naive_fausse` : « milieu coopératif ⇒ adéquat » est **faux**.
  Contre-exemple : un système vide dans un environnement hostile.
* `reciproque` : la réciproque devient vraie sous **couplage**, c'est-à-dire
  quand un agent perçoit le retour de l'environnement et que l'utilité de
  son action reflète le jugement de l'environnement.
* `caracterisation` : un système est adéquat **si et seulement si** il existe
  un système couplé, à milieu coopératif, de fonction équivalente.

### 3. Dynamique (`Dynamique`)

* `terminaison` : avec un potentiel, il n'y a pas de suite infinie de
  réparations.
* `convergence` : progrès + potentiel ⇒ un milieu coopératif est atteint.
* `convergence_adequation` : si en plus chaque configuration est couplée, on
  atteint l'adéquation fonctionnelle.
* Contre-exemple (`Exemples/Consensus`) : localité + progrès **ne suffisent
  pas**. Le consensus synchrone oscille (`sync_sans_potentiel`) ; le même
  système, en asynchrone, converge.

### 4. Criticité (`Criticite`)

Règle : à chaque réparation, un agent aidé voit sa criticité baisser
strictement, et aucune hausse n'atteint son niveau.

* `potentiel_decroit` : cette règle fournit le potentiel
  `Σ_b (n+1)^criticité(b)`, qui encode l'ordre multi-ensemble de
  Dershowitz–Manna.
* `locale_globale` : la règle « aider le plus critique de son voisinage »
  implique cette règle globale.
* Il suffit que l'agent aidé descende et qu'aucune hausse n'atteigne son
  niveau : il n'est pas nécessaire d'aider *le plus* critique. Choisir le
  plus critique est une manière locale de garantir la seconde condition.

Nombre de réparations (`Vitesse`), pour `n` agents de criticité initiale au
plus `M` :

* `reparations_bornees`, `convergence_rapide` : si l'agent aidé est toujours
  un plus critique de **tout** le système, il y a au plus `n × M`
  réparations. La mesure est `n × max + nombre d'agents au max`
  (`maxCompte_decroit`), bien plus petite que le potentiel exponentiel.
* `max_seul_stagne` : le maximum seul ne suffit pas. Il ne remonte jamais
  (`maxi_decroit`), mais peut stagner : (1,1) → (0,1).
* `max_compte_stagne`, `regle_generale_depasse` : sous la règle générale,
  celle que donne la décision locale, cette mesure peut stagner et la borne
  `n × M` est fausse (cinq réparations depuis (2,2)).

### 5. Parallélisme (`Parallele`)

* `parallele_coop` : des réparations individuellement coopératives dont les
  **zones d'influence sont disjointes** forment une réparation parallèle
  coopérative.
* Diagnostic du consensus synchrone : chaque réparation est coopérative
  prise seule (`sync_mouvement_individuel_coop`), mais les zones se
  chevauchent (`sync_non_independant`).

### 6. Progrès (`Progres`, `Coalitions`)

* **Compétence locale** : un agent critique, le plus critique de sa zone,
  peut être aidé par un voisin.
  * `progres_par_competence`, `convergence_locale`, `adequation_locale` :
    la chaîne complète repose sur des hypothèses locales, à l'exception du
    couplage.
* **Résultat négatif** (`sans_etat_cooperatif`) : sans état coopératif,
  aucune criticité n'est compétente. Exemple : `conflit_sans_competence`.
  Seule l'évolution (changer les agents ou leurs liens) peut alors aider.
* **Minimum local** (`Exemples/Cerf`) : il existe des systèmes ayant un état
  coopératif qui ne sont pas compétents individuellement
  (`cerf_non_competent`).
* **Compétence collective** : une coalition de voisins agit de concert.
  * `convergence_collective` : elle suffit à la convergence.
  * `cerf_competent_collectif` : elle résout la chasse au cerf.

Hiérarchie :

```
compétence individuelle  ⊊  compétence collective  ⊆  existence d'un état coopératif
     (consensus)              (chasse au cerf)          (au-delà : évolution nécessaire)
```

* `collective_etat_cooperatif` : la seconde inclusion vaut pour tout voisinage.
* `collective_ssi` : c'est une **équivalence** si tous les agents peuvent s'entendre. Une
  entente générale peut toujours aller droit à l'état coopératif.
* `cerf_voisinage_necessaire` : elle peut être stricte si les ententes sont limitées au
  voisinage (chasse au cerf où chacun n'a que lui-même pour voisin).

### 6 bis. Criticité et ignorance (`Ignorance`)

La règle `AideCritique` demande que chaque réparation aide un agent critique.
Un agent qui cherche n'aide personne. La règle étendue `AideOuApprend` admet
aussi les réparations qui réduisent une mesure d'**ignorance** sans aggraver
aucune criticité.

* `ignorance_decroit` : potentiel `(P + 1) × Σ (n+1)^criticité + ignorance`, où
  `P` borne la remontée de l'ignorance quand on aide.
* `terminaison_ignorance`, `convergence_ignorance`, `adequation_ignorance` :
  avec des hypothèses demandées seulement sous un invariant.
* `aide_critique_sans_ignorance` : la règle d'origine est exactement le cas où
  l'ignorance est nulle.

### 6 ter. Les applications comme instances (`Partage`, `Permanent`, `Evolution`, `Instances`)

Une application est une instance si sa règle de criticité est **démontrée à
partir de son protocole**, et non posée par définition des réparations.

* `Partage` : des agents se partagent une ressource en se cédant des unités.
  `partage_aide` (la règle est respectée), `partage_converge` (tous les besoins
  satisfaits si leur somme tient), `partage_sans_competence` (sinon, certificat).
* `Permanent` : coopération à tolérance `B`. `regime_cooperatif` : un service en au
  plus `D` pas donne un système coopératif et adéquat à toutes les décisions.
* `Evolution` : agents créés et supprimés. `evolution_termine`.

| Application | Forme | Résultat (`AMAS/Instances.lean`) | Règle |
|---|---|---|---|
| Recharge | Réparation d'un créneau | `recharge_converge`, `coupure_critique_cooperative` | Démontrée |
| Tarification | Réparation | `remonte_aide_critique`, `tarification_adequate` | Démontrée |
| Emploi du temps | Réparation | `protocole_cooperatif` (puis E2) | Démontrée ; arrêt possible avant la fin |
| Symbiose | Cascades ; partage | `cascade_aide_critique`, `circularite_ssi` | Démontrée |
| Fourmis | Aider ou apprendre | `fourmis_aide_ou_apprend`, `fourmis_adequation` | Démontrée |
| Essaim | Réparation (`AMAS/Essaim.lean`) | `essaim_aide_critique`, `essaim_adequat` | Démontrée |
| Cache-cache | Réparation (`AMAS/CacheCache.lean`) | `chantier_aide`, `chantier_converge` | Démontrée ; durées des tâches données |
| Cuisine | Permanente (`AMAS/Cuisine.lean`) | `cuisine_permanente` | Service déduit, si l'autre cède |
| Patrouille | Permanente | `patrouille_permanente`, `patrouille_jamais_stricte` | Démontrée |
| Feux | Permanente ; partage | `feux_permanents`, `temps_converge` | Démontrée |
| Entrepôt | Permanente ; partage | `service_permanent`, `temps_converge` | Service supposé |
| Secours | Permanente ; partage | `service_permanent`, `secours_converge` | Service supposé |
| GP locaux | Agents variables | `pas_est_evolution`, `gp_termine` | Démontrée ; terminaison seulement |
| Classifieur | Épisode par exemple | `classifieur_episode` | Un pas, pour l'exemple présenté |
| Contextes GP | Épisode par observation | `contextes_episode` | Un pas, pour l'observation présentée |

Pour les feux, la symbiose, les secours et l'entrepôt, le partage par cession est
un modèle démontré, pas la règle d'attribution codée dans la simulation. Les
propriétés de déplacement de l'entrepôt (W5, W6) restent des preuves propres à
l'application.

### 7. Application : patrouille multi-robot (`Patrouille`)

Une flotte de robots patrouille une grille ; chaque case porte son oisiveté
(cycles depuis le dernier passage), un seul robot par case, perception de
rayon `ρ`. Hypothèse de coopération : un robot ne se considère responsable
que des cases pour lesquelles il est mieux placé (plus proche, puis rang)
que tous les robots qu'il perçoit, et vise la plus oisive d'entre elles.
Déplacements synchrones ; une case proposée est attribuée au robot de plus
haut rang si elle est libre.

* `surete` (P1) : jamais deux robots sur la même case.
* `non_redondance` (P2) : deux robots qui se perçoivent ne visent jamais la
  même case. `non_redondance_globale` : si chaque robot ne vise que des cases
  à distance au plus `ρ/2`, c'est vrai pour toute paire de robots.
* `case_suivante_libre`, `absence_blocage` (P3) : le pas suivant d'un robot
  vers sa cible, sur un plus court chemin, n'est jamais occupé, et la case
  est effectivement prise au cycle suivant. Un robot ne peut attendre que
  derrière un robot prioritaire qui avance.
* `grille_metrique` : la grille sans obstacle, avec la distance de
  Manhattan, satisfait les hypothèses de métrique.
* `oisivete_bornee` (P4) : si, à chaque décision, une case d'oisiveté
  maximale est atteinte en au plus `D` cycles (règle de service : « aider le
  plus critique » au niveau de la flotte), aucune case n'atteint l'oisiveté
  `(n + 1) × D` sur un terrain de `n` cases. Instance de
  `Bornitude.criticite_bornee_delai`, qui généralise T3 des feux à un service
  en `D` pas.
* `sans_couverture_non_bornee` : sans couverture (une case jamais visitée),
  aucune borne n'existe.
* `service_local`, `oisivete_bornee_locale` : la règle de service est
  **déduite** du protocole des robots, sous quatre hypothèses explicites
  (`ProtocoleLocal`) : perception couvrant le terrain (`ρ` majore toute
  distance), séparation de la distance, départage des égalités d'oisiveté par
  une priorité fixe des cases, pas sur un plus court chemin vers la cible.
  Argument : les cases non visitées vieillissent toutes au même rythme, donc la
  case la plus oisive le reste jusqu'à sa visite ; le robot le mieux placé en
  est responsable et la vise ; par P3, la distance minimale d'un robot à cette
  case baisse d'un par cycle. Elle est visitée en au plus `ρ` cycles, et aucune
  case n'atteint l'oisiveté `(n + 1) × ρ`.
* `oisivete_bornee_partielle` (`PatrouillePartielle`) : P4 avec une
  **perception partielle** (`ρ` quelconque). Hypothèses : connexité du
  terrain à l'échelle de `ρ`, décision **ordinale** (les robots ne
  comparent que des oisivetés), départage par une priorité injective des
  cases, pas sur un plus court chemin. Preuve en trois temps :
  `positions_periodiques` (l'état observable est fini et déterministe, donc
  les positions deviennent périodiques, par le principe des tiroirs),
  `couverture` (dans ce régime, une case jamais visitée finirait perçue puis
  atteinte : une mesure lexicographique décroît strictement), puis la borne.
  La borne existe mais n'est pas explicite : elle dépend du début et de la
  période du régime, au pire de l'ordre du nombre d'états observables.

### 8. Application : recharge de véhicules électriques (`Recharge`)

Système de Le Guern-Dall'o et al., « Bandits Multi-Bras Multi-Agent :
application à la recharge intelligente des véhicules électriques sous
contraintes réseau », SGE 2025 (hal-05398185). Les véhicules apprennent leurs
créneaux de recharge par bandits ; en congestion, l'agrégateur coupe des
véhicules tirés au hasard. Variante AMAS proposée : couper d'abord les
véhicules à la plus grande laxité (créneaux restants moins créneaux
nécessaires).

* `coupure_supprime_congestion`, `coupure_minimale` (R1) : la coupure de
  l'article supprime toujours la congestion, et elle est minimale.
* `coupure_aleatoire_echec_evitable` (R2) : avec la coupure aléatoire, un
  véhicule peut échouer alors qu'une autre coupure satisfaisait tout le monde.
* `coupure_critique_echec_inevitable` (R3) : avec la coupure par criticité,
  un véhicule n'échoue que si plus de véhicules critiques que de places
  demandaient au même créneau ; aucune allocation n'aurait alors évité un
  échec.

Simulation comparative : `docs/recharge.html`.

### 9. Application : emploi du temps (`EmploiDuTemps`)

Un agent par cours, qui cherche un créneau et une salle sous contraintes dures
(salle, enseignant et groupe uniques par créneau, capacité, disponibilité). Les
agents ne modifient l'emploi du temps que par pas élémentaires ; un cours placé
peut céder sa place à un cours plus critique s'il peut se reloger.

* `suite_coherente` (E1) : toute suite de pas élémentaires, cessions comprises,
  préserve la cohérence : jamais de contrainte violée.
* `edt_terminaison` (E2) : les réparations coopératives terminent ; instance
  directe de `potentiel_decroit`.
* `cession_necessaire` (E3) : un cours peut n'avoir aucun placement direct
  alors qu'une cession complète l'emploi du temps.
* `conflit_sans_competence` (E4) : un enseignant avec plus de cours que de
  créneaux rend tout état coopératif impossible ; instance directe de
  `sans_etat_cooperatif`.

Simulation comparative avec la recherche locale min-conflicts :
`docs/emploi-du-temps.html`.

### 10. Application : feux coopératifs (`Feux`)

Six carrefours des boulevards de Toulouse ; chaque carrefour choisit sa phase
de feux en ne voyant que ses files. La criticité d'une voie est son attente au
rouge.

* `phase_sure`, `plus_critique_au_vert`, `phase_maximale` (T1) : la phase
  construite autour de la voie la plus critique ne met jamais au vert deux
  mouvements incompatibles et ne gaspille aucun vert.
* `conservation`, `capacite_respectee` (T2) : aucun véhicule créé ni perdu ;
  aucune voie au-delà de sa capacité.
* `criticite_bornee`, `absence_famine` (T3) : si l'on sert à chaque décision
  la voie la plus critique, l'attente de toute voie reste inférieure au nombre
  de voies. Résultat générique : dans un système qui ne s'arrête jamais, la
  règle d'aide au plus critique **borne** la criticité au lieu de l'annuler.
* `saturation_sans_competence` (T4) : si la demande d'un groupe de mouvements
  conflictuels dépasse la capacité du carrefour, aucun partage du vert n'est
  coopératif ; instance directe de `sans_etat_cooperatif`.

Simulation comparative avec max-pressure et un plan fixe :
`docs/feux-toulouse.html`.

### 11. Application : symbiose industrielle (`Symbiose`)

Les sous-produits d'une zone d'activités cherchent un preneur plutôt que
l'enfouissement. Un preneur exige une qualité minimale ; après usage, la
matière repart vers un usage de qualité plus faible (cascade).

* `conservation` (C1) : livré + enfoui = produit, pour toute priorité entre
  lots et entre preneurs.
* `livraison_qualite`, `capacite_respectee` (C2) : aucune livraison sous la
  qualité exigée, aucun preneur au-delà de sa capacité, là encore pour toute
  heuristique de priorité.
* `cascade_bornee`, `cascade_terminaison` (C3) : une matière de qualité `q`
  connaît au plus `q` usages ; aucune cascade infinie (instance de
  `Dynamique.terminaison`, la qualité servant de potentiel).
* `circularite_sans_competence`, `apport_neuf_minimal` (C4) : si les besoins
  dépassent le gisement, aucun état coopératif (instance de
  `sans_etat_cooperatif`) et au moins `besoins - gisement` doit être acheté
  neuf.

Simulation comparative avec un plan centralisé et une bourse aux déchets :
`docs/symbiose.html`.

### 12. Application : secours sur incendie (`Secours`)

Des équipes extraient les victimes d'un entrepôt en feu vers un poste médical
avancé ; des ambulances les évacuent vers des hôpitaux de niveaux différents.
La criticité d'une victime est son urgence.

* `preservation_secouristes` (S1) : si les équipes restent dans la zone sûre
  (ni en feu, ni voisine du feu) et que le feu ne progresse que de proche en
  proche, aucune équipe n'est jamais dans le feu, même pendant la
  propagation. Sans aucun axiome.
* `orientation_adaptee`, `lits_respectes`, `aucune_victime_perdue` (S2) :
  niveau de soins et lits respectés, aucune victime perdue ; instance de
  l'attribution de `Symbiose`.
* `attente_bornee` (S3) : en emmenant toujours la victime la plus critique,
  aucune attente au PMA n'atteint le nombre de victimes ; instance de
  `Feux.criticite_bornee`.
* `debordement_sans_competence` (S4) : plus d'urgences absolues que de places
  d'évacuation avant leur délai ⇒ aucun état coopératif, il faut des
  renforts ; instance de `sans_etat_cooperatif`.

S2 et S3 réutilisent des résultats d'autres applications : le cadre commence
à se composer. Simulation comparative : `docs/secours.html`.

### 13. Application : tarification B2B (`Tarification`)

Une grille de prix par produit et segment, à plusieurs paliers de volume ;
chaque prix est un agent qui apprend la demande. Une grille est cohérente si
chaque prix reste entre le plancher (coût plus marge minimale) et le plafond
(prix catalogue), et si un plus gros volume ne paie jamais plus cher.

* `hausse_coherente`, `baisse_coherente` (B1) : un ajustement propagé aux
  paliers voisins (une hausse entraîne les petits volumes, une baisse les gros)
  garde la grille cohérente ; il suffit de vérifier le corridor des paliers
  entraînés.
* `sous_plancher_impossible` (B2) : aucune vente sous le plancher.
* `reparation_terminaison`, `reparation_minimale` (B3) : après une hausse des
  coûts, la réparation termine (instance de `Dynamique.terminaison`) sur une
  grille cohérente située sous toute grille cohérente qui majore la grille de
  départ : les prix montent juste ce qu'il faut.
* `corridor_vide_sans_competence` (B4) : un plancher au-dessus d'un plafond
  rend toute grille cohérente impossible ; instance de `sans_etat_cooperatif`.

Simulation comparative avec le Thompson sampling logistique et programme
linéaire de capacité (Ferreira, Simchi-Levi, Wang 2018) : `docs/pricing.html`.

### 14. Application : processus gaussiens locaux (`ExpertsLocaux`)

Des agents se partagent l'espace d'entrée d'une régression ; chacun ajuste
un modèle local (un processus gaussien) sur les données de son intervalle. Un
agent surchargé (plus de `N` points) se coupe en deux ; deux voisins
sous-chargés (au plus `N / 2` points à eux deux) fusionnent.

* `pas_valide`, `pas_conserve` (G1) : les zones restent une partition du
  domaine et aucune donnée n'est perdue ni dupliquée.
* `interpolation_conservee`, `un_agent_exact` (G2) : si le modèle local
  interpole ses données, l'AMAS interpole toutes les données ; avec un seul
  agent, l'AMAS est exactement le modèle global.
* `auto_organisation_termine` (G3) : coupes et fusions terminent, pour
  `N ≥ 1` ; potentiel `2 × Σ surcharge + nombre d'agents`. Premier résultat du
  projet où des agents sont créés et supprimés.
* `stable_charge_bornee` (G4) : à l'arrêt, chaque agent porte au plus `N`
  points (ou une seule abscisse) : coût en `N³` et non `n³`.

Simulation comparative avec un processus gaussien global :
`docs/processus-gaussiens.html`.

### 15. Application : classifieur par agents contexte (`Classifieur`)

Inspiré d'AMOEBA et d'ALEX. Chaque agent contexte porte une zone de validité
(de forme quelconque dans le modèle, un rectangle dans la simulation), une
classe et la mémoire de ses contre-exemples. En cas de conflit, un agent se
rétracte pour exclure l'exemple ; en cas d'incompétence, un agent de la bonne
classe s'étend (sans recouvrir ses contre-exemples) ou un agent est créé.

* `apprentissage_immediat` (K1) : juste après l'apprentissage de `(x, c)`, le
  système prédit `c` en `x`.
* `sain_conserve` (K2) : un agent ne recouvre jamais un contre-exemple
  mémorisé.
* `retractations_bornees`, `suivi_borne` (K3) : un agent se rétracte au plus
  `|D|` fois sur des exemples tirés de `D` : pas d'oscillation sans fin.
* `donnees_contradictoires` (K4) : un même point avec deux classes rend tout
  état incorrect quelque part.

Simulation comparative avec XCSF : `docs/classifieur.html`. Sous bruit
d'étiquettes, K1 et K4 expliquent la croissance sans fin du nombre d'agents.

### 16. Application : agents contexte à processus gaussien local (`ContextesGP`)

Chaque agent contexte porte une zone de validité (chevauchements permis) et un
modèle local de régression (un processus gaussien dans la simulation). Un agent
dont la prédiction n'est pas acceptable en un point observé se rétracte ; un
point non couvert provoque une extension ou une création ; les agents qui se
recouvrent fusionnent leurs prédictions.

* `apprentissage_tolerance` (R1) : juste après l'apprentissage de `(x, y)`, un
  agent au moins est valide en `x` et tous les agents valides y sont
  acceptables.
* `sain_conserve` (R2), `retractations_bornees`, `suivi_borne` (R3) : comme K2
  et K3 du classifieur, pour un modèle local quelconque.
* `fusion_enveloppe`, `fusion_precision` (R4) : la moyenne fusionnée, à poids
  positifs, reste dans l'enveloppe des experts ; la précision du produit
  d'experts brut dépasse celle de chaque expert.

Simulation comparative avec le rBCM (Deisenroth et Ng, 2015), SGPR/SVGP
(Titsias 2009 ; Hensman 2013), LGPR (Nguyen-Tuong et al., 2009) et XCSF :
`docs/contextes-gp.html`.

### 17. Démonstration phare : entrepôt robotisé (`Entrepot`)

Des robots préparent des commandes dans un entrepôt aux allées d'une case de
large. Le modèle réutilise celui de la patrouille et les résultats génériques
du cadre.

* `surete`, `jamais_case_occupee`, `pas_d_echange` (W1) : jamais deux robots
  sur une case, jamais un robot qui entre dans une case occupée au début du
  cycle, donc jamais de collision de face, pour toute flotte.
* `panne_immobile`, `pannes_sures` (W2) : un robot en panne reste immobile et
  les garanties tiennent pour les autres, quel que soit le nombre de pannes.
* `latence_bornee` (W3) : instance de `Bornitude.criticite_bornee_delai`.
* `renforts_necessaires` (W4) : instance de `Feux.saturation_sans_competence` ;
  quand le travail dépasse ce que la flotte peut fournir, il faut des robots.
* `surete_suivi`, `pas_d_echange_suivi`, `suivi_etend`, `panne_suivi` (W5) :
  la règle avec **suivi** (entrer dans une case que son occupant quitte au même
  cycle) garde l'absence de collision et d'échange ; elle étend la règle de W1
  (`deplacer` en est le cas particulier) et un robot en panne ne bouge pas.
  C'est cette preuve qui a permis de rattraper PIBT lors des pics (595
  commandes chacun, contre 513 avec la règle de W1).

* `poussee_valide`, `poussee_sure`, `plus_ancien_reste_critique`,
  `vivacite_plus_critique` (W6) : le robot le plus critique pousse une file de
  robots jusqu'à une case libre ; c'est un mouvement valide au sens de W5,
  donc sûr, et le robot avance d'une case sur un plus court chemin. Tant qu'une
  telle file existe à chaque cycle, il atteint son but en au plus `d` cycles
  (`d` = distance initiale), sans collision. La commande la plus ancienne reste
  la plus critique. Dans la simulation, la poussée suffit à elle seule à
  empêcher le gel sous surcharge (604 commandes contre 315), là où il fallait
  auparavant un pas de côté simplement mesuré.

Simulation comparative avec PIBT (Okumura et al.) et des robots sans
coopération, avec ou sans le moniteur tiré de W1 : `docs/entrepot.html`.
Limites : l'hypothèse de W6 (une file mène à une case libre) peut tomber
quand des pannes coupent l'entrepôt ; l'absence d'interblocage pour tous les
robots simultanément reste mesurée, pas prouvée.

### 18. Application : fourmis fourrageuses (`Fourmis`)

Reprise du cas d'étude de la thèse de Z. Graja (2015), où la convergence et la
résilience reposent sur une hypothèse d'équité forte.

* `exploration_sans_memoire` (F1) : sans marque, sans mémoire et sans hasard,
  si le nid sépare le terrain en deux, une case n'est jamais visitée, quel que
  soit le nombre de fourmis.
* `piste_fantome` (F2) : une piste permanente, en cul-de-sac sur une source
  épuisée, retient les fourmis pour toujours, même si elles choisissent au
  hasard une fois au bout.
* `conservation` (F3), `non_blocage` (F4).
* `recolte_complete` (F5) : avec des **marques d'exploration** (règle de
  LRTA*, Korf 1990) et une **piste consommée** à chaque pas de suivi, toute la
  nourriture est récoltée en un nombre de pas borné explicitement, pour tout
  ordre d'action. Ni équité, ni hasard, ni évaporation. La borne est très
  pessimiste.
* `resilience` (F6) : la même borne vaut depuis tout état atteint et après
  tout changement de la nourriture, sans effacer les marques.

* `politique_quelconque`, `enveloppe_non_bloquante` (F7) : on n'impose plus la
  règle. Une politique quelconque, apprise ou hostile, choisit les
  déplacements, pourvu que la fourmi paie ses écarts aux marques avec un
  crédit borné. La récolte reste complète en un nombre de pas borné
  indépendamment de la politique.

* `fourmis_terminaison`, `fourmis_adequation`, `fourmis_arret` (F8,
  `FourmisAmas`) : le même système comme instance de la théorie. Les cases, les
  fourmis et le nid sont des agents, avec leurs SNC et leur criticité.
  `chercher_n_aide_personne` montre que la règle d'origine y est fausse ;
  `fourmis_aide_ou_apprend` établit la règle étendue.

Ce qui n'est ni nécessaire ni suffisant : recruter par une piste, éviter la
concurrence. Simulation comparative : `docs/fourmis.html`. Le contrôleur appris
par neuroévolution y est plus rapide que l'AMAS écrit à la main. Placé tel quel
dans l'enveloppe de F7, il garde sa vitesse et gagne la garantie ; des
politiques de sabotage, qui ne finissent jamais seules, y finissent toujours
dans les essais (80 sur 80).

### 19. Application : un essaim qui se répare (`Essaim`)

Des robots occupent les cases d'un graphe et doivent remplir une forme connexe.
Trois gestes entre cases voisines : `approche`, `entre`, `comble`. Dans le dernier, un
robot de la forme bouche un trou plus éloigné que lui de la réserve, et le trou recule.

* `robots_conserve` (N1) : aucun robot perdu ni superposé.
* `essaim_aide_critique` (N2) : le protocole respecte la règle d'aide au plus critique.
* `essaim_adequat`, `essaim_arret` (N3) : avec assez de robots, la forme se remplit
  depuis toute disposition.
* `essaim_termine`, `essaim_borne`, `travail_polynomial` (N4) : terminaison, et nombre
  de gestes borné par un polynôme.
* `blocage_certifie` (N5) : un essaim bloqué devant un trou manque de robots.
* `d_comble` (N6) : les gestes d'un même tour peuvent partager les mêmes distances.
* `champ_faux_sans_perte` (N7) : avec des distances fausses, rien n'est perdu.

Hypothèses : distances à jour (sauf N1 et N7), forme d'un seul tenant, appel d'un trou
entendu de tous. La vitesse de réparation et le rétrécissement ne sont pas prouvés.

### 20. Application : cache-cache (`CacheCache`)

Deux camps portent des caisses et une rampe, et peuvent verrouiller un objet. Depuis la
rampe, on saute un mur, ou on monte sur une caisse libre et on se déplace avec elle.

* `fort_tient` (J1) : un fort fermé le reste après toute suite d'actions des chercheurs.
* `jamais_vu` (J2) : aucun regard n'y entre.
* `surf_perce` (J3) : sans verrouiller les caisses, un chercheur peut entrer.
* `caisses_necessaires` (J4) : au moins une caisse par ouverture.
* `filet` (J5) : une politique quelconque, surveillée par un plan de secours, atteint le
  but avant l'échéance si le plan le pouvait au départ. Théorème indépendant du jeu.
* `chantier_aide`, `chantier_progres`, `chantier_converge` (J6) : la préparation comme
  instance de la théorie, avec un ordre entre les tâches.

Le plan de secours d'une carte est vérifié par le programme à chaque partie. Il n'est pas
démontré que les cacheurs trouvent toujours un plan quand il en existe un.

### 21. Application : cuisine coopérative (`Cuisine`)

Deux cuisiniers, d'après Overcooked. Les agents aidés sont les commandes, et leur
criticité est leur temps d'attente.

* `peut_ceder`, `passage`, `impasse_bloque` (O1) : le moins critique peut toujours céder
  le passage s'il n'y a pas d'impasse, et le plus critique avance alors à chaque tour.
* `service_borne` (O2) : un service dure au plus son trajet, sa cuisson et ses gestes.
* `cuisine_permanente` (O3) : servir la commande qui attend le plus rend le système
  coopératif en permanence, à tolérance `n × D`.
* `marmite_plafond` (O4) : une marmite rend au plus une soupe par 21 tours.
* `juste_a_temps` (O5) : partir quand le besoin devient critique ne retarde rien.

Hypothèses : l'autre cède, la salle n'a pas d'impasse (faux pour deux des cinq cartes,
où les cuisiniers sont séparés et ne se gênent pas), et un service est suivi à la fois.

### 22. Quand la criticité est apprise (`Apprentissage`)

La criticité n'est plus donnée : chaque agent l'estime d'après son histoire.

* `apprentissage_libre` (Q1) : si la priorité est l'attente plus une criticité apprise
  plafonnée à `B`, le système reste coopératif en permanence. Rien n'est supposé sur ce
  qui est appris.
* `oubli_borne`, `jamais_vide` (Q2) : quand l'attente est un temps, aucun besoin ne reste
  sans visite connue plus de `B + (n - 1) D`, messages entre agents compris.
* `service_approche`, `estimation_approchee` (Q3) : une estimation fausse d'au plus `ε`
  garde une borne.
* `sans_exploration` (Q4) : sans la part d'attente, une sous-estimation peut durer toujours.
* `inconnu_critique` (Q5) : tenir l'inconnu pour critique fait tout visiter en `n` décisions.
* `surprises_bornees` (Q6) : une borne apprise qui ne fait que monter n'est mise en défaut
  qu'au plus `n R` fois.

Le module `Degats` passe des visites aux dégâts :

* `erreur_apprise`, `rattrapage` (Q7) : avec des relevés datés, l'erreur est celle de la
  mesure plus ce que le monde a changé en `B + (n - 1) D`.
* `manque_borne`, `seuil_lineaire`, `manque_cinq` (Q8) : servir le plus grand manque, à `ε`
  près, borne tous les manques, sous une demande hostile. C'est le jeu des gobelets (Dietz et
  Sleator, 1987), étendu à un choix approché et à un travail variable et en retard.
* `promesses`, `sans_degats` (Q9) : une réserve plus grande que cette borne, plus le travail
  promis en route, ne se vide jamais.
* `surcharge` (Q10) : si la demande dépasse le travail, aucune criticité ne suffit.

Q7 et Q9 concernent deux règles différentes. Dans l'essai (`scripts/colonie/reserve.js`),
l'erreur `ε` et le retard sont mesurés, pas démontrés.

Application : une colonie qui découvre ses besoins (`docs/colonie.html`).

### 23. Apprendre de partie en partie (`Regles`, `Habitudes`)

Les agents sont ce que l'équipe a appris : des règles, vraies ou fausses, et des habitudes,
meilleures ou moins bonnes.

* `sans_surprise`, `cooperatif_adequat` (H1) : si aucune règle n'est prise en défaut, un plan
  qui réussit d'après les croyances réussit vraiment.
* `parties_a_surprise`, `parties_ratees` (H2) : au plus `N` parties ratées, une par contexte,
  si l'équipe trouve toujours un plan.
* `toujours_un_plan`, `croyance_fausse` (H3) : ne plus trouver de plan révèle une croyance fausse.
* `impasse` (H4) : certaines erreurs ne se réparent qu'à la partie suivante.
* `jamais_pire` (H5), `essaye_bientot` (H6), `optimum_local` et `optimum_local_seulement` (H7) :
  ajuster les habitudes ne régresse pas, n'en oublie aucune, et s'arrête à un optimum local.
* `symptome_trompeur` (H8), `viser_la_cause` (H9), `relecture` (H10), dans `Causale` : celui qui
  souffre n'est pas toujours en cause ; viser la cause est le mieux, si on sait l'estimer ; relire la
  partie suffit à écarter un changement sans effet.

Application : deux cuisiniers qui découvrent les règles (`docs/apprenti.html`).

### 24. Une brigade sans chef (`Brigade`)

* `enchere_presque_optimale` (A1), `encheres_finies` (A2) : par enchères, l'affectation est la
  meilleure à `ε` près par agent, en un nombre borné d'offres.
* `laisse_de_cote` (A3) : si la part de proximité est plafonnée à `B`, un besoin laissé de côté
  n'attend pas plus de `B + ε` de plus que tout besoin servi.
* `peut_pousser`, `tour_possible_n` (A4) : le plus critique avance toujours, quel que soit le nombre
  d'agents, si la salle reste d'un seul tenant sans une case et s'il reste une case libre.
* `service_borne_n` (A5), `brigade_permanente` (A6) : aucune commande n'attend `n (D + B + ε)` tours.

A6 suppose que le plus critique garde son besoin jusqu'à l'avoir servi, et une information commune.

Application : une brigade de cuisiniers (`docs/brigade.html`).

### 25. Auto-stabilisation (`AutoStabilisation`, `Exemples/Coloration`)

* `silence` (Z1), `auto_stabilisation`, `reparations_finies` (Z2) : toute exécution devient coopérative
  et le reste, depuis tout état, sans équité.
* `retour`, `cout_perturbation` (Z3), `auto_adequation` (Z4) : après une perturbation passagère, le
  système revient en un nombre borné de réparations, et il est adéquat s'il est couplé.
* `Election.stabilise` (Z5) : des réparations justes une par une le restent toutes ensemble, si le mieux
  classé passe quand deux effets se croisent.
* `coloration_stabilise`, `coloration_oscille` (Z6) : un exemple concret, et ce qui arrive sans élection.

Expérience interactive : <https://nverstaevel.github.io/AAMAS_LEAN/stabilisation.html> (source : `docs/stabilisation.html`, mesures :
`scripts/stabilisation/`).

### 26. S'entendre à plusieurs (`Atelier`)

* `choix_libre`, `atteint_bloque` (U1) : des ententes qui font baisser la criticité globale
  s'arrêtent, quels que soient les choix et leur taille.
* `baisse_lexicographique`, `baisse_du_pire` (U2) : comparer les criticités en commençant par la
  plus haute revient à faire baisser `Σ (n+1) ^ criticité`.
* `bloque_mono`, `debloque` (U3), `echange_necessaire` (U4) : s'entendre plus largement ne peut que
  débloquer, et c'est parfois nécessaire.
* `bloque_ssi_optimal`, `bloque_pire_minimal` (U5) : si tous peuvent s'entendre, bloqué veut dire
  optimal, et la pire criticité est au plus bas.
* `commun_valide`, `commun_decroit`, `commun_meilleur`, `commun_stable` (U6) : des groupes simultanés
  ne dégradent jamais un plan commun où chaque proposition est revérifiée.
* `place_sans_cycle`, `chemins_bornes` (U7) : ce qu'une opération doit lire chez ses voisins.

La borne de U1 est énorme, et la qualité d'un plan bloqué avec des ententes limitées est seulement
mesurée.

Application : un atelier flexible (`docs/atelier.html`).

### 27. S'abriter et se relayer (`Abri`)

* `aucun_entre`, `apparait_dehors` (D1), `interieur_indemne` (D2) : dans un abri dont les portes sont
  tenues, ou sans monstre à côté, aucun monstre n'entre et seuls les gardes peuvent être frappés.
* `coups_bornes`, `coup_est_arrivee` (D3) : pas plus de coups par tour que de faces exposées ; un garde
  qui riposte n'est frappé que par un nouvel arrivant.
* `breche_sure`, `porte_ouverte` (D4) : combien de temps une porte peut rester vide.
* `Abri.locale_globale`, `deux_suffisent` (D5) : un groupe qui fait baisser ses propres criticités, sans
  changer celles des autres, fait baisser la criticité globale.
* `relais_baisse`, `relais_finis` (D6) : le relais est un tel acte, et il ne peut pas tourner en rond.
* `garde_bloque`, `tient_ensemble`, `tombe_seul` (D7) : avec le relais, les vies de tous s'ajoutent.

Le coût d'un assaut est supposé borné ; dans le jeu, la valeur retenue est une moyenne.

Application : survivre ensemble dans Gridcraft (`docs/survie.html`).

### 28. Coopérer entre rôles différents (`Roles`)

* `annonces_anonymes`, `decision_anonyme` (V1) : décider d'après les effets annoncés ne dépend pas de
  leur émetteur.
* `decision_baisse` (V2), `decisions_finies` (V3) : chaque décision baisse la criticité globale prévue,
  sans connaître aucun autre rôle, et les décisions s'arrêtent.
* `competence_mixte_ssi` (V4) : l'équipe atteint toujours une criticité nulle si et seulement si toute
  difficulté peut être baissée par au moins un agent.
* `equipe_mixte_suffit`, `eteindre_seul_echoue`, `observer_seul_echoue` (V5) : un drone et un camion y
  arrivent ensemble, aucun des deux seul.
* `information_suffisante`, `sans_annonce_echoue`, `annonce_suffit` (V6) : ce qu'il faut savoir de l'autre.
* `effet_vaut_role` (V7) : si la perte ne dépend de l'autre que par son effet, l'effet vaut le rôle.

Les annonces sont supposées exactes, et la prévision commune à tous.

Application : feu, drones et camions (`docs/brasier.html`).

### 29. Le couplage, à ε près (`Couplage`)

Une criticité locale `l` approche la vraie perte `L` à `ε` près (`Proches`).

* `choix_local`, `choix_local_serre` (V8) : choisir la plus faible criticité locale perd au plus `2ε`,
  et cette borne est atteinte.
* `pas_local_baisse`, `pas_locaux_finis`, `couplage_exact`, `marge_serre` (V9) : ne changer d'avis
  que pour une baisse locale d'au moins `m > 2ε` baisse la vraie perte d'au moins `m - 2ε`, donc au
  plus `L₀ / (m - 2ε)` changements ; avec `m ≤ 2ε`, la perte peut monter.
* `aide_critique_max`, `aide_critique_hausse_somme` (V10) : aider le plus critique ne laisse jamais
  monter la pire criticité, mais la somme peut monter autant qu'on veut.

Application : l'AMAS classique de `docs/brasier.html`, où `ε` n'est pas connu.

### 30. Apprendre une criticité (`CriticiteApprise`)

* `aide_meme_ordre`, `croissante_meme_ordre`, `croissante_meme_zero` : la règle d'aide au plus critique
  ne lit la criticité que par comparaisons ; deux criticités qui rangent de même donnent les mêmes
  décisions, par exemple après toute transformation croissante qui garde zéro.
* `apprise_suffit`, `apprise_converge` : une criticité apprise qui range comme la vraie et s'annule aux
  mêmes endroits conserve la priorité au plus critique, le potentiel et la convergence.
* `ordre_juste`, `plus_critique_approche` : à `ε` près de la vraie perte, une criticité apprise range
  juste toute paire dont les pertes diffèrent de plus de `2ε`, et son plus critique l'est à `2ε` près.
* `indiscernable`, `indiscernable_serre` : si la criticité ne dépend que de ce que l'agent perçoit, deux
  situations qu'il ne distingue pas imposent `2ε` au moins égal à l'écart de leurs pertes, quelle que
  soit la fonction apprise ; la borne est atteinte.

* `danger_pas_gain`, `gain_range_juste` : connaître sans erreur le danger de chaque difficulté (sa perte
  si personne ne s'en occupe) peut faire perdre autant qu'on veut ; une criticité qui range les options
  comme leur vrai gain choisit l'option qui laisse la plus petite perte.

Mesuré dans BRASIER (`scripts/brasier/resultats/apprise.txt`, graine réservée 303, une seule mesure) :
avec la règle de l'AMAS classique, une criticité de camion **apprise** (le gain de sa venue sur un feu,
prédit depuis la perception par un petit réseau) fait 1,01 ± 0,36 point de mieux que la criticité écrite
à la main, autant que le même gain simulé (+0,88 ± 0,27), soit 28 % de l'écart avec la criticité
globale. Le danger d'un feu, même simulé presque exactement (94 % des paires bien rangées), ne rapporte
que 0,55 ± 0,34 point. Les cibles d'apprentissage viennent du simulateur, à partir du vrai feu caché aux
agents ; sans simulateur, apprendre un gain demande de faire varier l'aide.
Dans la colonie (application 16), les agents apprennent les paramètres d'une criticité dont la forme
est écrite ; ici, la fonction elle-même est apprise, hors ligne.

### 31. Commander ce qu'on apprend (`CommandeApprise`)

* `erreur_composee`, `erreur_composee_serre` (L1) : si le modèle se trompe d'au plus `ε` en un pas là
  où il est couvert, et si la vraie dynamique amplifie les écarts d'au plus `k`, l'écart après `n` pas
  est au plus `ε (1 + k + … + kⁿ⁻¹)`, pourvu que la trajectoire *prévue* reste couverte ; la borne est
  atteinte.
* `bouclier`, `hors_couverture` (L2) : un plan couvert qui tient les limites resserrées de cette marge
  garantit la vraie trajectoire ; hors couverture, aucune borne ne tient.
* `optimiseur_trompe`, `prudence_suffit` (L3) : le plan le moins cher sur un modèle appris peut sortir
  de la couverture et coûter autant qu'on veut de plus ; être pessimiste hors couverture ramène la perte
  à `2E` face à tout plan couvert.
* `contrainte_cause`, `cout_contraintes` (L4) : si la décision contrainte coûte plus que le meilleur plan
  libre, une contrainte que ce plan viole en est la cause ; le coût des contraintes n'est jamais négatif.
* `borne_croissante`, `apprendre_desserre`, `bouclier_strict` (L5) : la marge croît avec l'erreur ;
  réduire l'erreur ne rend jamais infaisable un plan garanti, et rend faisables des plans qui ne
  l'étaient pas.

Les théorèmes parlent d'entiers et d'un facteur `k` scalaire ; le contrôleur compose l'erreur par
composante, sous un retour d'état LQR, avec une erreur estimée (2σ par agent) et non bornée.

Mesuré une seule fois (graines neuves 6 à 10, départ du banc et départs neufs 2000 à 2009, les mêmes
pour tous) : partis dans les limites, le bouclier et le GP-MPC du banc n'en sortent jamais ; au départ
du banc, déjà contre la limite, GP-MPC tient et le bouclier sort de 1,6 pas par épisode. Un pas n'est
dit garanti que si la marge tient sur le modèle (pas seulement sur sa tangente) ; l'étiquette a tenu
sur 3 144 pas, sauf un pas parti déjà hors limite (4·10⁻⁵ rad) ; elle est posée sur 54 à 58 % des pas
(corrigé après coup : les pas dont le pas appliqué n'était couvert par aucun agent ne sont plus dits garantis). Explorer là où la criticité est forte
n'a pas augmenté la part de pas garantis.

Application : commander ce qu'on apprend (`docs/commande.html`).

### 32. Pourquoi aider le plus critique (`Fondement`)

La règle d'aide est vue comme une règle sur les profils de criticités, et l'on demande ce qu'elle doit savoir pour
garantir la terminaison. Note : [`notes/fondement-axiomatique.md`](notes/fondement-axiomatique.md).

* `sans_comparaison_pas_de_compromis` : si chaque agent a sa propre échelle (la règle ne lit que le sens de variation
  de chacun), une règle anonyme qui permet une seule fois d'aider un agent aux dépens d'un autre ne termine pas. Cas
  prouvé : un agent baisse, un seul monte.
* `aide_anonyme`, `aide_oc`, `aide_hammond`, `aide_pas_onc` : la règle des AMAS est anonyme, ordinale (une échelle
  commune suffit), contient les pas de Hammond, mais compare les agents entre eux.
* `faible_tourne`, `duale_pas_hammond` : avec `≤` au lieu de `<`, elle tourne en rond ; « aider le moins critique »
  ne contient pas les pas de Hammond.
* `strict_pas_bien_fondee` : un pas où un agent monte au-dessus de l'ancien niveau de tous ceux qui baissent suffit à
  rendre possible une exécution infinie.
* `aide_pas_la_plus_grande` : la règle des AMAS, agent par agent, n'est pas la plus grande ; `(5, 5, 1) → (1, 4, 5)`
  est sûr à un renommage près.
* `caracterisation`, `anonyme_plus_grande`, `aideAnonyme_termine` : pour des agents interchangeables, la règle
  « le multi-ensemble des criticités baisse » (`AideAnonyme`, le leximin) est ordinale, anonyme, contient Hammond,
  termine, et contient toute règle qui a ces quatre propriétés.

**Précédent.** C'est la traduction en dynamique du théorème 4.3 de Gravel, Magdalou et Moyes (2017) : un profil
meilleur pour le leximin s'atteint par permutations, transferts de Hammond et réparations ; et, en choix social,
le leximin est la seule relation anonyme qui respecte Pareto et l'équité de Hammond (Hammond, 1976 et 1979).
Ce qui est propre ici : la terminaison garantie comme critère, la règle agent par agent strictement plus petite que
le leximin, et la vérification en Lean.

### 33. Raffiner localement (`Raffinement`)

Les agents se coupent quand leur erreur dépasse un seuil et fusionnent quand ils sont inutiles,
chacun sans voir les autres. Note : [`notes/raffinement-local.md`](notes/raffinement-local.md) ;
essai 1D : [`scripts/raffinement/`](scripts/raffinement/).

* `evolution_termine` : coupes et fusions terminent dans n'importe quel ordre.
* `stable_ssi_local`, `stable_optimale`, `stable_unique` : si l'erreur ne remonte pas quand on
  découpe, l'organisation stable est la plus petite où chaque agent est sous le seuil, et elle est
  unique. Sans cette hypothèse, elle peut être trop grande (`stable_pas_optimale`).
* `localite_impossible`, `prix_de_la_localite` : si c'est l'erreur **totale** qui doit rester
  sous `ε`, aucune décision locale n'est optimale ; au seuil `ε`, la règle locale emploie moins
  d'agents que l'optimum, mais son erreur peut atteindre `N × ε`.
* `equi_adequat`, `equi_niveaux` : avec **un seul nombre partagé**, le nombre d'agents `N`, la
  règle « se couper si `N × e > ε` » garde l'erreur totale sous `ε`. Elle emploie au plus
  `2^(kL+1)` fois les agents de l'optimum, si découper ne fait pas monter l'erreur et si elle
  décroît d'une fraction fixe tous les `L` niveaux. Cas : 4 fois (`equi_quart`), 8 fois
  (`equi_moitie`), 16 fois (`equi_trois_niveaux`).

**Mesuré** (1D, constantes par morceaux, optimum exact) : la règle à un nombre partagé reste à
1,1–1,8 fois l'optimum sur cinq fonctions, saut compris. La règle purement locale (`e > ε h`)
coûte 1,45 fois l'optimum sur une fonction lisse, de plus en plus sur un pic, et ne termine pas
sur un saut. Les bornes prouvées valent 4 à 16 sur quatre fonctions, mais restent inutilisables
sur le pic étroit, où l'erreur décroît mal tant que les cellules sont plus larges que le pic.

**Précédent.** Raffinement adaptatif : Cascón, Kreuzer, Nochetto, Siebert (2008) ; Carstensen et
al., *Axioms of Adaptivity* (2014). La preuve de `equi_niveaux` reprend le comptage par seuillage
de Binev, Dahmen et DeVore (exposé par Nochetto et Veeser, *Primer of AFEM*, théorème 3). Ce
comptage y donne une vitesse optimale pour une classe de régularité, avec un seuil fixé d'avance.
L'optimalité pour une fonction donnée y existe aussi, mais avec un marquage global (Binev et
DeVore, 2004 ; Diening, Kreuzer, Stevenson, 2016). Ce qui reste propre ici : un seuil local qui
s'ajuste au nombre d'agents, et une hypothèse de décroissance au lieu d'une régularité. C'est une
passerelle, pas une avancée mathématique.

### 34. Émergence et couplage réparti (`Emergence`)

La fonction du système n'est plus un champ libre : c'est l'état global que produisent les
agents, et chaque agent ne voit qu'un voisinage. Note : [`notes/emergence.md`](notes/emergence.md).

* `emergence_garantie` : si les criticités sont nulles exactement quand la spécification tient,
  une dynamique à potentiel qui répare tant qu'une criticité reste non nulle atteint la
  spécification depuis tout état.
* `couplage_ssi_verifiable` : des criticités qui ne lisent que la vue de chaque agent peuvent
  être exactement couplées à une spécification **si et seulement si** elle se vérifie
  localement (conjonction de tests locaux). Voir plus loin ne fait rien perdre
  (`verifiable_monotone`) ; si chacun voit tout, toute spécification est accessible
  (`verifiable_vue_totale`).
* `max_verifiable`, `somme_non_verifiable`, `somme_sans_criticite` : « chaque coût sous `τ` »
  se vérifie localement ; « la somme sous `τ` » non, même pour deux agents indépendants.
* `certificat_somme`, `certificat_pas_exact` : connaître le nombre d'agents `N` et tester
  `N × coût ≤ τ` garantit la somme, mais refuse des états qui la satisfont.
* `adequat_ssi_cooperatif`, `couplage_reparti_ssi` : avec des criticités exactement couplées,
  adéquat équivaut à coopératif, sans l'hypothèse `Couple` de la réciproque. Ce couplage
  réparti existe exactement pour les spécifications localement vérifiables.

**Précédent.** Problèmes localement vérifiables : Naor et Stockmeyer, *What can be computed
locally?* (1995). La séparation entre pire cas et somme y est connue : Boudier, Kuhn, Modanese,
Stimpert et Suomela (2026) traitent les objectifs min-max et max-min « par des techniques
connues » et consacrent leur apport aux objectifs de somme. Ce qui reste propre ici :
l'énoncé dans le vocabulaire des AMAS (criticité, coopération, adéquation), et la lecture du
couplage comme réparti. C'est une passerelle, pas une avancée mathématique ; les preuves sont
courtes.

### 35. Surveiller le couplage (`Moniteur`)

L'hypothèse de `Couplage` (criticité locale proche de la perte à `ε` près) devient ce qu'un
système observe : à chaque pas, la baisse prévue par la criticité locale comparée à la baisse
observée de la perte. Note : [`notes/moniteur-couplage.md`](notes/moniteur-couplage.md) ;
essai : [`scripts/moniteur/`](scripts/moniteur/).

* `ecart_borne`, `alarme_sure` : sous `Proches ε`, l'écart d'un pas reste sous `2ε` ; un écart
  plus grand réfute l'hypothèse, et l'alarme n'est jamais fausse.
* `pas_locaux_finis_trace` : les garanties de `Couplage` n'ont besoin de la proximité que sur
  les options visitées.
* `silence_ne_prouve_rien`, `ecart_minore_epsilon` : une trace sans alarme ne prouve rien sur
  les options non visitées ; on n'estime `ε` que par en dessous.
* `hausses_au_plus_rates`, `hausses_bornees` : avec une marge conforme (`Conforme`), les pas
  où la vraie perte ne baisse pas sont au plus les ratés de la marge, sur toute suite et sans
  connaître `ε`.
* `marge_plafonnee`, `marge_haute_alarme` : le niveau de la marge, pas son taux de ratés, dit
  si le couplage s'est dégradé.

**Mesuré** (synthétique, 20 agents, rupture du couplage à mi-parcours, 30 graines neuves) :
aucune fausse alarme ; alarme 1 tour après la rupture (écart) et 14 tours (marge). La marge
conforme seule divise par cinq les pas nuisibles mais fait pire que la marge fixe sur la perte
(8 623 contre 7 248), et coûte 19 % en régime normal. Élargir la vue à l'alarme rejoint la
référence (6 739 contre 6 730) : la bonne réaction est de voir plus loin, pas d'être plus
prudent.

**Précédent.** Surveiller à l'exécution l'hypothèse d'un contrat hypothèse-garantie :
Sokolsky, Zhang, Lee et McDougall (2016). Borne adaptative : Gibbs et Candès (2021). C'est une
passerelle, pas une avancée mathématique.

### 36. Certifier après coup (`Certificat`)

Une borne calculée par le système sur l'organisation qu'il a construite, au lieu d'une borne
a priori valable pour toute fonction. Note : [`notes/certificat.md`](notes/certificat.md) ;
essai : [`scripts/raffinement/certificat.py`](scripts/raffinement/certificat.py).

* `opt_le_somme` : un élagage optimal sur les cellules explorées, erreur supposée nulle
  au-dessous, minore l'erreur totale de toute organisation de même taille. Aucune hypothèse
  sur l'erreur.
* `certificat`, `certificat_equi` : d'où un minorant `K` de l'optimum ; la règle à un nombre
  partagé est à au plus `N / K` de l'optimum, pour cette instance.
* `opt_mono`, `certificat_mono` : explorer davantage ne peut que relever le minorant.
* `minorant`, `minorant_correct` : le calcul est exécutable et prouvé correct.

**Mesuré** (essai 1D) : `K = N*` dans les 22 cas où l'optimum exact est calculable, donc le
rapport certifié est le vrai rapport (1,1 à 1,8), là où la borne a priori valait 4 à 16, et
8,6·10⁹ sur le pic étroit. Au-delà de la limite du calcul exact, le certificat garantit encore
1,41 et 1,67. Le calcul est global : il sert à auditer, pas à décider.

**Précédent.** Élagage optimal par programmation dynamique : Chou, Lookabaugh et Gray (1989).
Passerelle, pas avancée mathématique.

### 37. Le tube et les garanties croisées (`Tube`)

* `borne_ouverte_croit` : sans correction, la marge du bouclier croît sans fin avec l'horizon.
* `erreur_corrigee`, `tube_uniforme`, `bouclier_tube` : sous un correcteur dont la boucle contracte, une marge
  fixe tient à tout horizon, et le bouclier tient avec elle.
* `garanties_croisees`, `circulaire_insuffisant` : deux plans qui supposent chacun ce que l'autre garantit tiennent
  toujours si chaque garantie ne suppose l'autre que jusqu'au pas précédent ; sans ce décalage, rien n'est prouvé.
* `aideVerifiee_correcte`, `aideVerifiee_potentiel` : un test exécutable de la règle `AideCritique` sur les
  criticités avant et après un pas ; s'il réussit, le potentiel baisse.

Application : la conduite partagée (`docs/vitesse.html`), où le volant demande de l'aide à la vitesse.
Cette aide n'agit presque jamais : sur 357 demandes rejouées (routes de réglage et d'apprentissage), 5 touchent
le plan pendant que le système conduit, et une seule passe ce test.

### 38. La borne conforme (`Conforme`)

* `borne_telescope`, `borne_bornee` : la borne garde la trace exacte de ses ratés et reste bornée si les erreurs
  le sont.
* `rates_proches`, `ratesK_taux` : `|(a + b) · ratés − b · n| ≤ R + a + b` sur **toute** suite d'erreurs, aussi
  avec un pas réglé par une criticité ; aucune hypothèse de probabilité.
* `pas_sur`, `violations_au_plus_rates`, `violations_bornees` : un pas qui franchit la limite est un pas raté.

**Précédent.** Gibbs et Candès (2021). Mesuré sur le chariot, le drone et la vitesse : ratés tenus près de 5 %,
sorties de limite inchangées.

### 39. Agents contexte : monde qui change, source, noyau (`ContextesDynamiques`, `Complementarite`, `NoyauLocal`)

Spécification : [`notes/contextes-noyau-spec.md`](notes/contextes-noyau-spec.md) ; implémentation : `ctxlearn`.

* Formalisme A : `recuperation`, `oubli_complet` (après `cap` ajouts, la mémoire est exactement les derniers
  exemples), `sans_oubli_persiste` (sans oubli, l'ancien concept reste), `localite_flux`.
* Formalisme B : `jamais_pire_exact`, `jamais_pire_approche` (au plus `2ε` de plus que le minimum de l'agent et de
  la source, borne atteinte), `plusieurs_sources`.
* Noyau : `insertion_exacte`, `retrait_exact` (identités de mise à jour, dans tout anneau commutatif),
  `un_agent_global` (un agent à mémoire complète est le GP global).

## Axiomes

* Sans axiome : `adequation_fonctionnelle`, `reciproque_naive_fausse`,
  `sync_non_independant`.
* Sans logique classique : `terminaison`, `sync_sans_potentiel`.
* Les autres résultats utilisent la logique classique (`Classical.choice`)
  pour des raisonnements par l'absurde ou pour décider si un état est
  coopératif.

## Limites du modèle

* La fonction du système est un champ libre dans le cadre général. `Emergence` la calcule à
  partir des agents (émergence au sens faible) ; l'émergence au sens fort n'est pas modélisée.
* Le couplage reste une hypothèse dans le cadre général. `Emergence` le déduit pour les
  spécifications localement vérifiables, et montre qu'il est impossible pour une somme.
  `Moniteur` le surveille à l'exécution, mais suppose la perte observée après chaque pas. `Couplage` en donne une version chiffrée, mais pour
  une décision à la fois, et sans dire comment connaître `ε`.
* L'ensemble des agents est fixe dans `Dynamique` ; `Evolution` traite la
  terminaison quand des agents sont créés ou supprimés. `Raffinement` traite l'adéquation, pour
  des agents qui se coupent et fusionnent sur un arbre binaire de cellules ; les constantes
  prouvées a priori restent loin de celles observées, mais `Certificat` calcule après coup
  une borne exacte sur l'essai 1D. Les autres bornes (délai, bouclier) restent a priori.
* La criticité est entière. Avec des réels, il faudrait une décroissance
  d'au moins un seuil `ε > 0`.
* L'auto-stabilisation (`AutoStabilisation`) suppose des perturbations passagères. Des agents
  durablement en panne ou hostiles ne sont pas traités, et la borne générale est exponentielle
  en la criticité.
* La criticité peut être estimée (`Apprentissage`). La garantie porte alors sur les attentes ;
  `Degats` garantit l'absence de rupture, si l'erreur d'estimation est bornée.
* Le cadre général ne borne pas la taille des coalitions. `Atelier` étudie des ententes à `k`
  agents : les élargir débloque, mais rien ne dit d'avance quelle taille suffit.
* Les définitions suivent le principe général de la théorie (Capera et al.,
  2003), sans reprendre mot à mot la formulation d'un article.

## Pistes

1. **Évolution** : la terminaison avec agents créés et supprimés est démontrée
   (`Evolution`) ; avec des liens variables aussi, prouver qu'une évolution
   résout le conflit irréductible. `Raffinement` donne l'adéquation pour des coupes et des
   fusions ; reste le cas où la décroissance n'est bonne qu'à partir d'une certaine finesse
   (le pic étroit), et un nombre partagé seulement approché. `Certificat` borne l'instance
   après coup ; reste à l'étendre aux autres bornes du projet et à d'autres problèmes.
2. **Taille des ententes** : la relier à la structure du problème, et montrer des systèmes où
   aucune taille fixe ne suffit.
3. **Émergence et couplage** : `Emergence` caractérise les spécifications accessibles. Reste
   à relier un couplage approché (`Couplage`, écart `ε`) à une spécification presque
   vérifiable localement. `Moniteur` teste le couplage à l'exécution ; reste un retour
   retardé ou agrégé, plusieurs décideurs à la fois, et un essai sur une application.
4. **Auto-stabilisation** : démontrée dans le cadre général (`AutoStabilisation`) ; reste le
   cas d'agents durablement en panne ou hostiles, et une borne en nombre de tours.
5. Passage à **Mathlib** (`Finset`, `Multiset`) pour remplacer `Outils` et
   réutiliser l'ordre multi-ensemble de Dershowitz–Manna.
6. **Entrepôt** : absence d'interblocage pour tous les robots à la fois ;
   reprendre pour W6 la condition suffisante démontrée pour la brigade
   (`peut_pousser`), avec des robots en panne ; attente bornée de chaque commande en combinant W3
   et W6.
7. **Lien preuve–simulation** : faire vérifier par un exécutable Lean des
   traces exportées des simulations, plutôt que par un moniteur réécrit en
   JavaScript.
8. **Criticité apprise** : une règle unique qui n'oublie personne et évite les dégâts, avec
   une erreur d'estimation déduite au lieu d'être mesurée.
9. **Localité** : un résultat général sur ce que coûte une information partielle.

## Travaux proches et références

* **Théorie et méthode AMAS** : Capera, Georgé, Gleizes, Glize, *The AMAS
  Theory for Complex Problem Solving Based on Self-organizing Cooperative
  Agents*, WET ICE 2003, IEEE, p. 383–388
  ([doi](https://doi.org/10.1109/ENABL.2003.1231441)) ; Picard, Glize,
  *Model and Analysis of Local Decision Based on Cooperative
  Self-Organization for Problem Solving*, Multiagent and Grid Systems 2(3),
  2006 ([doi](https://doi.org/10.3233/MGS-2006-2304)) ; Gleizes,
  *Self-adaptive Complex Systems*, EUMAS 2011, LNCS 7541
  ([doi](https://doi.org/10.1007/978-3-642-34799-3_8)) ; Bernon, Gleizes,
  Peyruqueou, Picard, *ADELFE: a methodology for adaptive multi-agent systems
  engineering*, ESAW 2002, LNCS 2577
  ([doi](https://doi.org/10.1007/3-540-39173-8_12)).
* **Criticité** : Bouziat, Combettes, Camps, Glize, *La criticité comme
  moteur de la coopération dans les systèmes multi-agents adaptatifs*, JFSMA
  2014 ([hal-04103407](https://hal.science/hal-04103407)) ; Camps,
  Combettes, Bouziat, *SApHESIA: An agent-based model and a criticality-based
  heuristic for cooperatively coupling SoSs*, Science of Computer Programming
  200, 2020 ([doi](https://doi.org/10.1016/j.scico.2020.102533)). La
  criticité y est une métrique locale et une stratégie de décision, évaluée
  expérimentalement.
* **Vérification formelle de SMA auto-organisateurs** : Graja, *Vérification
  formelle des systèmes multi-agents auto-adaptatifs*, thèse, Toulouse III et
  Sfax, 2015 ([tel-01320778](https://theses.hal.science/tel-01320778)) ;
  Graja, Migeon, Maurel, Gleizes, Hadj Kacem, *A Stepwise Refinement based
  Development of Self-Organizing Multi-Agent Systems: Application to the
  Foraging Ants*, IJAOSE, 2016
  ([hal-01726402](https://hal.science/hal-01726402)) ; Laibinis,
  Troubitsyna, Graja, Migeon, Hadj Kacem, *Formal Modelling and Verification
  of Cooperative Ant Behaviour in Event-B*, SEFM 2014
  ([doi](https://doi.org/10.1007/978-3-319-10431-7_29)). Développement par
  raffinement en Event-B (propriétés locales vérifiées avec Rodin) ;
  convergence et résilience établies avec les règles de TLA sous hypothèses
  d'équité, sur le fourragement de fourmis, avec des variants propres au cas
  d'étude. La criticité n'y intervient pas, et l'adéquation est définie
  comme l'absence d'agent en SNC, c'est-à-dire la réciproque que
  `reciproque_naive_fausse` montre fausse sans couplage.
* **Origine du théorème** : Camps, *Vers une théorie de l'auto-organisation
  dans les systèmes multi-agents basée sur la coopération*, thèse, Université
  Paul Sabatier, 1998, chapitre 4. Le théorème y est démontré sur papier en
  quatre lemmes (SC ⊂ SFA, SFA → SC, SMIC ⊂ SC, SC → SMIC). Deux différences
  avec la formalisation Lean :
  * la coopération d'une partie y est définie par ses interactions avec
    l'environnement du système, si bien que « milieu coopératif ⇒ adéquat »
    est vrai par construction ; avec la définition par les SNC de chaque
    agent, cet énoncé est faux (`reciproque_naive_fausse`) et le couplage
    rétablit le lien (`reciproque`) ;
  * la terminaison de la construction suppose qu'une réparation ne crée
    jamais de nouvelle situation non coopérative et que les états du monde
    sont en nombre fini ; sans cette hypothèse, les réparations locales
    peuvent osciller (`sync_sans_potentiel`), d'où le potentiel tiré de la
    criticité (`potentiel_decroit`).
* **Outils** : Dershowitz, Manna, *Proving Termination with Multiset
  Orderings*, CACM 22(8), 1979
  ([doi](https://doi.org/10.1145/359138.359142)) ; de Moura, Ullrich, *The
  Lean 4 Theorem Prover and Programming Language*, CADE-28, LNCS 12699, 2021
  ([doi](https://doi.org/10.1007/978-3-030-79876-5_37)).

* **Terminaison générique** : Altisen, Corbineau, Devismes, *A Framework for
  Certified Self-Stabilization*, LMCS, 2017
  ([arXiv](https://arxiv.org/abs/1610.08685)), en Coq. Leur critère, appliqué à
  la criticité, est équivalent à notre règle (`aideCritique_ssi_altisen`). Harks,
  Klimm, Möhring, 2009 ([arXiv](https://arxiv.org/abs/0909.0347)) étudient une
  propriété voisine en théorie des jeux.

* **Fondement de la règle** : Hammond, *Equity, Arrow's Conditions, and Rawls' Difference Principle*,
  Econometrica, 1976 ; Gravel, Magdalou, Moyes, *Hammond's Equity Principle and the Measurement of Ordinal
  Inequalities*, AMSE WP 2017-03. La règle des AMAS est le leximin ; `Fondement.caracterisation` en est la
  traduction en dynamique.

Le détail, avec un avis sur la nouveauté de chaque idée, est dans
[`notes/etat-de-l-art.md`](notes/etat-de-l-art.md).

Ce que ce projet ajoute, à notre connaissance : une formalisation mécanisée
du théorème de l'adéquation fonctionnelle et de sa réciproque, et le lien entre
la coopération des AMAS et une terminaison générique déjà connue ailleurs :
règle de voisinage, compétence, impossibilité, criticité bornée, adéquation.
