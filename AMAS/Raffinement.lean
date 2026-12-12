/-!
# Raffiner localement : quand le nombre d'agents change

Une organisation est un arbre de découpes : chaque feuille est un agent responsable d'une
cellule, et `e p` est l'erreur de la cellule `p` (une donnée du problème). Deux situations
non coopératives font évoluer l'organisation, chacune décidée par un seul agent, sans rien
savoir des autres :

* **coupe** : un agent dont l'erreur dépasse le seuil `τ` se divise en deux ;
* **fusion** : deux agents frères se réunissent si la cellule commune est sous le seuil.

C'est la stratégie de marquage d'un raffinement adaptatif, mais **locale** : aucune somme,
aucun maximum sur tout le système.

1. **La dynamique termine** (`evolution_termine`), dans n'importe quel ordre, dès que les
   cellules assez fines sont sous le seuil.
2. **Critère du maximum** (chaque agent sous le seuil). Si l'erreur ne remonte pas quand on
   découpe, toute organisation stable est **la plus petite organisation adéquate**, et elle
   est unique (`stable_optimale`, `stable_unique`). Sans cette hypothèse, une organisation
   stable peut être trop grande (`stable_pas_optimale`).
3. **Critère de la somme** (erreur totale sous le seuil, celui des éléments finis
   adaptatifs). Aucune décision locale n'est optimale : deux problèmes identiques autour
   d'un agent exigent, l'un qu'il se coupe, l'autre non (`localite_impossible`). Le prix
   est borné : l'organisation locale n'a pas plus d'agents que la meilleure, et son erreur
   totale ne dépasse pas `N × τ`, où `N` est la taille de la meilleure
   (`prix_de_la_localite`).
4. **Un nombre partagé suffit.** Si chaque agent connaît le nombre d'agents `N` et se coupe
   quand `N × e > ε`, l'erreur totale reste sous `ε` (`equi_adequat`). Si de plus l'erreur
   des deux enfants ne dépasse pas une fraction fixe `a / (a + c) < 1` de celle du parent,
   l'organisation n'a pas plus de `2^(J+1)` fois les agents de la meilleure, où `J` ne dépend
   que de cette fraction (`equi_quasi_optimale`, `profondeur_existe`) : 4 fois pour une
   fraction `1/4`, 8 fois pour `1/2` (`equi_quart`, `equi_moitie`).
5. **Une hypothèse plus faible.** Il suffit que découper ne fasse pas monter l'erreur
   (`Raffine`) et qu'elle ait décru d'une fraction fixe tous les `L` niveaux
   (`DecroitNiveaux`) : borne `2^(k L + 1)` (`equi_niveaux`, `profondeur_existe_facteur`),
   16 fois pour la fonction lisse de l'essai (`equi_trois_niveaux`).
-/

namespace AMAS
namespace Raffinement

/-- Une organisation : un arbre de découpes, dont les feuilles sont les agents. -/
inductive Arbre where
  | feuille : Arbre
  | noeud : Arbre → Arbre → Arbre
deriving DecidableEq

open Arbre

/-- Une cellule : la suite des choix depuis la racine, le dernier en tête. -/
abbrev Place := List Bool

/-- Le nombre d'agents. -/
def taille : Arbre → Nat
  | feuille => 1
  | noeud g d => taille g + taille d

theorem taille_pos : ∀ t : Arbre, 1 ≤ taille t
  | feuille => Nat.le_refl 1
  | noeud g d => by
      have := taille_pos g
      show 1 ≤ taille g + taille d
      omega

/-- Adéquate pour le critère du maximum : chaque agent est sous le seuil. -/
def Adequat (e : Place → Nat) (τ : Nat) : Arbre → Place → Prop
  | feuille, p => e p ≤ τ
  | noeud g d, p => Adequat e τ g (false :: p) ∧ Adequat e τ d (true :: p)

/-- L'organisation de la règle locale : une cellule est coupée si et seulement si elle
dépasse le seuil. -/
def Local (e : Place → Nat) (τ : Nat) : Arbre → Place → Prop
  | feuille, p => e p ≤ τ
  | noeud g d, p => τ < e p ∧ Local e τ g (false :: p) ∧ Local e τ d (true :: p)

/-- `t` s'obtient de `u` en élaguant. -/
def Sous : Arbre → Arbre → Prop
  | feuille, _ => True
  | noeud _ _, feuille => False
  | noeud g d, noeud g' d' => Sous g g' ∧ Sous d d'

theorem sous_taille : ∀ t u : Arbre, Sous t u → taille t ≤ taille u
  | feuille, u, _ => taille_pos u
  | noeud _ _, feuille, h => by simp [Sous] at h
  | noeud g d, noeud g' d', h => by
      obtain ⟨h1, h2⟩ : Sous g g' ∧ Sous d d' := h
      have := sous_taille g g' h1
      have := sous_taille d d' h2
      show taille g + taille d ≤ taille g' + taille d'
      omega

theorem sous_antisymm : ∀ t u : Arbre, Sous t u → Sous u t → t = u
  | feuille, feuille, _, _ => rfl
  | feuille, noeud _ _, _, h => by simp [Sous] at h
  | noeud _ _, feuille, h, _ => by simp [Sous] at h
  | noeud g d, noeud g' d', h, h' => by
      obtain ⟨h1, h2⟩ : Sous g g' ∧ Sous d d' := h
      obtain ⟨h1', h2'⟩ : Sous g' g ∧ Sous d' d := h'
      rw [sous_antisymm g g' h1 h1', sous_antisymm d d' h2 h2']

/-! ## Critère du maximum -/

/-- **La règle locale fait le minimum.** Toute organisation adéquate contient celle de la
règle locale : une cellule au-dessus du seuil doit être coupée, quoi qu'on fasse. -/
theorem local_minimal (e : Place → Nat) (τ : Nat) : ∀ (t u : Arbre) (p : Place),
    Local e τ t p → Adequat e τ u p → Sous t u
  | feuille, _, _, _, _ => by simp [Sous]
  | noeud g d, feuille, p, ht, hu => by
      obtain ⟨h, -, -⟩ : τ < e p ∧ Local e τ g (false :: p) ∧ Local e τ d (true :: p) := ht
      have hu' : e p ≤ τ := hu
      omega
  | noeud g d, noeud g' d', p, ht, hu => by
      obtain ⟨-, hg, hd⟩ : τ < e p ∧ Local e τ g (false :: p) ∧ Local e τ d (true :: p) := ht
      obtain ⟨ug, ud⟩ : Adequat e τ g' (false :: p) ∧ Adequat e τ d' (true :: p) := hu
      show Sous g g' ∧ Sous d d'
      exact ⟨local_minimal e τ g g' _ hg ug, local_minimal e τ d d' _ hd ud⟩

theorem local_adequat (e : Place → Nat) (τ : Nat) : ∀ (t : Arbre) (p : Place),
    Local e τ t p → Adequat e τ t p
  | feuille, _, h => h
  | noeud g d, p, h => by
      obtain ⟨-, hg, hd⟩ : τ < e p ∧ Local e τ g (false :: p) ∧ Local e τ d (true :: p) := h
      show Adequat e τ g (false :: p) ∧ Adequat e τ d (true :: p)
      exact ⟨local_adequat e τ g _ hg, local_adequat e τ d _ hd⟩

