/-! # Commander avec un modèle appris par des agents contexte

Un contrôleur prédictif (MPC) choisit ses actions sur un modèle `fh` de la vraie
dynamique `f`, appris par des agents contexte (kCELL, thèse de Clément). Le modèle
n'est fiable que là où des agents ont appris : la **couverture**. Ce module dit ce
que l'on peut garantir, et ce que l'on ne peut pas.

1. **Erreur composée.** Si le modèle se trompe d'au plus `ε` en un pas sur la
   couverture, et si la vraie dynamique est `k`-lipschitzienne, l'écart entre la
   trajectoire prévue et la vraie est au plus `borne ε k n` après `n` pas, avec
   `borne ε k (n+1) = ε + k × borne ε k n` (`erreur_composee`). La borne est
   atteinte (`erreur_composee_serre`). Seule la trajectoire **prévue** doit rester
   couverte : le contrôleur peut le vérifier lui-même.
2. **Bouclier.** Si la trajectoire prévue reste couverte et respecte une contrainte
   avec cette marge, la vraie trajectoire la respecte (`bouclier`). Hors de la
   couverture, rien ne tient (`hors_couverture`).
3. **L'optimiseur exploite les erreurs du modèle.** Choisir le plan de plus petit
   coût prévu peut choisir un plan hors couverture, qui coûte en vrai autant qu'on
   veut de plus (`optimiseur_trompe`). Une pénalité qui rend le coût prévu
   pessimiste hors couverture ramène la perte à `2E` face à tout plan couvert
   (`prudence_suffit`) : c'est la régularisation prudente de la thèse, avec la
   condition qui la rend sûre.
4. **Expliquer une décision.** Si la décision sous contraintes coûte plus que le
   meilleur plan libre, une contrainte que ce plan viole en est la cause
   (`contrainte_cause`), et le coût des contraintes n'est jamais négatif
   (`cout_contraintes`).
5. **Apprendre là où c'est critique.** La borne croît avec l'erreur (`borne_croissante`) :
   réduire l'erreur des agents ne rend jamais infaisable un plan garanti, et en rend
   faisables d'autres (`apprendre_desserre`, `bouclier_strict`). Un agent est critique
   quand son erreur consomme la place qui reste avant une contrainte : c'est là qu'il
   faut apprendre. -/

namespace AMAS
namespace CommandeApprise

/-- Un écart entre états, à valeurs entières : nul sur la diagonale, avec
l'inégalité triangulaire. -/
structure Ecart (X : Type) where
  d : X → X → Nat
  nul : ∀ a, d a a = 0
  triangle : ∀ a b c, d a c ≤ d a b + d b c

/-- La borne de l'erreur composée : `0`, puis `ε + k × borne`. -/
def borne (ε k : Nat) : Nat → Nat
  | 0 => 0
  | n + 1 => ε + k * borne ε k n

section Trajectoires

variable {X A : Type} (f fh : X → A → X) (s₀ : X) (U : Nat → A)

/-- La vraie trajectoire, sous les actions `U`. -/
def vraie : Nat → X
  | 0 => s₀
  | t + 1 => f (vraie t) (U t)

/-- La trajectoire prévue par le modèle, sous les mêmes actions. -/
def prevue : Nat → X
  | 0 => s₀
  | t + 1 => fh (prevue t) (U t)

/-- **Erreur composée.** Si la trajectoire prévue reste couverte, là où le modèle
se trompe d'au plus `ε` en un pas, et si la vraie dynamique est `k`-lipschitzienne,
l'écart après `n` pas est au plus `borne ε k n`. -/
theorem erreur_composee (e : Ecart X) (Couvert : X → A → Prop) {ε k : Nat}
    (hl : ∀ x y u, e.d (f x u) (f y u) ≤ k * e.d x y)
    (hm : ∀ x u, Couvert x u → e.d (fh x u) (f x u) ≤ ε) (n : Nat)
    (hc : ∀ t, t < n → Couvert (prevue fh s₀ U t) (U t)) :
    e.d (prevue fh s₀ U n) (vraie f s₀ U n) ≤ borne ε k n := by
  induction n with
  | zero => simp [prevue, vraie, borne, e.nul]
  | succ n ih =>
    have h₁ := ih fun t ht => hc t (by omega)
    have h₂ := hm _ _ (hc n (by omega))
    have h₃ := hl (prevue fh s₀ U n) (vraie f s₀ U n) (U n)
    have h₄ := e.triangle (fh (prevue fh s₀ U n) (U n)) (f (prevue fh s₀ U n) (U n))
      (f (vraie f s₀ U n) (U n))
    have h₅ : k * e.d (prevue fh s₀ U n) (vraie f s₀ U n) ≤ k * borne ε k n :=
      Nat.mul_le_mul_left k h₁
    simp only [prevue, vraie, borne]
    omega

