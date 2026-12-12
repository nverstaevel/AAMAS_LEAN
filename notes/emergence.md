# Émergence et couplage réparti

## Question

Dans le cadre général, la fonction d'un système est un champ libre, et le lien entre ses
agents et le jugement de l'environnement passe par une hypothèse : le couplage (un agent
perçoit ce jugement). Peut-on calculer la fonction à partir des agents, et savoir quand des
criticités locales garantissent une spécification globale ?

## Modèle (`AMAS/Emergence.lean`)

* L'état global est `x : A → X` (un état par agent). La fonction du système est cet état.
* `voisin a b` : l'agent `a` voit l'état de `b`. Deux états sont identiques dans la vue de `a`
  s'ils coïncident sur ses voisins.
* Une criticité est **locale** si elle ne lit que la vue de son agent.
* Une spécification `Spec` se **vérifie localement** si elle équivaut à une conjonction de
  tests qui ne lisent chacun que la vue d'un agent.
* Les criticités sont **exactement couplées** à `Spec` si elles sont toutes nulles exactement
  quand `Spec` tient.

## Résultats

| Théorème | Énoncé |
|---|---|
| `emergence_garantie` | couplage exact + potentiel + réparation possible tant qu'une criticité est non nulle : `Spec` est atteinte depuis tout état |
| `couplage_ssi_verifiable` | criticités locales exactement couplées ⇔ `Spec` se vérifie localement |
| `verifiable_monotone`, `verifiable_vue_totale` | voir plus loin ne fait rien perdre ; si chacun voit tout, tout est accessible |
| `max_verifiable` | « chaque coût ≤ τ » se vérifie localement |
| `somme_non_verifiable`, `somme_sans_criticite` | « somme ≤ τ » non, même pour deux agents indépendants |
| `certificat_somme`, `certificat_pas_exact` | connaître `N` et tester `N × coût ≤ τ` garantit la somme, mais pas exactement |
| `adequat_ssi_cooperatif`, `couplage_reparti_ssi` | couplage exact : adéquat ⇔ coopératif, sans l'hypothèse `Couple` ; possible exactement pour les spécifications localement vérifiables |

Le contre-exemple de la somme : `(τ, 0)` et `(0, τ)` satisfont « somme ≤ τ ». L'état `(τ, τ)`
est identique au premier dans la vue du premier agent, au second dans celle du second. Tout
test local l'accepte donc, alors que sa somme vaut `2τ`.

## Ce que ça change pour la théorie

* La réciproque de l'adéquation n'a plus besoin d'un agent qui perçoit le jugement de
  l'environnement : le couplage peut être **réparti** entre tous les agents, et il l'est
  exactement quand la spécification se vérifie localement.
* La conception d'un AMAS commence donc par une question décidable sur la spécification :
  se décompose-t-elle en tests locaux, au rayon de perception choisi ? Si oui, des criticités
  nulles exactement quand ces tests passent garantissent la fonction. Si non (somme, débit,
  moyenne), il faut élargir la vue, partager une information (un nombre, comme `N`), ou
  accepter un certificat seulement sûr.
* Cela réunit trois résultats antérieurs : `Raffinement.localite_impossible` (la somme ne se
  décide pas en local), `Raffinement.equi_niveaux` (ce que coûte un nombre partagé) et
  `Abri.locale_globale` (un groupe peut décider sans voir les autres).

## Précédent

* Naor et Stockmeyer, *What can be computed locally?*, SIAM J. Comput. (1995) : problèmes
  localement vérifiables (LCL). `couplage_ssi_verifiable` est leur définition, lue comme un
  énoncé sur les criticités.
* Boudier, Kuhn, Modanese, Stimpert, Suomela, *Classification of local optimization problems
  in directed cycles* (arXiv 2602.13046, 2026) : les objectifs min-max et max-min « se traitent
  par des techniques connues » (à seuil fixé, ils redeviennent des LCL) ; les objectifs de
  somme sont le cas nouveau et difficile. Lu en partie seulement (le premier tiers mot à mot).
* Kuhn, Moscibroda, Wattenhofer, *What cannot be computed locally!* (PODC 2004) : prix de la
  localité pour l'approximation.
* Szabo et Teo (TOMACS 2015) formalisent l'émergence faible pour la détecter, non pour la
  garantir.

**Verdict** : passerelle, pas avancée mathématique. Les preuves sont courtes ; l'apport est
conceptuel (le couplage réparti, et un critère de conception).

## Limites

* L'émergence au sens fort (une propriété imprévisible depuis les agents) est hors de portée
  par définition.
* Le couplage est exact. Le cas approché (criticités nulles quand la spécification tient à `ε`
  près) reste à relier à `Couplage`.
* Le rayon de vue est fixe ; les vues qui changent avec l'état ne sont pas traitées.
* Le contre-exemple de la somme porte sur deux agents indépendants ; il s'étend à toute paire
  d'agents dont les vues ne se recouvrent pas, mais ce n'est pas énoncé en général.
