import AMAS.ContextesDynamiques

/-! # Le modèle à noyau d'un agent : identités exactes de la mise à jour incrémentale

Spécification : `notes/contextes-noyau-spec.md`, section 4. Implémentation : `ctxlearn`
(`crates/ctxlearn-core/src/agent.rs`, `replace_slot` ; `python/ctxlearn/jax_backend.py`, `_replace_slot`).

Chaque agent tient `G = (K + σ² I)⁻¹` et le met à jour en `O(M²)` quand un exemple entre ou sort. Ces
identités sont prouvées ici dans **tout anneau commutatif** (`Lean.Grind.CommRing`), sans division : on prouve
que la matrice proposée, multipliée par `s`, est `s` fois l'inverse ; il reste à diviser par `s ≠ 0`.

* **N1** (`insertion_exacte`) : ajout d'un exemple (matrice bordée, complément de Schur). Avec `u = G r` et
  `s = a - rᵀu`, la matrice `[[s G + u uᵀ, -u], [-uᵀ, 1]]` vérifie `A' · M = s · I`.
* **N2** (`retrait_exact`) : retrait d'un exemple. Si `[[H, f], [fᵀ, e]]` est l'inverse de `[[C, b], [bᵀ, a]]`,
  alors `C · (e H - f fᵀ) = e · I` : l'inverse de `C` est `H - f fᵀ / e`.
* **N4** (`interpolation`) : sans bruit, la moyenne a posteriori interpole la mémoire de l'agent ; avec A2
  (`ContextesDynamiques.recuperation`), après récupération l'agent interpole le nouveau concept.
* **N3** (`memoire_complete`, `un_agent_global`) : un seul agent, une mémoire assez grande, pas de
  rétractation : sa mémoire est toutes les données, son modèle est le GP global.

Les sommes sont écrites `S n f = f 0 + … + f (n-1)` ; les matrices sont des fonctions `Nat → Nat → R`
lues sur les indices `< n`. -/

set_option linter.deprecated false

namespace AMAS
namespace NoyauLocal

variable {R : Type} [Lean.Grind.CommRing R]

/-! ## Sommes finies -/

/-- `S n f = f 0 + … + f (n - 1)`. -/
def S (n : Nat) (f : Nat → R) : R :=
  match n with
  | 0 => 0
  | k + 1 => S k f + f k

theorem S_succ (n : Nat) (f : Nat → R) : S (n + 1) f = S n f + f n := rfl

theorem S_congr (n : Nat) (f g : Nat → R) (h : ∀ i, i < n → f i = g i) : S n f = S n g := by
  induction n with
  | zero => rfl
  | succ k ih =>
    rw [S_succ, S_succ, ih (fun i hi => h i (by omega)), h k (by omega)]

theorem S_add (n : Nat) (f g : Nat → R) : S n (fun i => f i + g i) = S n f + S n g := by
  induction n with
  | zero => simp only [S]; grind
  | succ k ih => rw [S_succ, S_succ, S_succ, ih]; grind

theorem S_mul_left (n : Nat) (c : R) (f : Nat → R) : S n (fun i => c * f i) = c * S n f := by
  induction n with
  | zero => simp only [S]; grind
  | succ k ih => rw [S_succ, S_succ, ih]; grind

theorem S_mul_right (n : Nat) (c : R) (f : Nat → R) : S n (fun i => f i * c) = S n f * c := by
  induction n with
  | zero => simp only [S]; grind
  | succ k ih => rw [S_succ, S_succ, ih]; grind

theorem S_neg (n : Nat) (f : Nat → R) : S n (fun i => - f i) = - S n f := by
  induction n with
  | zero => simp only [S]; grind
  | succ k ih => rw [S_succ, S_succ, ih]; grind

theorem S_zero (n : Nat) : S n (fun _ => (0 : R)) = 0 := by
  induction n with
  | zero => rfl
  | succ k ih => rw [S_succ, ih]; grind

