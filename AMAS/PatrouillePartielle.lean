import AMAS.Patrouille

/-!
# P4 avec une perception partielle

Les robots ne perçoivent que les cases et les robots à distance au plus `ρ`,
qui peut être bien plus petit que le terrain. On prouve que l'oisiveté reste
bornée (`oisivete_bornee_partielle`), sous les hypothèses de
`ProtocolePartiel` :

* les hypothèses du protocole local (séparation, `ρ ≥ 1`, arbitrage
  synchrone, mise à jour de l'oisiveté, pas sur un plus court chemin vers la
  cible, départage par une priorité injective des cases) ;
* **connexité à l'échelle de ρ** : on ne peut pas couper le terrain en deux
  parties non vides sans qu'une case de l'une soit à distance au plus `ρ`
  d'une case de l'autre ;
* **décision ordinale** : les propositions des robots ne dépendent que des
  positions et du *classement* des oisivetés (pas de leurs valeurs), ce que
  fait le protocole, qui ne compare que des oisivetés.

Argument :

1. **Périodicité** (`positions_periodiques`) : l'état observable (positions,
   classement des oisivetés, cases à oisiveté nulle) ne prend qu'un nombre
   fini de valeurs et évolue de façon déterministe ; par le principe des
   tiroirs, les positions deviennent périodiques.
2. **Couverture** (`couverture`) : dans le régime périodique, une case jamais
   visitée vieillit sans fin et dépasse toutes les cases visitées ; par
   connexité, un robot finit par la percevoir ; la case non visitée la plus
   oisive parmi celles perçues est alors la cible du robot le mieux placé, et
   une mesure (rang de cette case, distance du robot le plus proche) décroît
   strictement jusqu'à ce qu'un robot y entre : contradiction.
3. **Borne** : toutes les cases sont visitées à chaque période.

La borne existe mais n'est pas explicite : elle dépend du moment où le régime
périodique commence et de sa période, au pire de l'ordre du nombre d'états
observables.
-/

namespace AMAS
namespace Patrouille

/-! ## Principe des tiroirs -/

section Tiroirs

variable {α : Type} [DecidableEq α]

/-- Retire la première occurrence de `a`. -/
def retirer (a : α) : List α → List α
  | [] => []
  | b :: l => if b = a then l else b :: retirer a l

theorem mem_retirer (a x : α) (l : List α) (hx : x ∈ l) (hne : x ≠ a) :
    x ∈ retirer a l := by
  induction l with
  | nil => cases hx
  | cons b l ih =>
    simp only [retirer]
    split
    · rename_i hb
      cases hx with
      | head => exact absurd hb hne
      | tail _ h => exact h
    · cases hx with
      | head => exact List.mem_cons_self ..
      | tail _ h => exact List.mem_cons_of_mem _ (ih h)

theorem length_retirer (a : α) (l : List α) (ha : a ∈ l) :
    (retirer a l).length + 1 = l.length := by
  induction l with
  | nil => cases ha
  | cons b l ih =>
    simp only [retirer]
    split
    · simp
    · rename_i hb
      have : a ∈ l := by
        cases ha with
        | head => exact absurd rfl hb
        | tail _ h => exact h
      have := ih this
      simp only [List.length_cons]
      omega

/-- **Tiroirs** : une suite à valeurs dans une liste finie prend deux fois
la même valeur. -/
theorem tiroirs : ∀ n (L : List α) (f : Nat → α), L.length = n → (∀ k, f k ∈ L) →
    ∃ i j, i < j ∧ f i = f j := by
  intro n
  induction n with
  | zero =>
    intro L f hL hf
    have := hf 0
    cases L with
    | nil => cases this
    | cons _ _ => simp at hL
  | succ n ih =>
    intro L f hL hf
    by_cases h : ∃ j, 0 < j ∧ f j = f 0
    · obtain ⟨j, hj, he⟩ := h
      exact ⟨0, j, hj, he.symm⟩
    · have hg : ∀ k, f (k + 1) ∈ retirer (f 0) L := fun k =>
        mem_retirer _ _ _ (hf (k + 1)) (fun he => h ⟨k + 1, by omega, he⟩)
      have hlen := length_retirer (f 0) L (hf 0)
      obtain ⟨i, j, hij, he⟩ := ih (retirer (f 0) L) (fun k => f (k + 1)) (by omega) hg
      exact ⟨i + 1, j + 1, by omega, he⟩

