import AMAS.Feux

/-!
# Bornitude avec délai de service

Généralisation de `Feux.criticite_bornee` (T3) : le service de l'agent le plus
critique peut prendre jusqu'à `D` pas, pendant lesquels chaque autre agent
gagne au plus `D`. On observe le système aux instants de décision : à chaque
décision, l'agent le plus critique est servi avant la décision suivante.

Résultat (`criticite_bornee_delai`) : aux instants de décision, aucune
criticité n'atteint `n × D`, où `n` est le nombre d'agents. Pour `D = 1`, on
retrouve T3.
-/

namespace AMAS
namespace Bornitude

open Feux

variable {α : Type} (agents : List α)

/-- Entre deux décisions : l'agent `a`, le plus critique à la première, est
servi (criticité 0) à la seconde ; les autres gagnent au plus `D`. -/
def ServiceDelai (D : Nat) (w w' : α → Nat) : Prop :=
  ∃ a ∈ agents, (∀ b ∈ agents, w b ≤ w a) ∧ w' a = 0 ∧ ∀ b, w' b ≤ w b + D

/-- Invariant de comptage : au plus `n - t` agents ont une criticité `≥ t × D`. -/
def InvD (D : Nat) (w : α → Nat) : Prop :=
  ∀ t, t ≤ agents.length →
    compte agents (fun b => decide (t * D ≤ w b)) + t ≤ agents.length

theorem invD_initial (D : Nat) (hD : 0 < D) : InvD agents D (fun _ => 0) := by
  intro t ht
  cases t with
  | zero => simpa using compte_le_length agents _
  | succ t =>
    have : compte agents (fun b => decide ((t + 1) * D ≤ (fun _ => 0) b)) = 0 :=
      compte_zero agents _ (fun b _ => by
        have : (t + 1) * D = t * D + D := Nat.succ_mul t D
        simp only [decide_eq_false_iff_not]
        omega)
    omega

theorem invD_service (D : Nat) (hD : 0 < D) (w w' : α → Nat)
    (h : ServiceDelai agents D w w') (hinv : InvD agents D w) : InvD agents D w' := by
  obtain ⟨a, ha, hmax, ha0, hb⟩ := h
  intro t ht
  cases t with
  | zero => simpa using compte_le_length agents _
  | succ t =>
    have hm : (t + 1) * D = t * D + D := Nat.succ_mul t D
    have hsub : ∀ b, decide ((t + 1) * D ≤ w' b) = true → decide (t * D ≤ w b) = true := by
      intro b hb'
      have := hb b
      simp only [decide_eq_true_eq] at hb' ⊢
      omega
    have hit := hinv t (by omega)
    by_cases hwa : t * D ≤ w a
    · have := compte_lt agents _ _ hsub a ha
        (by simp only [decide_eq_false_iff_not]; omega) (by simp only [decide_eq_true_eq]; exact hwa)
      omega
    · have hnul : compte agents (fun b => decide ((t + 1) * D ≤ w' b)) = 0 := by
        apply compte_zero
        intro b hbm
        have := hmax b hbm
        have := hb b
        simp only [decide_eq_false_iff_not]
        omega
      omega

/-- **Criticité bornée avec délai** : si, entre deux décisions successives,
l'agent le plus critique est servi et les autres gagnent au plus `D`, alors
aux instants de décision toute criticité reste `< n × D`. -/
theorem criticite_bornee_delai (D : Nat) (hD : 0 < D) (f : Nat → α → Nat)
    (h0 : f 0 = fun _ => 0) (hf : ∀ k, ServiceDelai agents D (f k) (f (k + 1))) :
    ∀ k, ∀ b ∈ agents, f k b < agents.length * D := by
  have hinv : ∀ k, InvD agents D (f k) := by
    intro k
    induction k with
    | zero => rw [h0]; exact invD_initial agents D hD
    | succ k ih => exact invD_service agents D hD _ _ (hf k) ih
  intro k b hb
  apply Classical.byContradiction
  intro hn
  have h1 := compte_pos agents (fun c => decide (agents.length * D ≤ f k c)) b hb
    (by simp only [decide_eq_true_eq]; omega)
  have := hinv k agents.length (Nat.le_refl _)
  omega

/-- T3 est le cas `D = 1`. -/
theorem criticite_bornee_T3 (f : Nat → α → Nat) (h0 : f 0 = fun _ => 0)
    (hf : ∀ k, ServiceDelai agents 1 (f k) (f (k + 1))) :
    ∀ k, ∀ b ∈ agents, f k b < agents.length := by
  intro k b hb
  have := criticite_bornee_delai agents 1 (by decide) f h0 hf k b hb
  simpa using this

end Bornitude
end AMAS