/-- Échange de deux sommes. -/
theorem S_comm (n m : Nat) (f : Nat → Nat → R) : S n (fun i => S m (fun j => f i j)) = S m (fun j => S n (fun i => f i j)) := by
  induction n with
  | zero => simp only [S]; exact (S_zero m).symm
  | succ k ih =>
    rw [S_succ, ih]
    have := S_add m (fun j => S k (fun i => f i j)) (fun j => f k j)
    rw [← this]; rfl

/-- Symbole de Kronecker. -/
def δ (i j : Nat) : R := if i = j then 1 else 0

/-- Une somme contre un Kronecker sélectionne un terme. -/
theorem S_delta (n : Nat) (f : Nat → R) (j : Nat) (hj : j < n) : S n (fun k => δ j k * f k) = f j := by
  induction n with
  | zero => omega
  | succ k ih =>
    rw [S_succ]
    by_cases h : j = k
    · subst h
      have : S j (fun k => δ j k * f k) = 0 := by
        rw [S_congr j _ (fun _ => 0) (fun i hi => by simp only [δ, if_neg (show j ≠ i by omega)]; grind)]
        exact S_zero j
      rw [this]; simp only [δ]; grind
    · rw [ih (by omega)]; simp only [δ, if_neg h]; grind

/-! ## Produit par un vecteur et inverse à droite -/

/-- Si `A G = I` (sur les indices `< n`), alors `A (G r) = r`. -/
theorem inverse_vecteur (n : Nat) (A G : Nat → Nat → R) (r : Nat → R)
    (hAG : ∀ i j, i < n → j < n → S n (fun k => A i k * G k j) = δ i j) (i : Nat) (hi : i < n) :
    S n (fun k => A i k * S n (fun l => G k l * r l)) = r i := by
  have e1 : S n (fun k => A i k * S n (fun l => G k l * r l))
      = S n (fun k => S n (fun l => A i k * G k l * r l)) := by
    apply S_congr; intro k _
    rw [← S_mul_left]; apply S_congr; intro l _; grind
  rw [e1, S_comm]
  have e2 : S n (fun l => S n (fun k => A i k * G k l * r l)) = S n (fun l => δ i l * r l) := by
    apply S_congr; intro l hl
    rw [S_mul_right n (r l) (fun k => A i k * G k l), hAG i l hi hl]
  rw [e2, S_delta n r i hi]

/-! ## N1 : insertion exacte (matrice bordée) -/

/-- Matrice bordée : `A` (n × n), colonne et ligne `r`, coin `a` ; l'indice `n` est le nouvel exemple. -/
def borde (n : Nat) (A : Nat → Nat → R) (r : Nat → R) (a : R) (i j : Nat) : R :=
  if i < n then (if j < n then A i j else r i) else (if j < n then r j else a)

/-- La matrice proposée, multipliée par `s` : `[[s G + u uᵀ, -u], [-uᵀ, 1]]`. -/
def proposee (n : Nat) (G : Nat → Nat → R) (u : Nat → R) (s : R) (i j : Nat) : R :=
  if i < n then (if j < n then s * G i j + u i * u j else - u i) else (if j < n then - u j else 1)

