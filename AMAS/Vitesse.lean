import AMAS.Criticite

/-! # Nombre de réparations : aider un plus critique *global*

Le potentiel `Σ_b (n+1)^criticité(b)` prouve la terminaison sous la règle
générale `AideCritique`, mais la borne qu'il donne sur le nombre de
réparations est exponentielle. Si l'agent aidé est toujours un plus critique
de **tout** le système, une mesure bien plus petite suffit :

  `n × (criticité maximale) + (nombre d'agents à ce maximum)`

et le nombre de réparations est au plus `n × M`, pour `n` agents de criticité
initiale au plus `M`.

* Le maximum seul ne suffit pas : il ne remonte jamais (`maxi_decroit`), mais
  il peut stagner (`max_seul_stagne`).
* La mesure ci-dessus ne suffit pas pour la règle générale
  (`max_compte_stagne`), et la borne `n × M` y est fausse
  (`regle_generale_depasse`). -/

namespace AMAS

/-! ## Maximum et nombre d'éléments au maximum -/

/-- Maximum d'une mesure sur une liste (0 si elle est vide). -/
def maxi {α : Type} : List α → (α → Nat) → Nat
  | [],     _ => 0
  | b :: l, f => Nat.max (f b) (maxi l f)

/-- Nombre d'éléments de la liste de mesure `m`. -/
def compte {α : Type} : List α → (α → Nat) → Nat → Nat
  | [],     _, _ => 0
  | b :: l, f, m => (if f b = m then 1 else 0) + compte l f m

theorem le_maxi {α : Type} (l : List α) (f : α → Nat) (b : α) (hb : b ∈ l) :
    f b ≤ maxi l f := by
  induction l with
  | nil => cases hb
  | cons c l ih =>
    rcases List.mem_cons.mp hb with rfl | h
    · exact Nat.le_max_left _ _
    · exact Nat.le_trans (ih h) (Nat.le_max_right _ _)

theorem maxi_le {α : Type} (l : List α) (f : α → Nat) (m : Nat)
    (h : ∀ b, f b ≤ m) : maxi l f ≤ m := by
  induction l with
  | nil => exact Nat.zero_le _
  | cons c l ih => exact Nat.max_le.mpr ⟨h c, ih⟩

theorem compte_le {α : Type} (l : List α) (f : α → Nat) (m : Nat) :
    compte l f m ≤ l.length := by
  induction l with
  | nil => exact Nat.le_refl _
  | cons c l ih =>
    simp only [compte, List.length_cons]
    split <;> omega

theorem compte_tous {α : Type} (l : List α) (f : α → Nat) (m : Nat)
    (h : ∀ b ∈ l, f b = m) : compte l f m = l.length := by
  induction l with
  | nil => rfl
  | cons c l ih =>
    have := ih (fun b hb => h b (List.mem_cons_of_mem _ hb))
    have hc := h c (List.mem_cons_self ..)
    simp only [compte, List.length_cons, hc, ite_true]
    omega

theorem compte_mono {α : Type} (l : List α) (f g : α → Nat) (m : Nat)
    (h : ∀ b, g b = m → f b = m) : compte l g m ≤ compte l f m := by
  induction l with
  | nil => exact Nat.le_refl _
  | cons c l ih =>
    have hc := h c
    simp only [compte]
    by_cases hg : g c = m
    · simp only [hg, hc hg, ite_true]
      omega
    · simp only [hg, ite_false]
      omega

theorem compte_strict {α : Type} (l : List α) (f g : α → Nat) (m : Nat)
    (h : ∀ b, g b = m → f b = m) (a : α) (ha : a ∈ l) (hf : f a = m)
    (hg : g a ≠ m) : compte l g m < compte l f m := by
  induction l with
  | nil => cases ha
  | cons c l ih =>
    simp only [compte]
    rcases List.mem_cons.mp ha with rfl | ha'
    · have := compte_mono l f g m h
      simp only [hf, hg, ite_true, ite_false]
      omega
    · have := ih ha'
      have hc := h c
      by_cases hgc : g c = m
      · simp only [hgc, hc hgc, ite_true]
        omega
      · simp only [hgc, ite_false]
        omega

