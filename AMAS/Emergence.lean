import AMAS.Reciproque

/-!
# Émergence : quelles fonctions globales des criticités locales peuvent garantir

Jusqu'ici, la fonction d'un système était un champ libre (`Systeme.fonction`), et le lien
avec ses agents passait par une hypothèse, le couplage (`Couple`). Ici, la fonction est
**l'état global que produisent les agents**, et la spécification `Spec` porte sur cet état.
Chaque agent ne voit qu'un voisinage (`voisin a b` : `a` voit l'état de `b`).

1. **Émergence garantie** (`emergence_garantie`). Si les criticités sont exactement
   couplées à la spécification (toutes nulles exactement quand elle tient), toute dynamique
   qui fait baisser un potentiel et répare tant qu'une criticité reste non nulle atteint,
   depuis n'importe quel état, un état qui satisfait la spécification.
2. **Caractérisation** (`couplage_ssi_verifiable`). Des criticités qui ne lisent que la vue
   de chaque agent peuvent être exactement couplées à `Spec` **si et seulement si** `Spec`
   se vérifie localement : elle équivaut à la conjonction de tests qui ne lisent chacun que
   la vue d'un agent. C'est la notion de problème localement vérifiable de Naor et
   Stockmeyer (1995), transposée. Plus les agents voient loin, plus de spécifications sont
   accessibles (`verifiable_monotone`) ; si chacun voit tout, toutes le sont
   (`verifiable_vue_totale`).
3. **Le pire cas, pas la somme.** Même pour deux agents indépendants qui ne voient
   qu'eux-mêmes, « chaque coût sous `τ` » se vérifie localement (`max_verifiable`), mais
   « la somme des coûts sous `τ` » non (`somme_non_verifiable`). Aucune criticité locale
   ne garantit donc un total.
4. **Un nombre partagé** (`certificat_somme`, `certificat_pas_exact`). Si chaque agent
   connaît le nombre d'agents `N` et teste `N × coût ≤ τ`, la somme est garantie, mais le
   test est plus strict que la spécification : il peut refuser un état qui la satisfait.
   `Raffinement.equi_niveaux` borne ce que coûte cet excès dans un cas particulier.
5. **Le couplage devient un théorème** (`adequat_ssi_cooperatif`). Dans le système bâti
   sur des criticités exactement couplées, être adéquat équivaut à avoir un milieu
   intérieur coopératif, sans l'hypothèse `Couple` de la réciproque. Le couplage n'est
   plus porté par un agent qui perçoit le jugement de l'environnement, mais **réparti**
   entre tous, et c'est possible exactement pour les spécifications localement vérifiables.

Ce module formalise l'émergence au sens faible : une propriété de l'état global, calculée
à partir des agents. L'émergence au sens fort, imprévisible depuis les agents, reste hors
de portée par définition.
-/

namespace AMAS
namespace Emergence

variable {A X : Type}

/-! ## 1. Vues, tests locaux, spécifications localement vérifiables -/

/-- Deux états globaux sont identiques dans la vue de l'agent `a`. -/
def MemeVue (voisin : A → A → Prop) (a : A) (x y : A → X) : Prop :=
  ∀ b, voisin a b → x b = y b

/-- Un test local ne lit que la vue de chaque agent. -/
def LitVue (voisin : A → A → Prop) (P : A → (A → X) → Prop) : Prop :=
  ∀ a x y, MemeVue voisin a x y → (P a x ↔ P a y)

/-- Une criticité locale ne lit que la vue de chaque agent. -/
def CriticiteLocale (voisin : A → A → Prop) (c : A → (A → X) → Nat) : Prop :=
  ∀ a x y, MemeVue voisin a x y → c a x = c a y

/-- La spécification se vérifie localement : elle équivaut à une conjonction de tests
locaux, un par agent. -/
def Verifiable (voisin : A → A → Prop) (Spec : (A → X) → Prop) : Prop :=
  ∃ P, LitVue voisin P ∧ ∀ x, Spec x ↔ ∀ a, P a x

