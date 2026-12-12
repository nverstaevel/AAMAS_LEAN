import AMAS.Outils

/-! # Pourquoi aider le plus critique ? Ce que la règle demande comme information

Note : `notes/fondement-axiomatique.md`.

Partout ailleurs, la règle `Criticite.AideCritique` est une hypothèse de conception. Ici, on la regarde comme une
**règle sur les profils de criticités** — quels pas sont permis, d'un profil `u` (avant) à un profil `v` (après) — et
on demande ce qu'une règle doit savoir des criticités pour garantir la terminaison.

Une règle est **bien fondée** quand aucune suite infinie de pas permis n'existe : c'est exactement « toute dynamique
dont les pas respectent la règle termine » (une suite infinie de profils est la dynamique dont l'état est le profil).

* **T1, sans comparaison entre agents, pas de compromis** (`sans_comparaison_pas_de_compromis`). Une règle anonyme qui
  ne lit, pour chaque agent, que le sens de sa variation et sa nullité (chaque agent a son échelle), et qui permet
  d'aider un agent aux dépens d'un autre, ne garantit plus la terminaison. Cas prouvé ici : un agent baisse, un seul
  autre monte, les autres ne bougent pas.
* **T2, la règle des AMAS** (`aide_anonyme`, `aide_oc`, `aide_hammond`, `aide_pas_onc`) est anonyme, ne lit les
  criticités que par comparaisons (une échelle commune suffit, à transformation croissante près), contient les pas de
  Hammond ; mais elle compare les agents entre eux : elle change si chacun change d'échelle. Sa terminaison est
  `Criticite.potentiel_decroit`.
* **T3, la règle est serrée.** Avec `≤` au lieu de `<`, elle tourne en rond (`faible_tourne`), bien qu'elle soit
  anonyme, ordinale et contienne Hammond (`faible_anonyme`, `faible_oc`, `faible_hammond`). La règle duale, « aider le
  moins critique », ne contient pas les pas de Hammond (`duale_pas_hammond`) : c'est l'axiome de Hammond qui sépare la
  règle des AMAS (le leximin) de son contraire.
* **T4, cas strict** (`strict_pas_bien_fondee`). Une règle ordinale qui contient les pas de Hammond et permet un pas où
  un agent monte strictement au-dessus de l'ancien niveau de tous ceux qui baissent ne termine pas.
* **T4 tel qu'énoncé est faux** (`aide_pas_la_plus_grande`). La règle des AMAS à un renommage des agents près
  (`AideAnonyme` : le multi-ensemble des criticités baisse, le leximin anonyme) est ordinale, anonyme, contient Hammond,
  termine (prouvé pour trois agents), et permet un pas hors de la règle des AMAS. -/

namespace AMAS
namespace Fondement

variable {A : Type}

/-- Un profil : la criticité de chaque agent (`0` : coopératif). -/
abbrev Profil (A : Type) := A → Nat

/-- Une règle : les pas permis, d'un profil avant à un profil après. -/
abbrev Regle (A : Type) := Profil A → Profil A → Prop

/-- Bien fondée : aucune suite infinie de pas permis. -/
def BienFondee (R : Regle A) : Prop :=
  ¬ ∃ f : Nat → Profil A, ∀ k, R (f k) (f (k + 1))

/-! ## Les axiomes -/

/-- Anonymat : renommer les agents (par une bijection `σ`, d'inverse `τ`) ne change pas la décision. -/
def Anonyme (R : Regle A) : Prop :=
  ∀ σ τ : A → A, (∀ x, σ (τ x) = x) → (∀ x, τ (σ x) = x) →
    ∀ u v, R u v ↔ R (fun x => u (σ x)) (fun x => v (σ x))

/-- Ordinal comparable : une transformation strictement croissante qui garde zéro, **la même pour tous les agents**,
ne change pas la décision. -/
def OC (R : Regle A) : Prop :=
  ∀ φ : Nat → Nat, (∀ m n, m < n ↔ φ m < φ n) → φ 0 = 0 →
    ∀ u v, R u v ↔ R (fun x => φ (u x)) (fun x => φ (v x))

/-- Deux pas ont, agent par agent, le même sens de variation et la même nullité. -/
def MemeSens (u v u' v' : Profil A) : Prop :=
  ∀ a, (u a < v a ↔ u' a < v' a) ∧ (v a < u a ↔ v' a < u' a) ∧
    (u a = 0 ↔ u' a = 0) ∧ (v a = 0 ↔ v' a = 0)

/-- Ordinal non comparable : la décision ne dépend, pour chaque agent, que du sens de sa variation et de sa nullité.
C'est ce qu'on sait quand chaque agent a sa propre échelle. -/
def ONC (R : Regle A) : Prop :=
  ∀ u v u' v', MemeSens u v u' v' → (R u v ↔ R u' v')

/-- Un pas de Hammond : l'agent `a` baisse ; un seul autre, `b`, peut changer, et reste strictement sous l'ancien
niveau de `a`. Avec `b = a`, c'est une réparation qui ne gêne personne. -/
def PasHammond (u v : Profil A) : Prop :=
  ∃ a b, v a < u a ∧ v b < u a ∧ ∀ c, c ≠ a → c ≠ b → v c = u c

/-- La règle permet tous les pas de Hammond. -/
def ContientHammond (R : Regle A) : Prop :=
  ∀ u v, PasHammond u v → R u v

/-! ## Les règles -/

/-- La règle des AMAS sur les profils (forme globale de `Criticite.AideCritique`) : un agent aidé baisse, et tout agent
qui monte reste strictement sous l'ancien niveau de l'aidé. -/
def Aide : Regle A := fun u v =>
  ∃ a, v a < u a ∧ ∀ b, v b ≤ u b ∨ v b < u a

/-- La même avec une inégalité large. -/
def AideFaible : Regle A := fun u v =>
  ∃ a, v a < u a ∧ ∀ b, v b ≤ u b ∨ v b ≤ u a

/-- La règle duale : parmi les agents qui changent, l'un finit sous l'ancien niveau de tous. C'est aider le **moins**
critique. -/
def Duale : Regle A := fun u v =>
  ∃ a, u a ≠ v a ∧ ∀ c, u c ≠ v c → v a < u c

/-! ## T2 : la règle des AMAS -/

theorem aide_anonyme : Anonyme (A := A) Aide := by
  intro σ τ hστ hτσ u v
  constructor
  · rintro ⟨a, ha, hb⟩
    refine ⟨τ a, by simpa [hστ] using ha, fun b => ?_⟩
    simpa [hστ] using hb (σ b)
  · rintro ⟨a, ha, hb⟩
    refine ⟨σ a, ha, fun b => ?_⟩
    simpa [hστ] using hb (τ b)

/-- Une transformation strictement croissante garde aussi `≤`. -/
theorem le_iff_of_lt_iff {φ : Nat → Nat} (hφ : ∀ m n, m < n ↔ φ m < φ n) (m n : Nat) :
    m ≤ n ↔ φ m ≤ φ n := by
  constructor
  · intro h; exact Nat.le_of_not_lt fun h2 => Nat.not_le_of_lt ((hφ n m).mpr h2) h
  · intro h; exact Nat.le_of_not_lt fun h2 => Nat.not_le_of_lt ((hφ n m).mp h2) h

theorem aide_oc : OC (A := A) Aide := by
  intro φ hφ _ u v
  have le := le_iff_of_lt_iff hφ
  constructor
  · rintro ⟨a, ha, hb⟩
    refine ⟨a, (hφ _ _).mp ha, fun b => ?_⟩
    rcases hb b with h | h
    · exact Or.inl ((le _ _).mp h)
    · exact Or.inr ((hφ _ _).mp h)
  · rintro ⟨a, ha, hb⟩
    refine ⟨a, (hφ _ _).mpr ha, fun b => ?_⟩
    rcases hb b with h | h
    · exact Or.inl ((le _ _).mpr h)
    · exact Or.inr ((hφ _ _).mpr h)

theorem aide_hammond : ContientHammond (A := A) Aide := by
  rintro u v ⟨a, b, ha, hb, hc⟩
  refine ⟨a, ha, fun c => ?_⟩
  by_cases h1 : c = a
  · subst h1; exact Or.inl (Nat.le_of_lt ha)
  by_cases h2 : c = b
  · subst h2; exact Or.inr hb
  · exact Or.inl (Nat.le_of_eq (hc c h1 h2))

/-- Deux agents : `true` vaut `x`, `false` vaut `y`. -/
def deux (x y : Nat) : Profil Bool := fun b => if b then x else y

/-- **La règle des AMAS compare les agents entre eux** : deux pas de même sens, agent par agent, peuvent être l'un
permis, l'autre non. Elle n'est donc pas ONC. -/
theorem aide_pas_onc : ¬ ONC (A := Bool) Aide := by
  intro h
  have hs : MemeSens (deux 3 1) (deux 2 2) (deux 3 1) (deux 2 4) := by
    intro a; cases a <;> simp [deux]
  have h1 : Aide (deux 3 1) (deux 2 2) := by unfold Aide; decide
  have h2 : ¬ Aide (deux 3 1) (deux 2 4) := by unfold Aide; decide
  exact h2 ((h _ _ _ _ hs).mp h1)

/-! ## T3 : la règle est serrée -/

theorem faible_anonyme : Anonyme (A := A) AideFaible := by
  intro σ τ hστ hτσ u v
  constructor
  · rintro ⟨a, ha, hb⟩
    refine ⟨τ a, by simpa [hστ] using ha, fun b => ?_⟩
    simpa [hστ] using hb (σ b)
  · rintro ⟨a, ha, hb⟩
    refine ⟨σ a, ha, fun b => ?_⟩
    simpa [hστ] using hb (τ b)

theorem faible_oc : OC (A := A) AideFaible := by
  intro φ hφ _ u v
  have le := le_iff_of_lt_iff hφ
  constructor
  · rintro ⟨a, ha, hb⟩
    refine ⟨a, (hφ _ _).mp ha, fun b => ?_⟩
    rcases hb b with h | h
    · exact Or.inl ((le _ _).mp h)
    · exact Or.inr ((le _ _).mp h)
  · rintro ⟨a, ha, hb⟩
    refine ⟨a, (hφ _ _).mpr ha, fun b => ?_⟩
    rcases hb b with h | h
    · exact Or.inl ((le _ _).mpr h)
    · exact Or.inr ((le _ _).mpr h)

theorem faible_hammond : ContientHammond (A := A) AideFaible := by
  intro u v h
  obtain ⟨a, ha, hb⟩ := aide_hammond u v h
  exact ⟨a, ha, fun b => (hb b).imp id Nat.le_of_lt⟩

/-- **Avec `≤`, la règle tourne en rond** : `(2, 1) → (1, 2) → (2, 1) → …` -/
theorem faible_tourne : ¬ BienFondee (A := Bool) AideFaible := by
  intro h
  apply h
  refine ⟨fun k => if k % 2 = 0 then deux 2 1 else deux 1 2, fun k => ?_⟩
  have h12 : AideFaible (deux 2 1) (deux 1 2) := by unfold AideFaible; decide
  have h21 : AideFaible (deux 1 2) (deux 2 1) := by unfold AideFaible; decide
  rcases Nat.mod_two_eq_zero_or_one k with hk | hk
  · have : (k + 1) % 2 = 1 := by omega
    simp only [hk, this]; exact h12
  · have : (k + 1) % 2 = 0 := by omega
    simp only [hk, this]; exact h21

/-- **La règle duale ne contient pas les pas de Hammond** : `a : 5 → 4`, `b : 1 → 3` est un pas de Hammond, mais le
plus bas des agents qui changent monte de `1` à `3`. -/
theorem duale_pas_hammond : ¬ ContientHammond (A := Bool) Duale := by
  intro h
  have hh : PasHammond (deux 5 1) (deux 4 3) :=
    ⟨true, false, by decide, by decide, fun c h1 h2 => by cases c <;> simp_all⟩
  have hd : ¬ Duale (deux 5 1) (deux 4 3) := by unfold Duale; decide
  exact hd (h _ _ hh)

/-! ## T1 : sans comparaison entre agents, pas de compromis -/

/-- L'échange des agents `a` et `b`. -/
def echange [DecidableEq A] (a b : A) (x : A) : A :=
  if x = a then b else if x = b then a else x

theorem echange_echange [DecidableEq A] (a b x : A) : echange a b (echange a b x) = x := by
  unfold echange
  by_cases h1 : x = a
  · subst h1; by_cases h2 : b = x <;> simp_all
  · by_cases h2 : x = b
    · subst h2; simp_all
    · simp_all

/-- `u`, avec `a` mis à `x` et `b` à `y`. -/
def fixe [DecidableEq A] (u : Profil A) (a b : A) (x y : Nat) : Profil A :=
  fun c => if c = a then x else if c = b then y else u c

theorem fixe_echange [DecidableEq A] (u : Profil A) {a b : A} (hab : a ≠ b) (x y : Nat) :
    (fun c => fixe u a b x y (echange a b c)) = fixe u a b y x := by
  funext c
  by_cases h1 : c = a
  · simp [fixe, echange, h1, Ne.symm hab]
  · by_cases h2 : c = b
    · simp [fixe, echange, h2, Ne.symm hab]
    · simp [fixe, echange, h1, h2]

/-- **T1 (échange).** Une règle anonyme qui ne lit que le sens de variation et la nullité de chaque agent, et qui
permet d'aider un agent `a` aux dépens d'un autre `b` (les autres ne bougeant pas, personne n'étant à zéro), n'est pas
bien fondée : `(2, 1) → (1, 2) → (2, 1) → …` sur `a` et `b`. Chaque agent ayant son échelle, la règle ne peut pas
distinguer cet échange de son inverse. -/
theorem sans_comparaison_pas_de_compromis [DecidableEq A] (R : Regle A) (hR : ONC R) (han : Anonyme R)
    (u v : Profil A) (a b : A) (hab : a ≠ b) (huv : R u v)
    (ha : v a < u a) (hb : u b < v b) (hc : ∀ c, c ≠ a → c ≠ b → v c = u c)
    (hu : ∀ c, u c ≠ 0) (hv : ∀ c, v c ≠ 0) :
    ¬ BienFondee R := by
  let w := fixe u a b 2 1
  let w' := fixe u a b 1 2
  have hs : MemeSens u v w w' := by
    intro c
    by_cases h1 : c = a
    · have e1 : w c = 2 := by simp [w, fixe, h1]
      have e2 : w' c = 1 := by simp [w', fixe, h1]
      rw [e1, e2]; rw [← h1] at ha
      exact ⟨by omega, by omega, by simp [hu c], by simp [hv c]⟩
    by_cases h2 : c = b
    · have e1 : w c = 1 := by simp [w, fixe, h2, Ne.symm hab]
      have e2 : w' c = 2 := by simp [w', fixe, h2, Ne.symm hab]
      rw [e1, e2]; rw [← h2] at hb
      exact ⟨by omega, by omega, by simp [hu c], by simp [hv c]⟩
    · have e1 : w c = u c := by simp [w, fixe, h1, h2]
      have e2 : w' c = u c := by simp [w', fixe, h1, h2]
      rw [e1, e2, hc c h1 h2]
      exact ⟨Iff.rfl, Iff.rfl, Iff.rfl, Iff.rfl⟩
  have h1 : R w w' := (hR _ _ _ _ hs).mp huv
  have h2 : R w' w := by
    have := (han (echange a b) (echange a b) (echange_echange a b) (echange_echange a b) w w').mp h1
    simp only [w, w', fixe_echange u hab] at this
    exact this
  intro hbf
  apply hbf
  refine ⟨fun k => if k % 2 = 0 then w else w', fun k => ?_⟩
  rcases Nat.mod_two_eq_zero_or_one k with hk | hk
  · have : (k + 1) % 2 = 1 := by omega
    simp only [hk, this]; exact h1
  · have : (k + 1) % 2 = 0 := by omega
    simp only [hk, this]; exact h2

/-! ## T4 : la règle des AMAS est la plus grande (cas strict)

Un pas hors de la règle des AMAS a, pour chaque agent qui baisse, un agent qui monte au moins à son ancien niveau. Le
**cas strict** : un même agent `s` monte strictement au-dessus de l'ancien niveau de tous ceux qui baissent. Alors une
règle ordinale qui contient les pas de Hammond et permet ce pas ne termine pas : on revient au départ par des pas de
Hammond. -/

/-- Suites finies de pas d'une règle. -/
inductive Chemin (R : Regle A) : Profil A → Profil A → Prop
  | refl (x : Profil A) : Chemin R x x
  | pas {x y z : Profil A} : R x y → Chemin R y z → Chemin R x z

theorem Chemin.trans {R : Regle A} {x y z : Profil A} (h1 : Chemin R x y) (h2 : Chemin R y z) :
    Chemin R x z := by
  induction h1 with
  | refl => exact h2
  | pas h _ ih => exact .pas h (ih h2)

theorem Chemin.mono {R S : Regle A} (h : ∀ u v, R u v → S u v) {x y : Profil A} (c : Chemin R x y) :
    Chemin S x y := by
  induction c with
  | refl => exact .refl _
  | pas h1 _ ih => exact .pas (h _ _ h1) ih

/-- **Un cycle empêche la terminaison** : un pas de `x` à `y`, puis un chemin de `y` à `x`. -/
theorem cycle_pas_bien_fondee {R : Regle A} {x y : Profil A} (h1 : R x y) (h2 : Chemin R y x) :
    ¬ BienFondee R := by
  -- `Q p` : on peut faire un pas depuis `p` vers un profil d'où un chemin ramène à `x`.
  let Q : Profil A → Prop := fun p => ∃ z, R p z ∧ Chemin R z x
  have suite : ∀ p, Q p → ∃ z, R p z ∧ Q z := by
    rintro p ⟨z, hz, hc⟩
    refine ⟨z, hz, ?_⟩
    cases hc with
    | refl => exact ⟨y, h1, h2⟩
    | pas h3 h4 => exact ⟨_, h3, h4⟩
  let g : {p // Q p} → {p // Q p} := fun p =>
    ⟨Classical.choose (suite p.1 p.2), (Classical.choose_spec (suite p.1 p.2)).2⟩
  let it : Nat → {p // Q p} := fun k => Nat.rec ⟨x, ⟨y, h1, h2⟩⟩ (fun _ q => g q) k
  intro hbf
  apply hbf
  exact ⟨fun k => (it k).1, fun k => (Classical.choose_spec (suite (it k).1 (it k).2)).1⟩

variable [DecidableEq A]

/-- `p`, avec `c` mis à `x`. -/
def maj (p : Profil A) (c : A) (x : Nat) : Profil A := fun d => if d = c then x else p d

/-- **Réparations seules** : on descend chaque agent à sa cible, un par un. -/
theorem descend (q : Profil A) : ∀ (l : List A) (p : Profil A),
    (∀ c, c ∉ l → p c = q c) → (∀ c, q c ≤ p c) → Chemin PasHammond p q := by
  intro l
  induction l with
  | nil =>
    intro p h _
    have : p = q := funext fun c => h c (by simp)
    subst this; exact .refl _
  | cons c l ih =>
    intro p hl hle
    have hrest : Chemin PasHammond (maj p c (q c)) q := by
      apply ih
      · intro d hd; unfold maj
        by_cases h : d = c
        · simp [h]
        · simp only [h, ite_false]; exact hl d (by simp [h, hd])
      · intro d; unfold maj; by_cases h : d = c
        · simp [h]
        · simp only [h, ite_false]; exact hle d
    by_cases hlt : q c < p c
    · refine .pas ⟨c, c, ?_, ?_, ?_⟩ hrest
      · simp [maj, hlt]
      · simp [maj, hlt]
      · intro d h1 _; simp [maj, h1]
    · have : maj p c (q c) = p := by
        funext d; unfold maj; by_cases h : d = c
        · subst h; simp only [ite_true]; exact Nat.le_antisymm (hle d) (Nat.le_of_not_lt hlt)
        · simp [h]
      rw [this] at hrest; exact hrest

/-- **Remonter en aidant `s`** : chaque pas aide `s` (qui descend d'un cran) et met un agent de la liste à sa cible,
sous l'ancien niveau de `s`. À la fin, `s` descend à sa cible. -/
theorem remonte (q : Profil A) (s : A) : ∀ (l : List A) (p : Profil A), s ∉ l →
    (∀ c, c ∉ l → c ≠ s → p c = q c) → (∀ c, c ∈ l → q c + l.length < p s) →
    q s + l.length ≤ p s → Chemin PasHammond p q := by
  intro l
  induction l with
  | nil =>
    intro p _ hl _ hs
    apply descend q [s] p
    · intro c hc; exact hl c (by simp) (by simpa using hc)
    · intro c; by_cases h : c = s
      · subst h; simpa using hs
      · exact Nat.le_of_eq (hl c (by simp) h).symm
  | cons c l ih =>
    intro p hsl hl hc hs
    have hcs : c ≠ s := fun h => hsl (by simp [h])
    have hsl' : s ∉ l := fun h => hsl (by simp [h])
    let p' : Profil A := maj (maj p s (p s - 1)) c (q c)
    have hp's : p' s = p s - 1 := by simp [p', maj, Ne.symm hcs]
    have hcl := hc c (by simp)
    simp only [List.length_cons] at hcl hs
    have hstep : PasHammond p p' := by
      refine ⟨s, c, ?_, ?_, ?_⟩
      · rw [hp's]; omega
      · simp [p', maj]; omega
      · intro d h1 h2; simp [p', maj, h1, h2]
    refine .pas hstep (ih p' hsl' ?_ ?_ ?_)
    · intro d hd hds
      by_cases h : d = c
      · simp [p', maj, h]
      · simp only [p', maj, h, hds, ite_false]; exact hl d (by simp [h, hd]) hds
    · intro d hd
      have := hc d (by simp [hd]); simp only [List.length_cons] at this
      rw [hp's]; omega
    · rw [hp's]; omega

omit [DecidableEq A] in
/-- Le cas strict est bien hors de la règle des AMAS. -/
theorem strict_hors_aide (u v : Profil A) (s : A) (hs : u s < v s)
    (hD : ∀ a, v a < u a → u a < v s) : ¬ Aide u v := by
  rintro ⟨a, ha, hb⟩
  have := hD a ha
  rcases hb s with h | h <;> omega

/-- Le cas strict, comme propriété d'un pas : un agent `s` monte strictement au-dessus de l'ancien niveau de tous ceux
qui baissent. -/
def Strict (u v : Profil A) : Prop := ∃ s, u s < v s ∧ ∀ a, v a < u a → u a < v s

/-- **Le chemin de retour du cas strict** : après étirement par `k ↦ (n + 1) k`, des pas de Hammond ramènent de `v`
à `u`. -/
theorem strict_chemin (agents : List A) (hagents : ∀ a, a ∈ agents) (u v : Profil A) (hst : Strict u v) :
    Chemin PasHammond (fun c => (agents.length + 1) * v c) (fun c => (agents.length + 1) * u c) := by
  obtain ⟨s, hs, hD⟩ := hst
  let n := agents.length
  let φ : Nat → Nat := fun k => (n + 1) * k
  have hφ : ∀ m k, m < k ↔ φ m < φ k := by
    intro m k; constructor
    · intro h; exact Nat.mul_lt_mul_of_pos_left h (Nat.succ_pos n)
    · intro h; exact Nat.lt_of_mul_lt_mul_left h
  let u' : Profil A := fun c => φ (u c)
  let v' : Profil A := fun c => φ (v c)
  -- les agents qui montaient (sauf `s`) redescendent à leur valeur de départ
  let r : Profil A := fun c => if c ≠ s ∧ u c < v c then u' c else v' c
  have c1 : Chemin PasHammond v' r := by
    apply descend r agents v'
    · intro c hc; exact absurd (hagents c) hc
    · intro c; simp only [r]; split
      · rename_i h; exact Nat.le_of_lt ((hφ _ _).mp h.2)
      · exact Nat.le_refl _
  -- puis les agents qui baissaient remontent, en aidant `s`
  let l := agents.filter fun c => decide (c ≠ s ∧ r c ≠ u' c)
  have hl : ∀ c, c ∈ l ↔ c ≠ s ∧ r c ≠ u' c := by
    intro c; simp [l, List.mem_filter, hagents c]
  have hlen : l.length ≤ n := List.length_filter_le _ _
  have hrs : r s = v' s := by simp [r]
  have c2 : Chemin PasHammond r u' := by
    apply remonte u' s l r
    · intro h; exact ((hl s).mp h).1 rfl
    · intro c hc hcs
      apply Classical.byContradiction; intro h
      exact hc ((hl c).mpr ⟨hcs, h⟩)
    · intro c hc
      obtain ⟨hcs, hne⟩ := (hl c).mp hc
      have hdec : v c < u c := by
        simp only [r] at hne
        by_cases hr : u c < v c
        · simp [hcs, hr] at hne
        · simp only [hcs, hr, ne_eq, not_false_eq_true, true_and, ite_false] at hne
          have : v c ≠ u c := fun h => hne (by simp [v', u', h])
          omega
      have := hD c hdec
      rw [hrs]; simp only [u', v', φ]
      have : (n + 1) * (u c + 1) ≤ (n + 1) * v s := Nat.mul_le_mul_left _ this
      rw [Nat.mul_add] at this; omega
    · rw [hrs]; simp only [u', v', φ]
      have : (n + 1) * (u s + 1) ≤ (n + 1) * v s := Nat.mul_le_mul_left _ hs
      rw [Nat.mul_add] at this; omega
  exact c1.trans c2

omit [DecidableEq A] in
/-- L'étirement `k ↦ (n + 1) k` est une transformation permise par l'OC. -/
theorem etire_oc {R : Regle A} (hoc : OC R) (n : Nat) (u v : Profil A) (h : R u v) :
    R (fun c => (n + 1) * u c) (fun c => (n + 1) * v c) := by
  refine (hoc (fun k => (n + 1) * k) ?_ (by simp) u v).mp h
  intro m k; constructor
  · intro h; exact Nat.mul_lt_mul_of_pos_left h (Nat.succ_pos n)
  · intro h; exact Nat.lt_of_mul_lt_mul_left h

/-- **T4, cas strict.** Une règle ordinale (OC) qui contient les pas de Hammond et permet un pas où un agent `s` monte
strictement au-dessus de l'ancien niveau de tous les agents qui baissent ne termine pas. (`agents` : la liste finie des
agents.) -/
theorem strict_pas_bien_fondee (agents : List A) (hagents : ∀ a, a ∈ agents) (R : Regle A) (hoc : OC R)
    (hH : ContientHammond R) (u v : Profil A) (huv : R u v) (s : A) (hs : u s < v s)
    (hD : ∀ a, v a < u a → u a < v s) : ¬ BienFondee R :=
  cycle_pas_bien_fondee (etire_oc hoc agents.length u v huv)
    ((strict_chemin agents hagents u v ⟨s, hs, hD⟩).mono hH)

omit [DecidableEq A] in
/-- Et un pas qui ne change rien suffit aussi à tourner en rond. -/
theorem immobile_pas_bien_fondee (R : Regle A) (u : Profil A) (h : R u u) : ¬ BienFondee R :=
  cycle_pas_bien_fondee h (.refl u)

/-! ## T4 tel qu'énoncé est faux : la règle des AMAS n'est pas la plus grande

La règle des AMAS suit les agents un par un. Si l'on oublie qui est qui (anonymat), on peut permettre davantage sans
perdre la terminaison : la règle « il existe un renommage des agents après lequel le pas suit la règle des AMAS »
(`AideAnonyme`). C'est faire baisser le **multi-ensemble** des criticités dans l'ordre de Dershowitz et Manna, ou le
vecteur trié dans l'ordre lexicographique : le leximin anonyme du choix social. -/

/-- Le potentiel de `Criticite`, sur des profils : `Σ (n + 1) ^ criticité`. -/
def pot (agents : List A) (u : Profil A) : Nat := somme agents (fun b => (agents.length + 1) ^ u b)

omit [DecidableEq A] in
/-- La règle des AMAS fait baisser le potentiel (même preuve que `Criticite.potentiel_mouvement`). -/
theorem aide_pot (agents : List A) (hagents : ∀ a, a ∈ agents) (u w : Profil A) (h : Aide u w) :
    pot agents w < pot agents u := by
  obtain ⟨a, hdec, hb⟩ := h
  obtain ⟨k, hk⟩ : ∃ k, u a = k + 1 := ⟨u a - 1, by omega⟩
  let B := agents.length + 1
  have hB : 0 < B := Nat.succ_pos _
  have hP : 0 < B ^ k := Nat.pow_pos hB
  have hbound : ∀ b, B ^ w b ≤ B ^ u b + B ^ k := by
    intro b
    rcases hb b with h | h
    · have := Nat.pow_le_pow_right hB h; omega
    · have := Nat.pow_le_pow_right hB (show w b ≤ k by omega); omega
  have haQ : B ^ w a + B ^ (k + 1) ≤ B ^ u a + B ^ k := by
    have := Nat.pow_le_pow_right hB (show w a ≤ k by omega)
    rw [hk]; omega
  have hech := somme_echange agents (fun b => B ^ u b) (fun b => B ^ w b) (B ^ k) (B ^ (k + 1)) a
    (hagents a) hbound haQ
  have hpow : agents.length * B ^ k + B ^ k = B ^ (k + 1) := by
    show agents.length * (agents.length + 1) ^ k + (agents.length + 1) ^ k = (agents.length + 1) ^ (k + 1)
    rw [Nat.pow_succ]
    generalize (agents.length + 1) ^ k = P
    rw [Nat.mul_add, Nat.mul_one, Nat.mul_comm P]
  show somme agents (fun b => B ^ w b) < somme agents (fun b => B ^ u b)
  generalize agents.length * B ^ k = t at *
  generalize B ^ (k + 1) = Q at *
  omega

/-- La règle des AMAS à un renommage près. -/
def AideAnonyme : Regle A := fun u v =>
  ∃ σ τ : A → A, (∀ x, σ (τ x) = x) ∧ (∀ x, τ (σ x) = x) ∧ Aide u (fun x => v (σ x))

omit [DecidableEq A] in
theorem aideAnonyme_contient : ∀ u v : Profil A, Aide u v → AideAnonyme u v :=
  fun _ _ h => ⟨id, id, fun _ => rfl, fun _ => rfl, h⟩

omit [DecidableEq A] in
theorem aideAnonyme_oc : OC (A := A) AideAnonyme := by
  intro φ hφ h0 u v
  constructor
  · rintro ⟨σ, τ, h1, h2, h⟩
    exact ⟨σ, τ, h1, h2, (aide_oc φ hφ h0 u _).mp h⟩
  · rintro ⟨σ, τ, h1, h2, h⟩
    exact ⟨σ, τ, h1, h2, (aide_oc φ hφ h0 u (fun x => v (σ x))).mpr h⟩

omit [DecidableEq A] in
theorem aideAnonyme_anonyme : Anonyme (A := A) AideAnonyme := by
  intro ρ ρ' h1 h2 u v
  constructor
  · rintro ⟨σ, τ, hs, ht, h⟩
    refine ⟨fun x => ρ' (σ (ρ x)), fun x => ρ' (τ (ρ x)), ?_, ?_, ?_⟩
    · intro x; simp [h1, hs, h2]
    · intro x; simp [h1, ht, h2]
    · have := (aide_anonyme ρ ρ' h1 h2 u (fun x => v (σ x))).mp h
      simpa [h1] using this
  · rintro ⟨σ, τ, hs, ht, h⟩
    refine ⟨fun x => ρ (σ (ρ' x)), fun x => ρ (τ (ρ' x)), ?_, ?_, ?_⟩
    · intro x; simp [h2, hs, h1]
    · intro x; simp [h2, ht, h1]
    · have := (aide_anonyme ρ' ρ h2 h1 (fun x => u (ρ x)) (fun x => v (ρ (σ x)))).mp h
      simpa [h1] using this

omit [DecidableEq A] in
theorem aideAnonyme_hammond : ContientHammond (A := A) AideAnonyme :=
  fun u v h => aideAnonyme_contient u v (aide_hammond u v h)

/-! ### Avec trois agents -/

theorem fin3 (x : Fin 3) : x = 0 ∨ x = 1 ∨ x = 2 := by
  revert x; decide

/-- Sur trois agents, une somme ne dépend pas de l'ordre. -/
theorem somme_trois_perm (f : Fin 3 → Nat) (σ τ : Fin 3 → Fin 3) (h : ∀ x, τ (σ x) = x) :
    somme [0, 1, 2] (fun x => f (σ x)) = somme [0, 1, 2] f := by
  have inj : ∀ x y, σ x = σ y → x = y := fun x y e => by rw [← h x, ← h y, e]
  have d01 : σ 0 ≠ σ 1 := fun e => absurd (inj _ _ e) (by decide)
  have d02 : σ 0 ≠ σ 2 := fun e => absurd (inj _ _ e) (by decide)
  have d12 : σ 1 ≠ σ 2 := fun e => absurd (inj _ _ e) (by decide)
  simp only [somme]
  rcases fin3 (σ 0) with e0 | e0 | e0 <;> rcases fin3 (σ 1) with e1 | e1 | e1 <;>
    rcases fin3 (σ 2) with e2 | e2 | e2 <;> simp only [e0, e1, e2] at d01 d02 d12 ⊢ <;>
    first | omega | exact absurd rfl d01 | exact absurd rfl d02 | exact absurd rfl d12

theorem tous3 : ∀ a : Fin 3, a ∈ [0, 1, 2] := by decide

/-- Sur trois agents, la règle anonyme termine : le potentiel ne dépend pas du nom des agents. -/
theorem aideAnonyme_bien_fondee : BienFondee (A := Fin 3) AideAnonyme := by
  rintro ⟨f, hf⟩
  have dec : ∀ k, pot [0, 1, 2] (f (k + 1)) < pot [0, 1, 2] (f k) := by
    intro k
    obtain ⟨σ, τ, _, ht, h⟩ := hf k
    have := aide_pot [0, 1, 2] tous3 _ _ h
    have e := somme_trois_perm (fun b => (List.length [(0 : Fin 3), 1, 2] + 1) ^ f (k + 1) b) σ τ ht
    unfold pot at this ⊢; rw [e] at this; exact this
  have key : ∀ k, pot [0, 1, 2] (f k) + k ≤ pot [0, 1, 2] (f 0) := by
    intro k; induction k with
    | zero => omega
    | succ k ih => have := dec k; omega
  have := key (pot [0, 1, 2] (f 0) + 1); omega

/-- **T4 tel qu'énoncé est faux.** Une règle ordinale, anonyme, qui contient les pas de Hammond et termine, peut
permettre un pas hors de la règle des AMAS : `(5, 5, 1) → (1, 4, 5)`. Le troisième agent monte jusqu'à l'ancien niveau
des deux premiers ; mais, une fois les agents renommés, c'est `(5, 5, 1) → (5, 4, 1)`, où le deuxième est aidé. -/
theorem aide_pas_la_plus_grande :
    ∃ R : Regle (Fin 3), OC R ∧ Anonyme R ∧ ContientHammond R ∧ BienFondee R ∧
      ∃ u v, R u v ∧ ¬ Aide u v := by
  let u : Profil (Fin 3) := fun x => if x = 0 then 5 else if x = 1 then 5 else 1
  let v : Profil (Fin 3) := fun x => if x = 0 then 1 else if x = 1 then 4 else 5
  let σ : Fin 3 → Fin 3 := fun x => if x = 0 then 2 else if x = 1 then 1 else 0
  refine ⟨AideAnonyme, aideAnonyme_oc, aideAnonyme_anonyme, aideAnonyme_hammond, aideAnonyme_bien_fondee,
    u, v, ⟨σ, σ, ?_, ?_, ?_⟩, ?_⟩
  · intro x; rcases fin3 x with e | e | e <;> subst e <;> decide
  · intro x; rcases fin3 x with e | e | e <;> subst e <;> decide
  · refine ⟨1, by decide, fun b => ?_⟩
    rcases fin3 b with e | e | e <;> subst e <;> decide
  · rintro ⟨a, ha, hb⟩
    have h2 := hb 2
    rcases fin3 a with e | e | e <;> subst e <;> revert ha h2 <;> decide

/-! ## T4′ : la version anonyme est la plus grande

Avec des agents interchangeables (anonymat), la règle `AideAnonyme` — faire baisser le multi-ensemble des criticités,
le leximin anonyme — est **exactement** la plus grande règle ordinale qui contient les pas de Hammond et termine.
C'est la traduction, en dynamique, du théorème 4.3 de Gravel, Magdalou et Moyes (2017) : un profil meilleur pour le
leximin s'atteint par permutations, transferts de Hammond et réparations. -/

/-- `σ` et `τ` sont deux bijections inverses. -/
def Bij (σ τ : A → A) : Prop := (∀ x, σ (τ x) = x) ∧ (∀ x, τ (σ x) = x)

omit [DecidableEq A] in
theorem Bij.id : Bij (A := A) (fun x => x) (fun x => x) := ⟨fun _ => rfl, fun _ => rfl⟩

omit [DecidableEq A] in
theorem Bij.symm {σ τ : A → A} (h : Bij σ τ) : Bij τ σ := ⟨h.2, h.1⟩

omit [DecidableEq A] in
theorem Bij.comp {σ τ σ' τ' : A → A} (h : Bij σ τ) (h' : Bij σ' τ') :
    Bij (fun x => σ (σ' x)) (fun x => τ' (τ x)) :=
  ⟨fun x => by simp [h.1, h'.1], fun x => by simp [h.2, h'.2]⟩

theorem Bij.echange (a b : A) : Bij (echange a b) (echange a b) :=
  ⟨echange_echange a b, echange_echange a b⟩

/-! ### Le potentiel ne dépend pas du nom des agents -/

omit [DecidableEq A] in
theorem somme_perm (f : A → Nat) {l₁ l₂ : List A} (h : l₁.Perm l₂) : somme l₁ f = somme l₂ f := by
  induction h with
  | nil => rfl
  | cons x _ ih => simp [somme, ih]
  | swap x y l => simp only [somme]; omega
  | trans _ _ ih1 ih2 => rw [ih1, ih2]

omit [DecidableEq A] in
theorem somme_map (σ : A → A) (g : A → Nat) (l : List A) :
    somme (l.map σ) g = somme l (fun x => g (σ x)) := by
  induction l with
  | nil => rfl
  | cons x l ih => simp [somme, ih]

omit [DecidableEq A] in
theorem pot_perm (agents : List A) (hnd : agents.Nodup) (hagents : ∀ a, a ∈ agents)
    {σ τ : A → A} (hb : Bij σ τ) (u : Profil A) :
    pot agents (fun x => u (σ x)) = pot agents u := by
  unfold pot
  rw [← somme_map σ (fun b => (agents.length + 1) ^ u b)]
  apply somme_perm
  apply (List.perm_ext_iff_of_nodup ?_ hnd).mpr
  · intro x; constructor
    · intro _; exact hagents x
    · intro _; exact List.mem_map.mpr ⟨τ x, hagents _, hb.1 x⟩
  · apply List.Pairwise.map σ _ hnd
    intro a b hab e; apply hab; rw [← hb.2 a, ← hb.2 b, e]

omit [DecidableEq A] in
/-- **La règle anonyme termine**, pour tout ensemble fini d'agents. -/
theorem aideAnonyme_termine (agents : List A) (hnd : agents.Nodup) (hagents : ∀ a, a ∈ agents) :
    BienFondee (A := A) AideAnonyme := by
  rintro ⟨f, hf⟩
  have dec : ∀ k, pot agents (f (k + 1)) < pot agents (f k) := by
    intro k
    obtain ⟨σ, τ, h1, h2, h⟩ := hf k
    have := aide_pot agents hagents _ _ h
    rwa [pot_perm agents hnd hagents ⟨h1, h2⟩] at this
  have key : ∀ k, pot agents (f k) + k ≤ pot agents (f 0) := by
    intro k; induction k with
    | zero => omega
    | succ k ih => have := dec k; omega
  have := key (pot agents (f 0) + 1); omega

/-! ### Aligner deux profils par le haut -/

omit [DecidableEq A] in
theorem argmax (f : A → Nat) : ∀ (L : List A), L ≠ [] → ∃ p, p ∈ L ∧ ∀ x, x ∈ L → f x ≤ f p := by
  intro L
  induction L with
  | nil => intro h; exact absurd rfl h
  | cons a L ih =>
    intro _
    by_cases hL : L = []
    · subst hL; exact ⟨a, by simp, fun x hx => by simp at hx; subst hx; exact Nat.le_refl _⟩
    · obtain ⟨p, hp, hmax⟩ := ih hL
      by_cases hap : f p ≤ f a
      · refine ⟨a, by simp, fun x hx => ?_⟩
        rcases List.mem_cons.mp hx with h | h
        · subst h; exact Nat.le_refl _
        · exact Nat.le_trans (hmax x h) hap
      · refine ⟨p, by simp [hp], fun x hx => ?_⟩
        rcases List.mem_cons.mp hx with h | h
        · subst h; omega
        · exact hmax x h

/-- **Alignement.** Deux profils qui ne diffèrent que sur les agents de `L` sont, à un renommage près : ou bien un pas
de la règle des AMAS, ou bien un pas strict, ou bien égaux. On compare les plus hauts de chaque côté ; à égalité, on
les met face à face et on recommence sur les autres. -/
theorem aligne : ∀ (k : Nat) (L : List A), L.length ≤ k → ∀ u w : Profil A, (∀ x, x ∉ L → w x = u x) →
    (∃ σ τ, Bij σ τ ∧ Aide u (fun x => w (σ x))) ∨ (∃ σ τ, Bij σ τ ∧ Strict u (fun x => w (σ x))) ∨
    (∃ σ τ, Bij σ τ ∧ (fun x => w (σ x)) = u) := by
  intro k
  induction k with
  | zero =>
    intro L hL u w hout
    have : L = [] := List.eq_nil_of_length_eq_zero (by omega)
    subst this
    exact Or.inr (Or.inr ⟨_, _, Bij.id, funext fun x => hout x (by simp)⟩)
  | succ k ih =>
    intro L hL u w hout
    by_cases hL0 : L = []
    · subst hL0
      exact Or.inr (Or.inr ⟨_, _, Bij.id, funext fun x => hout x (by simp)⟩)
    obtain ⟨p, hp, hpmax⟩ := argmax u L hL0
    obtain ⟨q, hq, hqmax⟩ := argmax w L hL0
    have hin : ∀ x, w x ≠ u x → x ∈ L := fun x h =>
      Classical.byContradiction fun hx => h (hout x hx)
    rcases Nat.lt_trichotomy (w q) (u p) with hlt | heq | hgt
    · -- le plus haut de `w` est sous le plus haut de `u` : `p` est aidé
      refine Or.inl ⟨_, _, Bij.id, p, Nat.lt_of_le_of_lt (hqmax p hp) hlt, fun b => ?_⟩
      by_cases hb : b ∈ L
      · exact Or.inr (Nat.lt_of_le_of_lt (hqmax b hb) hlt)
      · exact Or.inl (Nat.le_of_eq (hout b hb))
    · -- égalité : on met `q` en face de `p`, et on recommence sans `p`
      let w' : Profil A := fun x => w (echange p q x)
      let L' := L.filter fun x => decide (x ≠ p)
      have hL' : L'.length ≤ k := by
        have : L'.length < L.length :=
          List.length_filter_lt_length_iff_exists.mpr ⟨p, hp, by simp⟩
        omega
      have hout' : ∀ x, x ∉ L' → w' x = u x := by
        intro x hx
        by_cases hxp : x = p
        · subst hxp; simp [w', echange, heq]
        · have hxL : x ∉ L := fun h => hx (List.mem_filter.mpr ⟨h, by simp [hxp]⟩)
          have hxq : x ≠ q := fun h => hxL (h ▸ hq)
          simp only [w', echange, hxp, hxq, ite_false]; exact hout x hxL
      rcases ih L' hL' u w' hout' with ⟨σ, τ, hb, h⟩ | ⟨σ, τ, hb, h⟩ | ⟨σ, τ, hb, h⟩
      · exact Or.inl ⟨_, _, (Bij.echange p q).comp hb, h⟩
      · exact Or.inr (Or.inl ⟨_, _, (Bij.echange p q).comp hb, h⟩)
      · exact Or.inr (Or.inr ⟨_, _, (Bij.echange p q).comp hb, h⟩)
    · -- le plus haut de `w` dépasse tout `u` : pas strict
      refine Or.inr (Or.inl ⟨_, _, Bij.id, q, Nat.lt_of_le_of_lt (hpmax q hq) hgt, fun a ha => ?_⟩)
      have : a ∈ L := hin a (by simp at ha; omega)
      exact Nat.lt_of_le_of_lt (hpmax a this) hgt

/-! ### Un cycle à un renommage près -/

omit [DecidableEq A] in
theorem Chemin.cas {R : Regle A} {a b : Profil A} (h : Chemin R a b) :
    a = b ∨ ∃ m, R a m ∧ Chemin R m b := by
  cases h with
  | refl => exact Or.inl rfl
  | pas h1 h2 => exact Or.inr ⟨_, h1, h2⟩

omit [DecidableEq A] in
theorem Chemin.renomme {R : Regle A} (han : Anonyme R) {σ τ : A → A} (hb : Bij σ τ) {a b : Profil A}
    (h : Chemin R a b) : Chemin R (fun x => a (σ x)) (fun x => b (σ x)) := by
  induction h with
  | refl => exact .refl _
  | pas h1 _ ih => exact .pas ((han σ τ hb.1 hb.2 _ _).mp h1) ih

omit [DecidableEq A] in
/-- **Un cycle à un renommage près empêche la terminaison**, pour une règle anonyme : un pas de `x` à `y`, puis un
chemin de `y` à `x` renommé. -/
theorem cycle_renomme {R : Regle A} (han : Anonyme R) {x y : Profil A} {π π' : A → A} (hπ : Bij π π')
    (h1 : R x y) (h2 : Chemin R y (fun c => x (π c))) : ¬ BienFondee R := by
  let Q : Profil A → Prop := fun p => ∃ z, R p z ∧ ∃ ρ ρ', Bij ρ ρ' ∧ Chemin R z (fun c => x (ρ c))
  have suite : ∀ p, Q p → ∃ z, R p z ∧ Q z := by
    rintro p ⟨z, hz, ρ, ρ', hρ, hc⟩
    refine ⟨z, hz, ?_⟩
    rcases hc.cas with e | ⟨m, hm, hc'⟩
    · subst e
      refine ⟨fun c => y (ρ c), (han ρ ρ' hρ.1 hρ.2 x y).mp h1, _, _, hπ.comp hρ, ?_⟩
      exact h2.renomme han hρ
    · exact ⟨m, hm, ρ, ρ', hρ, hc'⟩
  let g : {p // Q p} → {p // Q p} := fun p =>
    ⟨Classical.choose (suite p.1 p.2), (Classical.choose_spec (suite p.1 p.2)).2⟩
  let it : Nat → {p // Q p} := fun k => Nat.rec ⟨x, ⟨y, h1, π, π', hπ, h2⟩⟩ (fun _ q => g q) k
  intro hbf
  apply hbf
  exact ⟨fun k => (it k).1, fun k => (Classical.choose_spec (suite (it k).1 (it k).2)).1⟩

/-! ### Le théorème -/

/-- **T4′.** Pour des agents interchangeables, toute règle ordinale (OC), anonyme, qui contient les pas de Hammond et
termine, est contenue dans `AideAnonyme` : un seul pas permis en dehors rend possible une exécution infinie. -/
theorem anonyme_plus_grande (agents : List A) (hagents : ∀ a, a ∈ agents) (R : Regle A) (hoc : OC R)
    (han : Anonyme R) (hH : ContientHammond R) (hbf : BienFondee R) :
    ∀ u v, R u v → AideAnonyme u v := by
  intro u v huv
  apply Classical.byContradiction; intro hna
  let n := agents.length
  rcases aligne agents.length agents (Nat.le_refl _) u v (fun x hx => absurd (hagents x) hx) with
    ⟨σ, τ, hb, h⟩ | ⟨σ, τ, hb, h⟩ | ⟨σ, τ, hb, h⟩
  · exact hna ⟨σ, τ, hb.1, hb.2, h⟩
  · -- pas strict après renommage : retour par Hammond, puis renommage inverse
    have c := ((strict_chemin agents hagents u _ h).mono hH).renomme han hb.symm
    simp only [hb.1] at c
    exact cycle_renomme han hb.symm (etire_oc hoc n u v huv) c hbf
  · -- égalité après renommage : `v` est `u` renommé
    have e : v = fun c => u (τ c) := funext fun c => by rw [← h]; show v c = v (σ (τ c)); rw [hb.1]
    subst e
    exact cycle_renomme han hb.symm huv (.refl _) hbf

/-- **Caractérisation.** Pour un ensemble fini d'agents interchangeables, `AideAnonyme` (le leximin anonyme) est
ordinale, anonyme, contient les pas de Hammond, termine, et contient toute règle qui a ces quatre propriétés. -/
theorem caracterisation (agents : List A) (hnd : agents.Nodup) (hagents : ∀ a, a ∈ agents) :
    OC (A := A) AideAnonyme ∧ Anonyme (A := A) AideAnonyme ∧ ContientHammond (A := A) AideAnonyme ∧
      BienFondee (A := A) AideAnonyme ∧
      ∀ R : Regle A, OC R → Anonyme R → ContientHammond R → BienFondee R → ∀ u v, R u v → AideAnonyme u v :=
  ⟨aideAnonyme_oc, aideAnonyme_anonyme, aideAnonyme_hammond, aideAnonyme_termine agents hnd hagents,
    fun R hoc han hH hbf => anonyme_plus_grande agents hagents R hoc han hH hbf⟩

end Fondement
end AMAS
