import AMAS.Outils
import AMAS.Bornitude

/-! # Patrouille multi-robot

Une flotte de robots patrouille un terrain discrétisé. Chaque case porte son
**oisiveté** : le nombre de cycles depuis le dernier passage d'un robot.
Un seul robot par case. Chaque robot perçoit les cases et les robots à une
distance au plus `ρ` (son rayon de perception).

**Hypothèse de coopération.** Un robot estime qu'un robot qu'il perçoit
se chargera des cases dont il est mieux placé (plus proche, égalité départagée
par le rang). Il ne se considère donc **responsable** que des cases pour
lesquelles il est mieux placé que tous les robots qu'il perçoit, et sa
criticité estimée d'une case est son oisiveté s'il en est responsable, 0
sinon. Il vise la case de criticité estimée maximale.

**Ordonnancement.** Synchrone. Chaque robot propose une case ; il y entre si
elle est libre et s'il est le robot de plus haut rang à la proposer, sinon il
reste sur place.

Propriétés démontrées :
* **P1 sûreté** : jamais deux robots sur la même case (`surete`) ;
* **P2 non-redondance** : deux robots qui se perçoivent ne visent jamais la
  même case (`non_redondance`) ; si chacun ne vise que des cases à distance
  au plus `ρ/2`, c'est vrai pour **toute** paire de robots
  (`non_redondance_globale`) ;
* **P3 absence de blocage** : le pas suivant d'un robot vers sa cible, sur
  un plus court chemin, n'est jamais occupé (`case_suivante_libre`), et
  chaque case ainsi proposée est effectivement occupée au cycle suivant
  (`absence_blocage`). Un robot ne peut attendre que derrière un robot
  prioritaire qui avance.

* **P4 oisiveté bornée** (`oisivete_bornee`) : si, à chaque décision, la
  case la plus oisive est atteinte en au plus `D` cycles (hypothèse de
  service : la règle « aider le plus critique » au niveau de la flotte), alors
  aucune case n'atteint l'oisiveté `(n + 1) × D`, pour `n` cases. Instance de
  `Bornitude.criticite_bornee_delai`. Sans couverture, aucune borne n'existe
  (`sans_couverture_non_bornee`).
* **P4 déduite du protocole** (`service_local`, `oisivete_bornee_locale`) :
  la règle de service n'est plus supposée. Si la perception couvre le terrain,
  que les égalités d'oisiveté sont départagées par une priorité fixe des cases
  et que chaque robot avance sur un plus court chemin vers sa cible, la case
  la plus oisive est visitée en au plus `ρ` cycles, donc aucune case
  n'atteint l'oisiveté `(n + 1) × ρ`.
* **P4 avec perception partielle** : voir `AMAS/PatrouillePartielle.lean`
  (`oisivete_bornee_partielle`).
-/

namespace AMAS
namespace Patrouille

/-- Un terrain : des cases et une distance de plus court chemin. -/
structure Terrain where
  Case : Type
  dist : Case → Case → Nat

/-- La distance est une métrique (symétrie, inégalité triangulaire). -/
def Terrain.Metrique (T : Terrain) : Prop :=
  (∀ a b, T.dist a b = T.dist b a) ∧
  (∀ a b c, T.dist a c ≤ T.dist a b + T.dist b c)

/-- Une flotte : des robots en nombre fini, chacun avec un rang distinct,
et un rayon de perception commun. -/
structure Flotte (T : Terrain) where
  Robot    : Type
  rang     : Robot → Nat
  rang_inj : ∀ r r', rang r = rang r' → r = r'
  robots   : List Robot
  complet  : ∀ r, r ∈ robots
  rho      : Nat

/-- État : position des robots et oisiveté des cases. -/
structure Etat {T : Terrain} (F : Flotte T) where
  pos : F.Robot → T.Case
  ois : T.Case → Nat

variable {T : Terrain} (F : Flotte T)

/-! ## Perception et hypothèse de coopération -/

/-- Le robot `r` perçoit la case `c`. -/
def Percoit (x : Etat F) (r : F.Robot) (c : T.Case) : Prop :=
  T.dist (x.pos r) c ≤ F.rho

/-- Le robot `r` perçoit un autre robot `r'`. -/
def PercoitRobot (x : Etat F) (r r' : F.Robot) : Prop :=
  r' ≠ r ∧ T.dist (x.pos r) (x.pos r') ≤ F.rho

