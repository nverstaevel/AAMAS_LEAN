import AMAS.Criticite

/-! # Le critère d'Altisen, Corbineau et Devismes

Altisen, Corbineau et Devismes (*A Framework for Certified Self-Stabilization*, LMCS 2017)
démontrent en Coq la terminaison d'algorithmes auto-stabilisants avec une mesure locale à chaque
nœud et l'ordre de Dershowitz et Manna sur les multi-ensembles. Leur critère a deux parties :

* **local** : si la mesure d'un nœud augmente, un autre nœud a changé, et partait de plus haut que
  la nouvelle valeur du premier ;
* **global** : à chaque pas, au moins un nœud change.

`aideCritique_ssi_altisen` : ce critère est **équivalent** à la règle d'aide au plus critique. Le
théorème de terminaison de ce projet n'est donc pas nouveau en tant que tel ; l'interprétation par
la coopération, la règle de voisinage, le progrès et le lien avec l'adéquation lui sont propres. -/

namespace AMAS
namespace Dynamique

variable {E : Environnement} {D : Dynamique E}

/-- Le critère local et le critère global, pour la criticité prise comme mesure. -/
def Criticite.Altisen (C : Criticite D) : Prop :=
  ∀ x y, D.pas x y →
    (∀ p, C.cr x p < C.cr y p → ∃ q, C.cr x q ≠ C.cr y q ∧ C.cr y p < C.cr x q) ∧
    (∃ p, C.cr x p ≠ C.cr y p)

/-- Parmi les agents d'une liste qui ont changé, l'un partait du plus haut. -/
theorem plus_haut_change {α : Type} (f g : α → Nat) : ∀ l : List α, (∃ p ∈ l, f p ≠ g p) →
    ∃ a ∈ l, f a ≠ g a ∧ ∀ q ∈ l, f q ≠ g q → f q ≤ f a
  | [], h => by obtain ⟨p, hp, _⟩ := h; cases hp
  | b :: l, h => by
    by_cases hl : ∃ p ∈ l, f p ≠ g p
    · obtain ⟨a, ha, hne, hmax⟩ := plus_haut_change f g l hl
      by_cases hb : f b ≠ g b ∧ f a < f b
      · refine ⟨b, by simp, hb.1, fun q hq hqne => ?_⟩
        rcases List.mem_cons.mp hq with e | hq
        · rw [e]; exact Nat.le_refl _
        · have := hmax q hq hqne; omega
      · refine ⟨a, List.mem_cons_of_mem _ ha, hne, fun q hq hqne => ?_⟩
        rcases List.mem_cons.mp hq with e | hq
        · rw [e] at hqne ⊢
          exact Nat.le_of_not_lt fun hlt => hb ⟨hqne, hlt⟩
        · exact hmax q hq hqne
    · obtain ⟨p, hp, hne⟩ := h
      have hpb : p = b := by
        rcases List.mem_cons.mp hp with e | hp
        · exact e
        · exact absurd ⟨p, hp, hne⟩ hl
      refine ⟨b, by simp, hpb ▸ hne, fun q hq hqne => ?_⟩
      rcases List.mem_cons.mp hq with e | hq
      · rw [e]; exact Nat.le_refl _
      · exact absurd ⟨q, hq, hqne⟩ hl

/-- **Les deux critères sont équivalents.** -/
theorem Criticite.aideCritique_ssi_altisen (C : Criticite D) : C.AideCritique ↔ C.Altisen := by
  constructor
  · intro h x y hxy
    obtain ⟨a, ha, hb⟩ := h x y hxy
    refine ⟨fun p hp => ⟨a, by omega, ?_⟩, a, by omega⟩
    rcases hb p with h1 | h1
    · omega
    · exact h1
  · intro h x y hxy
    obtain ⟨hloc, p, hp⟩ := h x y hxy
    obtain ⟨a, _, hne, hmax⟩ := plus_haut_change (C.cr x) (C.cr y) C.agents
      ⟨p, C.complet p, hp⟩
    have hbas : ∀ b, C.cr x b < C.cr y b → C.cr y b < C.cr x a := by
      intro b hb
      obtain ⟨q, hq, hlt⟩ := hloc b hb
      have := hmax q (C.complet q) hq
      omega
    refine ⟨a, ?_, fun b => ?_⟩
    · apply Nat.lt_of_not_le
      intro hle
      have := hbas a (by omega)
      omega
    · by_cases hb : C.cr x b < C.cr y b
      · exact Or.inr (hbas b hb)
      · exact Or.inl (Nat.le_of_not_lt hb)

end Dynamique
end AMAS
