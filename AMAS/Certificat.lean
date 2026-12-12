import AMAS.Raffinement

/-!
# Un certificat calculé sur l'organisation réelle

`Raffinement.equi_niveaux` borne la taille de l'organisation `equi` par `2^(kL+1)` fois
l'optimum, pour toute erreur qui décroît au pire rythme admis. C'est une borne **a priori** :
4 à 16 quand on mesure 1,1 à 1,8, et inutilisable sur un pic étroit.

Ce module donne une borne **a posteriori**, calculée par le système sur ce qu'il a exploré.
L'organisation explorée `X` (par exemple l'organisation `equi` elle-même) a évalué l'erreur
sur toutes ses cellules. Toute organisation `u` est faite de cellules ; là où `u` descend sous
une feuille de `X`, on ne sait rien, et l'on suppose, par optimisme, que l'erreur y tombe à
zéro. `opt e X p k` est alors la plus petite erreur totale qu'une organisation à `k` agents
sous `p` pourrait atteindre (un élagage optimal, par programmation dynamique).

1. **Minorant** (`opt_le_somme`). Pour toute organisation `u`, `opt e X p (taille u)` ne
   dépasse pas l'erreur totale de `u`. Aucune hypothèse sur l'erreur : ni `Raffine`, ni
   décroissance.
2. **Certificat** (`certificat`, `certificat_equi`). Si `opt` dépasse `ε` pour tout `k < K`,
   toute organisation d'erreur totale `≤ ε` a au moins `K` agents. Avec `equi_adequat`, la
   règle à un nombre partagé a une erreur `≤ ε` et au plus `taille t / K` fois les agents de
   l'optimum : un rapport que le système calcule lui-même.
3. **Explorer plus ne fait rien perdre** (`opt_mono`, `certificat_mono`). Si `X` s'obtient
   de `Y` en élaguant, le minorant tiré de `Y` est au moins celui tiré de `X`.
4. **Calculable** (`minorant`, `minorant_correct`). Une fonction exécutable renvoie le plus
   grand `K ≤ n` certifié.

C'est l'élagage optimal d'un arbre par programmation dynamique (Chou, Lookabaugh et Gray,
1989), employé comme minorant optimiste : une passerelle, pas une avancée mathématique.
-/

namespace AMAS
namespace Certificat

open Raffinement Arbre

/-! ## Un minimum sur les découpages -/

/-- `mins F z n` : le minimum de `z` et de `F 1, …, F n`. -/
def mins (F : Nat → Nat) (z : Nat) : Nat → Nat
  | 0 => z
  | n + 1 => min (mins F z n) (F (n + 1))

theorem mins_le_z (F : Nat → Nat) (z : Nat) : ∀ n, mins F z n ≤ z
  | 0 => Nat.le_refl z
  | n + 1 => by
      have := mins_le_z F z n
      show min (mins F z n) (F (n + 1)) ≤ z
      omega

theorem mins_le (F : Nat → Nat) (z : Nat) : ∀ n i, 1 ≤ i → i ≤ n → mins F z n ≤ F i
  | 0, i, h1, h2 => by omega
  | n + 1, i, h1, h2 => by
      show min (mins F z n) (F (n + 1)) ≤ F i
      by_cases h : i = n + 1
      · subst h; omega
      · have := mins_le F z n i h1 (by omega)
        omega