/-- Les criticités sont exactement couplées à la spécification : toutes nulles exactement
quand elle tient. -/
def CoupleExact (c : A → (A → X) → Nat) (Spec : (A → X) → Prop) : Prop :=
  ∀ x, Spec x ↔ ∀ a, c a x = 0

/-! ## 2. Émergence garantie -/

/-- États atteignables par une suite de pas. -/
inductive Atteint (pas : (A → X) → (A → X) → Prop) : (A → X) → (A → X) → Prop
  | ici (x) : Atteint pas x x
  | suite {x y z} : pas x y → Atteint pas y z → Atteint pas x z

/-- **Émergence garantie.** Des criticités exactement couplées, une dynamique qui fait
baisser un potentiel à chaque pas et qui peut agir tant qu'une criticité reste non nulle :
depuis tout état, on atteint un état qui satisfait la spécification. -/
theorem emergence_garantie (c : A → (A → X) → Nat) (Spec : (A → X) → Prop)
    (hc : CoupleExact c Spec) (pas : (A → X) → (A → X) → Prop) (μ : (A → X) → Nat)
    (hμ : ∀ x y, pas x y → μ y < μ x)
    (hprog : ∀ x, (∃ a, c a x ≠ 0) → ∃ y, pas x y) :
    ∀ x, ∃ y, Atteint pas x y ∧ Spec y := by
  suffices H : ∀ n x, μ x < n → ∃ y, Atteint pas x y ∧ Spec y from fun x => H _ x (Nat.lt_succ_self _)
  intro n
  induction n with
  | zero => intro x h; exact absurd h (Nat.not_lt_zero _)
  | succ n ih =>
    intro x hx
    by_cases hz : ∃ a, c a x ≠ 0
    · obtain ⟨y, hy⟩ := hprog x hz
      obtain ⟨z, hyz, hs⟩ := ih y (by have := hμ x y hy; omega)
      exact ⟨z, Atteint.suite hy hyz, hs⟩
    · refine ⟨x, Atteint.ici x, (hc x).2 fun a => ?_⟩
      exact Classical.byContradiction fun hne => hz ⟨a, hne⟩

/-! ## 3. Caractérisation -/

/-- **Caractérisation.** Des criticités locales exactement couplées à `Spec` existent si et
seulement si `Spec` se vérifie localement. -/
theorem couplage_ssi_verifiable (voisin : A → A → Prop) (Spec : (A → X) → Prop) :
    (∃ c, CriticiteLocale voisin c ∧ CoupleExact c Spec) ↔ Verifiable voisin Spec := by
  constructor
  · rintro ⟨c, hl, hc⟩
    refine ⟨fun a x => c a x = 0, fun a x y hv => ?_, hc⟩
    show c a x = 0 ↔ c a y = 0
    rw [hl a x y hv]
  · rintro ⟨P, hl, hs⟩
    classical
    refine ⟨fun a x => if P a x then 0 else 1, fun a x y hv => ?_, fun x => ?_⟩
    · simp only [hl a x y hv]
    · rw [hs x]
      constructor
      · intro h a; simp [h a]
      · intro h a
        have := h a
        by_cases hp : P a x
        · exact hp
        · simp [hp] at this

