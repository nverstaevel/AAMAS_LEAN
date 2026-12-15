import AMAS.CommandeApprise
import AMAS.Criticite

/-! # Le tube : commander un modèle appris en corrigeant l'écart, et faire coopérer deux plans

Suite de `CommandeApprise`. Le bouclier y ajoute à chaque contrainte la marge
`borne ε k n`, l'écart entre la trajectoire prévue et la vraie quand **personne ne
corrige** l'écart (boucle ouverte). Cette marge croît sans fin avec l'horizon dès que
`k ≥ 1` (`borne_ouverte_croit`) : sur un horizon long, elle dépasse toute voie de
circulation, et le système doit rendre la main. C'est ce qu'on a mesuré avec le volant.

1. **Erreur composée, boucle corrigée.** Le système suit le plan avec un correcteur
   `π t`, qui redonne l'action prévue sur la trajectoire prévue (`π t (prevue t) = U t`).
   Si la boucle corrigée est `k t`-lipschitzienne au pas `t`, l'écart est au plus
   `borneV ε k n`, la même récurrence avec des constantes qui changent de pas en pas
   (`erreur_corrigee`). C'est la marge calculée par le volant : le produit des matrices
   de la boucle corrigée, appliqué aux erreurs passées.
2. **Le tube est uniforme.** Si la boucle corrigée contracte (rapport `p/q < 1`), une
   marge fixe `M` avec `q ε + p M ≤ q M` tient à tout horizon (`tube_uniforme`), et le
   bouclier tient avec elle (`bouclier_tube`).
3. **Deux plans qui se garantissent l'un l'autre.** Le plan lent (la vitesse) suppose
   ce que garantit le plan rapide (le volant), et réciproquement. Si chaque garantie au
   pas `t + 1` ne suppose l'autre que jusqu'au pas `t`, les deux tiennent toujours
   (`garanties_croisees`). Sans ce décalage, deux garanties circulaires ne prouvent rien
   (`circulaire_insuffisant`).
4. **Vérifier la règle d'aide pendant le trajet.** `aideVerifiee` teste, sur les
   criticités avant et après un pas, la règle `AideCritique` de `Criticite.lean`. Si le
   test réussit, la règle tient à ce pas (`aideVerifiee_correcte`), et le potentiel de
   criticité baisse (`aideVerifiee_potentiel`). Le trajet compte les pas où il réussit. -/

namespace AMAS
namespace CommandeApprise

/-! ## La marge en boucle ouverte croît sans fin -/

/-- Dès que `k ≥ 1`, la borne de l'erreur composée en boucle ouverte vaut au moins
`n ε` après `n` pas : elle dépasse toute marge fixe. -/
theorem borne_ouverte_croit {ε k : Nat} (hk : 1 ≤ k) (n : Nat) : n * ε ≤ borne ε k n := by
  induction n with
  | zero => simp [borne]
  | succ n ih =>
    simp only [borne]
    have : borne ε k n ≤ k * borne ε k n := by
      have := Nat.mul_le_mul_right (borne ε k n) hk; simpa using this
    rw [Nat.succ_mul]; omega

/-! ## La boucle corrigée -/

section Corrigee

variable {X A : Type} (f fh : X → A → X) (s₀ : X) (U : Nat → A) (π : Nat → X → A)

/-- La vraie trajectoire, corrigée : à chaque pas, l'action est `π t x`. -/
def corrigee : Nat → X
  | 0 => s₀
  | t + 1 => f (corrigee t) (π t (corrigee t))

/-- La borne, avec une erreur et une constante par pas. -/
def borneV (ε k : Nat → Nat) : Nat → Nat
  | 0 => 0
  | n + 1 => ε n + k n * borneV ε k n

