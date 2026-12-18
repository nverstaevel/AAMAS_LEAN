import AMAS.Entrepot
import AMAS.Criticite
import AMAS.Outils

/-! # Drones sur un réseau de routes (DRP Challenge)

D'après le DRP Challenge (Ding et coll., AAMAS 2027). Des drones vont chacun d'un nœud de
départ à un nœud d'arrivée sur un graphe de routes. Le code de l'environnement fixe trois
choses, que ce module reprend :

* **Points.** Un drone avance de 5 par pas. Ses positions possibles sont donc un ensemble
  fini de points : les nœuds, plus les points d'arrêt de chaque arête parcourue dans un
  sens. `pas p q` dit qu'un drone en `p` peut être en `q` au pas suivant. Attendre est
  toujours permis. Au milieu d'une arête, il n'y a pas de demi-tour.
* **Conflit.** Deux drones à moins de 5 l'un de l'autre en fin de pas sont en collision.
  Le conflit est une relation symétrique et réflexive entre points, pas l'égalité : c'est
  ce qui distingue ce module d'`Entrepot`.
* **Arrivée.** Un drone posé sur son but n'a plus qu'une action possible : rester. Il
  compte toujours dans les collisions.

Les points, `pas` et `conflit` sont calculés en Python pour chaque carte, en faisant rouler
l'environnement (`scripts/drp/cartes.py`). Ce calcul n'est pas démontré ici.

Résultats :

* **D1** (`surete`, `surete_execution`) : la règle de réservation ne met jamais deux drones
  en conflit, quelles que soient leurs propositions. Un drone avance seulement si son point
  visé n'est en conflit avec la position d'aucun autre drone, et s'il gagne contre tous les
  autres points visés qui sont en conflit avec le sien.
* **D2** (`entrepot_cas_particulier`) : quand le conflit est l'égalité, la règle est
  exactement l'arbitrage de la patrouille et de l'entrepôt (W1).
* **D3** (`arrive_fige`, `but_occupe`) : un drone arrivé ne bouge plus, et aucun autre
  drone n'entre jamais dans un point en conflit avec son but. C'est W2 (pannes), qui ne
  coûte rien à la sûreté.
* **D4** (`interblocage`, `jamais_arrive`) : si chaque drone d'un groupe ne peut avancer
  que vers un point en conflit avec la position d'un autre drone du groupe, le groupe ne
  bouge plus jamais. Deux drones face à face sur une même arête en sont le cas typique,
  puisqu'il n'y a pas de demi-tour.
* **D5** (`hors_d_atteinte`) : un drone dont tout chemin passe par un point en conflit avec
  le but d'un drone déjà arrivé n'arrive jamais. L'ordre des arrivées est donc une
  situation non coopérative à prévenir : la règle de sûreté seule ne la résout pas.

* **D6** (`surete_ensemble`, `reservation_valide`) : des drones qui bougent ensemble restent
  sans conflit si aucun ne vise un point en conflit avec le point visé par un autre ou avec la
  position d'un drone qui reste. Un drone peut donc céder le passage pendant le pas même où le
  plus critique avance. La règle de D1 en est un cas particulier.
* **D7** (`aide_locale_globale`, `aide_critique`, `reparation_sure`, `reparations_finies`,
  `convergence_si_progres`, `jamais_coupe`) : la criticité d'un drone est ce qui lui reste à
  parcourir. Si toute hausse de criticité qu'un drone subit pendant un pas reste sous la
  criticité d'un drone qui progresse pendant ce pas, la règle d'aide au plus critique de
  `Criticite` est respectée. Il s'ensuit que les pas de réparation sont en nombre fini, que
  tous les drones arrivent si une réparation reste toujours possible, et qu'aucun drone n'est
  jamais coupé de son but. La situation de D5 est donc évitée.

* **D8** (`vivacite_plus_critique`, `service_en_serie`) : forme de l'entrepôt. Si, à chaque
  pas, le plus critique peut avancer d'un point sur un plus court chemin en poussant ceux qui
  le gênent (ensemble valide), il arrive en autant de pas que sa distance, sans conflit.
* **D9** (`jamais_coupe_en_ordre`, `arrivees_en_ordre_pas`, `sans_ordre_sur`) : l'ordre
  des arrivées comme criticité. Si chaque drone peut atteindre son but sans croiser ceux des
  drones qui le précèdent, et qu'ils arrivent dans cet ordre, personne n'est coupé (D5
  évité). Si deux buts se coupent mutuellement, aucun ordre ne convient.
  Forme restreinte (`jamais_coupe_pour`) : l'ordre n'a à être sûr que pour les drones qui
  peuvent encore arriver.
* **D10** (`ordre_local`, `arrivees_locales`, `plus_critique_avance`, `une_seule_criticite`) :
  une seule criticité pour tous, le rang dans l'ordre sûr. Chaque drone vérifie seul que son
  pas garde l'ordre sûr ; les conflits se règlent par D1 avec ce rang ; le plus critique
  avance dès que son point est libre, et personne n'est coupé.
* **D11** (`garde_sans_piege`, `d10_suffit`) : traverser un but avant son propriétaire. Il
  suffit que chacun, depuis sa position et son point visé, évite les buts des drones arrivés
  ou qui annoncent leur arrivée : une arrivée qui couperait quelqu'un est refusée. D10 en est
  un cas particulier, plus prudent.

* **D12** (`degager`, `seul_avance`, `degager_ou_fige`) : progrès. En suivant la gêne depuis
  le servi, ou bien un drone de la chaîne a un pas libre, sûr s'il le fait seul, ou bien toute
  la chaîne est figée pour toujours (D4). Le gêneur qui peut bouger hérite de la criticité.
* **D13** (`execution_valide`, `reste_joignable`, `condamne_jamais`) : un drone qu'aucune
  configuration joignable par un groupe, ses membres bougeant entre eux sans conflit, ne met
  sur son but n'arrivera jamais, quelle que soit la règle (D1 ou D6). Le pas qui condamne un
  drone est refusé.
* **D14** (`pas_admissible`, `attendre_admissible`, `execution_admissible`) : toute la théorie
  en un pas. Un pas permis, valide, sans piège et qui ne condamne personne de nouveau garde
  l'absence de conflit et de piège ; attendre l'est toujours. La politique minimale choisit
  par criticité parmi ces pas.
* **D15** (`verrous_pas`, `verrous_sans_piege`, `verrous_invariants`, `verrous_depart`,
  `avance_locale`, `declares_pas`, `declares_invariants`, `declares_depart`) : verrous de but. Le propriétaire stocke les inscriptions de ceux qui
  comptent passer par son but et n'arrive qu'avec un registre vide ; un drone évite le but de
  tout drone chez qui il ne se croit pas inscrit. Aucun drone n'est coupé, sans connaissance
  globale, quels que soient les délais des messages. La règle de réservation est locale.
* **D17** (`plans_valides`, `arrivee_tenue`, `inserer`, `garder_plan`, `par_rang`) : plans
  dans l'espace-temps. Des réservations permises et sans conflit à chaque pas suffisent à la
  sûreté ; un but n'est un obstacle qu'à partir du pas d'arrivée ; replanifier ne peut pas
  échouer ; le choix du plan est libre, fait par criticité (le coût de céder).
* **D18** (`ecrire_puis_lire`, `reservations_locales`) : la table de réservations répartie aux
  nœuds. Écrire ses marques au voisinage, puis lire chez soi : deux réservations en conflit ne
  réussissent jamais toutes les deux, sans verrou global ni horloge commune.
* **D19** (`conflit_sans_priorite`, `cascade_garde`, `arbitrage_fini`) : l'arbitrage par
  paires. Au conflit, le moins critique des deux cède : il passe sous l'autre et replanifie,
  avec ceux qui sont sous lui. Les priorités ne font que croître, chaque arbitrage en ajoute
  une nouvelle, et il y a au plus n² arbitrages. Qui cède est libre : c'est la criticité.
* **D20** (`somme_criticites`, `reparations_locales`, `reparations_progres`,
  `reparations_potentiel`, `reparations_convergent`, `stable_optimal`, `optimum_atteint`) :
  la somme des criticités. La criticité d'un drone est son surcoût (ce que les autres lui font
  perdre) ; leur somme est le coût total à une constante près. Une réparation (un groupe
  replanifie, sans conflit) n'est faite que si elle fait baisser cette somme : c'est la
  dynamique des AMAS (`Dynamique`), avec cette somme pour potentiel. Elle converge ; si tout
  groupe peut se former, l'état atteint est optimal.
* **D21** (`couloir`) : une arête est un couloir. Deux drones qui la parcourent en sens
  inverse, chacun d'un bout à l'autre, ne s'y trouvent jamais en même temps : l'un en sort
  avant que l'autre n'y entre. Hypothèse : aucun croisement de face non détecté (vérifié
  sur les cartes par `cartes.py`).
* **D22** (`division_point`, `division_zone`, `division_arrivee`, `couloir_general`,
  `division_couloir`, `borne_cardinale`, `certificat`) : la borne de la recherche est une
  garantie. Chaque division de la recherche par conflits est complète, la borne d'un nœud est
  valide, et le minimum de la frontière minore le coût optimal.
* **D23** (`lex_potentiel`, `somme_criticites23`, `reparations23_convergent`,
  `stable23_optimal`, `optimum23_atteint`) : ne pas couper le chemin d'un autre. Une
  réparation baisse d'abord le nombre de drones qui n'arrivent pas, puis la somme des
  criticités (ordre lexicographique, un seul potentiel entier) ; la criticité peut dépendre
  de tous les plans.
* **D16** (`herite_tour`, `herite_atteinte`, `herite_chaine`, `heritier_gagne`, `rang_herite`) : criticité
  locale, échangée et héritée. Le bloqueur prend la criticité de celui qu'il bloque, par
  messages de voisin en voisin ; la valeur ne surestime jamais. Après assez de tours, la
  chaîne de blocage du plus critique gagne chaque conflit contre tout autre drone.

Non couvert ici :
* l'existence d'une poussée à chaque pas (D8), vérifiée en Python ;
* le progrès au-delà de D12 : qu'un pas libre dans la chaîne finisse par faire avancer le
  servi, et qu'il respecte D11 ;
* le calcul de la criticité, fait en Python ;
* le maintien d'un ordre sûr quand les drones bougent (D9), vérifié en Python ;
* la limite de 100 pas. -/

namespace AMAS
namespace Drones

/-- Le réseau discrétisé d'une carte. -/
structure Reseau where
  Point   : Type
  /-- Deux drones sur ces points en fin de pas sont en collision (distance < 5). -/
  conflit : Point → Point → Prop
  refl    : ∀ p, conflit p p
  symm    : ∀ p q, conflit p q → conflit q p
  /-- `pas p q` : en un pas, un drone en `p` peut se retrouver en `q`. -/
  pas     : Point → Point → Prop

/-- Des drones, chacun avec un rang distinct (pour départager) et un but. -/
structure Escadrille (R : Reseau) where
  Drone    : Type
  rang     : Drone → Nat
  rang_inj : ∀ d d', rang d = rang d' → d = d'
  but      : Drone → R.Point
  drones   : List Drone
  complet  : ∀ d, d ∈ drones

variable {R : Reseau} (E : Escadrille R)