end Tiroirs

/-! ## Listes finies d'états observables -/

/-- Tous les n-uplets d'éléments de `xs`. -/
def tuples {β : Type} (xs : List β) : Nat → List (List β)
  | 0 => [[]]
  | n + 1 => (tuples xs n).flatMap (fun l => xs.map (fun a => a :: l))

theorem mem_tuples {β : Type} (xs : List β) : ∀ n (l : List β), l.length = n →
    (∀ a ∈ l, a ∈ xs) → l ∈ tuples xs n := by
  intro n
  induction n with
  | zero =>
    intro l hl _
    cases l with
    | nil => simp [tuples]
    | cons _ _ => simp at hl
  | succ n ih =>
    intro l hl hm
    cases l with
    | nil => simp at hl
    | cons a l =>
      simp only [tuples, List.mem_flatMap, List.mem_map]
      exact ⟨l, ih l (by simpa using hl) (fun b hb => hm b (List.mem_cons_of_mem _ hb)),
        a, hm a (List.mem_cons_self ..), rfl⟩

def triples {α β γ : Type} (A : List α) (B : List β) (C : List γ) : List (α × β × γ) :=
  A.flatMap (fun a => B.flatMap (fun b => C.map (fun c => (a, b, c))))

theorem mem_triples {α β γ : Type} (A : List α) (B : List β) (C : List γ)
    (a : α) (b : β) (c : γ) (ha : a ∈ A) (hb : b ∈ B) (hc : c ∈ C) :
    (a, b, c) ∈ triples A B C := by
  simp only [triples, List.mem_flatMap, List.mem_map]
  exact ⟨a, ha, b, hb, c, hc, rfl⟩

theorem map_eq_pointwise {α β : Type} (f g : α → β) (l : List α)
    (h : l.map f = l.map g) : ∀ x ∈ l, f x = g x := by
  induction l with
  | nil => intro x hx; cases hx
  | cons b l ih =>
    simp only [List.map_cons, List.cons.injEq] at h
    intro x hx
    cases hx with
    | head => exact h.1
    | tail _ hx => exact ih h.2 x hx

theorem map_congr_mem {α β : Type} (f g : α → β) (l : List α)
    (h : ∀ x ∈ l, f x = g x) : l.map f = l.map g := by
  induction l with
  | nil => rfl
  | cons b l ih =>
    simp only [List.map_cons, List.cons.injEq]
    exact ⟨h b (List.mem_cons_self ..), ih (fun x hx => h x (List.mem_cons_of_mem _ hx))⟩

theorem bool_mem (b : Bool) : b ∈ [true, false] := by cases b <;> simp

variable {T : Terrain} (F : Flotte T)

/-- L'état observable : positions des robots, classement des oisivetés
(comparaisons deux à deux) et cases d'oisiveté nulle. -/
def absOrd (cases : List T.Case) (x : Etat F) :
    List T.Case × List (List Bool) × List Bool :=
  (F.robots.map x.pos,
   cases.map (fun c => cases.map (fun c' => decide (x.ois c ≤ x.ois c'))),
   cases.map (fun c => decide (x.ois c = 0)))

/-- La liste finie de tous les états observables possibles. -/
def etatsObservables (cases : List T.Case) :
    List (List T.Case × List (List Bool) × List Bool) :=
  triples (tuples cases F.robots.length)
    (tuples (tuples [true, false] cases.length) cases.length)
    (tuples [true, false] cases.length)