/-- La mesure : `n × maximum + nombre d'éléments au maximum`. -/
def maxCompte {α : Type} (l : List α) (f : α → Nat) : Nat :=
  l.length * maxi l f + compte l f (maxi l f)

theorem maxCompte_ge {α : Type} (l : List α) (f : α → Nat) :
    l.length ≤ maxCompte l f := by
  unfold maxCompte
  by_cases h0 : maxi l f = 0
  · have hc : compte l f (maxi l f) = l.length :=
      compte_tous l f _ (fun b hb => by have := le_maxi l f b hb; omega)
    omega
  · have := Nat.le_mul_of_pos_right l.length (Nat.pos_of_ne_zero h0)
    omega

theorem maxCompte_le {α : Type} (l : List α) (f : α → Nat) (M : Nat)
    (h : ∀ b, f b ≤ M) : maxCompte l f ≤ l.length * M + l.length := by
  unfold maxCompte
  have h1 := Nat.mul_le_mul_left l.length (maxi_le l f M h)
  have h2 := compte_le l f (maxi l f)
  omega

/-- Un pas de la règle d'aide, de la mesure `f` à la mesure `g`, qui aide
l'élément `a`. -/
def Aide {α : Type} (f g : α → Nat) (a : α) : Prop :=
  g a < f a ∧ ∀ b, g b ≤ f b ∨ g b < f a

/-- Sous la règle générale, le maximum ne remonte jamais. -/
theorem maxi_decroit {α : Type} (l : List α) (hl : ∀ b, b ∈ l) (f g : α → Nat)
    (a : α) (h : Aide f g a) : maxi l g ≤ maxi l f := by
  apply maxi_le
  intro b
  have hb := le_maxi l f b (hl b)
  have ha := le_maxi l f a (hl a)
  rcases h.2 b with h' | h' <;> omega

/-- Si l'élément aidé est un plus critique global, la mesure baisse
strictement. -/
theorem maxCompte_decroit {α : Type} (l : List α) (hl : ∀ b, b ∈ l)
    (f g : α → Nat) (a : α) (h : Aide f g a) (hmax : ∀ b, f b ≤ f a) :
    maxCompte l g < maxCompte l f := by
  have hM : maxi l f = f a :=
    Nat.le_antisymm (maxi_le l f _ hmax) (le_maxi l f a (hl a))
  have hle : maxi l g ≤ f a := hM ▸ maxi_decroit l hl f g a h
  have hlt := h.1
  unfold maxCompte
  rw [hM]
  by_cases heq : maxi l g = f a
  · -- le maximum stagne : un élément de moins s'y trouve
    rw [heq]
    have := compte_strict l f g (f a)
      (fun b hb => by
        have := hmax b
        rcases h.2 b with h' | h' <;> omega)
      a (hl a) rfl (by omega)
    omega
  · -- le maximum baisse
    have h1 : l.length * (maxi l g + 1) ≤ l.length * f a :=
      Nat.mul_le_mul_left _ (by omega)
    rw [Nat.mul_add, Nat.mul_one] at h1
    have h2 := compte_le l g (maxi l g)
    have h3 := compte_strict l f g (f a)
      (fun b hb => by
        have := le_maxi l g b (hl b)
        omega)
      a (hl a) rfl (by omega)
    omega

/-! ## Ce qui ne suffit pas (deux agents) -/

/-- Deux agents de criticités `p` et `q`. -/
def deux (p q : Nat) : Bool → Nat := fun b => if b then q else p

/-- Le maximum seul n'est pas un potentiel, même en aidant un plus critique
global : (1,1) → (0,1). -/
theorem max_seul_stagne :
    Aide (deux 1 1) (deux 0 1) false ∧ (∀ b, deux 1 1 b ≤ deux 1 1 false) ∧
      maxi [false, true] (deux 0 1) = maxi [false, true] (deux 1 1) := by
  unfold Aide
  decide

/-- Sous la règle générale, `maxCompte` n'est pas un potentiel :
(1,2) → (0,2) aide un agent qui n'est pas au maximum global. -/
theorem max_compte_stagne :
    Aide (deux 1 2) (deux 0 2) false ∧
      maxCompte [false, true] (deux 0 2) = maxCompte [false, true] (deux 1 2) := by
  unfold Aide
  decide