/-- L'organisation de la règle locale est unique. -/
theorem local_unique (e : Place → Nat) (τ : Nat) (t u : Arbre) (p : Place)
    (ht : Local e τ t p) (hu : Local e τ u p) : t = u :=
  sous_antisymm t u (local_minimal e τ t u p ht (local_adequat e τ u p hu))
    (local_minimal e τ u t p hu (local_adequat e τ t p ht))

/-- Couper tant qu'on dépasse le seuil, sur au plus `n` niveaux. -/
def construit (e : Place → Nat) (τ : Nat) : Nat → Place → Arbre
  | 0, _ => feuille
  | n + 1, p =>
      if τ < e p then noeud (construit e τ n (false :: p)) (construit e τ n (true :: p))
      else feuille

/-- Elle existe dès que les cellules de profondeur `n` sont sous le seuil. -/
theorem construit_local (e : Place → Nat) (τ : Nat) : ∀ (n : Nat) (p : Place),
    (∀ q : Place, p.length + n ≤ q.length → e q ≤ τ) → Local e τ (construit e τ n p) p
  | 0, p, h => by
      show e p ≤ τ
      exact h p (by omega)
  | n + 1, p, h => by
      by_cases hc : τ < e p
      · have hg := construit_local e τ n (false :: p)
          (fun q hq => h q (by simp only [List.length_cons] at hq; omega))
        have hd := construit_local e τ n (true :: p)
          (fun q hq => h q (by simp only [List.length_cons] at hq; omega))
        simp only [construit]
        rw [ite_eq_left hc]
        show τ < e p ∧ _ ∧ _
        exact ⟨hc, hg, hd⟩
      · simp only [construit]
        rw [ite_eq_right hc]
        show e p ≤ τ
        omega

/-! ## La dynamique : coupes et fusions -/

/-- Un pas : un agent au-dessus du seuil se coupe, ou deux agents frères dont la cellule
commune est sous le seuil fusionnent. -/
inductive Pas (e : Place → Nat) (τ : Nat) : Arbre → Arbre → Place → Prop
  | coupe {p : Place} : τ < e p → Pas e τ feuille (noeud feuille feuille) p
  | fusion {p : Place} : e p ≤ τ → Pas e τ (noeud feuille feuille) feuille p
  | gauche {g g' d : Arbre} {p : Place} :
      Pas e τ g g' (false :: p) → Pas e τ (noeud g d) (noeud g' d) p
  | droite {g d d' : Arbre} {p : Place} :
      Pas e τ d d' (true :: p) → Pas e τ (noeud g d) (noeud g d') p

/-- Aucun agent n'est en situation non coopérative. -/
def Stable (e : Place → Nat) (τ : Nat) (t : Arbre) (p : Place) : Prop :=
  ∀ u, ¬ Pas e τ t u p

/-- L'erreur ne remonte pas quand on découpe. -/
def Decroissant (e : Place → Nat) : Prop := ∀ (b : Bool) (q : Place), e (b :: q) ≤ e q

theorem pas_non_local (e : Place → Nat) (τ : Nat) {t u : Arbre} {p : Place}
    (h : Pas e τ t u p) : ¬ Local e τ t p := by
  induction h with
  | @coupe p hc =>
      intro hl
      have : e p ≤ τ := hl
      omega
  | @fusion p hc =>
      intro hl
      obtain ⟨h1, -, -⟩ : τ < e p ∧ Local e τ feuille (false :: p) ∧
        Local e τ feuille (true :: p) := hl
      omega
  | @gauche g g' d p _ ih =>
      intro hl
      obtain ⟨-, hg, -⟩ : τ < e p ∧ Local e τ g (false :: p) ∧ Local e τ d (true :: p) := hl
      exact ih hg
  | @droite g d d' p _ ih =>
      intro hl
      obtain ⟨-, -, hd⟩ : τ < e p ∧ Local e τ g (false :: p) ∧ Local e τ d (true :: p) := hl
      exact ih hd

theorem local_stable (e : Place → Nat) (τ : Nat) (t : Arbre) (p : Place)
    (hl : Local e τ t p) : Stable e τ t p :=
  fun _ h => pas_non_local e τ h hl

theorem stable_local (e : Place → Nat) (τ : Nat) (hm : Decroissant e) :
    ∀ (t : Arbre) (p : Place), Stable e τ t p → Local e τ t p
  | feuille, p, hs => by
      show e p ≤ τ
      by_cases hc : τ < e p
      · exact absurd (Pas.coupe hc) (hs _)
      · omega
  | noeud g d, p, hs => by
      have hg : Local e τ g (false :: p) :=
        stable_local e τ hm g _ (fun _ h => hs _ (Pas.gauche h))
      have hd : Local e τ d (true :: p) :=
        stable_local e τ hm d _ (fun _ h => hs _ (Pas.droite h))
      show τ < e p ∧ _ ∧ _
      refine ⟨?_, hg, hd⟩
      cases g with
      | noeud g1 g2 =>
          obtain ⟨h1, -, -⟩ : τ < e (false :: p) ∧ Local e τ g1 (false :: false :: p) ∧
            Local e τ g2 (true :: false :: p) := hg
          have := hm false p
          omega
      | feuille =>
        cases d with
        | noeud d1 d2 =>
            obtain ⟨h1, -, -⟩ : τ < e (true :: p) ∧ Local e τ d1 (false :: true :: p) ∧
              Local e τ d2 (true :: true :: p) := hd
            have := hm true p
            omega
        | feuille =>
            by_cases hc : τ < e p
            · exact hc
            · exact absurd (Pas.fusion (by omega)) (hs _)

/-- **Stable si et seulement si local.** Si l'erreur ne remonte pas quand on découpe, une
organisation où aucun agent ne veut se couper ni fusionner est celle de la règle locale. -/
theorem stable_ssi_local (e : Place → Nat) (τ : Nat) (hm : Decroissant e) (t : Arbre)
    (p : Place) : Stable e τ t p ↔ Local e τ t p :=
  ⟨stable_local e τ hm t p, local_stable e τ t p⟩

/-- **L'organisation stable est la plus petite adéquate.** -/
theorem stable_optimale (e : Place → Nat) (τ : Nat) (hm : Decroissant e) {t : Arbre}
    (hs : Stable e τ t []) (u : Arbre) (hu : Adequat e τ u []) :
    Adequat e τ t [] ∧ taille t ≤ taille u := by
  have hl := stable_local e τ hm t [] hs
  exact ⟨local_adequat e τ t [] hl, sous_taille t u (local_minimal e τ t u [] hl hu)⟩

/-- Deux organisations stables sont égales : l'ordre des coupes et des fusions n'importe pas. -/
theorem stable_unique (e : Place → Nat) (τ : Nat) (hm : Decroissant e) {t u : Arbre}
    (ht : Stable e τ t []) (hu : Stable e τ u []) : t = u :=
  local_unique e τ t u [] (stable_local e τ hm t [] ht) (stable_local e τ hm u [] hu)

/-- Une erreur qui remonte quand on découpe : la cellule `[false]` est pire que la racine. -/
def e0 (q : Place) : Nat := if q = [false] then 5 else 0