/-- **Bouclier.** Une contrainte `c ≤ Lim`, avec `c` qui ne varie pas plus que
l'écart. Si la trajectoire prévue reste couverte et respecte la contrainte avec la
marge `borne ε k n`, la vraie la respecte. -/
theorem bouclier (e : Ecart X) (Couvert : X → A → Prop) {ε k : Nat}
    (hl : ∀ x y u, e.d (f x u) (f y u) ≤ k * e.d x y)
    (hm : ∀ x u, Couvert x u → e.d (fh x u) (f x u) ≤ ε)
    (c : X → Nat) (hcl : ∀ x y, c y ≤ c x + e.d x y) (Lim n : Nat)
    (hc : ∀ t, t < n → Couvert (prevue fh s₀ U t) (U t))
    (hmarge : c (prevue fh s₀ U n) + borne ε k n ≤ Lim) :
    c (vraie f s₀ U n) ≤ Lim := by
  have h₁ := erreur_composee f fh s₀ U e Couvert hl hm n hc
  have h₂ := hcl (prevue fh s₀ U n) (vraie f s₀ U n)
  omega

end Trajectoires

/-- **La borne croît avec l'erreur** (et avec `k`) : faire baisser l'erreur des agents
la fait baisser. -/
theorem borne_croissante {ε ε' k k' : Nat} (hε : ε ≤ ε') (hk : k ≤ k') (n : Nat) :
    borne ε k n ≤ borne ε' k' n := by
  induction n with
  | zero => exact Nat.le_refl _
  | succ n ih =>
    simp only [borne]
    have := Nat.mul_le_mul hk ih
    omega