/-- Sous la règle générale, la borne `n × M` est fausse : avec deux agents de
criticité 2, cinq réparations sont possibles (contre `2 × 2 = 4`). -/
theorem regle_generale_depasse :
    Aide (deux 2 2) (deux 1 2) false ∧ Aide (deux 1 2) (deux 0 2) false ∧
      Aide (deux 0 2) (deux 1 1) true ∧ Aide (deux 1 1) (deux 0 1) false ∧
      Aide (deux 0 1) (deux 0 0) true := by
  unfold Aide
  decide

/-! ## Application à la dynamique -/

namespace Dynamique

variable {E : Environnement} {D : Dynamique E}

/-- `AtteintEn N x y` : `y` est atteint depuis `x` en exactement `N`
réparations. -/
inductive AtteintEn (D : Dynamique E) : Nat → D.Etat → D.Etat → Prop
  | refl (x : D.Etat) : AtteintEn D 0 x x
  | pas {N : Nat} {x y z : D.Etat} :
      D.pas x y → AtteintEn D N y z → AtteintEn D (N + 1) x z

theorem Atteint.en {x y : D.Etat} (h : D.Atteint x y) :
    ∃ N, AtteintEn D N x y := by
  induction h with
  | refl x => exact ⟨0, .refl x⟩
  | pas hxy _ ih =>
    obtain ⟨N, hN⟩ := ih
    exact ⟨N + 1, .pas hxy hN⟩

/-- **Règle globale** : chaque réparation aide un agent de criticité maximale
dans tout le système, sans qu'une hausse atteigne son niveau. -/
def Criticite.AidePlusCritiqueGlobal (C : Criticite D) : Prop :=
  ∀ x y, D.pas x y → ∃ a, Aide (C.cr x) (C.cr y) a ∧ ∀ b, C.cr x b ≤ C.cr x a

/-- La règle globale est un cas particulier de la règle générale. -/
theorem Criticite.globale_generale (C : Criticite D)
    (h : C.AidePlusCritiqueGlobal) : C.AideCritique := fun x y hxy =>
  let ⟨a, ha, _⟩ := h x y hxy
  ⟨a, ha⟩

/-- `n × max + nombre au max` est un potentiel sous la règle globale. -/
theorem Criticite.maxCompte_potentiel (C : Criticite D)
    (h : C.AidePlusCritiqueGlobal) :
    D.Potentiel (fun x => maxCompte C.agents (C.cr x)) := by
  intro x y hxy
  obtain ⟨a, ha, hmax⟩ := h x y hxy
  exact maxCompte_decroit C.agents C.complet _ _ a ha hmax

/-- **Nombre de réparations** : sous la règle globale, toute suite de
réparations issue d'un état de criticités au plus `M` a au plus `n × M`
étapes. -/
theorem Criticite.reparations_bornees (C : Criticite D)
    (h : C.AidePlusCritiqueGlobal) (N M : Nat) (x y : D.Etat)
    (hxy : AtteintEn D N x y) (hM : ∀ a, C.cr x a ≤ M) :
    N ≤ C.agents.length * M := by
  have key : maxCompte C.agents (C.cr y) + N ≤ maxCompte C.agents (C.cr x) := by
    clear hM
    induction hxy with
    | refl x => exact Nat.le_refl _
    | pas hp _ ih =>
      have := C.maxCompte_potentiel h _ _ hp
      simp only at this
      omega
  have h1 := maxCompte_ge C.agents (C.cr y)
  have h2 := maxCompte_le C.agents (C.cr x) M hM
  omega

/-- **Convergence en au plus `n × M` réparations** : progrès + règle
globale. -/
theorem Criticite.convergence_rapide (C : Criticite D) (hp : D.Progres)
    (h : C.AidePlusCritiqueGlobal) (M : Nat) (x : D.Etat)
    (hM : ∀ a, C.cr x a ≤ M) :
    ∃ N y, N ≤ C.agents.length * M ∧ AtteintEn D N x y ∧
      ∀ a, C.cr y a = 0 := by
  obtain ⟨y, hy, hc⟩ := C.convergence hp (C.globale_generale h) x
  obtain ⟨N, hN⟩ := hy.en
  exact ⟨N, y, C.reparations_bornees h N M x y hN hM, hN, hc⟩

end Dynamique

end AMAS