/-- **Erreur composée en boucle corrigée.** Le correcteur redonne l'action prévue sur
la trajectoire prévue ; la boucle corrigée est `k t`-lipschitzienne au pas `t` ; le
modèle se trompe d'au plus `ε t` là où il est couvert. Alors l'écart entre la
trajectoire prévue et la vraie, corrigée, est au plus `borneV ε k n`. -/
theorem erreur_corrigee (e : Ecart X) (Couvert : X → A → Prop) {ε k : Nat → Nat}
    (hπ : ∀ t, π t (prevue fh s₀ U t) = U t)
    (hl : ∀ t x y, e.d (f x (π t x)) (f y (π t y)) ≤ k t * e.d x y)
    (hm : ∀ t x u, Couvert x u → e.d (fh x u) (f x u) ≤ ε t) (n : Nat)
    (hc : ∀ t, t < n → Couvert (prevue fh s₀ U t) (U t)) :
    e.d (prevue fh s₀ U n) (corrigee f s₀ π n) ≤ borneV ε k n := by
  induction n with
  | zero => simp [prevue, corrigee, borneV, e.nul]
  | succ n ih =>
    have h₁ := ih fun t ht => hc t (by omega)
    have h₂ := hm n _ _ (hc n (by omega))
    have h₃ := hl n (prevue fh s₀ U n) (corrigee f s₀ π n)
    rw [hπ n] at h₃
    have h₄ := e.triangle (fh (prevue fh s₀ U n) (U n)) (f (prevue fh s₀ U n) (U n))
      (f (corrigee f s₀ π n) (π n (corrigee f s₀ π n)))
    have h₅ : k n * e.d (prevue fh s₀ U n) (corrigee f s₀ π n) ≤ k n * borneV ε k n :=
      Nat.mul_le_mul_left (k n) h₁
    simp only [prevue, corrigee, borneV]
    omega

/-- Avec des constantes fixes, la borne corrigée est celle de `CommandeApprise`. -/
theorem borneV_constante (ε k n : Nat) : borneV (fun _ => ε) (fun _ => k) n = borne ε k n := by
  induction n with
  | zero => rfl
  | succ n ih => simp only [borneV, borne, ih]

/-- **Le tube est uniforme.** Si la boucle corrigée contracte d'un rapport `p/q`
(`q × écart après ≤ p × écart avant`) et si la marge `M` vérifie `q ε + p M ≤ q M`
(soit `M ≥ q ε / (q − p)`), l'écart reste sous `M` à tout horizon. -/
theorem tube_uniforme (e : Ecart X) (Couvert : X → A → Prop) {ε p q M : Nat} (hq : 0 < q)
    (hπ : ∀ t, π t (prevue fh s₀ U t) = U t)
    (hl : ∀ t x y, q * e.d (f x (π t x)) (f y (π t y)) ≤ p * e.d x y)
    (hm : ∀ x u, Couvert x u → e.d (fh x u) (f x u) ≤ ε)
    (hM : q * ε + p * M ≤ q * M) (n : Nat)
    (hc : ∀ t, t < n → Couvert (prevue fh s₀ U t) (U t)) :
    e.d (prevue fh s₀ U n) (corrigee f s₀ π n) ≤ M := by
  induction n with
  | zero => simp [prevue, corrigee, e.nul]
  | succ n ih =>
    have h₁ := ih fun t ht => hc t (by omega)
    have h₂ := hm _ _ (hc n (by omega))
    have h₃ := hl n (prevue fh s₀ U n) (corrigee f s₀ π n)
    rw [hπ n] at h₃
    have h₄ := e.triangle (fh (prevue fh s₀ U n) (U n)) (f (prevue fh s₀ U n) (U n))
      (f (corrigee f s₀ π n) (π n (corrigee f s₀ π n)))
    simp only [prevue, corrigee]
    generalize e.d (fh (prevue fh s₀ U n) (U n)) (f (corrigee f s₀ π n) (π n (corrigee f s₀ π n))) = D at *
    generalize e.d (fh (prevue fh s₀ U n) (U n)) (f (prevue fh s₀ U n) (U n)) = E₁ at *
    generalize e.d (f (prevue fh s₀ U n) (U n)) (f (corrigee f s₀ π n) (π n (corrigee f s₀ π n))) = C at *
    generalize e.d (prevue fh s₀ U n) (corrigee f s₀ π n) = d at *
    have h₅ : q * D ≤ q * E₁ + q * C := by rw [← Nat.mul_add]; exact Nat.mul_le_mul_left q h₄
    have h₆ : q * E₁ ≤ q * ε := Nat.mul_le_mul_left q h₂
    have h₇ : p * d ≤ p * M := Nat.mul_le_mul_left p h₁
    exact Nat.le_of_mul_le_mul_left (by omega) hq

