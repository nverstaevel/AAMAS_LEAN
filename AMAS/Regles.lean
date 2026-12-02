import AMAS.Permanent
import AMAS.Feux

/-! # Apprendre les règles du jeu, de partie en partie

Des agents jouent ensemble sans connaître l'effet de leurs actions. On distingue deux
niveaux :

* **pendant une partie**, ils suivent un plan qui réussit d'après ce qu'ils croient ;
* **entre les parties**, ils corrigent leurs croyances d'après ce qu'ils ont vu.

Au second niveau, les agents du système sont les **règles** : une par contexte, qui prédit
un effet. Une règle est en situation non coopérative quand la partie l'a prise en défaut.

* `sans_surprise` : si aucune règle n'est prise en défaut, la partie se déroule comme prévu.
* `cooperatif_adequat` : un milieu coopératif de règles rend donc la partie réussie.
* `parties_ratees` : il y a au plus autant de parties ratées que de contextes, quelle que
  soit la façon de généraliser à ce qu'on n'a pas vu, et même en partant de croyances fausses.
* `toujours_un_plan`, `croyance_fausse` : tant que les croyances vérifiées sont justes, il
  reste un plan. N'en trouver aucun révèle une croyance fausse : il faut oublier.
* `impasse` : pourquoi il faut plusieurs parties. -/

namespace AMAS
namespace Regles

open Feux (compte compte_le_length compte_lt)
open Permanent (systemeDe mic_ssi)