/-- Voir plus loin ne fait rien perdre. -/
theorem verifiable_monotone {voisin voisin' : A → A → Prop}
    (hv : ∀ a b, voisin a b → voisin' a b) {Spec : (A → X) → Prop}
    (h : Verifiable voisin Spec) : Verifiable voisin' Spec := by
  obtain ⟨P, hl, hs⟩ := h
  exact ⟨P, fun a x y hm => hl a x y fun b hb => hm b (hv a b hb), hs⟩

/-- Si chaque agent voit tout (et qu'il y a au moins un agent), toute spécification se
vérifie localement : la difficulté vient entièrement de la localité. -/
theorem verifiable_vue_totale (a₀ : A) (Spec : (A → X) → Prop) :
    Verifiable (fun _ _ => True) Spec := by
  refine ⟨fun _ x => Spec x, fun a x y hm => ?_, fun x => ⟨fun h _ => h, fun h => h a₀⟩⟩
  have : x = y := funext fun b => hm b trivial
  rw [this]

/-! ## 4. Le pire cas, pas la somme -/

/-- Deux agents indépendants : chacun ne voit que lui-même. -/
def seul : Bool → Bool → Prop := fun a b => a = b

/-- « Chaque coût sous `τ` » se vérifie localement, quelle que soit la vue. -/
theorem max_verifiable (voisin : A → A → Prop) (hrefl : ∀ a, voisin a a) (τ : Nat) :
    Verifiable voisin (fun x : A → Nat => ∀ a, x a ≤ τ) :=
  ⟨fun a x => x a ≤ τ, fun a x y hm => by
    show x a ≤ τ ↔ y a ≤ τ
    rw [hm a (hrefl a)], fun _ => Iff.rfl⟩

/-- **La somme ne se vérifie pas localement**, même pour deux agents indépendants : les
états `(τ, 0)` et `(0, τ)` satisfont « somme ≤ τ », et `(τ, τ)` est identique au premier
dans la vue de l'un, au second dans la vue de l'autre. -/
theorem somme_non_verifiable (τ : Nat) (hτ : 0 < τ) :
    ¬ Verifiable seul (fun x : Bool → Nat => x true + x false ≤ τ) := by
  rintro ⟨P, hl, hs⟩
  let x₀ : Bool → Nat := fun b => if b then τ else 0
  let x₁ : Bool → Nat := fun b => if b then 0 else τ
  let x₂ : Bool → Nat := fun _ => τ
  have h₀ := (hs x₀).1 (by simp [x₀])
  have h₁ := (hs x₁).1 (by simp [x₁])
  have hv₀ : MemeVue seul true x₂ x₀ := by
    intro b hb; cases hb; simp [x₂, x₀]
  have hv₁ : MemeVue seul false x₂ x₁ := by
    intro b hb; cases hb; simp [x₂, x₁]
  have h₂ : ∀ a, P a x₂ := by
    intro a
    cases a
    · exact (hl false x₂ x₁ hv₁).2 (h₁ false)
    · exact (hl true x₂ x₀ hv₀).2 (h₀ true)
  have := (hs x₂).2 h₂
  simp [x₂] at this
  omega

/-- Conséquence : aucune criticité locale n'est exactement couplée à une somme. -/
theorem somme_sans_criticite (τ : Nat) (hτ : 0 < τ) :
    ¬ ∃ c, CriticiteLocale seul c ∧
      CoupleExact c (fun x : Bool → Nat => x true + x false ≤ τ) := by
  rw [couplage_ssi_verifiable]
  exact somme_non_verifiable τ hτ

/-! ## 5. Un nombre partagé -/

/-- Somme des coûts sur une liste d'agents. -/
def somme (x : A → Nat) : List A → Nat
  | [] => 0
  | a :: L => x a + somme x L

theorem somme_borne (x : A → Nat) (n τ : Nat) :
    ∀ L : List A, (∀ a ∈ L, n * x a ≤ τ) → n * somme x L ≤ L.length * τ
  | [], _ => by simp [somme]
  | a :: L, h => by
    have h1 := h a (List.mem_cons_self ..)
    have h2 := somme_borne x n τ L fun b hb => h b (List.mem_cons_of_mem a hb)
    simp only [somme, List.length_cons, Nat.mul_add, Nat.add_mul, Nat.one_mul]
    omega

/-- **Un nombre partagé suffit à garantir la somme.** Si chaque agent connaît le nombre
d'agents `N` et que `N × coût ≤ τ` pour chacun, la somme reste sous `τ`. -/
theorem certificat_somme (x : A → Nat) (τ : Nat) (L : List A)
    (h : ∀ a ∈ L, L.length * x a ≤ τ) : somme x L ≤ τ := by
  have hb := somme_borne x L.length τ L h
  cases hL : L.length with
  | zero =>
    have : L = [] := List.length_eq_zero_iff.1 hL
    subst this; simp [somme]
  | succ k =>
    rw [hL] at hb
    exact Nat.le_of_mul_le_mul_left hb (Nat.succ_pos k)

/-- Mais le test partagé est plus strict que la spécification : `(τ, 0)` a une somme
`τ`, et le premier agent le refuse (`2 τ > τ`). -/
theorem certificat_pas_exact (τ : Nat) (hτ : 0 < τ) :
    let x : Bool → Nat := fun b => if b then τ else 0
    somme x [true, false] ≤ τ ∧ ¬ (∀ a ∈ [true, false], 2 * x a ≤ τ) := by
  intro x
  refine ⟨by simp [somme, x], fun h => ?_⟩
  have := h true (by simp)
  simp [x] at this
  omega

/-! ## 6. Le couplage devient un théorème -/

/-- L'environnement juge l'état global par la spécification. -/
def envSpec (Spec : (A → X) → Prop) : Environnement where
  Fonction := A → X
  adequat := Spec

/-- Le système bâti sur des criticités : chaque agent perçoit un seul signal, et son action
est utile exactement quand sa criticité est nulle. Sa fonction est l'état global. -/
def systeme (Spec : (A → X) → Prop) (c : A → (A → X) → Nat) (x : A → X) :
    Systeme (envSpec Spec) where
  Agent := A
  Signal := Unit
  percoit := fun _ _ => True
  comprend := fun _ _ => True
  conclut := fun _ _ => True
  actionUtile := fun a _ => c a x = 0
  fonction := x

theorem cooperatif_ssi (Spec : (A → X) → Prop) (c : A → (A → X) → Nat) (x : A → X) :
    MilieuInterieurCooperatif (systeme Spec c x) ↔ ∀ a, c a x = 0 := by
  constructor
  · intro h a
    have := h a ()
    exact Classical.byContradiction fun hne => this ⟨trivial, Or.inr (Or.inr hne)⟩
  · intro h a s hs
    rcases hs.2 with h1 | h1 | h1
    · exact h1 trivial
    · exact h1 trivial
    · exact h1 (h a)

/-- **Le couplage devient un théorème.** Si les criticités sont exactement couplées à la
spécification, le système est adéquat si et seulement si son milieu intérieur est
coopératif, sans supposer qu'un agent perçoit le jugement de l'environnement. -/
theorem adequat_ssi_cooperatif (Spec : (A → X) → Prop) (c : A → (A → X) → Nat)
    (hc : CoupleExact c Spec) (x : A → X) :
    FonctionnellementAdequat (systeme Spec c x) ↔
      MilieuInterieurCooperatif (systeme Spec c x) := by
  rw [cooperatif_ssi]
  exact hc x

/-- Le couplage réparti existe, avec des criticités locales, exactement pour les
spécifications localement vérifiables. -/
theorem couplage_reparti_ssi (voisin : A → A → Prop) (Spec : (A → X) → Prop) :
    (∃ c, CriticiteLocale voisin c ∧ ∀ x,
      (FonctionnellementAdequat (systeme Spec c x) ↔
        MilieuInterieurCooperatif (systeme Spec c x))) ↔ Verifiable voisin Spec := by
  rw [← couplage_ssi_verifiable]
  constructor
  · rintro ⟨c, hl, h⟩
    exact ⟨c, hl, fun x => (h x).trans (cooperatif_ssi Spec c x)⟩
  · rintro ⟨c, hl, hc⟩
    exact ⟨c, hl, adequat_ssi_cooperatif Spec c hc⟩

end Emergence
end AMAS
