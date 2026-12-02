import AMAS.Apprentissage

/-! # Ajuster son comportement, de partie en partie

Une règle du jeu est vraie ou fausse (`Regles`). Une **habitude** est seulement meilleure ou
moins bonne. Entre deux parties, l'équipe essaie un changement d'habitude et le garde s'il
améliore le score. Le changement essayé est celui dont la priorité est la plus grande : le
temps perdu qu'il pourrait réparer, plafonné, plus son attente depuis son dernier essai.

* `jamais_pire` : le score gardé ne baisse jamais.
* `essaye_bientot` : tout changement est essayé dans chaque fenêtre de `B + n` parties, même
  si la criticité se trompe sur ce qui fait perdre du temps. C'est `oubli_borne`.
* `optimum_local` : en un nombre borné de parties, plus aucun changement isolé n'améliore.
* `optimum_local_seulement` : cela peut s'arrêter loin du meilleur comportement. -/

namespace AMAS
namespace Habitudes

open Apprentissage (Suivi oubli_borne)

/-- `h k` sont les habitudes avant la partie `k`, et `c k` le changement essayé. Le score est
celui d'une partie jouée avec ces habitudes ; il ne dépend pas du hasard. -/
structure Ajustement (Hab Chg : Type) (appl : Hab → Chg → Hab) (score : Hab → Nat) where
  h      : Nat → Hab
  c      : Nat → Chg
  garde  : ∀ k, score (h k) < score (appl (h k) (c k)) → h (k + 1) = appl (h k) (c k)
  refuse : ∀ k, score (appl (h k) (c k)) ≤ score (h k) → h (k + 1) = h k

variable {Hab Chg : Type} {appl : Hab → Chg → Hab} {score : Hab → Nat}

/-- **Jamais pire** : une partie ratée ne laisse pas de trace. -/
theorem jamais_pire (A : Ajustement Hab Chg appl score) (k n : Nat) :
    score (A.h k) ≤ score (A.h (k + n)) := by
  induction n with
  | zero => exact Nat.le_refl _
  | succ n ih =>
    refine Nat.le_trans ih ?_
    show score (A.h (k + n)) ≤ score (A.h (k + n + 1))
    by_cases hs : score (A.h (k + n)) < score (appl (A.h (k + n)) (A.c (k + n)))
    · rw [A.garde _ hs]; omega
    · rw [A.refuse _ (by omega)]; exact Nat.le_refl _

/-- Si le score n'a pas bougé sur une période, les habitudes non plus. -/
theorem immobile (A : Ajustement Hab Chg appl score) (k n : Nat)
    (hs : score (A.h (k + n)) = score (A.h k)) : ∀ i, i ≤ n → A.h (k + i) = A.h k := by
  intro i
  induction i with
  | zero => intro _; rfl
  | succ i ih =>
    intro hi
    have e := ih (by omega)
    have h1 := jamais_pire A (k + i + 1) (n - (i + 1))
    have h2 : k + i + 1 + (n - (i + 1)) = k + n := by omega
    rw [h2, hs] at h1
    show A.h (k + i + 1) = A.h k
    by_cases ha : score (A.h (k + i)) < score (appl (A.h (k + i)) (A.c (k + i)))
    · have := A.garde _ ha
      rw [this] at h1
      rw [e] at h1 ha
      omega
    · rw [A.refuse _ (by omega), e]