/-- **Bouclier à tube.** Une contrainte `c ≤ Lim` qui ne varie pas plus que l'écart :
si le plan la respecte avec la marge fixe `M` du tube, la vraie trajectoire corrigée la
respecte, à tout horizon. -/
theorem bouclier_tube (e : Ecart X) (Couvert : X → A → Prop) {ε p q M : Nat} (hq : 0 < q)
    (hπ : ∀ t, π t (prevue fh s₀ U t) = U t)
    (hl : ∀ t x y, q * e.d (f x (π t x)) (f y (π t y)) ≤ p * e.d x y)
    (hm : ∀ x u, Couvert x u → e.d (fh x u) (f x u) ≤ ε)
    (hM : q * ε + p * M ≤ q * M)
    (c : X → Nat) (hcl : ∀ x y, c y ≤ c x + e.d x y) (Lim n : Nat)
    (hc : ∀ t, t < n → Couvert (prevue fh s₀ U t) (U t))
    (hmarge : c (prevue fh s₀ U n) + M ≤ Lim) :
    c (corrigee f s₀ π n) ≤ Lim := by
  have h₁ := tube_uniforme f fh s₀ U π e Couvert hq hπ hl hm hM n hc
  have h₂ := hcl (prevue fh s₀ U n) (corrigee f s₀ π n)
  omega

end Corrigee

/-! ## Deux plans qui se garantissent l'un l'autre -/

/-- **Garanties croisées.** `Gl t` : ce que garantit le plan lent au pas `t` (la
vitesse reste dans sa marge) ; `Gr t` : ce que garantit le plan rapide (la voiture
reste dans son couloir). Chacun, pour garantir au pas `t + 1`, ne suppose l'autre que
jusqu'au pas `t`. Alors les deux garanties tiennent à tout pas. -/
theorem garanties_croisees (Gl Gr : Nat → Prop) (h0 : Gl 0 ∧ Gr 0)
    (hl : ∀ t, (∀ s, s ≤ t → Gr s ∧ Gl s) → Gl (t + 1))
    (hr : ∀ t, (∀ s, s ≤ t → Gl s ∧ Gr s) → Gr (t + 1)) :
    ∀ t, Gl t ∧ Gr t := by
  have : ∀ t, ∀ s, s ≤ t → Gl s ∧ Gr s := by
    intro t
    induction t with
    | zero => intro s hs; have : s = 0 := by omega
              subst this; exact h0
    | succ t ih =>
      intro s hs
      by_cases h : s ≤ t
      · exact ih s h
      · have : s = t + 1 := by omega
        subst this
        exact ⟨hl t fun s hs => (ih s hs).symm, hr t ih⟩
  exact fun t => this t t (Nat.le_refl t)

/-- **Sans décalage, rien.** Deux garanties qui se supposent l'une l'autre au même
pas sont satisfaites par deux propriétés fausses. -/
theorem circulaire_insuffisant :
    ∃ Gl Gr : Nat → Prop, (∀ t, Gr t → Gl t) ∧ (∀ t, Gl t → Gr t) ∧ ¬ Gl 0 :=
  ⟨fun _ => False, fun _ => False, fun _ h => h, fun _ h => h, id⟩

/-! ## Vérifier la règle d'aide pendant le trajet -/

/-- Le test fait à chaque aide : l'agent aidé `a` est strictement moins critique après,
et tout agent est, après, au plus aussi critique qu'avant, ou strictement moins
critique que `a` ne l'était. -/
def aideVerifiee {α : Type} (agents : List α) (cx cy : α → Nat) (a : α) : Bool :=
  decide (cy a < cx a) && agents.all fun b => decide (cy b ≤ cx b) || decide (cy b < cx a)