/-- **N1** : avec `G` symétrique inverse de `A`, `u = G r` et `s = a - rᵀ u`, le produit de la matrice bordée
par la matrice proposée vaut `s · I`. L'inverse de la matrice bordée est donc la proposée divisée par `s`. -/
theorem insertion_exacte (n : Nat) (A G : Nat → Nat → R) (r : Nat → R) (a : R)
    (hAG : ∀ i j, i < n → j < n → S n (fun k => A i k * G k j) = δ i j)
    (hsym : ∀ i j, G i j = G j i) :
    let u := fun i => S n (fun l => G i l * r l)
    let s := a - S n (fun k => r k * u k)
    ∀ i j, i ≤ n → j ≤ n → S (n + 1) (fun k => borde n A r a i k * proposee n G u s k j) = s * δ i j := by
  intro u s i j hi hj
  -- A u = r ; rᵀ G = uᵀ (G symétrique)
  have hAu : ∀ i, i < n → S n (fun k => A i k * u k) = r i := fun i hi => inverse_vecteur n A G r hAG i hi
  have hrG : ∀ j, S n (fun k => r k * G k j) = u j := by
    intro j; apply S_congr; intro k _; rw [hsym]; grind
  rw [S_succ]
  by_cases hi' : i < n <;> by_cases hj' : j < n
  · -- bloc (A, A) : A (s G + u uᵀ) - r uᵀ = s I
    have e : S n (fun k => borde n A r a i k * proposee n G u s k j)
        = s * S n (fun k => A i k * G k j) + S n (fun k => A i k * u k) * u j := by
      rw [← S_mul_left, ← S_mul_right, ← S_add]; apply S_congr; intro k hk
      simp only [borde, proposee, if_pos hi', if_pos hk, if_pos hj']; grind
    rw [e, hAG i j hi' hj', hAu i hi']
    simp only [borde, proposee, if_pos hi', if_neg (Nat.lt_irrefl n), if_pos hj']; grind
  · -- bloc (A, nouveau) : - A u + r = 0
    have hjn : j = n := by omega
    subst hjn
    have e : S j (fun k => borde j A r a i k * proposee j G u s k j) = - S j (fun k => A i k * u k) := by
      rw [← S_neg]; apply S_congr; intro k hk
      simp only [borde, proposee, if_pos hi', if_pos hk, if_neg (Nat.lt_irrefl j)]; grind
    rw [e, hAu i hi']
    simp only [borde, proposee, if_pos hi', if_neg (Nat.lt_irrefl j), δ, if_neg (show i ≠ j by omega)]; grind
  · -- bloc (nouveau, A) : rᵀ (s G + u uᵀ) - a uᵀ = s uᵀ + (rᵀu) uᵀ - a uᵀ = 0
    have hin : i = n := by omega
    subst hin
    have e : S i (fun k => borde i A r a i k * proposee i G u s k j)
        = s * S i (fun k => r k * G k j) + S i (fun k => r k * u k) * u j := by
      rw [← S_mul_left, ← S_mul_right, ← S_add]; apply S_congr; intro k hk
      simp only [borde, proposee, if_neg (Nat.lt_irrefl i), if_pos hk, if_pos hj']; grind
    rw [e, hrG j]
    simp only [borde, proposee, if_neg (Nat.lt_irrefl i), if_pos hj', δ, if_neg (show i ≠ j by omega)]
    show s * u j + S i (fun k => r k * u k) * u j + a * -u j = s * 0
    simp only [s]; grind
  · -- coin : - rᵀ u + a = s
    have hin : i = n := by omega
    have hjn : j = n := by omega
    subst hin; subst hjn
    have e : S j (fun k => borde j A r a j k * proposee j G u s k j) = - S j (fun k => r k * u k) := by
      rw [← S_neg]; apply S_congr; intro k hk
      simp only [borde, proposee, if_neg (Nat.lt_irrefl j), if_pos hk]; grind
    rw [e]
    simp only [borde, proposee, if_neg (Nat.lt_irrefl j), δ]
    simp only [s]; grind

/-! ## N2 : retrait exact -/

/-- **N2** : si `[[H, f], [fᵀ, e]]` est l'inverse (à droite) de `[[C, b], [bᵀ, a]]` (l'indice `n` est
l'exemple retiré), alors `C (e H - f fᵀ) = e · I` : l'inverse de `C` est `H - f fᵀ / e`. -/
theorem retrait_exact (n : Nat) (C H : Nat → Nat → R) (b f : Nat → R) (a e : R)
    (hinv : ∀ i j, i ≤ n → j ≤ n →
      S (n + 1) (fun k => borde n C b a i k * borde n H f e k j) = δ i j) :
    ∀ i j, i < n → j < n → S n (fun k => C i k * (e * H k j - f k * f j)) = e * δ i j := by
  intro i j hi hj
  -- deux blocs de l'hypothèse : C H + b fᵀ = I et C f + b e = 0
  have h1 := hinv i j (by omega) (by omega)
  have h2 := hinv i n (by omega) (Nat.le_refl n)
  rw [S_succ] at h1 h2
  have e1 : S n (fun k => borde n C b a i k * borde n H f e k j) = S n (fun k => C i k * H k j) := by
    apply S_congr; intro k hk; simp only [borde, if_pos hi, if_pos hk, if_pos hj]
  have e2 : S n (fun k => borde n C b a i k * borde n H f e k n) = S n (fun k => C i k * f k) := by
    apply S_congr; intro k hk; simp only [borde, if_pos hi, if_pos hk, if_neg (Nat.lt_irrefl n)]
  rw [e1] at h1; rw [e2] at h2
  simp only [borde, if_pos hi, if_neg (Nat.lt_irrefl n), if_pos hj] at h1 h2
  have e3 : S n (fun k => C i k * (e * H k j - f k * f j))
      = e * S n (fun k => C i k * H k j) - S n (fun k => C i k * f k) * f j := by
    have : S n (fun k => C i k * (e * H k j - f k * f j))
        = S n (fun k => e * (C i k * H k j) + - (C i k * f k * f j)) := by
      apply S_congr; intro k _; grind
    rw [this, S_add, S_mul_left, S_neg, S_mul_right]; grind
  rw [e3]
  simp only [δ, if_neg (show i ≠ n by omega)] at h2
  -- C H = I - b fᵀ et C f = - b e
  have hCH : S n (fun k => C i k * H k j) = δ i j - b i * f j := by grind
  have hCf : S n (fun k => C i k * f k) = - (b i * e) := by grind
  rw [hCH, hCf]; grind

/-! ## N4 : interpolation sans bruit -/

/-- **N4** : sans bruit (`G` inverse de `K` lui-même), la moyenne a posteriori
`μ + Σ_k K i k α_k` avec `α = G (y - μ)` redonne `y_i` en chaque point de la mémoire. -/
theorem interpolation (n : Nat) (K G : Nat → Nat → R) (y : Nat → R) (μ : R)
    (hKG : ∀ i j, i < n → j < n → S n (fun k => K i k * G k j) = δ i j) (i : Nat) (hi : i < n) :
    μ + S n (fun k => K i k * S n (fun l => G k l * (y l - μ))) = y i := by
  rw [inverse_vecteur n K G (fun l => y l - μ) hKG i hi]; grind

/-! ## N3 : un agent, c'est le GP global -/

open ContextesDynamiques in
/-- Une mémoire assez grande garde tout : partant de vide, après les données `D` avec `|D| ≤ cap`, la mémoire
est `D`. -/
theorem memoire_complete {E : Type} (cap : Nat) (D : List E) (h : D.length ≤ cap) :
    ajouteTous cap [] D = D := by
  rw [ajouteTous_eq cap D [] (by simp)]
  simp only [List.nil_append]
  rw [show D.length - cap = 0 by omega]; rfl

open ContextesDynamiques in
/-- **N3** : un seul agent, qui couvre tout, ne se rétracte jamais et dont la mémoire suffit, a pour modèle le GP
global `F D` ; si la combinaison d'un seul agent rend sa prédiction, le collectif prédit `F D x`. -/
theorem un_agent_global {E X V : Type} (F : List E → X → V) (cap : Nat) (D : List E) (h : D.length ≤ cap)
    (comb : (X → V) → X → V) (hcomb : ∀ g x, comb g x = g x) (x : X) :
    comb (F (ajouteTous cap [] D)) x = F D x := by
  rw [hcomb, memoire_complete cap D h]

end NoyauLocal
end AMAS