theorem absOrd_mem (cases : List T.Case) (hc : ∀ c, c ∈ cases) (x : Etat F) :
    absOrd F cases x ∈ etatsObservables F cases := by
  apply mem_triples
  · apply mem_tuples
    · simp
    · intro a _; exact hc a
  · apply mem_tuples
    · simp
    · intro l hl
      simp only [List.mem_map] at hl
      obtain ⟨c, _, rfl⟩ := hl
      apply mem_tuples
      · simp
      · intro b _; exact bool_mem b
  · apply mem_tuples
    · simp
    · intro b _; exact bool_mem b

theorem absOrd_pos (cases : List T.Case) (x y : Etat F)
    (h : absOrd F cases x = absOrd F cases y) : x.pos = y.pos := by
  simp only [absOrd, Prod.mk.injEq] at h
  funext r
  exact map_eq_pointwise _ _ _ h.1 r (F.complet r)

/-! ## Le protocole avec perception partielle -/

variable (prio : T.Case → Nat)

structure ProtocolePartiel (cases : List T.Case) (exec : Nat → Etat F)
    (prop : Nat → F.Robot → T.Case) : Prop where
  complet  : ∀ c, c ∈ cases
  sep      : ∀ a b, T.dist a b = 0 → a = b
  rho1     : 1 ≤ F.rho
  depl     : ∀ t, (exec (t + 1)).pos = deplacer F (exec t) (prop t)
  maj      : ∀ t, (exec (t + 1)).ois = majOisivete F (exec (t + 1)).pos (exec t).ois
  init     : ∀ c, (exec 0).ois c = 0
  pas      : ∀ t r c, Cible F prio (exec t) r c → 1 ≤ T.dist ((exec t).pos r) c →
               T.dist ((exec t).pos r) (prop t r) = 1 ∧
               T.dist (prop t r) c + 1 = T.dist ((exec t).pos r) c
  prioInj  : ∀ a b, prio a = prio b → a = b
  connexe  : ∀ Q : T.Case → Prop, (∃ w, Q w) → (∃ u, ¬ Q u) →
               ∃ u w, ¬ Q u ∧ Q w ∧ T.dist u w ≤ F.rho
  ordinal  : ∃ Φ : List T.Case × List (List Bool) × List Bool → F.Robot → T.Case,
               ∀ t, prop t = Φ (absOrd F cases (exec t))

variable {F} {prio} {cases : List T.Case} {exec : Nat → Etat F}
  {prop : Nat → F.Robot → T.Case}