theorem mins_mono (F G : Nat → Nat) (z z' : Nat) (hF : ∀ i, F i ≤ G i) (hz : z ≤ z') :
    ∀ n, mins F z n ≤ mins G z' n
  | 0 => hz
  | n + 1 => by
      have := mins_mono F G z z' hF hz n
      have := hF (n + 1)
      show min (mins F z n) (F (n + 1)) ≤ min (mins G z' n) (G (n + 1))
      omega

/-! ## 1. Le minorant optimiste -/

/-- Plus petite erreur totale qu'une organisation à `k` agents sous `p` pourrait atteindre,
sachant l'erreur sur les cellules de `X`, et en la supposant nulle sous ses feuilles. -/
def opt (e : Place → Nat) : Arbre → Place → Nat → Nat
  | feuille, p, k => if k ≤ 1 then e p else 0
  | noeud l r, p, k =>
      mins (fun i => opt e l (false :: p) i + opt e r (true :: p) (k - i)) (e p) (k - 1)

/-- **Minorant** : pour toute organisation `u`, le minimum optimiste à `taille u` agents ne
dépasse pas son erreur totale. Vrai pour toute erreur. -/
theorem opt_le_somme (e : Place → Nat) :
    ∀ (X u : Arbre) (p : Place), opt e X p (taille u) ≤ somme e u p
  | feuille, feuille, p => by simp [opt, taille, somme]
  | feuille, noeud g d, p => by
      have := taille_pos g
      have := taille_pos d
      have h : ¬ (taille g + taille d ≤ 1) := by omega
      simp [opt, taille, h]
  | noeud l r, feuille, p => by simp [opt, taille, somme, mins]
  | noeud l r, noeud g d, p => by
      have hg := taille_pos g
      have hd := taille_pos d
      have il := opt_le_somme e l g (false :: p)
      have ir := opt_le_somme e r d (true :: p)
      show mins (fun i => opt e l (false :: p) i + opt e r (true :: p) (taille g + taille d - i))
          (e p) (taille g + taille d - 1) ≤ somme e g (false :: p) + somme e d (true :: p)
      have hm := mins_le (fun i => opt e l (false :: p) i +
        opt e r (true :: p) (taille g + taille d - i)) (e p) (taille g + taille d - 1)
        (taille g) hg (by omega)
      simp only [Nat.add_sub_cancel_left] at hm
      omega

/-! ## 2. Le certificat -/

/-- **Certificat** : si le minimum optimiste dépasse `ε` pour tout `k < K`, toute
organisation d'erreur totale `≤ ε` a au moins `K` agents. -/
theorem certificat (e : Place → Nat) (X : Arbre) (ε K : Nat)
    (hK : ∀ k, k < K → ε < opt e X [] k) {u : Arbre} (hu : somme e u [] ≤ ε) :
    K ≤ taille u := by
  apply Classical.byContradiction
  intro h
  have h1 := hK (taille u) (by omega)
  have h2 := opt_le_somme e X u []
  omega

/-- **La règle à un nombre partagé, certifiée** : son erreur totale est sous `ε`, et tout
`K` certifié minore la taille de toute organisation d'erreur `≤ ε`. Le rapport
`taille t / K` majore donc son rapport à l'optimum, pour cette instance. -/
theorem certificat_equi (e : Place → Nat) (ε K : Nat) {t : Arbre} (X : Arbre)
    (ht : LocalM e (taille t) ε t []) (hK : ∀ k, k < K → ε < opt e X [] k) :
    somme e t [] ≤ ε ∧ ∀ u : Arbre, somme e u [] ≤ ε → K ≤ taille u :=
  ⟨equi_adequat e ε ht, fun _ hu => certificat e X ε K hK hu⟩

/-! ## 3. Explorer plus ne fait rien perdre -/

/-- Si `X` s'obtient de `Y` en élaguant, le minimum optimiste tiré de `Y` est au moins
celui tiré de `X`. -/
theorem opt_mono (e : Place → Nat) :
    ∀ (X Y : Arbre) (p : Place) (k : Nat), Sous X Y → opt e X p k ≤ opt e Y p k
  | feuille, feuille, _, _, _ => Nat.le_refl _
  | feuille, noeud l r, p, k, _ => by
      by_cases hk : k ≤ 1
      · have h0 : k - 1 = 0 := by omega
        simp [opt, hk, h0, mins]
      · simp [opt, hk]
  | noeud _ _, feuille, _, _, h => absurd h (by simp [Sous])
  | noeud l r, noeud l' r', p, k, h => by
      obtain ⟨hl, hr⟩ : Sous l l' ∧ Sous r r' := h
      show mins _ (e p) (k - 1) ≤ mins _ (e p) (k - 1)
      apply mins_mono _ _ _ _ _ (Nat.le_refl _)
      intro i
      have := opt_mono e l l' (false :: p) i hl
      have := opt_mono e r r' (true :: p) (k - i) hr
      omega

theorem certificat_mono (e : Place → Nat) {X Y : Arbre} (h : Sous X Y) (ε K : Nat)
    (hK : ∀ k, k < K → ε < opt e X [] k) : ∀ k, k < K → ε < opt e Y [] k :=
  fun k hk => Nat.lt_of_lt_of_le (hK k hk) (opt_mono e X Y [] k h)

/-! ## 4. Calculable -/

/-- Le plus grand `K ≤ n` tel que le minimum optimiste dépasse `ε` pour tout `k < K`. -/
def minorant (e : Place → Nat) (X : Arbre) (ε : Nat) : Nat → Nat
  | 0 => 0
  | n + 1 =>
      if minorant e X ε n = n ∧ ε < opt e X [] n then n + 1 else minorant e X ε n

theorem minorant_certifie (e : Place → Nat) (X : Arbre) (ε : Nat) :
    ∀ n k, k < minorant e X ε n → ε < opt e X [] k
  | 0, k, h => absurd h (Nat.not_lt_zero k)
  | n + 1, k, h => by
      simp only [minorant] at h
      by_cases hc : minorant e X ε n = n ∧ ε < opt e X [] n
      · rw [ite_eq_left hc] at h
        by_cases hk : k = n
        · subst hk; exact hc.2
        · exact minorant_certifie e X ε n k (by omega)
      · rw [ite_eq_right hc] at h
        exact minorant_certifie e X ε n k h

/-- **Le minorant calculé est correct** : toute organisation d'erreur totale `≤ ε` a au
moins `minorant e X ε n` agents. -/
theorem minorant_correct (e : Place → Nat) (X : Arbre) (ε n : Nat) {u : Arbre}
    (hu : somme e u [] ≤ ε) : minorant e X ε n ≤ taille u :=
  certificat e X ε _ (minorant_certifie e X ε n) hu

end Certificat
end AMAS
