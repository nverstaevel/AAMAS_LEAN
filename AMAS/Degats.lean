import AMAS.Apprentissage
import AMAS.Classifieur

/-! # De l'oubli borné à l'absence de dégâts

`Apprentissage` montre qu'aucun besoin n'est oublié, quoi que les agents apprennent. Ce
module montre ce qu'ils **apprennent** alors, et ce que la colonie y **gagne**.

1. **Apprendre par relevés datés.** Un agent mesure un besoin à chaque visite, date son
   relevé, et entre deux relevés garde le plus récent. Comme l'oubli est borné par `W`,
   l'erreur ne dépasse jamais celle de la mesure plus ce que le monde a changé en `W`
   tours (`erreur_apprise`). Si le monde se stabilise, tout est rattrapé en `W` tours
   (`rattrapage`).
2. **Servir le plus critique.** La criticité est le manque : la réserve pleine moins le
   niveau. Si on sert toujours le plus grand manque, à `ε` près, et si le travail suit la
   demande totale, aucun manque ne dépasse une borne explicite (`manque_borne`), même si
   la demande se déplace de façon hostile d'un besoin à l'autre.
3. **Ensemble** : des réserves assez grandes ne se vident jamais (`sans_degats`).
4. **La limite** : si la demande dépasse le travail, aucune criticité ne suffit
   (`surcharge`). -/

namespace AMAS
namespace Degats

open Apprentissage (Suivi oubli_borne)

variable {α : Type} (agents : List α)

/-! ## Ce qu'on apprend en visitant -/

/-- Le temps maximal sans relevé, d'après `oubli_borne`. -/
def fenetre (D B : Nat) : Nat := B + (agents.length - 1) * D

/-- **Erreur apprise.** `r t x` est le vrai rythme de `x` au tour `t` ; `est k x` est le
relevé le plus récent, juste à `η` près **au moment où il a été fait**. Si le rythme varie
d'au plus `v` sur la fenêtre, l'estimation est juste à `η + v` près maintenant. -/
theorem erreur_apprise (D B η v : Nat) (S : Suivi agents D B) (r : Nat → α → Nat)
    (est : Nat → α → Nat)
    (hrel : ∀ k x, est k x ≤ r (S.der k x) x + η ∧ r (S.der k x) x ≤ est k x + η)
    (k : Nat) (b : α) (hb : b ∈ agents)
    (hv : ∀ s, s ≤ S.T k → S.T k ≤ s + fenetre agents D B →
      r s b ≤ r (S.T k) b + v ∧ r (S.T k) b ≤ r s b + v) :
    est k b ≤ r (S.T k) b + (η + v) ∧ r (S.T k) b ≤ est k b + (η + v) := by
  have h1 := oubli_borne agents D B S k b hb
  have h2 := hv (S.der k b) (S.passe k b) (by unfold fenetre; omega)
  have h3 := hrel k b
  omega

/-- **Rattrapage.** Si le rythme de `b` ne change plus après la date `s`, son estimation
est juste, à l'erreur de mesure près, dès que la fenêtre est passée. Ce qui avait été
appris avant, vrai ou faux, n'a plus d'effet. -/
theorem rattrapage (D B η s : Nat) (S : Suivi agents D B) (r : Nat → α → Nat)
    (est : Nat → α → Nat)
    (hrel : ∀ k x, est k x ≤ r (S.der k x) x + η ∧ r (S.der k x) x ≤ est k x + η)
    (b : α) (hb : b ∈ agents) (hstable : ∀ t, s ≤ t → r t b = r s b)
    (k : Nat) (hk : s + fenetre agents D B ≤ S.T k) :
    est k b ≤ r s b + η ∧ r s b ≤ est k b + η := by
  have h := erreur_apprise agents D B η 0 S r est hrel k b hb (fun t h1 h2 => by
    rw [hstable t (by omega), hstable (S.T k) (by omega)]; omega)
  rw [hstable (S.T k) (by omega)] at h
  simpa using h

/-- **Manque estimé.** `m` est le vrai manque, `m₀` le manque relevé il y a `d` tours, avec
`d ≤ W`. Depuis, il a grandi de `g` et des visites inconnues en ont comblé `u`. Si la
demande `g` est connue à `e` près par tour, le manque estimé `m₀ + d ρ` est juste à
`W e + u` près. -/
theorem manque_estime (m m₀ g u d W e ρ : Nat) (hd : d ≤ W) (hm : m ≤ m₀ + g)
    (hu : m₀ + g ≤ m + u) (hg : g ≤ d * ρ + d * e ∧ d * ρ ≤ g + d * e) :
    m ≤ (m₀ + d * ρ) + (W * e + u) ∧ m₀ + d * ρ ≤ m + (W * e + u) := by
  have : d * e ≤ W * e := Nat.mul_le_mul_right e hd
  omega