/-- Un jeu : l'effet d'une action (celle de toute l'équipe) ne dépend que des règles des
contextes qu'elle met en jeu. -/
structure Jeu where
  Etat   : Type
  Act    : Type
  Ctx    : Type
  Eff    : Type
  depart : Etat
  ctx    : Etat → Act → List Ctx
  suite  : Etat → Act → (Ctx → Eff) → Etat
  locale : ∀ s a f g, (∀ c ∈ ctx s a, f c = g c) → suite s a f = suite s a g

variable (J : Jeu)

/-- La partie que donnent le plan `π` et les règles `f`. -/
def partie (f : J.Ctx → J.Eff) (π : Nat → J.Etat → J.Act) : Nat → J.Etat
  | 0     => J.depart
  | t + 1 => J.suite (partie f π t) (π t (partie f π t)) f

/-- Le contexte `c` est rencontré pendant les `T` premiers tours de la vraie partie. -/
def Vu (vrai : J.Ctx → J.Eff) (π : Nat → J.Etat → J.Act) (T : Nat) (c : J.Ctx) : Prop :=
  ∃ t, t < T ∧ c ∈ J.ctx (partie J vrai π t) (π t (partie J vrai π t))

/-- **Sans surprise, tout se passe comme prévu.** -/
theorem sans_surprise (vrai est : J.Ctx → J.Eff) (π : Nat → J.Etat → J.Act) (T : Nat)
    (h : ∀ c, Vu J vrai π T c → est c = vrai c) :
    ∀ t, t ≤ T → partie J est π t = partie J vrai π t := by
  intro t
  induction t with
  | zero => intro _; rfl
  | succ t ih =>
    intro ht
    have e := ih (by omega)
    show J.suite (partie J est π t) (π t (partie J est π t)) est = _
    rw [e]
    exact J.locale _ _ _ _ fun c hc => h c ⟨t, by omega, hc⟩

/-- **Le milieu des règles est coopératif ⇒ la partie est adéquate**, si le plan réussit
d'après les croyances. Les agents sont les règles ; l'une d'elles est coopérative quand la
partie ne la prend pas en défaut. -/
theorem cooperatif_adequat (vrai est : J.Ctx → J.Eff) (π : Nat → J.Etat → J.Act) (T : Nat)
    (reussi : J.Etat → Prop) (hplan : reussi (partie J est π T))
    (h : MilieuInterieurCooperatif
      (systemeDe fun c => Vu J vrai π T c → est c = vrai c)) :
    reussi (partie J vrai π T) := by
  rw [← sans_surprise J vrai est π T ((mic_ssi _).mp h) T (Nat.le_refl _)]
  exact hplan

/-! ## Le nombre de parties ratées -/

/-- Une suite de parties. `su k c` : avant la partie `k`, la règle `c` a été vue ; `est k`
sont les croyances. Ce qui n'a jamais été vu peut être deviné n'importe comment. -/
structure Carriere (vrai : J.Ctx → J.Eff) (T : Nat) where
  su      : Nat → J.Ctx → Prop
  est     : Nat → J.Ctx → J.Eff
  plan    : Nat → Nat → J.Etat → J.Act
  /-- Ce qui est vu est retenu, et corrigé. -/
  corrige : ∀ k c, Vu J vrai (plan k) T c → su (k + 1) c ∧ est (k + 1) c = vrai c
  /-- Ce qui a été vu un jour n'est changé que par une nouvelle observation. -/
  garde   : ∀ k c, su k c → ¬ Vu J vrai (plan k) T c → su (k + 1) c ∧ est (k + 1) c = est k c

/-- Nombre de parties, parmi les `K` premières, qui vérifient `P`. -/
noncomputable def combien (P : Nat → Prop) : Nat → Nat
  | 0     => 0
  | K + 1 => combien P K + (open Classical in if P K then 1 else 0)

variable {J}

/-- La partie `k` a pris au moins une règle en défaut. -/
def Surprise {vrai : J.Ctx → J.Eff} {T : Nat} (C : Carriere J vrai T) (k : Nat) : Prop :=
  ∃ c, Vu J vrai (C.plan k) T c ∧ C.est k c ≠ vrai c

open Classical in
/-- **Surprises bornées** : au plus une partie à surprise par contexte, depuis des croyances
quelconques, justes ou fausses. -/
theorem parties_a_surprise {vrai : J.Ctx → J.Eff} {T : Nat} (C : Carriere J vrai T)
    (L : List J.Ctx) (hL : ∀ c, c ∈ L) (K : Nat) : combien (Surprise C) K ≤ L.length := by
  let mal := fun k => compte L (fun c => decide (¬ (C.su k c ∧ C.est k c = vrai c)))
  have bon : ∀ k c, C.su k c ∧ C.est k c = vrai c →
      C.su (k + 1) c ∧ C.est (k + 1) c = vrai c := by
    intro k c h
    by_cases hv : Vu J vrai (C.plan k) T c
    · exact C.corrige k c hv
    · have := C.garde k c h.1 hv
      exact ⟨this.1, this.2.trans h.2⟩
  have sub : ∀ k c, decide (¬ (C.su (k + 1) c ∧ C.est (k + 1) c = vrai c)) = true →
      decide (¬ (C.su k c ∧ C.est k c = vrai c)) = true := by
    intro k c h
    simp only [decide_eq_true_eq] at h ⊢
    exact fun hb => h (bon k c hb)
  have key : ∀ K, combien (Surprise C) K + mal K ≤ L.length := by
    intro K
    induction K with
    | zero => simpa [combien] using compte_le_length L _
    | succ K ih =>
      unfold combien
      by_cases hs : Surprise C K
      · obtain ⟨c, hv, hne⟩ := hs
        have hs' : Surprise C K := ⟨c, hv, hne⟩
        have : mal (K + 1) + 1 ≤ mal K := compte_lt L _ _ (sub K) c (hL c)
          (by simp only [decide_eq_false_iff_not, Classical.not_not]; exact C.corrige K c hv)
          (by simp only [decide_eq_true_eq]; exact fun h => hne h.2)
        simp only [hs', ite_true]
        omega
      · have : mal (K + 1) ≤ mal K := Feux.compte_mono L _ _ (sub K)
        simp only [hs, ite_false]
        omega
  have := key K
  omega

/-- **Parties ratées** : si chaque plan réussit d'après les croyances du moment, au plus
`N` parties sont ratées, où `N` est le nombre de contextes. Rien n'est supposé sur la façon
de généraliser à ce qui n'a pas été vu, ni sur les croyances de départ. -/
theorem parties_ratees {vrai : J.Ctx → J.Eff} {T : Nat} (C : Carriere J vrai T)
    (L : List J.Ctx) (hL : ∀ c, c ∈ L) (reussi : J.Etat → Prop)
    (hplan : ∀ k, reussi (partie J (C.est k) (C.plan k) T)) (K : Nat) :
    combien (fun k => ¬ reussi (partie J vrai (C.plan k) T)) K ≤ L.length := by
  have hle : ∀ K, combien (fun k => ¬ reussi (partie J vrai (C.plan k) T)) K ≤
      combien (Surprise C) K := by
    intro K
    induction K with
    | zero => exact Nat.le_refl _
    | succ K ih =>
      unfold combien
      by_cases hr : reussi (partie J vrai (C.plan K) T)
      · simp only [hr, not_true, ite_false]; omega
      · have hs : Surprise C K := by
          apply Classical.byContradiction
          intro hn
          apply hr
          rw [← sans_surprise J vrai (C.est K) (C.plan K) T (fun c hv =>
            Classical.byContradiction fun hne => hn ⟨c, hv, hne⟩) T (Nat.le_refl _)]
          exact hplan K
        simp only [hr, hs, not_false_eq_true, ite_true]; omega
  exact Nat.le_trans (hle K) (parties_a_surprise C L hL K)

/-! ## Y a-t-il toujours un plan ? -/

/-- **Il reste toujours un plan**, tant que ce qui a été vu est juste et que la réussite est
possible : il suffit de supposer, sur ce qu'on n'a pas vu, ce qui permettrait de réussir.
L'inconnu est ainsi tenu pour prometteur. -/
theorem toujours_un_plan (vrai : J.Ctx → J.Eff) (T : Nat) (reussi : J.Etat → Prop)
    (hposs : ∃ π, reussi (partie J vrai π T)) (su : J.Ctx → Prop) (cru : J.Ctx → J.Eff)
    (hj : ∀ c, su c → cru c = vrai c) :
    ∃ est π, (∀ c, su c → est c = cru c) ∧ reussi (partie J est π T) := by
  obtain ⟨π, h⟩ := hposs
  exact ⟨vrai, π, fun c hc => (hj c hc).symm, h⟩

/-- **Aucun plan ⇒ une croyance est fausse.** Si rien de compatible avec ce qui a été vu ne
permet de réussir, alors qu'on sait la réussite possible, une règle a changé. C'est une
situation non coopérative que les agents détectent seuls ; ils doivent oublier. -/
theorem croyance_fausse (vrai : J.Ctx → J.Eff) (T : Nat) (reussi : J.Etat → Prop)
    (hposs : ∃ π, reussi (partie J vrai π T)) (su : J.Ctx → Prop) (cru : J.Ctx → J.Eff)
    (hn : ¬ ∃ est π, (∀ c, su c → est c = cru c) ∧ reussi (partie J est π T)) :
    ∃ c, su c ∧ cru c ≠ vrai c := by
  apply Classical.byContradiction
  intro h
  exact hn (toujours_un_plan vrai T reussi hposs su cru fun c hc =>
    Classical.byContradiction fun hne => h ⟨c, hc, hne⟩)

/-! ## Pourquoi plusieurs parties -/

/-- **Impasse** : si un ensemble d'états se referme sur lui-même et ne contient aucune
réussite, y entrer perd la partie, quoi qu'on apprenne ensuite. Seule une nouvelle partie
permet de s'en servir. -/
theorem impasse (vrai : J.Ctx → J.Eff) (P reussi : J.Etat → Prop)
    (hferme : ∀ s a, P s → P (J.suite s a vrai)) (hrate : ∀ s, P s → ¬ reussi s)
    (π : Nat → J.Etat → J.Act) (t : Nat) (ht : P (partie J vrai π t)) :
    ∀ n, ¬ reussi (partie J vrai π (t + n)) := by
  have h : ∀ n, P (partie J vrai π (t + n)) := by
    intro n
    induction n with
    | zero => exact ht
    | succ n ih => exact hferme _ _ ih
  exact fun n => hrate _ (h n)

end Regles
end AMAS
