import AMAS.Outils

/-! # Évolution : des agents créés et supprimés

Le cadre suppose un ensemble fixe d'agents. Ici, l'état est une **liste** d'agents,
chacun avec sa criticité, et une réparation peut en changer le nombre :

* **remplacer** un agent par au plus `B` agents, tous moins critiques que lui (une
  scission, une suppression) ;
* **fusionner** deux agents en un seul, pas plus critique que le plus critique des
  deux.

C'est l'ordre multi-ensemble de Dershowitz–Manna, où le nombre d'agents varie.
`evolution_termine` : aucune suite infinie de telles réparations. Le potentiel est
`Σ (B + 1) ^ criticité` ; la base dépend du nombre d'agents créés par pas, plus du
nombre total d'agents. -/

namespace AMAS
namespace Evolution

variable {α : Type}

/-- Une réparation qui peut changer le nombre d'agents. -/
inductive Evol (B : Nat) (cr : α → Nat) : List α → List α → Prop
  | remplace (pre post : List α) (a : α) (L : List α) (hL : L.length ≤ B)
      (h : ∀ b ∈ L, cr b < cr a) : Evol B cr (pre ++ a :: post) (pre ++ L ++ post)
  | fusionne (pre post : List α) (a b c : α) (h : cr c ≤ max (cr a) (cr b)) :
      Evol B cr (pre ++ a :: b :: post) (pre ++ c :: post)

/-- Le potentiel. -/
def potentiel (B : Nat) (cr : α → Nat) (A : List α) : Nat :=
  somme A (fun a => (B + 1) ^ cr a)

theorem somme_append (f : α → Nat) (A C : List α) :
    somme (A ++ C) f = somme A f + somme C f := by
  induction A with
  | nil => simp [somme]
  | cons a A ih => simp only [List.cons_append, somme, ih]; omega

theorem somme_petits (B k : Nat) (cr : α → Nat) (L : List α)
    (h : ∀ b ∈ L, cr b ≤ k) :
    somme L (fun a => (B + 1) ^ cr a) ≤ L.length * (B + 1) ^ k := by
  induction L with
  | nil => simp [somme]
  | cons b L ih =>
    simp only [somme, List.length_cons, Nat.succ_mul]
    have h1 : (B + 1) ^ cr b ≤ (B + 1) ^ k :=
      Nat.pow_le_pow_right (Nat.succ_pos B) (h b (List.mem_cons_self ..))
    have h2 := ih (fun c hc => h c (List.mem_cons_of_mem _ hc))
    omega

theorem evol_decroit (B : Nat) (cr : α → Nat) (A A' : List α) (h : Evol B cr A A') :
    potentiel B cr A' < potentiel B cr A := by
  unfold potentiel
  cases h with
  | remplace pre post a L hL h =>
    rw [somme_append, somme_append, somme_append]
    simp only [somme]
    have key : somme L (fun a => (B + 1) ^ cr a) < (B + 1) ^ cr a := by
      match hk : cr a with
      | 0 =>
        have : L = [] := by
          cases L with
          | nil => rfl
          | cons b L =>
            have := h b (List.mem_cons_self ..)
            omega
        subst this
        simp [somme]
      | k + 1 =>
        have h1 := somme_petits B k cr L (fun b hb => by
          have := h b hb
          omega)
        have h2 := Nat.mul_le_mul_right ((B + 1) ^ k) hL
        have h3 : 0 < (B + 1) ^ k := Nat.pow_pos (Nat.succ_pos B)
        rw [Nat.pow_succ, Nat.mul_add, Nat.mul_one, Nat.mul_comm ((B + 1) ^ k) B]
        omega
    omega
  | fusionne pre post a b c h =>
    rw [somme_append, somme_append]
    simp only [somme]
    have ha : 0 < (B + 1) ^ cr a := Nat.pow_pos (Nat.succ_pos B)
    have hb : 0 < (B + 1) ^ cr b := Nat.pow_pos (Nat.succ_pos B)
    have hc : (B + 1) ^ cr c ≤ (B + 1) ^ cr a ∨ (B + 1) ^ cr c ≤ (B + 1) ^ cr b := by
      by_cases hab : cr a ≤ cr b
      · exact Or.inr (Nat.pow_le_pow_right (Nat.succ_pos B) (by omega))
      · exact Or.inl (Nat.pow_le_pow_right (Nat.succ_pos B) (by omega))
    omega

/-- **Terminaison avec des agents créés et supprimés.** -/
theorem evolution_termine (B : Nat) (cr : α → Nat) (f : Nat → List α) :
    ¬ ∀ n, Evol B cr (f n) (f (n + 1)) := by
  intro hf
  have key : ∀ n, potentiel B cr (f n) + n ≤ potentiel B cr (f 0) := by
    intro n
    induction n with
    | zero => exact Nat.le_refl _
    | succ n ih =>
      have := evol_decroit B cr _ _ (hf n)
      omega
  have := key (potentiel B cr (f 0) + 1)
  omega

end Evolution
end AMAS
