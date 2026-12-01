/-! # Outils sur les listes (Lean core, sans Mathlib) -/

namespace AMAS

/-- Somme d'une fonction sur une liste (définie ici pour rester en Lean
core, sans Mathlib). -/
def somme {α : Type} : List α → (α → Nat) → Nat
  | [],     _ => 0
  | b :: l, f => f b + somme l f

theorem somme_borne {α : Type} (l : List α) (X Y : α → Nat) (P : Nat)
    (hb : ∀ b, Y b ≤ X b + P) :
    somme l Y ≤ somme l X + l.length * P := by
  induction l with
  | nil => simp [somme]
  | cons b l ih =>
    simp only [somme, List.length_cons, Nat.succ_mul]
    have := hb b
    generalize l.length * P = t at *
    omega

/-- Lemme d'échange : un élément `a` de la liste « paie » `Q`, tous les
autres peuvent gagner au plus `P`. -/
theorem somme_echange {α : Type} (l : List α) (X Y : α → Nat) (P Q : Nat)
    (a : α) (ha : a ∈ l)
    (hb : ∀ b, Y b ≤ X b + P) (haQ : Y a + Q ≤ X a + P) :
    somme l Y + Q ≤ somme l X + l.length * P := by
  induction l with
  | nil => cases ha
  | cons b l ih =>
    simp only [somme, List.length_cons, Nat.succ_mul]
    by_cases hba : b = a
    · subst hba
      have := somme_borne l X Y P hb
      generalize l.length * P = t at *
      omega
    · have ha' : a ∈ l := by
        cases ha with
        | head => exact absurd rfl hba
        | tail _ h => exact h
      have := ih ha'
      have := hb b
      generalize l.length * P = t at *
      omega

/-- Lemme de liste : on choisit l'acteur dont l'agent aidé est le plus
critique. -/
theorem existe_max {α β : Type} (l : List α) (hne : l ≠ [])
    (P : α → β → Prop) (f : β → Nat) (h : ∀ g ∈ l, ∃ a, P g a) :
    ∃ g0 ∈ l, ∃ a0, P g0 a0 ∧ ∀ g ∈ l, ∃ a, P g a ∧ f a ≤ f a0 := by
  induction l with
  | nil => exact absurd rfl hne
  | cons g l ih =>
    obtain ⟨ag, hag⟩ := h g (List.mem_cons_self ..)
    by_cases hl : l = []
    · subst hl
      refine ⟨g, List.mem_cons_self .., ag, hag, fun g' hg' => ?_⟩
      have : g' = g := by simpa using hg'
      subst this
      exact ⟨ag, hag, Nat.le_refl _⟩
    · obtain ⟨g1, hg1, a1, ha1, hmax⟩ :=
        ih hl (fun g' hg' => h g' (List.mem_cons_of_mem _ hg'))
      by_cases hle : f ag ≤ f a1
      · refine ⟨g1, List.mem_cons_of_mem _ hg1, a1, ha1, fun g' hg' => ?_⟩
        rcases List.mem_cons.mp hg' with rfl | hg'
        · exact ⟨ag, hag, hle⟩
        · exact hmax g' hg'
      · refine ⟨g, List.mem_cons_self .., ag, hag, fun g' hg' => ?_⟩
        rcases List.mem_cons.mp hg' with rfl | hg'
        · exact ⟨ag, hag, Nat.le_refl _⟩
        · obtain ⟨a, ha, hfa⟩ := hmax g' hg'
          exact ⟨a, ha, by omega⟩

end AMAS