/-- **Sans décroissance, une organisation stable peut être trop grande.** Ici trois agents
sont stables, alors qu'un seul suffit : la cellule du milieu ne fusionne pas, car elle
dépasse le seuil, et la racine ne fusionne pas, car ses enfants ne sont pas deux agents. -/
theorem stable_pas_optimale :
    Stable e0 1 (noeud (noeud feuille feuille) feuille) [] ∧ Adequat e0 1 feuille [] ∧
      taille feuille < taille (noeud (noeud feuille feuille) feuille) := by
  refine ⟨?_, by show e0 [] ≤ 1; decide, by simp [taille]⟩
  intro u h
  cases h
  · rename_i h
    cases h
    · rename_i hc
      revert hc
      decide
    · rename_i h
      cases h
      rename_i hc
      revert hc
      decide
    · rename_i h
      cases h
      rename_i hc
      revert hc
      decide
  · rename_i h
    cases h
    rename_i hc
    revert hc
    decide

/-! ## Terminaison -/

/-- Un potentiel : `1` par cellule coupée sous le seuil, et `3 ^ (H - profondeur)` par agent
au-dessus du seuil. -/
def potentiel (e : Place → Nat) (τ H : Nat) : Arbre → Place → Nat
  | feuille, p => if τ < e p then 3 ^ (H - p.length) else 0
  | noeud g d, p => (if e p ≤ τ then 1 else 0) + potentiel e τ H g (false :: p) +
      potentiel e τ H d (true :: p)

theorem potentiel_baisse (e : Place → Nat) (τ H : Nat)
    (hH : ∀ q : Place, H ≤ q.length → e q ≤ τ) {t u : Arbre} {p : Place}
    (h : Pas e τ t u p) : potentiel e τ H u p < potentiel e τ H t p := by
  induction h with
  | @coupe p hc =>
      have hl : p.length < H := Nat.lt_of_not_le (fun hn => absurd (hH p hn) (by omega))
      obtain ⟨k, hk⟩ : ∃ k, H - p.length = k + 1 := ⟨H - p.length - 1, by omega⟩
      have w : ∀ b : Bool,
          (if τ < e (b :: p) then 3 ^ (H - (b :: p).length) else 0) ≤ 3 ^ k := by
        intro b
        split
        · rw [List.length_cons, show H - (p.length + 1) = k by omega]
          exact Nat.le_refl _
        · exact Nat.zero_le _
      have wf := w false
      have wt := w true
      have hp : 0 < 3 ^ k := Nat.pow_pos (by decide)
      show (if e p ≤ τ then 1 else 0)
          + (if τ < e (false :: p) then 3 ^ (H - (false :: p).length) else 0)
          + (if τ < e (true :: p) then 3 ^ (H - (true :: p).length) else 0)
          < (if τ < e p then 3 ^ (H - p.length) else 0)
      rw [ite_eq_right (show ¬ e p ≤ τ by omega), ite_eq_left hc, hk, Nat.pow_succ]
      omega
  | @fusion p hc =>
      show (if τ < e p then 3 ^ (H - p.length) else 0)
          < (if e p ≤ τ then 1 else 0) + potentiel e τ H feuille (false :: p)
            + potentiel e τ H feuille (true :: p)
      rw [ite_eq_right (show ¬ τ < e p by omega), ite_eq_left hc]
      omega
  | @gauche g g' d p _ ih =>
      show (if e p ≤ τ then 1 else 0) + potentiel e τ H g' (false :: p)
            + potentiel e τ H d (true :: p)
          < (if e p ≤ τ then 1 else 0) + potentiel e τ H g (false :: p)
            + potentiel e τ H d (true :: p)
      omega
  | @droite g d d' p _ ih =>
      show (if e p ≤ τ then 1 else 0) + potentiel e τ H g (false :: p)
            + potentiel e τ H d' (true :: p)
          < (if e p ≤ τ then 1 else 0) + potentiel e τ H g (false :: p)
            + potentiel e τ H d (true :: p)
      omega

/-- **Les coupes et les fusions terminent**, dans n'importe quel ordre, si les cellules de
profondeur `H` sont sous le seuil. Aucune décroissance n'est demandée. -/
theorem evolution_termine (e : Place → Nat) (τ H : Nat)
    (hH : ∀ q : Place, H ≤ q.length → e q ≤ τ) (s : Nat → Arbre) :
    ¬ ∀ n, Pas e τ (s n) (s (n + 1)) [] := by
  intro hs
  have key : ∀ n, potentiel e τ H (s n) [] + n ≤ potentiel e τ H (s 0) [] := by
    intro n
    induction n with
    | zero => omega
    | succ n ih =>
        have := potentiel_baisse e τ H hH (hs n)
        omega
  have := key (potentiel e τ H (s 0) [] + 1)
  omega

/-! ## Critère de la somme -/

/-- L'erreur totale. -/
def somme (e : Place → Nat) : Arbre → Place → Nat
  | feuille, p => e p
  | noeud g d, p => somme e g (false :: p) + somme e d (true :: p)

theorem somme_adequat (e : Place → Nat) (τ : Nat) : ∀ (t : Arbre) (p : Place),
    somme e t p ≤ τ → Adequat e τ t p
  | feuille, _, h => h
  | noeud g d, p, h => by
      have h' : somme e g (false :: p) + somme e d (true :: p) ≤ τ := h
      show Adequat e τ g (false :: p) ∧ Adequat e τ d (true :: p)
      exact ⟨somme_adequat e τ g _ (by omega), somme_adequat e τ d _ (by omega)⟩

theorem adequat_somme (e : Place → Nat) (τ : Nat) : ∀ (t : Arbre) (p : Place),
    Adequat e τ t p → somme e t p ≤ taille t * τ
  | feuille, p, h => by
      have : e p ≤ τ := h
      show e p ≤ 1 * τ
      omega
  | noeud g d, p, h => by
      obtain ⟨hg, hd⟩ : Adequat e τ g (false :: p) ∧ Adequat e τ d (true :: p) := h
      have := adequat_somme e τ g _ hg
      have := adequat_somme e τ d _ hd
      show somme e g (false :: p) + somme e d (true :: p) ≤ (taille g + taille d) * τ
      rw [Nat.add_mul]
      omega

/-- **Le prix de la localité.** Si l'erreur totale doit rester sous `τ`, la règle locale au
seuil `τ` n'emploie pas plus d'agents que n'importe quelle organisation qui y parvient, et
son erreur totale ne dépasse pas `N × τ`, où `N` est la taille de cette organisation. -/
theorem prix_de_la_localite (e : Place → Nat) (τ : Nat) {t u : Arbre}
    (ht : Local e τ t []) (hu : somme e u [] ≤ τ) :
    taille t ≤ taille u ∧ somme e t [] ≤ taille u * τ := by
  have hs := sous_taille t u (local_minimal e τ t u [] ht (somme_adequat e τ u [] hu))
  have := adequat_somme e τ t [] (local_adequat e τ t [] ht)
  exact ⟨hs, Nat.le_trans this (Nat.mul_le_mul_right τ hs)⟩

theorem taille_un : ∀ t : Arbre, taille t ≤ 1 → t = feuille
  | feuille, _ => rfl
  | noeud g d, h => by
      have := taille_pos g
      have := taille_pos d
      have h' : taille g + taille d ≤ 1 := h
      exfalso
      omega

theorem taille_deux : ∀ t : Arbre, taille t ≤ 2 → t = feuille ∨ t = noeud feuille feuille
  | feuille, _ => Or.inl rfl
  | noeud g d, h => by
      have := taille_pos g
      have := taille_pos d
      have h' : taille g + taille d ≤ 2 := h
      rw [taille_un g (by omega), taille_un d (by omega)]
      exact Or.inr rfl