/-- **Le test est correct** : s'il réussit, la règle `AideCritique` tient à ce pas pour
tous les agents de la liste. -/
theorem aideVerifiee_correcte {α : Type} (agents : List α) (cx cy : α → Nat) (a : α)
    (h : aideVerifiee agents cx cy a = true) :
    cy a < cx a ∧ ∀ b, b ∈ agents → cy b ≤ cx b ∨ cy b < cx a := by
  simp only [aideVerifiee, Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true,
    Bool.or_eq_true] at h
  exact ⟨h.1, fun b hb => h.2 b hb⟩

/-- **Le potentiel baisse** : pour une criticité dont la liste d'agents est complète, un
pas où le test réussit fait baisser strictement le potentiel `Σ_b B ^ criticité(b)` de
`Criticite.lean`. Si tous les pas d'aide réussissent le test, les aides ne peuvent pas
tourner en rond. -/
theorem aideVerifiee_potentiel {E : Environnement} {D : Dynamique E} (C : Dynamique.Criticite D)
    (x y : D.Etat) (a : D.Agent)
    (h : aideVerifiee C.agents (C.cr x) (C.cr y) a = true) :
    C.potentiel y < C.potentiel x := by
  obtain ⟨hdec, hb⟩ := aideVerifiee_correcte C.agents (C.cr x) (C.cr y) a h
  exact C.potentiel_mouvement x y ⟨a, hdec, fun b => hb b (C.complet b)⟩

/-! ## Juger une décision sans dire d'avance qui est aidé -/

/-- Le test fait à chaque changement de voie : existe-t-il un agent pour qui la décision
est une aide ? `cx` : les criticités si l'on reste ; `cy` : si l'on change. -/
def aideExiste {α : Type} (agents : List α) (cx cy : α → Nat) : Bool :=
  agents.any fun a => aideVerifiee agents cx cy a

/-- **Une décision acceptée fait baisser le potentiel**, par rapport à celle qu'elle
remplace. -/
theorem aideExiste_potentiel {E : Environnement} {D : Dynamique E} (C : Dynamique.Criticite D)
    (x y : D.Etat) (h : aideExiste C.agents (C.cr x) (C.cr y) = true) :
    C.potentiel y < C.potentiel x := by
  obtain ⟨a, _, ha⟩ := List.any_eq_true.mp h
  exact aideVerifiee_potentiel C x y a ha

/-- **Il suffit d'essayer un seul agent** : le plus critique de ceux qui vont mieux. Si la
décision n'est pas une aide pour lui, elle ne l'est pour personne. -/
theorem aideExiste_meilleur {α : Type} (agents : List α) (cx cy : α → Nat) (m : α)
    (hm : cy m < cx m) (hmax : ∀ a, a ∈ agents → cy a < cx a → cx a ≤ cx m)
    (h : aideExiste agents cx cy = true) : aideVerifiee agents cx cy m = true := by
  obtain ⟨a, ha, hv⟩ := List.any_eq_true.mp h
  obtain ⟨hdec, hb⟩ := aideVerifiee_correcte agents cx cy a hv
  have hle := hmax a ha hdec
  simp only [aideVerifiee, Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true, Bool.or_eq_true]
  refine ⟨hm, fun b hbm => ?_⟩
  rcases hb b hbm with h | h
  · exact Or.inl h
  · exact Or.inr (by omega)

/-- **Des règles satisfaites ne bloquent pas une aide.** Si tout agent autre que `a` a une
criticité nulle après la décision (il est coopératif, `nul_ssi_coop`), et si `a` va
mieux, la décision est une aide. Une criticité non nulle pour une règle tenue, comme
avant cette version, ferait échouer le test à tort. -/
theorem satisfaits_ne_bloquent_pas {α : Type} (agents : List α) (cx cy : α → Nat) (a : α)
    (hdec : cy a < cx a) (hz : ∀ b, b ∈ agents → b = a ∨ cy b = 0) :
    aideVerifiee agents cx cy a = true := by
  simp only [aideVerifiee, Bool.and_eq_true, decide_eq_true_eq, List.all_eq_true, Bool.or_eq_true]
  refine ⟨hdec, fun b hb => ?_⟩
  rcases hz b hb with rfl | h
  · exact Or.inl (Nat.le_of_lt hdec)
  · exact Or.inl (by omega)

end CommandeApprise
end AMAS