/-- `r` est mieux placé que `r'` pour la case `c` : plus proche, ou à
égale distance et de rang inférieur. -/
def MieuxPlace (x : Etat F) (r r' : F.Robot) (c : T.Case) : Prop :=
  T.dist (x.pos r) c < T.dist (x.pos r') c ∨
  (T.dist (x.pos r) c = T.dist (x.pos r') c ∧ F.rang r < F.rang r')

/-- **Hypothèse de coopération** : `r` se considère responsable de `c` s'il
est mieux placé que tous les robots qu'il perçoit. -/
def Responsable (x : Etat F) (r : F.Robot) (c : T.Case) : Prop :=
  ∀ r', PercoitRobot F x r r' → MieuxPlace F x r r' c

open Classical in
/-- Criticité estimée par `r` : l'oisiveté de la case s'il la perçoit et en
est responsable, 0 sinon. -/
noncomputable def critEstimee (x : Etat F) (r : F.Robot) (c : T.Case) : Nat :=
  if Percoit F x r c ∧ Responsable F x r c then x.ois c else 0

/-- `r` vise `c` : case perçue, dont il est responsable, d'oisiveté positive
et de criticité estimée maximale. -/
def Vise (x : Etat F) (r : F.Robot) (c : T.Case) : Prop :=
  Percoit F x r c ∧ Responsable F x r c ∧ 0 < x.ois c ∧
  ∀ c', critEstimee F x r c' ≤ x.ois c

theorem mieuxPlace_asym (x : Etat F) (r r' : F.Robot) (c : T.Case) :
    ¬ (MieuxPlace F x r r' c ∧ MieuxPlace F x r' r c) := by
  rintro ⟨h1 | ⟨h1, h1'⟩, h2 | ⟨h2, h2'⟩⟩ <;> omega

/-! ## P2 : non-redondance -/

/-- **P2 (locale)** : deux robots distincts qui se perçoivent mutuellement
ne visent jamais la même case. -/
theorem non_redondance (x : Etat F) (r r' : F.Robot) (c : T.Case)
    (hne : r ≠ r')
    (h1 : T.dist (x.pos r) (x.pos r') ≤ F.rho)
    (h2 : T.dist (x.pos r') (x.pos r) ≤ F.rho)
    (hr : Vise F x r c) (hr' : Vise F x r' c) : False := by
  have a := hr.2.1 r' ⟨Ne.symm hne, h1⟩
  have b := hr'.2.1 r ⟨hne, h2⟩
  exact mieuxPlace_asym F x r r' c ⟨a, b⟩

/-- **P2 (globale)** : si la distance est une métrique et que chaque robot ne
vise que des cases à distance au plus `k`, avec `2k ≤ ρ`, alors deux robots
qui visent la même case sont le même robot, qu'ils se perçoivent ou non. -/
theorem non_redondance_globale (hm : T.Metrique) (k : Nat) (hk : 2 * k ≤ F.rho)
    (x : Etat F) (r r' : F.Robot) (c : T.Case)
    (dr : T.dist (x.pos r) c ≤ k) (dr' : T.dist (x.pos r') c ≤ k)
    (hr : Vise F x r c) (hr' : Vise F x r' c) : r = r' := by
  apply Classical.byContradiction
  intro hne
  have t1 := hm.2 (x.pos r) c (x.pos r')
  have t2 := hm.2 (x.pos r') c (x.pos r)
  have s1 := hm.1 c (x.pos r')
  have s2 := hm.1 c (x.pos r)
  exact non_redondance F x r r' c hne (by omega) (by omega) hr hr'

/-! ## P1 : sûreté -/

/-- `r` avance vers la case proposée : elle est libre, et `r` est le robot
de plus haut rang à la proposer. -/
def Avance (x : Etat F) (prop : F.Robot → T.Case) (r : F.Robot) : Prop :=
  (∀ r', x.pos r' ≠ prop r) ∧ (∀ r', prop r' = prop r → F.rang r' ≤ F.rang r)

open Classical in
/-- Nouvelles positions après un cycle synchrone. -/
noncomputable def deplacer (x : Etat F) (prop : F.Robot → T.Case) :
    F.Robot → T.Case :=
  fun r => if Avance F x prop r then prop r else x.pos r

/-- Au plus un robot par case. -/
def SansCollision (pos : F.Robot → T.Case) : Prop :=
  ∀ r r', pos r = pos r' → r = r'

/-- **P1** : quelles que soient les propositions des robots, l'arbitrage
préserve l'absence de collision. -/
theorem surete (x : Etat F) (prop : F.Robot → T.Case)
    (h : SansCollision F x.pos) : SansCollision F (deplacer F x prop) := by
  intro r r' heq
  unfold deplacer at heq
  by_cases hr : Avance F x prop r <;> by_cases hr' : Avance F x prop r'
  · simp only [hr, hr', ite_true] at heq
    have h1 := hr.2 r' heq.symm
    have h2 := hr'.2 r heq
    exact F.rang_inj r r' (by omega)
  · simp only [hr, hr', ite_true, ite_false] at heq
    exact absurd heq.symm (hr.1 r')
  · simp only [hr, hr', ite_true, ite_false] at heq
    exact absurd heq (hr'.1 r)
  · simp only [hr, hr', ite_false] at heq
    exact h r r' heq

/-! ## P3 : absence de blocage -/

/-- Le pas suivant `n` d'un robot vers une case dont il est responsable,
pris sur un plus court chemin, n'est occupé par aucun robot qu'il perçoit :
ce robot serait plus proche de la cible, donc mieux placé. -/
theorem pas_non_occupe_par_percu (x : Etat F) (r b : F.Robot) (c n : T.Case)
    (hresp : Responsable F x r c) (hb : PercoitRobot F x r b)
    (hn : x.pos b = n) (hgeo : T.dist n c + 1 = T.dist (x.pos r) c) : False := by
  have h := hresp b hb
  unfold MieuxPlace at h
  rw [hn] at h
  rcases h with h | ⟨h, _⟩ <;> omega

/-- **Case suivante libre** : si `ρ ≥ 1` et que le pas suivant `n` est voisin
de la position du robot (distance 1) et sur un plus court chemin vers une
case dont il est responsable, alors aucun robot n'occupe `n`. -/
theorem case_suivante_libre (hrho : 1 ≤ F.rho) (x : Etat F) (r : F.Robot)
    (c n : T.Case) (hresp : Responsable F x r c)
    (hadj : T.dist (x.pos r) n = 1)
    (hgeo : T.dist n c + 1 = T.dist (x.pos r) c) :
    ∀ b, x.pos b ≠ n := by
  intro b hb
  by_cases hbr : b = r
  · subst hbr
    rw [hb] at hgeo
    omega
  · refine pas_non_occupe_par_percu F x r b c n hresp ⟨hbr, ?_⟩ hb hgeo
    rw [hb, hadj]
    exact hrho

/-- Progrès local : si une case proposée est libre, un robot y entre au
cycle suivant (le robot de plus haut rang parmi ceux qui la proposent). -/
theorem progres_local (x : Etat F) (prop : F.Robot → T.Case) (r : F.Robot)
    (hlibre : ∀ r', x.pos r' ≠ prop r) :
    ∃ r0, deplacer F x prop r0 = prop r := by
  obtain ⟨r0, _, hq, hmax⟩ := existe_max_sous F.robots (fun g => prop g = prop r)
    F.rang ⟨r, F.complet r, rfl⟩
  have hav : Avance F x prop r0 :=
    ⟨fun r' => by rw [hq]; exact hlibre r',
     fun r' hr' => hmax r' (F.complet r') (hr'.trans hq)⟩
  refine ⟨r0, ?_⟩
  unfold deplacer
  simp only [hav, ite_true]
  exact hq

/-- **P3** : si un robot propose le pas suivant d'un plus court chemin vers
une case dont il est responsable, cette case est occupée au cycle suivant,
quoi que fassent les autres robots (y compris rester immobiles). Le robot
n'est jamais bloqué par un robot immobile : il ne peut attendre que derrière
un robot prioritaire qui entre dans la même case. -/
theorem absence_blocage (hrho : 1 ≤ F.rho) (x : Etat F)
    (prop : F.Robot → T.Case) (r : F.Robot) (cible : T.Case)
    (hresp : Responsable F x r cible)
    (hadj : T.dist (x.pos r) (prop r) = 1)
    (hgeo : T.dist (prop r) cible + 1 = T.dist (x.pos r) cible) :
    ∃ r0, deplacer F x prop r0 = prop r :=
  progres_local F x prop r
    (case_suivante_libre F hrho x r cible (prop r) hresp hadj hgeo)

/-! ## P4 : oisiveté bornée (définition) -/

open Classical in
/-- Mise à jour de l'oisiveté : 0 sur les cases occupées, +1 ailleurs. -/
noncomputable def majOisivete (pos : F.Robot → T.Case) (ois : T.Case → Nat) :
    T.Case → Nat :=
  fun c => if ∃ r, pos r = c then 0 else ois c + 1

/-- **P4 (énoncé)** : le long d'une exécution, aucune case ne dépasse
l'oisiveté `B`. Ce n'est plus une convergence mais une bornitude. -/
def OisiveteBornee (exec : Nat → Etat F) (B : Nat) : Prop :=
  ∀ t c, (exec t).ois c ≤ B

/-! ## P4 : preuve sous hypothèse de service

Une exécution : l'oisiveté suit `majOisivete` à chaque cycle. On ne fixe pas
la façon dont les robots choisissent leurs pas (P1 à P3 la contraignent) ; on
suppose seulement la **règle de service** : à des instants de décision
`s 0 = 0 < s 1 < …`, espacés d'au plus `D` cycles, une case d'oisiveté
maximale à la décision `k` est occupée à la décision `k + 1`. -/

section P4

variable (exec : Nat → Etat F)
  (hmaj : ∀ t, (exec (t + 1)).ois = majOisivete F (exec (t + 1)).pos (exec t).ois)

include hmaj in
/-- Une case gagne au plus un d'oisiveté par cycle. -/
theorem croissance_oisivete (t d : Nat) (c : T.Case) :
    (exec (t + d)).ois c ≤ (exec t).ois c + d := by
  induction d with
  | zero => simp
  | succ d ih =>
    rw [← Nat.add_assoc, hmaj]
    unfold majOisivete
    split <;> omega

include hmaj in
/-- Une case occupée a une oisiveté nulle. -/
theorem occupee_nulle (t : Nat) (r : F.Robot) (c : T.Case)
    (h : (exec (t + 1)).pos r = c) : (exec (t + 1)).ois c = 0 := by
  rw [hmaj]
  unfold majOisivete
  simp only [show ∃ r, (exec (t + 1)).pos r = c from ⟨r, h⟩, ite_true]

/-- Tout instant tombe entre deux décisions successives. -/
theorem entre_decisions (s : Nat → Nat) (hs0 : s 0 = 0) (hs : ∀ k, s k < s (k + 1)) :
    ∀ t, ∃ k, s k ≤ t ∧ t < s (k + 1) := by
  intro t
  induction t with
  | zero => exact ⟨0, by omega, by have := hs 0; omega⟩
  | succ t ih =>
    obtain ⟨k, h1, h2⟩ := ih
    by_cases h : t + 1 < s (k + 1)
    · exact ⟨k, by omega, h⟩
    · exact ⟨k + 1, by omega, by have := hs (k + 1); omega⟩

include hmaj in
/-- **P4 (oisiveté bornée)** : sur un terrain de `n` cases, si à chaque
décision une case d'oisiveté maximale est atteinte avant la décision
suivante, au plus `D` cycles plus tard, aucune case n'atteint jamais
l'oisiveté `(n + 1) × D`. -/
theorem oisivete_bornee (cases : List T.Case) (hc : ∀ c, c ∈ cases)
    (h0 : ∀ c, (exec 0).ois c = 0)
    (D : Nat) (hD : 0 < D) (s : Nat → Nat) (hs0 : s 0 = 0)
    (hs : ∀ k, s k < s (k + 1) ∧ s (k + 1) ≤ s k + D)
    (hserv : ∀ k, ∃ c, (∀ c', (exec (s k)).ois c' ≤ (exec (s k)).ois c) ∧
      ∃ r, (exec (s (k + 1))).pos r = c) :
    OisiveteBornee F exec (cases.length * D + D) := by
  -- l'oisiveté aux instants de décision vérifie le service avec délai
  have hw : ∀ k, ∀ c ∈ cases, (exec (s k)).ois c < cases.length * D := by
    apply Bornitude.criticite_bornee_delai cases D hD (fun k => (exec (s k)).ois)
    · funext c; rw [hs0]; exact h0 c
    · intro k
      obtain ⟨c, hmax, r, hr⟩ := hserv k
      obtain ⟨hlt, hle⟩ := hs k
      refine ⟨c, hc c, fun b _ => hmax b, ?_, ?_⟩
      · have he : s (k + 1) = (s (k + 1) - 1) + 1 := by omega
        show (exec (s (k + 1))).ois c = 0
        rw [he] at hr ⊢
        exact occupee_nulle F exec hmaj _ r c hr
      · intro b
        have := croissance_oisivete F exec hmaj (s k) (s (k + 1) - s k) b
        rw [show s k + (s (k + 1) - s k) = s (k + 1) by omega] at this
        show (exec (s (k + 1))).ois b ≤ (exec (s k)).ois b + D
        omega
  intro t c
  obtain ⟨k, h1, h2⟩ := entre_decisions s hs0 (fun k => (hs k).1) t
  have hg := croissance_oisivete F exec hmaj (s k) (t - s k) c
  rw [show s k + (t - s k) = t by omega] at hg
  have := hw k c (hc c)
  have := (hs k).2
  omega

include hmaj in
/-- Une case qu'aucun robot ne visite voit son oisiveté croître d'un par
cycle. -/
theorem jamais_visitee (c : T.Case) (hj : ∀ t r, (exec (t + 1)).pos r ≠ c) :
    ∀ t, (exec t).ois c = (exec 0).ois c + t := by
  intro t
  induction t with
  | zero => rfl
  | succ t ih =>
    rw [hmaj]
    unfold majOisivete
    have : ¬ ∃ r, (exec (t + 1)).pos r = c := fun ⟨r, hr⟩ => hj t r hr
    simp only [this, ite_false]
    omega

include hmaj in
/-- **P4 (négatif)** : sans couverture, aucune borne n'existe. Une case hors
de portée de tous les robots (par exemple jamais perçue) rend P4 fausse. La
règle de service n'est donc pas une hypothèse de confort : elle est
nécessaire sous une forme ou une autre. -/
theorem sans_couverture_non_bornee (c : T.Case) (hj : ∀ t r, (exec (t + 1)).pos r ≠ c)
    (B : Nat) : ¬ OisiveteBornee F exec B := by
  intro hb
  have h1 := jamais_visitee F exec hmaj c hj (B + 1)
  have h2 := hb (B + 1) c
  omega

end P4

/-! ## P4 : la règle de service déduite du protocole local

On ne suppose plus la règle de service : on la déduit du protocole des
robots, sous quatre hypothèses explicites (`ProtocoleLocal`) :

* **perception globale** : `ρ` couvre le terrain (toute distance est `≤ ρ`) ;
* **séparation** : deux cases à distance 0 sont égales ;
* **départage** : parmi les cases visées d'oisiveté égale, un robot choisit
  celle de plus haute priorité `prio` (sa *cible*) ;
* **pas géodésique** : un robot propose le pas suivant d'un plus court chemin
  vers sa cible.

Argument : les cases non visitées vieillissent toutes d'un par cycle, donc la
case la plus oisive (au sens lexicographique oisiveté puis priorité) le reste
tant qu'elle n'est pas visitée ; le robot le mieux placé pour elle en est
responsable et la vise ; par P3, la case de son pas suivant est occupée au
cycle suivant, par lui ou par un robot prioritaire : la distance minimale
d'un robot à la case baisse d'un à chaque cycle. Elle est donc visitée en au
plus `ρ` cycles. -/

/-- Minimum d'une mesure parmi les éléments d'une liste qui vérifient un
prédicat. -/
theorem existe_min_sous {α : Type} (l : List α) (Q : α → Prop) (f : α → Nat)
    (h : ∃ g ∈ l, Q g) : ∃ g0 ∈ l, Q g0 ∧ ∀ g ∈ l, Q g → f g0 ≤ f g := by
  induction l with
  | nil =>
    obtain ⟨g, hg, _⟩ := h
    cases hg
  | cons a l ih =>
    by_cases hl : ∃ g ∈ l, Q g
    · obtain ⟨g1, hg1, hq1, hm1⟩ := ih hl
      by_cases hqa : Q a ∧ f a < f g1
      · refine ⟨a, List.mem_cons_self .., hqa.1, fun g hg hq => ?_⟩
        rcases List.mem_cons.mp hg with rfl | hg
        · exact Nat.le_refl _
        · have := hm1 g hg hq
          omega
      · refine ⟨g1, List.mem_cons_of_mem _ hg1, hq1, fun g hg hq => ?_⟩
        rcases List.mem_cons.mp hg with rfl | hg
        · have : ¬ f g < f g1 := fun hlt => hqa ⟨hq, hlt⟩
          omega
        · exact hm1 g hg hq
    · obtain ⟨g, hg, hq⟩ := h
      rcases List.mem_cons.mp hg with rfl | hg
      · refine ⟨g, List.mem_cons_self .., hq, fun g' hg' hq' => ?_⟩
        rcases List.mem_cons.mp hg' with rfl | hg'
        · exact Nat.le_refl _
        · exact absurd ⟨g', hg', hq'⟩ hl
      · exact absurd ⟨g, hg, hq⟩ hl

section ServiceLocal

variable (prio : T.Case → Nat)

/-- La cible d'un robot : une case qu'il vise, de plus haute priorité parmi
celles qu'il vise (départage des égalités d'oisiveté). -/
def Cible (x : Etat F) (r : F.Robot) (c : T.Case) : Prop :=
  Vise F x r c ∧ ∀ c', Vise F x r c' → prio c' ≤ prio c

/-- `c` est la case la plus oisive, égalités départagées par la priorité. -/
def LexMax (x : Etat F) (c : T.Case) : Prop :=
  (∀ c', x.ois c' ≤ x.ois c) ∧ ∀ c', x.ois c' = x.ois c → prio c' ≤ prio c

/-- Le protocole local de patrouille et ses hypothèses. -/
structure ProtocoleLocal (exec : Nat → Etat F) (prop : Nat → F.Robot → T.Case) : Prop where
  sep   : ∀ a b, T.dist a b = 0 → a = b
  glob  : ∀ a b, T.dist a b ≤ F.rho
  rho1  : 1 ≤ F.rho
  depl  : ∀ t, (exec (t + 1)).pos = deplacer F (exec t) (prop t)
  maj   : ∀ t, (exec (t + 1)).ois = majOisivete F (exec (t + 1)).pos (exec t).ois
  init  : ∀ c, (exec 0).ois c = 0
  pas   : ∀ t r c, Cible F prio (exec t) r c → 1 ≤ T.dist ((exec t).pos r) c →
            T.dist ((exec t).pos r) (prop t r) = 1 ∧
            T.dist (prop t r) c + 1 = T.dist ((exec t).pos r) c

variable {F} {prio} {exec : Nat → Etat F} {prop : Nat → F.Robot → T.Case}

/-- Une case d'oisiveté positive n'est occupée par aucun robot. -/
theorem positive_libre (P : ProtocoleLocal F prio exec prop) (t : Nat) (c : T.Case)
    (hp : 0 < (exec t).ois c) : ∀ r, (exec t).pos r ≠ c := by
  intro r hr
  cases t with
  | zero => rw [P.init c] at hp; omega
  | succ t =>
    have := occupee_nulle F exec P.maj t r c hr
    omega

/-- Le robot le mieux placé pour la case la plus oisive en fait sa cible. -/
theorem mieux_place_cible (P : ProtocoleLocal F prio exec prop) (t : Nat) (c : T.Case)
    (hlex : LexMax F prio (exec t) c) (hpos : 0 < (exec t).ois c) (r : F.Robot) :
    ∃ b, T.dist ((exec t).pos b) c ≤ T.dist ((exec t).pos r) c ∧
      Cible F prio (exec t) b c := by
  obtain ⟨b1, _, _, hb1⟩ := existe_min_sous F.robots (fun _ => True)
    (fun g => T.dist ((exec t).pos g) c) ⟨r, F.complet r, trivial⟩
  obtain ⟨b, _, hbq, hbmin⟩ := existe_min_sous F.robots
    (fun g => T.dist ((exec t).pos g) c = T.dist ((exec t).pos b1) c) F.rang ⟨b1, F.complet b1, rfl⟩
  have hresp : Responsable F (exec t) b c := by
    intro r' ⟨hne, _⟩
    have hd := hb1 r' (F.complet r') trivial
    by_cases hlt : T.dist ((exec t).pos b) c < T.dist ((exec t).pos r') c
    · exact Or.inl hlt
    · have heq : T.dist ((exec t).pos r') c = T.dist ((exec t).pos b1) c := by
        omega
      have hrg := hbmin r' (F.complet r') heq
      have hrne : F.rang r' ≠ F.rang b := fun h => hne (F.rang_inj _ _ h)
      exact Or.inr ⟨by omega, by omega⟩
  have hper : Percoit F (exec t) b c := P.glob _ _
  have hcrit : ∀ c', critEstimee F (exec t) b c' ≤ (exec t).ois c := by
    intro c'
    unfold critEstimee
    split
    · exact hlex.1 c'
    · exact Nat.zero_le _
  have hvise : Vise F (exec t) b c := ⟨hper, hresp, hpos, hcrit⟩
  refine ⟨b, ?_, hvise, ?_⟩
  · have := hb1 r (F.complet r) trivial
    omega
  · intro c' hv'
    have h1 := hv'.2.2.2 c
    have h2 : critEstimee F (exec t) b c = (exec t).ois c := by
      unfold critEstimee
      simp [hper, hresp]
    have h3 := hlex.1 c'
    exact hlex.2 c' (by omega)

/-- Si la case la plus oisive n'est pas visitée au cycle suivant, elle reste
la plus oisive, et son oisiveté reste positive. -/
theorem lexmax_conserve (P : ProtocoleLocal F prio exec prop) (t : Nat) (c : T.Case)
    (hlex : LexMax F prio (exec t) c) (hnv : ¬ ∃ r, (exec (t + 1)).pos r = c) :
    LexMax F prio (exec (t + 1)) c ∧ 0 < (exec (t + 1)).ois c := by
  have hc : (exec (t + 1)).ois c = (exec t).ois c + 1 := by
    rw [P.maj]
    unfold majOisivete
    simp only [hnv, ite_false]
  have hg : ∀ c', (exec (t + 1)).ois c' ≤ (exec t).ois c' + 1 := fun c' =>
    croissance_oisivete F exec P.maj t 1 c'
  refine ⟨⟨fun c' => ?_, fun c' he => ?_⟩, by omega⟩
  · have := hg c'; have := hlex.1 c'; omega
  · have := hg c'; have := hlex.1 c'
    exact hlex.2 c' (by omega)

/-- La case la plus oisive est visitée en au plus `j` cycles si un robot en
est à distance au plus `j`. -/
theorem visite_en (P : ProtocoleLocal F prio exec prop) (c : T.Case) :
    ∀ j t, LexMax F prio (exec t) c → 0 < (exec t).ois c →
      (∃ r, T.dist ((exec t).pos r) c ≤ j) →
      ∃ t', t < t' ∧ t' ≤ t + j ∧ ∃ r, (exec t').pos r = c := by
  intro j
  induction j with
  | zero =>
    intro t _ hpos ⟨r, hr⟩
    have h0 : T.dist ((exec t).pos r) c = 0 := by omega
    exact absurd (P.sep _ _ h0) (positive_libre P t c hpos r)
  | succ j ih =>
    intro t hlex hpos ⟨r, hr⟩
    obtain ⟨b, hbr, hcib⟩ := mieux_place_cible P t c hlex hpos r
    have hd1 : 1 ≤ T.dist ((exec t).pos b) c := by
      apply Classical.byContradiction
      intro h
      exact positive_libre P t c hpos b (P.sep _ _ (by omega))
    obtain ⟨hadj, hgeo⟩ := P.pas t b c hcib hd1
    obtain ⟨r0, hr0⟩ := absence_blocage F P.rho1 (exec t) (prop t) b c hcib.1.2.1 hadj hgeo
    rw [← P.depl] at hr0
    by_cases hv : ∃ r, (exec (t + 1)).pos r = c
    · exact ⟨t + 1, by omega, by omega, hv⟩
    · obtain ⟨hlex', hpos'⟩ := lexmax_conserve P t c hlex hv
      obtain ⟨t', h1, h2, h3⟩ := ih (t + 1) hlex' hpos'
        ⟨r0, by rw [hr0]; omega⟩
      exact ⟨t', by omega, by omega, h3⟩

/-- **Règle de service, déduite** : à tout instant `t`, une case d'oisiveté
maximale à `t` est occupée à un instant `t'` avec `t < t' ≤ t + ρ`. -/
theorem service_local (P : ProtocoleLocal F prio exec prop)
    (cases : List T.Case) (hc : ∀ c, c ∈ cases) (r0 : F.Robot) (t : Nat) :
    ∃ t', t < t' ∧ t' ≤ t + F.rho ∧
      ∃ c, (∀ c', (exec t).ois c' ≤ (exec t).ois c) ∧ ∃ r, (exec t').pos r = c := by
  have hr1 := P.rho1
  obtain ⟨cm, _, _, hcm⟩ := existe_max_sous cases (fun _ => True) (exec t).ois
    ⟨(exec t).pos r0, hc _, trivial⟩
  obtain ⟨cs, _, hcs, hcsm⟩ := existe_max_sous cases
    (fun c => (exec t).ois c = (exec t).ois cm) prio ⟨cm, hc cm, rfl⟩
  have hmax : ∀ c', (exec t).ois c' ≤ (exec t).ois cs := fun c' => by
    have := hcm c' (hc c') trivial; omega
  have hlex : LexMax F prio (exec t) cs :=
    ⟨hmax, fun c' he => hcsm c' (hc c') (by omega)⟩
  by_cases hz : (exec t).ois cs = 0
  · refine ⟨t + 1, by omega, by omega, (exec (t + 1)).pos r0, fun c' => ?_, r0, rfl⟩
    have := hmax c'; omega
  · obtain ⟨t', h1, h2, h3⟩ := visite_en P cs F.rho t hlex (by omega) ⟨r0, P.glob _ _⟩
    exact ⟨t', h1, h2, cs, hmax, h3⟩

/-- Instants de décision : on itère une fonction « instant suivant ». -/
def iterer (f : Nat → Nat) : Nat → Nat
  | 0 => 0
  | k + 1 => f (iterer f k)

/-- **P4, déduite du protocole local** : sous les hypothèses de
`ProtocoleLocal`, sur un terrain de `n` cases avec au moins un robot, aucune
case n'atteint jamais l'oisiveté `(n + 1) × ρ`. -/
theorem oisivete_bornee_locale (P : ProtocoleLocal F prio exec prop)
    (cases : List T.Case) (hc : ∀ c, c ∈ cases) (r0 : F.Robot) :
    OisiveteBornee F exec (cases.length * F.rho + F.rho) := by
  have hS := service_local P cases hc r0
  let next : Nat → Nat := fun t => Classical.choose (hS t)
  have hnext : ∀ t, t < next t ∧ next t ≤ t + F.rho ∧
      ∃ c, (∀ c', (exec t).ois c' ≤ (exec t).ois c) ∧ ∃ r, (exec (next t)).pos r = c :=
    fun t => Classical.choose_spec (hS t)
  apply oisivete_bornee F exec P.maj cases hc P.init F.rho P.rho1 (iterer next) rfl
  · intro k
    exact ⟨(hnext (iterer next k)).1, (hnext (iterer next k)).2.1⟩
  · intro k
    exact (hnext (iterer next k)).2.2

end ServiceLocal

end Patrouille

/-! ## Instance : grille sans obstacle, distance de Manhattan -/

namespace Patrouille

/-- Écart absolu entre deux entiers naturels. -/
def ecart (i j : Nat) : Nat := (i - j) + (j - i)

/-- Grille infinie à 4-connexité, sans obstacle. -/
def grille : Terrain where
  Case := Nat × Nat
  dist := fun a b => ecart a.1 b.1 + ecart a.2 b.2

theorem grille_metrique : grille.Metrique := by
  constructor
  · intro a b
    show ecart a.1 b.1 + ecart a.2 b.2 = ecart b.1 a.1 + ecart b.2 a.2
    unfold ecart
    omega
  · intro a b c
    show ecart a.1 c.1 + ecart a.2 c.2 ≤
      (ecart a.1 b.1 + ecart a.2 b.2) + (ecart b.1 c.1 + ecart b.2 c.2)
    unfold ecart
    omega

end Patrouille
end AMAS