theorem taille_trois : ∀ t : Arbre, taille t ≤ 3 → t = feuille ∨ t = noeud feuille feuille ∨
    t = noeud (noeud feuille feuille) feuille ∨ t = noeud feuille (noeud feuille feuille)
  | feuille, _ => Or.inl rfl
  | noeud g d, h => by
      have := taille_pos g
      have := taille_pos d
      have h' : taille g + taille d ≤ 3 := h
      rcases taille_deux g (by omega) with rfl | rfl
      · rcases taille_deux d (by omega) with rfl | rfl
        · exact Or.inr (Or.inl rfl)
        · exact Or.inr (Or.inr (Or.inr rfl))
      · have h2 : taille (noeud feuille feuille) = 2 := rfl
        rw [taille_un d (by omega)]
        exact Or.inr (Or.inr (Or.inl rfl))

/-- Premier problème : la cellule de droite a une erreur qu'on ne peut pas réduire. -/
def e1 (q : Place) : Nat :=
  if q = [] then 10 else if q = [false] then 3 else if q = [true] then 2
  else if q = [false, true] then 1 else if q = [true, true] then 1 else 0

/-- Second problème : le même autour de la cellule de gauche, sans erreur à droite. -/
def e2 (q : Place) : Nat :=
  if q = [] then 10 else if q = [false] then 3 else 0

/-- **Aucune règle locale n'est optimale pour la somme.** Les deux problèmes coïncident sur
la cellule de gauche et tout ce qui est en dessous. Pour le premier, la seule organisation
la plus petite coupe la cellule de gauche ; pour le second, la seule la plus petite ne la
coupe pas. Un agent qui ne voit que sa cellule ne peut pas faire les deux. -/
theorem localite_impossible :
    (∀ q : Place, e1 (q ++ [false]) = e2 (q ++ [false])) ∧
    somme e1 (noeud (noeud feuille feuille) feuille) [] ≤ 4 ∧
    (∀ t, somme e1 t [] ≤ 4 →
      3 ≤ taille t ∧ (taille t = 3 → t = noeud (noeud feuille feuille) feuille)) ∧
    somme e2 (noeud feuille feuille) [] ≤ 4 ∧
    (∀ t, somme e2 t [] ≤ 4 → 2 ≤ taille t ∧ (taille t = 2 → t = noeud feuille feuille)) := by
  refine ⟨?_, by decide, ?_, by decide, ?_⟩
  · intro q
    rcases q with _ | ⟨b, _ | ⟨c, r⟩⟩
    · decide
    · cases b <;> decide
    · simp [e1, e2]
  · intro t h
    have h3 : 3 ≤ taille t := by
      apply Classical.byContradiction
      intro hn
      rcases taille_deux t (by omega) with rfl | rfl <;> revert h <;> decide
    refine ⟨h3, fun ht => ?_⟩
    rcases taille_trois t (by omega) with rfl | rfl | rfl | rfl
    · simp [taille] at ht
    · simp [taille] at ht
    · rfl
    · revert h
      decide
  · intro t h
    have h2 : 2 ≤ taille t := by
      apply Classical.byContradiction
      intro hn
      rw [taille_un t (by omega)] at h
      revert h
      decide
    refine ⟨h2, fun ht => ?_⟩
    rcases taille_deux t (by omega) with rfl | rfl
    · simp [taille] at ht
    · rfl

/-! ## Un nombre partagé suffit

Règle `equi` : chaque agent connaît le nombre d'agents `N` et se coupe si `N × e > ε`.
Si l'erreur totale des deux enfants ne dépasse pas une fraction `a / (a + c) < 1` de celle du
parent, l'organisation stable n'a pas plus de `2^(J+1)` fois le nombre d'agents de la
meilleure, où `J` ne dépend que de cette fraction. -/

/-- Les deux enfants ont ensemble au plus `a / (a + c)` de l'erreur du parent. -/
def DecroitSomme (a c : Nat) (e : Place → Nat) : Prop :=
  ∀ p : Place, (a + c) * (e (false :: p) + e (true :: p)) ≤ a * e p

/-- L'organisation de la règle à seuil `ε / m` : feuille si `m × e ≤ ε`, coupée sinon. -/
def LocalM (e : Place → Nat) (m ε : Nat) : Arbre → Place → Prop
  | feuille, p => m * e p ≤ ε
  | noeud g d, p => ε < m * e p ∧ LocalM e m ε g (false :: p) ∧ LocalM e m ε d (true :: p)

/-- Seulement la condition sur les cellules coupées. -/
def Coupe (e : Place → Nat) (m ε : Nat) : Arbre → Place → Prop
  | feuille, _ => True
  | noeud g d, p => ε < m * e p ∧ Coupe e m ε g (false :: p) ∧ Coupe e m ε d (true :: p)

/-- L'erreur totale des cellules coupées. -/
def interne (e : Place → Nat) : Arbre → Place → Nat
  | feuille, _ => 0
  | noeud g d, p => e p + interne e g (false :: p) + interne e d (true :: p)

theorem localM_coupe (e : Place → Nat) (m ε : Nat) : ∀ (t : Arbre) (p : Place),
    LocalM e m ε t p → Coupe e m ε t p
  | feuille, _, _ => trivial
  | noeud g d, p, h => by
      obtain ⟨h0, hg, hd⟩ : ε < m * e p ∧ LocalM e m ε g (false :: p) ∧
        LocalM e m ε d (true :: p) := h
      show ε < m * e p ∧ _ ∧ _
      exact ⟨h0, localM_coupe e m ε g _ hg, localM_coupe e m ε d _ hd⟩

/-- L'organisation `equi` est adéquate : au seuil `ε / N` avec `N` agents, l'erreur totale
est sous `ε`. -/
theorem localM_somme (e : Place → Nat) (m ε : Nat) : ∀ (t : Arbre) (p : Place),
    LocalM e m ε t p → m * somme e t p ≤ taille t * ε
  | feuille, p, h => by
      have : m * e p ≤ ε := h
      show m * e p ≤ 1 * ε
      omega
  | noeud g d, p, h => by
      obtain ⟨-, hg, hd⟩ : ε < m * e p ∧ LocalM e m ε g (false :: p) ∧
        LocalM e m ε d (true :: p) := h
      have := localM_somme e m ε g _ hg
      have := localM_somme e m ε d _ hd
      show m * (somme e g (false :: p) + somme e d (true :: p)) ≤ (taille g + taille d) * ε
      rw [Nat.mul_add, Nat.add_mul]
      omega

theorem equi_adequat (e : Place → Nat) (ε : Nat) {t : Arbre}
    (ht : LocalM e (taille t) ε t []) : somme e t [] ≤ ε := by
  have h := localM_somme e (taille t) ε t [] ht
  exact Nat.le_of_mul_le_mul_left h (taille_pos t)

/-- Chaque cellule coupée dépasse `ε / m`. -/
theorem coupe_interne (e : Place → Nat) (m ε : Nat) : ∀ (t : Arbre) (p : Place),
    Coupe e m ε t p → ε * taille t ≤ ε + m * interne e t p
  | feuille, _, _ => by show ε * 1 ≤ ε + m * 0; omega
  | noeud g d, p, h => by
      obtain ⟨h0, hg, hd⟩ : ε < m * e p ∧ Coupe e m ε g (false :: p) ∧
        Coupe e m ε d (true :: p) := h
      have := coupe_interne e m ε g _ hg
      have := coupe_interne e m ε d _ hd
      show ε * (taille g + taille d) ≤
        ε + m * (e p + interne e g (false :: p) + interne e d (true :: p))
      rw [Nat.mul_add, Nat.mul_add, Nat.mul_add]
      omega