/-- Aucune paire de drones distincts en conflit. -/
def SansConflit (pos : E.Drone → R.Point) : Prop :=
  ∀ d d', d ≠ d' → ¬ R.conflit (pos d) (pos d')

/-- Propositions permises par l'environnement : attendre ou faire un pas, et un drone
arrivé attend. -/
def Permise (pos prop : E.Drone → R.Point) : Prop :=
  ∀ d, (prop d = pos d ∨ R.pas (pos d) (prop d)) ∧ (pos d = E.but d → prop d = pos d)

/-- **Règle de réservation** : le drone `d` avance si le point qu'il vise n'est en conflit
avec la position d'aucun autre drone, et s'il gagne (rang plus élevé) contre tout autre
drone qui vise un point en conflit avec le sien. -/
def Avance (pos prop : E.Drone → R.Point) (d : E.Drone) : Prop :=
  (∀ d', d' ≠ d → ¬ R.conflit (prop d) (pos d')) ∧
  (∀ d', d' ≠ d → R.conflit (prop d) (prop d') → E.rang d' < E.rang d)

open Classical in
/-- Positions après un pas : ceux qui avancent vont au point visé, les autres attendent. -/
noncomputable def deplacer (pos prop : E.Drone → R.Point) : E.Drone → R.Point :=
  fun d => if Avance E pos prop d then prop d else pos d

/-! ## D1 : sûreté -/

/-- **D1** : quelles que soient les propositions, la règle de réservation ne crée aucun
conflit. -/
theorem surete (pos prop : E.Drone → R.Point) (h : SansConflit E pos) :
    SansConflit E (deplacer E pos prop) := by
  intro d d' hne hc
  unfold deplacer at hc
  by_cases hd : Avance E pos prop d <;> by_cases hd' : Avance E pos prop d'
  · simp only [hd, hd', ite_true] at hc
    have h1 := hd.2 d' (Ne.symm hne) hc
    have h2 := hd'.2 d hne (R.symm _ _ hc)
    omega
  · simp only [hd, hd', ite_true, ite_false] at hc
    exact hd.1 d' (Ne.symm hne) hc
  · simp only [hd, hd', ite_true, ite_false] at hc
    exact hd'.1 d hne (R.symm _ _ hc)
  · simp only [hd, hd', ite_false] at hc
    exact h d d' hne hc

/-- Chaque drone attend ou va au point qu'il a proposé. -/
theorem deplacer_ou (pos prop : E.Drone → R.Point) (d : E.Drone) :
    deplacer E pos prop d = pos d ∨ deplacer E pos prop d = prop d := by
  unfold deplacer
  by_cases hd : Avance E pos prop d
  · simp [hd]
  · simp [hd]

/-- Une exécution : à chaque pas, des propositions permises, arbitrées par la règle. -/
structure Execution where
  pos     : Nat → E.Drone → R.Point
  prop    : Nat → E.Drone → R.Point
  permise : ∀ n, Permise E (pos n) (prop n)
  suit    : ∀ n, pos (n + 1) = deplacer E (pos n) (prop n)

/-- **D1 (exécution)** : partie sans conflit, une exécution ne connaît jamais de conflit. -/
theorem surete_execution (X : Execution E) (h0 : SansConflit E (X.pos 0)) :
    ∀ n, SansConflit E (X.pos n) := by
  intro n
  induction n with
  | zero => exact h0
  | succ n ih => rw [X.suit n]; exact surete E _ _ ih

/-! ## D2 : l'entrepôt est le cas où le conflit est l'égalité -/

/-- Le réseau d'un terrain de la patrouille : conflit = même case, tout pas permis. -/
def reseauDe (T : Patrouille.Terrain) : Reseau where
  Point   := T.Case
  conflit := fun p q => p = q
  refl    := fun _ => rfl
  symm    := fun _ _ h => h.symm
  pas     := fun _ _ => True

/-- L'escadrille d'une flotte de robots, avec des buts quelconques. -/
def escadrilleDe {T : Patrouille.Terrain} (F : Patrouille.Flotte T) (but : F.Robot → T.Case) :
    Escadrille (reseauDe T) where
  Drone    := F.Robot
  rang     := F.rang
  rang_inj := F.rang_inj
  but      := but
  drones   := F.robots
  complet  := F.complet

/-- **D2** : sur le réseau d'un terrain, la règle de réservation donne exactement les
positions de l'arbitrage de la patrouille et de l'entrepôt. -/
theorem entrepot_cas_particulier {T : Patrouille.Terrain} (F : Patrouille.Flotte T)
    (but : F.Robot → T.Case) (x : Patrouille.Etat F) (prop : F.Robot → T.Case) :
    deplacer (escadrilleDe F but) x.pos prop = Patrouille.deplacer F x prop := by
  funext r
  unfold deplacer Patrouille.deplacer
  by_cases ha : Patrouille.Avance F x prop r
  · have hb : Avance (escadrilleDe F but) x.pos prop r := by
      refine ⟨fun d' _ hc => ha.1 d' hc.symm, fun d' hne hc => ?_⟩
      have hle := ha.2 d' hc.symm
      have hneq : F.rang d' ≠ F.rang r := fun he => hne (F.rang_inj _ _ he)
      show F.rang d' < F.rang r
      omega
    simp only [ha, hb, ite_true]; rfl
  · by_cases hb : Avance (escadrilleDe F but) x.pos prop r
    · -- seul cas où les règles diffèrent : `r` vise sa propre case ; il y reste
      by_cases hs : prop r = x.pos r
      · simp only [ha, hb, ite_false, hs]; rfl
      · exfalso
        apply ha
        refine ⟨fun r' he => ?_, fun r' he => ?_⟩
        · by_cases hr : r' = r
          · subst hr; exact hs he.symm
          · exact hb.1 r' hr he.symm
        · by_cases hr : r' = r
          · subst hr; exact Nat.le_refl _
          · exact Nat.le_of_lt (hb.2 r' hr he.symm)
    · simp only [ha, hb, ite_false]; rfl

/-! ## D3 : un drone arrivé est un obstacle fixe -/

/-- **D3** : un drone sur son but y reste. -/
theorem arrive_fige (pos prop : E.Drone → R.Point) (hp : Permise E pos prop) (d : E.Drone)
    (h : pos d = E.but d) : deplacer E pos prop d = pos d := by
  rcases deplacer_ou E pos prop d with h1 | h1
  · exact h1
  · rw [h1]; exact (hp d).2 h

/-- **D3 (pour toujours)** : un drone arrivé y reste, et aucun autre drone n'occupe jamais un
point en conflit avec son but. Rien d'autre n'est demandé que la règle de sûreté. -/
theorem but_occupe (X : Execution E) (h0 : SansConflit E (X.pos 0)) (d : E.Drone) (t : Nat)
    (ht : X.pos t d = E.but d) :
    ∀ n, t ≤ n → X.pos n d = E.but d ∧ ∀ d', d' ≠ d → ¬ R.conflit (X.pos n d') (E.but d) := by
  have fixe : ∀ k, X.pos (t + k) d = E.but d := by
    intro k
    induction k with
    | zero => exact ht
    | succ k ih =>
      rw [← Nat.add_assoc, X.suit, arrive_fige E _ _ (X.permise _) d ih, ih]
  intro n hn
  have hn' : n = t + (n - t) := by omega
  have hf : X.pos n d = E.but d := by rw [hn']; exact fixe _
  refine ⟨hf, fun d' hne hc => ?_⟩
  rw [← hf] at hc
  exact surete_execution E X h0 n d' d hne hc

/-! ## D4 : interblocage -/

/-- Un groupe `S` de drones est **interbloqué** si chacun est arrivé, ou si tout pas qu'il
pourrait faire mène à un point en conflit avec la position d'un autre drone du groupe. -/
def Interbloque (pos : E.Drone → R.Point) (S : E.Drone → Prop) : Prop :=
  ∀ d, S d → pos d = E.but d ∨
    ∀ q, R.pas (pos d) q → q ≠ pos d → ∃ d', S d' ∧ d' ≠ d ∧ R.conflit q (pos d')

/-- **D4** : un groupe interbloqué ne bouge plus jamais, quelles que soient les propositions
de ses membres et des autres drones. -/
theorem interblocage (X : Execution E) (S : E.Drone → Prop) (t : Nat)
    (hS : Interbloque E (X.pos t) S) : ∀ k, ∀ d, S d → X.pos (t + k) d = X.pos t d := by
  intro k
  induction k with
  | zero => intro _ _; rfl
  | succ k ih =>
    intro d hd
    rw [← Nat.add_assoc, X.suit]
    have hp := X.permise (t + k)
    rcases deplacer_ou E _ _ d with h1 | h1
    · rw [h1, ih d hd]
    · rw [h1]
      rcases (hp d).1 with hs | hpas
      · rw [hs, ih d hd]
      · -- le drone a avancé : son pas doit éviter les positions du groupe
        by_cases heq : X.prop (t + k) d = X.pos (t + k) d
        · rw [heq, ih d hd]
        · exfalso
          rw [ih d hd] at hpas heq
          rcases hS d hd with harr | hbloc
          · exact heq (by rw [← ih d hd] at harr ⊢; exact (hp d).2 harr)
          · obtain ⟨d', hd', hne, hc⟩ := hbloc _ hpas heq
            have hav : Avance E (X.pos (t + k)) (X.prop (t + k)) d := by
              apply Classical.byContradiction
              intro hna
              have : deplacer E (X.pos (t + k)) (X.prop (t + k)) d = X.pos (t + k) d := by
                unfold deplacer; simp [hna]
              rw [this, ih d hd] at h1
              exact heq h1.symm
            rw [← ih d' hd'] at hc
            exact hav.1 d' hne hc

/-- **D4 (conséquence)** : un drone d'un groupe interbloqué qui n'est pas sur son but n'y
arrivera jamais. -/
theorem jamais_arrive (X : Execution E) (S : E.Drone → Prop) (t : Nat)
    (hS : Interbloque E (X.pos t) S) (d : E.Drone) (hd : S d) (hb : X.pos t d ≠ E.but d) :
    ∀ n, t ≤ n → X.pos n d ≠ E.but d := by
  intro n hn
  have hn' : n = t + (n - t) := by omega
  rw [hn', interblocage E X S t hS _ d hd]
  exact hb

/-! ## D5 : des buts occupés qui coupent le chemin -/

/-- Points que l'on peut atteindre depuis `p` sans jamais entrer en conflit avec le but d'un
drone de `A`. -/
inductive Accessible (A : E.Drone → Prop) (p : R.Point) : R.Point → Prop
  | ici : Accessible A p p
  | pas {q r} : Accessible A p q → R.pas q r → (∀ a, A a → ¬ R.conflit r (E.but a)) →
      Accessible A p r

/-- **D5** : si les drones de `A` sont arrivés au pas `t`, un drone hors de `A` reste pour
toujours dans les points accessibles sans croiser leurs buts. S'il ne peut pas atteindre son
but ainsi, il n'arrive jamais. -/
theorem hors_d_atteinte (X : Execution E) (h0 : SansConflit E (X.pos 0)) (A : E.Drone → Prop)
    (t : Nat) (hA : ∀ a, A a → X.pos t a = E.but a) (d : E.Drone) (hd : ¬ A d) :
    (∀ k, Accessible E A (X.pos t d) (X.pos (t + k) d)) ∧
    (¬ Accessible E A (X.pos t d) (E.but d) → ∀ n, t ≤ n → X.pos n d ≠ E.but d) := by
  have inv : ∀ k, Accessible E A (X.pos t d) (X.pos (t + k) d) := by
    intro k
    induction k with
    | zero => exact Accessible.ici
    | succ k ih =>
      rw [← Nat.add_assoc, X.suit]
      have hp := X.permise (t + k)
      unfold deplacer
      by_cases hav : Avance E (X.pos (t + k)) (X.prop (t + k)) d
      · simp only [hav, ite_true]
        rcases (hp d).1 with hs | hpas
        · rw [hs]; exact ih
        · refine Accessible.pas ih hpas (fun a ha hc => ?_)
          have hne : a ≠ d := fun he => hd (he ▸ ha)
          have harr := (but_occupe E X h0 a t (hA a ha) (t + k) (by omega)).1
          rw [← harr] at hc
          exact hav.1 a hne hc
      · simp only [hav, ite_false]
        exact ih
  refine ⟨inv, fun hna n hn heq => hna ?_⟩
  have hn' : n = t + (n - t) := by omega
  rw [← heq, hn']
  exact inv _

/-! ## D6 : mouvements simultanés

La règle de D1 interdit d'entrer dans un point en conflit avec la position actuelle d'un
autre drone, même si ce drone s'en va pendant le même pas. Pour qu'un drone puisse céder le
passage pendant que le plus critique avance, on raisonne sur l'ensemble des drones qui
bougent, comme la règle avec suivi de l'entrepôt (W5). -/

/-- Un ensemble `B` de drones qui bougent ensemble est **valide** si le point visé par chaque
drone de `B` n'est en conflit ni avec le point visé par un autre drone de `B`, ni avec la
position d'un drone qui reste. -/
def EnsembleValide (pos prop : E.Drone → R.Point) (B : E.Drone → Prop) : Prop :=
  ∀ d, B d → ∀ d', d' ≠ d →
    (B d' → ¬ R.conflit (prop d) (prop d')) ∧ (¬ B d' → ¬ R.conflit (prop d) (pos d'))

open Classical in
/-- Les drones de `B` vont au point visé, les autres restent. -/
noncomputable def bouger (pos prop : E.Drone → R.Point) (B : E.Drone → Prop) :
    E.Drone → R.Point :=
  fun d => if B d then prop d else pos d

/-- **D6** : un ensemble valide ne crée aucun conflit. -/
theorem surete_ensemble (pos prop : E.Drone → R.Point) (B : E.Drone → Prop)
    (h : SansConflit E pos) (hv : EnsembleValide E pos prop B) :
    SansConflit E (bouger E pos prop B) := by
  intro d d' hne hc
  unfold bouger at hc
  by_cases hd : B d <;> by_cases hd' : B d'
  · simp only [hd, hd', ite_true] at hc
    exact ((hv d hd d' (Ne.symm hne)).1 hd') hc
  · simp only [hd, hd', ite_true, ite_false] at hc
    exact ((hv d hd d' (Ne.symm hne)).2 hd') hc
  · simp only [hd, hd', ite_true, ite_false] at hc
    exact ((hv d' hd' d hne).2 hd) (R.symm _ _ hc)
  · simp only [hd, hd', ite_false] at hc
    exact h d d' hne hc

/-- **D6 (extension)** : les drones que la règle de réservation fait avancer forment un
ensemble valide, et `deplacer` est le cas particulier de `bouger`. -/
theorem reservation_valide (pos prop : E.Drone → R.Point) :
    EnsembleValide E pos prop (Avance E pos prop) ∧
    bouger E pos prop (Avance E pos prop) = deplacer E pos prop := by
  refine ⟨fun d hd d' hne => ⟨fun hd' hc => ?_, fun _ hc => hd.1 d' hne hc⟩, rfl⟩
  have h1 := hd.2 d' hne hc
  have h2 := hd'.2 d (Ne.symm hne) (R.symm _ _ hc)
  omega

/-! ## D7 : la criticité d'un drone, et la règle d'aide

La criticité d'un drone est ce qui lui reste à parcourir, en pas, nulle exactement sur son
but. Comme tous les drones partent ensemble, le plus éloigné de son but est aussi celui dont
l'arrivée prévue est la plus tardive, donc le plus menacé par la limite de 100 pas.

Elle ne baisse que si le drone avance. Elle monte si le drone fait un détour pour céder le
passage, ou si le but d'un autre drone qui s'engage vers lui (il ne repartira plus, D3) lui
barre la route. Elle est donnée ici comme une fonction quelconque `reste` de l'état, nulle
exactement sur le but. Le calcul (plus court chemin qui évite les buts des drones engagés)
est fait en Python et n'est pas démontré.

Chaque drone vérifie localement, pendant un pas, que toute hausse de criticité qu'il subit
reste sous la criticité d'un drone qui progresse pendant ce pas : celui qu'il aide. D7 montre
que cela suffit pour la règle globale de `Criticite` : le plus critique des drones qui
progressent est aidé, et personne ne devient aussi critique que lui. -/

section Aide

variable (reste : (E.Drone → R.Point) → E.Drone → Nat)

/-- Le drone `p` progresse pendant le pas `x → y`. -/
def Progresse (x y : E.Drone → R.Point) (p : E.Drone) : Prop := reste y p < reste x p

/-- **Vérifications locales** d'un pas : au moins un drone progresse, et tout drone dont la
criticité monte reste moins critique qu'un drone qui progresse pendant ce pas. -/
def AideLocale (x y : E.Drone → R.Point) : Prop :=
  (∃ p, Progresse E reste x y p) ∧
  ∀ b, reste x b < reste y b → ∃ p, Progresse E reste x y p ∧ reste y b < reste x p

/-- **D7** : les vérifications locales donnent la règle globale d'aide au plus critique. -/
theorem aide_locale_globale (x y : E.Drone → R.Point) (h : AideLocale E reste x y) :
    ∃ a, reste y a < reste x a ∧ ∀ b, reste y b ≤ reste x b ∨ reste y b < reste x a := by
  obtain ⟨⟨p, hp⟩, hb⟩ := h
  obtain ⟨a, _, ha, hmax⟩ :=
    existe_max_sous E.drones (Progresse E reste x y) (reste x) ⟨p, E.complet p, hp⟩
  refine ⟨a, ha, fun b => ?_⟩
  by_cases hinc : reste x b < reste y b
  · obtain ⟨q, hq, hlt⟩ := hb b hinc
    have := hmax q (E.complet q) hq
    exact Or.inr (by omega)
  · exact Or.inl (by omega)

/-- Environnement : la fonction est adéquate quand tous les drones sont arrivés. -/
def envD : Environnement where
  Fonction := Prop
  adequat  := fun p => p

/-- Un pas de réparation : des propositions permises, un ensemble valide qui bouge, et les
vérifications locales. -/
def Reparation (x y : E.Drone → R.Point) : Prop :=
  ∃ prop B, Permise E x prop ∧ EnsembleValide E x prop B ∧ y = bouger E x prop B ∧
    AideLocale E reste x y

/-- La dynamique des drones : un drone est en situation non coopérative tant qu'il n'est pas
sur son but. -/
def dynD : Dynamique envD where
  Agent       := E.Drone
  Signal      := Unit
  Local       := R.Point
  percoit     := fun _ _ _ => True
  comprend    := fun _ _ _ => True
  conclut     := fun _ _ _ => True
  actionUtile := fun x d _ => x d = E.but d
  fonction    := fun x => ∀ d, x d = E.but d
  pas         := Reparation E reste

variable (hr : ∀ x d, reste x d = 0 ↔ x d = E.but d)

/-- La criticité des drones, au sens de `Criticite`. -/
def critD : Dynamique.Criticite (dynD E reste) where
  cr      := reste
  agents  := E.drones
  complet := E.complet
  nul_ssi_coop := by
    intro x d
    constructor
    · intro h s hs
      rcases hs.2 with h1 | h1 | h1
      · exact h1 trivial
      · exact h1 trivial
      · exact h1 ((hr x d).mp h)
    · intro h
      apply (hr x d).mpr
      exact Classical.byContradiction fun hn => h () ⟨trivial, Or.inr (Or.inr hn)⟩

/-- **D7 (règle)** : tout pas de réparation respecte la règle d'aide au plus critique. -/
theorem aide_critique : (critD E reste hr).AideCritique := by
  intro x y ⟨_, _, _, _, _, hl⟩
  exact aide_locale_globale E reste x y hl

/-- **D7 (sûreté)** : un pas de réparation ne crée aucun conflit. -/
theorem reparation_sure (x y : E.Drone → R.Point) (h : SansConflit E x)
    (hp : Reparation E reste x y) : SansConflit E y := by
  obtain ⟨prop, B, _, hv, hy, _⟩ := hp
  rw [hy]
  exact surete_ensemble E x prop B h hv

include hr in
/-- **D7 (terminaison)** : il n'existe pas de suite infinie de pas de réparation. Le
potentiel de `Criticite` baisse à chaque pas. -/
theorem reparations_finies : ¬ (dynD E reste).ExecutionInfinie :=
  (dynD E reste).terminaison (critD E reste hr).potentiel
    ((critD E reste hr).potentiel_decroit (aide_critique E reste hr))

include hr in
/-- **D7 (convergence, sous condition)** : si un pas de réparation est possible tant qu'un
drone n'est pas arrivé (progrès), tous les drones arrivent. Le progrès n'est pas démontré :
D4 et D5 montrent des états où il manque. -/
theorem convergence_si_progres (hp : (dynD E reste).Progres) (x : E.Drone → R.Point) :
    ∃ y, (dynD E reste).Atteint x y ∧ ∀ d, y d = E.but d := by
  obtain ⟨y, hy, hc⟩ := (critD E reste hr).convergence hp (aide_critique E reste hr) x
  exact ⟨y, hy, fun d => (hr y d).mp (hc d)⟩

/-- **D7 (jamais coupé)** : si une criticité `K` signale un drone coupé de son but, et
qu'aucun drone ne l'est, aucun pas de réparation n'en coupe un. La situation de D5 ne se
produit donc pas : aucun drone ne s'engage vers un but qui couperait la route d'un autre. -/
theorem jamais_coupe (K : Nat) (x y : E.Drone → R.Point) (hx : ∀ b, reste x b < K)
    (hp : Reparation E reste x y) : ∀ b, reste y b < K := by
  obtain ⟨_, _, _, _, _, hl⟩ := hp
  obtain ⟨a, _, ha⟩ := aide_locale_globale E reste x y hl
  intro b
  have := hx a
  have := hx b
  rcases ha b with h | h <;> omega

end Aide

/-! ## D8 : le plus critique pousse (forme de l'entrepôt, W6)

Ici, la coopération prend la forme de l'entrepôt et de la brigade. Le drone le plus critique
est servi jusqu'au bout : à chaque pas, il avance d'un point sur un plus court chemin, et les
drones qui le gênent s'écartent pendant le même pas (un ensemble valide, D6). Les autres ne
sont pas contraints par une règle de criticité : ils cèdent. C'est la poussée de W6, avec le
conflit à la place de l'égalité.

L'existence d'une poussée à chaque pas est une **hypothèse**. Brigade (`peut_pousser`) la
démontre dans une salle sans coupure où l'on peut faire demi-tour. Sur une arête, un drone ne
peut pas faire demi-tour, et ce résultat ne s'applique pas. L'hypothèse est vérifiée à chaque
pas dans l'environnement (`scripts/drp/politique.py`). -/

/-- Une exécution où le drone `p` est poussé jusqu'à son but : `dist` est sa distance au but
(nulle seulement au but), et à chaque pas où il n'est pas arrivé, un ensemble valide le fait
avancer d'un point. -/
structure PousseeCritique (pos : Nat → E.Drone → R.Point) (p : E.Drone)
    (dist : R.Point → Nat) : Prop where
  zero  : ∀ c, dist c = 0 → c = E.but p
  saine : SansConflit E (pos 0)
  pas   : ∀ n, pos n p ≠ E.but p → ∃ prop B,
            EnsembleValide E (pos n) prop B ∧ B p ∧ dist (prop p) + 1 = dist (pos n p) ∧
            pos (n + 1) = bouger E (pos n) prop B

/-- **D8 (vivacité du plus critique)** : le drone poussé atteint son but en au plus `dist`
pas, sans aucun conflit jusque-là. -/
theorem vivacite_plus_critique (pos : Nat → E.Drone → R.Point) (p : E.Drone)
    (dist : R.Point → Nat) (P : PousseeCritique E pos p dist) :
    ∃ n, n ≤ dist (pos 0 p) ∧ pos n p = E.but p ∧ ∀ k, k ≤ n → SansConflit E (pos k) := by
  have key : ∀ n, (∀ k, k < n → pos k p ≠ E.but p) →
      dist (pos n p) + n = dist (pos 0 p) ∧ SansConflit E (pos n) := by
    intro n
    induction n with
    | zero => intro _; exact ⟨by omega, P.saine⟩
    | succ n ih =>
      intro hk
      obtain ⟨h1, h2⟩ := ih (fun k hk' => hk k (by omega))
      obtain ⟨prop, B, hv, hp, hd, hstep⟩ := P.pas n (hk n (by omega))
      rw [hstep]
      refine ⟨?_, surete_ensemble E _ prop B h2 hv⟩
      have : bouger E (pos n) prop B p = prop p := by unfold bouger; simp [hp]
      rw [this]
      omega
  have reach : ∃ n, n ≤ dist (pos 0 p) ∧ pos n p = E.but p := by
    apply Classical.byContradiction
    intro hno
    have hall : ∀ k, k ≤ dist (pos 0 p) → pos k p ≠ E.but p :=
      fun k hk heq => hno ⟨k, hk, heq⟩
    have := (key (dist (pos 0 p)) (fun k hk => hall k (by omega))).1
    have h0 : dist (pos (dist (pos 0 p)) p) = 0 := by omega
    exact hall _ (Nat.le_refl _) (P.zero _ h0)
  obtain ⟨n, hn, harr, hmin⟩ :=
    Entrepot.premier_instant (fun k => pos k p = E.but p) _ reach
  exact ⟨n, hn, harr, fun k hk => (key k (fun j hj => hmin j (by omega))).2⟩

/-- **D8 (service en série)** : si les drones sont servis l'un après l'autre et que chaque
service dure au plus `L` pas, le `k`-ième drone servi est arrivé au plus tard au pas
`k × L`. Avec la limite de 100 pas, cette borne seule est faible : ce sont les mouvements des
drones non servis, pendant les services, qui font le coût. -/
theorem service_en_serie (L : Nat) (fin : Nat → Nat) (h0 : fin 0 ≤ L)
    (h : ∀ k, fin (k + 1) ≤ fin k + L) : ∀ k, fin k ≤ (k + 1) * L := by
  intro k
  induction k with
  | zero => simpa using h0
  | succ k ih =>
    have := h k
    rw [Nat.succ_mul]
    omega

/-! ## D9 : un ordre des arrivées qui ne coupe personne

D5 montre le piège : un drone arrivé occupe son but pour toujours, et peut couper un autre
drone de son but. D8 ne dit pas dans quel ordre servir. Ici, l'ordre des arrivées devient une
criticité : un rang `o`, sans ex aequo. L'ordre est **sûr** pour des positions `x` si chaque
drone non arrivé peut atteindre son but sans croiser les buts des drones de rang inférieur,
c'est-à-dire de ceux qui arriveront avant lui.

* `jamais_coupe_en_ordre` : si l'ordre est sûr et que les drones arrivés sont tous de rang
  inférieur aux drones restants, aucun drone restant n'est dans la situation de D5.
* `arrivees_en_ordre_pas` : cette seconde condition se maintient d'un pas à l'autre si un
  drone n'arrive qu'après tous ceux de rang inférieur.
* `sans_ordre_sur` : si le but de chacun de deux drones coupe l'autre, aucun ordre n'est sûr.
  Le problème est alors perdu pour l'un des deux, quelle que soit la règle (avec D5).

Non couvert : que l'ordre reste sûr quand les drones bougent. C'est une condition sur chaque
pas, vérifiée en Python, comme la poussée de D8. -/

section Ordre

variable (o : E.Drone → Nat)

/-- Moins de buts interdits, plus de points accessibles. -/
theorem accessible_mono {A A' : E.Drone → Prop} (h : ∀ a, A a → A' a) {p q : R.Point}
    (hq : Accessible E A' p q) : Accessible E A p q := by
  induction hq with
  | ici => exact Accessible.ici
  | pas _ hpas hc ih => exact Accessible.pas ih hpas (fun a ha => hc a (h a ha))

/-- L'ordre `o` est sûr pour les positions `x`. -/
def OrdreSur (x : E.Drone → R.Point) : Prop :=
  ∀ d, x d ≠ E.but d → Accessible E (fun a => o a < o d) (x d) (E.but d)

/-- Les drones arrivés précèdent tous les drones restants. -/
def ArriveesEnOrdre (x : E.Drone → R.Point) : Prop :=
  ∀ a d, x a = E.but a → x d ≠ E.but d → o a < o d

/-- **D9** : avec un ordre sûr et des arrivées dans l'ordre, chaque drone restant peut
atteindre son but sans croiser le but d'un drone arrivé : le piège de D5 n'est pas tendu. -/
theorem jamais_coupe_en_ordre (x : E.Drone → R.Point) (hs : OrdreSur E o x)
    (ho : ArriveesEnOrdre E o x) (d : E.Drone) (hd : x d ≠ E.but d) :
    Accessible E (fun a => x a = E.but a) (x d) (E.but d) :=
  accessible_mono E (fun a ha => ho a d ha hd) (hs d hd)

/-- **D9 (maintien)** : si les drones arrivés ne bougent plus et qu'un drone n'arrive
qu'une fois arrivés tous ceux de rang inférieur, les arrivées restent dans l'ordre. -/
theorem arrivees_en_ordre_pas (hinj : ∀ a b, o a = o b → a = b) (x y : E.Drone → R.Point)
    (ho : ArriveesEnOrdre E o x) (hfige : ∀ a, x a = E.but a → y a = E.but a)
    (harr : ∀ d, y d = E.but d → x d ≠ E.but d → ∀ a, o a < o d → x a = E.but a) :
    ArriveesEnOrdre E o y := by
  intro a d hya hyd
  have hxd : x d ≠ E.but d := fun h => hyd (hfige d h)
  by_cases hxa : x a = E.but a
  · exact ho a d hxa hxd
  · rcases Nat.lt_or_ge (o a) (o d) with h | h
    · exact h
    · rcases Nat.lt_or_eq_of_le h with h' | h'
      · exact absurd (harr a hya hxa d h') hxd
      · have := hinj d a h'
        subst this
        exact absurd hya hyd

/-- **D9 (échange)** : si le but de `b` coupe `a` de son but et que le but de `a` coupe `b`
du sien, aucun ordre n'est sûr. -/
theorem sans_ordre_sur (hinj : ∀ a b, o a = o b → a = b) (x : E.Drone → R.Point)
    (a b : E.Drone) (hab : a ≠ b) (ha : x a ≠ E.but a) (hb : x b ≠ E.but b)
    (hca : ¬ Accessible E (fun c => c = b) (x a) (E.but a))
    (hcb : ¬ Accessible E (fun c => c = a) (x b) (E.but b)) : ¬ OrdreSur E o x := by
  intro hs
  rcases Nat.lt_or_ge (o a) (o b) with h | h
  · exact hcb (accessible_mono E (fun c hc => by subst hc; exact h) (hs b hb))
  · rcases Nat.lt_or_eq_of_le h with h' | h'
    · exact hca (accessible_mono E (fun c hc => by subst hc; exact h') (hs a ha))
    · exact hab (hinj b a h').symm

/-- L'ordre `o` est sûr pour les drones de `V` (ceux qui peuvent encore arriver). -/
def OrdreSurPour (V : E.Drone → Prop) (x : E.Drone → R.Point) : Prop :=
  ∀ d, V d → x d ≠ E.but d → Accessible E (fun a => o a < o d) (x d) (E.but d)

/-- **D9 (restreint)** : il suffit que l'ordre soit sûr pour les drones de `V`, et que les
arrivés précèdent ceux de `V`, pour qu'aucun drone de `V` ne soit coupé. Les drones hors de
`V` n'imposent rien : ni accès à leur but, ni rang. C'est ce qui permet d'écarter un drone qui
ne peut plus arriver à temps (la limite de temps elle-même n'est pas ici). -/
theorem jamais_coupe_pour (V : E.Drone → Prop) (x : E.Drone → R.Point)
    (hs : OrdreSurPour E o V x)
    (ho : ∀ a d, V d → x a = E.but a → x d ≠ E.but d → o a < o d)
    (d : E.Drone) (hv : V d) (hd : x d ≠ E.but d) :
    Accessible E (fun a => x a = E.but a) (x d) (E.but d) :=
  accessible_mono E (fun a ha => ho a d hv ha hd) (hs d hv hd)

end Ordre

/-! ## D10 : une seule criticité, le rang dans l'ordre sûr

Tous les drones suivent la même règle, servi ou non. La criticité d'un drone est son rang
`o` dans un ordre sûr (D9) : plus il doit arriver tôt, plus il est critique.

* Chaque drone **propose** un pas qui garde son propre accès à son but en évitant les buts
  des drones qui le précèdent (`ProposeSurPour`), et ne propose d'entrer sur son but que si
  tous ceux qui le précèdent sont arrivés (`ArriveeEnOrdre`).
* Les conflits entre propositions se règlent par la règle de D1, avec un rang de priorité
  qui suit la criticité (`RangSelon`).

Résultats :
* `ordre_local` : l'ordre sûr ne porte, pour chaque drone, que sur sa propre position. Des
  propositions sûres chacune donnent un ordre sûr, quel que soit l'arbitrage : chaque drone
  le vérifie seul, avec son but et ceux des drones qui le précèdent.
* `arrivees_locales` : des arrivées proposées dans l'ordre restent dans l'ordre.
* `plus_critique_avance` : le plus critique avance dès que son point visé est libre : il gagne
  tous les conflits. C'est la règle « aider le plus critique » de `Criticite`.
* `une_seule_criticite` : la règle complète garde, d'un pas à l'autre, l'absence de conflit,
  l'ordre sûr, les arrivées dans l'ordre, et aucun drone qui peut encore arriver n'est coupé.

Non couvert : que le plus critique trouve toujours son point libre (il peut attendre derrière
un drone qui ne peut pas bouger : D4), donc le progrès ; la poussée de D8 reste le moyen de le
faire avancer. Le calcul de l'ordre et la limite de 100 pas (qui définit `V`). -/

section UneCriticite

variable (o : E.Drone → Nat)

/-- Chaque proposition de mouvement d'un drone de `V` garde son accès à son but en évitant
les buts des drones qui le précèdent. -/
def ProposeSurPour (V : E.Drone → Prop) (x prop : E.Drone → R.Point) : Prop :=
  ∀ d, V d → prop d ≠ x d → prop d ≠ E.but d →
    Accessible E (fun a => o a < o d) (prop d) (E.but d)

/-- Un drone ne propose d'entrer sur son but que si tous ceux qui le précèdent sont arrivés. -/
def ArriveeEnOrdre (x prop : E.Drone → R.Point) : Prop :=
  ∀ d, prop d = E.but d → x d ≠ E.but d → ∀ a, o a < o d → x a = E.but a

/-- Le rang de priorité de D1 suit la criticité : plus critique, plus prioritaire. -/
def RangSelon : Prop := ∀ a b, o a < o b → E.rang b < E.rang a

/-- **D10 (localité)** : des propositions sûres chacune pour l'ordre donnent des positions
où l'ordre est sûr, quel que soit le choix de ceux qui bougent. -/
theorem ordre_local (V : E.Drone → Prop) (x y prop : E.Drone → R.Point)
    (hs : OrdreSurPour E o V x) (hp : ProposeSurPour E o V x prop)
    (hy : ∀ d, y d = x d ∨ y d = prop d) : OrdreSurPour E o V y := by
  intro d hv hd
  rcases hy d with h | h
  · rw [h] at hd ⊢
    exact hs d hv hd
  · by_cases hm : prop d = x d
    · rw [h, hm] at hd ⊢
      exact hs d hv hd
    · rw [h] at hd ⊢
      exact hp d hv hm hd

/-- **D10 (arrivées)** : des arrivées proposées dans l'ordre restent dans l'ordre, quel que
soit le choix de ceux qui bougent. -/
theorem arrivees_locales (hinj : ∀ a b, o a = o b → a = b) (x y prop : E.Drone → R.Point)
    (ho : ArriveesEnOrdre E o x) (hperm : Permise E x prop) (ha : ArriveeEnOrdre E o x prop)
    (hy : ∀ d, y d = x d ∨ y d = prop d) : ArriveesEnOrdre E o y := by
  refine arrivees_en_ordre_pas E o hinj x y ho (fun a hxa => ?_) (fun d hyd hxd => ?_)
  · rcases hy a with h | h
    · rw [h]; exact hxa
    · rw [h, (hperm a).2 hxa]; exact hxa
  · rcases hy d with h | h
    · exact absurd (h ▸ hyd) hxd
    · exact ha d (h ▸ hyd) hxd

/-- **D10 (aide au plus critique)** : avec un rang qui suit la criticité, le plus critique
avance dès que son point visé n'est en conflit avec la position d'aucun autre drone. -/
theorem plus_critique_avance (hr : RangSelon E o) (x prop : E.Drone → R.Point) (d : E.Drone)
    (hmin : ∀ d', d' ≠ d → o d < o d')
    (hlibre : ∀ d', d' ≠ d → ¬ R.conflit (prop d) (x d')) :
    deplacer E x prop d = prop d := by
  have hav : Avance E x prop d := ⟨hlibre, fun d' hne _ => hr d d' (hmin d' hne)⟩
  unfold deplacer
  simp [hav]

/-- **D10 (la règle complète)** : partant de positions sans conflit, avec un ordre sûr pour
les drones de `V` et des arrivées dans l'ordre, un pas de la règle (propositions permises et
sûres pour l'ordre, arrivées dans l'ordre, arbitrage de D1) garde ces trois propriétés, et
aucun drone de `V` n'est coupé de son but. -/
theorem une_seule_criticite (hinj : ∀ a b, o a = o b → a = b) (V : E.Drone → Prop)
    (x prop : E.Drone → R.Point) (h0 : SansConflit E x) (hs : OrdreSurPour E o V x)
    (ho : ArriveesEnOrdre E o x) (hperm : Permise E x prop)
    (hp : ProposeSurPour E o V x prop) (ha : ArriveeEnOrdre E o x prop) :
    SansConflit E (deplacer E x prop) ∧ OrdreSurPour E o V (deplacer E x prop) ∧
    ArriveesEnOrdre E o (deplacer E x prop) ∧
    ∀ d, V d → deplacer E x prop d ≠ E.but d →
      Accessible E (fun a => deplacer E x prop a = E.but a) (deplacer E x prop d) (E.but d) := by
  have hy := deplacer_ou E x prop
  have hs' := ordre_local E o V x _ prop hs hp hy
  have ho' := arrivees_locales E o hinj x _ prop ho hperm ha hy
  refine ⟨surete E x prop h0, hs', ho', fun d hv hd => ?_⟩
  exact jamais_coupe_pour E o V _ hs' (fun a d' _ h1 h2 => ho' a d' h1 h2) d hv hd

end UneCriticite

/-! ## D11 : traverser un but avant son propriétaire

D9 demande à chaque drone d'éviter, dès maintenant, les buts de tous ceux qui le précèdent.
C'est plus que nécessaire : un but ne coupe un chemin qu'une fois occupé (D5). Ici, un drone
peut traverser le but d'un autre tant que celui-ci n'y arrive pas.

* **Invariant** (`SansPiege`) : chaque drone de `V` peut atteindre son but sans croiser le
  but d'un drone arrivé. La situation de D5 n'arrive donc pas.
* **Règle d'un pas** (`PasSansPiege`) : chaque drone de `V` vérifie, depuis sa position et
  depuis son point visé, qu'il atteint encore son but en évitant les buts des drones arrivés
  et de ceux qui **annoncent leur arrivée** à ce pas. Une arrivée qui couperait un drone est
  donc refusée par celui-ci (situation non coopérative), et attend.

Résultats :
* `garde_sans_piege` : la règle garde l'invariant, quel que soit le choix de ceux qui bougent.
* `d10_suffit` : les propositions de D10 (ordre sûr, arrivées dans l'ordre) vérifient la
  règle. D9 et D10 en sont un cas particulier, plus prudent : ils anticipent les arrivées
  futures, celle-ci ne regarde que les arrivées annoncées.

Non couvert : qui doit céder quand une arrivée est refusée (le progrès). -/

section Traverser

variable (V : E.Drone → Prop)

/-- Aucun drone de `V` n'est coupé de son but par un but occupé. -/
def SansPiege (x : E.Drone → R.Point) : Prop :=
  ∀ d, V d → x d ≠ E.but d → Accessible E (fun a => x a = E.but a) (x d) (E.but d)

/-- Les drones arrivés, ou qui annoncent leur arrivée à ce pas. -/
def Arrivants (x prop : E.Drone → R.Point) (a : E.Drone) : Prop :=
  x a = E.but a ∨ prop a = E.but a

/-- La règle d'un pas : depuis sa position comme depuis son point visé, chaque drone de `V`
atteint son but sans croiser le but d'un autre drone arrivé ou arrivant. -/
def PasSansPiege (x prop : E.Drone → R.Point) : Prop :=
  ∀ d, V d → ∀ p, (p = x d ∨ p = prop d) → p ≠ E.but d →
    Accessible E (fun a => a ≠ d ∧ Arrivants E x prop a) p (E.but d)

/-- **D11** : la règle d'un pas garde l'invariant, quel que soit le choix de ceux qui
bougent parmi les propositions. -/
theorem garde_sans_piege (x y prop : E.Drone → R.Point)
    (hp : PasSansPiege E V x prop) (hy : ∀ d, y d = x d ∨ y d = prop d) :
    SansPiege E V y := by
  intro d hv hd
  have hacc := hp d hv (y d) (hy d) hd
  refine accessible_mono E (fun a ha => ⟨fun he => hd (he ▸ ha), ?_⟩) hacc
  rcases hy a with h | h
  · exact Or.inl (h ▸ ha)
  · exact Or.inr (h ▸ ha)

/-- **D11 (cas particulier)** : avec un ordre sûr et des arrivées dans l'ordre, les
propositions de D10 vérifient la règle d'un pas. -/
theorem d10_suffit (o : E.Drone → Nat) (hinj : ∀ a b, o a = o b → a = b)
    (x prop : E.Drone → R.Point) (hperm : Permise E x prop)
    (hs : OrdreSurPour E o V x) (ho : ArriveesEnOrdre E o x)
    (hp : ProposeSurPour E o V x prop) (ha : ArriveeEnOrdre E o x prop) :
    PasSansPiege E V x prop := by
  -- tout arrivant autre que `d` précède `d`, si `d` n'est pas arrivé
  have prec : ∀ d, x d ≠ E.but d → ∀ a, a ≠ d ∧ Arrivants E x prop a → o a < o d := by
    intro d hxd a ⟨hne, har⟩
    by_cases hxa : x a = E.but a
    · exact ho a d hxa hxd
    · have hpa : prop a = E.but a := har.resolve_left hxa
      rcases Nat.lt_or_ge (o a) (o d) with h | h
      · exact h
      · rcases Nat.lt_or_eq_of_le h with h' | h'
        · exact absurd (ha a hpa hxa d h') hxd
        · exact absurd (hinj a d h'.symm) hne
  intro d hv p hpd hp_ne
  have hxd : x d ≠ E.but d := by
    intro hx
    rcases hpd with h | h
    · exact hp_ne (h ▸ hx)
    · exact hp_ne (h ▸ ((hperm d).2 hx) ▸ hx)
  have base : Accessible E (fun a => o a < o d) p (E.but d) := by
    rcases hpd with h | h
    · rw [h]; exact hs d hv hxd
    · by_cases hm : prop d = x d
      · rw [h, hm]; exact hs d hv hxd
      · rw [h]; exact hp d hv hm (h ▸ hp_ne)
  exact accessible_mono E (prec d hxd) base

end Traverser

/-! ## D12 : progrès, dégager la chaîne du plus critique

D8 suppose qu'à chaque pas une poussée fait avancer le servi. Quand elle manque, on suit la
gêne : un drone `d` non arrivé est **gêné** par `e` si l'un des pas possibles de `d` mène à
un point en conflit avec la position de `e`. Un groupe `S` est **fermé pour la gêne** s'il
contient tous les drones qui gênent l'un de ses membres non arrivés : la chaîne de gêne du
servi est le plus petit groupe fermé qui le contient.

* `degager` : un groupe fermé pour la gêne est interbloqué (D4), ou l'un de ses membres non
  arrivés peut faire un pas vers un point en conflit avec la position d'**aucun** autre drone.
* `seul_avance` : ce drone peut alors avancer seul ; c'est un ensemble valide (D6), sûr.
* `degager_ou_fige` : pour la chaîne de gêne du servi, c'est une dichotomie. Ou bien un drone
  de la chaîne peut bouger tout de suite, ou bien le servi et toute sa chaîne ne bougeront
  plus jamais, quelle que soit la règle.

Lecture en situations non coopératives : quand le servi ne peut pas avancer, la criticité
passe le long de la chaîne de gêne au drone qui peut bouger (le gêneur hérite de la criticité
de celui qu'il gêne). Ne pas le faire bouger, c'est refuser la seule action utile au plus
critique.

Non couvert : que ces pas finissent par faire avancer le servi (un drone dégagé peut gêner
ailleurs, ou revenir), et qu'ils respectent D11 (un pas libre peut couper un drone : D11 le
refuse alors). -/

section Progres

/-- `e` gêne `d` dans l'état `x` : l'un des pas possibles de `d`, non arrivé, mène à un point
en conflit avec la position de `e`. -/
def Gene (x : E.Drone → R.Point) (d e : E.Drone) : Prop :=
  x d ≠ E.but d ∧ e ≠ d ∧ ∃ q, R.pas (x d) q ∧ q ≠ x d ∧ R.conflit q (x e)

/-- `S` est fermé pour la gêne : tout drone qui gêne un membre de `S` est dans `S`. -/
def FermeGene (x : E.Drone → R.Point) (S : E.Drone → Prop) : Prop :=
  ∀ d e, S d → Gene E x d e → S e

/-- **D12** : un groupe fermé pour la gêne est interbloqué, ou l'un de ses membres non arrivés
a un pas libre, en conflit avec la position d'aucun autre drone. -/
theorem degager (x : E.Drone → R.Point) (S : E.Drone → Prop) (hS : FermeGene E x S)
    (h : ¬ Interbloque E x S) :
    ∃ d q, S d ∧ x d ≠ E.but d ∧ R.pas (x d) q ∧ q ≠ x d ∧
      ∀ e, e ≠ d → ¬ R.conflit q (x e) := by
  apply Classical.byContradiction
  intro hno
  apply h
  intro d hd
  by_cases hb : x d = E.but d
  · exact Or.inl hb
  · refine Or.inr (fun q hq hne => ?_)
    apply Classical.byContradiction
    intro hnone
    apply hno
    refine ⟨d, q, hd, hb, hq, hne, fun e he hc => hnone ⟨e, ?_, he, hc⟩⟩
    exact hS d e hd ⟨hb, he, q, hq, hne, hc⟩

open Classical in
/-- Propositions où seul `d` vise `q`, les autres attendent. -/
noncomputable def seul (x : E.Drone → R.Point) (d : E.Drone) (q : R.Point) :
    E.Drone → R.Point :=
  fun e => if e = d then q else x e

/-- **D12 (un pas libre)** : un drone non arrivé qui a un pas libre peut le faire seul. Les
propositions sont permises, l'ensemble est valide (donc sûr, D6), et il avance. -/
theorem seul_avance (x : E.Drone → R.Point) (d : E.Drone) (q : R.Point)
    (hb : x d ≠ E.but d) (hp : R.pas (x d) q) (hl : ∀ e, e ≠ d → ¬ R.conflit q (x e)) :
    Permise E x (seul E x d q) ∧ EnsembleValide E x (seul E x d q) (· = d) ∧
      bouger E x (seul E x d q) (· = d) d = q := by
  refine ⟨fun e => ?_, fun e he e' hne => ?_, by simp [bouger, seul]⟩
  · by_cases h : e = d
    · subst h
      exact ⟨Or.inr (by simpa [seul] using hp), fun hx => absurd hx hb⟩
    · exact ⟨Or.inl (by simp [seul, h]), fun _ => by simp [seul, h]⟩
  · subst he
    refine ⟨fun h => absurd h hne, fun _ => ?_⟩
    simpa [seul] using hl e' hne

/-- **D12 (dichotomie)** : pour un groupe `S` fermé pour la gêne (la chaîne du servi), ou bien
un de ses membres non arrivés a un pas libre maintenant, ou bien, dans toute exécution qui
part de cet état, aucun membre de `S` ne bouge plus jamais (D4). -/
theorem degager_ou_fige (X : Execution E) (t : Nat) (S : E.Drone → Prop)
    (hS : FermeGene E (X.pos t) S) :
    (∃ d q, S d ∧ X.pos t d ≠ E.but d ∧ R.pas (X.pos t d) q ∧ q ≠ X.pos t d ∧
      ∀ e, e ≠ d → ¬ R.conflit q (X.pos t e)) ∨
    (∀ k d, S d → X.pos (t + k) d = X.pos t d) := by
  by_cases h : Interbloque E (X.pos t) S
  · exact Or.inr (interblocage E X S t h)
  · exact Or.inl (degager E (X.pos t) S hS h)

end Progres

/-! ## D13 : prévenir l'interblocage inévitable

D4 ne voit que l'interblocage présent. Deux drones engagés en sens inverse sur une même arête,
sans demi-tour, ne sont pas encore interbloqués, mais ils le seront. D13 regarde un groupe `S`
de drones et toutes les configurations que ses membres peuvent atteindre en bougeant entre eux
sans conflit, comme si les autres drones n'existaient pas. Les autres ne peuvent que retirer
des pas.

* `execution_valide` : une exécution de la règle de réservation (D1) est une exécution par
  ensembles valides (D6). Tout ce qui suit vaut pour les deux, donc pour la poussée de D8.
* `reste_joignable` : dans toute exécution, la restriction à `S` des positions reste parmi les
  configurations joignables depuis l'état de départ.
* `condamne_jamais` : si aucune configuration joignable ne met le drone `d` sur son but, `d`
  n'arrivera jamais, quelle que soit la règle.
* D4 n'en est pas un cas particulier : sous D6, un groupe interbloqué au sens de D4 peut
  tourner en bloc, chacun prenant la place que l'autre libère pendant le même pas. Le test de
  D13 tient compte de ces rotations.

Lecture en situations non coopératives : un pas après lequel un drone devient **condamné**
est refusé (NCS « pas qui condamne »). Attendre ne condamne personne de nouveau : l'état ne
change pas. Le test est exact pour le groupe choisi et fini (les points sont en nombre fini),
mais il dépend du groupe : un drone qui n'est condamné par aucun petit groupe peut l'être
par un plus grand. -/

section Condamnation

/-- Une exécution par ensembles valides (D6) : à chaque pas, des propositions permises et un
ensemble valide qui bouge. -/
structure ExecutionValide where
  pos   : Nat → E.Drone → R.Point
  suit  : ∀ n, ∃ prop B, Permise E (pos n) prop ∧ EnsembleValide E (pos n) prop B ∧
            pos (n + 1) = bouger E (pos n) prop B

/-- **D13** : une exécution de la règle de réservation est une exécution par ensembles
valides. -/
def execution_valide (X : Execution E) : ExecutionValide E where
  pos  := X.pos
  suit := fun n => ⟨X.prop n, Avance E (X.pos n) (X.prop n), X.permise n,
    (reservation_valide E _ _).1, by rw [X.suit n, (reservation_valide E _ _).2]⟩

variable (S : E.Drone → Prop)

/-- Un pas des seuls membres de `S`, entre eux : chaque membre reste, ou fait un pas permis
vers un point en conflit avec la nouvelle position d'aucun autre membre. -/
def PasDans (y y' : E.Drone → R.Point) : Prop :=
  ∀ d, S d → y' d = y d ∨
    (y d ≠ E.but d ∧ R.pas (y d) (y' d) ∧ ∀ d', S d' → d' ≠ d → ¬ R.conflit (y' d) (y' d'))

/-- Configurations joignables par `S` depuis `x` (seules comptent les positions des membres). -/
inductive Joignable (x : E.Drone → R.Point) : (E.Drone → R.Point) → Prop
  | ici {y} : (∀ d, S d → y d = x d) → Joignable x y
  | pas {y y'} : Joignable x y → PasDans E S y y' → Joignable x y'

/-- **D13** : dans une exécution par ensembles valides, les positions restent joignables par `S`
depuis celles du pas `t`. -/
theorem reste_joignable (X : ExecutionValide E) (t : Nat) :
    ∀ k, Joignable E S (X.pos t) (X.pos (t + k)) := by
  intro k
  induction k with
  | zero => exact Joignable.ici (fun _ _ => rfl)
  | succ k ih =>
    obtain ⟨prop, B, hp, hv, hs⟩ := X.suit (t + k)
    rw [← Nat.add_assoc, hs]
    refine Joignable.pas ih (fun d _ => ?_)
    unfold bouger
    by_cases hb : B d
    · simp only [hb, ite_true]
      rcases (hp d).1 with h | h
      · exact Or.inl h
      · by_cases hg : X.pos (t + k) d = E.but d
        · exact Or.inl ((hp d).2 hg)
        · refine Or.inr ⟨hg, h, fun d' _ hne hc => ?_⟩
          by_cases hb' : B d'
          · simp only [hb', ite_true] at hc
            exact (hv d hb d' hne).1 hb' hc
          · simp only [hb', ite_false] at hc
            exact (hv d hb d' hne).2 hb' hc
    · simp [hb]

/-- **D13 (condamnation)** : si aucune configuration joignable par `S` depuis l'état du pas `t`
ne met `d` sur son but, `d` n'arrive jamais, quelle que soit la règle. -/
theorem condamne_jamais (X : ExecutionValide E) (t : Nat) (d : E.Drone)
    (h : ∀ y, Joignable E S (X.pos t) y → y d ≠ E.but d) :
    ∀ n, t ≤ n → X.pos n d ≠ E.but d := by
  intro n hn
  have hn' : n = t + (n - t) := by omega
  rw [hn']
  exact h _ (reste_joignable E S X t _)

end Condamnation

/-! ## D14 : le pas admissible, toute la théorie en un pas

La politique minimale (`scripts/drp/minimale.py`) sépare deux choses. Les **contraintes**
disent quels pas sont admissibles ; chacune est un théorème. Les **choix** (qui est servi, quel
pas proposer, quel drone pousser) se font par criticité, parmi les pas admissibles ; ils ne
touchent à aucune garantie.

Un pas est admissible s'il est permis, si ceux qui bougent forment un ensemble valide (D6), si
chaque drone de `V` garde l'accès à son but en évitant les buts d'un ensemble `A` qui contient
les arrivants (D11, ici avec un `A` plus large, comme les engagés), et s'il ne condamne aucun
drone de `V` qui ne l'était pas (D13, avec un groupe choisi par drone et par état).

* `pas_admissible` : un pas admissible garde l'absence de conflit et l'absence de piège.
* `attendre_admissible` : attendre est toujours admissible. La politique est donc toujours
  définie : il y a toujours au moins un pas admissible.
* `execution_admissible` : une exécution de pas admissibles est une exécution par ensembles
  valides (D13 s'y applique), sans conflit et sans piège à chaque pas.

Non couvert : le progrès (que les pas choisis amènent les drones à leur but), le choix des
groupes de D13, la limite de 100 pas (qui fixe `V`, D9 restreint). -/

section Admissible

variable (V : E.Drone → Prop)
  (G : (E.Drone → R.Point) → E.Drone → E.Drone → Prop)

/-- `d` est condamné dans l'état `x` pour le groupe `S` (D13). -/
def Condamne (S : E.Drone → Prop) (x : E.Drone → R.Point) (d : E.Drone) : Prop :=
  ∀ z, Joignable E S x z → z d ≠ E.but d

/-- Un pas admissible : propositions `prop`, drones qui bougent `B`, buts à éviter `A`. -/
structure PasAdmissible (x prop : E.Drone → R.Point) (B A : E.Drone → Prop) : Prop where
  permise   : Permise E x prop
  valide    : EnsembleValide E x prop B
  arrivants : ∀ a, Arrivants E x (bouger E x prop B) a → A a
  libre     : ∀ d, V d → ∀ p, (p = x d ∨ p = bouger E x prop B d) → p ≠ E.but d →
                Accessible E (fun a => a ≠ d ∧ A a) p (E.but d)
  condamne  : ∀ d, V d → Condamne E (G (bouger E x prop B) d) (bouger E x prop B) d →
                Condamne E (G x d) x d

/-- **D14** : un pas admissible garde l'absence de conflit (D6) et l'absence de piège (D11). -/
theorem pas_admissible (x prop : E.Drone → R.Point) (B A : E.Drone → Prop)
    (h : SansConflit E x) (hp : PasAdmissible E V G x prop B A) :
    SansConflit E (bouger E x prop B) ∧ SansPiege E V (bouger E x prop B) := by
  refine ⟨surete_ensemble E x prop B h hp.valide, ?_⟩
  apply garde_sans_piege E V x _ (bouger E x prop B) _ (fun _ => Or.inr rfl)
  intro d hv p hpd hne
  exact accessible_mono E (fun a ha => ⟨ha.1, hp.arrivants a ha.2⟩) (hp.libre d hv p hpd hne)

/-- **D14 (attendre)** : dans un état sans piège, attendre est admissible. -/
theorem attendre_admissible (x : E.Drone → R.Point) (hs : SansPiege E V x) :
    PasAdmissible E V G x x (fun _ => False) (fun a => x a = E.but a) := by
  have hb : bouger E x x (fun _ => False) = x := by
    funext d; simp [bouger]
  refine ⟨fun d => ⟨Or.inl rfl, fun _ => rfl⟩, fun _ h => absurd h id, ?_, ?_, ?_⟩
  · rw [hb]; intro a ha; rcases ha with h | h <;> exact h
  · rw [hb]
    intro d hv p hpd hne
    have hp : p = x d := by rcases hpd with h | h <;> exact h
    subst hp
    exact accessible_mono E (fun a ha => ha.2) (hs d hv hne)
  · rw [hb]; exact fun _ _ h => h

/-- Une exécution de pas admissibles. -/
structure ExecutionAdmissible where
  pos   : Nat → E.Drone → R.Point
  prop  : Nat → E.Drone → R.Point
  B     : Nat → E.Drone → Prop
  A     : Nat → E.Drone → Prop
  adm   : ∀ n, PasAdmissible E V G (pos n) (prop n) (B n) (A n)
  suit  : ∀ n, pos (n + 1) = bouger E (pos n) (prop n) (B n)

/-- **D14 (exécution)** : une exécution de pas admissibles, partie sans conflit et sans piège,
le reste à chaque pas ; c'est une exécution par ensembles valides, où D13 s'applique. -/
theorem execution_admissible (X : ExecutionAdmissible E V G)
    (h0 : SansConflit E (X.pos 0) ∧ SansPiege E V (X.pos 0)) :
    (∀ n, SansConflit E (X.pos n) ∧ SansPiege E V (X.pos n)) ∧
    ∃ Y : ExecutionValide E, Y.pos = X.pos := by
  refine ⟨fun n => ?_, ⟨⟨X.pos, fun n => ⟨X.prop n, X.B n, (X.adm n).permise,
    (X.adm n).valide, X.suit n⟩⟩, rfl⟩⟩
  induction n with
  | zero => exact h0
  | succ n ih =>
    rw [X.suit n]
    exact pas_admissible E V G _ _ _ _ ih.1 (X.adm n)

end Admissible

/-! ## D15 : verrous de but, la contrainte stockée chez le propriétaire

D11 demande au drone qui arrive de savoir s'il coupe quelqu'un, n'importe où sur la carte : une
connaissance globale. Ici, la contrainte est **stockée** et **propagée** par les drones.

* Le propriétaire `a` d'un but tient un **registre** : `r a d` dit que `d` est inscrit chez lui,
  c'est-à-dire que `d` compte passer par son but.
* Le dépendant `d` tient une **croyance** : `b d a` dit qu'il a reçu l'accusé d'inscription de
  `a`, et ne s'est pas encore désinscrit.

Deux règles, chacune n'utilisant que ce que l'agent stocke lui-même :

* **dépendre** (`d`) : depuis sa position comme depuis son point visé, `d` atteint son but en
  évitant le but de tout drone chez qui il ne se croit pas inscrit. Il n'a pas besoin de savoir
  qui est arrivé.
* **arriver** (`a`) : `a` n'entre sur son but que si son registre est vide.

Le protocole de messages (inscription, accusé, désinscription, relayés de drone en drone) garde
deux invariants : une croyance est toujours couverte par le registre (`I1`), et un drone arrivé
n'a personne d'inscrit (`I2`).

* `verrous_sans_piege` : avec ces invariants, les deux règles donnent la règle de D11
  (`PasSansPiege`), donc aucun drone n'est coupé après le pas (`garde_sans_piege`).
* `verrous_invariants` : le protocole garde les invariants si le propriétaire ne retire une
  inscription qu'une fois le dépendant désinscrit, si une croyance ne naît que d'une inscription
  stockée, et si un drone arrivé n'inscrit plus personne. Aucune hypothèse de délai : un message
  lent fait attendre, il ne rend rien dangereux.
* `avance_locale` : la règle de réservation (D1) est locale. La décision d'un drone ne dépend
  que des drones dont la position ou le point visé est en conflit avec son propre point visé.

Hypothèse : les buts sont connus de tous (donnés avec la mission, au départ). -/

section Verrous

variable (V : E.Drone → Prop)

/-- Invariants du protocole : `r` est le registre des propriétaires, `b` les croyances des
dépendants, `x` les positions. -/
structure InvVerrous (x : E.Drone → R.Point) (r b : E.Drone → E.Drone → Prop) : Prop where
  couverte : ∀ d a, b d a → r a d
  arrive_vide : ∀ d a, d ≠ a → r a d → x a ≠ E.but a

/-- Règle du dépendant : il évite le but de tout drone chez qui il ne se croit pas inscrit. -/
def Dependre (x y : E.Drone → R.Point) (b : E.Drone → E.Drone → Prop) : Prop :=
  ∀ d, V d → ∀ p, (p = x d ∨ p = y d) → p ≠ E.but d →
    Accessible E (fun a => a ≠ d ∧ ¬ b d a) p (E.but d)

/-- Règle du propriétaire : il n'arrive qu'avec un registre vide. -/
def Arriver (x y : E.Drone → R.Point) (r : E.Drone → E.Drone → Prop) : Prop :=
  ∀ a, y a = E.but a → x a ≠ E.but a → ∀ d, d ≠ a → ¬ r a d

/-- **D15** : les deux règles locales, avec les invariants, donnent la règle de D11. -/
theorem verrous_pas (x y : E.Drone → R.Point) (r b : E.Drone → E.Drone → Prop)
    (hI : InvVerrous E x r b) (hd : Dependre E V x y b) (ha : Arriver E x y r) :
    PasSansPiege E V x y := by
  intro d hv p hp hne
  refine accessible_mono E (fun a ⟨hda, harr⟩ => ⟨hda, fun hb => ?_⟩) (hd d hv p hp hne)
  have hr := hI.couverte d a hb
  have hx := hI.arrive_vide d a (Ne.symm hda) hr
  rcases harr with h | h
  · exact hx h
  · exact ha a h hx d (Ne.symm hda) hr

/-- **D15 (sans piège)** : après un tel pas, aucun drone de `V` n'est coupé de son but. -/
theorem verrous_sans_piege (x y : E.Drone → R.Point) (r b : E.Drone → E.Drone → Prop)
    (hI : InvVerrous E x r b) (hd : Dependre E V x y b) (ha : Arriver E x y r) :
    SansPiege E V y :=
  garde_sans_piege E V x y y (verrous_pas E V x y r b hI hd ha) (fun _ => Or.inr rfl)

/-- Le protocole de messages, vu par ses effets sur ce que chacun stocke. -/
structure Protocole (x y : E.Drone → R.Point) (r r' b b' : E.Drone → E.Drone → Prop) : Prop where
  /-- le propriétaire ne retire une inscription qu'après la désinscription du dépendant -/
  retrait : ∀ d a, r a d → ¬ r' a d → ¬ b' d a
  /-- une croyance ne naît que d'un accusé, envoyé après l'inscription -/
  accuse : ∀ d a, ¬ b d a → b' d a → r a d
  /-- un drone arrivé (ou qui arrive) n'inscrit plus personne -/
  inscrit : ∀ d a, d ≠ a → ¬ r a d → r' a d → y a ≠ E.but a

/-- **D15 (protocole)** : les invariants se maintiennent d'un pas au suivant, quels que soient
les délais des messages. -/
theorem verrous_invariants (x y : E.Drone → R.Point) (r r' b b' : E.Drone → E.Drone → Prop)
    (hI : InvVerrous E x r b) (ha : Arriver E x y r) (hP : Protocole E x y r r' b b') :
    InvVerrous E y r' b' := by
  refine ⟨fun d a hb' => ?_, fun d a hda hr' => ?_⟩
  · have hr : r a d := by
      by_cases hb : b d a
      · exact hI.couverte d a hb
      · exact hP.accuse d a hb hb'
    apply Classical.byContradiction
    intro hn
    exact hP.retrait d a hr hn hb'
  · by_cases hr : r a d
    · intro hy
      exact ha a hy (hI.arrive_vide d a hda hr) d hda hr
    · exact hP.inscrit d a hda hr hr'

/-- **D15 (départ)** : registres et croyances vides vérifient les invariants. -/
theorem verrous_depart (x : E.Drone → R.Point) :
    InvVerrous E x (fun _ _ => False) (fun _ _ => False) :=
  ⟨fun _ _ h => h, fun _ _ _ h => absurd h id⟩

/-- **D15 (localité de D1)** : deux situations qui coïncident sur le point visé par `d` et sur
les drones d'un voisinage `N`, hors duquel personne n'est en conflit avec ce point, donnent la
même décision pour `d`. -/
theorem avance_locale (pos prop pos' prop' : E.Drone → R.Point) (d : E.Drone)
    (N : E.Drone → Prop) (hd : prop d = prop' d)
    (hN : ∀ e, N e → pos e = pos' e ∧ prop e = prop' e)
    (hors : ∀ e, ¬ N e → e ≠ d → ¬ R.conflit (prop d) (pos e) ∧ ¬ R.conflit (prop d) (prop e) ∧
      ¬ R.conflit (prop' d) (pos' e) ∧ ¬ R.conflit (prop' d) (prop' e)) :
    Avance E pos prop d ↔ Avance E pos' prop' d := by
  constructor
  · intro ⟨h1, h2⟩
    refine ⟨fun e he hc => ?_, fun e he hc => ?_⟩
    · by_cases hn : N e
      · rw [← (hN e hn).1, ← hd] at hc; exact h1 e he hc
      · exact (hors e hn he).2.2.1 hc
    · by_cases hn : N e
      · rw [← (hN e hn).2, ← hd] at hc; exact h2 e he hc
      · exact absurd hc (hors e hn he).2.2.2
  · intro ⟨h1, h2⟩
    refine ⟨fun e he hc => ?_, fun e he hc => ?_⟩
    · by_cases hn : N e
      · rw [(hN e hn).1, hd] at hc; exact h1 e he hc
      · exact (hors e hn he).1 hc
    · by_cases hn : N e
      · rw [(hN e hn).2, hd] at hc; exact h2 e he hc
      · exact absurd hc (hors e hn he).2.1


/-! ### D15 au départ : les déclarations

Au départ, personne n'est inscrit : un propriétaire pourrait arriver avant que la demande d'un
drone qu'il coupe lui parvienne. Chaque drone envoie donc au départ à chaque propriétaire une
**déclaration** : il s'inscrit s'il compte passer par son but, sinon il le dit. Il se croit
inscrit dès l'envoi (croyance optimiste). Un propriétaire n'arrive qu'après avoir reçu la
déclaration de tous (`decl a d`). Une demande faite plus tard attend son accusé, comme avant. -/

/-- Invariants avec déclarations : une croyance est couverte par le registre, ou la déclaration
qui la porte n'est pas encore reçue ; un inscrit l'est chez un drone non arrivé ; un drone
arrivé a reçu toutes les déclarations. -/
structure InvDeclare (x : E.Drone → R.Point) (r b decl : E.Drone → E.Drone → Prop) : Prop where
  couverte : ∀ d a, b d a → r a d ∨ ¬ decl a d
  arrive_vide : ∀ d a, d ≠ a → r a d → x a ≠ E.but a
  arrive_declare : ∀ a, x a = E.but a → ∀ d, d ≠ a → decl a d

/-- Règle du propriétaire avec déclarations : registre vide et toutes les déclarations reçues. -/
def ArriverDeclare (x y : E.Drone → R.Point) (r decl : E.Drone → E.Drone → Prop) : Prop :=
  ∀ a, y a = E.but a → x a ≠ E.but a → ∀ d, d ≠ a → ¬ r a d ∧ decl a d

/-- **D15 (déclarations)** : avec ces invariants, les règles locales donnent la règle de D11. -/
theorem declares_pas (x y : E.Drone → R.Point) (r b decl : E.Drone → E.Drone → Prop)
    (hI : InvDeclare E x r b decl) (hd : Dependre E V x y b) (ha : ArriverDeclare E x y r decl) :
    PasSansPiege E V x y := by
  intro d hv p hp hne
  refine accessible_mono E (fun a ⟨hda, harr⟩ => ⟨hda, fun hb => ?_⟩) (hd d hv p hp hne)
  rcases hI.couverte d a hb with hr | hnd
  · have hx := hI.arrive_vide d a (Ne.symm hda) hr
    rcases harr with h | h
    · exact hx h
    · exact (ha a h hx d (Ne.symm hda)).1 hr
  · rcases harr with h | h
    · exact hnd (hI.arrive_declare a h d (Ne.symm hda))
    · by_cases hx : x a = E.but a
      · exact hnd (hI.arrive_declare a hx d (Ne.symm hda))
      · exact hnd (ha a h hx d (Ne.symm hda)).2

/-- Le protocole avec déclarations, vu par ses effets. -/
structure ProtocoleDeclare (x y : E.Drone → R.Point)
    (r r' b b' decl decl' : E.Drone → E.Drone → Prop) : Prop where
  /-- on ne retire une inscription qu'après la désinscription -/
  retrait : ∀ d a, r a d → ¬ r' a d → ¬ b' d a
  /-- une croyance naît d'un accusé (inscription stockée), ou d'une déclaration non encore reçue -/
  naissance : ∀ d a, ¬ b d a → b' d a → r a d ∨ ¬ decl' a d
  /-- une déclaration reçue inscrit celui qui se croit inscrit -/
  reception : ∀ d a, ¬ decl a d → decl' a d → b' d a → r' a d
  /-- une déclaration reçue le reste -/
  garde : ∀ d a, decl a d → decl' a d
  /-- un drone arrivé (ou qui arrive) n'inscrit plus personne -/
  inscrit : ∀ d a, d ≠ a → ¬ r a d → r' a d → y a ≠ E.but a

/-- **D15 (déclarations, protocole)** : les invariants se maintiennent, quels que soient les
délais. -/
theorem declares_invariants (x y : E.Drone → R.Point) (r r' b b' decl decl' : E.Drone → E.Drone → Prop)
    (hI : InvDeclare E x r b decl) (ha : ArriverDeclare E x y r decl)
    (hP : ProtocoleDeclare E x y r r' b b' decl decl') : InvDeclare E y r' b' decl' := by
  refine ⟨fun d a hb' => ?_, fun d a hda hr' => ?_, fun a hy d hda => ?_⟩
  · by_cases hd' : decl' a d
    · left
      by_cases hd : decl a d
      · have hr : r a d := by
          by_cases hb : b d a
          · rcases hI.couverte d a hb with h | h
            · exact h
            · exact absurd hd h
          · rcases hP.naissance d a hb hb' with h | h
            · exact h
            · exact absurd hd' h
        apply Classical.byContradiction
        intro hn
        exact hP.retrait d a hr hn hb'
      · exact hP.reception d a hd hd' hb'
    · exact Or.inr hd'
  · by_cases hr : r a d
    · intro hy
      exact (ha a hy (hI.arrive_vide d a hda hr) d hda).1 hr
    · exact hP.inscrit d a hda hr hr'
  · by_cases hx : x a = E.but a
    · exact hP.garde d a (hI.arrive_declare a hx d hda)
    · exact hP.garde d a (ha a hy hx d hda).2

/-- **D15 (déclarations, départ)** : si aucun drone ne part de son but, registres, croyances et
déclarations vides vérifient les invariants. -/
theorem declares_depart (x : E.Drone → R.Point) (h : ∀ a, x a ≠ E.but a) :
    InvDeclare E x (fun _ _ => False) (fun _ _ => False) (fun _ _ => False) :=
  ⟨fun _ _ h => absurd h id, fun _ _ _ h => absurd h id, fun a hx => absurd hx (h a)⟩
end Verrous

/-! ## D16 : criticité locale, échangée et héritée

Chaque drone porte une **clé** de criticité qu'il calcule seul (ce qu'il lui reste, et un
numéro pour départager : deux drones n'ont jamais la même clé). Un drone `d` **bloque** `e`
(`B e d`) s'il le gêne (D12) ou s'il est inscrit chez lui (D15) : `e` attend que `d` s'écarte
ou passe. Le bloqueur **hérite** de la criticité de celui qu'il bloque.

L'héritage se calcule par messages, de voisin en voisin : à chaque tour, chacun garde le
maximum de sa valeur et de celles reçues des drones qu'il bloque (`herite`).

* `herite_tour` : un tour ne demande que les valeurs des drones que l'on bloque (localité), et
  ne fait que monter.
* `herite_atteinte` : la valeur après `k` tours est la clé d'un drone qui atteint `d` par une
  chaîne de blocages ; elle ne surestime jamais. Un message en retard fait seulement
  sous-estimer.
* `herite_chaine` : si la chaîne de `m` jusqu'à `d` tient en `k` tours, `d` connaît au moins la
  clé de `m`.
* `heritier_gagne` : soit `m` le plus critique de tous. Après assez de tours, tout drone de sa
  chaîne de blocage porte la clé de `m`, et a une valeur strictement plus grande que tout drone
  hors de sa chaîne. Avec cette valeur comme rang (départagé par le numéro), la règle de
  réservation (D1), qui est locale (D15), donne la priorité à la chaîne du plus critique dans
  chaque conflit avec un autre drone, sans que personne connaisse l'état global. C'est D10 et
  D12 rendus locaux.
* `rang_herite` : le rang « valeur héritée, puis numéro » n'a pas d'ex aequo ; une valeur
  héritée plus grande donne un rang plus grand.

Non couvert : le progrès ; le nombre de tours de messages par pas (la chaîne doit être
parcourue avant de décider, sinon la priorité arrive en retard, sans danger). -/

section Heritage

open Classical

/-- Garder le plus grand de `init` et des `g e` pour les `e` de `l` qui vérifient `P`. -/
noncomputable def maxSous {α : Type} (P : α → Prop) (g : α → Nat) (l : List α) (init : Nat) :
    Nat :=
  l.foldl (fun acc e => if P e then max acc (g e) else acc) init

theorem maxSous_init {α : Type} (P : α → Prop) (g : α → Nat) (l : List α) :
    ∀ init, init ≤ maxSous P g l init := by
  induction l with
  | nil => intro init; simp [maxSous]
  | cons a l ih =>
    intro init
    have := ih (if P a then max init (g a) else init)
    unfold maxSous at this ⊢
    simp only [List.foldl] at this ⊢
    by_cases h : P a
    · simp only [h, ite_true] at this ⊢; omega
    · simp only [h, ite_false] at this ⊢; omega

theorem maxSous_elem {α : Type} (P : α → Prop) (g : α → Nat) (l : List α) :
    ∀ init e, e ∈ l → P e → g e ≤ maxSous P g l init := by
  induction l with
  | nil => intro _ _ h; cases h
  | cons a l ih =>
    intro init e he hp
    unfold maxSous
    simp only [List.foldl]
    rcases List.mem_cons.mp he with rfl | he
    · have := maxSous_init P g l (if P e then max init (g e) else init)
      unfold maxSous at this
      simp only [hp, ite_true] at this ⊢
      omega
    · exact ih _ e he hp

theorem maxSous_vaut {α : Type} (P : α → Prop) (g : α → Nat) (l : List α) :
    ∀ init, maxSous P g l init = init ∨ ∃ e, e ∈ l ∧ P e ∧ maxSous P g l init = g e := by
  induction l with
  | nil => intro init; left; simp [maxSous]
  | cons a l ih =>
    intro init
    have key : maxSous P g (a :: l) init = maxSous P g l (if P a then max init (g a) else init) := by
      simp [maxSous, List.foldl]
    rw [key]
    rcases ih (if P a then max init (g a) else init) with h | ⟨e, he, hp, h⟩
    · rw [h]
      by_cases hpa : P a
      · simp only [hpa, ite_true]
        by_cases hm : init ≤ g a
        · right; exact ⟨a, List.mem_cons_self .., hpa, by omega⟩
        · left; omega
      · left; simp [hpa]
    · right; exact ⟨e, List.mem_cons_of_mem _ he, hp, h⟩

variable (cle : E.Drone → Nat) (B : E.Drone → E.Drone → Prop)

/-- Valeur de `d` après `k` tours de messages : sa clé, puis à chaque tour le maximum de sa
valeur et de celles des drones qu'il bloque. -/
noncomputable def herite : Nat → E.Drone → Nat
  | 0, d => cle d
  | k + 1, d => maxSous (fun e => B e d) (herite k) E.drones (herite k d)

/-- `e` atteint `d` par une chaîne d'au plus `k` blocages. -/
inductive Chaine : Nat → E.Drone → E.Drone → Prop
  | ici {k d} : Chaine k d d
  | pas {k e a d} : Chaine k e a → B a d → Chaine (k + 1) e d

/-- Une chaîne d'au plus `k` blocages en est une d'au plus `k + 1`. -/
theorem chaine_mono {k : Nat} {e d : E.Drone} (h : Chaine E B k e d) : Chaine E B (k + 1) e d := by
  induction h with
  | ici => exact Chaine.ici
  | pas _ hb ih => exact Chaine.pas ih hb

/-- **D16 (un tour)** : un tour ne fait que monter, prend la valeur de chaque drone bloqué, et ne
vaut que la valeur d'avant ou celle d'un drone bloqué. -/
theorem herite_tour (k : Nat) (d : E.Drone) :
    herite E cle B k d ≤ herite E cle B (k + 1) d ∧
    (∀ e, B e d → herite E cle B k e ≤ herite E cle B (k + 1) d) ∧
    (herite E cle B (k + 1) d = herite E cle B k d ∨
      ∃ e, B e d ∧ herite E cle B (k + 1) d = herite E cle B k e) := by
  refine ⟨maxSous_init _ _ _ _, fun e he => maxSous_elem _ _ _ _ e (E.complet e) he, ?_⟩
  rcases maxSous_vaut (fun e => B e d) (herite E cle B k) E.drones (herite E cle B k d) with
    h | ⟨e, _, he, h⟩
  · exact Or.inl h
  · exact Or.inr ⟨e, he, h⟩

/-- **D16 (jamais surestimée)** : la valeur après `k` tours est la clé d'un drone qui atteint `d`
par une chaîne d'au plus `k` blocages. -/
theorem herite_atteinte (k : Nat) (d : E.Drone) :
    ∃ e, Chaine E B k e d ∧ herite E cle B k d = cle e := by
  induction k generalizing d with
  | zero => exact ⟨d, Chaine.ici, rfl⟩
  | succ k ih =>
    rcases (herite_tour E cle B k d).2.2 with h | ⟨a, hb, h⟩
    · obtain ⟨e, hc, he⟩ := ih d
      exact ⟨e, chaine_mono E B hc, by rw [h, he]⟩
    · obtain ⟨e, hc, he⟩ := ih a
      exact ⟨e, Chaine.pas hc hb, by rw [h, he]⟩

/-- **D16 (la chaîne arrive)** : si `m` atteint `d` par une chaîne d'au plus `k` blocages, la
valeur de `d` après `k` tours est au moins la clé de `m`. -/
theorem herite_chaine {k : Nat} {m d : E.Drone} (h : Chaine E B k m d) :
    cle m ≤ herite E cle B k d := by
  induction h with
  | @ici k d =>
    induction k with
    | zero => exact Nat.le_refl _
    | succ k ih => exact Nat.le_trans ih (herite_tour E cle B k d).1
  | @pas k e a d _ hb ih => exact Nat.le_trans ih ((herite_tour E cle B k d).2.1 a hb)

/-- **D16 (l'héritier gagne)** : si `m` est le plus critique, que sa chaîne atteint `d` en au plus
`k` blocages, et qu'aucune chaîne ne mène de `m` à `e`, alors après `k` tours `d` porte la clé de
`m` et `e` une valeur strictement plus petite. -/
theorem heritier_gagne (hinj : ∀ a b, cle a = cle b → a = b) (m d e : E.Drone)
    (hmax : ∀ a, cle a ≤ cle m) (k : Nat) (hd : Chaine E B k m d)
    (he : ∀ j, ¬ Chaine E B j m e) :
    herite E cle B k d = cle m ∧ herite E cle B k e < herite E cle B k d := by
  have hd' : herite E cle B k d = cle m := by
    obtain ⟨a, _, ha⟩ := herite_atteinte E cle B k d
    have := herite_chaine E cle B hd
    have := hmax a
    omega
  refine ⟨hd', ?_⟩
  obtain ⟨a, hc, ha⟩ := herite_atteinte E cle B k e
  have hne : a ≠ m := fun h => he k (h ▸ hc)
  have hlt : cle a < cle m := by
    have := hmax a
    rcases Nat.lt_or_eq_of_le this with h | h
    · exact h
    · exact absurd (hinj a m h) hne
  omega

/-- **D16 (rang pour D1)** : le rang `valeur héritée × M + numéro`, avec des numéros distincts
sous `M`, n'a pas d'ex aequo, et une valeur héritée plus grande donne un rang plus grand :
l'héritier gagne le conflit de D1. -/
theorem rang_herite (M : Nat) (num : E.Drone → Nat) (hnum : ∀ a, num a < M)
    (hinj : ∀ a b, num a = num b → a = b) (k : Nat) :
    (∀ a b, herite E cle B k a * M + num a = herite E cle B k b * M + num b → a = b) ∧
    (∀ a b, herite E cle B k a < herite E cle B k b →
      herite E cle B k a * M + num a < herite E cle B k b * M + num b) := by
  constructor
  · intro a b h
    have ha := hnum a
    have hb := hnum b
    have hq : herite E cle B k a = herite E cle B k b := by
      rcases Nat.lt_trichotomy (herite E cle B k a) (herite E cle B k b) with hl | he | hl
      · have := Nat.mul_le_mul_right M (Nat.succ_le_of_lt hl)
        rw [Nat.succ_mul] at this
        omega
      · exact he
      · have := Nat.mul_le_mul_right M (Nat.succ_le_of_lt hl)
        rw [Nat.succ_mul] at this
        omega
    rw [hq] at h
    exact hinj a b (by omega)
  · intro a b h
    have := Nat.mul_le_mul_right M (Nat.succ_le_of_lt h)
    rw [Nat.succ_mul] at this
    have := hnum a
    omega

/-- Le blocage entre drones : `d` gêne `e` (D12), ou `d` est inscrit chez `e` (D15). -/
def Bloque (x : E.Drone → R.Point) (r : E.Drone → E.Drone → Prop) (e d : E.Drone) : Prop :=
  Gene E x e d ∨ (d ≠ e ∧ r e d)

end Heritage

/-! ## D17 : plans dans l'espace-temps, criticité temporelle

Jusqu'ici, chaque drone choisissait un pas, et les contraintes (D11, D13, D15) étaient
statiques : un but est-il sur la route, un drone peut-il encore arriver ? Elles sont
prudentes, car elles ignorent quand chacun passe. Ici, chaque drone tient un **plan** : le
point qu'il réserve à chaque pas futur. Les réservations sont stockées dans le réseau (aux
nœuds) et vérifiées entre points en conflit.

* `plans_valides` : des plans permis et compatibles (aucune paire de réservations en conflit
  au même pas) donnent une exécution par ensembles valides (D6). Tous les résultats sur ces
  exécutions s'appliquent, et il n'y a jamais de conflit.
* `arrivee_tenue` : un plan qui atteint le but au pas `T` y reste ; le coût du drone est au
  plus `T`. Le but réservé à partir de `T` est donc un obstacle **à partir de `T` seulement**,
  et un autre drone peut le traverser avant : le piège de D5 devient une simple réservation, sans
  registre ni règle d'arrivée.
* `inserer` : un drone qui remplace son plan par un plan sans conflit avec les réservations
  des autres garde la compatibilité. C'est toute la contrainte : le choix du plan est libre.
* `garder_plan` : la suite du plan courant reste permise et compatible au pas suivant. Un
  drone a donc toujours un plan sûr ; replanifier ne peut jamais échouer, seulement améliorer.
* `par_rang` : des drones qui planifient chacun en évitant les réservations des plus
  critiques (rangs distincts) ont des plans compatibles, quel que soit l'ordre des calculs.

Le choix du plan est fait par criticité, en Python : la criticité temporelle d'un drone dans
un conflit est ce que lui coûterait de céder (le surcoût, en pas, de son meilleur plan qui
respecte la réservation de l'autre). Ce qu'aucun théorème ne contraint, aucune règle ne
l'interdit : un drone peut céder jusqu'à ne pas arriver, si cela coûte moins aux autres.

Non couvert : l'horizon fini des plans (au-delà, le drone reste sur son dernier point, ce
qui est un plan permis) ; le calcul des plans et des criticités ; la limite de 100 pas. -/

section Plans

open Classical

-- Les plans : `P d t` est le point que `d` réserve au pas `t`.
variable (P : E.Drone → Nat → R.Point)

/-- Le plan de `d` est permis à partir de `t0` : à chaque pas il attend ou fait un pas, et sur
son but il reste. -/
def PlanPermis (t0 : Nat) (d : E.Drone) : Prop :=
  ∀ t, t0 ≤ t → (P d (t + 1) = P d t ∨ R.pas (P d t) (P d (t + 1))) ∧
    (P d t = E.but d → P d (t + 1) = P d t)

/-- Réservations compatibles à partir de `t0` : à chaque pas, aucune paire en conflit. -/
def Compatibles (t0 : Nat) : Prop :=
  ∀ t, t0 ≤ t → SansConflit E (fun d => P d t)

/-- **D17** : des plans permis et compatibles donnent une exécution par ensembles valides
(tous bougent), sans conflit. -/
theorem plans_valides (t0 : Nat) (hp : ∀ d, PlanPermis E P t0 d) (hc : Compatibles E P t0) :
    ∀ t, t0 ≤ t →
      Permise E (fun d => P d t) (fun d => P d (t + 1)) ∧
      EnsembleValide E (fun d => P d t) (fun d => P d (t + 1)) (fun _ => True) ∧
      bouger E (fun d => P d t) (fun d => P d (t + 1)) (fun _ => True) = (fun d => P d (t + 1)) ∧
      SansConflit E (fun d => P d (t + 1)) := by
  intro t ht
  refine ⟨fun d => hp d t ht, fun d _ d' hne => ⟨fun _ hcf => ?_, fun h => absurd trivial h⟩,
    by funext d; simp [bouger], hc (t + 1) (by omega)⟩
  exact hc (t + 1) (by omega) d d' (Ne.symm hne) hcf

/-- **D17** : un plan permis qui atteint le but au pas `T` y reste. -/
theorem arrivee_tenue (t0 T : Nat) (d : E.Drone) (hp : PlanPermis E P t0 d) (hT : t0 ≤ T)
    (hb : P d T = E.but d) : ∀ k, P d (T + k) = E.but d := by
  intro k
  induction k with
  | zero => exact hb
  | succ k ih =>
    rw [← Nat.add_assoc, (hp (T + k) (by omega)).2 ih, ih]

/-- **D17** : remplacer le plan de `d` par un plan sans conflit avec les réservations des
autres garde la compatibilité. -/
theorem inserer (t0 : Nat) (d : E.Drone) (q : Nat → R.Point) (hc : Compatibles E P t0)
    (hq : ∀ t, t0 ≤ t → ∀ e, e ≠ d → ¬ R.conflit (q t) (P e t)) :
    Compatibles E (fun e => if e = d then q else P e) t0 := by
  intro t ht a b hab hcf
  by_cases ha : a = d <;> by_cases hb : b = d
  · exact hab (ha.trans hb.symm)
  · simp [ha, hb] at hcf
    exact hq t ht b hb hcf
  · simp [ha, hb] at hcf
    exact hq t ht a ha (R.symm _ _ hcf)
  · simp [ha, hb] at hcf
    exact hc t ht a b hab hcf

/-- **D17** : la suite des plans courants reste permise et compatible au pas suivant ;
replanifier ne peut jamais échouer. -/
theorem garder_plan (t0 : Nat) (hp : ∀ d, PlanPermis E P t0 d) (hc : Compatibles E P t0) :
    (∀ d, PlanPermis E P (t0 + 1) d) ∧ Compatibles E P (t0 + 1) :=
  ⟨fun d t ht => hp d t (by omega), fun t ht => hc t (by omega)⟩

/-- **D17** : des plans qui évitent chacun les réservations des plus critiques (rang plus
élevé) sont compatibles. -/
theorem par_rang (t0 : Nat)
    (h : ∀ d e, E.rang d < E.rang e → ∀ t, t0 ≤ t → ¬ R.conflit (P d t) (P e t)) :
    Compatibles E P t0 := by
  intro t ht a b hab hcf
  rcases Nat.lt_or_ge (E.rang a) (E.rang b) with hl | hl
  · exact h a b hl t ht hcf
  · rcases Nat.lt_or_eq_of_le hl with hl | hl
    · exact h b a hl t ht (R.symm _ _ hcf)
    · exact hab (E.rang_inj _ _ hl.symm)

end Plans

/-! ## D18 : la table de réservations, locale

D17 suppose une table de réservations commune. Ici elle est répartie : chaque point a un nœud
d'attache (`maison`), et la réservation d'un point `p` au pas `t` s'inscrit comme une **marque**
au nœud d'attache de chaque point en conflit avec `p`. Pour réserver, un drone :

1. écrit ses marques à tous ces nœuds ;
2. puis lit le nœud d'attache de `p` lui-même ;
3. réussit s'il n'y trouve la marque d'aucun autre drone pour un point en conflit au même pas,
   et retire sinon ses marques.

Chaque nœud répond pour lui seul (une lecture voit ce qui y a été écrit avant elle). Il n'y a
ni verrou global ni horloge commune : seul compte l'ordre des événements à chaque nœud.

* `ecrire_puis_lire` : deux drones ne réussissent jamais deux réservations en conflit au même
  pas, quels que soient les délais des messages et l'ordre des événements.
* `reservations_locales` : des plans dont chaque point a été réservé avec succès sont
  compatibles (`Compatibles`, D17). D17 s'applique : pas de conflit, jamais.

Ce qu'un drone a lu pour calculer son plan n'entre dans aucune hypothèse : une vue en retard
ne peut que faire échouer une réservation, et le drone garde alors son plan (`garder_plan`).
Non couvert : la vivacité (deux drones peuvent échouer tous les deux, et recommencer) ; le
calcul des plans. -/

section Locale

/-- Une cellule : un point et un pas. -/
abbrev Cellule := R.Point × Nat

/-- Deux cellules sont en conflit : même pas, points en conflit. -/
def ConflitC (c c' : Cellule (R := R)) : Prop := c.2 = c'.2 ∧ R.conflit c.1 c'.1

/-- Le protocole, vu par l'ordre des événements. `ecrit d c q` : instant où `d` écrit sa marque
pour la cellule `c` au nœud d'attache du point `q` ; `lit d c` : instant où il lit le nœud
d'attache du point de `c` ; `succes d c` : la réservation a réussi. -/
structure Protocole18 where
  ecrit  : E.Drone → Cellule (R := R) → R.Point → Nat
  lit    : E.Drone → Cellule (R := R) → Nat
  succes : E.Drone → Cellule (R := R) → Prop
  /-- écrire toutes ses marques, puis lire -/
  ordre  : ∀ d c q, R.conflit c.1 q → ecrit d c q < lit d c
  /-- une lecture voit toute marque écrite avant elle et jamais retirée (celle d'un succès), et
  une marque d'un autre pour une cellule en conflit fait échouer -/
  voit   : ∀ d e c c', d ≠ e → succes e c' → ConflitC c c' → ecrit e c' c.1 < lit d c →
            ¬ succes d c

variable {E}

/-- **D18** : deux réservations réussies par deux drones distincts ne sont jamais en conflit. -/
theorem ecrire_puis_lire (P : Protocole18 E) (d e : E.Drone) (c c' : Cellule (R := R))
    (hde : d ≠ e) (hc : ConflitC c c') (hd : P.succes d c) (he : P.succes e c') : False := by
  have h1 := P.ordre d c c'.1 hc.2
  have h2 := P.ordre e c' c.1 (R.symm _ _ hc.2)
  rcases Nat.lt_or_ge (P.ecrit e c' c.1) (P.lit d c) with h | h
  · exact P.voit d e c c' hde he hc h hd
  · have hc' : ConflitC c' c := ⟨hc.1.symm, R.symm _ _ hc.2⟩
    exact P.voit e d c' c (Ne.symm hde) hd hc' (by omega) he

/-- **D18** : des plans dont chaque point, à chaque pas à partir de `t0`, a été réservé avec
succès sont compatibles (D17). -/
theorem reservations_locales (P : Protocole18 E) (Pl : E.Drone → Nat → R.Point) (t0 : Nat)
    (h : ∀ d t, t0 ≤ t → P.succes d (Pl d t, t)) : Compatibles E Pl t0 := by
  intro t ht a b hab hcf
  exact ecrire_puis_lire P a b (Pl a t, t) (Pl b t, t) hab ⟨rfl, hcf⟩ (h a t ht) (h b t ht)

end Locale

/-! ## D19 : l'arbitrage par paires

Au premier pas, les drones planifient ; des plans peuvent être en conflit. Un conflit entre
`a` et `b` se règle **entre eux deux** : chacun calcule seul ce que lui coûterait de céder
(D17), et le moins critique cède. Céder, c'est passer sous l'autre : une priorité `a` au-dessus
de `b` est ajoutée, et `b` replanifie en évitant tous ceux qui sont au-dessus de lui. Ceux qui
étaient sous `b` replanifient aussi (la cascade). On recommence tant qu'il reste un conflit.

Les priorités forment une relation `Au` (`Au a b` : `a` est au-dessus de `b`), partielle et
construite en ligne : c'est `par_rang` (D17) sans ordre fixé d'avance.

* `conflit_sans_priorite` : tant que chacun évite ceux qui sont au-dessus de lui, deux drones
  en conflit n'ont aucune priorité entre eux. Chaque arbitrage ajoute donc une priorité
  **nouvelle**, et ne contredit aucune des anciennes entre ces deux drones.
* `cascade_garde` : après un arbitrage, si ceux qui replanifient forment un ensemble fermé
  vers le bas (tout drone sous l'un d'eux en fait partie) et évitent chacun tous ceux qui sont
  au-dessus de lui, alors chacun évite encore tous ceux qui sont au-dessus de lui.
* `arbitrage_fini` : des priorités qui ne font que croître, avec une nouvelle à chaque
  arbitrage, donnent au plus `n²` arbitrages pour `n` drones. Le processus s'arrête.

À l'arrêt, il n'y a plus de conflit : les plans sont compatibles, et `plans_valides` (D17)
s'applique. Qui cède dans chaque conflit est libre : aucun théorème ne le contraint, c'est le
choix par criticité. Le calcul se fait entre les drones en conflit et ceux qui sont sous eux,
sans recherche sur tous les ordres.

Non couvert : l'existence d'un plan permis qui évite tous ceux qui sont au-dessus (sinon
l'autre drone cède, ou le drone garde son plan, `garder_plan`) ; le calcul des plans et des
criticités ; la qualité de la solution. -/

section Arbitrage

open Classical

variable {E}

/-- Les plans de `a` et `b` ne sont jamais en conflit à partir de `t0`. -/
def Evite (P : E.Drone → Nat → R.Point) (t0 : Nat) (a b : E.Drone) : Prop :=
  ∀ t, t0 ≤ t → ¬ R.conflit (P a t) (P b t)

/-- Chacun évite ceux qui sont au-dessus de lui. -/
def Respecte (Au : E.Drone → E.Drone → Prop) (P : E.Drone → Nat → R.Point) (t0 : Nat) : Prop :=
  ∀ a b, Au a b → Evite P t0 a b

/-- **D19** : deux drones en conflit n'ont aucune priorité entre eux. -/
theorem conflit_sans_priorite (Au : E.Drone → E.Drone → Prop) (P : E.Drone → Nat → R.Point)
    (t0 : Nat) (h : Respecte Au P t0) (a b : E.Drone) (t : Nat) (ht : t0 ≤ t)
    (hc : R.conflit (P a t) (P b t)) : ¬ Au a b ∧ ¬ Au b a :=
  ⟨fun hab => h a b hab t ht hc, fun hba => h b a hba t ht (R.symm _ _ hc)⟩

/-- **D19** : la cascade garde l'évitement. `S` : ceux qui replanifient ; les nouvelles
priorités `Au'` portent sur des anciennes ou sur un drone de `S`. -/
theorem cascade_garde (Au Au' : E.Drone → E.Drone → Prop) (S : E.Drone → Prop)
    (P P' : E.Drone → Nat → R.Point) (t0 : Nat)
    (h_avant : Respecte Au P t0)
    (h_nouv : ∀ a x, Au' a x → Au a x ∨ S x)
    (h_bas : ∀ a x, Au' a x → S a → S x)
    (h_replan : ∀ x, S x → ∀ a, Au' a x → Evite P' t0 a x)
    (h_reste : ∀ x, ¬ S x → ∀ t, t0 ≤ t → P' x t = P x t) :
    Respecte Au' P' t0 := by
  intro a x h t ht
  by_cases hx : S x
  · exact h_replan x hx a h t ht
  · rcases h_nouv a x h with hold | hs
    · have ha : ¬ S a := fun hs => hx (h_bas a x h hs)
      rw [h_reste x hx t ht, h_reste a ha t ht]
      exact h_avant a x hold t ht
    · exact absurd hs hx

/-- Les paires d'éléments de deux listes. -/
def paires {α : Type} : List α → List α → List (α × α)
  | [], _ => []
  | x :: xs, L => L.map (fun y => (x, y)) ++ paires xs L

theorem paires_longueur {α : Type} (l L : List α) :
    (paires l L).length = l.length * L.length := by
  induction l with
  | nil => simp [paires]
  | cons x xs ih => simp [paires, ih, Nat.succ_mul, Nat.add_comm]

theorem paires_mem {α : Type} (l L : List α) (x y : α) (hx : x ∈ l) (hy : y ∈ L) :
    (x, y) ∈ paires l L := by
  induction l with
  | nil => simp at hx
  | cons z zs ih =>
    simp only [paires, List.mem_append, List.mem_map]
    rcases List.mem_cons.mp hx with h | h
    · exact Or.inl ⟨y, hy, by rw [h]⟩
    · exact Or.inr (ih h)

/-- Le nombre d'éléments d'une liste qui vérifient `Q`. -/
noncomputable def compte {β : Type} (Q : β → Prop) : List β → Nat
  | [] => 0
  | p :: l => (if Q p then 1 else 0) + compte Q l

theorem compte_le {β : Type} (Q : β → Prop) (l : List β) : compte Q l ≤ l.length := by
  induction l with
  | nil => simp [compte]
  | cons p l ih => simp only [compte, List.length_cons]; split <;> omega

theorem compte_mono {β : Type} (Q Q' : β → Prop) (l : List β)
    (h : ∀ p, p ∈ l → Q p → Q' p) : compte Q l ≤ compte Q' l := by
  induction l with
  | nil => simp [compte]
  | cons p l ih =>
    have ih' := ih (fun q hq => h q (List.mem_cons_of_mem _ hq))
    simp only [compte]
    by_cases hq : Q p
    · have hq' := h p (List.mem_cons_self ..) hq
      simp [hq, hq']; omega
    · by_cases hq' : Q' p <;> simp [hq, hq'] <;> omega

theorem compte_strict {β : Type} (Q Q' : β → Prop) (l : List β)
    (h : ∀ p, p ∈ l → Q p → Q' p) (p0 : β) (h0 : p0 ∈ l) (hq0 : Q' p0) (hn0 : ¬ Q p0) :
    compte Q l < compte Q' l := by
  induction l with
  | nil => simp at h0
  | cons p l ih =>
    have hm := compte_mono Q Q' l (fun q hq => h q (List.mem_cons_of_mem _ hq))
    simp only [compte]
    rcases List.mem_cons.mp h0 with he | he
    · subst he; simp [hq0, hn0]; omega
    · have ih' := ih (fun q hq => h q (List.mem_cons_of_mem _ hq)) he
      by_cases hq : Q p
      · have hq' := h p (List.mem_cons_self ..) hq
        simp [hq, hq']; omega
      · by_cases hq' : Q' p <;> simp [hq, hq'] <;> omega

/-- **D19** : des priorités qui croissent, avec une nouvelle à chacun des `m` arbitrages,
donnent `m ≤ n²`, où la liste `L` contient les `n` drones. -/
theorem arbitrage_fini (L : List E.Drone) (hL : ∀ d, d ∈ L)
    (Au : Nat → E.Drone → E.Drone → Prop) (m : Nat)
    (h_croit : ∀ k a b, Au k a b → Au (k + 1) a b)
    (h_nouv : ∀ k, k < m → ∃ a b, Au (k + 1) a b ∧ ¬ Au k a b) :
    m ≤ L.length * L.length := by
  let c : Nat → Nat := fun k => compte (fun p => Au k p.1 p.2) (paires L L)
  have hk : ∀ k, k ≤ m → k ≤ c k := by
    intro k
    induction k with
    | zero => intro _; exact Nat.zero_le _
    | succ k ih =>
      intro hkm
      obtain ⟨a, b, hn, ho⟩ := h_nouv k (by omega)
      have hs : c k < c (k + 1) :=
        compte_strict _ _ (paires L L) (fun p _ hp => h_croit k p.1 p.2 hp) (a, b)
          (paires_mem L L a b (hL a) (hL b)) hn ho
      have := ih (by omega)
      omega
  have h1 := hk m (Nat.le_refl _)
  have h2 := compte_le (fun p => Au m p.1 p.2) (paires L L)
  rw [paires_longueur] at h2
  exact Nat.le_trans h1 h2

end Arbitrage

/-! ## D20 : la somme des criticités, potentiel de la dynamique

Seule la criticité porte la coopération, et le progrès est la baisse, dans le temps, de la
somme des criticités. On l'écrit avec la dynamique générale des AMAS (`Dynamique`) :

* les **agents** sont les drones, l'**état local** d'un drone est son plan (D17) ;
* la **criticité** d'un drone est son surcoût : le coût de son plan moins son coût seul, ce
  que les autres lui font perdre ;
* une **réparation** : un groupe de drones admis (`Admis`) replanifie, les autres gardent
  leur plan, les plans restent permis et compatibles (D17), et la somme des criticités baisse ;
* un drone est en **SNC** s'il appartient à un groupe qui a une telle réparation.

* `somme_criticites` : la somme des criticités est le coût total moins la somme des coûts
  seuls, qui ne dépend de personne. Faire baisser l'une, c'est faire baisser l'autre.
* `reparations_locales`, `reparations_progres`, `reparations_potentiel` : les hypothèses de
  la dynamique (localité, progrès, potentiel) sont vraies, par construction.
* `reparations_convergent` : depuis tout état, une suite finie de réparations mène à un
  milieu intérieur coopératif (`Dynamique.convergence`), et les plans restent valides.
* `stable_optimal` : si tout groupe est admis, un état valide sans SNC a le coût total
  minimal parmi tous les plans valides.
* `optimum_atteint` : depuis des plans valides, les réparations atteignent l'optimum.

Le temps : la suite d'un plan valide reste valide au pas suivant (`garder_plan`), et son coût
ne change pas ; la somme des criticités ne monte donc jamais sans réparation, et chaque
réparation la fait baisser.

Non couvert : le calcul d'une réparation (trouver le meilleur plan joint d'un groupe est
difficile en général : c'est là, et seulement là, qu'est le coût) ; quels groupes se forment
(le théorème vaut pour toute famille `Admis` ; l'optimum demande que tout groupe puisse se
former, au besoin en grandissant) ; la définition du coût (paramètre `c`, borné par le coût
seul `solo`). -/

section Somme

open Classical

variable {E}

/-- Des plans valides à partir de `t0` : permis et compatibles (D17). -/
def Valides (t0 : Nat) (x : E.Drone → Nat → R.Point) : Prop :=
  (∀ d, PlanPermis E x t0 d) ∧ Compatibles E x t0

theorem somme_sous {α : Type} (l : List α) (f g : α → Nat) (h : ∀ a, g a ≤ f a) :
    somme l (fun a => f a - g a) + somme l g = somme l f := by
  induction l with
  | nil => simp [somme]
  | cons a l ih => have := h a; simp only [somme]; omega

theorem somme_le {α : Type} (l : List α) (f g : α → Nat) (h : ∀ a, f a ≤ g a) :
    somme l f ≤ somme l g := by
  induction l with
  | nil => simp [somme]
  | cons a l ih => have := h a; simp only [somme]; omega

/-- Le cadre : la liste des drones, le coût d'un plan, le coût seul (une borne inférieure
du coût de tout plan valide), le pas de départ, et les groupes admis. -/
structure Cadre20 where
  L      : List E.Drone
  complet : ∀ d, d ∈ L
  c      : E.Drone → (Nat → R.Point) → Nat
  solo   : E.Drone → Nat
  t0     : Nat
  borne  : ∀ x, Valides t0 x → ∀ d, solo d ≤ c d (x d)
  Admis  : (E.Drone → Prop) → Prop

variable (K : Cadre20 (E := E))

/-- La criticité d'un drone : son surcoût. -/
def Cadre20.cr (x : E.Drone → Nat → R.Point) (d : E.Drone) : Nat := K.c d (x d) - K.solo d

/-- La somme des criticités. -/
def Cadre20.somme_cr (x : E.Drone → Nat → R.Point) : Nat := somme K.L (K.cr x)

/-- Le coût total. -/
def Cadre20.total (x : E.Drone → Nat → R.Point) : Nat := somme K.L (fun d => K.c d (x d))

/-- Une réparation de `x` en `y` par le groupe `G`. -/
def Cadre20.Reparation (G : E.Drone → Prop) (x y : E.Drone → Nat → R.Point) : Prop :=
  K.Admis G ∧ Valides K.t0 y ∧ (∀ e, ¬ G e → y e = x e) ∧ K.somme_cr y < K.somme_cr x

/-- L'environnement : la fonction est l'ensemble des plans ; elle est adéquate si elle est
valide et de coût total minimal. -/
def Cadre20.env : Environnement where
  Fonction := E.Drone → Nat → R.Point
  adequat x := Valides K.t0 x ∧ ∀ z, Valides K.t0 z → K.total x ≤ K.total z

/-- La dynamique des drones : un drone n'a d'action utile que s'il n'est dans aucun groupe
qui a une réparation. -/
def Cadre20.dyn : Dynamique K.env where
  Agent       := E.Drone
  Signal      := Unit
  Local       := Nat → R.Point
  percoit     := fun _ _ _ => True
  comprend    := fun _ _ _ => True
  conclut     := fun _ _ _ => True
  actionUtile := fun x a _ => ¬ ∃ G y, G a ∧ K.Reparation G x y
  fonction    := fun x => x
  pas         := fun x y => ∃ G, K.Reparation G x y

theorem Cadre20.snc_iff (x : E.Drone → Nat → R.Point) (a : E.Drone) :
    (∃ s, SNC (K.dyn.config x) a s) ↔ ∃ G y, G a ∧ K.Reparation G x y := by
  constructor
  · rintro ⟨_, _, h⟩
    rcases h with h | h | h
    · exact absurd trivial h
    · exact absurd trivial h
    · exact Classical.byContradiction h
  · intro h
    exact ⟨(), trivial, Or.inr (Or.inr (fun hu => hu h))⟩

/-- **D20** : la somme des criticités est le coût total moins la somme des coûts seuls. -/
theorem somme_criticites (x : E.Drone → Nat → R.Point) (hx : Valides K.t0 x) :
    K.somme_cr x + somme K.L K.solo = K.total x :=
  somme_sous K.L (fun d => K.c d (x d)) K.solo (K.borne x hx)

/-- **D20** : seul un drone en SNC change de plan (localité). -/
theorem reparations_locales : K.dyn.Locale := by
  rintro x y ⟨G, hr⟩ a ha
  refine (K.snc_iff x a).mpr ⟨G, y, ?_, hr⟩
  exact Classical.byContradiction (fun hg => ha (hr.2.2.1 a hg))

/-- **D20** : tant qu'un drone est en SNC, une réparation est possible (progrès). -/
theorem reparations_progres : K.dyn.Progres := by
  intro x hx
  apply Classical.byContradiction
  intro hno
  apply hx
  intro a s hs
  obtain ⟨G, y, _, hr⟩ := (K.snc_iff x a).mp ⟨s, hs⟩
  exact hno ⟨y, G, hr⟩

/-- **D20** : la somme des criticités baisse à chaque réparation (potentiel). -/
theorem reparations_potentiel : K.dyn.Potentiel K.somme_cr := by
  rintro x y ⟨G, hr⟩
  exact hr.2.2.2

/-- Les réparations gardent les plans valides. -/
theorem atteint_valides : ∀ (x y : E.Drone → Nat → R.Point), K.dyn.Atteint x y →
    Valides K.t0 x → Valides K.t0 y
  | _, _, .refl _, hx => hx
  | _, _, .pas hxy h, _ => atteint_valides _ _ h (hxy.choose_spec.2.1)

/-- **D20** : depuis des plans valides, une suite finie de réparations mène à des plans
valides où aucun drone n'est en SNC (`Dynamique.convergence`). -/
theorem reparations_convergent (x : E.Drone → Nat → R.Point) (hx : Valides K.t0 x) :
    ∃ y, K.dyn.Atteint x y ∧ Valides K.t0 y ∧ MilieuInterieurCooperatif (K.dyn.config y) := by
  obtain ⟨y, hy, hc⟩ :=
    Dynamique.convergence (reparations_progres K) K.somme_cr (reparations_potentiel K) x
  exact ⟨y, hy, atteint_valides K x y hy hx, hc⟩

/-- **D20** : si tout groupe est admis, des plans valides sans SNC ont le coût total minimal
parmi tous les plans valides. -/
theorem stable_optimal (htous : K.Admis (fun _ => True)) (x : E.Drone → Nat → R.Point)
    (hx : Valides K.t0 x) (hc : MilieuInterieurCooperatif (K.dyn.config x))
    (z : E.Drone → Nat → R.Point) (hz : Valides K.t0 z) : K.total x ≤ K.total z := by
  have hs : K.somme_cr x ≤ K.somme_cr z := by
    apply Classical.byContradiction
    intro hlt
    obtain ⟨a⟩ : Nonempty E.Drone := by
      cases hL : K.L with
      | nil =>
        -- sans drone, les deux sommes sont nulles
        simp [Cadre20.somme_cr, hL, somme] at hlt
      | cons a _ => exact ⟨a⟩
    have hr : K.Reparation (fun _ => True) x z :=
      ⟨htous, hz, fun _ h => absurd trivial h, by omega⟩
    exact hc a () ((K.snc_iff x a).mpr ⟨_, z, trivial, hr⟩).choose_spec
  have h1 := somme_criticites K x hx
  have h2 := somme_criticites K z hz
  omega

/-- **D20** : depuis des plans valides, si tout groupe est admis, les réparations atteignent
des plans valides de coût total minimal : l'optimum. -/
theorem optimum_atteint (htous : K.Admis (fun _ => True)) (x : E.Drone → Nat → R.Point)
    (hx : Valides K.t0 x) :
    ∃ y, K.dyn.Atteint x y ∧ Valides K.t0 y ∧
      ∀ z, Valides K.t0 z → K.total y ≤ K.total z := by
  obtain ⟨y, hy, hv, hc⟩ := reparations_convergent K x hx
  exact ⟨y, hy, hv, stable_optimal K htous y hv hc⟩

end Somme

/-! ## D21 : les couloirs

Une arête relie les nœuds `u` et `v`. Le drone `a` la parcourt de `u` à `v`, entre les pas
`ai` (il est en `u`) et `ao` (il est en `v`), sans reculer (pas de demi-tour sur une arête).
Le drone `b` la parcourt de `v` à `u`, entre `bi` et `bo`. On repère chacun par sa distance
à `u` le long de l'arête : `pa`, `pb`, de `0` en `u` à `L` en `v`.

Hypothèses géométriques, sur leur fenêtre commune (`C t` : conflit au pas `t`) :

* au même point, il y a conflit ;
* deux drones qui se font face ne se croisent pas entre deux pas sans conflit à l'un des deux.

La seconde est une propriété des cartes : la vitesse (5) et le seuil de conflit (5) pourraient
permettre un saut de l'un par-dessus l'autre, mais `cartes.py` compte ces croisements de face
non détectés, et il n'y en a aucun sur `3x3`, `aoba01` et `shibuya`.

* `couloir` : s'il n'y a aucun conflit pendant leur fenêtre commune, les fenêtres ne se
  chevauchent pas : `a` est sorti avant que `b` n'entre, ou l'inverse.

Pour la recherche d'une réparation : au lieu de retarder un drone pas par pas dans un couloir,
deux branches, « `a` traverse avant que `b` n'entre » et « `b` traverse avant que `a` n'entre »,
couvrent toutes les solutions sans conflit où les deux traversent l'arête.

Non couvert : un drone qui entre dans l'arête et n'en sort jamais (il s'arrête au milieu et
n'arrive pas, coût 100) ; un drone qui parcourt plusieurs fois la même arête. -/

section Couloir

variable (pa pb : Nat → Int) (L : Int) (ai ao bi bo : Nat) (C : Nat → Prop)

theorem monte_jusqua (h : ∀ t, ai ≤ t → t < ao → pa t ≤ pa (t + 1)) :
    ∀ k t, ai ≤ t → t + k ≤ ao → pa t ≤ pa (t + k) := by
  intro k
  induction k with
  | zero => intro t _ _; exact Int.le_refl _
  | succ k ih =>
    intro t ht hk
    have h1 := ih t ht (by omega)
    have h2 := h (t + k) (by omega) (by omega)
    rw [← Nat.add_assoc]
    exact Int.le_trans h1 h2

theorem descend_jusqua (h : ∀ t, bi ≤ t → t < bo → pb (t + 1) ≤ pb t) :
    ∀ k t, bi ≤ t → t + k ≤ bo → pb (t + k) ≤ pb t := by
  intro k
  induction k with
  | zero => intro t _ _; exact Int.le_refl _
  | succ k ih =>
    intro t ht hk
    have h1 := ih t ht (by omega)
    have h2 := h (t + k) (by omega) (by omega)
    rw [← Nat.add_assoc]
    exact Int.le_trans h2 h1

/-- **D21 (couloir)** : deux drones qui parcourent une arête en sens inverse, chacun d'un bout
à l'autre, sans conflit pendant leur fenêtre commune, ne s'y trouvent jamais en même temps. -/
theorem couloir
    (ha0 : pa ai = 0) (haL : pa ao = L) (hai : ai ≤ ao)
    (ha : ∀ t, ai ≤ t → t < ao → pa t ≤ pa (t + 1))
    (hb0 : pb bi = L) (hbL : pb bo = 0) (hbi : bi ≤ bo)
    (hb : ∀ t, bi ≤ t → t < bo → pb (t + 1) ≤ pb t)
    (h_meme : ∀ t, ai ≤ t → t ≤ ao → bi ≤ t → t ≤ bo → pa t = pb t → C t)
    (h_saut : ∀ t, ai ≤ t → t + 1 ≤ ao → bi ≤ t → t + 1 ≤ bo →
      pa t < pb t → pb (t + 1) < pa (t + 1) → C t ∨ C (t + 1))
    (h_libre : ∀ t, ai ≤ t → t ≤ ao → bi ≤ t → t ≤ bo → ¬ C t) :
    ao < bi ∨ bo < ai := by
  apply Classical.byContradiction
  intro hno
  have h1 : bi ≤ ao := by omega
  have h2 : ai ≤ bo := by omega
  -- début et fin de la fenêtre commune
  let s := max ai bi
  let e := min ao bo
  have hse : s ≤ e := by omega
  -- au début, a est avant b (ou au même point)
  have hdeb : pa s ≤ pb s := by
    by_cases hab : bi ≤ ai
    · have hs : s = ai := by omega
      have := descend_jusqua pb bi bo hb (bo - s) s (by omega) (by omega)
      rw [show s + (bo - s) = bo by omega, hbL] at this
      rw [hs] at this ⊢
      rw [ha0]; exact this
    · have hs : s = bi := by omega
      have := monte_jusqua pa ai ao ha (ao - s) s (by omega) (by omega)
      rw [show s + (ao - s) = ao by omega, haL] at this
      rw [hs] at this ⊢
      rw [hb0]; exact this
  -- à la fin, a est après b (ou au même point)
  have hfin : pb e ≤ pa e := by
    by_cases hab : ao ≤ bo
    · have he : e = ao := by omega
      have := descend_jusqua pb bi bo hb (e - bi) bi (Nat.le_refl _) (by omega)
      rw [show bi + (e - bi) = e by omega, hb0] at this
      rw [he] at this ⊢
      rw [haL]; exact this
    · have he : e = bo := by omega
      have := monte_jusqua pa ai ao ha (e - ai) ai (Nat.le_refl _) (by omega)
      rw [show ai + (e - ai) = e by omega, ha0] at this
      rw [he] at this ⊢
      rw [hbL]; exact this
  -- sans conflit, a reste strictement avant b sur toute la fenêtre commune
  have hav : ∀ k, s + k ≤ e → pa (s + k) < pb (s + k) := by
    intro k
    induction k with
    | zero =>
      intro _
      rcases Int.lt_or_eq_of_le hdeb with h | h
      · exact h
      · exact absurd (h_meme s (by omega) (by omega) (by omega) (by omega) h)
          (h_libre s (by omega) (by omega) (by omega) (by omega))
    | succ k ih =>
      intro hk
      have hp := ih (by omega)
      rcases Int.lt_trichotomy (pa (s + k + 1)) (pb (s + k + 1)) with h | h | h
      · exact h
      · exact absurd (h_meme _ (by omega) (by omega) (by omega) (by omega) h)
          (h_libre _ (by omega) (by omega) (by omega) (by omega))
      · rcases h_saut (s + k) (by omega) (by omega) (by omega) (by omega) hp h with hc | hc
        · exact absurd hc (h_libre _ (by omega) (by omega) (by omega) (by omega))
        · exact absurd hc (h_libre _ (by omega) (by omega) (by omega) (by omega))
  have := hav (e - s) (by omega)
  rw [show s + (e - s) = e by omega] at this
  omega

end Couloir

/-! ## D22 : la borne de la recherche est une garantie

La recherche de réparation (`reparer` dans `temporelle.py`) rend une borne inférieure du coût
optimal d'un groupe. Pour que « la politique est à au plus X de l'optimum » soit un résultat,
chaque pièce de cette borne doit être démontrée. On les prend une à une, sur des plans
quelconques `sol : D → Nat → P` (la position de chaque drone à la fin de chaque pas) et une
relation de conflit `conf` (distance < 5) :

* **les divisions sont complètes** : à chaque conflit, la recherche ouvre deux branches ;
  toute solution sans conflit vérifie l'une des deux.
  - `division_point` : a n'est pas en qa au pas u, ou b n'est pas en qb ;
  - `division_zone` : a évite toute la zone de conflit de qb au pas u, ou b n'est pas en qb ;
  - `division_arrivee` : si qb est le but de b (un drone arrivé y reste), b n'est pas en qb
    au pas u, ou a évite la zone de qb à partir de u ;
  - `division_couloir` : D21, généralisé (`couloir_general`) au cas où un seul des deux
    ressort de l'arête avant la fin ;
* **la borne d'un nœud** : chaque drone coûte au moins son meilleur plan sous les contraintes
  du nœud ; des conflits inévitables (cardinaux) sans drone commun ajoutent chacun au moins 1
  (`borne_cardinale`) ;
* **la frontière** : tant que toute solution est sous un nœud ouvert ou coûte au moins la
  meilleure connue, le moindre des deux minore le coût de toute solution (`certificat`).
  Développer un nœud par une division complète (`developper`), écarter un nœud dont la borne
  atteint la meilleure solution (`ecarter`), ou améliorer celle-ci (`ameliorer`) préservent
  cet invariant, qui vaut au départ (`depart`).

Hypothèses qui restent, et ce qu'elles couvrent dans le script :

* le meilleur plan d'un drone sous contraintes est exact (A* dans l'espace-temps, avec la
  distance seule pour heuristique, qui ne surestime jamais) ;
* le « plus tôt » d'un couloir minore le pas où le drone atteint l'autre bout (`plus_tot`
  relâche les contraintes : il ignore qu'un drone arrivé reste sur son but) ;
* non couvert : deux drones face à face dans la même arête qui n'en sortent ni l'un ni
  l'autre avant la fin (tous deux à 100). La division par couloir les exclut ; les autres
  divisions, non. -/

section Garantie

open Classical

variable {D P : Type} (conf : P → P → Prop) (sol : D → Nat → P)

/-- Des plans sans conflit : deux drones distincts ne sont jamais, à la fin d'un même pas, à
des points en conflit. -/
def SansConflitPlans : Prop := ∀ a b, a ≠ b → ∀ t, ¬ conf (sol a t) (sol b t)

variable {conf sol}

/-- **D22, division par points** : au conflit de a (en qa) et b (en qb) au pas u. -/
theorem division_point (h : SansConflitPlans conf sol) {a b : D} (hab : a ≠ b) {u : Nat} {qa qb : P}
    (hq : conf qa qb) : sol a u ≠ qa ∨ sol b u ≠ qb := by
  by_cases h1 : sol a u = qa
  · by_cases h2 : sol b u = qb
    · exact absurd (h1 ▸ h2 ▸ hq) (h a b hab u)
    · exact Or.inr h2
  · exact Or.inl h1

/-- **D22, division par zone** : a évite toute la zone de conflit de qb, ou b n'est pas
en qb. -/
theorem division_zone (h : SansConflitPlans conf sol) {a b : D} (hab : a ≠ b) (u : Nat) (qb : P) :
    ¬ conf (sol a u) qb ∨ sol b u ≠ qb := by
  by_cases hb : sol b u = qb
  · exact Or.inl (fun hc => h a b hab u (hb ▸ hc))
  · exact Or.inr hb

/-- **D22, division à l'arrivée** : g est le but de b, où il reste une fois arrivé. -/
theorem division_arrivee (h : SansConflitPlans conf sol) {a b : D} (hab : a ≠ b) (u : Nat) (g : P)
    (reste : ∀ v, u ≤ v → sol b u = g → sol b v = g) :
    sol b u ≠ g ∨ ∀ v, u ≤ v → ¬ conf (sol a v) g := by
  by_cases hb : sol b u = g
  · exact Or.inr (fun v hv hc => h a b hab v ((reste v hv hb) ▸ hc))
  · exact Or.inl hb

end Garantie

section CouloirGeneral

variable (pa pb : Nat → Int) (L : Int) (ai ao bi bo : Nat) (C : Nat → Prop)

/-- D21 généralisé. `[ai, ao]` est la présence de a dans l'arête (il y entre par le bout 0),
`[bi, bo]` celle de b (il entre par le bout L) ; les positions restent entre 0 et L. Il suffit
que celui dont la présence finit la première soit sorti par l'autre bout : l'autre peut rester
dans l'arête jusqu'à la fin. Pas besoin d'avancer sans reculer : seuls comptent le point de
départ, le point d'arrivée, et l'absence de saut l'un par-dessus l'autre. -/
theorem couloir_general
    (ha0 : pa ai = 0) (hai : ai ≤ ao) (hpa : ∀ t, ai ≤ t → t ≤ ao → 0 ≤ pa t ∧ pa t ≤ L)
    (hb0 : pb bi = L) (hbi : bi ≤ bo) (hpb : ∀ t, bi ≤ t → t ≤ bo → 0 ≤ pb t ∧ pb t ≤ L)
    (haL : ao ≤ bo → pa ao = L) (hbL : bo ≤ ao → pb bo = 0)
    (h_meme : ∀ t, ai ≤ t → t ≤ ao → bi ≤ t → t ≤ bo → pa t = pb t → C t)
    (h_saut : ∀ t, ai ≤ t → t + 1 ≤ ao → bi ≤ t → t + 1 ≤ bo →
      pa t < pb t → pb (t + 1) < pa (t + 1) → C t ∨ C (t + 1))
    (h_libre : ∀ t, ai ≤ t → t ≤ ao → bi ≤ t → t ≤ bo → ¬ C t) :
    ao < bi ∨ bo < ai := by
  apply Classical.byContradiction
  intro hno
  let s := max ai bi
  let e := min ao bo
  have hse : s ≤ e := by omega
  have hdeb : pa s ≤ pb s := by
    by_cases hab : bi ≤ ai
    · have hs : s = ai := by omega
      have := (hpb s (by omega) (by omega)).1
      rw [hs] at this ⊢; rw [ha0]; exact this
    · have hs : s = bi := by omega
      have := (hpa s (by omega) (by omega)).2
      rw [hs] at this ⊢; rw [hb0]; exact this
  have hfin : pb e ≤ pa e := by
    by_cases hab : ao ≤ bo
    · have he : e = ao := by omega
      have := (hpb e (by omega) (by omega)).2
      rw [he] at this ⊢; rw [haL hab]; exact this
    · have he : e = bo := by omega
      have := (hpa e (by omega) (by omega)).1
      rw [he] at this ⊢; rw [hbL (by omega)]; exact this
  have hav : ∀ k, s + k ≤ e → pa (s + k) < pb (s + k) := by
    intro k
    induction k with
    | zero =>
      intro _
      rcases Int.lt_or_eq_of_le hdeb with h | h
      · exact h
      · exact absurd (h_meme s (by omega) (by omega) (by omega) (by omega) h)
          (h_libre s (by omega) (by omega) (by omega) (by omega))
    | succ k ih =>
      intro hk
      have hp := ih (by omega)
      rcases Int.lt_trichotomy (pa (s + k + 1)) (pb (s + k + 1)) with h | h | h
      · exact h
      · exact absurd (h_meme _ (by omega) (by omega) (by omega) (by omega) h)
          (h_libre _ (by omega) (by omega) (by omega) (by omega))
      · rcases h_saut (s + k) (by omega) (by omega) (by omega) (by omega) hp h with hc | hc
        · exact absurd hc (h_libre _ (by omega) (by omega) (by omega) (by omega))
        · exact absurd hc (h_libre _ (by omega) (by omega) (by omega) (by omega))
  have := hav (e - s) (by omega)
  rw [show s + (e - s) = e by omega] at this
  omega

/-- **D22, division par couloir.** La recherche interdit à b l'arête (sens y → x) jusqu'au
pas `min ea H`, ou à a l'arête (sens x → y) jusqu'au pas `min eb H` ; `ea` minore le pas où a
atteint y, `eb` celui où b atteint x, `H` est la fin. Dans une solution sans conflit, si b est
dans l'arête au pas `s` et a au pas `s'`, l'une des deux interdictions est respectée. Les
hypothèses `hea` et `heb` disent : chacun sort au plus tôt à son « plus tôt », ou reste
jusqu'à la fin. -/
theorem division_couloir (ea eb H s s' : Nat)
    (ha0 : pa ai = 0) (hai : ai ≤ ao) (hpa : ∀ t, ai ≤ t → t ≤ ao → 0 ≤ pa t ∧ pa t ≤ L)
    (hb0 : pb bi = L) (hbi : bi ≤ bo) (hpb : ∀ t, bi ≤ t → t ≤ bo → 0 ≤ pb t ∧ pb t ≤ L)
    (haL : ao ≤ bo → pa ao = L) (hbL : bo ≤ ao → pb bo = 0)
    (h_meme : ∀ t, ai ≤ t → t ≤ ao → bi ≤ t → t ≤ bo → pa t = pb t → C t)
    (h_saut : ∀ t, ai ≤ t → t + 1 ≤ ao → bi ≤ t → t + 1 ≤ bo →
      pa t < pb t → pb (t + 1) < pa (t + 1) → C t ∨ C (t + 1))
    (h_libre : ∀ t, ai ≤ t → t ≤ ao → bi ≤ t → t ≤ bo → ¬ C t)
    (hea : min ea H ≤ ao) (heb : min eb H ≤ bo)
    (hs : bi ≤ s) (hs' : ai ≤ s') :
    min ea H < s ∨ min eb H < s' := by
  have := couloir_general pa pb L ai ao bi bo C ha0 hai hpa hb0 hbi hpb haL hbL
    h_meme h_saut h_libre
  omega

end CouloirGeneral

section Frontiere

open Classical

/-- Retirer 1 au coût d'un drone de la liste retire au moins 1 à la somme. -/
theorem somme_retire {D : Type} (L : List D) (c c' : D → Nat) (x : D) (hx : x ∈ L)
    (hc : ∀ d, c' d ≤ c d) (hxc : c' x + 1 ≤ c x) : somme L c' + 1 ≤ somme L c := by
  induction L with
  | nil => cases hx
  | cons d l ih =>
    simp only [somme]
    have hl : somme l c' ≤ somme l c := somme_le l c' c hc
    by_cases hd : d = x
    · subst hd; omega
    · have hx' : x ∈ l := by
        cases hx with
        | head => exact absurd rfl hd
        | tail _ h => exact h
      have := ih hx'
      have := hc d
      omega

/-- Deux conflits sans drone commun. -/
def Disjoints {D : Type} (p q : D × D) : Prop :=
  p.1 ≠ q.1 ∧ p.1 ≠ q.2 ∧ p.2 ≠ q.1 ∧ p.2 ≠ q.2

/-- **D22, borne d'un nœud** : chaque drone coûte au moins `m d` (son meilleur plan sous les
contraintes du nœud). Chaque conflit inévitable (cardinal) de la liste `M` force l'un de ses
deux drones à coûter au moins 1 de plus ; s'ils n'ont aucun drone en commun, la somme des
coûts dépasse celle des `m` d'au moins leur nombre. -/
theorem borne_cardinale {D : Type} (L : List D) (hL : ∀ d, d ∈ L) (m : D → Nat) :
    ∀ (M : List (D × D)) (c : D → Nat), (∀ d, m d ≤ c d) → M.Pairwise Disjoints →
      (∀ p ∈ M, m p.1 + 1 ≤ c p.1 ∨ m p.2 + 1 ≤ c p.2) →
      somme L m + M.length ≤ somme L c := by
  intro M
  induction M with
  | nil => intro c hm _ _; simpa using somme_le L m c hm
  | cons p M ih =>
    intro c hm hdis hcard
    rw [List.pairwise_cons] at hdis
    -- le drone de p qui paie au moins 1
    obtain ⟨x, hx, hxp⟩ : ∃ x, m x + 1 ≤ c x ∧ (x = p.1 ∨ x = p.2) := by
      rcases hcard p (List.mem_cons_self ..) with h | h
      · exact ⟨p.1, h, Or.inl rfl⟩
      · exact ⟨p.2, h, Or.inr rfl⟩
    let c' : D → Nat := fun d => if d = x then c d - 1 else c d
    have hm' : ∀ d, m d ≤ c' d := by
      intro d
      by_cases h : d = x
      · subst h; simp only [c', ite_true]; omega
      · simp only [c', h, ite_false]; exact hm d
    have hcard' : ∀ q ∈ M, m q.1 + 1 ≤ c' q.1 ∨ m q.2 + 1 ≤ c' q.2 := by
      intro q hq
      have hd := hdis.1 q hq
      have h1 : q.1 ≠ x := by
        rcases hxp with h | h <;> rw [h] <;> intro e
        · exact hd.1 e.symm
        · exact hd.2.2.1 e.symm
      have h2 : q.2 ≠ x := by
        rcases hxp with h | h <;> rw [h] <;> intro e
        · exact hd.2.1 e.symm
        · exact hd.2.2.2 e.symm
      simp only [c', h1, h2, ite_false]
      exact hcard q (List.mem_cons_of_mem _ hq)
    have h1 := ih c' hm' hdis.2 hcard'
    have h2 : somme L c' + 1 ≤ somme L c := by
      apply somme_retire L c c' x (hL x)
      · intro d
        by_cases h : d = x
        · subst h; simp only [c', ite_true]; omega
        · simp only [c', h, ite_false]; exact Nat.le_refl _
      · simp only [c', ite_true]; omega
    simp only [List.length_cons]
    omega

variable {N S : Type} (Sol : N → S → Prop) (f : N → Nat) (cout : S → Nat) (racine : S → Prop)

/-- L'invariant de la recherche : toute solution (de la racine) coûte au moins la meilleure
connue `B`, ou se trouve sous un nœud ouvert de la frontière `F`. -/
def Couvre (F : List N) (B : Nat) : Prop :=
  ∀ σ, racine σ → B ≤ cout σ ∨ ∃ n, n ∈ F ∧ Sol n σ

/-- La borne rendue : la meilleure solution connue, ou la moindre borne d'un nœud ouvert. -/
def bas (F : List N) (B : Nat) : Nat := F.foldr (fun n acc => min (f n) acc) B

theorem bas_le_B (F : List N) (B : Nat) : bas f F B ≤ B := by
  induction F with
  | nil => exact Nat.le_refl _
  | cons n F ih => simp only [bas, List.foldr] at ih ⊢; omega

theorem bas_le_f (F : List N) (B : Nat) (n : N) (hn : n ∈ F) : bas f F B ≤ f n := by
  induction F with
  | nil => cases hn
  | cons k F ih =>
    simp only [bas, List.foldr] at ih ⊢
    cases hn with
    | head => omega
    | tail _ h => have := ih h; omega

variable {Sol f cout racine}

/-- **D22, certificat** : si chaque nœud minore le coût de ses solutions, la borne rendue
minore le coût de toute solution, donc l'optimum. -/
theorem certificat (hmin : ∀ n σ, Sol n σ → f n ≤ cout σ) {F : List N} {B : Nat}
    (hinv : Couvre Sol cout racine F B) (σ : S) (hσ : racine σ) : bas f F B ≤ cout σ := by
  rcases hinv σ hσ with h | ⟨n, hn, hs⟩
  · exact Nat.le_trans (bas_le_B f F B) h
  · exact Nat.le_trans (bas_le_f f F B n hn) (hmin n σ hs)

/-- Au départ : la racine seule, et une solution connue (ou une valeur quelconque). -/
theorem depart (n0 : N) (h0 : ∀ σ, racine σ → Sol n0 σ) (B : Nat) :
    Couvre Sol cout racine [n0] B :=
  fun σ hσ => Or.inr ⟨n0, List.mem_singleton.mpr rfl, h0 σ hσ⟩

/-- Développer un nœud par une division complète préserve l'invariant. -/
theorem developper {n : N} {F enfants : List N} {B : Nat}
    (hinv : Couvre Sol cout racine (n :: F) B)
    (hdiv : ∀ σ, Sol n σ → ∃ k, k ∈ enfants ∧ Sol k σ) :
    Couvre Sol cout racine (enfants ++ F) B := by
  intro σ hσ
  rcases hinv σ hσ with h | ⟨k, hk, hs⟩
  · exact Or.inl h
  · cases hk with
    | head =>
      obtain ⟨j, hj, hs'⟩ := hdiv σ hs
      exact Or.inr ⟨j, List.mem_append_left _ hj, hs'⟩
    | tail _ h => exact Or.inr ⟨k, List.mem_append_right _ h, hs⟩

/-- Écarter un nœud dont la borne atteint la meilleure solution connue. -/
theorem ecarter (hmin : ∀ n σ, Sol n σ → f n ≤ cout σ) {n : N} {F : List N} {B : Nat}
    (hinv : Couvre Sol cout racine (n :: F) B) (hB : B ≤ f n) :
    Couvre Sol cout racine F B := by
  intro σ hσ
  rcases hinv σ hσ with h | ⟨k, hk, hs⟩
  · exact Or.inl h
  · cases hk with
    | head => exact Or.inl (Nat.le_trans hB (hmin _ σ hs))
    | tail _ h => exact Or.inr ⟨k, h, hs⟩

/-- Une meilleure solution connue. -/
theorem ameliorer {F : List N} {B B' : Nat} (hinv : Couvre Sol cout racine F B) (h : B' ≤ B) :
    Couvre Sol cout racine F B' := by
  intro σ hσ
  rcases hinv σ hσ with h' | h'
  · exact Or.inl (Nat.le_trans h h')
  · exact Or.inr h'

end Frontiere

/-! ## D23 : ne pas couper le chemin d'un autre, un ordre lexicographique

D20 suppose que le coût d'un drone ne dépend que de son plan. Un drone qui n'a pas de plan qui
arrive coûte déjà le maximum : quand un autre choisit un plan qui finit sur un but placé sur
son seul chemin, sa criticité ne bouge pas, et la somme ne voit pas la coupure. Or la décision
de l'un change ce que l'autre peut encore espérer.

On rend donc la criticité d'un drone dépendante de **tous** les plans, et on ajoute ce qui est
pire que tout surcoût : être **coupé** de son but. Une réparation doit faire baisser, dans
l'ordre, le nombre de drones coupés, puis la somme des criticités (ordre lexicographique).
Couper un drone n'est jamais coopératif tant qu'une autre solution existe.

* `lex_potentiel` : avec un plafond `P` du coût, l'ordre lexicographique est celui d'un seul
  potentiel entier, `coupes · M + somme des criticités`, où `M` dépasse toute somme possible ;
* `somme_criticites23` : la somme des criticités reste le coût total moins les coûts seuls ;
* `reparations23_locales`, `reparations23_progres`, `reparations23_potentiel` : les hypothèses
  de la dynamique ;
* `reparations23_convergent` : une suite finie de réparations mène à un milieu intérieur
  coopératif, avec des plans valides ;
* `stable23_optimal` : si tout groupe est admis, un état valide sans SNC a le moins de drones
  coupés parmi tous les plans valides, et parmi ceux qui en ont autant, le coût total minimal ;
* `optimum23_atteint` : depuis des plans valides, les réparations atteignent cet optimum.

Dans le programme (`temporelle.py`), un drone compte dans `coupes` si son plan réel n'arrive
pas : céder sa place n'a de valeur que si l'autre arrive vraiment, pas s'il garde seulement
une possibilité qu'il n'aura pas le temps d'utiliser. La possibilité (pourrait-il encore
arriver si tous les drones en route s'écartaient ?) sert seulement à choisir qui consulter :
si une réparation coupe un drone de son but, ce drone entre dans le groupe, qui cherche une
solution où il arrive. C'est un choix de groupes (`Admis`), que le théorème laisse libre.

La recherche de groupe minimise ce même potentiel, `coupes * M + somme` : sinon elle écarte des
réparations que la règle accepterait (faire arriver un drone lointain au pas 95 ne fait gagner
que 5 à la somme). Sa première solution fait planifier d'abord les drones dont le plan n'arrive
pas, par marge croissante avant la limite (criticité anticipée) : c'est un ordre, que les
théorèmes laissent libre.

Non couvert : le calcul de chaque réparation (comme en D20) ; l'écart entre cet optimum et
celui du concours : faire arriver un drone de plus peut coûter plus de pas aux autres que ce
qu'il gagne. -/

section Lexico

open Classical

variable {E}

/-- Le cadre : comme `Cadre20`, mais le coût d'un drone et le fait d'être coupé dépendent de
tous les plans ; le coût est plafonné par `P`. -/
structure Cadre23 where
  L       : List E.Drone
  complet : ∀ d, d ∈ L
  c       : (E.Drone → Nat → R.Point) → E.Drone → Nat
  coupe   : (E.Drone → Nat → R.Point) → E.Drone → Bool
  solo    : E.Drone → Nat
  t0      : Nat
  borne   : ∀ x, Valides t0 x → ∀ d, solo d ≤ c x d
  P       : Nat
  plafond : ∀ x d, c x d ≤ P
  Admis   : (E.Drone → Prop) → Prop

variable (K : Cadre23 (E := E))

/-- La criticité d'un drone : son surcoût, qui peut dépendre des plans des autres. -/
def Cadre23.cr (x : E.Drone → Nat → R.Point) (d : E.Drone) : Nat := K.c x d - K.solo d

def Cadre23.somme_cr (x : E.Drone → Nat → R.Point) : Nat := somme K.L (K.cr x)

def Cadre23.total (x : E.Drone → Nat → R.Point) : Nat := somme K.L (K.c x)

/-- Le nombre de drones coupés de leur but. -/
def Cadre23.coupes (x : E.Drone → Nat → R.Point) : Nat :=
  somme K.L (fun d => if K.coupe x d then 1 else 0)

/-- L'ordre lexicographique : moins de drones coupés, puis une somme de criticités plus basse. -/
def Lex (a b a' b' : Nat) : Prop := a < a' ∨ (a = a' ∧ b < b')

/-- Une réparation : le groupe admis replanifie, les plans restent valides, et le couple
(coupés, somme des criticités) baisse dans l'ordre lexicographique. -/
def Cadre23.Reparation (G : E.Drone → Prop) (x y : E.Drone → Nat → R.Point) : Prop :=
  K.Admis G ∧ Valides K.t0 y ∧ (∀ e, ¬ G e → y e = x e) ∧
    Lex (K.coupes y) (K.somme_cr y) (K.coupes x) (K.somme_cr x)

/-- Un majorant strict de toute somme de criticités. -/
def Cadre23.M : Nat := somme K.L (fun _ => K.P) + 1

/-- Le potentiel : les drones coupés pèsent plus que toute somme de criticités. -/
def Cadre23.pot (x : E.Drone → Nat → R.Point) : Nat := K.coupes x * K.M + K.somme_cr x

theorem Cadre23.somme_lt_M (x : E.Drone → Nat → R.Point) : K.somme_cr x < K.M := by
  have h : K.somme_cr x ≤ somme K.L (fun _ => K.P) :=
    somme_le K.L _ _ (fun d => Nat.le_trans (Nat.sub_le _ _) (K.plafond x d))
  unfold Cadre23.M; omega

/-- **D23** : l'ordre lexicographique est celui du potentiel entier `pot`. -/
theorem lex_potentiel (x y : E.Drone → Nat → R.Point)
    (h : Lex (K.coupes y) (K.somme_cr y) (K.coupes x) (K.somme_cr x)) : K.pot y < K.pot x := by
  have hy := K.somme_lt_M y
  unfold Cadre23.pot
  rcases h with h | ⟨he, hs⟩
  · have hm : (K.coupes y + 1) * K.M ≤ K.coupes x * K.M := Nat.mul_le_mul_right _ h
    rw [Nat.succ_mul] at hm
    omega
  · rw [he]; omega

/-- L'environnement : la fonction est l'ensemble des plans ; elle est adéquate si elle est
valide, coupe le moins de drones, et à égalité a le coût total minimal. -/
def Cadre23.env : Environnement where
  Fonction := E.Drone → Nat → R.Point
  adequat x := Valides K.t0 x ∧ ∀ z, Valides K.t0 z →
    K.coupes x ≤ K.coupes z ∧ (K.coupes z = K.coupes x → K.total x ≤ K.total z)

def Cadre23.dyn : Dynamique K.env where
  Agent       := E.Drone
  Signal      := Unit
  Local       := Nat → R.Point
  percoit     := fun _ _ _ => True
  comprend    := fun _ _ _ => True
  conclut     := fun _ _ _ => True
  actionUtile := fun x a _ => ¬ ∃ G y, G a ∧ K.Reparation G x y
  fonction    := fun x => x
  pas         := fun x y => ∃ G, K.Reparation G x y

theorem Cadre23.snc_iff (x : E.Drone → Nat → R.Point) (a : E.Drone) :
    (∃ s, SNC (K.dyn.config x) a s) ↔ ∃ G y, G a ∧ K.Reparation G x y := by
  constructor
  · rintro ⟨_, _, h⟩
    rcases h with h | h | h
    · exact absurd trivial h
    · exact absurd trivial h
    · exact Classical.byContradiction h
  · intro h
    exact ⟨(), trivial, Or.inr (Or.inr (fun hu => hu h))⟩

/-- **D23** : la somme des criticités est le coût total moins la somme des coûts seuls. -/
theorem somme_criticites23 (x : E.Drone → Nat → R.Point) (hx : Valides K.t0 x) :
    K.somme_cr x + somme K.L K.solo = K.total x :=
  somme_sous K.L (K.c x) K.solo (K.borne x hx)

/-- **D23** : seul un drone en SNC change de plan (localité). -/
theorem reparations23_locales : K.dyn.Locale := by
  rintro x y ⟨G, hr⟩ a ha
  refine (K.snc_iff x a).mpr ⟨G, y, ?_, hr⟩
  exact Classical.byContradiction (fun hg => ha (hr.2.2.1 a hg))

/-- **D23** : tant qu'un drone est en SNC, une réparation est possible (progrès). -/
theorem reparations23_progres : K.dyn.Progres := by
  intro x hx
  apply Classical.byContradiction
  intro hno
  apply hx
  intro a s hs
  obtain ⟨G, y, _, hr⟩ := (K.snc_iff x a).mp ⟨s, hs⟩
  exact hno ⟨y, G, hr⟩

/-- **D23** : le potentiel baisse à chaque réparation. -/
theorem reparations23_potentiel : K.dyn.Potentiel K.pot := by
  rintro x y ⟨G, hr⟩
  exact lex_potentiel K x y hr.2.2.2

theorem atteint23_valides : ∀ (x y : E.Drone → Nat → R.Point), K.dyn.Atteint x y →
    Valides K.t0 x → Valides K.t0 y
  | _, _, .refl _, hx => hx
  | _, _, .pas hxy h, _ => atteint23_valides _ _ h (hxy.choose_spec.2.1)

/-- **D23** : depuis des plans valides, une suite finie de réparations mène à des plans
valides où aucun drone n'est en SNC. -/
theorem reparations23_convergent (x : E.Drone → Nat → R.Point) (hx : Valides K.t0 x) :
    ∃ y, K.dyn.Atteint x y ∧ Valides K.t0 y ∧ MilieuInterieurCooperatif (K.dyn.config y) := by
  obtain ⟨y, hy, hc⟩ :=
    Dynamique.convergence (reparations23_progres K) K.pot (reparations23_potentiel K) x
  exact ⟨y, hy, atteint23_valides K x y hy hx, hc⟩

/-- **D23** : si tout groupe est admis, des plans valides sans SNC ont le moins de drones
coupés, et à égalité le coût total minimal, parmi tous les plans valides. -/
theorem stable23_optimal (htous : K.Admis (fun _ => True)) (x : E.Drone → Nat → R.Point)
    (hx : Valides K.t0 x) (hc : MilieuInterieurCooperatif (K.dyn.config x))
    (z : E.Drone → Nat → R.Point) (hz : Valides K.t0 z) :
    K.coupes x ≤ K.coupes z ∧ (K.coupes z = K.coupes x → K.total x ≤ K.total z) := by
  have hno : ¬ Lex (K.coupes z) (K.somme_cr z) (K.coupes x) (K.somme_cr x) := by
    intro hlt
    obtain ⟨a⟩ : Nonempty E.Drone := by
      cases hL : K.L with
      | nil => simp [Lex, Cadre23.coupes, Cadre23.somme_cr, hL, somme] at hlt
      | cons a _ => exact ⟨a⟩
    have hr : K.Reparation (fun _ => True) x z := ⟨htous, hz, fun _ h => absurd trivial h, hlt⟩
    exact hc a () ((K.snc_iff x a).mpr ⟨_, z, trivial, hr⟩).choose_spec
  have h1 := somme_criticites23 K x hx
  have h2 := somme_criticites23 K z hz
  unfold Lex at hno
  refine ⟨by omega, fun he => ?_⟩
  have : K.somme_cr x ≤ K.somme_cr z := by
    apply Classical.byContradiction; intro hlt; exact hno (Or.inr ⟨he, by omega⟩)
  omega

/-- **D23** : depuis des plans valides, si tout groupe est admis, les réparations atteignent
des plans valides qui coupent le moins de drones, au coût total minimal parmi ceux-là. -/
theorem optimum23_atteint (htous : K.Admis (fun _ => True)) (x : E.Drone → Nat → R.Point)
    (hx : Valides K.t0 x) :
    ∃ y, K.dyn.Atteint x y ∧ Valides K.t0 y ∧ ∀ z, Valides K.t0 z →
      K.coupes y ≤ K.coupes z ∧ (K.coupes z = K.coupes y → K.total y ≤ K.total z) := by
  obtain ⟨y, hy, hv, hc⟩ := reparations23_convergent K x hx
  exact ⟨y, hy, hv, stable23_optimal K htous y hv hc⟩

end Lexico

end Drones
end AMAS