/-- L'état observable suivant ne dépend que de l'état observable courant. -/
theorem observable_deterministe (P : ProtocolePartiel F prio cases exec prop) (t t' : Nat)
    (h : absOrd F cases (exec t) = absOrd F cases (exec t')) :
    absOrd F cases (exec (t + 1)) = absOrd F cases (exec (t' + 1)) := by
  obtain ⟨Φ, hΦ⟩ := P.ordinal
  have hpos := absOrd_pos F cases _ _ h
  have hprop : prop t = prop t' := by rw [hΦ t, hΦ t', h]
  have hP1 : (exec (t + 1)).pos = (exec (t' + 1)).pos := by
    rw [P.depl t, P.depl t', hprop]
    funext r
    unfold deplacer
    by_cases h1 : Avance F (exec t) (prop t') r
    · have h2 : Avance F (exec t') (prop t') r := by
        unfold Avance at h1 ⊢; rw [← hpos]; exact h1
      simp only [h1, h2, ite_true]
    · have h2 : ¬ Avance F (exec t') (prop t') r := by
        unfold Avance at h1 ⊢; rw [← hpos]; exact h1
      simp only [h1, h2, ite_false, hpos]
  have hold : ∀ c ∈ cases, ∀ c' ∈ cases,
      ((exec t).ois c ≤ (exec t).ois c' ↔ (exec t').ois c ≤ (exec t').ois c') := by
    simp only [absOrd, Prod.mk.injEq] at h
    intro c hc c' hc'
    have h1 := map_eq_pointwise _ _ _ h.2.1 c hc
    have h2 := map_eq_pointwise _ _ _ h1 c' hc'
    exact decide_eq_decide.mp h2
  simp only [absOrd, Prod.mk.injEq]
  refine ⟨by rw [hP1], ?_, ?_⟩
  · apply map_congr_mem
    intro c hc
    apply map_congr_mem
    intro c' hc'
    apply decide_eq_decide.mpr
    rw [P.maj t, P.maj t', hP1]
    unfold majOisivete
    by_cases h1 : ∃ r, (exec (t' + 1)).pos r = c <;>
      by_cases h2 : ∃ r, (exec (t' + 1)).pos r = c' <;>
      simp only [h1, h2, ite_true, ite_false] <;> (try simp) <;> exact hold c hc c' hc'
  · apply map_congr_mem
    intro c _
    apply decide_eq_decide.mpr
    rw [P.maj t, P.maj t', hP1]
    unfold majOisivete
    by_cases h1 : ∃ r, (exec (t' + 1)).pos r = c <;> simp only [h1, ite_true, ite_false] <;> omega

/-! ## 1. Périodicité -/

/-- **Périodicité** : à partir d'un instant `i`, les positions se répètent
avec une période `p > 0`. -/
theorem positions_periodiques (P : ProtocolePartiel F prio cases exec prop) :
    ∃ i p, 0 < p ∧ ∀ t, i ≤ t → (exec (t + p)).pos = (exec t).pos := by
  classical
  obtain ⟨i, j, hij, he⟩ := tiroirs _ (etatsObservables F cases)
    (fun k => absOrd F cases (exec k)) rfl (fun k => absOrd_mem F cases P.complet _)
  have hk : ∀ k, absOrd F cases (exec (i + k)) = absOrd F cases (exec (j + k)) := by
    intro k
    induction k with
    | zero => exact he
    | succ k ih => exact observable_deterministe P _ _ ih
  refine ⟨i, j - i, by omega, fun t ht => ?_⟩
  have := absOrd_pos F cases _ _ (hk (t - i))
  rw [show i + (t - i) = t by omega, show j + (t - i) = t + (j - i) by omega] at this
  exact this.symm

section Regime

variable (P : ProtocolePartiel F prio cases exec prop) (i p : Nat) (hp : 0 < p)
  (hper : ∀ t, i ≤ t → (exec (t + p)).pos = (exec t).pos)

include hper in
theorem periodique_mult : ∀ k t, i ≤ t → (exec (t + p * k)).pos = (exec t).pos := by
  intro k
  induction k with
  | zero => intro t _; simp
  | succ k ih =>
    intro t ht
    rw [Nat.mul_succ, ← Nat.add_assoc, hper _ (by omega)]
    exact ih t ht

/-- Les cases visitées pendant une période du régime. -/
def Visitee (c : T.Case) : Prop :=
  ∃ t0, i ≤ t0 ∧ t0 < i + p ∧ ∃ r, (exec t0).pos r = c

include hp hper in
/-- Toute case occupée après `i` est visitée à chaque période. -/
theorem occupee_visitee (t : Nat) (ht : i ≤ t) (r : F.Robot) (c : T.Case)
    (h : (exec t).pos r = c) : Visitee (exec := exec) i p c := by
  have hd := Nat.div_add_mod (t - i) p
  have hm := Nat.mod_lt (t - i) hp
  refine ⟨i + (t - i) % p, by omega, by omega, r, ?_⟩
  have := periodique_mult (exec := exec) i p hper ((t - i) / p) (i + (t - i) % p) (by omega)
  rw [show i + (t - i) % p + p * ((t - i) / p) = t by omega] at this
  rw [← this]; exact h

include hp hper P in
/-- Une case visitée a une oisiveté `< p` dans tout le régime. -/
theorem visitee_bornee (c : T.Case) (hv : Visitee (exec := exec) i p c) (t : Nat)
    (ht : i + p ≤ t) : (exec t).ois c < p := by
  obtain ⟨t0, h1, h2, r, hr⟩ := hv
  have hd := Nat.div_add_mod (t - t0) p
  have hm := Nat.mod_lt (t - t0) hp
  let t1 := t0 + p * ((t - t0) / p)
  have hpos := periodique_mult (exec := exec) i p hper ((t - t0) / p) t0 h1
  have hocc : (exec t1).pos r = c := by rw [hpos]; exact hr
  have h0 : (exec t1).ois c = 0 := by
    cases ht1 : t1 with
    | zero => rw [ht1] at hocc; exact P.init c
    | succ s =>
      rw [ht1] at hocc
      exact occupee_nulle F exec P.maj s r c hocc
  have hg := croissance_oisivete F exec P.maj t1 ((t - t0) % p) c
  rw [show t1 + (t - t0) % p = t by omega] at hg
  omega

include hp hper P in
/-- Une case non visitée dans le régime vieillit d'un par cycle. -/
theorem non_visitee_croit (c : T.Case) (hnv : ¬ Visitee (exec := exec) i p c) :
    ∀ d, (exec (i + d)).ois c = (exec i).ois c + d := by
  intro d
  induction d with
  | zero => rfl
  | succ d ih =>
    rw [← Nat.add_assoc, P.maj]
    unfold majOisivete
    have : ¬ ∃ r, (exec (i + d + 1)).pos r = c := fun ⟨r, hr⟩ =>
      hnv (occupee_visitee (exec := exec) i p hp hper _ (by omega) r c hr)
    simp only [this, ite_false]
    omega

/-! ## 2. Couverture -/

/-- Ordre lexicographique (oisiveté, priorité) à l'instant `t`. -/
def LexGt (t : Nat) (a b : T.Case) : Prop :=
  (exec t).ois b < (exec t).ois a ∨ ((exec t).ois a = (exec t).ois b ∧ prio b < prio a)

/-- `c` est perçue par un robot à l'instant `t`. -/
def Percue (t : Nat) (c : T.Case) : Prop := ∃ r, T.dist ((exec t).pos r) c ≤ F.rho

/-- `c` est la case non visitée la plus oisive parmi celles perçues. -/
def MaxPercue (t : Nat) (c : T.Case) : Prop :=
  ¬ Visitee (exec := exec) i p c ∧ Percue (exec := exec) t c ∧
  ∀ c', ¬ Visitee (exec := exec) i p c' → Percue (exec := exec) t c' →
    ¬ LexGt (exec := exec) (prio := prio) t c' c

open Classical in
/-- Nombre de cases non visitées plus oisives que `c`. -/
noncomputable def rangCase (t : Nat) (c : T.Case) : Nat :=
  Feux.compte cases (fun a => decide (¬ Visitee (exec := exec) i p a ∧
    LexGt (exec := exec) (prio := prio) t a c))

include hp hper P in
theorem lexgt_invariant (t : Nat) (ht : i ≤ t) (a b : T.Case)
    (ha : ¬ Visitee (exec := exec) i p a) (hb : ¬ Visitee (exec := exec) i p b) :
    LexGt (exec := exec) (prio := prio) (t + 1) a b ↔
      LexGt (exec := exec) (prio := prio) t a b := by
  have h1 := non_visitee_croit P i p hp hper a ha (t - i)
  have h2 := non_visitee_croit P i p hp hper a ha (t + 1 - i)
  have h3 := non_visitee_croit P i p hp hper b hb (t - i)
  have h4 := non_visitee_croit P i p hp hper b hb (t + 1 - i)
  rw [show i + (t - i) = t by omega] at h1 h3
  rw [show i + (t + 1 - i) = t + 1 by omega] at h2 h4
  unfold LexGt
  omega

include hp hper P in
theorem rang_invariant (t : Nat) (ht : i ≤ t) (c : T.Case)
    (hc : ¬ Visitee (exec := exec) i p c) :
    rangCase (cases := cases) (prio := prio) (exec := exec) i p (t + 1) c =
      rangCase (cases := cases) (prio := prio) (exec := exec) i p t c := by
  unfold rangCase
  congr 1
  funext a
  apply decide_eq_decide.mpr
  constructor
  · intro ⟨ha, hl⟩
    exact ⟨ha, (lexgt_invariant P i p hp hper t ht a c ha hc).mp hl⟩
  · intro ⟨ha, hl⟩
    exact ⟨ha, (lexgt_invariant P i p hp hper t ht a c ha hc).mpr hl⟩

include P in
theorem maxPercue_existe (t : Nat) (w : T.Case) (hw : ¬ Visitee (exec := exec) i p w)
    (hpw : Percue (exec := exec) t w) :
    ∃ c, MaxPercue (exec := exec) (prio := prio) i p t c := by
  obtain ⟨cm, _, ⟨hcmv, hcmp⟩, hcm⟩ := existe_max_sous cases
    (fun a => ¬ Visitee (exec := exec) i p a ∧ Percue (exec := exec) t a) (exec t).ois
    ⟨w, P.complet w, hw, hpw⟩
  obtain ⟨c, _, ⟨hcv, hcp, hce⟩, hcmax⟩ := existe_max_sous cases
    (fun a => ¬ Visitee (exec := exec) i p a ∧ Percue (exec := exec) t a ∧
      (exec t).ois a = (exec t).ois cm) prio ⟨cm, P.complet cm, hcmv, hcmp, rfl⟩
  refine ⟨c, hcv, hcp, fun c' hv' hp' => ?_⟩
  have h1 := hcm c' (P.complet c') ⟨hv', hp'⟩
  unfold LexGt
  intro hgt
  rcases hgt with hgt | ⟨heq, hlt⟩
  · omega
  · have := hcmax c' (P.complet c') ⟨hv', hp', by omega⟩
    omega

include hp hper P in
/-- **Descente** : dans le régime (après `i + p + 1`), si un robot perçoit
une case non visitée, on aboutit à une contradiction : la mesure
(rang × (ρ + 1) + distance) décroît strictement jusqu'à ce qu'un robot entre
dans une case non visitée. -/
theorem descente : ∀ N t c d, i + p + 1 ≤ t →
    MaxPercue (exec := exec) (prio := prio) i p t c →
    (∃ r, T.dist ((exec t).pos r) c ≤ d) → d ≤ F.rho →
    rangCase (cases := cases) (prio := prio) (exec := exec) i p t c * (F.rho + 1) + d ≤ N → False := by
  intro N
  induction N with
  | zero =>
    intro t c d ht hmax ⟨r, hr⟩ _ hN
    have hd0 : T.dist ((exec t).pos r) c = 0 := by omega
    exact hmax.1 (occupee_visitee (exec := exec) i p hp hper t (by omega) r c
      (P.sep _ _ hd0))
  | succ N ih =>
    intro t c d ht hmax ⟨r1, hr1⟩ hdr hN
    obtain ⟨hcv, _, hcmax⟩ := hmax
    have hlibre : ∀ r, (exec t).pos r ≠ c := fun r hr =>
      hcv (occupee_visitee (exec := exec) i p hp hper t (by omega) r c hr)
    have hgrow := non_visitee_croit P i p hp hper c hcv (t - i)
    rw [show i + (t - i) = t by omega] at hgrow
    have hcbig : p < (exec t).ois c := by omega
    -- le robot le mieux placé parmi ceux qui perçoivent `c`
    obtain ⟨b1, _, hb1q, hb1⟩ := existe_min_sous F.robots
      (fun g => T.dist ((exec t).pos g) c ≤ F.rho) (fun g => T.dist ((exec t).pos g) c)
      ⟨r1, F.complet r1, by omega⟩
    obtain ⟨b, _, hbq, hbmin⟩ := existe_min_sous F.robots
      (fun g => T.dist ((exec t).pos g) c = T.dist ((exec t).pos b1) c) F.rang
      ⟨b1, F.complet b1, rfl⟩
    have hbd : T.dist ((exec t).pos b) c ≤ d := by
      have := hb1 r1 (F.complet r1) (by omega)
      omega
    have hresp : Responsable F (exec t) b c := by
      intro r' ⟨hne, _⟩
      by_cases hr' : T.dist ((exec t).pos r') c ≤ F.rho
      · have hd := hb1 r' (F.complet r') hr'
        by_cases hlt : T.dist ((exec t).pos b) c < T.dist ((exec t).pos r') c
        · exact Or.inl hlt
        · have heq : T.dist ((exec t).pos r') c = T.dist ((exec t).pos b1) c := by omega
          have hrg := hbmin r' (F.complet r') heq
          have hrne : F.rang r' ≠ F.rang b := fun h => hne (F.rang_inj _ _ h)
          exact Or.inr ⟨by omega, by omega⟩
      · exact Or.inl (by omega)
    have hper_b : Percoit F (exec t) b c := by unfold Percoit; omega
    -- une case perçue par `b` est soit visitée (oisiveté < p), soit pas plus oisive que `c`
    have hpercu : ∀ c', Percoit F (exec t) b c' →
        (exec t).ois c' < (exec t).ois c ∨
        (¬ Visitee (exec := exec) i p c' ∧ ¬ LexGt (exec := exec) (prio := prio) t c' c) := by
      intro c' hpc'
      by_cases hv : Visitee (exec := exec) i p c'
      · have := visitee_bornee P i p hp hper c' hv t (by omega)
        exact Or.inl (by omega)
      · exact Or.inr ⟨hv, hcmax c' hv ⟨b, hpc'⟩⟩
    have hvise : Vise F (exec t) b c := by
      refine ⟨hper_b, hresp, by omega, fun c' => ?_⟩
      unfold critEstimee
      split
      · rename_i hh
        rcases hpercu c' hh.1 with h | ⟨_, h⟩
        · omega
        · unfold LexGt at h; omega
      · exact Nat.zero_le _
    have hcible : Cible F prio (exec t) b c := by
      refine ⟨hvise, fun c' hv' => ?_⟩
      have h1 := hv'.2.2.2 c
      have h2 : critEstimee F (exec t) b c = (exec t).ois c := by
        unfold critEstimee
        simp [hper_b, hresp]
      rcases hpercu c' hv'.1 with h | ⟨_, h⟩
      · omega
      · unfold LexGt at h; omega
    have hd1 : 1 ≤ T.dist ((exec t).pos b) c := by
      apply Classical.byContradiction
      intro h
      exact hlibre b (P.sep _ _ (by omega))
    obtain ⟨hadj, hgeo⟩ := P.pas t b c hcible hd1
    obtain ⟨r0, hr0⟩ := absence_blocage F P.rho1 (exec t) (prop t) b c hresp hadj hgeo
    rw [← P.depl] at hr0
    have hd0 : T.dist ((exec (t + 1)).pos r0) c + 1 = T.dist ((exec t).pos b) c := by
      rw [hr0]; exact hgeo
    have hne0 : T.dist ((exec (t + 1)).pos r0) c ≠ 0 := fun h =>
      hcv (occupee_visitee (exec := exec) i p hp hper (t + 1) (by omega) r0 c (P.sep _ _ h))
    have hpc1 : Percue (exec := exec) (t + 1) c := ⟨r0, by omega⟩
    obtain ⟨c', hmax'⟩ := maxPercue_existe (prio := prio) P i p (t + 1) c hcv hpc1
    have hrc := rang_invariant P i p hp hper t (by omega) c hcv
    by_cases hcc : c' = c
    · subst hcc
      apply ih (t + 1) c' (d - 1) (by omega) hmax' ⟨r0, by omega⟩ (by omega)
      rw [hrc]
      omega
    · obtain ⟨hv', ⟨r', hr'⟩, hm'⟩ := hmax'
      have hnot := hm' c hcv hpc1
      have hprio : prio c' ≠ prio c := fun h => hcc (P.prioInj _ _ h)
      have hgt1 : LexGt (exec := exec) (prio := prio) (t + 1) c' c := by
        unfold LexGt at hnot ⊢; omega
      have hgt : LexGt (exec := exec) (prio := prio) t c' c :=
        (lexgt_invariant P i p hp hper t (by omega) c' c hv' hcv).mp hgt1
      have hlt : rangCase (cases := cases) (prio := prio) (exec := exec) i p t c' + 1 ≤
          rangCase (cases := cases) (prio := prio) (exec := exec) i p t c := by
        unfold rangCase
        apply Feux.compte_lt cases _ _ _ c' (P.complet c')
        · simp only [decide_eq_false_iff_not, not_and]
          intro _ h
          unfold LexGt at h; omega
        · simp only [decide_eq_true_eq]; exact ⟨hv', hgt⟩
        · intro a ha
          simp only [decide_eq_true_eq] at ha ⊢
          refine ⟨ha.1, ?_⟩
          have := ha.2
          unfold LexGt at this hgt ⊢; omega
      have hrc' := rang_invariant P i p hp hper t (by omega) c' hv'
      have hmul : (rangCase (cases := cases) (prio := prio) (exec := exec) i p t c' + 1) * (F.rho + 1) ≤
          rangCase (cases := cases) (prio := prio) (exec := exec) i p t c * (F.rho + 1) :=
        Nat.mul_le_mul_right _ hlt
      rw [Nat.succ_mul] at hmul
      apply ih (t + 1) c' (T.dist ((exec (t + 1)).pos r') c') (by omega)
        ⟨hv', ⟨r', hr'⟩, hm'⟩ ⟨r', Nat.le_refl _⟩ hr'
      rw [hrc']
      omega

include hp hper P in
/-- **Couverture** : dans le régime périodique, toute case est visitée. -/
theorem couverture (r0 : F.Robot) : ∀ c, Visitee (exec := exec) i p c := by
  intro c
  apply Classical.byContradiction
  intro hc
  have hvu : Visitee (exec := exec) i p ((exec i).pos r0) :=
    ⟨i, Nat.le_refl _, by omega, r0, rfl⟩
  obtain ⟨u, w, hu, hw, huw⟩ := P.connexe (fun a => ¬ Visitee (exec := exec) i p a)
    ⟨c, hc⟩ ⟨_, fun h => h hvu⟩
  have hu' : Visitee (exec := exec) i p u := Classical.byContradiction hu
  obtain ⟨t0, h1, h2, r, hr⟩ := hu'
  let t1 := t0 + p * 2
  have hpos := periodique_mult (exec := exec) i p hper 2 t0 h1
  have hr1 : (exec t1).pos r = u := by rw [hpos]; exact hr
  have hpw : Percue (exec := exec) t1 w := ⟨r, by rw [hr1]; exact huw⟩
  obtain ⟨c', hmax⟩ := maxPercue_existe (prio := prio) P i p t1 w hw hpw
  obtain ⟨r', hr'⟩ := hmax.2.1
  exact descente P i p hp hper _ t1 c' _ (by omega) hmax ⟨r', Nat.le_refl _⟩ hr' (Nat.le_refl _)

end Regime

/-- **P4 avec perception partielle** : sous les hypothèses de
`ProtocolePartiel`, avec au moins un robot, l'oisiveté de toutes les cases
reste bornée. -/
theorem oisivete_bornee_partielle (P : ProtocolePartiel F prio cases exec prop)
    (r0 : F.Robot) : ∃ B, OisiveteBornee F exec B := by
  obtain ⟨i, p, hp, hper⟩ := positions_periodiques P
  refine ⟨i + p, fun t c => ?_⟩
  by_cases ht : i + p ≤ t
  · have := visitee_bornee P i p hp hper c (couverture P i p hp hper r0 c) t ht
    omega
  · have hg := croissance_oisivete F exec P.maj 0 t c
    rw [Nat.zero_add, P.init c] at hg
    omega

end Patrouille
end AMAS