/-- Sous une cellule, l'erreur cumulée des cellules coupées est bornée par une série
géométrique. -/
theorem interne_borne (a c : Nat) (e : Place → Nat) (hd : DecroitSomme a c e) :
    ∀ (t : Arbre) (p : Place), c * interne e t p ≤ (a + c) * e p
  | feuille, _ => by show c * 0 ≤ _; omega
  | noeud g d, p => by
      have h1 := interne_borne a c e hd g (false :: p)
      have h2 := interne_borne a c e hd d (true :: p)
      have h3 := hd p
      show c * (e p + interne e g (false :: p) + interne e d (true :: p)) ≤ (a + c) * e p
      rw [Nat.mul_add] at h3
      rw [Nat.mul_add, Nat.mul_add, Nat.add_mul]
      omega

/-- **Sous une feuille de la meilleure organisation.** Sur les `J` premiers niveaux, la règle
ajoute au plus `2^J` agents ; plus bas, l'erreur a décru de `(a / (a + c))^J` et chaque
cellule coupée dépasse `ε / m`. -/
theorem sous_une_feuille (a c : Nat) (e : Place → Nat) (hd : DecroitSomme a c e) (m ε : Nat) :
    ∀ (J : Nat) (t : Arbre) (p : Place), Coupe e m ε t p →
      c * (a + c) ^ J * ε * taille t ≤ c * (a + c) ^ J * ε * 2 ^ J + (a + c) * a ^ J * m * e p
  | 0, t, p, h => by
      have h1 := coupe_interne e m ε t p h
      have h2 := interne_borne a c e hd t p
      have h3 := Nat.mul_le_mul_left c h1
      have h4 := Nat.mul_le_mul_left m h2
      simp only [Nat.pow_zero, Nat.mul_one, Nat.mul_add, Nat.mul_assoc,
        Nat.mul_comm, Nat.mul_left_comm] at h3 h4 ⊢
      omega
  | J + 1, feuille, p, _ => by
      have h : c * (a + c) ^ (J + 1) * ε * 1 ≤ c * (a + c) ^ (J + 1) * ε * 2 ^ (J + 1) :=
        Nat.mul_le_mul_left _ (Nat.two_pow_pos _)
      exact Nat.le_add_right_of_le h
  | J + 1, noeud g d, p, h => by
      obtain ⟨-, hg, hd'⟩ : ε < m * e p ∧ Coupe e m ε g (false :: p) ∧
        Coupe e m ε d (true :: p) := h
      have ig := sous_une_feuille a c e hd m ε J g _ hg
      have id := sous_une_feuille a c e hd m ε J d _ hd'
      have hdp := hd p
      have e1 : c * (a + c) ^ (J + 1) * ε = (a + c) * (c * (a + c) ^ J * ε) := by
        rw [Nat.pow_succ]; ac_rfl
      have e2 : (a + c) * a ^ (J + 1) * m = a * ((a + c) * a ^ J * m) := by
        rw [Nat.pow_succ]; ac_rfl
      show c * (a + c) ^ (J + 1) * ε * (taille g + taille d) ≤
        c * (a + c) ^ (J + 1) * ε * 2 ^ (J + 1) + (a + c) * a ^ (J + 1) * m * e p
      rw [e1, e2, Nat.pow_succ]
      generalize c * (a + c) ^ J * ε = X at ig id ⊢
      generalize (a + c) * a ^ J * m = Y at ig id ⊢
      generalize a + c = B at ig id hdp ⊢
      generalize (2 : Nat) ^ J = P at ig id ⊢
      have h1 := Nat.mul_le_mul_left B (Nat.add_le_add ig id)
      have h2 := Nat.mul_le_mul_left Y hdp
      simp only [Nat.mul_two, Nat.mul_add, Nat.mul_assoc, Nat.mul_comm, Nat.mul_left_comm]
        at h1 h2 ⊢
      omega

/-- Une borne par feuille donne une borne sur tout l'arbre, feuille de `u` par feuille. -/
theorem par_feuilles (e : Place → Nat) (m ε K M B : Nat) (hM : 1 ≤ M)
    (base : ∀ (t : Arbre) (p : Place), Coupe e m ε t p → K * taille t ≤ K * M + B * e p) :
    ∀ (u t : Arbre) (p : Place), Coupe e m ε t p →
      K * taille t ≤ K * M * taille u + B * somme e u p
  | feuille, t, p, h => by
      have := base t p h
      show K * taille t ≤ K * M * 1 + B * e p
      rw [Nat.mul_one]
      exact this
  | noeud g' d', feuille, _, _ => by
      have h1 : 1 ≤ M * taille (noeud g' d') := Nat.mul_pos hM (taille_pos _)
      have h2 : K * 1 ≤ K * (M * taille (noeud g' d')) := Nat.mul_le_mul_left K h1
      rw [← Nat.mul_assoc] at h2
      exact Nat.le_add_right_of_le h2
  | noeud g' d', noeud g d, p, h => by
      obtain ⟨-, hg, hd⟩ : ε < m * e p ∧ Coupe e m ε g (false :: p) ∧
        Coupe e m ε d (true :: p) := h
      have := par_feuilles e m ε K M B hM base g' g _ hg
      have := par_feuilles e m ε K M B hM base d' d _ hd
      show K * (taille g + taille d) ≤
        K * M * (taille g' + taille d') + B * (somme e g' (false :: p) + somme e d' (true :: p))
      rw [Nat.mul_add, Nat.mul_add, Nat.mul_add]
      omega

/-- **La règle à un nombre partagé est quasi optimale.** Si les enfants ont ensemble au plus
`a / (a + c)` de l'erreur du parent, et si `J` vérifie `2 (a + c) a^J ≤ c (a + c)^J`,
l'organisation `equi` (feuille si `N e ≤ ε`, coupée sinon, `N` son nombre d'agents) n'a pas
plus de `2^(J+1)` fois les agents de n'importe quelle organisation d'erreur totale `≤ ε`. -/
theorem equi_quasi_optimale (a c J : Nat) (e : Place → Nat) (hc : 0 < c)
    (hd : DecroitSomme a c e) (hJ : 2 * (a + c) * a ^ J ≤ c * (a + c) ^ J)
    (ε : Nat) (hε : 0 < ε) {t u : Arbre} (ht : LocalM e (taille t) ε t [])
    (hu : somme e u [] ≤ ε) : taille t ≤ 2 ^ (J + 1) * taille u := by
  have hco := localM_coupe e (taille t) ε t [] ht
  have g := par_feuilles e (taille t) ε (c * (a + c) ^ J * ε) (2 ^ J)
    ((a + c) * a ^ J * taille t) (Nat.two_pow_pos J)
    (sous_une_feuille a c e hd (taille t) ε J) u t [] hco
  -- g : K N ≤ K 2^J N* + B N S
  have h1 := Nat.mul_le_mul_left ((a + c) * a ^ J * taille t) hu
  have h2 := Nat.mul_le_mul_right (taille t * ε) hJ
  have hK : 0 < c * (a + c) ^ J * ε :=
    Nat.mul_pos (Nat.mul_pos hc (Nat.pow_pos (by omega))) hε
  have key : c * (a + c) ^ J * ε * taille t ≤
      c * (a + c) ^ J * ε * (2 ^ (J + 1) * taille u) := by
    rw [Nat.pow_succ]
    generalize taille t = N at g h1 h2 ⊢
    generalize taille u = M at g h1 h2 ⊢
    generalize somme e u [] = S at g h1 h2 ⊢
    generalize (2 : Nat) ^ J = P at g h1 h2 ⊢
    generalize a ^ J = A at g h1 h2 ⊢
    generalize (a + c) ^ J = Q at g h1 h2 ⊢
    generalize a + c = B at g h1 h2 ⊢
    simp only [Nat.mul_two, Nat.mul_add, Nat.mul_comm, Nat.mul_left_comm] at g h1 h2 ⊢
    omega
  exact Nat.le_of_mul_le_mul_left key hK