/-! ## Servir le plus grand manque -/

/-- Une décision. Les manques grandissent de `g` ; un agent choisit `c`, dont le manque est
le plus grand **à `ε` près**, et y promet un travail `p`. -/
structure Pas (ε p : Nat) (g m m' : α → Nat) (c : α) : Prop where
  mem   : c ∈ agents
  choix : ∀ b ∈ agents, m b ≤ m c + ε
  servi : m' c = m c + g c - p
  autre : ∀ b, b ≠ c → m' b = m b + g b

/-- Les seuils `f j` : manque total permis à `j` besoins. -/
structure Seuil (ε P : Nat) (f : Nat → Nat) : Prop where
  base  : ∀ j, 1 ≤ j → j ≤ agents.length → j * (P + ε) ≤ f j
  pente : ∀ j, 1 ≤ j → j < agents.length →
    j * f (j + 1) + j * ε + (j + 1) * P ≤ (j + 1) * f j

/-- `j` besoins ne manquent jamais ensemble de plus de `f j`, au retard `e` près. -/
def Tient (f : Nat → Nat) (e : Nat) (m : α → Nat) : Prop :=
  ∀ l : List α, l.Nodup → (∀ x ∈ l, x ∈ agents) → l ≠ [] → somme l m ≤ f l.length + e

theorem somme_plus (l : List α) (X Y : α → Nat) :
    somme l (fun x => X x + Y x) = somme l X + somme l Y := by
  induction l with
  | nil => rfl
  | cons a l ih => simp only [somme, ih]; omega

theorem somme_congr (l : List α) (X Y : α → Nat) (h : ∀ x ∈ l, X x = Y x) :
    somme l X = somme l Y := by
  induction l with
  | nil => rfl
  | cons a l ih =>
    simp only [somme, h a (by simp), ih (fun x hx => h x (List.mem_cons_of_mem _ hx))]

theorem somme_majore (l : List α) (X : α → Nat) (P : Nat) (h : ∀ x ∈ l, X x ≤ P) :
    somme l X ≤ l.length * P := by
  induction l with
  | nil => simp [somme]
  | cons a l ih =>
    have h1 := h a (by simp)
    have h2 := ih (fun x hx => h x (List.mem_cons_of_mem _ hx))
    simp only [somme, List.length_cons, Nat.succ_mul]
    omega

theorem somme_perm {l l' : List α} (h : l.Perm l') (X : α → Nat) :
    somme l X = somme l' X := by
  induction h with
  | nil => rfl
  | cons a _ ih => simp only [somme, ih]
  | swap a b l => simp only [somme]; omega
  | trans _ _ h1 h2 => exact h1.trans h2

open Classical in
/-- Une partie des besoins ne demande pas plus que le tout. -/
theorem somme_partie (X : α → Nat) : ∀ (l L : List α), l.Nodup → (∀ x ∈ l, x ∈ L) →
    somme l X ≤ somme L X
  | [], _, _, _ => by simp [somme]
  | a :: l, L, hn, hs => by
    have hp := List.perm_cons_erase (hs a (by simp))
    rw [somme_perm hp X]
    simp only [somme]
    have := somme_partie X l (L.erase a) (List.nodup_cons.mp hn).2 (fun x hx => by
      have hne : x ≠ a := fun e => (List.nodup_cons.mp hn).1 (e ▸ hx)
      exact (List.mem_erase_of_ne hne).mpr (hs x (List.mem_cons_of_mem _ hx)))
    omega

open Classical in
theorem tient_pas (ε P p G e e' : Nat) (f : Nat → Nat) (hf : Seuil agents ε P f)
    (g m m' : α → Nat) (c : α) (h : Pas agents ε p g m m' c) (hp : p ≤ P)
    (hg : somme agents g ≤ G) (he : G + e ≤ p + e') (ht : Tient agents f e m) :
    Tient agents f e' m' := by
  intro l hn hl hne
  have hlen : l.length ≤ agents.length := Classifieur.nodup_length_le l agents hn hl
  have hpos : 1 ≤ l.length := by
    cases l with
    | nil => exact absurd rfl hne
    | cons a l => simp
  have hgl := Nat.le_trans (somme_partie g l agents hn hl) hg
  by_cases hc : c ∈ l
  · -- le besoin servi est dans le groupe
    have hperm := List.perm_cons_erase hc
    have hlc : l.length = (l.erase c).length + 1 := by
      have := hperm.length_eq; simpa using this
    have hnc : (c :: l.erase c).Nodup := hperm.nodup_iff.mp hn
    have hc' : c ∉ l.erase c := (List.nodup_cons.mp hnc).1
    have h1 : somme (l.erase c) m' = somme (l.erase c) m + somme (l.erase c) g := by
      rw [← somme_plus]
      exact somme_congr _ _ _ fun x hx => h.autre x fun e => hc' (e ▸ hx)
    have h2 := ht l hn hl hne
    rw [somme_perm hperm m'] 
    rw [somme_perm hperm m] at h2
    rw [somme_perm hperm g] at hgl
    simp only [somme] at h2 hgl ⊢
    have h3 := h.servi
    by_cases hv : p ≤ m c + g c
    · omega
    · -- le manque servi disparaît : tous les autres étaient petits
      have h4 : somme (l.erase c) m ≤ (l.erase c).length * (P + ε) :=
        somme_majore _ _ _ fun x hx => by
          have := h.choix x (hl x (List.mem_of_mem_erase hx)); omega
      have h5 := hf.base l.length hpos hlen
      rw [hlc, Nat.succ_mul, ← hlc] at h5
      omega
  · -- le besoin servi n'y est pas : il manquait au moins autant que la moyenne du groupe
    have hn' : (c :: l).Nodup := List.nodup_cons.mpr ⟨hc, hn⟩
    have hl' : ∀ x ∈ c :: l, x ∈ agents := by
      intro x hx
      rcases List.mem_cons.mp hx with e | hx
      · exact e ▸ h.mem
      · exact hl x hx
    have hlt : l.length < agents.length := by
      have := Classifieur.nodup_length_le (c :: l) agents hn' hl'
      simp only [List.length_cons] at this
      omega
    have h1 : somme l m' = somme l m + somme l g := by
      rw [← somme_plus]
      exact somme_congr _ _ _ fun x hx => h.autre x fun e => hc (e ▸ hx)
    have h2 := ht (c :: l) hn' hl' (by simp)
    simp only [somme, List.length_cons] at h2
    have h3 : somme l m ≤ l.length * (m c + ε) :=
      somme_majore _ _ _ fun x hx => h.choix x (hl x hx)
    have h4 := hf.pente l.length hpos hlt
    rw [h1]
    generalize hs : somme l m = s at *
    generalize hj : l.length = j at *
    -- (j+1) s ≤ j (f (j+1) + e + ε)
    have h5 : j * (m c + s) ≤ j * (f (j + 1) + e) := Nat.mul_le_mul_left j h2
    rw [Nat.mul_add, Nat.mul_add] at h5
    rw [Nat.mul_add] at h3
    have h6 : (j + 1) * s ≤ (j + 1) * (f j + e) - (j + 1) * P := by
      rw [Nat.succ_mul, Nat.succ_mul, Nat.mul_add]
      rw [Nat.succ_mul, Nat.succ_mul j (f j)] at h4
      rw [Nat.succ_mul j P]
      omega
    have h7 : (j + 1) * (s + P) ≤ (j + 1) * (f j + e) := by
      rw [Nat.mul_add]
      have : (j + 1) * P ≤ (j + 1) * f j := by omega
      have : (j + 1) * f j ≤ (j + 1) * (f j + e) := Nat.mul_le_mul_left _ (by omega)
      omega
    have h8 : s + P ≤ f j + e := Nat.le_of_mul_le_mul_left h7 (by omega)
    omega

/-- **Manque borné.** À chaque décision, la demande totale `G k` se répartit comme elle
veut, même de façon hostile ; le travail promis `p k` la suit, à un retard `e k` près.
Aucun manque ne dépasse `f 1 + e k`. -/
theorem manque_borne (ε P : Nat) (f : Nat → Nat) (hf : Seuil agents ε P f)
    (p G e : Nat → Nat) (g m : Nat → α → Nat) (c : Nat → α)
    (h0 : ∀ b, m 0 b = 0)
    (h : ∀ k, Pas agents ε (p k) (g k) (m k) (m (k + 1)) (c k))
    (hp : ∀ k, p k ≤ P) (hg : ∀ k, somme agents (g k) ≤ G k)
    (he : ∀ k, G k + e k ≤ p k + e (k + 1)) (k : Nat) (b : α) (hb : b ∈ agents) :
    m k b ≤ f 1 + e k := by
  have key : ∀ k, Tient agents f (e k) (m k) := by
    intro k
    induction k with
    | zero =>
      intro l _ _ _
      have : somme l (m 0) ≤ l.length * 0 := somme_majore l _ 0 fun x _ => by rw [h0]; omega
      omega
    | succ k ih => exact tient_pas agents ε P _ _ _ _ f hf _ _ _ _ (h k) (hp k) (hg k) (he k) ih
  have := key k [b] (by simp) (by simpa using hb) (by simp)
  simpa [somme] using this

/-- Des seuils toujours valables : le manque reste sous `n (P + ε)`, plus le retard. -/
theorem seuil_lineaire (ε P : Nat) :
    Seuil agents ε P (fun j => j * ((agents.length + 1 - j) * (P + ε))) where
  base j h1 h2 := by
    apply Nat.mul_le_mul_left
    have : 1 * (P + ε) ≤ (agents.length + 1 - j) * (P + ε) :=
      Nat.mul_le_mul_right _ (by omega)
    omega
  pente j h1 h2 := by
    obtain ⟨q, hq⟩ : ∃ q, agents.length = j + q := ⟨agents.length - j, by omega⟩
    have e1 : agents.length + 1 - (j + 1) = q := by omega
    have e2 : agents.length + 1 - j = q + 1 := by omega
    simp only [e1, e2]
    generalize hA : q * (P + ε) = A
    have e3 : (q + 1) * (P + ε) = A + (P + ε) := by rw [Nat.succ_mul, hA]
    rw [e3]
    have e4 : (j + 1) * (j * (A + (P + ε))) = j * ((j + 1) * A) + (j + 1) * (j * (P + ε)) := by
      rw [Nat.mul_add, Nat.mul_add, ← Nat.mul_assoc, Nat.mul_comm (j + 1) j, Nat.mul_assoc]
    rw [e4]
    have h3 : 1 * P ≤ j * P := Nat.mul_le_mul_right P h1
    have h4 : (j + 1) * P ≤ (j + 1) * (j * P) := Nat.mul_le_mul_left _ (by omega)
    have h5 : 1 * (j * ε) ≤ (j + 1) * (j * ε) := Nat.mul_le_mul_right _ (by omega)
    rw [Nat.mul_add j P ε, Nat.mul_add (j + 1)]
    omega

theorem somme_fois (l : List α) (X : α → Nat) (q : Nat) :
    somme l (fun x => q * X x) = q * somme l X := by
  induction l with
  | nil => rfl
  | cons a l ih => simp only [somme, ih, Nat.mul_add]

/-- Pour cinq besoins, les meilleurs seuils (en soixantièmes) : le manque reste sous
`(185 P + 137 ε) / 60`, soit environ `3,1 P + 2,3 ε`, plus le retard. -/
theorem manque_cinq (h5 : agents.length = 5) (ε P : Nat)
    (p G e : Nat → Nat) (g m : Nat → α → Nat) (c : Nat → α)
    (h0 : ∀ b, m 0 b = 0)
    (h : ∀ k, Pas agents ε (p k) (g k) (m k) (m (k + 1)) (c k))
    (hp : ∀ k, p k ≤ P) (hg : ∀ k, somme agents (g k) ≤ G k)
    (he : ∀ k, G k + e k ≤ p k + e (k + 1)) (k : Nat) (b : α) (hb : b ∈ agents) :
    60 * m k b ≤ 185 * P + 137 * ε + 60 * e k := by
  let f : Nat → Nat := fun j => match j with
    | 1 => 185 * P + 137 * ε
    | 2 => 2 * (125 * P + 107 * ε)
    | 3 => 3 * (95 * P + 87 * ε)
    | 4 => 4 * (75 * P + 72 * ε)
    | _ => 5 * (60 * P + 60 * ε)
  have hf : Seuil agents (60 * ε) (60 * P) f := by
    constructor
    · intro j h1 h2
      have : j = 1 ∨ j = 2 ∨ j = 3 ∨ j = 4 ∨ j = 5 := by omega
      rcases this with e | e | e | e | e <;> subst e <;> simp only [f] <;> omega
    · intro j h1 h2
      have : j = 1 ∨ j = 2 ∨ j = 3 ∨ j = 4 := by omega
      rcases this with e | e | e | e <;> subst e <;> simp only [f] <;> omega
  exact manque_borne agents (60 * ε) (60 * P) f hf (fun k => 60 * p k) (fun k => 60 * G k)
    (fun k => 60 * e k) (fun k x => 60 * g k x) (fun k x => 60 * m k x) c
    (fun b => by simp only [h0])
    (fun k => ⟨(h k).mem, fun b hb => by have := (h k).choix b hb; omega,
      by have := (h k).servi; omega,
      fun b hb => by have := (h k).autre b hb; omega⟩)
    (fun k => Nat.mul_le_mul_left 60 (hp k))
    (fun k => by rw [somme_fois]; exact Nat.mul_le_mul_left 60 (hg k))
    (fun k => by have := he k; omega) k b hb

/-! ## Du travail promis aux réserves -/

/-- **Promesses.** Le travail promis n'arrive qu'après le trajet. Tour après tour, une
réserve perd `g`, un agent peut y promettre `q`, et une partie `l` des promesses est livrée.
Le vrai manque `v` ne dépasse jamais le manque promis `m` plus les promesses en route `u`. -/
theorem promesses (g q l v m u : Nat → Nat) (h0 : v 0 ≤ m 0 + u 0)
    (hl : ∀ t, l t ≤ u t + q t)
    (hv : ∀ t, v (t + 1) = v t + g t - l t) (hm : ∀ t, m (t + 1) = m t + g t - q t)
    (hu : ∀ t, u (t + 1) = u t + q t - l t) (t : Nat) : v t ≤ m t + u t := by
  induction t with
  | zero => exact h0
  | succ t ih => rw [hv, hm, hu]; have := hl t; omega

/-- **Sans dégâts.** Chaque agent sert le besoin dont le manque *estimé* est le plus grand,
et l'estimation se trompe d'au plus `ε`. Si chaque réserve `C` dépasse la borne du manque,
le retard et les promesses en route, aucune ne se vide jamais. -/
theorem sans_degats (ε P R U C : Nat) (f : Nat → Nat) (hf : Seuil agents (2 * ε) P f)
    (p G e : Nat → Nat) (g m est v u : Nat → α → Nat) (c : Nat → α)
    (h0 : ∀ b, m 0 b = 0) (hc : ∀ k, c k ∈ agents)
    (hest : ∀ k, ∀ b ∈ agents, est k b ≤ m k b + ε ∧ m k b ≤ est k b + ε)
    (hmax : ∀ k, ∀ b ∈ agents, est k b ≤ est k (c k))
    (hserv : ∀ k, m (k + 1) (c k) = m k (c k) + g k (c k) - p k)
    (hautre : ∀ k b, b ≠ c k → m (k + 1) b = m k b + g k b)
    (hp : ∀ k, p k ≤ P) (hg : ∀ k, somme agents (g k) ≤ G k)
    (he : ∀ k, G k + e k ≤ p k + e (k + 1)) (hR : ∀ k, e k ≤ R)
    (hv : ∀ k b, v k b ≤ m k b + u k b) (hU : ∀ k b, u k b ≤ U)
    (hC : f 1 + R + U < C) (k : Nat) (b : α) (hb : b ∈ agents) : 0 < C - v k b := by
  have h1 := manque_borne agents (2 * ε) P f hf p G e g m c h0 (fun k =>
    ⟨hc k, fun b hb => by
      have h1 := (hest k b hb).2
      have h2 := (hest k (c k) (hc k)).1
      have h3 := hmax k b hb
      omega, hserv k, hautre k⟩) hp hg he k b hb
  have := hR k
  have := hv k b
  have := hU k b
  omega

/-! ## La limite -/

/-- **Surcharge.** Si la demande dépasse le travail à chaque décision, le manque total
dépasse toute borne, quelle que soit la règle de choix et même en sachant tout. -/
theorem surcharge (hn : agents.Nodup) (p : Nat → Nat) (g m : Nat → α → Nat) (c : Nat → α)
    (hc : ∀ k, c k ∈ agents)
    (hserv : ∀ k, m k (c k) + g k (c k) ≤ m (k + 1) (c k) + p k)
    (hautre : ∀ k b, b ≠ c k → m (k + 1) b = m k b + g k b)
    (hs : ∀ k, p k + 1 ≤ somme agents (g k)) (k : Nat) : k ≤ somme agents (m k) := by
  induction k with
  | zero => omega
  | succ k ih =>
    have h1 := Fourmis.somme_un agents hn (fun b => m k b + g k b) (m (k + 1)) (c k) (hc k)
      (fun b hb => hautre k b hb)
    have h2 := somme_plus agents (m k) (g k)
    have h3 := hserv k
    have h4 := hs k
    omega

end Degats
end AMAS