/-- **Apprendre là où c'est critique desserre le bouclier.** Si une contrainte est tenue
avec la marge d'une erreur `ε'`, elle l'est avec la marge de toute erreur plus petite
`ε ≤ ε'` : réduire l'erreur des agents ne rend jamais infaisable un plan qui l'était, et
peut rendre faisables des plans qui ne l'étaient pas (`bouclier_strict`). C'est ce qui
justifie d'explorer là où l'incertitude empêche de garantir. -/
theorem apprendre_desserre {ε ε' k : Nat} (hε : ε ≤ ε') (c Lim n : Nat)
    (h : c + borne ε' k n ≤ Lim) : c + borne ε k n ≤ Lim := by
  have := borne_croissante hε (Nat.le_refl k) n
  omega

/-- **Et strictement** : un plan à la place `c`, que la marge d'erreur `ε + 1` rend
infaisable d'une unité, devient faisable avec l'erreur `ε` dès le premier pas. -/
theorem bouclier_strict (ε k c : Nat) :
    ¬ (c + borne (ε + 1) k 1 ≤ c + ε) ∧ c + borne ε k 1 ≤ c + ε := by
  simp [borne]

/-- L'écart usuel entre entiers naturels. -/
def ecartNat : Ecart Nat where
  d a b := (a - b) + (b - a)
  nul a := by simp
  triangle a b c := by omega

theorem mul_ecart (k x y : Nat) : ecartNat.d (k * x) (k * y) = k * ecartNat.d x y := by
  simp only [ecartNat, Nat.mul_add, Nat.mul_sub]

/-- **La borne est atteinte** : vraie dynamique `x ↦ k x`, modèle `x ↦ k x + ε`,
départ en `0`. Après `n` pas, la prévision vaut exactement `borne ε k n`, et la
vraie trajectoire reste en `0`. -/
theorem erreur_composee_serre (ε k n : Nat) :
    let f : Nat → Unit → Nat := fun x _ => k * x
    let fh : Nat → Unit → Nat := fun x _ => k * x + ε
    (∀ x y u, ecartNat.d (f x u) (f y u) ≤ k * ecartNat.d x y) ∧
    (∀ x u, ecartNat.d (fh x u) (f x u) ≤ ε) ∧
    ecartNat.d (prevue fh 0 (fun _ => ()) n) (vraie f 0 (fun _ => ()) n) = borne ε k n := by
  intro f fh
  have hv : ∀ n, vraie f 0 (fun _ => ()) n = 0 := by
    intro n; induction n with
    | zero => rfl
    | succ n ih => simp only [vraie, f, ih, Nat.mul_zero]
  have hp : ∀ n, prevue fh 0 (fun _ => ()) n = borne ε k n := by
    intro n; induction n with
    | zero => rfl
    | succ n ih => simp only [prevue, fh, ih, borne]; omega
  refine ⟨fun x y _ => Nat.le_of_eq (mul_ecart k x y), fun x _ => ?_, ?_⟩
  · simp only [ecartNat, fh, f]; omega
  · rw [hv, hp]; simp [ecartNat]

/-- **Hors de la couverture, rien ne tient.** Un modèle exact partout sauf en un
état non couvert : la trajectoire prévue respecte la contrainte `≤ 0` sans marge
(la borne est nulle, `ε = 0`), la vraie la dépasse de `K`. -/
theorem hors_couverture (K : Nat) :
    let f : Nat → Unit → Nat := fun x _ => if x = 0 then K + 1 else x
    let fh : Nat → Unit → Nat := fun x _ => x
    (∀ x u, x ≠ 0 → ecartNat.d (fh x u) (f x u) ≤ 0) ∧
    prevue fh 0 (fun _ => ()) 1 + borne 0 1 1 ≤ 0 ∧
    vraie f 0 (fun _ => ()) 1 = K + 1 := by
  intro f fh
  refine ⟨fun x _ hx => ?_, ?_, ?_⟩
  · simp [ecartNat, f, fh, hx]
  · simp [prevue, fh, borne]
  · simp [vraie, f]

/-! ## Choisir un plan sur un modèle appris -/

/-- **L'optimiseur exploite les erreurs du modèle.** Deux plans : l'un couvert, où
le modèle est exact ; l'autre hors couverture, que le modèle croit gratuit. Le plus
petit coût prévu choisit le second, qui coûte en vrai `K` de plus. -/
theorem optimiseur_trompe (K : Nat) :
    ∃ J Jh : Bool → Nat, J true = Jh true ∧ (∀ o, Jh false ≤ Jh o) ∧
      J false = J true + K := by
  refine ⟨fun b => if b then 1 else K + 1, fun b => if b then 1 else 0, ?_, ?_, ?_⟩
  · simp
  · intro o; cases o <;> simp
  · simp; omega

/-- **Une prudence suffisante.** Le coût prévu `Jh` est juste à `E` près sur les
plans couverts, où la pénalité est nulle ; hors couverture, la pénalité `pen` rend
le coût pessimiste (`J ≤ Jh + pen`). Alors le plan qui minimise `Jh + pen` coûte en
vrai au plus `2E` de plus que n'importe quel plan couvert. -/
theorem prudence_suffit {O : Type} (J Jh pen : O → Nat) (Couvert : O → Prop) {E : Nat}
    (hcov : ∀ o, Couvert o → pen o = 0 ∧ J o ≤ Jh o + E ∧ Jh o ≤ J o + E)
    (hpess : ∀ o, ¬ Couvert o → J o ≤ Jh o + pen o)
    {o₀ : O} (hmin : ∀ o, Jh o₀ + pen o₀ ≤ Jh o + pen o) :
    ∀ o, Couvert o → J o₀ ≤ J o + 2 * E := by
  intro o ho
  have h₁ := hcov o ho
  have h₂ := hmin o
  by_cases h₀ : Couvert o₀
  · have h₃ := hcov o₀ h₀
    omega
  · have h₃ := hpess o₀ h₀
    omega

/-! ## Expliquer une décision par ses contraintes -/

/-- **La contrainte qui explique.** Si la décision `o₀`, la meilleure parmi les
plans qui respectent toutes les contraintes, coûte plus que le meilleur plan libre
`o₁`, alors `o₁` viole une contrainte : c'est elle qui explique la décision. -/
theorem contrainte_cause {O I : Type} (J : O → Nat) (ok : I → O → Prop) {o₀ o₁ : O}
    (hmin : ∀ o, (∀ i, ok i o) → J o₀ ≤ J o) (hplus : J o₁ < J o₀) :
    ∃ i, ¬ ok i o₁ := by
  apply Classical.byContradiction
  intro h
  have : ∀ i, ok i o₁ := fun i => Classical.byContradiction fun hi => h ⟨i, hi⟩
  have := hmin o₁ this
  omega

/-- **Le coût des contraintes n'est jamais négatif** : la décision contrainte coûte
au moins autant que le meilleur plan libre. -/
theorem cout_contraintes {O : Type} (J : O → Nat) {o₀ o₁ : O} (hlibre : ∀ o, J o₁ ≤ J o) :
    J o₁ ≤ J o₀ := hlibre o₀

end CommandeApprise
end AMAS