/-- Bernoulli : `a (a + c)^J ≥ a^J (a + J c)`. -/
theorem bernoulli (a c : Nat) : ∀ J : Nat, a ^ J * (a + J * c) ≤ a * (a + c) ^ J
  | 0 => by simp
  | J + 1 => by
      have ih := Nat.mul_le_mul_left (a + c) (bernoulli a c J)
      have : a ^ (J + 1) * (a + (J + 1) * c) ≤ (a + c) * (a ^ J * (a + J * c)) := by
        simp only [Nat.pow_succ, Nat.mul_add, Nat.add_mul, Nat.mul_one, Nat.mul_assoc,
          Nat.mul_comm, Nat.mul_left_comm]
        omega
      calc a ^ (J + 1) * (a + (J + 1) * c) ≤ (a + c) * (a ^ J * (a + J * c)) := this
        _ ≤ (a + c) * (a * (a + c) ^ J) := ih
        _ = a * (a + c) ^ (J + 1) := by rw [Nat.pow_succ]; ac_rfl

/-- Un tel `J` existe toujours : la constante ne dépend que de la fraction `a / (a + c)`. -/
theorem profondeur_existe (a c : Nat) (hc : 0 < c) :
    ∃ J, 2 * (a + c) * a ^ J ≤ c * (a + c) ^ J := by
  rcases Nat.eq_zero_or_pos a with rfl | ha
  · exact ⟨1, by simp⟩
  · refine ⟨2 * (a + c) * a, ?_⟩
    have hb := bernoulli a c (2 * (a + c) * a)
    have h1 : a * (2 * (a + c) * c * a ^ (2 * (a + c) * a)) ≤ a * (a + c) ^ (2 * (a + c) * a) := by
      refine Nat.le_trans ?_ hb
      have : a ^ (2 * (a + c) * a) * (2 * (a + c) * a * c) ≤
          a ^ (2 * (a + c) * a) * (a + 2 * (a + c) * a * c) :=
        Nat.mul_le_mul_left _ (Nat.le_add_left _ _)
      refine Nat.le_trans (Nat.le_of_eq ?_) this
      ac_rfl
    have h2 := Nat.le_of_mul_le_mul_left h1 ha
    have h3 : 2 * (a + c) * a ^ (2 * (a + c) * a) ≤ 2 * (a + c) * c * a ^ (2 * (a + c) * a) := by
      have := Nat.mul_le_mul_right (a ^ (2 * (a + c) * a)) (Nat.mul_le_mul_left (2 * (a + c)) hc)
      simpa [Nat.mul_assoc] using this
    have h4 : (a + c) ^ (2 * (a + c) * a) ≤ c * (a + c) ^ (2 * (a + c) * a) :=
      Nat.le_mul_of_pos_left _ hc
    omega

/-- Erreur divisée par 4 au moins à chaque découpe (fonction lisse, constantes par
morceaux) : au plus 4 fois l'optimum. -/
theorem equi_quart (e : Place → Nat) (hd : DecroitSomme 1 3 e) (ε : Nat) (hε : 0 < ε)
    {t u : Arbre} (ht : LocalM e (taille t) ε t []) (hu : somme e u [] ≤ ε) :
    taille t ≤ 4 * taille u :=
  equi_quasi_optimale 1 3 1 e (by decide) hd (by decide) ε hε ht hu

/-- Erreur divisée par 2 au moins : au plus 8 fois l'optimum. -/
theorem equi_moitie (e : Place → Nat) (hd : DecroitSomme 1 1 e) (ε : Nat) (hε : 0 < ε)
    {t u : Arbre} (ht : LocalM e (taille t) ε t []) (hu : somme e u [] ≤ ε) :
    taille t ≤ 8 * taille u :=
  equi_quasi_optimale 1 1 2 e (by decide) hd (by decide) ε hε ht hu

/-! ## Décroissance sur plusieurs niveaux

L'hypothèse `DecroitSomme` porte sur chaque découpe. Sur une fonction lisse, quelques
cellules la violent presque (rapport proche de 1), ce qui rend la constante inutilisable.
On la remplace par deux hypothèses plus faibles :

* `Raffine` : découper ne fait jamais monter l'erreur totale (vrai pour toute projection) ;
* `DecroitNiveaux L a c` : `L` niveaux plus bas, l'erreur totale a décru de `a / (a + c)`. -/

/-- L'erreur totale des cellules situées `j` niveaux sous `p`. -/
def niveau (e : Place → Nat) : Nat → Place → Nat
  | 0, p => e p
  | j + 1, p => niveau e j (false :: p) + niveau e j (true :: p)

/-- La somme des `n` premiers niveaux. -/
def cumul (e : Place → Nat) : Nat → Place → Nat
  | 0, _ => 0
  | n + 1, p => cumul e n p + niveau e n p

/-- La somme des niveaux `L` à `L + n - 1`. -/
def cumulDecale (e : Place → Nat) (L : Nat) : Nat → Place → Nat
  | 0, _ => 0
  | n + 1, p => cumulDecale e L n p + niveau e (n + L) p

/-- Découper ne fait pas monter l'erreur totale. -/
def Raffine (e : Place → Nat) : Prop := ∀ p : Place, e (false :: p) + e (true :: p) ≤ e p

/-- `L` niveaux plus bas, l'erreur totale ne dépasse pas `a / (a + c)` de celle du départ. -/
def DecroitNiveaux (L a c : Nat) (e : Place → Nat) : Prop :=
  ∀ p : Place, (a + c) * niveau e L p ≤ a * e p

theorem niveau_le (e : Place → Nat) (hr : Raffine e) : ∀ (j : Nat) (p : Place),
    niveau e j p ≤ e p
  | 0, _ => Nat.le_refl _
  | j + 1, p => by
      have h0 := niveau_le e hr j (false :: p)
      have h1 := niveau_le e hr j (true :: p)
      have := hr p
      show niveau e j (false :: p) + niveau e j (true :: p) ≤ e p
      omega

theorem cumul_succ (e : Place → Nat) : ∀ (n : Nat) (p : Place),
    cumul e (n + 1) p = e p + cumul e n (false :: p) + cumul e n (true :: p)
  | 0, p => by simp [cumul, niveau]
  | n + 1, p => by
      show cumul e (n + 1) p + niveau e (n + 1) p =
        e p + (cumul e n (false :: p) + niveau e n (false :: p)) +
          (cumul e n (true :: p) + niveau e n (true :: p))
      rw [cumul_succ e n p]
      show e p + cumul e n (false :: p) + cumul e n (true :: p) +
        (niveau e n (false :: p) + niveau e n (true :: p)) = _
      omega