/-- **Chaque changement est essayé bientôt.** La part apprise de la priorité (le temps perdu)
est plafonnée à `B`, mais peut être fausse : dans toute fenêtre de `B + n` parties, chacun des
`n` changements a été essayé. -/
theorem essaye_bientot (chgs : List Chg) (B : Nat) (S : Suivi chgs 1 B)
    (hT : ∀ k, S.T k = k) (hder : ∀ k x, x ≠ S.c k → S.der (k + 1) x = S.der k x)
    (a : Nat) (x : Chg) (hx : x ∈ chgs) :
    ∃ i, a ≤ i ∧ i < a + (B + chgs.length) ∧ S.c i = x := by
  have hpos : 1 ≤ chgs.length := List.length_pos_of_mem hx
  have h1 := oubli_borne chgs 1 B S (a + (B + chgs.length)) x hx
  rw [hT] at h1
  have key : ∀ k, a < S.der k x → ∃ i, a ≤ i ∧ i < k ∧ S.c i = x := by
    intro k
    induction k with
    | zero =>
      intro h
      have := S.passe 0 x
      rw [hT] at this
      omega
    | succ k ih =>
      intro h
      by_cases hc : x = S.c k
      · have h2 := S.visite k
        rw [hT, ← hc] at h2
        exact ⟨k, by omega, by omega, hc.symm⟩
      · rw [hder k x hc] at h
        obtain ⟨i, h3, h4, h5⟩ := ih h
        exact ⟨i, h3, by omega, h5⟩
  exact key _ (by omega)

/-- **Optimum local** : si le score ne peut dépasser `M`, en au plus `(M + 1) (B + n)` parties,
l'équipe atteint des habitudes qu'aucun changement isolé n'améliore. -/
theorem optimum_local (A : Ajustement Hab Chg appl score) (M : Nat)
    (hM : ∀ h, score h ≤ M) (chgs : List Chg) (B : Nat) (S : Suivi chgs 1 B)
    (hT : ∀ k, S.T k = k) (hder : ∀ k x, x ≠ S.c k → S.der (k + 1) x = S.der k x)
    (hc : ∀ k, A.c k = S.c k) :
    ∃ k, k ≤ (M + 1) * (B + chgs.length) ∧
      ∀ x ∈ chgs, score (appl (A.h k) x) ≤ score (A.h k) := by
  let W := B + chgs.length
  apply Classical.byContradiction
  intro hn
  have monte : ∀ j, j ≤ M + 1 → j ≤ score (A.h (j * W)) := by
    intro j
    induction j with
    | zero => intro _; exact Nat.zero_le _
    | succ j ih =>
      intro hj
      have h1 := ih (by omega)
      have h2 := jamais_pire A (j * W) W
      have e : (j + 1) * W = j * W + W := Nat.succ_mul j W
      rw [e]
      by_cases hs : score (A.h (j * W + W)) = score (A.h (j * W))
      · exfalso
        apply hn
        refine ⟨j * W, Nat.mul_le_mul_right _ (by omega), fun x hx => ?_⟩
        obtain ⟨i, hi1, hi2, hi3⟩ := essaye_bientot chgs B S hT hder (j * W) x hx
        have him := immobile A (j * W) W hs
        have e1 := him (i - j * W) (by show _ ≤ B + chgs.length; omega)
        have e2 := him (i - j * W + 1) (by show _ ≤ B + chgs.length; omega)
        have e3 : j * W + (i - j * W) = i := by omega
        have e4 : j * W + (i - j * W + 1) = i + 1 := by omega
        rw [e3] at e1
        rw [e4] at e2
        apply Nat.le_of_not_lt
        intro hlt
        have hci : A.c i = x := (hc i).trans hi3
        have := A.garde i (by rw [e1, hci]; exact hlt)
        rw [e1, e2, hci] at this
        rw [← this] at hlt
        omega
      · omega
  have h1 := monte (M + 1) (Nat.le_refl _)
  have h2 := hM (A.h ((M + 1) * W))
  omega

/-- **Optimum local seulement** : trois comportements, le meilleur à deux changements du
premier, et le passage par celui du milieu fait baisser le score. L'équipe reste au premier.
Il faudrait changer deux habitudes à la fois, donc à plusieurs (`Coalitions`). -/
theorem optimum_local_seulement :
    ∃ (appl : Nat → Bool → Nat) (score : Nat → Nat),
      (∀ x, score (appl 0 x) ≤ score 0) ∧ score 0 < score (appl (appl 0 true) true) := by
  refine ⟨fun h x => if x then h + 1 else h - 1,
    fun h => if h = 0 then 1 else if h = 2 then 2 else 0, ?_, ?_⟩
  · intro x; cases x <;> decide
  · decide

end Habitudes
end AMAS
