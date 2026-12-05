/-! # Le couplage, à ε près

Dans `Reciproque`, le couplage est qualitatif : un agent juge son action utile
exactement quand la fonction du système est adéquate. En pratique, un agent ne
voit qu'une **criticité locale** `l`, qui approche la vraie perte globale `L`.
Ce module chiffre ce que coûte l'écart.

On dit que `l` et `L` sont **proches à ε** si, pour toute option, elles diffèrent
d'au plus `ε`. Alors :

1. Choisir l'option de plus faible criticité locale perd au plus `2ε` par rapport
   au meilleur choix (`choix_local`), et cette borne est atteinte (`choix_local_serre`).
2. Si un agent ne change d'option que lorsque sa criticité locale baisse d'au
   moins une marge `m > 2ε`, chaque changement baisse la vraie perte d'au moins
   `m - 2ε` (`pas_local_baisse`), et il y a au plus `L₀ / (m - 2ε)` changements
   (`pas_locaux_finis`). Pour `ε = 0`, on retrouve la baisse exacte de `Roles`.
3. Avec une marge `m ≤ 2ε`, un changement permis peut faire monter la vraie perte
   de `2ε - m` (`marge_serre`).
4. Même avec des criticités exactes, aider le plus critique ne baisse pas la
   somme des criticités : elle peut monter autant qu'on veut
   (`aide_critique_hausse_somme`). La règle garantit seulement que la pire
   criticité ne monte jamais (`aide_critique_max`). La règle de `Criticite` fait baisser un
   potentiel où le plus critique pèse plus que tous les autres réunis, pas une
   perte totale.

Illustration mesurée : dans BRASIER, un AMAS à criticités locales perd
3,61 points sur un AMAS qui estime la perte de l'équipe (`docs/brasier.html`).
Rien ici ne dit que les criticités locales du jeu sont proches de la perte : `ε`
y est inconnu. -/

namespace AMAS
namespace Couplage

section Proches

variable {O : Type} (L l : O → Nat)

/-- La criticité locale `l` approche la vraie perte globale `L` à `ε` près. -/
def Proches (ε : Nat) : Prop := ∀ o, l o ≤ L o + ε ∧ L o ≤ l o + ε

/-- **Choix local** : l'option de plus faible criticité locale perd au plus `2ε`
par rapport à n'importe quelle autre. -/
theorem choix_local {ε : Nat} (h : Proches L l ε) {o₀ : O} (hmin : ∀ o, l o₀ ≤ l o) :
    ∀ o, L o₀ ≤ L o + 2 * ε := by
  intro o
  have h₀ := h o₀
  have h₁ := h o
  have h₂ := hmin o
  omega

/-- **La perte de `2ε` est atteinte** : deux options de même criticité locale,
dont l'une perd `2ε` de plus que l'autre. -/
theorem choix_local_serre (ε : Nat) :
    ∃ L l : Bool → Nat, Proches L l ε ∧ (∀ o, l false ≤ l o) ∧
      L false = L true + 2 * ε := by
  refine ⟨fun b => if b then 0 else 2 * ε, fun _ => ε, ?_, ?_, ?_⟩
  · intro o; cases o <;> simp <;> omega
  · intro o; exact Nat.le_refl _
  · simp

/-- **Un pas local avec marge** : si la criticité locale baisse d'au moins `m`,
et `m > 2ε`, la vraie perte baisse d'au moins `m - 2ε`. -/
theorem pas_local_baisse {ε m : Nat} (h : Proches L l ε) (hm : 2 * ε < m) {o o' : O}
    (hp : l o' + m ≤ l o) : L o' + (m - 2 * ε) ≤ L o ∧ L o' < L o := by
  have h₀ := h o
  have h₁ := h o'
  omega

/-- **Les pas locaux s'arrêtent** : après `n` changements, chacun avec une baisse
locale d'au moins `m > 2ε`, la vraie perte a baissé d'au moins `n (m - 2ε)`.
Il y a donc au plus `L₀ / (m - 2ε)` changements. -/
theorem pas_locaux_finis {ε m : Nat} (h : Proches L l ε) (hm : 2 * ε < m) (f : Nat → O)
    (n : Nat) (hs : ∀ k, k < n → l (f (k + 1)) + m ≤ l (f k)) :
    L (f n) + n * (m - 2 * ε) ≤ L (f 0) := by
  induction n with
  | zero => simp
  | succ n ih =>
    have h₁ := ih fun k hk => hs k (by omega)
    have h₂ := (pas_local_baisse L l h hm (hs n (by omega))).1
    rw [Nat.succ_mul]
    generalize n * (m - 2 * ε) = t at *
    omega

/-- Couplage exact : toute baisse locale est une baisse de la vraie perte. -/
theorem couplage_exact (h : Proches L l 0) {o o' : O} (hp : l o' < l o) : L o' < L o :=
  (pas_local_baisse L l h (m := 1) (by omega) (by omega)).2

/-- **Une marge trop faible ne suffit pas** : si `m ≤ 2ε`, un changement permis
par la règle locale peut faire monter la vraie perte de `2ε - m`. -/
theorem marge_serre (ε m : Nat) (hm : m ≤ 2 * ε) :
    ∃ L l : Bool → Nat, Proches L l ε ∧ l true + m ≤ l false ∧
      L true = L false + (2 * ε - m) := by
  refine ⟨fun b => if b then 3 * ε - m else ε, fun b => if b then 2 * ε - m else 2 * ε,
    ?_, ?_, ?_⟩
  · intro o; cases o <;> simp <;> omega
  · simp; omega
  · simp; omega

end Proches

/-! ## Aider le plus critique n'est pas baisser la perte totale -/

/-- Ce que la règle garantit : **la pire criticité ne monte jamais.** -/
theorem aide_critique_max {A : Type} {x y : A → Nat} {M : Nat} (hM : ∀ c, x c ≤ M)
    (h : ∃ a, y a < x a ∧ ∀ b, y b ≤ x b ∨ y b < x a) : ∀ b, y b ≤ M := by
  obtain ⟨a, _, hb⟩ := h
  intro b
  have := hM a
  have := hM b
  rcases hb b with h | h <;> omega

/-- **Aider le plus critique peut faire monter la somme des criticités d'autant
qu'on veut.** L'agent aidé passe de `K + 2` à `K + 1`, un autre de `0` à `K + 1` :
c'est permis par la règle de `Criticite` (`AideCritique`), qui ne laisse personne
devenir aussi critique que l'agent aidé. -/
theorem aide_critique_hausse_somme (K : Nat) :
    ∃ x y : Bool → Nat,
      (∃ a, y a < x a ∧ ∀ b, y b ≤ x b ∨ y b < x a) ∧
      x true + x false + K ≤ y true + y false := by
  refine ⟨fun b => if b then K + 2 else 0, fun _ => K + 1, ⟨true, ?_, ?_⟩, ?_⟩
  · simp
  · intro b; right; simp
  · simp; omega

end Couplage
end AMAS