theorem cumul_mono (e : Place → Nat) (n : Nat) (p : Place) :
    ∀ k : Nat, cumul e n p ≤ cumul e (n + k) p
  | 0 => Nat.le_refl _
  | k + 1 => by
      have := cumul_mono e n p k
      show cumul e n p ≤ cumul e (n + k) p + niveau e (n + k) p
      omega

theorem cumul_le (e : Place → Nat) (hr : Raffine e) (p : Place) :
    ∀ n : Nat, cumul e n p ≤ n * e p
  | 0 => by simp [cumul]
  | n + 1 => by
      have := cumul_le e hr p n
      have := niveau_le e hr n p
      show cumul e n p + niveau e n p ≤ (n + 1) * e p
      rw [Nat.succ_mul]
      omega

theorem cumul_add (e : Place → Nat) (L : Nat) (p : Place) :
    ∀ n : Nat, cumul e (L + n) p = cumul e L p + cumulDecale e L n p
  | 0 => by simp [cumulDecale]
  | n + 1 => by
      have h := cumul_add e L p n
      show cumul e (L + n) p + niveau e (L + n) p =
        cumul e L p + (cumulDecale e L n p + niveau e (n + L) p)
      rw [h, Nat.add_comm L n]
      omega

theorem niveau_decale (L a c : Nat) (e : Place → Nat) (hn : DecroitNiveaux L a c e) :
    ∀ (j : Nat) (p : Place), (a + c) * niveau e (j + L) p ≤ a * niveau e j p
  | 0, p => by rw [Nat.zero_add]; exact hn p
  | j + 1, p => by
      have h0 := niveau_decale L a c e hn j (false :: p)
      have h1 := niveau_decale L a c e hn j (true :: p)
      rw [show j + 1 + L = (j + L) + 1 by omega]
      show (a + c) * (niveau e (j + L) (false :: p) + niveau e (j + L) (true :: p)) ≤
        a * (niveau e j (false :: p) + niveau e j (true :: p))
      rw [Nat.mul_add, Nat.mul_add]
      omega

theorem cumulDecale_le (L a c : Nat) (e : Place → Nat) (hn : DecroitNiveaux L a c e)
    (p : Place) : ∀ n : Nat, (a + c) * cumulDecale e L n p ≤ a * cumul e n p
  | 0 => by simp [cumulDecale, cumul]
  | n + 1 => by
      have := cumulDecale_le L a c e hn p n
      have := niveau_decale L a c e hn n p
      show (a + c) * (cumulDecale e L n p + niveau e (n + L) p) ≤
        a * (cumul e n p + niveau e n p)
      rw [Nat.mul_add, Nat.mul_add]
      omega

/-- Tous niveaux confondus, l'erreur sous `p` est au plus `L (a + c) / c` fois la sienne. -/
theorem cumul_borne (L a c : Nat) (e : Place → Nat) (hr : Raffine e)
    (hn : DecroitNiveaux L a c e) (p : Place) (n : Nat) :
    c * cumul e n p ≤ (a + c) * (L * e p) := by
  have h2 := cumulDecale_le L a c e hn p n
  have h3 : cumul e n p ≤ cumul e (L + n) p := by
    have := cumul_mono e n p L
    rwa [Nat.add_comm n L] at this
  have h4 := cumul_le e hr p L
  have m1 : (a + c) * cumul e L p ≤ (a + c) * (L * e p) := Nat.mul_le_mul_left _ h4
  have m2 : a * cumul e n p ≤ a * cumul e (L + n) p := Nat.mul_le_mul_left _ h3
  have m3 : c * cumul e n p ≤ c * cumul e (L + n) p := Nat.mul_le_mul_left _ h3
  have eX : (a + c) * cumul e (L + n) p = (a + c) * cumul e L p + (a + c) * cumulDecale e L n p := by
    rw [cumul_add, Nat.mul_add]
  have eX2 : (a + c) * cumul e (L + n) p = a * cumul e (L + n) p + c * cumul e (L + n) p :=
    Nat.add_mul _ _ _
  omega

theorem interne_cumul (e : Place → Nat) : ∀ (t : Arbre) (p : Place),
    interne e t p ≤ cumul e (taille t) p
  | feuille, _ => Nat.zero_le _
  | noeud g d, p => by
      have hg := interne_cumul e g (false :: p)
      have hd := interne_cumul e d (true :: p)
      have tg := taille_pos g
      have td := taille_pos d
      obtain ⟨n, hn⟩ : ∃ n, taille g + taille d = n + 1 := ⟨taille g + taille d - 1, by omega⟩
      have m1 : cumul e (taille g) (false :: p) ≤ cumul e n (false :: p) := by
        have := cumul_mono e (taille g) (false :: p) (n - taille g)
        rwa [show taille g + (n - taille g) = n by omega] at this
      have m2 : cumul e (taille d) (true :: p) ≤ cumul e n (true :: p) := by
        have := cumul_mono e (taille d) (true :: p) (n - taille d)
        rwa [show taille d + (n - taille d) = n by omega] at this
      show e p + interne e g (false :: p) + interne e d (true :: p) ≤
        cumul e (taille g + taille d) p
      rw [hn, cumul_succ]
      omega

/-- Sous une feuille de la meilleure organisation, avec la décroissance sur `L` niveaux. -/
theorem sous_une_feuille_niveaux (L a c : Nat) (e : Place → Nat) (hr : Raffine e)
    (hn : DecroitNiveaux L a c e) (m ε : Nat) : ∀ (J : Nat) (t : Arbre) (p : Place),
    Coupe e m ε t p →
      c * ε * taille t ≤ c * ε * 2 ^ J + (a + c) * L * m * niveau e J p
  | 0, t, p, h => by
      have h1 := Nat.mul_le_mul_left c (coupe_interne e m ε t p h)
      have h2 := Nat.mul_le_mul_left m
        (Nat.le_trans (Nat.mul_le_mul_left c (interne_cumul e t p))
          (cumul_borne L a c e hr hn p (taille t)))
      show c * ε * taille t ≤ c * ε * 2 ^ 0 + (a + c) * L * m * e p
      generalize interne e t p = I at h1 h2
      generalize cumul e (taille t) p = C at h2
      generalize taille t = N at h1 ⊢
      generalize e p = E at h2 ⊢
      generalize a + c = B at h2 ⊢
      simp only [Nat.pow_zero, Nat.mul_one, Nat.mul_add, Nat.mul_comm, Nat.mul_left_comm]
        at h1 h2 ⊢
      omega
  | J + 1, feuille, p, _ => by
      have h : c * ε * 1 ≤ c * ε * 2 ^ (J + 1) := Nat.mul_le_mul_left _ (Nat.two_pow_pos _)
      exact Nat.le_add_right_of_le h
  | J + 1, noeud g d, p, h => by
      obtain ⟨-, hg, hd⟩ : ε < m * e p ∧ Coupe e m ε g (false :: p) ∧
        Coupe e m ε d (true :: p) := h
      have ig := sous_une_feuille_niveaux L a c e hr hn m ε J g _ hg
      have id := sous_une_feuille_niveaux L a c e hr hn m ε J d _ hd
      show c * ε * (taille g + taille d) ≤ c * ε * 2 ^ (J + 1) +
        (a + c) * L * m * (niveau e J (false :: p) + niveau e J (true :: p))
      rw [Nat.pow_succ, Nat.mul_two, Nat.mul_add, Nat.mul_add, Nat.mul_add]
      omega

/-- `k` fois `L` niveaux plus bas, l'erreur a décru de `(a / (a + c))^k`. -/
theorem niveau_iter (L a c : Nat) (e : Place → Nat) (hn : DecroitNiveaux L a c e) (p : Place) :
    ∀ k : Nat, (a + c) ^ k * niveau e (k * L) p ≤ a ^ k * e p
  | 0 => by simp [niveau]
  | k + 1 => by
      have ih := niveau_iter L a c e hn p k
      have hd := niveau_decale L a c e hn (k * L) p
      rw [Nat.succ_mul, Nat.pow_succ, Nat.pow_succ]
      have h1 := Nat.mul_le_mul_left ((a + c) ^ k) hd
      have h2 := Nat.mul_le_mul_left a ih
      have e1 : (a + c) ^ k * (a + c) * niveau e (k * L + L) p =
          (a + c) ^ k * ((a + c) * niveau e (k * L + L) p) := by ac_rfl
      have e2 : (a + c) ^ k * (a * niveau e (k * L) p) = a * ((a + c) ^ k * niveau e (k * L) p) := by
        ac_rfl
      have e3 : a ^ k * a * e p = a * (a ^ k * e p) := by ac_rfl
      rw [e1, e3]
      rw [e2] at h1
      exact Nat.le_trans h1 h2

/-- **La règle à un nombre partagé est quasi optimale, sous la décroissance sur `L`
niveaux.** Si découper ne fait pas monter l'erreur, si `L` niveaux plus bas elle a décru de
`a / (a + c)`, et si `2 L (a + c) a^k ≤ c (a + c)^k`, l'organisation `equi` n'a pas plus de
`2^(k L + 1)` fois les agents de n'importe quelle organisation d'erreur totale `≤ ε`. -/
theorem equi_niveaux (L a c k : Nat) (e : Place → Nat) (hc : 0 < c) (hr : Raffine e)
    (hn : DecroitNiveaux L a c e) (hk : 2 * L * (a + c) * a ^ k ≤ c * (a + c) ^ k)
    (ε : Nat) (hε : 0 < ε) {t u : Arbre} (ht : LocalM e (taille t) ε t [])
    (hu : somme e u [] ≤ ε) : taille t ≤ 2 ^ (k * L + 1) * taille u := by
  have hco := localM_coupe e (taille t) ε t [] ht
  have base : ∀ (t' : Arbre) (p : Place), Coupe e (taille t) ε t' p →
      c * (a + c) ^ k * ε * taille t' ≤ c * (a + c) ^ k * ε * 2 ^ (k * L) +
        (a + c) * L * a ^ k * taille t * e p := by
    intro t' p h
    have h1 := Nat.mul_le_mul_left ((a + c) ^ k)
      (sous_une_feuille_niveaux L a c e hr hn (taille t) ε (k * L) t' p h)
    have h2 := Nat.mul_le_mul_left ((a + c) * L * taille t) (niveau_iter L a c e hn p k)
    generalize niveau e (k * L) p = D at h1 h2
    generalize taille t' = N' at h1 ⊢
    generalize taille t = N at h1 h2 ⊢
    generalize (2 : Nat) ^ (k * L) = P at h1 ⊢
    generalize a ^ k = A at h2 ⊢
    generalize (a + c) ^ k = Q at h1 h2 ⊢
    generalize a + c = B at h1 h2 ⊢
    generalize e p = E at h2 ⊢
    simp only [Nat.mul_add, Nat.mul_comm, Nat.mul_left_comm] at h1 h2 ⊢
    omega
  have g := par_feuilles e (taille t) ε (c * (a + c) ^ k * ε) (2 ^ (k * L))
    ((a + c) * L * a ^ k * taille t) (Nat.two_pow_pos _) base u t [] hco
  have h1 := Nat.mul_le_mul_left ((a + c) * L * a ^ k * taille t) hu
  have h2 := Nat.mul_le_mul_right (taille t * ε) hk
  have hK : 0 < c * (a + c) ^ k * ε :=
    Nat.mul_pos (Nat.mul_pos hc (Nat.pow_pos (by omega))) hε
  have key : c * (a + c) ^ k * ε * taille t ≤
      c * (a + c) ^ k * ε * (2 ^ (k * L + 1) * taille u) := by
    rw [Nat.pow_succ]
    generalize taille t = N at g h1 h2 ⊢
    generalize taille u = M at g h1 h2 ⊢
    generalize somme e u [] = S at g h1 h2 ⊢
    generalize (2 : Nat) ^ (k * L) = P at g h1 h2 ⊢
    generalize a ^ k = A at g h1 h2 ⊢
    generalize (a + c) ^ k = Q at g h1 h2 ⊢
    generalize a + c = B at g h1 h2 ⊢
    simp only [Nat.mul_two, Nat.mul_add, Nat.mul_comm, Nat.mul_left_comm] at g h1 h2 ⊢
    omega
  exact Nat.le_of_mul_le_mul_left key hK

/-- Le `k` voulu existe toujours, pour tout facteur `F`. -/
theorem profondeur_existe_facteur (F a c : Nat) (hc : 0 < c) :
    ∃ k, 2 * F * (a + c) * a ^ k ≤ c * (a + c) ^ k := by
  rcases Nat.eq_zero_or_pos a with rfl | ha
  · exact ⟨1, by simp⟩
  · refine ⟨2 * F * (a + c) * a, ?_⟩
    have hb := bernoulli a c (2 * F * (a + c) * a)
    have h1 : a * (2 * F * (a + c) * c * a ^ (2 * F * (a + c) * a)) ≤
        a * (a + c) ^ (2 * F * (a + c) * a) := by
      refine Nat.le_trans ?_ hb
      have : a ^ (2 * F * (a + c) * a) * (2 * F * (a + c) * a * c) ≤
          a ^ (2 * F * (a + c) * a) * (a + 2 * F * (a + c) * a * c) :=
        Nat.mul_le_mul_left _ (Nat.le_add_left _ _)
      refine Nat.le_trans (Nat.le_of_eq ?_) this
      ac_rfl
    have h2 := Nat.le_of_mul_le_mul_left h1 ha
    have h3 : 2 * F * (a + c) * a ^ (2 * F * (a + c) * a) ≤
        2 * F * (a + c) * c * a ^ (2 * F * (a + c) * a) := by
      have := Nat.mul_le_mul_right (a ^ (2 * F * (a + c) * a))
        (Nat.mul_le_mul_left (2 * F * (a + c)) hc)
      simpa [Nat.mul_assoc] using this
    have h4 : (a + c) ^ (2 * F * (a + c) * a) ≤ c * (a + c) ^ (2 * F * (a + c) * a) :=
      Nat.le_mul_of_pos_left _ hc
    omega

/-- Erreur divisée par 9 tous les trois niveaux (le cas de la fonction lisse de l'essai,
dont le pire rapport mesuré est 0,100) : au plus 16 fois l'optimum. -/
theorem equi_trois_niveaux (e : Place → Nat) (hr : Raffine e) (hn : DecroitNiveaux 3 1 8 e)
    (ε : Nat) (hε : 0 < ε) {t u : Arbre} (ht : LocalM e (taille t) ε t [])
    (hu : somme e u [] ≤ ε) : taille t ≤ 16 * taille u :=
  equi_niveaux 3 1 8 1 e (by decide) hr hn (by decide) ε hε ht hu

end Raffinement
end AMAS
